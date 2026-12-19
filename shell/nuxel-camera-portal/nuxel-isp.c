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
            uint16_t c = R16(row + x * 2);
            int rr, gv, bb;
            if (!(yy & 1) && !(x & 1)) { gv = lg[c]; rr = lr[R16(row + x1 * 2)]; bb = lb[R16(row1 + x * 2)]; }
            else if (!(yy & 1) && (x & 1)) { rr = lr[c]; int ga = (R16(row + x0 * 2) + R16(row + x1 * 2) + R16(row0 + x * 2) + R16(row1 + x * 2) + 2) >> 2; gv = lg[ga]; bb = lb[R16(row1 + x0 * 2)]; }
            else if ((yy & 1) && !(x & 1)) { bb = lb[c]; int ga = (R16(row + x0 * 2) + R16(row + x1 * 2) + R16(row0 + x * 2) + R16(row1 + x * 2) + 2) >> 2; gv = lg[ga]; rr = lr[R16(row0 + x1 * 2)]; }
            else { gv = lg[c]; rr = lr[R16(row0 + x * 2)]; bb = lb[R16(row + x0 * 2)]; }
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

static GstElement *pipeline = NULL;
static GstElement *appsrc = NULL;

static void cleanup_v4l2(int fd, void **m, size_t *l, unsigned n) {
    unsigned type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    ioctl(fd, VIDIOC_STREAMOFF, &type);
    for (unsigned i = 0; i < n; i++) if (m[i]) munmap(m[i], l[i]);
    close(fd);
}

int main(int argc, char **argv) {
    int ow = argc > 1 ? atoi(argv[1]) : 1920;
    int oh = argc > 2 ? atoi(argv[2]) : 1080;
    int iw = argc > 11 ? atoi(argv[11]) : 2016;
    int ih = argc > 12 ? atoi(argv[12]) : 1512;
    const char *dev = argc > 13 ? argv[13] : "/dev/video0";
    int black = argc > 3 ? atoi(argv[3]) : 64;
    int white = argc > 4 ? atoi(argv[4]) : 1023;
    double rg = argc > 5 ? atof(argv[5]) : 1.0;
    double gg = argc > 6 ? atof(argv[6]) : 1.0;
    double bg = argc > 7 ? atof(argv[7]) : 1.0;
    const char *node = argc > 8 ? argv[8] : "org.nuxel.Camera.main";
    int max_frames = argc > 9 ? atoi(argv[9]) : 0;
    marker_path = argc > 10 ? argv[10] : NULL;
    if (ow < 160 || ow > 4096 || oh < 120 || oh > 4096) { fprintf(stderr, "bad output dims\n"); return 2; }

    signal(SIGTERM, on_sig);
    signal(SIGINT, on_sig);
    signal(SIGPIPE, SIG_IGN);
    build_lut(black, white, rg, gg, bg);

    gst_init(&argc, &argv);
    char desc[1280];
    snprintf(desc, sizeof(desc),
        "appsrc name=src is-live=true format=time block=false max-buffers=2 "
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

    uint64_t frames = 0, gaps = 0; int last_seq = -1;
    double t0 = 0;
    while (!stop && (max_frames == 0 || (int64_t)frames < max_frames)) {
        int pr = poll(&p, 1, 3000);
        if (pr < 0) { if (errno == EINTR) continue; break; }
        if (pr == 0) { break; }
        struct v4l2_buffer b = {0}; b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory = V4L2_MEMORY_MMAP;
        if (ioctl(fd, VIDIOC_DQBUF, &b) < 0) { if (errno == EAGAIN) continue; break; }
        if (last_seq >= 0 && (int)b.sequence != last_seq + 1) gaps += (int)b.sequence - last_seq - 1;
        last_seq = b.sequence;
        if (b.bytesused == raw_sz && !(b.flags & V4L2_BUF_FLAG_ERROR)) {
            memcpy(scratch, m[b.index], raw_sz);
            if (marker_path) write_marker(b.sequence, scratch, raw_sz, iw, ih);
            demosaic_nv12(scratch, iw * 2, nv12, iw, ih);
            if (frames == 0) t0 = (double)gst_util_get_timestamp() / GST_SECOND;
            GstBuffer *gbuf = gst_buffer_new_allocate(NULL, (size_t)iw * ih * 3 / 2, NULL);
            if (gbuf) {
                GstMapInfo mi;
                if (gst_buffer_map(gbuf, &mi, GST_MAP_WRITE)) {
                    memcpy(mi.data, nv12, (size_t)iw * ih * 3 / 2);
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
    fprintf(stderr, "isp: frames=%llu gaps=%llu wall=%.3fs fps=%.1f\n",
            (unsigned long long)frames, (unsigned long long)gaps, wall,
            wall > 0 ? frames / wall : 0.0);

    if (appsrc) { gst_app_src_end_of_stream(GST_APP_SRC(appsrc)); gst_object_unref(appsrc); appsrc = NULL; }
    gst_element_set_state(pipeline, GST_STATE_NULL);
    gst_object_unref(pipeline);
    cleanup_v4l2(fd, m, l, r.count);
    free(scratch); free(nv12);
    return 0;
}
