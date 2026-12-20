/* SPDX-License-Identifier: LGPL-2.1-or-later
 * nuxel-isp — native capture + calibrated software ISP + PipeWire publisher.
 *
 * Mission 12 hot path.  Opens only the qualified exynos9820-csis /dev/video0
 * capture node (S5K2L4, 2016x1512 BA10/GRBG10), memcpy's each DMA frame into
 * a cached scratch buffer (the device MMAP is write-combining and random
 * neighbor reads are pathological), runs the integer-LUT demosaic to NV12,
 * downscales to the configured output, and pushes through a GStreamer
 * appsrc -> (videoscale) -> pipewiresink graph to publish
 * org.nuxel.Camera.main.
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
#include <gst/gst.h>
#include <gst/app/gstappsrc.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <time.h>
#include <unistd.h>
#include <openssl/sha.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <linux/videodev2.h>

#define NBUF 12

static volatile sig_atomic_t stop = 0;
static void on_sig(int s) { (void)s; stop = 1; }
static const char *marker_path = NULL;

static uint8_t c8i(int x) { return x <= 0 ? 0 : (x >= 255 ? 255 : (uint8_t)x); }
static uint16_t R16(const uint8_t *p) { return (uint16_t)(p[0] | ((uint16_t)p[1] << 8)); }

static uint8_t lr[1024], lg[1024], lb[1024];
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
        lr[v] = r > 255 ? 255 : (uint8_t)r;
        lg[v] = g > 255 ? 255 : (uint8_t)g;
        lb[v] = b > 255 ? 255 : (uint8_t)b;
    }
}

static void write_marker(uint64_t seq, const uint8_t *raw, size_t rawlen, int w, int h) {
    if (!marker_path) return;
    unsigned char md[SHA256_DIGEST_LENGTH];
    SHA256(raw, rawlen, md);
    char hex[65];
    for (int i = 0; i < (int)sizeof(md); i++) sprintf(hex + i * 2, "%02x", md[i]);
    char tmp[512], buf[1024];
    snprintf(tmp, sizeof(tmp), "%s.tmp", marker_path);
    int n = snprintf(buf, sizeof(buf),
        "{\"verified\":true,\"seq\":%llu,\"framesize\":%zu,\"sha256\":\"%s\","
        "\"width\":%d,\"height\":%d,\"bayer\":\"grbg10le\",\"node\":\"org.nuxel.Camera.main\"}",
        (unsigned long long)seq, rawlen, hex, w, h);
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

/* Demosaic directly onto the output grid (nearest-neighbour sample of the
 * source grid).  Used when the captured mode is larger than the preview
 * (e.g. S5K4HA 3104x2326, S5K3P9 2304x1728 -> 1920x1080): the full-res
 * demosaic plus a downstream videoscale spent ~44 ms/frame on 4HA, which
 * made a 24 fps source unattainable.  Sampling on the output grid has the
 * same integer-LUT/BT.601 maths and bounding, just fewer output points.
 * ``W``/``H`` are the source RAW dimensions, ``OW``/``OH`` the output. */
static void demosaic_nv12_scaled(const uint8_t *s, int stride, uint8_t *d,
                                 int W, int H, int OW, int OH) {
    uint8_t *y = d, *uv = d + (size_t)OW * OH;
    for (int oy = 0; oy < OH; oy++) {
        int sy = (int)(((int64_t)oy * H) / OH);
        if (sy >= H) sy = H - 1;
        int y0 = sy ? sy - 1 : sy, y1 = sy + 1 < H ? sy + 1 : sy;
        const uint8_t *row = s + (size_t)sy * stride, *row0 = s + (size_t)y0 * stride,
                      *row1 = s + (size_t)y1 * stride;
        uint8_t *yd = y + (size_t)oy * OW;
        uint8_t *uvd = uv + (size_t)(oy / 2) * OW;
        for (int ox = 0; ox < OW; ox++) {
            int sx = (int)(((int64_t)ox * W) / OW);
            if (sx >= W) sx = W - 1;
            int x0 = sx ? sx - 1 : sx, x1 = sx + 1 < W ? sx + 1 : sx;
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

static GstElement *pipeline = NULL;
static GstElement *appsrc = NULL;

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

static int sctrl(int sfd, unsigned id, int *val, int set) {
    struct v4l2_control c; memset(&c, 0, sizeof(c));
    c.id = id; if (set) c.value = *val;
    int r = ioctl(sfd, set ? VIDIOC_S_CTRL : VIDIOC_G_CTRL, &c);
    if (r == 0 && !set) *val = c.value;
    return r;
}

static int query_range(int sfd, unsigned id, int *mn, int *mx, int *def) {
    struct v4l2_queryctrl q; memset(&q, 0, sizeof(q));
    q.id = id;
    if (ioctl(sfd, VIDIOC_QUERYCTRL, &q) != 0) return -1;
    *mn = q.minimum; *mx = q.maximum; *def = q.default_value;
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
 * dead-band hysteresis.  Returns updated exposure/gain. */
static void ae_update(AEState *ae, int sfd, chan_stats st) {
    if (!ae->enabled) return;
    double mean = st.g;
    double lo = ae->target_g * 0.95, hi = ae->target_g * 1.05;
    if (mean > hi && ae->exposure > ae->emin) {
        /* too bright: reduce exposure proportionally, then gain */
        int ne = (int)(ae->exposure * ae->target_g / mean);
        if (ne < ae->emin) ne = ae->emin;
        if (ne >= ae->exposure && ae->gain > ae->gmin) {
            int ng = ae->gain - (ae->gain >> 3); if (ng < ae->gmin) ng = ae->gmin;
            if (ng != ae->gain) { ae->gain = ng; sctrl(sfd, V4L2_CID_ANALOGUE_GAIN, &ae->gain, 1); }
        } else if (ne != ae->exposure) {
            ae->exposure = ne; sctrl(sfd, V4L2_CID_EXPOSURE, &ae->exposure, 1);
        }
    } else if (mean < lo && (ae->exposure < ae->emax || ae->gain < ae->gmax)) {
        /* too dark: raise exposure first to max, then gain to max */
        if (ae->exposure < ae->emax) {
            int ne = (int)(ae->exposure * ae->target_g / (mean > 1.0 ? mean : 1.0));
            if (ne <= ae->exposure) ne = ae->exposure + 1;
            if (ne > ae->emax) ne = ae->emax;
            if (ne != ae->exposure) { ae->exposure = ne; sctrl(sfd, V4L2_CID_EXPOSURE, &ae->exposure, 1); }
        } else if (ae->gain < ae->gmax) {
            int ng = ae->gain + (ae->gain >> 2); if (ng > ae->gmax) ng = ae->gmax;
            if (ng <= ae->gain) ng = ae->gain + 1;
            if (ng > ae->gmax) ng = ae->gmax;
            if (ng != ae->gain) { ae->gain = ng; sctrl(sfd, V4L2_CID_ANALOGUE_GAIN, &ae->gain, 1); }
        }
    }
    /* Bounded AWB: grey-world using the green channel as reference. */
    double gr = st.g, rr = st.r, bb = st.b;
    if (gr > 4.0 && rr > 0.0 && bb > 0.0) {
        double trg = gr / rr, tbg = gr / bb;
        if (trg < 0.5) trg = 0.5; if (trg > 2.0) trg = 2.0;
        if (tbg < 0.5) tbg = 0.5; if (tbg > 2.0) tbg = 2.0;
        /* gentle EMA toward target to avoid colour pumping */
        ae->cur_rg += 0.1 * (trg - ae->cur_rg);
        ae->cur_bg += 0.1 * (tbg - ae->cur_bg);
        if (ae->cur_rg < 0.5) ae->cur_rg = 0.5; if (ae->cur_rg > 2.0) ae->cur_rg = 2.0;
        if (ae->cur_bg < 0.5) ae->cur_bg = 0.5; if (ae->cur_bg > 2.0) ae->cur_bg = 2.0;
    }
    ae->ae_updates++;
}

int main(int argc, char **argv) {
    /* Separate the engine's own flags from the positional capture/config
     * arguments so --ae/--subdev never shift the positional indices. */
    int ae_enable = 0;
    int src_fps = 0;             /* physical source fps hint (0 = none) */
    const char *subdev_path = "/dev/v4l-subdev1";
    char **pos = calloc(argc + 1, sizeof(char *));
    int npos = 0;
    for (int a = 1; a < argc; a++) {
        if (strcmp(argv[a], "--ae") == 0) { ae_enable = 1; }
        else if (strcmp(argv[a], "--subdev") == 0 && a + 1 < argc) { subdev_path = argv[++a]; }
        else if (strcmp(argv[a], "--src-fps") == 0 && a + 1 < argc) { src_fps = atoi(argv[++a]); }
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

    signal(SIGTERM, on_sig);
    signal(SIGINT, on_sig);
    signal(SIGPIPE, SIG_IGN);
    build_lut(black, white, rg, gg, bg);

    /* AE/AWB: open the sensor subdevice and query its real control ranges. */
    AEState ae;
    int sfd = -1;
    if (ae_enable) {
        sfd = open(subdev_path, O_RDWR | O_NONBLOCK);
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

    /* The engine's own --ae/--subdev flags are consumed above; do not hand
     * argv to GStreamer (its GOption parse would try to interpret them). */
    gst_init(NULL, NULL);
    /* When the preview is smaller than the captured mode the demosaic is
     * performed directly on the output grid (see demosaic_nv12_scaled) so
     * the GStreamer videoscale stage is not needed: the 4HA 3104x2326 mode
     * was 44 ms/frame through the full-res path, below its 24 fps source. */
    int direct = (ow != iw || oh != ih);
    char desc[1280];
    if (direct) {
        snprintf(desc, sizeof(desc),
            "appsrc name=src is-live=true format=time block=false max-buffers=2 "
            "leaky-type=2 max-bytes=0 "
            "caps=video/x-raw,format=NV12,width=%d,height=%d,framerate=30/1 "
            "! pipewiresink name=pw mode=provide use-bufferpool=false sync=false "
            "processing-deadline=0 "
            "stream-properties=\"props,node.name=%s,media.class=Video/Source,"
            "media.role=Camera,device.api=v4l2,api.v4l2.path=%s,"
            "api.v4l2.cap.driver=exynos9820-csis,api.v4l2.cap.card=Nuxel-Camera,"
            "node.description=Nuxel-Camera\"",
            ow, oh, node, dev);
    } else {
        snprintf(desc, sizeof(desc),
            "appsrc name=src is-live=true format=time block=false max-buffers=2 "
            "leaky-type=2 max-bytes=0 "
            "caps=video/x-raw,format=NV12,width=%d,height=%d,framerate=30/1 "
            "! videoconvert ! videoscale add-borders=false "
            "! video/x-raw,format=NV12,width=%d,height=%d,framerate=30/1 "
            "! pipewiresink name=pw mode=provide use-bufferpool=false sync=false "
            "processing-deadline=0 "
            "stream-properties=\"props,node.name=%s,media.class=Video/Source,"
            "media.role=Camera,device.api=v4l2,api.v4l2.path=%s,"
            "api.v4l2.cap.driver=exynos9820-csis,api.v4l2.cap.card=Nuxel-Camera,"
            "node.description=Nuxel-Camera\"",
            iw, ih, ow, oh, node, dev);
    }
    pipeline = gst_parse_launch(desc, NULL);
    if (!pipeline) { fprintf(stderr, "pipeline parse failed\n"); return 1; }
    appsrc = gst_bin_get_by_name(GST_BIN(pipeline), "src");
    if (!appsrc) { fprintf(stderr, "appsrc missing\n"); gst_object_unref(pipeline); return 1; }
    g_object_set(appsrc, "stream-type", 0, NULL); /* GST_APP_STREAM_TYPE_STREAM */

    gst_element_set_state(pipeline, GST_STATE_PLAYING);

    int fd = open(dev, O_RDWR | O_NONBLOCK);
    if (fd < 0) { perror("open"); gst_element_set_state(pipeline, GST_STATE_NULL); gst_object_unref(pipeline); return 1; }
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
    unsigned type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if (ioctl(fd, VIDIOC_STREAMON, &type) < 0) { perror("STREAMON"); cleanup_v4l2(fd, m, l, r.count); return 1; }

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
    while (!stop && (max_frames == 0 || (int64_t)frames < max_frames)) {
        int pr = poll(&p, 1, 3000);
        if (pr < 0) { if (errno == EINTR) continue; break; }
        if (pr == 0) { break; }
        struct v4l2_buffer b = {0}; b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory = V4L2_MEMORY_MMAP;
        if (ioctl(fd, VIDIOC_DQBUF, &b) < 0) { if (errno == EAGAIN) continue; break; }
        if (last_seq >= 0 && (int)b.sequence != last_seq + 1) gaps += (int)b.sequence - last_seq - 1;
        last_seq = b.sequence;
        src_frames++;
        slot_cnt++;
        if (slot_cnt < step) {
            /* intentional source frame: requeue immediately, do not demosaic */
            converted++;
            if (ioctl(fd, VIDIOC_QBUF, &b) < 0) break;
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
            int outw = direct ? ow : iw;
            int outh = direct ? oh : ih;
            if (direct)
                demosaic_nv12_scaled(scratch, iw * 2, nv12, iw, ih, ow, oh);
            else
                demosaic_nv12(scratch, iw * 2, nv12, iw, ih);
            if (frames == 0) t0 = (double)gst_util_get_timestamp() / GST_SECOND;
            GstBuffer *gbuf = gst_buffer_new_allocate(NULL, (size_t)outw * outh * 3 / 2, NULL);
            if (gbuf) {
                GstMapInfo mi;
                if (gst_buffer_map(gbuf, &mi, GST_MAP_WRITE)) {
                    memcpy(mi.data, nv12, (size_t)outw * outh * 3 / 2);
                    gst_buffer_unmap(gbuf, &mi);
                }
                GST_BUFFER_PTS(gbuf) = (GstClockTime)((double)(frames) * GST_SECOND / 30.0);
                GST_BUFFER_DURATION(gbuf) = GST_SECOND / 30;
                if (gst_app_src_push_buffer(GST_APP_SRC(appsrc), gbuf) != GST_FLOW_OK) {
                    gst_buffer_unref(gbuf);
                    break;
                }
            }
            frames++;
        }
        if (ioctl(fd, VIDIOC_QBUF, &b) < 0) { break; }
    }
    double t1 = (double)gst_util_get_timestamp() / GST_SECOND;
    double wall = frames > 0 ? (t1 - t0) : 0.0;
    fprintf(stderr, "isp: frames=%llu gaps=%llu converted=%llu src_frames=%llu "
            "src_fps=%d step=%d wall=%.3fs fps=%.1f\n",
            (unsigned long long)frames, (unsigned long long)gaps,
            (unsigned long long)converted, (unsigned long long)src_frames,
            src_fps, step, wall, wall > 0 ? frames / wall : 0.0);

    if (appsrc) { gst_app_src_end_of_stream(GST_APP_SRC(appsrc)); gst_object_unref(appsrc); appsrc = NULL; }
    gst_element_set_state(pipeline, GST_STATE_NULL);
    gst_object_unref(pipeline);
    cleanup_v4l2(fd, m, l, r.count);
    free(scratch); free(nv12);
    if (sfd >= 0) close(sfd);
    free(pos);
    return 0;
}
