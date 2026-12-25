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

static void write_marker(uint64_t seq, const uint8_t *raw, size_t rawlen, int w, int h) {
    if (!marker_path) return;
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
                /* source rotated 90 deg clockwise to upright: display row maps
                 * along the source's width, display column reverses its height. */
                int a = crop_x + (int)(((int64_t)oxx * crop_w) / OW);
                int b = crop_y + (int)(((int64_t)oy * crop_h) / OH);
                sx = b; sy = H - 1 - a;
            } else if (rot == 2) {
                /* source rotated 90 deg counterclockwise to upright. */
                int a = crop_x + (int)(((int64_t)oxx * crop_w) / OW);
                int b = crop_y + (int)(((int64_t)oy * crop_h) / OH);
                sx = W - 1 - b; sy = a;
            } else if (rot == 3) {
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
    if (state == PW_STREAM_STATE_STREAMING) {
        __atomic_add_fetch(&pub_generation, 1, __ATOMIC_RELEASE);
        __atomic_store_n(&pub_active, 1, __ATOMIC_RELEASE);
    } else __atomic_store_n(&pub_active, 0, __ATOMIC_RELEASE);
    if (state == PW_STREAM_STATE_ERROR && error)
        fprintf(stderr, "pw_stream error: %s\n", error);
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
    params[n++] = spa_pod_builder_add_object(&b,
        SPA_TYPE_OBJECT_ParamBuffers, SPA_PARAM_Buffers,
        SPA_PARAM_BUFFERS_buffers, SPA_POD_CHOICE_RANGE_Int(8, 2, 32),
        SPA_PARAM_BUFFERS_blocks,  SPA_POD_Int(1),
        SPA_PARAM_BUFFERS_size,    SPA_POD_Int((int32_t)(ysize + uvsize)),
        SPA_PARAM_BUFFERS_stride,  SPA_POD_Int(pub_ow),
        SPA_PARAM_BUFFERS_dataType, SPA_POD_CHOICE_FLAGS_Int((1 << SPA_DATA_MemFd) |
                                                              (1 << SPA_DATA_MemPtr)));
    params[n++] = spa_pod_builder_add_object(&b,
        SPA_TYPE_OBJECT_ParamMeta, SPA_PARAM_Meta,
        SPA_PARAM_META_type, SPA_POD_Id(SPA_META_Header),
        SPA_PARAM_META_size, SPA_POD_Int(sizeof(struct spa_meta_header)));
    params[n++] = spa_pod_builder_add_object(&b,
        SPA_TYPE_OBJECT_ParamMeta, SPA_PARAM_Meta,
        SPA_PARAM_META_type, SPA_POD_Id(SPA_META_VideoCrop),
        SPA_PARAM_META_size, SPA_POD_Int(sizeof(struct spa_meta_region)));
    pw_stream_update_params(pw_stream, params, n);
}

/* Called on the PipeWire data loop before the triggered cycle consumes
 * the queued frame. A busy buffer remains owned by its consumer. */
static void pw_on_process(void *userdata) {
    (void)userdata;
    __atomic_add_fetch(&pub_triggers, 1, __ATOMIC_RELAXED);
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
    struct spa_buffer *buf = b->buffer;
    struct spa_data *d = &buf->datas[0];
    size_t framesz = (size_t)pub_ow * pub_oh * 3 / 2;
    if (d->data == NULL || d->chunk == NULL) { pw_stream_queue_buffer(pw_stream, b); return; }
    d->chunk->offset = 0;
    d->chunk->stride = pub_ow;
    d->chunk->size = (uint32_t)framesz;
    uint8_t *dst = (uint8_t *)d->data + d->chunk->offset;
    unsigned slot = tail % PUB_SLOTS;
    memcpy(dst, pub_frame + slot * pub_size, framesz);
    uint64_t seq = pub_sequences[slot];
    int64_t pts = pub_times[slot];
    struct spa_meta_header *h = spa_buffer_find_meta_data(buf, SPA_META_Header, sizeof(*h));
    if (h) {
        h->flags = 0;
        h->offset = 0;
        h->pts = pts;
        h->dts_offset = 0;
        h->seq = seq;
    }
    __atomic_add_fetch(&pub_queued, 1, __ATOMIC_RELAXED);
    pw_stream_queue_buffer(pw_stream, b);
    __atomic_store_n(&pub_tail, tail + 1, __ATOMIC_RELEASE);
}

static const struct pw_stream_events pw_stream_events = {
    PW_VERSION_STREAM_EVENTS,
    .state_changed = pw_on_state_changed,
    .param_changed = pw_on_param_changed,
    .process = pw_on_process,
};

/* Create the org.nuxel.Camera.main Video/Source node (no data flow yet). */
static int pw_publisher_start(const char *node_name, const char *dev,
                              int ow, int oh, int iw, int ih) {
    pub_ow = ow; pub_oh = oh;
    pub_size = (size_t)ow * oh * 3 / 2;
    pub_frame = calloc(PUB_SLOTS, pub_size);
    if (!pub_frame) return -1;
    pub_head = pub_tail = 0;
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
    const struct spa_pod *params[1];
    params[0] = spa_pod_builder_add_object(&b,
        SPA_TYPE_OBJECT_Format, SPA_PARAM_EnumFormat,
        SPA_FORMAT_mediaType,    SPA_POD_Id(SPA_MEDIA_TYPE_video),
        SPA_FORMAT_mediaSubtype, SPA_POD_Id(SPA_MEDIA_SUBTYPE_raw),
        SPA_FORMAT_VIDEO_format, SPA_POD_Id(SPA_VIDEO_FORMAT_NV12),
        SPA_FORMAT_VIDEO_size,   SPA_POD_Rectangle(&size),
        SPA_FORMAT_VIDEO_framerate, SPA_POD_Fraction(&fps));
    pw_thread_loop_lock(pw_loop);
    int crc = pw_stream_connect(pw_stream, PW_DIRECTION_OUTPUT, PW_ID_ANY,
                                PW_STREAM_FLAG_DRIVER | PW_STREAM_FLAG_MAP_BUFFERS | PW_STREAM_FLAG_RT_PROCESS,
                                params, 1);
    pw_thread_loop_unlock(pw_loop);
    if (crc < 0)
        return -1;
    if (pw_thread_loop_start(pw_loop) < 0) return -1;
    (void)iw; (void)ih;
    return 0;
}

/* Publish a finished NV12 frame: copy it into the shared publish slot and
 * trigger one graph cycle.  Never blocks on the pool. */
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
    if (pw_loop) pw_thread_loop_stop(pw_loop);
    if (pw_loop) pw_thread_loop_lock(pw_loop);
    if (pw_stream) { pw_stream_destroy(pw_stream); pw_stream = NULL; }
    if (pw_core) { pw_core_disconnect(pw_core); pw_core = NULL; }
    if (pw_loop) pw_thread_loop_unlock(pw_loop);
    if (pw_context) { pw_context_destroy(pw_context); pw_context = NULL; }
    if (pw_loop) { pw_thread_loop_destroy(pw_loop); pw_loop = NULL; }
    if (pub_frame) { free(pub_frame); pub_frame = NULL; }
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
        if (ioctl(fd, VIDIOC_QBUF, &b) < 0) { perror("QBUF"); cleanup_v4l2(fd, m, l, r.count); return 1; }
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

    uint64_t frames = 0, gaps = 0, converted = 0, src_frames = 0; int last_seq = -1;
    double t0 = 0;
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
    uint64_t src_at_recycle = 0;
    /* Consumer-aware hardware gating (Mission 13): the published node stays
     * alive for portal discovery, but the physical sensor only streams while a
     * PipeWire consumer is linked.  After --idle-streamoff seconds without any
     * active consumer the VB2 queue is drained and STREAMOFF powers the sensor
     * down; when a consumer links again the buffers are re-queued and STREAMON
     * resumes capture.  Without the flag the qualified Mission 12 behaviour
     * (sensor streams for the whole engine lifetime) is preserved. */
    int timeouts = 0;
    unsigned eagain = 0;        /* consecutive readable-but-no-buffer DQBUF spins */
    int streaming = 1;
    double idle_since = mono_now();
    while (!stop && (max_frames == 0 || (int64_t)frames < max_frames)) {
        if (idle_streamoff > 0) {
            int active = __atomic_load_n(&pub_active, __ATOMIC_ACQUIRE);
            if (active) {
                idle_since = mono_now();
                if (!streaming) {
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
        int pr = poll(&p, 1, 3000);
        if (pr < 0) { if (errno == EINTR) continue; break; }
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
                int nfd = v4l2_recycle(fd, dev, m, l, queued, &r, iw, ih);
                if (nfd < 0) break;
                fd = nfd; p.fd = fd; timeouts = 0; eagain = 0;
                starve_recycles++; src_at_recycle = src_frames;
                if (starve_recycles > 5) break;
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
                        int nfd = v4l2_recycle(fd, dev, m, l, queued, &r, iw, ih);
                        timeouts = 0;
                        if (nfd < 0) break;
                        fd = nfd; p.fd = fd;
                        starve_recycles++; src_at_recycle = src_frames;
                        if (starve_recycles > 5) break;
                    }
                }
            } else {
                /* Genuine capture starvation: after 10 consecutive 3 s timeouts
                 * (30 s), recycle the fd in place instead of exiting. */
                if (++timeouts >= 10) {
                    int nfd = v4l2_recycle(fd, dev, m, l, queued, &r, iw, ih);
                    timeouts = 0;
                    if (nfd < 0) break;
                    fd = nfd; p.fd = fd;
                    starve_recycles++; src_at_recycle = src_frames;
                    if (starve_recycles > 5) break;
                }
            }
            continue;
        }
        eagain = 0; timeouts = 0;
        queued[b.index] = 0;
        if (last_seq >= 0 && (int)b.sequence != last_seq + 1) gaps += (int)b.sequence - last_seq - 1;
        last_seq = b.sequence;
        src_frames++;
        if (src_frames != src_at_recycle) { starve_recycles = 0; src_at_recycle = src_frames; }
        slot_cnt++;
        if (slot_cnt < step) {
            /* intentional source frame: requeue immediately, do not demosaic */
            converted++;
            if (ioctl(fd, VIDIOC_QBUF, &b) == 0) queued[b.index] = 1; else break;
            continue;
        }
        slot_cnt = 0;
        if (b.bytesused == raw_sz && !(b.flags & V4L2_BUF_FLAG_ERROR)) {
            memcpy(scratch, m[b.index], raw_sz);
            if (marker_path) write_marker(b.sequence, scratch, raw_sz, iw, ih);
            if (ae.enabled && sfd >= 0 && (frames % 15) == 0) {
                chan_stats st = frame_stats(scratch, iw, ih, black);
                ae_update(&ae, sfd, st);
                /* Rebuild the software gains from the converged grey-world AWB. */
                build_lut(black, white, ae.cur_rg, 1.0, ae.cur_bg);
            }
            if (direct)
                demosaic_nv12_scaled(scratch, iw * 2, nv12, iw, ih, ow, oh, g_rot, g_mirror);
            else
                demosaic_nv12(scratch, iw * 2, nv12, iw, ih);
            if (frames == 0) t0 = mono_now();
            pw_publisher_push(nv12, b.sequence, (int64_t)b.timestamp.tv_sec * 1000000000 + (int64_t)b.timestamp.tv_usec * 1000);
            frames++;
        }
        if (ioctl(fd, VIDIOC_QBUF, &b) == 0) queued[b.index] = 1; else break;
    }
    pw_publisher_stop();
    double t1 = mono_now();
    double wall = frames > 0 ? (t1 - t0) : 0.0;
    char statsline[512];
    snprintf(statsline, sizeof(statsline),
            "isp: frames=%llu gaps=%llu converted=%llu src_frames=%llu "
            "src_fps=%d step=%d wall=%.3fs fps=%.1f "
            "pw_triggers=%llu pw_queued=%llu pw_nobuf=%llu pw_nobuf_busy=%llu pw_nobuf_empty=%llu",
            (unsigned long long)frames, (unsigned long long)gaps,
            (unsigned long long)converted, (unsigned long long)src_frames,
            src_fps, step, wall, wall > 0 ? frames / wall : 0.0,
            (unsigned long long)__atomic_load_n(&pub_triggers, __ATOMIC_RELAXED),
            (unsigned long long)__atomic_load_n(&pub_queued, __ATOMIC_RELAXED),
            (unsigned long long)__atomic_load_n(&pub_nobuf, __ATOMIC_RELAXED),
            (unsigned long long)__atomic_load_n(&pub_nobuf_busy, __ATOMIC_RELAXED),
            (unsigned long long)__atomic_load_n(&pub_nobuf_empty, __ATOMIC_RELAXED));
    /* stderr for the live journal; stdout duplicate for the provider's
     * supervisor to parse after exit (its engine-stderr pipe is inherited). */
    fprintf(stderr, "%s\n", statsline);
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
