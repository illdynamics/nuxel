/* SPDX-License-Identifier: GPL-2.0-only
 * nuxel-v4l2-capture — native V4L2 RAW10 helper for the Nuxel rear-main ISP.
 *
 * Opens only the qualified exynos9820-csis capture node (default /dev/video0)
 * using standard V4L2 ioctls, requests a bounded 4-slot MMAP ring, and emits
 * binary records to stdout:
 *
 *   magic 4 bytes "NXF1" | seq u32 LE | ts_sec i64 LE | ts_usec i64 LE
 *   followed by 2016*1512*2 raw BA10/GRBG10 bytes.
 *
 * It never uses vendor FIMC/MFC nodes, private ioctls, I2C, GPIO or Android
 * userspace.  The provider spawns it as root, applies policy, and keeps the
 * downstream GStreamer/PipeWire graph in Python.
 */
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>
#include <linux/videodev2.h>

#define W 2016
#define H 1512
#define RAW_SIZE ((size_t)W * H * 2)
#define NBUF 4
static volatile sig_atomic_t stop_flag = 0;
static void on_signal(int sig) { (void)sig; stop_flag = 1; }

int main(int argc, char **argv) {
    int frames = argc > 1 ? atoi(argv[1]) : 0;
    const char *dev = argc > 2 ? argv[2] : "/dev/video0";
    if (frames < 0) return 2;
    int fd = open(dev, O_RDWR | O_NONBLOCK | O_NOFOLLOW);
    if (fd < 0) { perror("open"); return 1; }
    struct v4l2_format fmt = {0};
    fmt.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    fmt.fmt.pix.width = W;
    fmt.fmt.pix.height = H;
    fmt.fmt.pix.pixelformat = V4L2_PIX_FMT_SGRBG10;
    fmt.fmt.pix.field = V4L2_FIELD_NONE;
    if (ioctl(fd, VIDIOC_S_FMT, &fmt) < 0) { perror("S_FMT"); close(fd); return 1; }
    struct v4l2_requestbuffers req = {0};
    req.count = NBUF; req.type = fmt.type; req.memory = V4L2_MEMORY_MMAP;
    if (ioctl(fd, VIDIOC_REQBUFS, &req) < 0 || req.count < 2) {
        perror("REQBUFS"); close(fd); return 1;
    }
    void *maps[8] = {0}; size_t lens[8] = {0};
    for (unsigned i = 0; i < req.count; i++) {
        struct v4l2_buffer b = {0};
        b.type = fmt.type; b.memory = V4L2_MEMORY_MMAP; b.index = i;
        if (ioctl(fd, VIDIOC_QUERYBUF, &b) < 0) { perror("QUERYBUF"); return 1; }
        maps[i] = mmap(NULL, b.length, PROT_READ | PROT_WRITE, MAP_SHARED, fd, b.m.offset);
        if (maps[i] == MAP_FAILED) { perror("mmap"); return 1; }
        lens[i] = b.length;
        if (ioctl(fd, VIDIOC_QBUF, &b) < 0) { perror("QBUF"); return 1; }
    }
    unsigned type = fmt.type;
    if (ioctl(fd, VIDIOC_STREAMON, &type) < 0) { perror("STREAMON"); return 1; }
    signal(SIGTERM, on_signal);
    signal(SIGINT, on_signal);
    struct pollfd p = {.fd = fd, .events = POLLIN};
    uint64_t emitted = 0;
    while (!stop_flag && (frames == 0 || emitted < (uint64_t)frames)) {
        int pr = poll(&p, 1, 3000);
        if (pr <= 0) { if (pr < 0 && errno == EINTR) continue; break; }
        struct v4l2_buffer b = {0};
        b.type = fmt.type; b.memory = V4L2_MEMORY_MMAP;
        if (ioctl(fd, VIDIOC_DQBUF, &b) < 0) { if (errno == EAGAIN) continue; perror("DQBUF"); break; }
        if (b.bytesused == RAW_SIZE && !(b.flags & V4L2_BUF_FLAG_ERROR)) {
            uint8_t hdr[24];
            memcpy(hdr, "NXF1", 4);
            uint32_t seq = b.sequence;
            int64_t sec = b.timestamp.tv_sec, usec = b.timestamp.tv_usec;
            memcpy(hdr + 4, &seq, 4);
            memcpy(hdr + 8, &sec, 8);
            memcpy(hdr + 16, &usec, 8);
            if (write(STDOUT_FILENO, hdr, sizeof(hdr)) != (ssize_t)sizeof(hdr)) break;
            const uint8_t *src = (const uint8_t *)maps[b.index];
            size_t left = RAW_SIZE;
            while (left > 0) {
                ssize_t n = write(STDOUT_FILENO, src, left);
                if (n <= 0) { if (errno == EINTR) continue; stop_flag = 1; break; }
                src += n; left -= (size_t)n;
            }
            if (stop_flag) { ioctl(fd, VIDIOC_QBUF, &b); break; }
            emitted++;
        }
        if (ioctl(fd, VIDIOC_QBUF, &b) < 0) { perror("QBUF"); break; }
    }
    ioctl(fd, VIDIOC_STREAMOFF, &type);
    for (unsigned i = 0; i < req.count; i++) if (maps[i]) munmap(maps[i], lens[i]);
    close(fd);
    return emitted > 0 ? 0 : 3;
}
