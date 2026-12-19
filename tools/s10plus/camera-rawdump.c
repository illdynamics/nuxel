/* camera-rawdump — capture N V4L2 RAW frames to private files + content stats.
 * Not a timing benchmark (rawcap3 stays the qualified throughput tool).
 * Per frame: save the mmap payload to <prefix>_<n>.raw, then compute
 * min/max/mean/histogram-of-RAW10-codes and count of out-of-range samples.
 */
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

static void die(const char *m){ perror(m); exit(1); }

static int put_le16(const unsigned char *d, unsigned w, unsigned h, unsigned stride, FILE *f)
{
    unsigned y, x;
    for (y = 0; y < h; y++) {
        const unsigned char *row = d + (size_t)y * stride;
        for (x = 0; x < w; x++) {
            unsigned v = row[2*x] | ((unsigned)row[2*x+1] << 8);
            unsigned short le = (unsigned short)v;
            if (fwrite(&le, 2, 1, f) != 1) return -1;
        }
    }
    return 0;
}

int main(int argc, char **argv)
{
    int frames = argc > 1 ? atoi(argv[1]) : 1;
    int buffers = argc > 2 ? atoi(argv[2]) : 4;
    const char *dev = argc > 3 ? argv[3] : "/dev/video2";
    const char *prefix = argc > 4 ? argv[4] : "/tmp/frame";
    int fd = open(dev, O_RDWR | O_NONBLOCK);
    if (fd < 0) die("open");

    struct v4l2_format fmt; memset(&fmt, 0, sizeof fmt);
    fmt.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if (ioctl(fd, VIDIOC_G_FMT, &fmt) < 0) die("G_FMT");
    unsigned W = fmt.fmt.pix.width, H = fmt.fmt.pix.height;
    unsigned stride = fmt.fmt.pix.bytesperline, szimg = fmt.fmt.pix.sizeimage;
    unsigned char px[5] = {0}; memcpy(px, &fmt.fmt.pix.pixelformat, 4);
    printf("FMT %ux%u fourcc=%s(%08x) stride=%u sizeimage=%u\n", W, H, px,
           (unsigned)fmt.fmt.pix.pixelformat, stride, szimg);

    struct v4l2_requestbuffers req; memset(&req, 0, sizeof req);
    req.count = buffers; req.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; req.memory = V4L2_MEMORY_MMAP;
    if (ioctl(fd, VIDIOC_REQBUFS, &req) < 0) die("REQBUFS");
    unsigned count = req.count;
    void *maps[32]; size_t lens[32];
    for (unsigned i = 0; i < count; i++) {
        struct v4l2_buffer b; memset(&b, 0, sizeof b);
        b.index = i; b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory = V4L2_MEMORY_MMAP;
        if (ioctl(fd, VIDIOC_QUERYBUF, &b) < 0) die("QUERYBUF");
        maps[i] = mmap(NULL, b.length, PROT_READ | PROT_WRITE, MAP_SHARED, fd, b.m.offset);
        if (maps[i] == MAP_FAILED) die("mmap");
        lens[i] = b.length;
        if (ioctl(fd, VIDIOC_QBUF, &b) < 0) die("QBUF");
    }
    enum v4l2_buf_type type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    if (ioctl(fd, VIDIOC_STREAMON, &type) < 0) die("STREAMON");

    struct pollfd p = { .fd = fd, .events = POLLIN };
    unsigned char *prev = NULL;
    int got = 0;
    while (got < frames) {
        int pr = poll(&p, 1, 5000);
        if (pr <= 0) { fprintf(stderr, "timeout\n"); break; }
        struct v4l2_buffer b; memset(&b, 0, sizeof b);
        b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory = V4L2_MEMORY_MMAP;
        if (ioctl(fd, VIDIOC_DQBUF, &b) < 0) { if (errno == EAGAIN) continue; die("DQBUF"); }
        const unsigned char *q = maps[b.index];
        unsigned mn = 0xffff, mx = 0; unsigned long long sum = 0, oor = 0, nz = 0;
        unsigned long hist[64]; memset(hist, 0, sizeof hist);
        for (size_t k = 0; k + 1 < szimg; k += 2) {
            unsigned v = q[k] | ((unsigned)q[k+1] << 8);
            if (v > 1023) oor++;
            if (v) nz++;
            if (v < mn) mn = v;
            if (v > mx) mx = v;
            sum += v;
            if (v < 1024) hist[v >> 4]++;
        }
        char path[512]; snprintf(path, sizeof path, "%s_%d.raw", prefix, got);
        FILE *f = fopen(path, "wb");
        if (!f) die("fopen");
        if (put_le16(q, W, H, stride, f)) die("fwrite");
        fclose(f);
        unsigned long long diff = 0;
        if (prev) { for (size_t k = 0; k + 1 < szimg; k += 2) { unsigned v = q[k] | ((unsigned)q[k+1] << 8); if (v != (prev[k] | ((unsigned)prev[k+1] << 8))) diff++; } }
        else { prev = malloc(szimg); }
        for (size_t k = 0; k + 1 < szimg; k += 2) prev[k] = q[k], prev[k+1] = q[k+1];
        unsigned long hmin = 0, hmax = 0; for (int h = 0; h < 64; h++) { if (hist[h]) { if (!hmin) hmin = h; hmax = h; } }
        printf("FRAME %d seq=%u bytes=%u min=%u max=%u mean=%.1f nz=%llu oor=%llu changed=%llu hist_bins=%lu..%lu path=%s\n",
               got, b.sequence, b.bytesused, mn, mx, szimg ? (double)sum / ((double)szimg / 2) : 0,
               nz, oor, diff, hmin, hmax, path);
        got++;
        if (ioctl(fd, VIDIOC_QBUF, &b) < 0) die("QBUF");
    }
    ioctl(fd, VIDIOC_STREAMOFF, &type);
    for (unsigned i = 0; i < count; i++) munmap(maps[i], lens[i]);
    close(fd); free(prev);
    return got == frames ? 0 : 1;
}
