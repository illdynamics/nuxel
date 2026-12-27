/* SPDX-License-Identifier: LGPL-2.1-or-later
 * m12-daylight-cap — Mission 12 daylight RAW capture + control readback.
 * Usage: m12-daylight-cap DEV W H FRAMES PREFIX SUBDEV [EXPOSURE] [GAIN]
 * Sets GRBG10 S_FMT, optional exposure/gain via the qualified exynos9820
 * s5k-cis control ioctls (readback verified), captures FRAMES genuine DMA
 * frames to PREFIX_%02d.raw and prints per-frame stats + control state. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <poll.h>
#include <errno.h>
#include <time.h>
#include <linux/videodev2.h>

#define NX_SCTRL_GET 0xC008561B
#define NX_SCTRL_SET 0xC008561C
#define NX_QUERY_EXT 0xC0445624
#define CID_EXPOSURE 0x00980911
#define CID_GAIN     0x009e0903

static int sctrl(int sfd, unsigned id, int *val, int set) {
    struct v4l2_control c; memset(&c, 0, sizeof(c));
    c.id = id; if (set) c.value = *val;
    int r = ioctl(sfd, set ? VIDIOC_S_CTRL : VIDIOC_G_CTRL, &c);
    if (r == 0 && !set) { *val = c.value; return 0; }
    unsigned char buf[8]; memcpy(buf, &id, 4);
    if (set) { int v = *val; memcpy(buf + 4, &v, 4); }
    r = ioctl(sfd, set ? NX_SCTRL_SET : NX_SCTRL_GET, buf);
    if (r == 0 && !set) *val = *(int *)(buf + 4);
    return r;
}

static void stats(const uint8_t *d, int w, int h, int stride, int black) {
    uint64_t rs=0, gs=0, bs=0, rn=0, gn=0, bn=0; unsigned mn=1024, mx=0; uint64_t clip=0;
    for (int y = 0; y < h; y++) {
        const uint8_t *row = d + (size_t)y * stride;
        for (int x = 0; x < w; x++) {
            unsigned v = row[2*x] | ((unsigned)row[2*x+1] << 8); v &= 0x3ff;
            if (v < mn) mn = v; if (v > mx) mx = v; if (v >= 1000) clip++;
            int dd = (int)v - black; if (dd < 0) dd = 0;
            if (!(y & 1) && !(x & 1)) { gs += dd; gn++; }
            else if (!(y & 1) && (x & 1)) { rs += dd; rn++; }
            else if ((y & 1) && !(x & 1)) { bs += dd; bn++; }
            else { gs += dd; gn++; }
        }
    }
    printf("STATS min=%u max=%u clip>=1000=%llu R=%.1f G=%.1f B=%.1f\n", mn, mx,
           (unsigned long long)clip, rn?rs/(double)rn:0.0, gn?gs/(double)gn:0.0, bn?bs/(double)bn:0.0);
}

int main(int argc, char **argv) {
    if (argc < 5) { fprintf(stderr, "usage: %s DEV W H FRAMES PREFIX [SUBDEV] [EXP] [GAIN]\n", argv[0]); return 2; }
    const char *dev = argv[1]; int W = atoi(argv[2]), H = atoi(argv[3]), frames = atoi(argv[4]);
    const char *prefix = argv[5];
    const char *subdev = argc > 6 ? argv[6] : NULL;
    int force_exp = argc > 7 ? atoi(argv[7]) : -1, force_gain = argc > 8 ? atoi(argv[8]) : -1;
    int fd = open(dev, O_RDWR | O_NONBLOCK); if (fd < 0) { perror("open"); return 1; }
    struct v4l2_format f; memset(&f, 0, sizeof(f));
    f.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    f.fmt.pix.width = W; f.fmt.pix.height = H;
    f.fmt.pix.pixelformat = V4L2_PIX_FMT_SGRBG10; f.fmt.pix.field = V4L2_FIELD_NONE;
    if (ioctl(fd, VIDIOC_S_FMT, &f) < 0) { perror("S_FMT"); return 1; }
    unsigned stride = f.fmt.pix.bytesperline ? f.fmt.pix.bytesperline : (unsigned)W * 2;
    printf("FMT %ux%u stride=%u sizeimage=%u\n", W, H, stride, f.fmt.pix.sizeimage);
    struct v4l2_requestbuffers req; memset(&req, 0, sizeof(req));
    req.count = 16; req.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; req.memory = V4L2_MEMORY_MMAP;
    if (ioctl(fd, VIDIOC_REQBUFS, &req) < 0 || req.count < 2) { perror("REQBUFS"); return 1; }
    void *maps[8]; size_t lens[8];
    for (unsigned i = 0; i < req.count; i++) {
        struct v4l2_buffer b; memset(&b, 0, sizeof(b));
        b.index = i; b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory = V4L2_MEMORY_MMAP;
        if (ioctl(fd, VIDIOC_QUERYBUF, &b) < 0) { perror("QUERYBUF"); return 1; }
        maps[i] = mmap(NULL, b.length, PROT_READ | PROT_WRITE, MAP_SHARED, fd, b.m.offset);
        lens[i] = b.length;
        if (maps[i] == MAP_FAILED) { perror("mmap"); return 1; }
        struct v4l2_buffer qb = b; if (ioctl(fd, VIDIOC_QBUF, &qb) < 0) { perror("QBUF"); return 1; }
    }
    unsigned type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if (ioctl(fd, VIDIOC_STREAMON, &type) < 0) { perror("STREAMON"); return 1; }

    /* Engine-qualified order: sensor controls are read/written once the
     * capture stream is live (the native engine's AE does exactly this). */
    /* "auto:<sensor-prefix>" resolves the live subdev by its sysfs name so
     * the tool works whatever number the guarded handoff assigned. */
    char resolved[128] = {0};
    if (subdev && strncmp(subdev, "auto:", 5) == 0) {
        const char *want = subdev + 5;
        for (int i = 0; i < 16; i++) {
            char p[128], nm[128];
            snprintf(p, sizeof(p), "/sys/class/video4linux/v4l-subdev%d/name", i);
            FILE *nf = fopen(p, "r");
            if (!nf) continue;
            if (fgets(nm, sizeof(nm), nf)) {
                size_t ln = strlen(nm);
                while (ln && (nm[ln-1] == '\n' || nm[ln-1] == '\r')) nm[--ln] = 0;
                if (!strncmp(nm, want, strlen(want))) {
                    snprintf(resolved, sizeof(resolved), "/dev/v4l-subdev%d", i);
                    fclose(nf); break;
                }
            }
            fclose(nf);
        }
        if (!resolved[0]) fprintf(stderr, "auto: no subdev matching %s\n", want);
        else printf("SUBDEV auto-resolved %s -> %s\n", want, resolved);
    }
    const char *use_sub = (resolved[0] ? resolved : subdev);
    int sfd = -1;
    if (use_sub && use_sub[0]) {
        sfd = open(use_sub, O_RDWR | O_NONBLOCK);
        if (sfd < 0) fprintf(stderr, "subdev %s unavailable: %s\n", use_sub, strerror(errno));
    }
    int exp = -1, gain = -1;
    if (sfd >= 0) {
        if (force_exp >= 0) { exp = force_exp; if (sctrl(sfd, CID_EXPOSURE, &exp, 1)) { fprintf(stderr, "S exposure errno=%d\n", errno); exp=-1; } else sctrl(sfd, CID_EXPOSURE, &exp, 0); }
        if (force_gain >= 0) { gain = force_gain; if (sctrl(sfd, CID_GAIN, &gain, 1)) { fprintf(stderr, "S gain errno=%d\n", errno); gain=-1; } else sctrl(sfd, CID_GAIN, &gain, 0); }
        if (exp < 0) sctrl(sfd, CID_EXPOSURE, &exp, 0);
        if (gain < 0) sctrl(sfd, CID_GAIN, &gain, 0);
        printf("CTRL exposure=%d gain=%d\n", exp, gain);
    }
    struct pollfd p = { .fd = fd, .events = POLLIN };
    size_t raw_sz = (size_t)W * H * 2;
    int got = 0, last_seq = -1, gaps = 0;
    for (int n = 0; n < frames; ) {
        /* drain until a fresh frame completes */
        struct v4l2_buffer b; memset(&b, 0, sizeof(b));
        b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory = V4L2_MEMORY_MMAP;
        int pr = poll(&p, 1, 3000);
        if (pr <= 0) { fprintf(stderr, "poll timeout/stall at frame %d\n", n); break; }
        if (ioctl(fd, VIDIOC_DQBUF, &b) < 0) {
            if (errno == EAGAIN) continue;
            fprintf(stderr, "DQBUF errno=%d (%s)\n", errno, strerror(errno)); break; }
        if (last_seq >= 0 && b.sequence != last_seq + 1) gaps += b.sequence - last_seq - 1;
        last_seq = b.sequence;
        if (b.bytesused != raw_sz || (b.flags & V4L2_BUF_FLAG_ERROR)) {
            fprintf(stderr, "frame %d bad bytesused=%u flags=%x\n", n, b.bytesused, b.flags);
            ioctl(fd, VIDIOC_QBUF, &b); continue;
        }
        char path[512]; snprintf(path, sizeof(path), "%s_%02d.raw", prefix, n);
        FILE *fp = fopen(path, "wb"); if (!fp) { perror("fopen raw"); break; }
        fwrite(maps[b.index], 1, raw_sz, fp); fclose(fp);
        struct timespec ts; clock_gettime(CLOCK_REALTIME, &ts);
        int ce = exp, cg = gain;
        if (sfd >= 0) { sctrl(sfd, CID_EXPOSURE, &ce, 0); sctrl(sfd, CID_GAIN, &cg, 0); }
        printf("FRAME %d seq=%d file=%s epoch=%lld.%09ld v4l_ts=%lld.%09ld exp=%d gain=%d\n",
               n, b.sequence, path, (long long)ts.tv_sec, ts.tv_nsec,
               (long long)b.timestamp.tv_sec, (long long)b.timestamp.tv_usec * 1000, ce, cg);
        stats((const uint8_t *)maps[b.index], W, H, stride, 64);
        ioctl(fd, VIDIOC_QBUF, &b);
        got++; n++;
    }
    printf("DONE frames=%d gaps=%d\n", got, gaps);
    unsigned t2 = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    ioctl(fd, VIDIOC_STREAMOFF, &t2);
    for (unsigned i = 0; i < req.count; i++) if (maps[i]) munmap(maps[i], lens[i]);
    close(fd); if (sfd >= 0) close(sfd);
    return got == frames ? 0 : 1;
}
