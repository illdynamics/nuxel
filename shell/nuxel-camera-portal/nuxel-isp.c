/* SPDX-License-Identifier: LGPL-2.1-or-later
 * nuxel-isp — native capture + calibrated software ISP + PipeWire publisher.
 *
 * Mission 12 hot path.  Opens only the qualified exynos9820-csis /dev/video0
 * capture node (S5K2L4, 2016x1512 BA10/GRBG10), copies each DMA frame into
 * a cached scratch buffer (the device MMAP is write-combining and random
 * neighbor reads are pathological), runs the integer-LUT demosaic to NV12,
 * downscales to the configured output, and publishes org.nuxel.Camera.main
 * through a native PipeWire source. Capture and ISP run on the acquisition
 * thread; a bounded SPSC queue transfers finished frames to the data-loop
 * callback. Only that callback dequeues, fills and queues PipeWire buffers.
 *
 * 12 DMA buffers are used: 4 is too small and the sensor ring overflows
 * whenever a demosaic frame exceeds the 33 ms cadence, which caused the
 * historical sequence gaps.
 *
 * No floating point in the per-pixel loop.  No vendor FIMC/MFC, no I2C/GPIO,
 * no videotestsrc/v4l2src, no fake frames.  Privacy remains the caller's
 * gate; this engine only runs once policy is satisfied.
 *
 * Usage:
 *   nuxel-isp [width] [height] [black white rg gg bg] [node-name] [frames] [marker]
 */
#include <pipewire/pipewire.h>
#include <spa/param/video/format-utils.h>
#include <spa/param/buffers.h>
#include <spa/pod/builder.h>
#include <spa/buffer/meta.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <time.h>
#include <unistd.h>
#include <dirent.h>
#include <openssl/sha.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <linux/videodev2.h>
#include "nuxel-tone-curve.h"

#define NBUF 12

static volatile sig_atomic_t stop = 0;
static void on_sig(int s) { (void)s; stop = 1; }
static const char *marker_path = NULL;
static uint64_t marker_last_ns = 0;
/* Async integrity-marker hashing: SHA-256 of 8 MB RAW takes ~15 ms, which is
 * a whole frame budget at 60 fps.  The capture thread copies the RAW into a
 * dedicated buffer and signals this worker, which hashes and writes the
 * marker off the hot path with the same SHA-256-of-real-RAW evidence. */
static uint64_t marker_submit_ns = 0, marker_submit_calls = 0, marker_submit_max = 0, marker_hash_ns = 0, marker_hash_calls = 0;
static volatile int marker_hold_idx = -1;  /* V4L2 buffer index held for foreground hashing */
static pthread_t marker_thread;
static pthread_mutex_t marker_mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t marker_cv = PTHREAD_COND_INITIALIZER;
static uint8_t *marker_copy = NULL;
static size_t marker_copy_len = 0;
static uint64_t marker_copy_seq = 0;
static int marker_copy_w = 0, marker_copy_h = 0;
static int marker_want = 0, marker_stop = 0, marker_thread_started = 0; /* marker_want: 0=idle, 1=queued, 2=hashing */
static void *marker_worker(void *arg) {
    (void)arg;
    for (;;) {
        pthread_mutex_lock(&marker_mu);
        while (marker_want != 1 && !marker_stop) pthread_cond_wait(&marker_cv, &marker_mu);
        if (marker_stop) { pthread_mutex_unlock(&marker_mu); break; }
        marker_want = 2; /* hashing: the v4l2 buffer is held until done */
        uint64_t seq = marker_copy_seq; int w = marker_copy_w, h = marker_copy_h; size_t len = marker_copy_len;
        const uint8_t *src = marker_copy;
        pthread_mutex_unlock(&marker_mu);
        char sh[65] = {0};
        if (src) {
            unsigned char md[SHA256_DIGEST_LENGTH];
            struct timespec _h0, _h1; clock_gettime(CLOCK_MONOTONIC, &_h0);
            SHA256(src, len, md);
            clock_gettime(CLOCK_MONOTONIC, &_h1);
            marker_hash_ns += (uint64_t)(_h1.tv_sec-_h0.tv_sec)*1000000000ULL + (uint64_t)(_h1.tv_nsec-_h0.tv_nsec); marker_hash_calls++;
            for (int i = 0; i < (int)sizeof(md); i++) sprintf(sh + i*2, "%02x", md[i]);
        }
        marker_hold_idx = -1;  /* release the held V4L2 buffer */
        /* The copy buffer is free again: release the submit thread before the
         * (slow) marker file I/O so it is never blocked by filesystem work. */
        pthread_mutex_lock(&marker_mu);
        marker_want = 0;
        pthread_cond_broadcast(&marker_cv);
        pthread_mutex_unlock(&marker_mu);
        const char *mp = marker_path;
        if (sh[0] && mp && *mp) {
            char tmp[512], buf[1024];
            struct timespec mt; clock_gettime(CLOCK_MONOTONIC, &mt);
            unsigned long long ns = (unsigned long long)mt.tv_sec*1000000000ULL + (unsigned long long)mt.tv_nsec;
            snprintf(tmp, sizeof(tmp), "%s.tmp", mp);
            int n = snprintf(buf, sizeof(buf),
                "{\"verified\":true,\"seq\":%llu,\"framesize\":%zu,\"sha256\":\"%s\","
                "\"width\":%d,\"height\":%d,\"bayer\":\"grbg10le\",\"monotonic_ns\":%llu,"
                "\"node\":\"org.nuxel.Camera.main\"}",
                (unsigned long long)seq, len, sh, w, h, ns);
            int fd = open(tmp, O_WRONLY|O_CREAT|O_TRUNC, 0644);
            if (fd >= 0) { if (write(fd, buf, n) == n) { close(fd); rename(tmp, mp); } else close(fd); }
        }
    }
    return NULL;
}
static void marker_submit(const uint8_t *raw, size_t len, uint64_t seq, int w, int h, int v4l2_idx) {
    if (!marker_thread_started) return;
    struct timespec _ms_ts; clock_gettime(CLOCK_MONOTONIC, &_ms_ts); uint64_t _ms0 = (uint64_t)_ms_ts.tv_sec*1000000000ULL + (uint64_t)_ms_ts.tv_nsec;
    pthread_mutex_lock(&marker_mu);
    if (marker_want != 0) { pthread_mutex_unlock(&marker_mu); return; } /* previous hash still running: skip */
    /* Hash directly from the caller's buffer (the V4L2 dmabuf mapping); the
     * caller keeps that buffer leased until marker_hold_idx is released. */
    marker_copy = (uint8_t *)raw;
    marker_copy_len = len; marker_copy_seq = seq; marker_copy_w = w; marker_copy_h = h;
    marker_hold_idx = v4l2_idx;
    marker_want = 1;
    pthread_cond_broadcast(&marker_cv);
    pthread_mutex_unlock(&marker_mu);
    { struct timespec _me_ts; clock_gettime(CLOCK_MONOTONIC, &_me_ts); uint64_t _d = ((uint64_t)_me_ts.tv_sec*1000000000ULL + (uint64_t)_me_ts.tv_nsec) - _ms0; marker_submit_ns += _d; marker_submit_calls++; if (_d > marker_submit_max) marker_submit_max = _d; }
}

static void marker_shutdown(void) {
    if (!marker_thread_started) return;
    pthread_mutex_lock(&marker_mu);
    marker_stop = 1;
    pthread_cond_broadcast(&marker_cv);
    pthread_mutex_unlock(&marker_mu);
    pthread_join(marker_thread, NULL);
    marker_thread_started = 0;
    __atomic_store_n(&marker_hold_idx, -1, __ATOMIC_RELEASE);
}

static uint8_t c8i(int x) { return x <= 0 ? 0 : (x >= 255 ? 255 : (uint8_t)x); }
static uint16_t R16(const uint8_t *p) { return (uint16_t)(p[0] | ((uint16_t)p[1] << 8)); }

static uint8_t lr[1024], lg[1024], lb[1024];
/* The sensor output is linear in scene radiance; a plain linear stretch makes
 * a correctly exposed mid-grey scene (~12-18 % linear) look dark on an sRGB
 * display.  The shared gamma-2.2 table (nuxel-tone-curve.h) is applied in the
 * LUTs, built once per calibration / AE update, so the per-pixel hot path
 * stays pure integer table lookups. */
static void build_lut(int black, int white, double rg, double gg, double bg) {
    int range = white - black;
    if (range < 1) range = 1;
    int64_t rq = (int64_t)(rg * 65536.0 + (rg >= 0 ? 0.5 : -0.5));
    int64_t gq = (int64_t)(gg * 65536.0 + (gg >= 0 ? 0.5 : -0.5));
    int64_t bq = (int64_t)(bg * 65536.0 + (bg >= 0 ? 0.5 : -0.5));
    for (int v = 0; v < 1024; v++) {
        int d = v - black;
        int r = d <= 0 ? 0 : (int)((d * rq) / (range * 256));
        int g = d <= 0 ? 0 : (int)((d * gq) / (range * 256));
        int b = d <= 0 ? 0 : (int)((d * bq) / (range * 256));
        if (r > 255) r = 255; if (g > 255) g = 255; if (b > 255) b = 255;
        lr[v] = nuxel_tone_curve[r];
        lg[v] = nuxel_tone_curve[g];
        lb[v] = nuxel_tone_curve[b];
    }
}

static int copy_raw_stoppable(uint8_t *dst, const uint8_t *src, size_t rows, size_t rowbytes) {
    for (size_t y = 0; y < rows; y += 16) {
        if (stop) return -1;
        size_t n = rows - y < 16 ? rows - y : 16;
        memcpy(dst + y * rowbytes, src + y * rowbytes, n * rowbytes);
    }
    return stop ? -1 : 0;
}

static void write_marker(uint64_t seq, const uint8_t *raw, size_t rawlen, int w, int h) {
    if (!marker_path || !*marker_path) return;
    unsigned char md[SHA256_DIGEST_LENGTH];
    SHA256(raw, rawlen, md);
    char hex[65];
    for (int i = 0; i < (int)sizeof(md); i++) sprintf(hex + i * 2, "%02x", md[i]);
    /* MISSION-13: stamp CLOCK_MONOTONIC so the bridge's fresh-marker TTL check
     * (services/nuxel-bridge/src/bridge.py VERIFIED_TTL_NS) can distinguish a
     * live attestation from a stale one left by a torn-down engine generation. */
    struct timespec mono_ts;
    clock_gettime(CLOCK_MONOTONIC, &mono_ts);
    unsigned long long mono_ns = (unsigned long long)mono_ts.tv_sec * 1000000000ULL
                               + (unsigned long long)mono_ts.tv_nsec;
    char tmp[512], buf[1024];
    snprintf(tmp, sizeof(tmp), "%s.tmp", marker_path);
    int n = snprintf(buf, sizeof(buf),
        "{\"verified\":true,\"seq\":%llu,\"framesize\":%zu,\"sha256\":\"%s\","
        "\"width\":%d,\"height\":%d,\"bayer\":\"grbg10le\",\"monotonic_ns\":%llu,"
        "\"node\":\"org.nuxel.Camera.main\"}",
        (unsigned long long)seq, rawlen, hex, w, h, mono_ns);
    int fd = open(tmp, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd >= 0) { if (write(fd, buf, n) == n) { close(fd); rename(tmp, marker_path); } else close(fd); }
}

static void demosaic_nv12(const uint8_t *s, int stride, uint8_t *d, int W, int H) {
    uint8_t *y = d, *uv = d + (size_t)W * H;
    for (int yy = 0; yy < H; yy++) {
        int y0 = yy ? yy - 1 : yy, y1 = yy + 1 < H ? yy + 1 : yy;
        const uint8_t *row = s + (size_t)yy * stride, *row0 = s + (size_t)y0 * stride,
                      *row1 = s + (size_t)y1 * stride;
        uint8_t *yd = y + (size_t)yy * W, *uvd = uv + (size_t)(yy / 2) * W;
        for (int x = 0; x < W; x++) {
            int x0 = x ? x - 1 : x, x1 = x + 1 < W ? x + 1 : x;
            uint16_t c = R16(row + x * 2) & 0x3ff;
            int rr, gv, bb;
            if (!(yy & 1) && !(x & 1)) { gv = lg[c]; rr = lr[R16(row + x1 * 2) & 0x3ff]; bb = lb[R16(row1 + x * 2) & 0x3ff]; }
            else if (!(yy & 1) && (x & 1)) { rr = lr[c]; int ga = (R16(row + x0 * 2) + R16(row + x1 * 2) + R16(row0 + x * 2) + R16(row1 + x * 2) + 2) >> 2; gv = lg[ga & 0x3ff]; bb = lb[R16(row1 + x0 * 2) & 0x3ff]; }
            else if ((yy & 1) && !(x & 1)) { bb = lb[c]; int ga = (R16(row + x0 * 2) + R16(row + x1 * 2) + R16(row0 + x * 2) + R16(row1 + x * 2) + 2) >> 2; gv = lg[ga & 0x3ff]; rr = lr[R16(row0 + x1 * 2) & 0x3ff]; }
            else { gv = lg[c]; rr = lr[R16(row0 + x * 2) & 0x3ff]; bb = lb[R16(row + x0 * 2) & 0x3ff]; }
            int Y = (66 * rr + 129 * gv + 25 * bb + 128) >> 8;
            yd[x] = c8i(Y + 16);
            if (!(x & 1) && !(yy & 1)) {
                int U = (-38 * rr - 74 * gv + 112 * bb + 128) >> 8;
                int V = (112 * rr - 94 * gv - 18 * bb + 128) >> 8;
                uvd[(x / 2) * 2] = c8i(U + 128);
                uvd[(x / 2) * 2 + 1] = c8i(V + 128);
            }
        }
    }
}

/* Aspect-preserving centre-crop geometry.  The source modes are 4:3
 * (2016x1512, 2304x1728, 1824x1368, 3104x2326) while the preview is 16:9
 * (1920x1080).  Mapping X and Y independently stretches the picture; instead
 * centre-crop the source to the output aspect ratio (keeping every sampled
 * column, cropping rows) and scale both axes by the same factor.  Crop
 * offsets and sizes are kept even so the GRBG Bayer parity of every sampled
 * pixel is preserved.  When the output is taller than the source aspect
 * (e.g. portrait), the crop is applied on width.
 * Returns (crop_x, crop_y, crop_w, crop_h) within the source bounds.  The
 * geometry is a pure function so it can be tested without capture hardware. */

static void aspect_crop(int W, int H, int OW, int OH,
                        int *crop_x, int *crop_y, int *crop_w, int *crop_h) {
    int cw = W, ch = H, cx = 0, cy = 0;
    if ((int64_t)W * OH > (int64_t)OW * H) {
        /* source is wider than the output aspect: crop width, full height */
        cw = (int)(((int64_t)H * OW + OH / 2) / OH);
        cw &= ~1;
        if (cw < 2) cw = 2;
        if (cw > W) cw = W & ~1;
        cx = ((W - cw) / 2) & ~1;
        if (cx < 0) cx = 0;
    } else if ((int64_t)W * OH < (int64_t)OW * H) {
        /* source is taller than the output aspect: crop height, full width */
        ch = (int)(((int64_t)W * OH + OW / 2) / OW);
        ch &= ~1;
        if (ch < 2) ch = 2;
        if (ch > H) ch = H & ~1;
        cy = ((H - ch) / 2) & ~1;
        if (cy < 0) cy = 0;
    }
    *crop_x = cx; *crop_y = cy; *crop_w = cw; *crop_h = ch;
}

static void demosaic_nv12_scaled(const uint8_t *s, int stride, uint8_t *d,
                                 int W, int H, int OW, int OH, int rot, int mirror) {
    uint8_t *y = d, *uv = d + (size_t)OW * OH;
    int crop_x, crop_y, crop_w, crop_h;
    if (rot == 1 || rot == 2) {
        /* Rotated roles sample through the transposed virtual grid: the
         * upright image has the source's height as width and vice versa. */
        aspect_crop(H, W, OW, OH, &crop_x, &crop_y, &crop_w, &crop_h);
    } else {
        aspect_crop(W, H, OW, OH, &crop_x, &crop_y, &crop_w, &crop_h);
    }
    for (int oy = 0; oy < OH; oy++) {
        uint8_t *yd = y + (size_t)oy * OW;
        uint8_t *uvd = uv + (size_t)(oy / 2) * OW;
        for (int ox = 0; ox < OW; ox++) {
            int oxx = mirror ? OW - 1 - ox : ox;
            int sx, sy;
            if (rot == 1) {
                /* Output x traverses source y; output y traverses reversed
                 * source x (clockwise display of the raw buffer). */
                int b = crop_y + (int)(((int64_t)oxx * crop_h) / OW);
                int a = crop_x + (int)(((int64_t)oy * crop_w) / OH);
                sx = b; sy = H - 1 - a;
            } else if (rot == 2) {
                /* Output x traverses reverse source y; output y traverses
                 * source x (counterclockwise display of the raw buffer). */
                int b = crop_y + (int)(((int64_t)oxx * crop_h) / OW);
                int a = crop_x + (int)(((int64_t)oy * crop_w) / OH);
                sx = W - 1 - b; sy = a;
            } else if (rot == 3) {
                /* 180 degrees plus independent user mirror, respecting crop. */
                sx = crop_x + crop_w - 1 - (int)(((int64_t)oxx * crop_w) / OW);
                sy = crop_y + crop_h - 1 - (int)(((int64_t)oy * crop_h) / OH);
            } else {
                sx = crop_x + (int)(((int64_t)oxx * crop_w) / OW);
                sy = crop_y + (int)(((int64_t)oy * crop_h) / OH);
            }
            if (sx >= W) sx = W - 1;
            if (sy >= H) sy = H - 1;
            if (sx < 0) sx = 0;
            if (sy < 0) sy = 0;
            int x0 = sx ? sx - 1 : sx, x1 = sx + 1 < W ? sx + 1 : sx;
            int y0 = sy ? sy - 1 : sy, y1 = sy + 1 < H ? sy + 1 : sy;
            const uint8_t *row = s + (size_t)sy * stride, *row0 = s + (size_t)y0 * stride,
                          *row1 = s + (size_t)y1 * stride;
            uint16_t c = R16(row + sx * 2) & 0x3ff;
            int rr, gv, bb;
            if (!(sy & 1) && !(sx & 1)) { gv = lg[c]; rr = lr[R16(row + x1 * 2) & 0x3ff]; bb = lb[R16(row1 + sx * 2) & 0x3ff]; }
            else if (!(sy & 1) && (sx & 1)) { rr = lr[c]; int ga = (R16(row + x0 * 2) + R16(row + x1 * 2) + R16(row0 + sx * 2) + R16(row1 + sx * 2) + 2) >> 2; gv = lg[ga & 0x3ff]; bb = lb[R16(row1 + x0 * 2) & 0x3ff]; }
            else if ((sy & 1) && !(sx & 1)) { bb = lb[c]; int ga = (R16(row + x0 * 2) + R16(row + x1 * 2) + R16(row0 + sx * 2) + R16(row1 + sx * 2) + 2) >> 2; gv = lg[ga & 0x3ff]; rr = lr[R16(row0 + x1 * 2) & 0x3ff]; }
            else { gv = lg[c]; rr = lr[R16(row0 + sx * 2) & 0x3ff]; bb = lb[R16(row + x0 * 2) & 0x3ff]; }
            int Y = (66 * rr + 129 * gv + 25 * bb + 128) >> 8;
            yd[ox] = c8i(Y + 16);
            if (!(ox & 1) && !(oy & 1)) {
                int U = (-38 * rr - 74 * gv + 112 * bb + 128) >> 8;
                int V = (112 * rr - 94 * gv - 18 * bb + 128) >> 8;
                uvd[(ox / 2) * 2] = c8i(U + 128);
                uvd[(ox / 2) * 2 + 1] = c8i(V + 128);
            }
        }
    }
}


/* Native publication: trigger-driven synchronous data-loop processing.
 * No capture, demosaic, allocation, logging or mutex waits in process(). */
static struct pw_thread_loop *pw_loop = NULL;
static struct pw_context *pw_context = NULL;
static struct pw_core *pw_core = NULL;
static struct pw_stream *pw_stream = NULL;
static struct spa_source *pw_gpu_timer = NULL;
static int pw_streaming_flag;
static int pw_need_activate = 0;   /* a consumer negotiated a format (deferred activate) */
static void pw_gpu_timer_cb(void *userdata, uint64_t expirations) {
    (void)userdata; (void)expirations;
    if (!pw_stream) return;
    /* Activate the driver stream only after a consumer negotiated a format.
     * Activating it with no consumer makes the stream queue all its buffers
     * into a graph nobody drains; they stay busy and the pool starves
     * (pw_nobuf_busy) once a consumer finally links. */
    if (__atomic_load_n(&pw_need_activate, __ATOMIC_ACQUIRE)) {
        __atomic_store_n(&pw_need_activate, 0, __ATOMIC_RELEASE);
        pw_stream_set_active(pw_stream, 1);
        return;
    }
    if (__atomic_load_n(&pw_streaming_flag, __ATOMIC_ACQUIRE)) pw_stream_trigger_process(pw_stream);
}

/* ------------------------------------------------------------------ Mission 21 GPU backend
 * The existing qualified V4L2 MMAP + AE/AWB + bounded queue code remains the
 * control plane.  With --gpu, one selected BA10 frame is uploaded to a
 * GLES2 texture (the VB2 driver is MMAP-only, so this is the measured
 * staging boundary), demosaiced/black-level/white-balanced/gamma-corrected,
 * cropped/rotated/mirrored/scaled and converted to NV12 by the Mali-G76
 * Panfrost shader pipeline.  The NV12 render targets are real linear
 * udmabuf-backed DMA-BUFs; PipeWire receives their descriptors as
 * SPA_DATA_DmaBuf without a CPU NV12 copy in the publish callback.  A
 * MemFd NV12 fallback preserves GStreamer/GTK compatibility.
 */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <GLES2/gl2ext.h>
#include <stddef.h>
#include <sys/syscall.h>
#include <linux/memfd.h>
#include <linux/fcntl.h>
#include <linux/udmabuf.h>
#include <linux/dma-buf.h>
#ifndef EGL_ALREADY_SIGNALED_KHR
#define EGL_ALREADY_SIGNALED_KHR 0x30F2
#endif
#ifndef EGL_SYNC_FENCE_KHR
#define EGL_SYNC_FENCE_KHR 0x30F9
#endif
#ifndef EGL_CONDITION_SATISFIED_KHR
#define EGL_CONDITION_SATISFIED_KHR 0x30F6
#endif
#ifndef EGL_PLATFORM_SURFACELESS_MESA
#define EGL_PLATFORM_SURFACELESS_MESA 0x31DD
#endif
#ifndef EGL_LINUX_DMA_BUF_EXT
#define EGL_LINUX_DMA_BUF_EXT 0x3270
#define EGL_LINUX_DRM_FOURCC_EXT 0x3271
#define EGL_DMA_BUF_PLANE0_FD_EXT 0x3272
#define EGL_DMA_BUF_PLANE0_OFFSET_EXT 0x3273
#define EGL_DMA_BUF_PLANE0_PITCH_EXT 0x3274
#define EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT 0x3278
#define EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT 0x3279
#endif
#ifndef DRM_FORMAT_NV12
#define DRM_FORMAT_NV12 0x3231564eu
#endif
#ifndef DRM_FORMAT_R8
#define DRM_FORMAT_R8 0x20203852u
#endif

static int gpu_enabled = 0;
static int gpu_init_done = 0;
static EGLDisplay gpu_display = EGL_NO_DISPLAY;
static EGLContext gpu_context = EGL_NO_CONTEXT;
static PFNGLEGLIMAGETARGETTEXTURE2DOESPROC gpu_image_texture;
#define GPU_RAW_TEX_N 2
static GLuint gpu_raw_tex[2], gpu_color_tex, gpu_luma_tex, gpu_chroma_tex;
static GLuint gpu_fbo_luma, gpu_fbo_chroma;
static GLuint gpu_p_color, gpu_p_luma, gpu_p_chroma, gpu_fbo_color, gpu_vbo;
/* Cached uniform locations: glGetUniformLocation walks the program's
 * symbol table; doing it per frame on the data-loop thread was pure waste. */
static GLint u_color_raw_tex, u_color_raw_sz, u_color_crop, u_color_ori, u_color_out_sz, u_color_src;
static GLint u_color_black, u_color_white, u_color_range, u_color_rg, u_color_gg, u_color_bg;
static GLint u_luma_color_tex, u_chroma_color_tex, u_chroma_out_sz;
static GLint u_color_raw_tex_g, u_color_raw_sz_g, u_color_crop_g, u_color_ori_g, u_color_out_sz_g, u_color_src_g, u_color_black_g, u_color_white_g, u_color_range_g, u_color_rg_g, u_color_gg_g, u_color_bg_g;
static int gpu_raw_w = 0, gpu_raw_h = 0, gpu_out_w = 0, gpu_out_h = 0;
static int gpu_rot = 0, gpu_mirror = 0;
static int gpu_black = 64, gpu_white = 1023;
static float gpu_rg = 1.0f, gpu_gg = 1.0f, gpu_bg = 1.0f;
static uint64_t gpu_frames = 0, gpu_copy_raw = 0, gpu_copy_pub = 0, gpu_dropped = 0;
static uint64_t gpu_upload_ns = 0, gpu_submit_ns = 0, gpu_finish_ns = 0;
static uint64_t gpu_copyns = 0, gpu_markerns = 0, gpu_aens = 0, gpu_qns = 0;
/* MemFd fallback performs CPU demosaic on the capture thread. Keep its cost
 * separate from RAW staging so a high-rate source is never promoted on the
 * strength of sensor cadence alone. */
static uint64_t memfd_demosaic_ns = 0, memfd_demosaic_frames = 0;
static uint64_t gpu_clock_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000ULL + (uint64_t)t.tv_nsec;
}
static unsigned gpu_crop_x, gpu_crop_y, gpu_crop_w, gpu_crop_h;
static int gpu_dmabuf_negotiated = 0;
static int gpu_addbuf_idx = 0;
/* Zero-copy RAW: when --dmabuf is given, each V4L2 MMAP buffer is exported
 * with VIDIOC_EXPBUF and imported into EGL as DRM_FORMAT_GR88, so the shader
 * reads the sensor RAW directly with no CPU staging copy.  The EGL import is
 * done late (first use) on the data-loop thread, which owns the EGL context. */
#define GPU_DMABUF_RAW_MAX 32
static int gpu_raw_dmabuf = 0;          /* --dmabuf requested */
static int gpu_raw_dmabuf_ok = 0;       /* all raw buffers imported */
static int gpu_raw_dmabuf_fd[GPU_DMABUF_RAW_MAX];
static uint8_t *gpu_raw_dmabuf_map[GPU_DMABUF_RAW_MAX]; /* cached dmabuf mapping for marker/AE reads */
static size_t gpu_raw_dmabuf_map_len[GPU_DMABUF_RAW_MAX];
static GLuint gpu_raw_dmabuf_tex[GPU_DMABUF_RAW_MAX];
static EGLImageKHR gpu_raw_dmabuf_img[GPU_DMABUF_RAW_MAX];
static unsigned gpu_raw_dmabuf_pitch = 0;
static int gpu_raw_dmabuf_ready = 0;    /* set on the data-loop thread */
static int gpu_raw_dmabuf_idx = -1;     /* V4L2 buffer index of current frame */
static unsigned gpu_raw_dmabuf_n = 0;
/* Pending V4L2 buffers in dmabuf mode: the driver buffer stays leased until
 * the GPU render that reads it has completed (its EGL fence signalled). */
static void *gpu_dmabuf_fence[GPU_DMABUF_RAW_MAX];
static int gpu_dmabuf_pending[GPU_DMABUF_RAW_MAX];
static struct v4l2_buffer pending_v4l2[GPU_DMABUF_RAW_MAX];
static unsigned char pending_valid[GPU_DMABUF_RAW_MAX];
static int gpu_recycle_detach_req = 0;
static int gpu_recycle_detach_ack = 0;

static GLuint gpu_p_color_gr88 = 0;
static struct { int fd; uint8_t *map; size_t size; } gpu_memfd[8];
/* Opt-in until the physical MemFd encoder path passes cadence/endurance. */
static int gpu_memfd_render = 0;
static int gpu_memfd_unguarded = 0;
static uint64_t gpu_memfd_read_ns = 0, gpu_memfd_read_frames = 0;

/* Mission 21 performance: GPU completion is tracked with a per-slot EGL/GL
 * fence instead of glFinish() on the PipeWire data-loop thread.  The render
 * is submitted asynchronously; completion is waited for on the capture thread
 * before the raw upload buffer is reused (one frame of pipelining), and the
 * fence is re-checked before the slot is handed back to the consumer. */
static uint64_t gpu_fences = 0;      /* fences created */
static uint64_t gpu_fence_waits = 0; /* waits performed */
static uint64_t gpu_fence_ns = 0;    /* total fence wait */
static int gpu_fence_supported = 0;

/* Eight fixed NV12 DMA-BUF targets imported into EGL as R8 render targets.
 * Each PipeWire output buffer owns one fixed fd; the producer only writes a
 * slot after PipeWire dequeues that buffer back from its consumer. */
#define GPUBUF_PW_N 16
#define GPUBUF_MEMFD_SLOT GPUBUF_PW_N
#define GPUBUF_N (GPUBUF_PW_N + 1)
static struct {
    int fd;
    uint8_t *map;
    unsigned pitch;
    size_t size;
    GLuint luma_tex, chroma_tex, fbo_luma, fbo_chroma;
    EGLImageKHR luma_image, chroma_image;
    uint64_t serial;
    int in_pipewire;
} gpub[GPUBUF_N];

static const char *gpu_vs =
    "attribute vec2 pos; varying highp vec2 uv; void main(void){uv=pos*0.5+0.5;gl_Position=vec4(pos,0.0,1.0);}";
/* Packed raw bytes: 2 adjacent 10-bit pixels per RGBA texel.  The shader
 * matches the qualified CPU reference: GRBG sites, 3x3 bilinear neighbours,
 * black/white stretch, WB gains, gamma-2.2 tone curve, aspect crop, rotation,
 * mirror and limited-range BT.601 NV12 coefficients. */
static const char *gpu_fs_color =
    "#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n"
    "varying highp vec2 uv; uniform sampler2D raw_tex; uniform vec2 raw_sz; uniform vec4 crop; uniform vec4 ori; uniform float black, white, range, rg, gg, bg; uniform vec2 out_sz; uniform vec2 src;\n"
    "float lin(float v){float d=clamp((v-black)/range,0.0,1.0);return pow(d,1.0/2.2);}\n"
    "float raw(highp vec2 p){p=clamp(p,vec2(0.0),vec2(raw_sz.x*2.0-1.0,raw_sz.y-1.0));float xf=floor(p.x);vec4 t=texture2D(raw_tex,(vec2(floor(xf*0.5),floor(p.y))+0.5)/raw_sz);float lo=mod(xf,2.0)<0.5?t.r:t.b;float hi=mod(xf,2.0)<0.5?t.g:t.a;return floor(lo*255.0+0.5)+256.0*floor(hi*255.0+0.5);}\n"
    "vec3 srgb(highp vec2 q){float x=floor(q.x),y=floor(q.y);float c0=raw(vec2(x,y));"
    "float l=raw(vec2(x-1.0,y)),r=raw(vec2(x+1.0,y)),u=raw(vec2(x,y-1.0)),d=raw(vec2(x,y+1.0));"
    "float ul=raw(vec2(x-1.0,y-1.0)),ur=raw(vec2(x+1.0,y-1.0)),dl=raw(vec2(x-1.0,y+1.0)),dr=raw(vec2(x+1.0,y+1.0));"
    "float rr,ggv,bb; bool xe=mod(x,2.0)<0.5; bool ye=mod(y,2.0)<0.5;"
    "if(ye&&xe){ggv=c0;rr=r;bb=d;}else if(ye){rr=c0;ggv=(l+r+u+d)*0.25;bb=dl;}else if(xe){bb=c0;ggv=(l+r+u+d)*0.25;rr=ur;}else{ggv=c0;rr=u;bb=l;}"
    "return vec3(lin(rr)*rg,lin(ggv)*gg,lin(bb)*bg);}\n"
    "void main(void){highp vec2 p=floor(uv*out_sz);highp float ox=p.x;if(ori.y>0.5)ox=out_sz.x-1.0-ox;highp float oy=p.y;"
    "highp vec2 q; if(ori.x>0.5&&ori.x<1.5){float a=crop.x+floor(ox*crop.z/out_sz.x);float b=crop.y+floor(oy*crop.w/out_sz.y);q=vec2(b,src.y-1.0-a);}"
    "else if(ori.x>1.5&&ori.x<2.5){float a=crop.x+floor(ox*crop.z/out_sz.x);float b=crop.y+floor(oy*crop.w/out_sz.y);q=vec2(src.x-1.0-b,a);}"
    "else if(ori.x>2.5){q=vec2(crop.x+crop.z-1.0-floor(ox*crop.z/out_sz.x),crop.y+crop.w-1.0-floor(oy*crop.w/out_sz.y));}"
    "else{q=vec2(crop.x+floor(ox*crop.z/out_sz.x),crop.y+floor(oy*crop.w/out_sz.y));}"
    "q=clamp(q,vec2(0.0),src-1.0);gl_FragColor=vec4(srgb(q),1.0);}";
/* Zero-copy RAW variant: the CSIS V4L2 buffer is exported with
 * VIDIOC_EXPBUF and imported as DRM_FORMAT_GR88, so every texel is one RAW10
 * pixel (R = low byte, G = high byte, little-endian).  Same demosaic maths,
 * but 'raw(p)' reads one texel directly instead of unpacking two pixels from
 * an RGBA texel. */
static const char *gpu_fs_color_gr88 =
    "#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n"
    "varying highp vec2 uv; uniform sampler2D raw_tex; uniform vec2 raw_sz; uniform vec4 crop; uniform vec4 ori; uniform float black, white, range, rg, gg, bg; uniform vec2 out_sz; uniform vec2 src;\n"
    "float lin(float v){float d=clamp((v-black)/range,0.0,1.0);return pow(d,1.0/2.2);}\n"
    "float raw(highp vec2 p){p=clamp(p,vec2(0.0),raw_sz-1.0);vec4 t=texture2D(raw_tex,(vec2(floor(p.x),floor(p.y))+0.5)/raw_sz);return floor(t.r*255.0+0.5)+256.0*floor(t.g*255.0+0.5);}\n"
    "vec3 srgb(highp vec2 q){float x=floor(q.x),y=floor(q.y);float c0=raw(vec2(x,y));"
    "float l=raw(vec2(x-1.0,y)),r=raw(vec2(x+1.0,y)),u=raw(vec2(x,y-1.0)),d=raw(vec2(x,y+1.0));"
    "float ul=raw(vec2(x-1.0,y-1.0)),ur=raw(vec2(x+1.0,y-1.0)),dl=raw(vec2(x-1.0,y+1.0)),dr=raw(vec2(x+1.0,y+1.0));"
    "float rr,ggv,bb; bool xe=mod(x,2.0)<0.5; bool ye=mod(y,2.0)<0.5;"
    "if(ye&&xe){ggv=c0;rr=r;bb=d;}else if(ye){rr=c0;ggv=(l+r+u+d)*0.25;bb=dl;}else if(xe){bb=c0;ggv=(l+r+u+d)*0.25;rr=ur;}else{ggv=c0;rr=u;bb=l;}"
    "return vec3(lin(rr)*rg,lin(ggv)*gg,lin(bb)*bg);}\n"
    "void main(void){highp vec2 p=floor(uv*out_sz);highp float ox=p.x;if(ori.y>0.5)ox=out_sz.x-1.0-ox;highp float oy=p.y;"
    "highp vec2 q; if(ori.x>0.5&&ori.x<1.5){float a=crop.x+floor(ox*crop.z/out_sz.x);float b=crop.y+floor(oy*crop.w/out_sz.y);q=vec2(b,src.y-1.0-a);}"
    "else if(ori.x>1.5&&ori.x<2.5){float a=crop.x+floor(ox*crop.z/out_sz.x);float b=crop.y+floor(oy*crop.w/out_sz.y);q=vec2(src.x-1.0-b,a);}"
    "else if(ori.x>2.5){q=vec2(crop.x+crop.z-1.0-floor(ox*crop.z/out_sz.x),crop.y+crop.w-1.0-floor(oy*crop.w/out_sz.y));}"
    "else{q=vec2(crop.x+floor(ox*crop.z/out_sz.x),crop.y+floor(oy*crop.w/out_sz.y));}"
    "q=clamp(q,vec2(0.0),src-1.0);gl_FragColor=vec4(srgb(q),1.0);}";
static const char *gpu_fs_luma =
    "precision highp float;varying highp vec2 uv;uniform sampler2D color_tex;void main(void){vec3 c=texture2D(color_tex,uv).rgb;float Y=(66.0*c.r+129.0*c.g+25.0*c.b)/256.0;gl_FragColor=vec4(clamp(Y+16.0/255.0,0.0,1.0));}";
static const char *gpu_fs_chroma =
    /* The imported chroma plane is R8 with one byte per fragment.  Render
     * full pitch and select U/V by byte parity to produce actual NV12. */
    "precision highp float;uniform sampler2D color_tex;uniform vec2 out_sz;void main(void){float x=floor(gl_FragCoord.x-0.5);float y=floor(gl_FragCoord.y-0.5);vec2 p=(vec2(floor(x*0.5)*2.0+1.0,y*2.0+1.0))/out_sz;vec3 c=texture2D(color_tex,p).rgb;float U=(-38.0*c.r-74.0*c.g+112.0*c.b)/256.0;float V=(112.0*c.r-94.0*c.g-18.0*c.b)/256.0;float v=mod(x,2.0)<0.5?U+128.0/255.0:V+128.0/255.0;gl_FragColor=vec4(clamp(v,0.0,1.0));}";

static GLuint gpu_shader(GLenum t,const char*s){
    GLuint x=glCreateShader(t);glShaderSource(x,1,&s,NULL);glCompileShader(x);
    GLint ok=0;glGetShaderiv(x,GL_COMPILE_STATUS,&ok);
    if(!ok){char b[2048]={0};glGetShaderInfoLog(x,sizeof(b)-1,NULL,b);fprintf(stderr,"gpu shader error: %s\\n",b);glDeleteShader(x);return 0;}return x;
}
static GLuint gpu_program(const char*fs){
    GLuint v=gpu_shader(GL_VERTEX_SHADER,gpu_vs),f=gpu_shader(GL_FRAGMENT_SHADER,fs);
    if(!v||!f){if(v)glDeleteShader(v);if(f)glDeleteShader(f);return 0;}
    GLuint p=glCreateProgram();glAttachShader(p,v);glAttachShader(p,f);glBindAttribLocation(p,0,"pos");glLinkProgram(p);
    GLint ok=0;glGetProgramiv(p,GL_LINK_STATUS,&ok);glDeleteShader(v);glDeleteShader(f);
    if(!ok){char b[2048]={0};glGetProgramInfoLog(p,sizeof(b)-1,NULL,b);fprintf(stderr,"gpu link error: %s\\n",b);glDeleteProgram(p);return 0;}return p;
}
static PFNEGLCREATEIMAGEKHRPROC gpu_create_image;
static PFNEGLCREATESYNCKHRPROC eglCreateSyncKHR;
static PFNEGLDESTROYSYNCKHRPROC eglDestroySyncKHR;
static PFNEGLDESTROYIMAGEKHRPROC eglDestroyImageKHR;
static PFNEGLCLIENTWAITSYNCKHRPROC eglClientWaitSyncKHR;
static PFNEGLGETSYNCATTRIBKHRPROC eglGetSyncAttribKHR;
static int gpu_dmabuf_alloc(unsigned w,unsigned h,unsigned*pitch,size_t*size,uint8_t**map){
    long pg=sysconf(_SC_PAGESIZE);if(pg<=0)return -1;
    *pitch=(w+63)&~63u;*size=((size_t)(*pitch)*h+pg-1)/pg*pg;
    int m=syscall(SYS_memfd_create,"nuxel-camera-gpu",MFD_CLOEXEC|MFD_ALLOW_SEALING);if(m<0)return -1;
    if(ftruncate(m,(off_t)*size)||fcntl(m,F_ADD_SEALS,F_SEAL_SHRINK|F_SEAL_GROW|F_SEAL_SEAL)){close(m);return -1;}
    int u=open("/dev/udmabuf",O_RDWR|O_CLOEXEC);if(u<0){close(m);return -1;}
    struct udmabuf_create req={.memfd=(uint32_t)m,.flags=UDMABUF_FLAGS_CLOEXEC,.size=*size};
    int fd=ioctl(u,UDMABUF_CREATE,&req);int e=errno;close(u);if(fd<0){close(m);errno=e;return -1;}
    if(map){*map=mmap(NULL,*size,PROT_READ|PROT_WRITE,MAP_SHARED,m,0);if(*map==MAP_FAILED){*map=NULL;close(fd);close(m);return -1;}}
    close(m);return fd;
}
static EGLImageKHR gpu_import_r8(int fd,unsigned w,unsigned h,unsigned pitch,unsigned offset){
    EGLint attrs[]={EGL_WIDTH,(EGLint)w,EGL_HEIGHT,(EGLint)h,
        EGL_LINUX_DRM_FOURCC_EXT,(EGLint)DRM_FORMAT_R8,
        EGL_DMA_BUF_PLANE0_FD_EXT,fd,EGL_DMA_BUF_PLANE0_OFFSET_EXT,(EGLint)offset,
        EGL_DMA_BUF_PLANE0_PITCH_EXT,(EGLint)pitch,
        EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT,0,EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT,0,EGL_NONE};
    if (!gpu_create_image) gpu_create_image=(PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
    if (!gpu_create_image) return EGL_NO_IMAGE_KHR;
    return gpu_create_image(gpu_display,EGL_NO_CONTEXT,EGL_LINUX_DMA_BUF_EXT,NULL,attrs);
}
static int gpu_init_backend(int rw,int rh,int ow,int oh,int rotation,int mirror_mode,int black,int white,double r,double g,double b){
    /* The kbase EGL loader (Panfrost over /dev/mali0) is armed through
     * MESA_KBASE_NODE.  Set it here when the node exists so the accelerated
     * backend does not depend on a caller-provided environment. */
    if (getenv("MESA_KBASE_NODE") == NULL && access("/dev/mali0", R_OK | W_OK) == 0)
        setenv("MESA_KBASE_NODE", "/dev/mali0", 1);
    gpu_raw_w=rw;gpu_raw_h=rh;gpu_out_w=ow;gpu_out_h=oh;gpu_rot=rotation;gpu_mirror=mirror_mode;
    gpu_black=black;gpu_white=white;gpu_rg=(float)r;gpu_gg=(float)g;gpu_bg=(float)b;
    if(rotation==1||rotation==2)aspect_crop(rh,rw,ow,oh,(int*)&gpu_crop_x,(int*)&gpu_crop_y,(int*)&gpu_crop_w,(int*)&gpu_crop_h);
    else aspect_crop(rw,rh,ow,oh,(int*)&gpu_crop_x,(int*)&gpu_crop_y,(int*)&gpu_crop_w,(int*)&gpu_crop_h);
    PFNEGLGETPLATFORMDISPLAYEXTPROC gpd=(PFNEGLGETPLATFORMDISPLAYEXTPROC)eglGetProcAddress("eglGetPlatformDisplayEXT");
    if(!gpd)return -1;
    gpu_display=gpd(EGL_PLATFORM_SURFACELESS_MESA,EGL_DEFAULT_DISPLAY,NULL);
    if(gpu_display==EGL_NO_DISPLAY||!eglInitialize(gpu_display,NULL,NULL)||!eglBindAPI(EGL_OPENGL_ES_API))return -1;
    EGLConfig cfg=EGL_NO_CONFIG_KHR;EGLint n=0;
    EGLint ca[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_NONE};
    eglChooseConfig(gpu_display,ca,&cfg,1,&n);
    EGLint ctxa[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};
    gpu_context=eglCreateContext(gpu_display,cfg,EGL_NO_CONTEXT,ctxa);
    if(gpu_context==EGL_NO_CONTEXT||!eglMakeCurrent(gpu_display,EGL_NO_SURFACE,EGL_NO_SURFACE,gpu_context))return -1;
    gpu_image_texture=(PFNGLEGLIMAGETARGETTEXTURE2DOESPROC)eglGetProcAddress("glEGLImageTargetTexture2DOES");
    if(!gpu_image_texture)return -1;
    const char *ren=(const char*)glGetString(GL_RENDERER);
    if(!ren||!strstr(ren,"Mali-G76")||!strstr(ren,"Panfrost")){
        fprintf(stderr,"gpu backend unavailable: %s\\n",ren?ren:"NULL");return -1;
    }
    gpu_p_color=gpu_program(gpu_fs_color);gpu_p_luma=gpu_program(gpu_fs_luma);gpu_p_chroma=gpu_program(gpu_fs_chroma);
    gpu_p_color_gr88=gpu_program(gpu_fs_color_gr88);
    if(!gpu_p_color||!gpu_p_luma||!gpu_p_chroma||!gpu_p_color_gr88)return -1;
    u_color_raw_tex=glGetUniformLocation(gpu_p_color,"raw_tex");
    u_color_raw_sz=glGetUniformLocation(gpu_p_color,"raw_sz");
    u_color_crop=glGetUniformLocation(gpu_p_color,"crop");
    u_color_ori=glGetUniformLocation(gpu_p_color,"ori");
    u_color_out_sz=glGetUniformLocation(gpu_p_color,"out_sz");
    u_color_src=glGetUniformLocation(gpu_p_color,"src");
    u_color_raw_tex_g=glGetUniformLocation(gpu_p_color_gr88,"raw_tex");
    u_color_raw_sz_g=glGetUniformLocation(gpu_p_color_gr88,"raw_sz");
    u_color_crop_g=glGetUniformLocation(gpu_p_color_gr88,"crop");
    u_color_ori_g=glGetUniformLocation(gpu_p_color_gr88,"ori");
    u_color_out_sz_g=glGetUniformLocation(gpu_p_color_gr88,"out_sz");
    u_color_src_g=glGetUniformLocation(gpu_p_color_gr88,"src");
    u_color_black_g=glGetUniformLocation(gpu_p_color_gr88,"black");
    u_color_white_g=glGetUniformLocation(gpu_p_color_gr88,"white");
    u_color_range_g=glGetUniformLocation(gpu_p_color_gr88,"range");
    u_color_rg_g=glGetUniformLocation(gpu_p_color_gr88,"rg");
    u_color_gg_g=glGetUniformLocation(gpu_p_color_gr88,"gg");
    u_color_bg_g=glGetUniformLocation(gpu_p_color_gr88,"bg");
    u_color_black=glGetUniformLocation(gpu_p_color,"black");
    u_color_white=glGetUniformLocation(gpu_p_color,"white");
    u_color_range=glGetUniformLocation(gpu_p_color,"range");
    u_color_rg=glGetUniformLocation(gpu_p_color,"rg");
    u_color_gg=glGetUniformLocation(gpu_p_color,"gg");
    u_color_bg=glGetUniformLocation(gpu_p_color,"bg");
    u_luma_color_tex=glGetUniformLocation(gpu_p_luma,"color_tex");
    u_chroma_color_tex=glGetUniformLocation(gpu_p_chroma,"color_tex");
    u_chroma_out_sz=glGetUniformLocation(gpu_p_chroma,"out_sz");
    /* Probe for EGL fence support (EGL_KHR_fence_sync): the production path
     * uses fences instead of glFinish when available. */
    {
        const char *exts=(const char*)eglQueryString(gpu_display,EGL_EXTENSIONS);
        eglCreateSyncKHR=(PFNEGLCREATESYNCKHRPROC)eglGetProcAddress("eglCreateSyncKHR");
        eglDestroySyncKHR=(PFNEGLDESTROYSYNCKHRPROC)eglGetProcAddress("eglDestroySyncKHR");
        eglDestroyImageKHR=(PFNEGLDESTROYIMAGEKHRPROC)eglGetProcAddress("eglDestroyImageKHR");
        eglClientWaitSyncKHR=(PFNEGLCLIENTWAITSYNCKHRPROC)eglGetProcAddress("eglClientWaitSyncKHR");
        eglGetSyncAttribKHR=(PFNEGLGETSYNCATTRIBKHRPROC)eglGetProcAddress("eglGetSyncAttribKHR");
        gpu_fence_supported = (exts && strstr(exts,"EGL_KHR_fence_sync") &&
                               eglCreateSyncKHR && eglDestroySyncKHR && eglClientWaitSyncKHR);
        fprintf(stderr,"camera-gpu: fence_sync=%s\n", gpu_fence_supported?"EGL_KHR_fence_sync":"none(glFinish)");
    }
    /* BA10 has two bytes per source pixel.  Upload it as a width=2*raw_w
     * single-component texture; no RGBA expansion and no out-of-bounds read. */
    glGenTextures(GPU_RAW_TEX_N,gpu_raw_tex);
    for (int ti = 0; ti < GPU_RAW_TEX_N; ti++) {
        glBindTexture(GL_TEXTURE_2D,gpu_raw_tex[ti]);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,rw/2,rh,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
    }
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    GLuint tc=0;glGenTextures(1,&tc);glBindTexture(GL_TEXTURE_2D,tc);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,ow,oh,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);gpu_color_tex=tc;
    glGenFramebuffers(1,&gpu_fbo_color);glBindFramebuffer(GL_FRAMEBUFFER,gpu_fbo_color);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,gpu_color_tex,0);
    if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE)return -1;
    glGenTextures(1,&gpu_luma_tex);glBindTexture(GL_TEXTURE_2D,gpu_luma_tex);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,ow,oh,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
    glGenTextures(1,&gpu_chroma_tex);glBindTexture(GL_TEXTURE_2D,gpu_chroma_tex);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,ow/2,oh/2,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
    glGenFramebuffers(1,&gpu_fbo_luma);glBindFramebuffer(GL_FRAMEBUFFER,gpu_fbo_luma);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,gpu_luma_tex,0);
    if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE)return -1;
    glGenFramebuffers(1,&gpu_fbo_chroma);glBindFramebuffer(GL_FRAMEBUFFER,gpu_fbo_chroma);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,gpu_chroma_tex,0);
    if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE)return -1;
    glDisable(GL_DITHER);
    { static const GLfloat v[]={-1,-1,1,-1,-1,1,1,1}; glGenBuffers(1,&gpu_vbo); glBindBuffer(GL_ARRAY_BUFFER,gpu_vbo); glBufferData(GL_ARRAY_BUFFER,sizeof(v),v,GL_STATIC_DRAW); }
    unsigned ch=(unsigned)((oh+1)/2); /* NV12 shares one contiguous block; strand at luma pitch */
    for(int i=0;i<GPUBUF_N;i++){
        uint8_t *map=NULL;gpub[i].fd=gpu_dmabuf_alloc(ow,oh+ch,&gpub[i].pitch,&gpub[i].size,
                                                        i == GPUBUF_MEMFD_SLOT ? &map : NULL);
        if(gpub[i].fd<0){fprintf(stderr,"gpu dmabuf alloc failed: %s\\n",strerror(errno));return -1;}
        gpub[i].map=map;
        gpub[i].luma_image=gpu_import_r8(gpub[i].fd,ow,oh,gpub[i].pitch,0);
        gpub[i].chroma_image=gpu_import_r8(gpub[i].fd,ow,ch,gpub[i].pitch,(unsigned)(gpub[i].pitch*oh));
        if(gpub[i].luma_image==EGL_NO_IMAGE_KHR||gpub[i].chroma_image==EGL_NO_IMAGE_KHR){fprintf(stderr,"gpu dmabuf EGL import failed\\n");return -1;}
        glGenTextures(1,&gpub[i].luma_tex);glBindTexture(GL_TEXTURE_2D,gpub[i].luma_tex);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
        gpu_image_texture(GL_TEXTURE_2D,gpub[i].luma_image);
        glGenTextures(1,&gpub[i].chroma_tex);glBindTexture(GL_TEXTURE_2D,gpub[i].chroma_tex);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
        gpu_image_texture(GL_TEXTURE_2D,gpub[i].chroma_image);
        glGenFramebuffers(1,&gpub[i].fbo_luma); glBindFramebuffer(GL_FRAMEBUFFER,gpub[i].fbo_luma);
        glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,gpub[i].luma_tex,0);
        if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE){fprintf(stderr,"gpu luma fbo incomplete 0x%x\\n",glCheckFramebufferStatus(GL_FRAMEBUFFER));return -1;}
        glGenFramebuffers(1,&gpub[i].fbo_chroma); glBindFramebuffer(GL_FRAMEBUFFER,gpub[i].fbo_chroma);
        glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,gpub[i].chroma_tex,0);
        if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE){fprintf(stderr,"gpu chroma fbo incomplete 0x%x\\n",glCheckFramebufferStatus(GL_FRAMEBUFFER));return -1;}
        if(glGetError()!=GL_NO_ERROR){fprintf(stderr,"gpu dmabuf texture import failed\\n");return -1;}
        gpub[i].serial=0;gpub[i].in_pipewire=0;
    }
    (void)eglMakeCurrent(gpu_display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
    fprintf(stderr,"camera-gpu: renderer=%s backend=Mali-G76/Panfrost-shader-ISP dmabuf=nv12 crop=%u,%u,%ux%u\\n",
            ren,gpu_crop_x,gpu_crop_y,gpu_crop_w,gpu_crop_h);
    gpu_init_done=1;return 0;
}
static void gpu_draw(GLuint p){
    glBindBuffer(GL_ARRAY_BUFFER,gpu_vbo);
    glUseProgram(p);glEnableVertexAttribArray(0);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,0,0);glDrawArrays(GL_TRIANGLE_STRIP,0,4);
}
static void *gpu_rawtex_fence[GPU_RAW_TEX_N] = { NULL, NULL };
static int gpu_last_raw_ti = 0;      /* raw texture of the last submitted render */
static int gpu_fence_wait(void *fence, uint64_t timeout_ns);
static void gpu_fence_destroy(void *fence);
static void *gpu_fence_create(void);
/* Render one frame into gpub[sel] from raw.  The data-loop thread owns the
 * EGL context, so it performs both the upload and the draws.  Two raw
 * textures alternate so the upload for frame N never has to wait for the
 * render of frame N-1 to finish reading the texture it used.  No glFinish
 * here: completion is tracked by a fence created by the caller. */
static int gpu_render_slot(const uint8_t *raw, uint64_t serial, int64_t pts, int sel) {
    if (!gpu_init_done || sel < 0 || sel >= GPUBUF_N) return -1;
    static int raw_ti = 0;
    int ti = raw_ti;
    if (gpu_rawtex_fence[ti]) {
        gpu_fence_wait(gpu_rawtex_fence[ti], 2000000000ULL);
        gpu_fence_destroy(gpu_rawtex_fence[ti]);
        gpu_rawtex_fence[ti] = NULL;
    }
    uint64_t start = gpu_clock_ns();
    gpu_copy_raw++;
    glBindTexture(GL_TEXTURE_2D, gpu_raw_tex[ti]);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, gpu_raw_w/2, gpu_raw_h, GL_RGBA, GL_UNSIGNED_BYTE, raw);
    gpu_upload_ns += gpu_clock_ns() - start;
    gpu_last_raw_ti = ti;
    raw_ti = ti ^ 1;
    uint64_t rstart = gpu_clock_ns();
    glBindFramebuffer(GL_FRAMEBUFFER,gpu_fbo_color);glViewport(0,0,gpu_out_w,gpu_out_h);
    glUseProgram(gpu_p_color);
    glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,gpu_raw_tex[ti]);
    glUniform1i(u_color_raw_tex,0);
    glUniform2f(u_color_raw_sz,gpu_raw_w/2,gpu_raw_h);
    glUniform4f(u_color_crop,gpu_crop_x,gpu_crop_y,gpu_crop_w,gpu_crop_h);
    glUniform4f(u_color_ori,gpu_rot,gpu_mirror,0,0);
    glUniform1f(u_color_black,gpu_black);
    glUniform1f(u_color_white,gpu_white);
    glUniform1f(u_color_range,gpu_white-gpu_black>0?gpu_white-gpu_black:1);
    glUniform1f(u_color_rg,gpu_rg);
    glUniform1f(u_color_gg,gpu_gg);
    glUniform1f(u_color_bg,gpu_bg);
    glUniform2f(u_color_out_sz,gpu_out_w,gpu_out_h);
    glUniform2f(u_color_src,gpu_raw_w,gpu_raw_h);
    gpu_draw(gpu_p_color);
    glBindFramebuffer(GL_FRAMEBUFFER,gpub[sel].fbo_luma);glViewport(0,0,gpu_out_w,gpu_out_h);
    glUseProgram(gpu_p_luma);glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,gpu_color_tex);
    glUniform1i(u_luma_color_tex,0);gpu_draw(gpu_p_luma);
    glBindFramebuffer(GL_FRAMEBUFFER,gpub[sel].fbo_chroma);glViewport(0,0,gpu_out_w,(gpu_out_h+1)/2);
    glUseProgram(gpu_p_chroma);glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,gpu_color_tex);
    glUniform1i(u_chroma_color_tex,0);
    glUniform2f(u_chroma_out_sz,gpu_out_w,gpu_out_h);
    gpu_draw(gpu_p_chroma);
    gpu_submit_ns += gpu_clock_ns() - rstart;
    gpub[sel].serial=serial; gpu_frames++;
    (void)pts;
    return 0;
}
/* Lazily import the exported V4L2 RAW buffer fd as DRM_FORMAT_GR88 into a GL
 * texture (once per V4L2 buffer index).  Runs on the data-loop thread, which
 * owns the EGL context.  Returns the texture or 0 on failure. */
static EGLImageKHR gpu_import_gr88(int fd, unsigned w, unsigned h, unsigned pitch) {
    EGLint attrs[]={EGL_WIDTH,(EGLint)w,EGL_HEIGHT,(EGLint)h,
        EGL_LINUX_DRM_FOURCC_EXT,0x38385247 /* DRM_FORMAT_GR88 */,
        EGL_DMA_BUF_PLANE0_FD_EXT,fd,EGL_DMA_BUF_PLANE0_OFFSET_EXT,0,
        EGL_DMA_BUF_PLANE0_PITCH_EXT,(EGLint)pitch,
        EGL_DMA_BUF_PLANE0_MODIFIER_LO_EXT,0,EGL_DMA_BUF_PLANE0_MODIFIER_HI_EXT,0,EGL_NONE};
    if (!gpu_create_image) gpu_create_image=(PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
    if (!gpu_create_image) return EGL_NO_IMAGE_KHR;
    return gpu_create_image(gpu_display, EGL_NO_CONTEXT, EGL_LINUX_DMA_BUF_EXT, NULL, attrs);
}
static int gpu_dmabuf_import(int idx) {
    if (idx < 0 || (unsigned)idx >= gpu_raw_dmabuf_n) return -1;
    if (gpu_raw_dmabuf_tex[idx]) return 0;
    int fd = gpu_raw_dmabuf_fd[idx];
    if (fd < 0) return -1;
    EGLImageKHR img = gpu_import_gr88(fd, (unsigned)gpu_raw_w, (unsigned)gpu_raw_h, gpu_raw_dmabuf_pitch);
    if (img == EGL_NO_IMAGE_KHR) { fprintf(stderr, "camera-gpu: GR88 EGL import failed idx=%d err=0x%x\n", idx, eglGetError()); return -1; }
    GLuint tex = 0;
    glGenTextures(1, &tex); glBindTexture(GL_TEXTURE_2D, tex);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    gpu_image_texture(GL_TEXTURE_2D, img);
    if (glGetError() != GL_NO_ERROR) { fprintf(stderr, "camera-gpu: GR88 glEGLImageTargetTexture2DOES failed idx=%d\n", idx); glDeleteTextures(1,&tex); eglDestroyImageKHR(gpu_display,img); return -1; }
    gpu_raw_dmabuf_img[idx] = img; gpu_raw_dmabuf_tex[idx] = tex;
    return 0;
}
/* Zero-copy render: read the V4L2 RAW dmabuf directly (GR88) with no CPU
 * upload.  Same camera geometry and NV12 target slots as gpu_render_slot. */
static int gpu_render_slot_dmabuf(int v4l2_idx, uint64_t serial, int64_t pts, int sel) {
    if (!gpu_init_done || sel < 0 || sel >= GPUBUF_N) return -1;
    if (gpu_dmabuf_import(v4l2_idx) != 0) return -1;
    uint64_t rstart = gpu_clock_ns();
    glBindFramebuffer(GL_FRAMEBUFFER, gpu_fbo_color); glViewport(0,0,gpu_out_w,gpu_out_h);
    glUseProgram(gpu_p_color_gr88);
    glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, gpu_raw_dmabuf_tex[v4l2_idx]);
    glUniform1i(u_color_raw_tex_g, 0);
    glUniform2f(u_color_raw_sz_g, gpu_raw_w, gpu_raw_h);
    glUniform4f(u_color_crop_g, gpu_crop_x, gpu_crop_y, gpu_crop_w, gpu_crop_h);
    glUniform4f(u_color_ori_g, gpu_rot, gpu_mirror, 0, 0);
    glUniform1f(u_color_black_g, gpu_black);
    glUniform1f(u_color_white_g, gpu_white);
    glUniform1f(u_color_range_g, gpu_white-gpu_black>0?gpu_white-gpu_black:1);
    glUniform1f(u_color_rg_g, gpu_rg);
    glUniform1f(u_color_gg_g, gpu_gg);
    glUniform1f(u_color_bg_g, gpu_bg);
    glUniform2f(u_color_out_sz_g, gpu_out_w, gpu_out_h);
    glUniform2f(u_color_src_g, gpu_raw_w, gpu_raw_h);
    gpu_draw(gpu_p_color_gr88);
    glBindFramebuffer(GL_FRAMEBUFFER, gpub[sel].fbo_luma); glViewport(0,0,gpu_out_w,gpu_out_h);
    glUseProgram(gpu_p_luma); glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, gpu_color_tex);
    glUniform1i(u_luma_color_tex, 0); gpu_draw(gpu_p_luma);
    glBindFramebuffer(GL_FRAMEBUFFER, gpub[sel].fbo_chroma); glViewport(0,0,gpu_out_w,(gpu_out_h+1)/2);
    glUseProgram(gpu_p_chroma); glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, gpu_color_tex);
    glUniform1i(u_chroma_color_tex, 0);
    glUniform2f(u_chroma_out_sz, gpu_out_w, gpu_out_h);
    gpu_draw(gpu_p_chroma);
    gpu_submit_ns += gpu_clock_ns() - rstart;
    gpub[sel].serial = serial; gpu_frames++;
    (void)pts;
    return 0;
}
/* Create a fence for the work just submitted on the current context.  The
 * caller (data-loop thread) returns to PipeWire immediately; the capture
 * thread waits for this fence before it replaces the raw texture or reuses
 * the slot, so the consumer never sees a partially-rendered frame. */
static void *gpu_fence_create(void) {
    if (gpu_fence_supported) {
        void *s = (void *)eglCreateSyncKHR(gpu_display, EGL_SYNC_FENCE_KHR, NULL);
        if (s && s != EGL_NO_SYNC_KHR) { gpu_fences++; return s; }
    }
    return NULL;
}
static int gpu_fence_wait(void *fence, uint64_t timeout_ns) {
    if (!fence) return 1;
    uint64_t start = gpu_clock_ns();
    gpu_fence_waits++;
    EGLint r = eglClientWaitSyncKHR(gpu_display, (EGLSyncKHR)fence, 0, timeout_ns);
    gpu_fence_ns += gpu_clock_ns() - start;
    return (r == EGL_CONDITION_SATISFIED_KHR || r == EGL_ALREADY_SIGNALED_KHR) ? 0 : -1;
}
static void gpu_fence_destroy(void *fence) {
    if (fence) eglDestroySyncKHR(gpu_display, (EGLSyncKHR)fence);
}
/* Legacy synchronous completion used only when EGL fences are unavailable. */
static int gpu_finish_frame(int slot){
    (void)slot;
    if (gpu_fence_supported) {
        void *f = gpu_fence_create();
        if (f) { int r = gpu_fence_wait(f, 1000000000ULL); gpu_fence_destroy(f); if (r != 0) { gpu_dropped++; return -1; } }
        return glGetError()==GL_NO_ERROR?0:(gpu_dropped++, -1);
    }
    uint64_t start = gpu_clock_ns();
    glFinish();
    gpu_finish_ns += gpu_clock_ns() - start;
    GLenum e = glGetError();
    if(e!=GL_NO_ERROR){fprintf(stderr, "camera-gpu: gl error 0x%x\n", e); gpu_dropped++;return -1;}
    return 0;
}
/* Drain the shared-fence and destroy it (called on the capture thread and
 * at teardown).  Safe to call repeatedly. */
static void gpu_drain_fence(void) {
    /* Only safe on the EGL-context-owning data-loop thread.  The publisher
     * stop path runs after the loop stops; retire everything from the loop
     * beforehand (see gpu_retire_fences called from pw_on_process). */
}
/* Reap dmabuf-mode V4L2 buffers whose GPU render fence has signalled, and
 * requeue them to the driver.  Called on the capture thread each iteration. */
/* The data-loop thread (which owns the EGL context) marks a V4L2 buffer's
 * render complete by clearing gpu_dmabuf_pending[i]; the capture thread only
 * requeues those buffers.  EGL sync objects are never touched off the
 * context-owning thread (Mesa dri2 corrupts the heap otherwise). */
static void gpu_dmabuf_reap(int fd, struct v4l2_buffer *pending_buf, unsigned char *queued) {
    for (int i = 0; i < GPU_DMABUF_RAW_MAX; i++) {
        if (!pending_valid[i]) continue;
        if (__atomic_load_n(&gpu_dmabuf_pending[i], __ATOMIC_ACQUIRE) != 0) continue;
        if (__atomic_load_n(&marker_hold_idx, __ATOMIC_ACQUIRE) == i) continue; /* hash in progress */
        pending_valid[i] = 0;
        if (pending_buf && fd >= 0) {
            struct v4l2_buffer q = pending_buf[i];
            q.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; q.memory = V4L2_MEMORY_MMAP;
            if (ioctl(fd, VIDIOC_QBUF, &q) == 0) queued[i] = 1;
        }
    }
}
/* Called on the data-loop thread (EGL context current): retire completed
 * render fences and release the matching V4L2 buffers back to the capture
 * thread. */
static void gpu_retire_fences(void) {
    for (int i = 0; i < GPU_DMABUF_RAW_MAX; i++) {
        void *f = gpu_dmabuf_fence[i];
        if (!f) continue;
        EGLint r = eglClientWaitSyncKHR(gpu_display, (EGLSyncKHR)f, 0, 0);
        if (r == EGL_TIMEOUT_EXPIRED_KHR) continue;
        gpu_fence_destroy(f);
        gpu_dmabuf_fence[i] = NULL;
        __atomic_store_n(&gpu_dmabuf_pending[i], 0, __ATOMIC_RELEASE);
    }
}
/* A RAW buffer consumed by the CPU fallback has no EGL fence.  Release it
 * only after the CPU read has finished; the capture thread will requeue it
 * once the integrity-marker worker has also released its reference. */
static void gpu_release_cpu_raw(int idx) {
    if (idx >= 0 && idx < GPU_DMABUF_RAW_MAX)
        __atomic_store_n(&gpu_dmabuf_pending[idx], 0, __ATOMIC_RELEASE);
}
static void gpu_release_slot(int slot){if(slot>=0&&slot<GPUBUF_N)__atomic_store_n(&gpub[slot].in_pipewire,0,__ATOMIC_RELEASE);}
static struct spa_hook pw_stream_listener;

/* Single capture-thread producer, single RT callback consumer. A slot is
 * immutable from release-publishing head until acquire-observing tail. */
#define PUB_SLOTS 8
static uint8_t *pub_frame;
static size_t pub_size;
static uint64_t pub_sequences[PUB_SLOTS];
static int64_t pub_times[PUB_SLOTS];
static unsigned pub_head, pub_tail;
static uint64_t pub_full, pub_inactive, pub_stale;
static unsigned pub_active, pub_generation;
static unsigned pub_generations[PUB_SLOTS];
static int pub_ow = 1920, pub_oh = 1080;
static int pub_fps_num = 30;   /* output cadence numerator (front_aux: 24) */
static uint64_t pub_nobuf = 0;            /* triggers where no pw_buffer was available */
static uint64_t pub_nobuf_busy = 0;       /* consumer still owns the buffer */
static uint64_t pub_nobuf_empty = 0;      /* ... because the pool was empty */
static uint64_t pub_queued = 0;           /* pw_buffers successfully queued */
static uint64_t pub_triggers = 0;

static void pw_on_state_changed(void *userdata, enum pw_stream_state old,
                                enum pw_stream_state state, const char *error) {
    (void)userdata; (void)old;
    if (gpu_enabled) fprintf(stderr, "camera-gpu: state %d -> %d %s\n", old, state, error ? error : "");
    if (state == PW_STREAM_STATE_STREAMING) {
        __atomic_add_fetch(&pub_generation, 1, __ATOMIC_RELEASE);
        __atomic_store_n(&pub_active, 1, __ATOMIC_RELEASE);
        __atomic_store_n(&pw_streaming_flag, 1, __ATOMIC_RELEASE);
        /* wait for producer to queue */
    } else { __atomic_store_n(&pub_active, 0, __ATOMIC_RELEASE); __atomic_store_n(&pw_streaming_flag, 0, __ATOMIC_RELEASE); }
    if (state == PW_STREAM_STATE_ERROR && error)
        fprintf(stderr, "pw_stream error: %s\n", error);
    if (gpu_enabled && state == PW_STREAM_STATE_ERROR) fprintf(stderr, "camera-gpu: pw state error: %s\n", error ? error : "unknown");
}

/* Negotiate the buffer contract after the consumer picks the NV12 format:
 * 8 buffers (the count the working graph used), a single contiguous block
 * holding the whole NV12 frame (odd rows of 4:2:0 packed after the Y plane,
 * as negotiated with pipewiresrc;
 * both planes share one contiguous data block. */
static void pw_on_param_changed(void *userdata, uint32_t id, const struct spa_pod *param) {
    (void)userdata;
    if (param == NULL || id != SPA_PARAM_Format) return;
    uint8_t buffer[1024];
    struct spa_pod_builder b = SPA_POD_BUILDER_INIT(buffer, sizeof(buffer));
    const struct spa_pod *params[3];
    uint32_t n = 0;
    size_t ysize = (size_t)pub_ow * pub_oh;
    size_t uvsize = ysize / 2;
    if (gpu_enabled) {
        /* PipeWire consumers such as GStreamer pipewiresrc and GNOME
         * Snapshot intentionally select the plain NV12 pod when they do not
         * import DMA-BUF.  Keep that fallback selected and request the
         * MemFd buffers; only use the two-plane DmaBuf contract when the
         * selected format actually carries a linear modifier. */
        __atomic_store_n(&gpu_dmabuf_negotiated,
                         spa_pod_find_prop(param, NULL, SPA_FORMAT_VIDEO_modifier) != NULL,
                         __ATOMIC_RELEASE);
        gpu_addbuf_idx = 0;
        fprintf(stderr, "camera-gpu: negotiated %s\n", gpu_dmabuf_negotiated ? "DmaBuf" : "MemFd-fallback");
        __atomic_store_n(&pw_need_activate, 1, __ATOMIC_RELEASE);
    }
    int gpu_dma = gpu_enabled && gpu_dmabuf_negotiated;
    uint32_t dtype = gpu_dma ? (1u << SPA_DATA_DmaBuf) : ((1u << SPA_DATA_MemFd) | (1u << SPA_DATA_MemPtr));
    size_t bufsz = gpu_dma ? (size_t)((pub_ow + 63) & ~63) * pub_oh : ysize + uvsize;
    uint32_t blocks = gpu_dma ? 2 : 1;
    uint32_t stride = gpu_dma ? ((pub_ow + 63) & ~63) : pub_ow;
    params[n++] = spa_pod_builder_add_object(&b,
        SPA_TYPE_OBJECT_ParamBuffers, SPA_PARAM_Buffers,
        SPA_PARAM_BUFFERS_buffers,  SPA_POD_CHOICE_RANGE_Int(gpu_dma ? 16 : 8, 2, gpu_dma ? 16 : 32),
        SPA_PARAM_BUFFERS_blocks,  SPA_POD_Int(blocks),
        SPA_PARAM_BUFFERS_size,    SPA_POD_Int((int32_t)bufsz),
        SPA_PARAM_BUFFERS_stride,  SPA_POD_Int(stride),
        SPA_PARAM_BUFFERS_dataType, SPA_POD_CHOICE_FLAGS_Int(dtype));
    params[n++] = spa_pod_builder_add_object(&b,
        SPA_TYPE_OBJECT_ParamMeta, SPA_PARAM_Meta,
        SPA_PARAM_META_type, SPA_POD_Id(SPA_META_Header),
        SPA_PARAM_META_size, SPA_POD_Int(sizeof(struct spa_meta_header)));
    params[n++] = spa_pod_builder_add_object(&b,
        SPA_TYPE_OBJECT_ParamMeta, SPA_PARAM_Meta,
        SPA_PARAM_META_type, SPA_POD_Id(SPA_META_VideoCrop),
        SPA_PARAM_META_size, SPA_POD_Int(sizeof(struct spa_meta_region)));
    if (gpu_enabled) fprintf(stderr, "camera-gpu: ParamBuffers dtype=0x%x size=%zu stride=%d\n", dtype, ysize+uvsize, pub_ow);
    pw_stream_update_params(pw_stream, params, n);
}

/* Called on the PipeWire data loop before the triggered cycle consumes
 * the queued frame. A busy buffer remains owned by its consumer. */
/* GPU publication slots hold a completed DMA-BUF fd owned by one gpub slot.
 * The RT callback attaches that fd to a dequeued PipeWire buffer.  Ownership
 * is not released here: it stays held until PipeWire delivers the buffer
 * back via old_buffer, preventing premature GPU reuse. */
#define RAWQ_SLOTS 8
static struct {
    uint8_t *data;
    uint64_t serial;
    int64_t pts;
    int valid;
    int v4l2_idx;      /* >= 0 when this frame is a zero-copy RAW dmabuf frame */
    unsigned generation;
} rawq[RAWQ_SLOTS];
static unsigned rawq_head, rawq_tail;

static void pw_on_add_buffer(void *userdata, struct pw_buffer *b) {
    (void)userdata;
    if (!gpu_enabled || !b || !b->buffer || b->buffer->n_datas < 1) return;
    if (!gpu_dmabuf_negotiated) {
        long pg = sysconf(_SC_PAGESIZE);
        size_t framesz = (size_t)pub_ow * pub_oh * 3 / 2;
        size_t sz = (framesz + pg - 1) / pg * pg;
        int idx = gpu_addbuf_idx++;
        if (idx >= 8) return;
        int mfd = syscall(SYS_memfd_create, "nuxel-camera-fallback", MFD_CLOEXEC);
        if (mfd < 0 || ftruncate(mfd, (off_t)sz) != 0) { if (mfd >= 0) close(mfd); return; }
        uint8_t *map = mmap(NULL, sz, PROT_READ | PROT_WRITE, MAP_SHARED, mfd, 0);
        if (map == MAP_FAILED) { close(mfd); return; }
        gpu_memfd[idx].fd = mfd; gpu_memfd[idx].map = map; gpu_memfd[idx].size = sz;
        struct spa_data *d = &b->buffer->datas[0];
        d->type = SPA_DATA_MemFd; d->flags = SPA_DATA_FLAG_READWRITE | SPA_DATA_FLAG_MAPPABLE;
        d->fd = mfd; d->data = map; d->mapoffset = 0; d->maxsize = (uint32_t)sz;
        d->chunk->offset = 0; d->chunk->stride = pub_ow; d->chunk->size = (uint32_t)framesz;
        return;
    }
    if (b->buffer->n_datas < 2) return;
    int idx = gpu_addbuf_idx++;
    if (idx >= GPUBUF_PW_N) return;
    unsigned pitch = (pub_ow + 63) & ~63u, ch = (pub_oh + 1) / 2;
    for (int i = 0; i < 2; i++) {
        struct spa_data *d = &b->buffer->datas[i];
        d->type = SPA_DATA_DmaBuf;
        d->flags = SPA_DATA_FLAG_READWRITE;
        d->fd = gpub[idx].fd;
        d->data = NULL;
        d->mapoffset = i ? (uint32_t)((size_t)pitch * pub_oh) : 0;
        d->maxsize = (uint32_t)((size_t)pitch * (i ? ch : (unsigned)pub_oh));
        if (d->chunk) { d->chunk->offset = 0; d->chunk->stride = (int32_t)pitch; d->chunk->size = d->maxsize; }
    }
}
static void pw_on_remove_buffer(void *userdata, struct pw_buffer *b) {
    (void)userdata;
    if (!gpu_enabled || !b || !b->buffer || b->buffer->n_datas < 1) return;
    struct spa_data *d = &b->buffer->datas[0];
    if (d->fd < 0) return;
    for (int i = 0; i < 8; i++) {
        if (gpu_memfd[i].fd == d->fd) {
            if (gpu_memfd[i].map) munmap(gpu_memfd[i].map, gpu_memfd[i].size);
            close(gpu_memfd[i].fd); gpu_memfd[i].fd = -1; gpu_memfd[i].map = NULL; gpu_memfd[i].size = 0;
            return;
        }
    }
    for (int i = 0; i < GPUBUF_N; i++) {
        if (gpub[i].fd == d->fd) { gpu_release_slot(i); return; }
    }
}

/* Render into a private linear NV12 DMA-BUF, wait for GPU completion, then
 * copy its two pitched planes into a consumer-owned compact MemFd.  The
 * private target is reused only by this data-loop thread after the read ends. */
static int gpu_copy_memfd_frame(struct spa_data *d, int v4l2_idx, uint64_t serial, int64_t pts) {
    struct dma_buf_sync sync = { .flags = DMA_BUF_SYNC_START | DMA_BUF_SYNC_READ };
    const unsigned w = (unsigned)pub_ow, h = (unsigned)pub_oh;
    const int slot = GPUBUF_MEMFD_SLOT;
    if (!d->data || !d->chunk || !gpub[slot].map || d->maxsize < (size_t)w*h*3/2)
        return -1;
    if (gpu_render_slot_dmabuf(v4l2_idx, serial, pts, slot) != 0) {
        glFinish();
        return -1;
    }
    /* A completed render is required before either CPU read or V4L2 QBUF. */
    if (gpu_finish_frame(slot) != 0) { glFinish(); return -1; }
    uint64_t start = gpu_clock_ns();
    if (ioctl(gpub[slot].fd, DMA_BUF_IOCTL_SYNC, &sync) != 0) return -1;
    uint8_t *dst = d->data;
    const uint8_t *src = gpub[slot].map;
    for (unsigned y = 0; y < h; y++) memcpy(dst + (size_t)y*w, src + (size_t)y*gpub[slot].pitch, w);
    for (unsigned y = 0; y < (h+1)/2; y++)
        memcpy(dst + (size_t)w*h + (size_t)y*w,
               src + (size_t)gpub[slot].pitch*h + (size_t)y*gpub[slot].pitch, w);
    sync.flags = DMA_BUF_SYNC_END | DMA_BUF_SYNC_READ;
    if (ioctl(gpub[slot].fd, DMA_BUF_IOCTL_SYNC, &sync) != 0) return -1;
    gpu_memfd_read_ns += gpu_clock_ns() - start;
    gpu_memfd_read_frames++;
    d->chunk->offset = 0; d->chunk->stride = pub_ow;
    d->chunk->size = (uint32_t)((size_t)w*h*3/2);
    return 0;
}

static void pw_on_process(void *userdata) {
    (void)userdata;
    __atomic_add_fetch(&pub_triggers, 1, __ATOMIC_RELAXED);
    if (gpu_enabled) {
        static __thread int gpu_thread_bound = 0;
        if (__atomic_load_n(&gpu_recycle_detach_req, __ATOMIC_ACQUIRE)) {
            if (gpu_thread_bound) {
                glFinish();
                eglMakeCurrent(gpu_display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
                gpu_thread_bound = 0;
            }
            __atomic_store_n(&gpu_recycle_detach_ack, 1, __ATOMIC_RELEASE);
            return;
        }
        if (!gpu_thread_bound) {
            if (!eglMakeCurrent(gpu_display, EGL_NO_SURFACE, EGL_NO_SURFACE, gpu_context)) {
                fprintf(stderr, "camera-gpu: data-thread eglMakeCurrent failed 0x%x\n", eglGetError());
                errno = EIO;
                return;
            }
            gpu_thread_bound = 1;
        }
        gpu_retire_fences();
        unsigned tail = __atomic_load_n(&rawq_tail, __ATOMIC_RELAXED);
        unsigned head = __atomic_load_n(&rawq_head, __ATOMIC_ACQUIRE);
        unsigned generation = __atomic_load_n(&pub_generation, __ATOMIC_ACQUIRE);
        /* A disconnected consumer may leave one or more already-captured
         * frames in this ring.  Drop them before the next negotiated format
         * can interpret a MemFd slot as a DMA-BUF RAW frame (or vice versa).
         * These slots were never submitted to GL, so their V4L2 references
         * can be released without touching an outstanding fence. */
        while (tail != head && rawq[tail & (RAWQ_SLOTS - 1)].generation != generation) {
            gpu_release_cpu_raw(rawq[tail & (RAWQ_SLOTS - 1)].v4l2_idx);
            __atomic_store_n(&rawq_tail, ++tail, __ATOMIC_RELEASE);
        }
        if (tail == head) return;
        unsigned rs = tail & (RAWQ_SLOTS - 1);
        struct pw_buffer *b = pw_stream_dequeue_buffer(pw_stream);
        if (b == NULL) {
            __atomic_add_fetch(&pub_nobuf, 1, __ATOMIC_RELAXED);
            if (errno == EBUSY) __atomic_add_fetch(&pub_nobuf_busy, 1, __ATOMIC_RELAXED);
            else __atomic_add_fetch(&pub_nobuf_empty, 1, __ATOMIC_RELAXED);
            return;
        }
        struct spa_buffer *buf = b->buffer;
        if (buf->n_datas < (gpu_dmabuf_negotiated ? 2 : 1) || buf->datas[0].chunk == NULL ||
            (gpu_dmabuf_negotiated && buf->datas[1].chunk == NULL)) {
            pw_stream_queue_buffer(pw_stream, b);
            gpu_release_cpu_raw(rawq[rs].v4l2_idx);
            __atomic_store_n(&rawq_tail, tail + 1, __ATOMIC_RELEASE);
            return;
        }
        if (!gpu_dmabuf_negotiated) {
            struct spa_data *d = &buf->datas[0];
            /* The default conversion is completed on the capture thread.
             * The opt-in GPU path waits for completion and copies one frame
             * into a consumer-owned MemFd on this thread.  The 30 FPS guard
             * remains until its measured cost and teardown are qualified. */
            int ready = gpu_memfd_render && rawq[rs].v4l2_idx >= 0
                ? gpu_copy_memfd_frame(d, rawq[rs].v4l2_idx, rawq[rs].serial, rawq[rs].pts) == 0
                : d->data && d->chunk && rawq[rs].data;
            if (ready) {
                if (!gpu_memfd_render || rawq[rs].v4l2_idx < 0) {
                    memcpy(d->data, rawq[rs].data, (size_t)pub_ow * pub_oh * 3 / 2);
                    d->chunk->offset = 0; d->chunk->stride = pub_ow;
                    d->chunk->size = (uint32_t)((size_t)pub_ow * pub_oh * 3 / 2);
                    gpu_copy_pub++;
                }
                struct spa_meta_header *meta = spa_buffer_find_meta_data(buf, SPA_META_Header, sizeof(*meta));
                if (meta) { meta->flags = 0; meta->offset = 0; meta->pts = rawq[rs].pts; meta->dts_offset = 0; meta->seq = rawq[rs].serial; }
                int r = pw_stream_queue_buffer(pw_stream, b);
                if (r == 0) __atomic_add_fetch(&pub_queued, 1, __ATOMIC_RELAXED);
                else { gpu_dropped++; }
            } else {
                if (d->chunk) d->chunk->size = 0;
                gpu_dropped++;
                pw_stream_queue_buffer(pw_stream, b);
            }
            gpu_release_cpu_raw(rawq[rs].v4l2_idx);
            __atomic_store_n(&rawq_tail, tail + 1, __ATOMIC_RELEASE);
            return;
        }
        int gslot = -1;
        for (int i = 0; i < GPUBUF_N; i++) if (gpub[i].fd == buf->datas[0].fd) { gslot = i; break; }
        if (gslot < 0) {
            pw_stream_queue_buffer(pw_stream, b);
            gpu_release_cpu_raw(rawq[rs].v4l2_idx);
            __atomic_store_n(&rawq_tail, tail + 1, __ATOMIC_RELEASE);
            return;
        }
        int rrc = (rawq[rs].v4l2_idx >= 0)
            ? gpu_render_slot_dmabuf(rawq[rs].v4l2_idx, rawq[rs].serial, rawq[rs].pts, gslot)
            : gpu_render_slot(rawq[rs].data, rawq[rs].serial, rawq[rs].pts, gslot);
        if (rrc != 0) {
            /* A failed render may still have submitted GPU reads.  Complete
             * them before returning the capture buffer to V4L2. */
            if (rawq[rs].v4l2_idx >= 0) glFinish();
            pw_stream_queue_buffer(pw_stream, b);
            gpu_release_cpu_raw(rawq[rs].v4l2_idx);
            __atomic_store_n(&rawq_tail, tail + 1, __ATOMIC_RELEASE);
            return;
        }
        /* Asynchronous completion: attach a fence to the render just
         * submitted and queue the buffer immediately.  The fence is stored
         * against the raw texture this render read, so the next upload into
         * that texture (two frames later) waits for exactly this render.
         * If fences are unavailable fall back to glFinish. */
        if (gpu_fence_supported) {
            void *nf = gpu_fence_create();
            int vi = rawq[rs].v4l2_idx;
            if (!nf) {
                /* Fence creation can fail at runtime even when the EGL
                 * extension was advertised.  Finish synchronously before
                 * releasing the RAW capture buffer or publishing output. */
                glFinish();
                gpu_release_cpu_raw(vi);
            }
            if (vi >= 0 && vi < GPU_DMABUF_RAW_MAX) {
                /* dmabuf mode: fence guards the V4L2 driver buffer (and the
                 * consumer's view) until the render has completed. */
                if (gpu_dmabuf_fence[vi]) gpu_fence_destroy(gpu_dmabuf_fence[vi]);
                gpu_dmabuf_fence[vi] = nf;
            } else {
                int ti = gpu_last_raw_ti;
                if (ti >= 0 && ti < GPU_RAW_TEX_N) {
                    if (gpu_rawtex_fence[ti]) gpu_fence_destroy(gpu_rawtex_fence[ti]);
                    gpu_rawtex_fence[ti] = nf;
                }
            }
            if (glGetError() != GL_NO_ERROR) {
                pw_stream_queue_buffer(pw_stream, b);
                __atomic_store_n(&rawq_tail, tail + 1, __ATOMIC_RELEASE);
                return;
            }
        } else if (gpu_finish_frame(gslot) != 0) {
            if (rawq[rs].v4l2_idx >= 0) glFinish();
            pw_stream_queue_buffer(pw_stream, b);
            gpu_release_cpu_raw(rawq[rs].v4l2_idx);
            __atomic_store_n(&rawq_tail, tail + 1, __ATOMIC_RELEASE);
            return;
        } else {
            gpu_release_cpu_raw(rawq[rs].v4l2_idx);
        }
        unsigned pitch = (pub_ow + 63) & ~63u, ch = (pub_oh + 1) / 2;
        for (int i = 0; i < 2; i++) {
            struct spa_data *d = &buf->datas[i];
            d->type = SPA_DATA_DmaBuf;
            d->flags = SPA_DATA_FLAG_READWRITE;
            d->fd = gpub[gslot].fd;
            d->mapoffset = i ? (uint32_t)((size_t)pitch * pub_oh) : 0;
            d->maxsize = (uint32_t)((size_t)pitch * (i ? ch : (unsigned)pub_oh));
            d->chunk->offset = 0;
            d->chunk->stride = (int32_t)pitch;
            d->chunk->size = d->maxsize;
        }
        struct spa_meta_header *meta = spa_buffer_find_meta_data(buf, SPA_META_Header, sizeof(*meta));
        if (meta) {
            meta->flags = 0; meta->offset = 0; meta->pts = rawq[rs].pts;
            meta->dts_offset = 0; meta->seq = rawq[rs].serial;
        }
        int r = pw_stream_queue_buffer(pw_stream, b);
        /* DMA-BUF publication passes the same fd; it is not a CPU copy. */
        if (r == 0) __atomic_add_fetch(&pub_queued, 1, __ATOMIC_RELAXED);
        else gpu_dropped++;
        __atomic_store_n(&rawq_tail, tail + 1, __ATOMIC_RELEASE);
        return;
    }
    unsigned tail = __atomic_load_n(&pub_tail, __ATOMIC_RELAXED);
    unsigned head = __atomic_load_n(&pub_head, __ATOMIC_ACQUIRE);
    unsigned generation = __atomic_load_n(&pub_generation, __ATOMIC_ACQUIRE);
    while (tail != head && pub_generations[tail % PUB_SLOTS] != generation) {
        tail++; pub_stale++;
        __atomic_store_n(&pub_tail, tail, __ATOMIC_RELEASE);
    }
    if (tail == head) return;
    struct pw_buffer *b = pw_stream_dequeue_buffer(pw_stream);
    if (b == NULL) {
        __atomic_add_fetch(&pub_nobuf, 1, __ATOMIC_RELAXED);
        if (errno == EBUSY) __atomic_add_fetch(&pub_nobuf_busy, 1, __ATOMIC_RELAXED);
        else __atomic_add_fetch(&pub_nobuf_empty, 1, __ATOMIC_RELAXED);
        return;
    }
    struct spa_buffer *buf = b->buffer; struct spa_data *d = &buf->datas[0];
    size_t framesz = (size_t)pub_ow * pub_oh * 3 / 2;
    if (d->data == NULL || d->chunk == NULL) { pw_stream_queue_buffer(pw_stream, b); return; }
    d->chunk->offset = 0; d->chunk->stride = pub_ow; d->chunk->size = (uint32_t)framesz;
    uint8_t *dst = (uint8_t *)d->data + d->chunk->offset;
    unsigned slot = tail % PUB_SLOTS;
    memcpy(dst, pub_frame + slot * pub_size, framesz);
    uint64_t seq = pub_sequences[slot]; int64_t pts = pub_times[slot];
    struct spa_meta_header *h = spa_buffer_find_meta_data(buf, SPA_META_Header, sizeof(*h));
    if (h) { h->flags=0; h->offset=0; h->pts=pts; h->dts_offset=0; h->seq=seq; }
    __atomic_add_fetch(&pub_queued, 1, __ATOMIC_RELAXED);
    pw_stream_queue_buffer(pw_stream, b);
    __atomic_store_n(&pub_tail, tail + 1, __ATOMIC_RELEASE);
}

static const struct pw_stream_events pw_stream_events = {
    PW_VERSION_STREAM_EVENTS,
    .state_changed = pw_on_state_changed,
    .param_changed = pw_on_param_changed,
    .add_buffer = pw_on_add_buffer,
    .process = pw_on_process,
    .remove_buffer = pw_on_remove_buffer,
};

/* Create the org.nuxel.Camera.main Video/Source node (no data flow yet). */
static int pw_publisher_start(const char *node_name, const char *dev,
                              int ow, int oh, int iw, int ih) {
    pub_ow = ow; pub_oh = oh;
    pub_size = (size_t)ow * oh * 3 / 2;
    pub_frame = calloc(PUB_SLOTS, pub_size);
    if (!pub_frame) return -1;
    pub_head = pub_tail = 0; rawq_head = rawq_tail = 0; gpu_addbuf_idx = 0;
    if (gpu_enabled) {
        gpu_memfd_render = gpu_raw_dmabuf && getenv("NUXEL_GPU_MEMFD") &&
            strcmp(getenv("NUXEL_GPU_MEMFD"), "1") == 0;
        gpu_memfd_unguarded = gpu_memfd_render && getenv("NUXEL_GPU_MEMFD_UNGUARDED") &&
            strcmp(getenv("NUXEL_GPU_MEMFD_UNGUARDED"), "1") == 0;
        size_t rawbytes = (size_t)iw * ih * 2;
        for (int i = 0; i < RAWQ_SLOTS; i++) {
            if (!rawq[i].data) rawq[i].data = aligned_alloc(64, rawbytes);
            rawq[i].valid = 0;
        }
    }
    pw_init(NULL, NULL);
    /* A pw_thread_loop owns the connection: the core/registry/node-export
     * exchanges need a running loop, exactly like the pipewire video-src
     * example and the GStreamer pipewire core. */
    pw_loop = pw_thread_loop_new("nuxel-isp-pw", NULL);
    if (!pw_loop) return -1;
    pw_context = pw_context_new(pw_thread_loop_get_loop(pw_loop), NULL, 0);
    if (!pw_context) return -1;

    pw_core = pw_context_connect(pw_context, NULL, 0);
    if (!pw_core) return -1;
    struct pw_properties *props = pw_properties_new(
        PW_KEY_NODE_NAME, node_name,
        PW_KEY_NODE_DESCRIPTION, "Nuxel-Camera",
        PW_KEY_MEDIA_CLASS, "Video/Source",
        PW_KEY_MEDIA_ROLE, "Camera",
        PW_KEY_DEVICE_API, "v4l2",
        "api.v4l2.path", dev,
        "api.v4l2.cap.driver", "exynos9820-csis",
        "api.v4l2.cap.card", "Nuxel-Camera",
        PW_KEY_NODE_SUPPORTS_REQUEST, "1",
        NULL);
    pw_stream = pw_stream_new(pw_core, "nuxel-isp", props);
    if (!pw_stream) return -1;
    pw_thread_loop_lock(pw_loop);
    pw_stream_add_listener(pw_stream, &pw_stream_listener, &pw_stream_events, NULL);
    pw_thread_loop_unlock(pw_loop);
    uint8_t buffer[1024];
    struct spa_pod_builder b = SPA_POD_BUILDER_INIT(buffer, sizeof(buffer));
    struct spa_rectangle size = SPA_RECTANGLE((uint32_t)ow, (uint32_t)oh);
    struct spa_fraction fps = SPA_FRACTION(pub_fps_num, 1);
    const struct spa_pod *params[2];
    uint32_t nparams = 1;
    if (gpu_enabled) {
        struct spa_pod_frame frame;
        spa_pod_builder_push_object(&b, &frame, SPA_TYPE_OBJECT_Format, SPA_PARAM_EnumFormat);
        spa_pod_builder_add(&b,
            SPA_FORMAT_mediaType,    SPA_POD_Id(SPA_MEDIA_TYPE_video),
            SPA_FORMAT_mediaSubtype, SPA_POD_Id(SPA_MEDIA_SUBTYPE_raw),
            SPA_FORMAT_VIDEO_format, SPA_POD_Id(SPA_VIDEO_FORMAT_NV12), 0);
        spa_pod_builder_prop(&b, SPA_FORMAT_VIDEO_modifier, SPA_POD_PROP_FLAG_MANDATORY);
        spa_pod_builder_long(&b, 0); /* DRM_FORMAT_MOD_LINEAR */
        /* Keep the DmaBuf format anchored to the qualified producer
         * cadence.  The MemFd and CPU fallback formats below remain
         * cadence-neutral because stock GStreamer consumers may request a
         * different preview cadence (for example 30 FPS on S5K3P9). */
        spa_pod_builder_add(&b,
            SPA_FORMAT_VIDEO_size,   SPA_POD_Rectangle(&size),
            SPA_FORMAT_VIDEO_framerate, SPA_POD_Fraction(&fps), 0);
        params[0] = spa_pod_builder_pop(&b, &frame);
        /* The cadence-neutral fallback format must still carry a declared
         * rate: a rate-less Format leaves stock GStreamer pipewiresrc with
         * unfixed caps (framerate 0/1) and the pipeline never leaves PAUSED.
         * Cadence-neutrality is preserved by keeping the DRM modifier off;
         * consumers may still re-negotiate their own preview cadence. */
        params[1] = spa_pod_builder_add_object(&b,
            SPA_TYPE_OBJECT_Format, SPA_PARAM_EnumFormat,
            SPA_FORMAT_mediaType,    SPA_POD_Id(SPA_MEDIA_TYPE_video),
            SPA_FORMAT_mediaSubtype, SPA_POD_Id(SPA_MEDIA_SUBTYPE_raw),
            SPA_FORMAT_VIDEO_format, SPA_POD_Id(SPA_VIDEO_FORMAT_NV12),
            SPA_FORMAT_VIDEO_size,   SPA_POD_Rectangle(&size),
            SPA_FORMAT_VIDEO_framerate, SPA_POD_Fraction(&fps));
        nparams = 2;
    } else params[0] = spa_pod_builder_add_object(&b,
        SPA_TYPE_OBJECT_Format, SPA_PARAM_EnumFormat,
        SPA_FORMAT_mediaType,    SPA_POD_Id(SPA_MEDIA_TYPE_video),
        SPA_FORMAT_mediaSubtype, SPA_POD_Id(SPA_MEDIA_SUBTYPE_raw),
        SPA_FORMAT_VIDEO_format, SPA_POD_Id(SPA_VIDEO_FORMAT_NV12),
        SPA_FORMAT_VIDEO_size,   SPA_POD_Rectangle(&size),
        SPA_FORMAT_VIDEO_framerate, SPA_POD_Fraction(&fps));
    pw_thread_loop_lock(pw_loop);
    uint32_t flags = PW_STREAM_FLAG_DRIVER | PW_STREAM_FLAG_RT_PROCESS;
    if (gpu_enabled) flags |= PW_STREAM_FLAG_ALLOC_BUFFERS;
    else flags |= PW_STREAM_FLAG_MAP_BUFFERS;
    int crc = pw_stream_connect(pw_stream, PW_DIRECTION_OUTPUT, PW_ID_ANY, flags, params, nparams);
    pw_thread_loop_unlock(pw_loop);
    if (crc < 0)
        return -1;
    if (pw_thread_loop_start(pw_loop) < 0) return -1;
    if (gpu_enabled) {
        pw_thread_loop_lock(pw_loop);
        pw_gpu_timer = pw_loop_add_timer(pw_thread_loop_get_loop(pw_loop), pw_gpu_timer_cb, NULL);
        if (pw_gpu_timer) {
            struct timespec vt = { .tv_sec = 0, .tv_nsec = 10 * 1000 * 1000 };
            pw_loop_update_timer(pw_thread_loop_get_loop(pw_loop), pw_gpu_timer, &vt, &vt, false);
        }
        pw_thread_loop_unlock(pw_loop);
    }
    (void)iw; (void)ih;
    return 0;
}

/* Publish a finished NV12 frame: copy it into the shared publish slot and
 * trigger one graph cycle.  Never blocks on the pool. */
static void pw_publisher_push_gpu_slot_idx(uint64_t seq, int64_t pts, int v4l2_idx);
static uint8_t *pw_publisher_gpu_reserve(void) {
    if (!gpu_enabled) return NULL;
    /* No consumer / stream paused: do not enqueue frames.  Otherwise the
     * raw queue fills with stale V4L2 indices whose driver buffers are
     * requeued and rewritten by the sensor before the data-loop renders
     * them (DMA-write vs GPU-read race and pw_nobuf_busy starvation). */
    if (!__atomic_load_n(&pw_streaming_flag, __ATOMIC_ACQUIRE)) { pub_inactive++; return NULL; }
    unsigned head = __atomic_load_n(&rawq_head, __ATOMIC_RELAXED);
    unsigned tail = __atomic_load_n(&rawq_tail, __ATOMIC_ACQUIRE);
    if (head - tail >= RAWQ_SLOTS) { pub_full++; gpu_dropped++; return NULL; }
    return rawq[head & (RAWQ_SLOTS - 1)].data;
}
static void pw_publisher_push_gpu_slot(uint64_t seq, int64_t pts) {
    pw_publisher_push_gpu_slot_idx(seq, pts, -1);
}
static void pw_publisher_push_gpu_slot_idx(uint64_t seq, int64_t pts, int v4l2_idx) {
    if (!gpu_enabled) return;
    if (!__atomic_load_n(&pw_streaming_flag, __ATOMIC_ACQUIRE)) {
        gpu_release_cpu_raw(v4l2_idx);
        return;
    }
    unsigned head = __atomic_load_n(&rawq_head, __ATOMIC_RELAXED);
    unsigned slot = head & (RAWQ_SLOTS - 1);
    rawq[slot].serial = seq; rawq[slot].pts = pts; rawq[slot].valid = 1;
    rawq[slot].v4l2_idx = v4l2_idx;
    rawq[slot].generation = __atomic_load_n(&pub_generation, __ATOMIC_ACQUIRE);
    __atomic_store_n(&rawq_head, head + 1, __ATOMIC_RELEASE);
    pw_stream_trigger_process(pw_stream);
}
static void pw_publisher_push(const uint8_t *nv12, uint64_t seq, int64_t pts) {
    if (!__atomic_load_n(&pub_active, __ATOMIC_ACQUIRE)) { pub_inactive++; return; }
    unsigned generation = __atomic_load_n(&pub_generation, __ATOMIC_ACQUIRE);
    unsigned head = __atomic_load_n(&pub_head, __ATOMIC_RELAXED);
    unsigned tail = __atomic_load_n(&pub_tail, __ATOMIC_ACQUIRE);
    if (head - tail == PUB_SLOTS) { pub_full++; }
    else {
        unsigned slot = head % PUB_SLOTS;
        memcpy(pub_frame + slot * pub_size, nv12, pub_size);
        pub_generations[slot] = generation;
        pub_sequences[slot] = seq;
        pub_times[slot] = pts;
        __atomic_store_n(&pub_head, head + 1, __ATOMIC_RELEASE);
    }
    pw_thread_loop_lock(pw_loop);
    pw_stream_trigger_process(pw_stream);
    pw_thread_loop_unlock(pw_loop);
}

static void pw_publisher_stop(void) {
    gpu_drain_fence();
    if (pw_loop && pw_gpu_timer) {
        pw_thread_loop_lock(pw_loop);
        pw_loop_destroy_source(pw_thread_loop_get_loop(pw_loop), pw_gpu_timer);
        pw_gpu_timer = NULL;
        pw_thread_loop_unlock(pw_loop);
    }
    if (pw_loop) pw_thread_loop_stop(pw_loop);
    if (pw_loop) pw_thread_loop_lock(pw_loop);
    if (pw_stream) { pw_stream_destroy(pw_stream); pw_stream = NULL; }
    if (pw_core) { pw_core_disconnect(pw_core); pw_core = NULL; }
    if (pw_loop) pw_thread_loop_unlock(pw_loop);
    if (pw_context) { pw_context_destroy(pw_context); pw_context = NULL; }
    if (pw_loop) { pw_thread_loop_destroy(pw_loop); pw_loop = NULL; }
    if (pub_frame) { free(pub_frame); pub_frame = NULL; }
    for (int i = 0; i < RAWQ_SLOTS; i++) if (rawq[i].data) { free(rawq[i].data); rawq[i].data = NULL; }
    for (int i = 0; i < GPUBUF_N; i++) if (gpub[i].map) {
        munmap(gpub[i].map, gpub[i].size);
        gpub[i].map = NULL;
    }
    /* Release the zero-copy RAW EGL imports (the data loop is stopped, bind
     * the context on this thread briefly to destroy the images/textures). */
    if (gpu_enabled && gpu_display != EGL_NO_DISPLAY && gpu_context != EGL_NO_CONTEXT) {
        if (eglMakeCurrent(gpu_display, EGL_NO_SURFACE, EGL_NO_SURFACE, gpu_context)) {
            /* The data loop has stopped, but its last render may still be in
             * flight.  Finish before destroying imported capture storage. */
            glFinish();
            for (unsigned i = 0; i < GPU_DMABUF_RAW_MAX; i++) {
                if (gpu_dmabuf_fence[i]) { gpu_fence_destroy(gpu_dmabuf_fence[i]); gpu_dmabuf_fence[i] = NULL; }
            }
            for (unsigned i = 0; i < GPU_RAW_TEX_N; i++) {
                if (gpu_rawtex_fence[i]) { gpu_fence_destroy(gpu_rawtex_fence[i]); gpu_rawtex_fence[i] = NULL; }
            }
            for (unsigned i = 0; i < gpu_raw_dmabuf_n && i < GPU_DMABUF_RAW_MAX; i++) {
                if (gpu_raw_dmabuf_tex[i]) { glDeleteTextures(1, &gpu_raw_dmabuf_tex[i]); gpu_raw_dmabuf_tex[i] = 0; }
                if (gpu_raw_dmabuf_img[i] && gpu_raw_dmabuf_img[i] != EGL_NO_IMAGE_KHR && eglDestroyImageKHR) {
                    eglDestroyImageKHR(gpu_display, gpu_raw_dmabuf_img[i]);
                    gpu_raw_dmabuf_img[i] = EGL_NO_IMAGE_KHR;
                }
                if (gpu_raw_dmabuf_map[i]) { munmap(gpu_raw_dmabuf_map[i], gpu_raw_dmabuf_map_len[i]); gpu_raw_dmabuf_map[i] = NULL; gpu_raw_dmabuf_map_len[i] = 0; }
                if (gpu_raw_dmabuf_fd[i] >= 0) { close(gpu_raw_dmabuf_fd[i]); gpu_raw_dmabuf_fd[i] = -1; }
            }
            eglMakeCurrent(gpu_display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
        }
    }
}

static void cleanup_v4l2(int fd, void **m, size_t *l, unsigned n) {
    unsigned type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    ioctl(fd, VIDIOC_STREAMOFF, &type);
    for (unsigned i = 0; i < n; i++) if (m[i]) munmap(m[i], l[i]);
    close(fd);
}


/* ---- Bounded native auto-exposure / auto-white-balance --------------------
 * Mission 12 Phase 2.  Uses the sensor's real V4L2 controls (exposure,
 * analogue gain) and genuine black-level-subtracted channel statistics.
 * Bounded and hysteresis-guarded: no oscillation, no clipping beyond the
 * sensor's reported range, no aggressive brightness multipliers.  In a dark
 * scene it ramps exposure then gain to their maxima and holds (bounded).
 */

/* The exynos9820 s5k-cis subdevs reject the standard VIDIOC_QUERYCTRL /
 * G_CTRL / S_CTRL encodings with ENOTTY but accept the control ioctls that
 * Mission 12's capture-ae.py qualified on this exact driver: query is
 * _IOWR('V',0x24,68-byte payload) reading min/max/step/default at offset 40,
 * get/set are _IOWR/_IOW('V',0x1b/0x1c,struct v4l2_control).  Try the standard
 * encodings first (other kernels/drivers may implement them), then fall back to
 * the qualified exynos numbers. */
#define NX_SCTRL_GET 0xC008561B
#define NX_SCTRL_SET 0xC008561C
#define NX_QUERY_EXT 0xC0445624

static int sctrl(int sfd, unsigned id, int *val, int set) {
    struct v4l2_control c; memset(&c, 0, sizeof(c));
    c.id = id; if (set) c.value = *val;
    int r = ioctl(sfd, set ? VIDIOC_S_CTRL : VIDIOC_G_CTRL, &c);
    if (r == 0 && !set) { *val = c.value; return 0; }
    /* Qualified exynos9820 fallback: 8-byte {u32 id; s32 value}. */
    unsigned char buf[8];
    memcpy(buf, &id, 4);
    if (set) { int v = *val; memcpy(buf + 4, &v, 4); }
    r = ioctl(sfd, set ? NX_SCTRL_SET : NX_SCTRL_GET, buf);
    if (r == 0 && !set) *val = *(int *)(buf + 4);
    return r;
}

static int query_range(int sfd, unsigned id, int *mn, int *mx, int *def) {
    struct v4l2_queryctrl q; memset(&q, 0, sizeof(q));
    q.id = id;
    if (ioctl(sfd, VIDIOC_QUERYCTRL, &q) == 0) {
        *mn = q.minimum; *mx = q.maximum; *def = q.default_value;
        return 0;
    }
    /* Qualified exynos9820 fallback: 120-byte payload, id at 0,
     * min/max/step/default s32s at offset 40 (capture-ae.py layout). */
    unsigned char buf[128]; memset(buf, 0, sizeof(buf));
    memcpy(buf, &id, 4);
    if (ioctl(sfd, NX_QUERY_EXT, buf) != 0) return -1;
    int vals[4]; memcpy(vals, buf + 40, sizeof(vals));
    *mn = vals[0]; *mx = vals[1]; *def = vals[3];
    return 0;
}

/* Black-level-subtracted channel statistics for one GRBG10 frame.
 * Sums R (even,odd), G (both greens), B (odd,even), and a robust mean
 * (black subtracted, clipped >= 0). */
typedef struct { double r, g, b; uint64_t n; } chan_stats;
static chan_stats frame_stats(const uint8_t *raw, int w, int h, int black) {
    chan_stats st; memset(&st, 0, sizeof(st));
    uint64_t rs=0, gs=0, bs=0, rn=0, gn=0, bn=0;
    for (int y = 0; y < h; y++) {
        const uint8_t *row = raw + (size_t)y * (size_t)w * 2;
        for (int x = 0; x < w; x++) {
            uint16_t v = (uint16_t)(row[x*2] | (row[x*2+1] << 8)) & 0x3ff;
            int d = (int)v - black; if (d < 0) d = 0;
            if (!(y & 1) && !(x & 1)) { gs += d; gn++; }
            else if (!(y & 1) && (x & 1)) { rs += d; rn++; }
            else if ((y & 1) && !(x & 1)) { bs += d; bn++; }
            else { gs += d; gn++; }
        }
    }
    st.r = rn ? (double)rs / rn : 0.0;
    st.g = gn ? (double)gs / gn : 0.0;
    st.b = bn ? (double)bs / bn : 0.0;
    st.n = (uint64_t)w * h;
    (void)st.n;
    return st;
}

/* Sparse AE/AWB statistics for the zero-copy path: reading the whole RAW
 * frame from the write-combining V4L2 mmap is ~20ms; a 1/64 grid on the
 * same memory is a faithful mean (Bayer channel parity preserved) at ~0.4ms. */
static chan_stats frame_stats_sampled(const uint8_t *raw, int w, int h, int black) {
    chan_stats st; memset(&st, 0, sizeof(st));
    uint64_t rs=0, gs=0, bs=0, rn=0, gn=0, bn=0;
    int sy = h >= 64 ? h / 32 : 1;
    int sx = w >= 64 ? w / 32 : 1;
    if (sy & 1) sy++;   /* keep Bayer row parity while stepping */
    if (sx & 1) sx++;
    for (int y = 0; y < h; y += sy) {
        const uint8_t *row = raw + (size_t)y * (size_t)w * 2;
        for (int x = 0; x < w; x += sx) {
            uint16_t v = (uint16_t)(row[x*2] | (row[x*2+1] << 8)) & 0x3ff;
            int d = (int)v - black; if (d < 0) d = 0;
            if (!(y & 1) && !(x & 1)) { gs += d; gn++; }
            else if (!(y & 1) && (x & 1)) { rs += d; rn++; }
            else if ((y & 1) && !(x & 1)) { bs += d; bn++; }
            else { gs += d; gn++; }
        }
    }
    st.r = rn ? (double)rs / rn : 0.0;
    st.g = gn ? (double)gs / gn : 0.0;
    st.b = bn ? (double)bs / bn : 0.0;
    st.n = (uint64_t)rn + gn + bn;
    return st;
}

/* AE state persists across the capture loop. */
typedef struct {
    int emin, emax, gmin, gmax;
    int exposure, gain;
    int enabled;
    double target_g;   /* target green mean (black-subtracted) */
    double cur_rg, cur_gg, cur_bg;
    uint64_t ae_updates;
} AEState;

static int ae_init(AEState *ae, int sfd, int enable) {
    memset(ae, 0, sizeof(*ae));
    ae->enabled = enable;
    if (!enable) return 0;
    if (query_range(sfd, V4L2_CID_EXPOSURE, &ae->emin, &ae->emax, &ae->exposure) != 0) return -1;
    if (query_range(sfd, V4L2_CID_ANALOGUE_GAIN, &ae->gmin, &ae->gmax, &ae->gain) != 0) return -1;
    if (sctrl(sfd, V4L2_CID_EXPOSURE, &ae->exposure, 0) != 0) return -1;
    if (sctrl(sfd, V4L2_CID_ANALOGUE_GAIN, &ae->gain, 0) != 0) return -1;
    /* Target ~12% of the (1023-black) range for comfortable indoor exposure. */
    ae->target_g = (1023.0 - 64.0) * 0.12;
    ae->cur_rg = ae->cur_gg = ae->cur_bg = 1.0;
    ae->ae_updates = 0;
    return 0;
}

/* Bounded AE: adjust exposure first (fine), then gain (coarse), with 5%
 * dead-band hysteresis.  Writes are verified: state only follows a control
 * write that the driver accepted, so a failed/clamped ioctl cannot desync
 * the software state from the hardware.  The bright branch reduces exposure
 * and/or gain even when exposure has already reached its minimum (the old
 * condition ``exposure > emin`` froze gain-down at the floor and left bright
 * scenes permanently over-exposed). */
static void ae_write(AEState *ae, int sfd, unsigned id, int *field, int target) {
    if (target == *field) return;
    int v = target;
    if (sctrl(sfd, id, &v, 1) != 0) return;
    /* VIDIOC_S_CTRL does not populate our caller's value. Read back the
     * driver's accepted setting before updating software state. */
    if (sctrl(sfd, id, &v, 0) == 0) *field = v;
}

static void ae_update(AEState *ae, int sfd, chan_stats st) {
    if (!ae->enabled) return;
    double mean = st.g;
    double lo = ae->target_g * 0.95, hi = ae->target_g * 1.05;
    if (mean > hi && (ae->exposure > ae->emin || ae->gain > ae->gmin)) {
        /* Too bright: reduce exposure proportionally first.  If exposure is
         * already at its minimum (or the proportional step would not move
         * it), reduce gain instead. */
        int ne = (int)(ae->exposure * ae->target_g / mean);
        if (ne < ae->emin) ne = ae->emin;
        if (ne < ae->exposure) {
            ae_write(ae, sfd, V4L2_CID_EXPOSURE, &ae->exposure, ne);
        } else if (ae->gain > ae->gmin) {
            int ng = ae->gain - (ae->gain >> 3);
            if (ng < ae->gmin) ng = ae->gmin;
            ae_write(ae, sfd, V4L2_CID_ANALOGUE_GAIN, &ae->gain, ng);
        }
    } else if (mean < lo && (ae->exposure < ae->emax || ae->gain < ae->gmax)) {
        /* Too dark: raise exposure first toward max, then gain toward max. */
        if (ae->exposure < ae->emax) {
            int ne = (int)(ae->exposure * ae->target_g / (mean > 1.0 ? mean : 1.0));
            if (ne <= ae->exposure) ne = ae->exposure + 1;
            if (ne > ae->emax) ne = ae->emax;
            ae_write(ae, sfd, V4L2_CID_EXPOSURE, &ae->exposure, ne);
        } else if (ae->gain < ae->gmax) {
            int ng = ae->gain + (ae->gain >> 2);
            if (ng <= ae->gain) ng = ae->gain + 1;
            if (ng > ae->gmax) ng = ae->gmax;
            ae_write(ae, sfd, V4L2_CID_ANALOGUE_GAIN, &ae->gain, ng);
        }
    }
    /* Bounded AWB: grey-world using the green channel as reference. */
    double gr = st.g, rr = st.r, bb = st.b;
    if (gr > 4.0 && rr > 0.0 && bb > 0.0) {
        double trg = gr / rr, tbg = gr / bb;
        if (trg < 0.5) trg = 0.5; if (trg > 3.0) trg = 3.0;
        if (tbg < 0.5) tbg = 0.5; if (tbg > 3.0) tbg = 3.0;
        /* gentle EMA toward target to avoid colour pumping */
        ae->cur_rg += 0.1 * (trg - ae->cur_rg);
        ae->cur_bg += 0.1 * (tbg - ae->cur_bg);
        if (ae->cur_rg < 0.5) ae->cur_rg = 0.5; if (ae->cur_rg > 3.0) ae->cur_rg = 3.0;
        if (ae->cur_bg < 0.5) ae->cur_bg = 0.5; if (ae->cur_bg > 3.0) ae->cur_bg = 3.0;
    }
    ae->ae_updates++;
}

static double mono_now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec / 1e9;
}

/* Recycle the full V4L2 lifecycle inside a running generation: STREAMOFF,
 * munmap every slot, close the capture fd, reopen, S_FMT GRBG10, REQBUFS,
 * QUERYBUF/mmap/QBUF every slot and STREAMON.  The published PipeWire node
 * and AE state are untouched, so linked consumers resume seamlessly -- the
 * proven path from the Mission 13 idle-resume work (queued-buffer STREAMON
 * never recovers DMA on this driver; a fresh fd lifecycle does).  Returns the
 * new fd, or -1 on failure. */
static int v4l2_recycle(int fd, const char *dev, void **m, size_t *l,
                        unsigned char *queued, struct v4l2_requestbuffers *r,
                        int iw, int ih) {
    /* A fresh REQBUFS allocation would invalidate the exported RAW fds and
     * their EGLImages.  Keep the old generation intact for orderly teardown;
     * the provider supervisor can then create fresh exports and imports. */
    if (gpu_raw_dmabuf) {
        fprintf(stderr, "isp: RAW dmabuf capture requires a fresh engine generation for V4L2 recycle\n");
        return -1;
    }
    unsigned t = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    ioctl(fd, VIDIOC_STREAMOFF, &t); /* idempotent safety */
    for (unsigned i = 0; i < r->count && i < 64; i++) {
        if (m[i] && m[i] != MAP_FAILED) munmap(m[i], l[i]);
        m[i] = NULL; l[i] = 0; queued[i] = 0;
    }
    close(fd);
    int nfd = open(dev, O_RDWR | O_NONBLOCK);
    if (nfd < 0) { perror("isp: recycle reopen"); return -1; }
    struct v4l2_format f2 = {0}; f2.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    f2.fmt.pix.width = iw; f2.fmt.pix.height = ih;
    f2.fmt.pix.pixelformat = V4L2_PIX_FMT_SGRBG10; f2.fmt.pix.field = V4L2_FIELD_NONE;
    struct v4l2_requestbuffers rr = {0};
    rr.count = NBUF; rr.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; rr.memory = V4L2_MEMORY_MMAP;
    if (ioctl(nfd, VIDIOC_S_FMT, &f2) != 0 || ioctl(nfd, VIDIOC_REQBUFS, &rr) != 0 || rr.count < 2) {
        perror("isp: recycle S_FMT/REQBUFS rejected"); close(nfd); return -1;
    }
    int ok = 1;
    for (unsigned i = 0; i < rr.count && i < 64; i++) {
        struct v4l2_buffer b2 = {0}; b2.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
        b2.memory = V4L2_MEMORY_MMAP; b2.index = i;
        if (ioctl(nfd, VIDIOC_QUERYBUF, &b2) < 0) { ok = 0; break; }
        m[i] = mmap(NULL, b2.length, PROT_READ | PROT_WRITE, MAP_SHARED, nfd, b2.m.offset);
        if (m[i] == MAP_FAILED) { perror("isp: recycle mmap"); ok = 0; break; }
        l[i] = b2.length;
        struct v4l2_buffer qb = b2;
        if (ioctl(nfd, VIDIOC_QBUF, &qb) < 0) { ok = 0; break; }
        queued[i] = 1;
    }
    if (!ok || ioctl(nfd, VIDIOC_STREAMON, &t) != 0) {
        perror("isp: recycle STREAMON incomplete"); close(nfd); return -1;
    }
    r->count = rr.count;
    fprintf(stderr, "isp: V4L2 fd recycled in-generation (%u bufs)\n", rr.count);
    return nfd;
}

/* Reallocate an idle RAW capture ring without replacing the published
 * PipeWire node.  Stop its data thread before touching the EGL context: Mesa
 * sync and image objects must only be retired with that context current. */
static int v4l2_recycle_raw_idle(int fd, const char *dev, void **m, size_t *l,
                                 unsigned char *queued, struct v4l2_requestbuffers *r,
                                 int iw, int ih) {
    marker_shutdown();
    __atomic_store_n(&gpu_recycle_detach_ack, 0, __ATOMIC_RELEASE);
    __atomic_store_n(&gpu_recycle_detach_req, 1, __ATOMIC_RELEASE);
    pw_stream_trigger_process(pw_stream);
    int detached = 0;
    for (int attempt = 0; attempt < 200; attempt++) {
        if (__atomic_load_n(&gpu_recycle_detach_ack, __ATOMIC_ACQUIRE)) { detached = 1; break; }
        usleep(10000);
    }
    if (!detached) {
        __atomic_store_n(&gpu_recycle_detach_req, 0, __ATOMIC_RELEASE);
        fprintf(stderr, "isp: RAW recycle EGL detach timed out\n");
        return -1;
    }
    pw_thread_loop_stop(pw_loop);
    if (!eglMakeCurrent(gpu_display, EGL_NO_SURFACE, EGL_NO_SURFACE, gpu_context)) {
        __atomic_store_n(&gpu_recycle_detach_req, 0, __ATOMIC_RELEASE);
        fprintf(stderr, "isp: RAW recycle cannot acquire EGL context\n");
        return -1;
    }
    glFinish();
    for (unsigned i = 0; i < GPU_DMABUF_RAW_MAX; i++) {
        if (gpu_dmabuf_fence[i]) { gpu_fence_destroy(gpu_dmabuf_fence[i]); gpu_dmabuf_fence[i] = NULL; }
        if (gpu_raw_dmabuf_tex[i]) { glDeleteTextures(1, &gpu_raw_dmabuf_tex[i]); gpu_raw_dmabuf_tex[i] = 0; }
        if (gpu_raw_dmabuf_img[i] && gpu_raw_dmabuf_img[i] != EGL_NO_IMAGE_KHR) {
            eglDestroyImageKHR(gpu_display, gpu_raw_dmabuf_img[i]);
            gpu_raw_dmabuf_img[i] = EGL_NO_IMAGE_KHR;
        }
        if (gpu_raw_dmabuf_map[i]) {
            munmap(gpu_raw_dmabuf_map[i], gpu_raw_dmabuf_map_len[i]);
            gpu_raw_dmabuf_map[i] = NULL; gpu_raw_dmabuf_map_len[i] = 0;
        }
        if (i < gpu_raw_dmabuf_n && gpu_raw_dmabuf_fd[i] >= 0) {
            close(gpu_raw_dmabuf_fd[i]); gpu_raw_dmabuf_fd[i] = -1;
        }
        pending_valid[i] = 0;
        __atomic_store_n(&gpu_dmabuf_pending[i], 0, __ATOMIC_RELEASE);
    }
    gpu_raw_dmabuf_n = 0;
    gpu_raw_dmabuf_pitch = 0;
    __atomic_store_n(&rawq_tail, __atomic_load_n(&rawq_head, __ATOMIC_ACQUIRE), __ATOMIC_RELEASE);
    eglMakeCurrent(gpu_display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);

    /* The old exports are closed before REQBUFS creates the new generation. */
    gpu_raw_dmabuf = 0;
    int nfd = v4l2_recycle(fd, dev, m, l, queued, r, iw, ih);
    gpu_raw_dmabuf = 1;
    if (nfd < 0) return -1;
    for (unsigned i = 0; i < r->count && i < GPU_DMABUF_RAW_MAX; i++) {
        struct v4l2_buffer b = {0};
        struct v4l2_exportbuffer eb = {0};
        b.type = eb.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
        b.memory = V4L2_MEMORY_MMAP; b.index = eb.index = i;
        eb.flags = O_CLOEXEC | O_RDONLY;
        if (ioctl(nfd, VIDIOC_QUERYBUF, &b) != 0 || ioctl(nfd, VIDIOC_EXPBUF, &eb) != 0) {
            fprintf(stderr, "isp: RAW recycle export failed idx=%u errno=%d\n", i, errno);
            goto recycle_fail;
        }
        gpu_raw_dmabuf_fd[i] = eb.fd;
        gpu_raw_dmabuf_n = i + 1;
        gpu_raw_dmabuf_map[i] = mmap(NULL, b.length, PROT_READ, MAP_SHARED, eb.fd, 0);
        if (gpu_raw_dmabuf_map[i] == MAP_FAILED) {
            gpu_raw_dmabuf_map[i] = NULL;
            fprintf(stderr, "isp: RAW recycle map failed idx=%u errno=%d\n", i, errno);
            goto recycle_fail;
        }
        gpu_raw_dmabuf_map_len[i] = b.length;
    }
    struct v4l2_format fresh_fmt = {0};
    fresh_fmt.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if (ioctl(nfd, VIDIOC_G_FMT, &fresh_fmt) != 0 ||
        fresh_fmt.fmt.pix.bytesperline < (unsigned)iw * 2) {
        fprintf(stderr, "isp: RAW recycle stride query failed\n");
        goto recycle_fail;
    }
    gpu_raw_dmabuf_pitch = fresh_fmt.fmt.pix.bytesperline;
    __atomic_store_n(&gpu_recycle_detach_req, 0, __ATOMIC_RELEASE);
    if (pw_thread_loop_start(pw_loop) != 0) {
        fprintf(stderr, "isp: RAW recycle PipeWire loop restart failed\n");
        goto recycle_fail;
    }
    if (marker_path && marker_path[0]) {
        pthread_mutex_lock(&marker_mu);
        marker_stop = 0;
        pthread_mutex_unlock(&marker_mu);
        if (pthread_create(&marker_thread, NULL, marker_worker, NULL) == 0)
            marker_thread_started = 1;
    }
    fprintf(stderr, "isp: RAW dmabuf fresh exports=%u; published node retained\n", gpu_raw_dmabuf_n);
    return nfd;

recycle_fail:
    /* Any partially-renewed exports belong to a generation that will never
     * be rendered.  Retire them here (exact mapped length, then the fd) and
     * leave the engine fail-closed: the caller breaks and the provider
     * restarts a fresh generation. */
    for (unsigned i = 0; i < gpu_raw_dmabuf_n && i < GPU_DMABUF_RAW_MAX; i++) {
        if (gpu_raw_dmabuf_map[i]) { munmap(gpu_raw_dmabuf_map[i], gpu_raw_dmabuf_map_len[i]);
            gpu_raw_dmabuf_map[i] = NULL; gpu_raw_dmabuf_map_len[i] = 0; }
        if (gpu_raw_dmabuf_fd[i] >= 0) { close(gpu_raw_dmabuf_fd[i]); gpu_raw_dmabuf_fd[i] = -1; }
    }
    gpu_raw_dmabuf_n = 0;
    gpu_raw_dmabuf_pitch = 0;
    __atomic_store_n(&gpu_recycle_detach_req, 0, __ATOMIC_RELEASE);
    close(nfd);
    return -1;
}

/* Mission 12 orientation normalization (provider-boundary authoritative).
 * g_rot: 0=none, 1=cw90, 2=ccw90, 3=180 applied while demosaicing onto the
 * output grid; g_mirror flips the output horizontally.  Bayer parity keys off
 * source coordinates so the existing GRBG site logic stays valid. */
static int g_rot = 0;
static int g_mirror = 0;

/* Mission 12: sensor subdev nodes are renumbered whenever the runtime lease
 * hands CIS clocks between sensors, and the provider resolves the hint path
 * before the switch binds the target sensor.  Resolve the live node by its
 * sysfs name instead, retrying briefly so a just-bound sensor is found. */
static int subdev_label_matches(const char *node_name, const char *sensor) {
    char path[256];
    snprintf(path, sizeof(path), "/sys/class/video4linux/%s/name", node_name);
    FILE *f = fopen(path, "r");
    if (!f) return 0;
    char label[128] = {0};
    fgets(label, sizeof(label), f);
    fclose(f);
    size_t n = strlen(label);
    while (n && (label[n-1] == '\n' || label[n-1] == ' ')) label[--n] = 0;
    if (!sensor || !*sensor) return 1;
    size_t sl = strlen(sensor);
    return n >= sl && memcmp(label, sensor, sl) == 0 && label[sl] == ' ';
}

static int open_sensor_subdev(const char *hint_path, const char *sensor) {
    for (int attempt = 0; attempt < 6; attempt++) {
        /* Extract the node basename from the hint path and check its label. */
        const char *base = strrchr(hint_path, '/');
        base = base ? base + 1 : hint_path;
        if (subdev_label_matches(base, sensor)) {
            int fd = open(hint_path, O_RDWR | O_NONBLOCK);
            if (fd >= 0) return fd;
        }
        DIR *d = opendir("/sys/class/video4linux");
        if (d) {
            struct dirent *de;
            while ((de = readdir(d)) != NULL) {
                if (strncmp(de->d_name, "v4l-subdev", 10) != 0) continue;
                if (!subdev_label_matches(de->d_name, sensor)) continue;
                char dp[64];
                snprintf(dp, sizeof(dp), "/dev/%s", de->d_name);
                int fd = open(dp, O_RDWR | O_NONBLOCK);
                closedir(d);
                if (fd >= 0) return fd;
            }
            closedir(d);
        }
        usleep(500000);
    }
    return open(hint_path, O_RDWR | O_NONBLOCK);
}

int main(int argc, char **argv) {
    /* Separate the engine's own flags from the positional capture/config
     * arguments so --ae/--subdev never shift the positional indices. */
    int ae_enable = 0;
    int src_fps = 0;             /* physical source fps hint (0 = none) */
    int out_fps = 30;            /* published output cadence (front_aux: 24) */
    int idle_streamoff = 0;      /* hardware power-gating grace seconds (0 = off) */
    const char *subdev_path = "/dev/v4l-subdev1";
    const char *sensor_name = NULL;
    char **pos = calloc(argc + 1, sizeof(char *));
    int npos = 0;
    for (int a = 1; a < argc; a++) {
        if (strcmp(argv[a], "--ae") == 0) { ae_enable = 1; }
        else if (strcmp(argv[a], "--subdev") == 0 && a + 1 < argc) { subdev_path = argv[++a]; }
        else if (strcmp(argv[a], "--sensor") == 0 && a + 1 < argc) { sensor_name = argv[++a]; }
        else if (strcmp(argv[a], "--src-fps") == 0 && a + 1 < argc) { src_fps = atoi(argv[++a]); }
        else if (strcmp(argv[a], "--out-fps") == 0 && a + 1 < argc) { out_fps = atoi(argv[++a]); }
        else if (strcmp(argv[a], "--idle-streamoff") == 0 && a + 1 < argc) { idle_streamoff = atoi(argv[++a]); }
        else if (strcmp(argv[a], "--rot") == 0 && a + 1 < argc) {
            const char *r = argv[++a];
            if (!strcmp(r, "none")) g_rot = 0;
            else if (!strcmp(r, "cw")) g_rot = 1;
            else if (!strcmp(r, "ccw")) g_rot = 2;
            else if (!strcmp(r, "180")) g_rot = 3;
            else { fprintf(stderr, "bad --rot %s\n", r); free(pos); return 2; }
        }
        else if (strcmp(argv[a], "--mirror") == 0) { g_mirror = 1; }
        else if (strcmp(argv[a], "--mode-id") == 0 && a + 1 < argc) {
            /* Shared capability identity only; this executable never writes
             * sensor registers.  The runtime/provider lease owns mode ioctl. */
            (void)argv[++a];
        }
        else if (strcmp(argv[a], "--gpu") == 0) { gpu_enabled = 1; }
        else if (strcmp(argv[a], "--dmabuf") == 0) { gpu_enabled = 1; gpu_raw_dmabuf = 1; }
        else { pos[npos++] = argv[a]; }
    }
    int ow = npos > 0 ? atoi(pos[0]) : 1920;
    int oh = npos > 1 ? atoi(pos[1]) : 1080;
    int black = npos > 2 ? atoi(pos[2]) : 64;
    int white = npos > 3 ? atoi(pos[3]) : 1023;
    double rg = npos > 4 ? atof(pos[4]) : 1.0;
    double gg = npos > 5 ? atof(pos[5]) : 1.0;
    double bg = npos > 6 ? atof(pos[6]) : 1.0;
    const char *node = npos > 7 ? pos[7] : "org.nuxel.Camera.main";
    int max_frames = npos > 8 ? atoi(pos[8]) : 0;
    marker_path = npos > 9 ? pos[9] : NULL;
    int iw = npos > 10 ? atoi(pos[10]) : 2016;
    int ih = npos > 11 ? atoi(pos[11]) : 1512;
    const char *dev = npos > 12 ? pos[12] : "/dev/video0";
    if (ow < 160 || ow > 4096 || oh < 120 || oh > 4096) { fprintf(stderr, "bad output dims\n"); free(pos); return 2; }
    if (out_fps < 1 || out_fps > 240) { fprintf(stderr, "bad --out-fps\n"); free(pos); return 2; }
    pub_fps_num = out_fps;

    signal(SIGTERM, on_sig);
    signal(SIGINT, on_sig);
    signal(SIGPIPE, SIG_IGN);
    build_lut(black, white, rg, gg, bg);

    /* AE/AWB: open the sensor subdevice and query its real control ranges. */
    AEState ae;
    int sfd = -1;
    if (ae_enable) {
        sfd = open_sensor_subdev(subdev_path, sensor_name);
        if (sfd < 0 || ae_init(&ae, sfd, 1) != 0) {
            fprintf(stderr, "ae: subdev %s unavailable; AE disabled\n", subdev_path);
            if (sfd >= 0) close(sfd);
            sfd = -1; ae.enabled = 0;
        } else {
            fprintf(stderr, "ae: sensor exp=[%d,%d] gain=[%d,%d] cur exp=%d gain=%d\n",
                    ae.emin, ae.emax, ae.gmin, ae.gmax, ae.exposure, ae.gain);
        }
    } else {
        memset(&ae, 0, sizeof(ae));
    }

    /* When the preview is smaller than the captured mode the demosaic is
     * performed directly on the output grid (see demosaic_nv12_scaled) so
     * no separate videoscale stage is needed: the 4HA 3104x2326 mode was
     * 44 ms/frame through the full-res path, below its 24 fps source. */
    int direct = (ow != iw || oh != ih);
    if (gpu_enabled) {
        if (gpu_init_backend(iw, ih, ow, oh, g_rot, g_mirror, black, white, rg, gg, bg) != 0) {
            fprintf(stderr, "camera-gpu: backend init failed; refusing silent CPU fallback\n");
            free(pos); return 1;
        }
        fprintf(stderr, "camera-gpu: active backend=Mali-G76/Panfrost shader-ISP dmabuf=nv12\n");
    }
    if (pw_publisher_start(node, dev, ow, oh, iw, ih) != 0) {
        fprintf(stderr, "pw publisher start failed\n");
        free(pos);
        return 1;
    }

    int fd = open(dev, O_RDWR | O_NONBLOCK);
    if (fd < 0) { perror("open"); pw_publisher_stop(); free(pos); return 1; }
    struct v4l2_format f = {0}; f.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    f.fmt.pix.width = iw; f.fmt.pix.height = ih; f.fmt.pix.pixelformat = V4L2_PIX_FMT_SGRBG10; f.fmt.pix.field = V4L2_FIELD_NONE;
    if (ioctl(fd, VIDIOC_S_FMT, &f) < 0) { perror("S_FMT"); cleanup_v4l2(fd, NULL, NULL, 0); return 1; }
    struct v4l2_requestbuffers r = {0}; r.count = NBUF; r.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; r.memory = V4L2_MEMORY_MMAP;
    if (ioctl(fd, VIDIOC_REQBUFS, &r) < 0 || r.count < 2) { perror("REQBUFS"); cleanup_v4l2(fd, NULL, NULL, 0); return 1; }
    void *m[64] = {0}; size_t l[64] = {0};
    for (unsigned i = 0; i < r.count; i++) {
        struct v4l2_buffer b = {0}; b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory = V4L2_MEMORY_MMAP; b.index = i;
        if (ioctl(fd, VIDIOC_QUERYBUF, &b) < 0) { cleanup_v4l2(fd, m, l, r.count); return 1; }
        m[i] = mmap(NULL, b.length, PROT_READ | PROT_WRITE, MAP_SHARED, fd, b.m.offset);
        if (m[i] == MAP_FAILED) { perror("mmap"); cleanup_v4l2(fd, m, l, r.count); return 1; }
        l[i] = b.length;
        if (gpu_raw_dmabuf && i < GPU_DMABUF_RAW_MAX) {
            struct v4l2_exportbuffer eb = {0};
            eb.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; eb.index = i; eb.plane = 0;
            eb.flags = O_CLOEXEC | O_RDONLY;
            if (ioctl(fd, VIDIOC_EXPBUF, &eb) == 0 && eb.fd >= 0) {
                gpu_raw_dmabuf_fd[i] = eb.fd;
                /* The exported dmabuf maps cached (unlike the write-combining
                 * V4L2 mmap), so the integrity hash / AE reads are ~10x faster. */
                gpu_raw_dmabuf_map[i] = mmap(NULL, b.length, PROT_READ, MAP_SHARED, eb.fd, 0);
                if (gpu_raw_dmabuf_map[i] == MAP_FAILED) {
                    gpu_raw_dmabuf_map[i] = NULL;
                    fprintf(stderr, "camera-gpu: RAW dmabuf CPU fallback mapping failed idx=%u; dmabuf disabled\n", i);
                    gpu_raw_dmabuf = 0;
                } else gpu_raw_dmabuf_map_len[i] = b.length;
                if (f.fmt.pix.bytesperline > gpu_raw_dmabuf_pitch) gpu_raw_dmabuf_pitch = f.fmt.pix.bytesperline;
                gpu_raw_dmabuf_n = i + 1;
            } else {
                fprintf(stderr, "camera-gpu: VIDIOC_EXPBUF failed idx=%u errno=%d; dmabuf disabled\n", i, errno);
                gpu_raw_dmabuf = 0;
            }
        }
        if (ioctl(fd, VIDIOC_QBUF, &b) < 0) { perror("QBUF"); cleanup_v4l2(fd, m, l, r.count); return 1; }
    }
    if (gpu_raw_dmabuf) {
        if (gpu_raw_dmabuf_pitch == 0) gpu_raw_dmabuf_pitch = (unsigned)iw * 2;
        fprintf(stderr, "camera-gpu: RAW dmabuf export active buffers=%u pitch=%u (zero-copy)\n", gpu_raw_dmabuf_n, gpu_raw_dmabuf_pitch);
    }
    unsigned char queued[64]; memset(queued, 0, sizeof(queued));
    unsigned type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if (ioctl(fd, VIDIOC_STREAMON, &type) < 0) { perror("STREAMON"); cleanup_v4l2(fd, m, l, r.count); return 1; }
    for (unsigned i = 0; i < r.count && i < 64; i++) queued[i] = 1;

    struct pollfd p = { .fd = fd, .events = POLLIN };
    size_t raw_sz = (size_t)iw * ih * 2;
    uint8_t *scratch = aligned_alloc(64, raw_sz);
    uint8_t *nv12 = aligned_alloc(64, (size_t)iw * ih * 3 / 2);
    if (!scratch || !nv12) { fprintf(stderr, "alloc failed\n"); cleanup_v4l2(fd, m, l, r.count); return 1; }

    if (marker_path && marker_path[0] && !marker_thread_started) {
        if (pthread_create(&marker_thread, NULL, marker_worker, NULL) == 0) marker_thread_started = 1;
    }
    uint64_t frames = 0, gaps = 0, converted = 0, src_frames = 0; int last_seq = -1;
    double t0 = 0;
    /* Active delivered-stream time: sum the inter-frame intervals while
     * frames are actually flowing (each gap capped, so consumer-idle gaps and
     * STREAMOFF pauses are excluded).  wall/fps then describe the real
     * cadence of this engagement, not the cumulative engine lifetime across
     * multiple consumer sessions. */
    double active_wall = 0.0; double last_frame_t = 0.0;
    /* Deliberate frame-rate conversion.  A physical source that runs faster
     * than the 30 fps preview cadence (S5K3P9: 60 fps) would fill the 12-slot
     * DMA ring while the integer-LUT demosaic is still working, and the
     * driver would then drop source frames (sequence jumps).  With --src-fps
     * given, DQBUF every source frame and immediately re-queue the ones that
     * are not selected for the 30 fps output cadence, counting them as
     * intentional conversions -- never as unexplained gaps.  src_frames and
     * converted keep the accounting honest. */
    int step = 1;
    if (src_fps > 30) {
        step = (src_fps + 15) / 30;   /* 60 -> 2, 45 -> 2, 90 -> 3 */
        if (step < 1) step = 1;
    }
    int slot_cnt = 0;
    /* MISSION-13 stall recovery: a capture stall recycles the V4L2 fd inside
     * the running generation instead of exiting, so the published PipeWire
     * node survives and linked portal consumers resume seamlessly.  Bounded:
     * more than 5 consecutive recoveries without frame progress ends the
     * generation for the provider's fresh-engine restart. */
    int starve_recycles = 0;
    /* MemFd compatibility cadence guard state (see the capture-loop guard). */
    int memfd_decimate_flip = 0, memfd_decimate_logged = 0;
    uint64_t src_at_recycle = 0;
    /* Consumer-aware hardware gating (Mission 13): the published node stays
     * alive for portal discovery, but the physical sensor only streams while a
     * PipeWire consumer is linked.  After --idle-streamoff seconds without any
     * active consumer the VB2 queue is drained and STREAMOFF powers the sensor
     * down; when a consumer links again the buffers are re-queued and STREAMON
     * resumes capture.  Without the flag the qualified Mission 12 behaviour
     * (sensor streams for the whole engine lifetime) is preserved. */
    int timeouts = 0;
    unsigned raw_fence_wait_ticks = 0;
    unsigned eagain = 0;        /* consecutive readable-but-no-buffer DQBUF spins */
    int streaming = 1;
    double idle_since = mono_now();
    while (!stop && (max_frames == 0 || (int64_t)frames < max_frames)) {
        if (gpu_raw_dmabuf) gpu_dmabuf_reap(fd, pending_v4l2, queued);
        if (idle_streamoff > 0) {
            int active = __atomic_load_n(&pub_active, __ATOMIC_ACQUIRE);
            if (active) {
                idle_since = mono_now();
                if (!streaming) {
                    if (gpu_raw_dmabuf) {
                        int nfd = v4l2_recycle_raw_idle(fd, dev, m, l, queued, &r, iw, ih);
                        if (nfd < 0) {
                            fprintf(stderr, "isp: in-generation V4L2 recycle failed after %llu frames; ending generation\n",
                                    (unsigned long long)frames);
                            break;
                        }
                        fd = nfd; p.fd = fd; streaming = 1;
                        fprintf(stderr, "isp: consumer linked; RAW capture generation renewed (%u bufs)\n", r.count);
                        continue;
                    }
                    /* Consumer relinked after an idle hardware power-down.
                     * Every in-generation STREAMON trick fails on this driver
                     * (observed live); what demonstrably works is a full V4L2
                     * lifecycle, so recycle the capture fd inside the running
                     * generation.  The published PipeWire node and AE state are
                     * untouched, so consumers resume seamlessly. */
                    int nfd = v4l2_recycle(fd, dev, m, l, queued, &r, iw, ih);
                    if (nfd < 0) {
                        streaming = 1; /* wedge guard recycles the generation */
                        fprintf(stderr, "isp: resume reopen failed; relying on starvation-guard recycle\n");
                    } else {
                        fd = nfd;
                        p.fd = fd;
                        streaming = 1;
                        fprintf(stderr, "isp: consumer linked; V4L2 fd recycled + STREAMON (%u bufs)\n", r.count);
                    }
                }
            } else {
                double now2 = mono_now();
                if (streaming && now2 - idle_since >= (double)idle_streamoff) {
                    unsigned t2 = V4L2_BUF_TYPE_VIDEO_CAPTURE;
                    /* Keep every buffer queued across the power-down.  This
                     * driver rejects REQBUFS realloc on an open fd, and a full
                     * drain followed by plain STREAMON never resumes capture
                     * (observed live: DQBUF EAGAIN forever).  Queued buffers
                     * survive STREAMOFF here, so resume is just STREAMON. */
                    ioctl(fd, VIDIOC_STREAMOFF, &t2);
                    streaming = 0;
                    fprintf(stderr, "isp: no consumers for %ds; sensor STREAMOFF\n", idle_streamoff);
                }
            }
        }
        if (!streaming) {
            /* Sensor is powered down (consumer-aware gating).  Polling a
             * STREAMOFF capture fd reports POLLERR/hangup on this driver and
             * would end the generation, so idle generations simply wait and
             * re-check consumer linkage instead. */
            usleep(100 * 1000);
            continue;
        }
        /* GPU completion clears gpu_dmabuf_pending on the PipeWire data loop,
         * but the capture thread must run gpu_dmabuf_reap to QBUF that RAW
         * buffer.  With every V4L2 buffer held, a three-second poll cannot
         * wake for that completion and turns 60 FPS into short bursts.  Poll
         * briefly only while RAW ownership is outstanding; a timeout kicks
         * the data loop to retire fences.  Keep the original 30 s recovery
         * budget for a genuinely stuck GPU or sensor. */
        unsigned raw_inflight = 0;
        if (gpu_raw_dmabuf && __atomic_load_n(&pw_streaming_flag, __ATOMIC_ACQUIRE)) {
            for (unsigned i = 0; i < r.count && i < GPU_DMABUF_RAW_MAX; i++)
                raw_inflight += pending_valid[i] != 0;
        }
        if (!raw_inflight) raw_fence_wait_ticks = 0;
        int poll_ms = raw_inflight ? 100 : 3000;
        int pr = poll(&p, 1, poll_ms);
        if (pr < 0) {
            if (errno == EINTR) continue;
            fprintf(stderr, "isp: capture poll failed errno=%d (%s) after %llu frames; ending generation\n",
                    errno, strerror(errno), (unsigned long long)frames);
            break;
        }
        if (stop) break;
        if (pr == 0 && raw_inflight) {
            pw_stream_trigger_process(pw_stream);
            if (++raw_fence_wait_ticks < 30) continue;
            raw_fence_wait_ticks = 0;
        }
        struct v4l2_buffer b = {0}; b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory = V4L2_MEMORY_MMAP;
        if (ioctl(fd, VIDIOC_DQBUF, &b) < 0) {
            /* MISSION-13: a capture stall recycles the V4L2 fd inside this
             * generation instead of exiting.  The published PipeWire node stays
             * alive, so linked portal consumers (Snapshot/Cosmic/Nuxel Camera)
             * keep their links and resume seamlessly when DMA returns; only a
             * recycle failure or >5 consecutive recoveries without frame
             * progress ends the generation for the provider's fresh-engine
             * restart (bounded Mission 12 crash-recovery semantics). */
            if (errno != EAGAIN) {
                int nfd = gpu_raw_dmabuf
                    ? v4l2_recycle_raw_idle(fd, dev, m, l, queued, &r, iw, ih)
                    : v4l2_recycle(fd, dev, m, l, queued, &r, iw, ih);
                if (nfd < 0) {
                    fprintf(stderr, "isp: in-generation V4L2 recycle failed after %llu frames; ending generation\n",
                            (unsigned long long)frames);
                    break;
                }
                fd = nfd; p.fd = fd; timeouts = 0; eagain = 0;
                starve_recycles++; src_at_recycle = src_frames;
                if (starve_recycles > 5) {
                    fprintf(stderr, "isp: starvation recycle budget exhausted (%d recycles without frame progress, src_frames=%llu); ending generation\n",
                            starve_recycles, (unsigned long long)src_frames);
                    break;
                }
                continue;
            }
            if (pr > 0) {
                /* The fd reports readable but no buffer ever completes: the
                 * driver is in a hangup-like state.  Back off and count it as
                 * starvation; after the bounded budget, recycle the fd in place. */
                usleep(50 * 1000);
                if (++eagain >= 20) {
                    eagain = 0;
                    if (++timeouts >= 6) {
                        int nfd = gpu_raw_dmabuf
                            ? v4l2_recycle_raw_idle(fd, dev, m, l, queued, &r, iw, ih)
                            : v4l2_recycle(fd, dev, m, l, queued, &r, iw, ih);
                        timeouts = 0;
                        if (nfd < 0) {
                            fprintf(stderr, "isp: in-generation V4L2 recycle failed after %llu frames; ending generation\n",
                                    (unsigned long long)frames);
                            break;
                        }
                        fd = nfd; p.fd = fd;
                        starve_recycles++; src_at_recycle = src_frames;
                        if (starve_recycles > 5) {
                            fprintf(stderr, "isp: starvation recycle budget exhausted (%d recycles without frame progress, src_frames=%llu); ending generation\n",
                                    starve_recycles, (unsigned long long)src_frames);
                            break;
                        }
                    }
                }
            } else {
                /* Genuine capture starvation: after 10 consecutive 3 s timeouts
                 * (30 s), recycle the fd in place instead of exiting. */
                if (++timeouts >= 10) {
                    int nfd = gpu_raw_dmabuf
                        ? v4l2_recycle_raw_idle(fd, dev, m, l, queued, &r, iw, ih)
                        : v4l2_recycle(fd, dev, m, l, queued, &r, iw, ih);
                    timeouts = 0;
                    if (nfd < 0) {
                        fprintf(stderr, "isp: in-generation V4L2 recycle failed after %llu frames; ending generation\n",
                                (unsigned long long)frames);
                        break;
                    }
                    fd = nfd; p.fd = fd;
                    starve_recycles++; src_at_recycle = src_frames;
                    if (starve_recycles > 5) {
                        fprintf(stderr, "isp: starvation recycle budget exhausted (%d recycles without frame progress, src_frames=%llu); ending generation\n",
                                starve_recycles, (unsigned long long)src_frames);
                        break;
                    }
                }
            }
            continue;
        }
        eagain = 0; timeouts = 0; raw_fence_wait_ticks = 0;
        queued[b.index] = 0;
        int held_for_gpu = 0;
        if (stop) { if (ioctl(fd, VIDIOC_QBUF, &b) == 0) queued[b.index] = 1; break; }
        if (last_seq >= 0 && (int)b.sequence > last_seq + 1)
            gaps += (unsigned)((int)b.sequence - last_seq - 1);
        /* A sequence reset (generation restart / sensor re-S_FMT) is not a
         * gap and must never underflow the unsigned counter. */
        last_seq = b.sequence;
        src_frames++;
        if (src_frames != src_at_recycle) { starve_recycles = 0; src_at_recycle = src_frames; }
        slot_cnt++;
        if (slot_cnt < step) {
            /* intentional source frame: requeue immediately, do not demosaic */
            converted++;
            if (ioctl(fd, VIDIOC_QBUF, &b) == 0) { queued[b.index] = 1; } else { fprintf(stderr, "isp: V4L2 QBUF failed errno=%d (%s) after %llu frames; ending generation\n", errno, strerror(errno), (unsigned long long)frames); break; }
            continue;
        }
        slot_cnt = 0;
        if (b.bytesused == raw_sz && !(b.flags & V4L2_BUF_FLAG_ERROR)) {
            /* MemFd compatibility cadence guard: a consumer that negotiated
             * plain NV12 MemFd on a source faster than the 30 fps preview
             * cadence (GPU full-rate default passes no --src-fps decimation)
             * gets per-frame CPU demosaic at ~31 fps against a 60 fps sensor.
             * The capture ring fills, the driver drops source frames, and the
             * wedge silently ends the generation (observed live: gaps=1386 in
             * 47.8 s of GTK engagement, then rc=0 with every consumer dead).
             * Decimate to the qualified 30 fps cadence by requeueing every
             * other selected source frame as an intentional conversion;
             * DMA-BUF consumers keep the full-rate GPU path untouched. */
            /* out_fps is the published cadence: GPU full-rate mode passes no
             * --src-fps decimation for a 60 fps source (src_fps stays 0 and
             * step stays 1), so key the guard on the configured output
             * cadence.  front_aux (--out-fps 24) never engages it. */
            if (out_fps > 30 && step == 1 &&
                !__atomic_load_n(&gpu_dmabuf_negotiated, __ATOMIC_ACQUIRE) &&
                (gpu_raw_dmabuf || !gpu_enabled) && !gpu_memfd_unguarded) {
                memfd_decimate_flip ^= 1;
                if (memfd_decimate_flip) {
                    converted++;
                    if (!memfd_decimate_logged) {
                        memfd_decimate_logged = 1;
                        fprintf(stderr, "isp: MemFd consumer at %d fps output cadence; decimating to the unqualified-path 30 fps preview cadence\n", out_fps);
                    }
                    if (ioctl(fd, VIDIOC_QBUF, &b) == 0) queued[b.index] = 1; else { fprintf(stderr, "isp: V4L2 QBUF failed errno=%d (%s) after %llu frames; ending generation\n", errno, strerror(errno), (unsigned long long)frames); break; }
                    continue;
                }
            }
            uint8_t *rawcur = scratch;
            uint8_t *gs = NULL;
            if (gpu_raw_dmabuf) {
                /* Zero-copy RAW: no CPU staging copy at all.  The GPU reads
                 * the exported V4L2 DMA-BUF directly.  Marker/AE still read
                 * the mmap for integrity and exposure statistics. */
                gs = pw_publisher_gpu_reserve();
                if (!gs) { if (ioctl(fd, VIDIOC_QBUF, &b) == 0) queued[b.index] = 1; continue; }
                uint64_t t_c0 = gpu_clock_ns();
                /* Integrity marker: the bridge's attestation TTL is 20 s, so
                 * hashing the 8 MB RAW from the write-combining mmap on every
                 * 60 fps frame (~18 ms each) is pointless overhead.  Refresh
                 * it ~4x/s; the hash is still a real, fresh RAW frame hash. */
                const uint8_t *rawread = gpu_raw_dmabuf_map[b.index] ? gpu_raw_dmabuf_map[b.index] : m[b.index];
                uint64_t nowm = gpu_clock_ns();
                if (marker_path && nowm - marker_last_ns >= 4000000000ULL) {
                    marker_last_ns = nowm;
                    /* Off-hot-path hashing: copy the (cached) RAW and let the
                     * marker worker SHA-256 it. */
                    marker_submit(rawread, raw_sz, b.sequence, iw, ih, (int)b.index);
                }
                uint64_t t_c1 = gpu_clock_ns();
                gpu_markerns += t_c1 - t_c0;
                if (ae.enabled && sfd >= 0 && (frames % 15) == 0) {
                    chan_stats st = frame_stats_sampled(rawread, iw, ih, black);
                    ae_update(&ae, sfd, st);
                    build_lut(black, white, ae.cur_rg, 1.0, ae.cur_bg);
                }
                gpu_aens += gpu_clock_ns() - t_c1;
                if (frames == 0) t0 = mono_now();
                { double nowf = mono_now();
                  if (last_frame_t > 0.0) { double d = nowf - last_frame_t; if (d > 0.0 && d < 0.25) active_wall += d; }
                  last_frame_t = nowf; }
                if (!__atomic_load_n(&gpu_dmabuf_negotiated, __ATOMIC_ACQUIRE) && !gpu_memfd_render) {
                    /* MemFd compatibility: finish CPU conversion while the
                     * V4L2 buffer is still ours, then publish the NV12 slot.
                     * The exported RAW mapping is expensive for random CPU
                     * reads, so stage it into cached scratch first.  This
                     * copy belongs only to MemFd fallback, never DmaBuf. */
                    uint64_t copy_start = gpu_clock_ns();
                    if (copy_raw_stoppable(scratch, rawread, (size_t)ih, (size_t)iw * 2) != 0) {
                        if (ioctl(fd, VIDIOC_QBUF, &b) == 0) queued[b.index] = 1;
                        break;
                    }
                    gpu_copyns += gpu_clock_ns() - copy_start;
                    gpu_copy_raw++;
                    uint64_t demosaic_start = gpu_clock_ns();
                    demosaic_nv12_scaled(scratch, gpu_raw_w * 2, gs,
                                         gpu_raw_w, gpu_raw_h, pub_ow, pub_oh, gpu_rot, gpu_mirror);
                    memfd_demosaic_ns += gpu_clock_ns() - demosaic_start;
                    memfd_demosaic_frames++;
                    pw_publisher_push_gpu_slot_idx(b.sequence,
                        (int64_t)b.timestamp.tv_sec * 1000000000 + (int64_t)b.timestamp.tv_usec * 1000, -1);
                } else {
                    /* Publish ownership before the PipeWire trigger: the data
                     * loop can finish this frame before the capture thread gets
                     * past push_gpu_slot_idx(). */
                    pending_v4l2[b.index] = b;
                    pending_valid[b.index] = 1;
                    __atomic_store_n(&gpu_dmabuf_pending[b.index], 1, __ATOMIC_RELEASE);
                    held_for_gpu = 1;
                    pw_publisher_push_gpu_slot_idx(b.sequence,
                        (int64_t)b.timestamp.tv_sec * 1000000000 + (int64_t)b.timestamp.tv_usec * 1000, (int)b.index);
                }
                frames++;
            } else {
            if (gpu_enabled) {
                gs = pw_publisher_gpu_reserve();
                if (!gs) { if (ioctl(fd, VIDIOC_QBUF, &b) == 0) queued[b.index] = 1; continue; }
                /* The raw texture is shared by every slot; wait for the
                 * previous frame's GPU render to finish reading it before
                 * overwriting the texture with this frame. */
                rawcur = gs;
            }
            uint64_t t_c0 = gpu_clock_ns();
            if (copy_raw_stoppable(rawcur, m[b.index], (size_t)ih, (size_t)iw * 2) != 0) {
                if (ioctl(fd, VIDIOC_QBUF, &b) == 0) queued[b.index] = 1;
                break;
            }
            uint64_t t_c1 = gpu_clock_ns();
            if (gpu_enabled) gpu_copyns += t_c1 - t_c0;
            if (marker_path) write_marker(b.sequence, rawcur, raw_sz, iw, ih);
            uint64_t t_c2 = gpu_clock_ns();
            if (gpu_enabled) gpu_markerns += t_c2 - t_c1;
            if (ae.enabled && sfd >= 0 && (frames % 15) == 0) {
                chan_stats st = frame_stats(rawcur, iw, ih, black);
                ae_update(&ae, sfd, st);
                /* Rebuild the software gains from the converged grey-world AWB. */
                build_lut(black, white, ae.cur_rg, 1.0, ae.cur_bg);
            }
            uint64_t t_c3 = gpu_clock_ns();
            if (gpu_enabled) gpu_aens += t_c3 - t_c2;
            if (frames == 0) t0 = mono_now();
            { double nowf = mono_now();
              if (last_frame_t > 0.0) { double d = nowf - last_frame_t; if (d > 0.0 && d < 0.25) active_wall += d; }
              last_frame_t = nowf; }
            if (gpu_enabled) {
                pw_publisher_push_gpu_slot(b.sequence,
                    (int64_t)b.timestamp.tv_sec * 1000000000 + (int64_t)b.timestamp.tv_usec * 1000);
            } else {
                if (direct)
                    demosaic_nv12_scaled(scratch, iw * 2, nv12, iw, ih, ow, oh, g_rot, g_mirror);
                else
                    demosaic_nv12(scratch, iw * 2, nv12, iw, ih);
                pw_publisher_push(nv12, b.sequence, (int64_t)b.timestamp.tv_sec * 1000000000 + (int64_t)b.timestamp.tv_usec * 1000);
            }
            frames++;
            }
        }
        if (!held_for_gpu) {
            if (ioctl(fd, VIDIOC_QBUF, &b) == 0) { queued[b.index] = 1; } else { fprintf(stderr, "isp: V4L2 QBUF failed errno=%d (%s) after %llu frames; ending generation\n", errno, strerror(errno), (unsigned long long)frames); break; }
        }
    }
    /* The marker worker may still be reading a captured RAW mapping.  Join
     * it before the publisher releases exported DMA-BUF maps and EGL imports. */
    marker_shutdown();
    pw_publisher_stop();
    double t1 = mono_now();
    double wall = (frames > 1 && active_wall > 0.0) ? active_wall : (frames > 0 ? (t1 - t0) : 0.0);
    char statsline[512];
    snprintf(statsline, sizeof(statsline),
            "isp: frames=%llu gaps=%llu converted=%llu src_frames=%llu "
            "src_fps=%d step=%d wall=%.3fs fps=%.1f "
            "pw_triggers=%llu pw_queued=%llu pw_nobuf=%llu pw_nobuf_busy=%llu pw_nobuf_empty=%llu "
            "gpu_backend=%s gpu_frames=%llu copy_raw=%llu copy_pub=%llu gpu_dropped=%llu",
            (unsigned long long)frames, (unsigned long long)gaps,
            (unsigned long long)converted, (unsigned long long)src_frames,
            src_fps, step, wall, wall > 0 ? frames / wall : 0.0,
            (unsigned long long)__atomic_load_n(&pub_triggers, __ATOMIC_RELAXED),
            (unsigned long long)__atomic_load_n(&pub_queued, __ATOMIC_RELAXED),
            (unsigned long long)__atomic_load_n(&pub_nobuf, __ATOMIC_RELAXED),
            (unsigned long long)__atomic_load_n(&pub_nobuf_busy, __ATOMIC_RELAXED),
            (unsigned long long)__atomic_load_n(&pub_nobuf_empty, __ATOMIC_RELAXED),
            gpu_enabled ? "Mali-G76/Panfrost-shader-ISP" : "cpu-fallback",
            (unsigned long long)gpu_frames, (unsigned long long)gpu_copy_raw, (unsigned long long)gpu_copy_pub, (unsigned long long)gpu_dropped);
    if (gpu_enabled && gpu_frames)
        fprintf(stderr, "camera-gpu: markerhash calls=%llu mean=%.2fms\n", (unsigned long long)marker_hash_calls, marker_hash_calls?(double)marker_hash_ns/marker_hash_calls/1e6:0.0);
    if (gpu_enabled && gpu_frames)
        fprintf(stderr, "camera-gpu: markersubmit calls=%llu mean=%.2fms max=%.2fms\n", (unsigned long long)marker_submit_calls, marker_submit_calls?(double)marker_submit_ns/marker_submit_calls/1e6:0.0, (double)marker_submit_max/1e6);
    if (gpu_enabled && gpu_frames)
        fprintf(stderr, "camera-gpu: capture mean copy=%.3fms marker=%.3fms ae=%.3fms frames=%llu\n",
                (double)gpu_copyns / gpu_frames / 1e6,
                (double)gpu_markerns / gpu_frames / 1e6,
                (double)gpu_aens / gpu_frames / 1e6,
                (unsigned long long)gpu_frames);
    if (gpu_enabled && gpu_frames)
        fprintf(stderr, "camera-gpu: mean upload=%.3fms submit=%.3fms finish_wait=%.3fms fence_wait=%.3fms fences=%llu fence_waits=%llu frames=%llu\n",
                (double)gpu_upload_ns / gpu_frames / 1e6,
                (double)gpu_submit_ns / gpu_frames / 1e6,
                (double)gpu_finish_ns / gpu_frames / 1e6,
                (double)gpu_fence_ns / (gpu_fence_waits ? gpu_fence_waits : 1) / 1e6,
                (unsigned long long)gpu_fences,
                (unsigned long long)gpu_fence_waits,
                (unsigned long long)gpu_frames);
    /* stderr for the live journal; stdout duplicate for the provider's
     * supervisor to parse after exit (its engine-stderr pipe is inherited). */
    fprintf(stderr, "%s\n", statsline);
    if (memfd_demosaic_frames)
        fprintf(stderr, "isp: MemFd CPU demosaic frames=%llu total=%.3fs mean=%.3fms (RAW staging and publication copies excluded)\n",
                (unsigned long long)memfd_demosaic_frames,
                (double)memfd_demosaic_ns / 1e9,
                (double)memfd_demosaic_ns / memfd_demosaic_frames / 1e6);
    if (gpu_memfd_read_frames)
        fprintf(stderr, "isp: MemFd GPU readback frames=%llu total=%.3fs mean=%.3fms (GPU render and completion excluded)\n",
                (unsigned long long)gpu_memfd_read_frames,
                (double)gpu_memfd_read_ns / 1e9,
                (double)gpu_memfd_read_ns / gpu_memfd_read_frames / 1e6);
    fprintf(stdout, "%s\n", statsline);
    fflush(stdout);

    fprintf(stderr, "pub: full=%llu pending=%u inactive=%llu stale=%llu\n", (unsigned long long)pub_full, pub_head-pub_tail, (unsigned long long)pub_inactive, (unsigned long long)pub_stale);
    cleanup_v4l2(fd, m, l, r.count);
    free(scratch); free(nv12);
    if (sfd >= 0) close(sfd);
    free(pos);
    /* pw_publisher_stop() already destroyed the stream, core, context and loop
     * and freed the publish slots.  pipewire 0.3.x's pw_deinit() aborts with a
     * heap double-free on this target after that teardown (observed as "double
     * free or corruption (out)" + core dump).  The process is exiting anyway;
     * skip the library deinit and let the kernel reclaim the remainder. */
    fflush(stderr);
    _exit(0);
}
