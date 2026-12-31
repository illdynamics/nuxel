#define _GNU_SOURCE
#include <stdlib.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <linux/videodev2.h>

int main(int argc, char **argv) {
    const char *dev = argc > 1 ? argv[1] : "/dev/video0";
    int w = argc > 2 ? atoi(argv[2]) : 2016;
    int h = argc > 3 ? atoi(argv[3]) : 1512;
    uint32_t fourcc = argc > 4 ? strtoul(argv[4], 0, 0) : V4L2_PIX_FMT_SGRBG10;
    int fd = open(dev, O_RDWR | O_NONBLOCK);
    if (fd < 0) { perror("open"); return 1; }
    struct v4l2_capability cap; memset(&cap,0,sizeof cap);
    if (ioctl(fd, VIDIOC_QUERYCAP, &cap) == 0)
        printf("cap=%s caps=0x%x device_caps=0x%x\n", cap.card, cap.capabilities, cap.device_caps);
    struct v4l2_format f; memset(&f,0,sizeof f);
    f.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    f.fmt.pix.width = w; f.fmt.pix.height = h;
    f.fmt.pix.pixelformat = fourcc; f.fmt.pix.field = V4L2_FIELD_NONE;
    if (ioctl(fd, VIDIOC_S_FMT, &f) < 0) { perror("S_FMT"); close(fd); return 1; }
    printf("fmt %dx%d fourcc=0x%x sizeimage=%u bytesperline=%u\n", f.fmt.pix.width, f.fmt.pix.height, f.fmt.pix.pixelformat, f.fmt.pix.sizeimage, f.fmt.pix.bytesperline);
    struct v4l2_requestbuffers r; memset(&r,0,sizeof r);
    r.count = 4; r.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; r.memory = V4L2_MEMORY_MMAP;
    if (ioctl(fd, VIDIOC_REQBUFS, &r) < 0) { perror("REQBUFS"); close(fd); return 1; }
    printf("reqbufs count=%u\n", r.count);
    for (unsigned i = 0; i < r.count; i++) {
        struct v4l2_buffer b; memset(&b,0,sizeof b);
        b.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; b.memory = V4L2_MEMORY_MMAP; b.index = i;
        if (ioctl(fd, VIDIOC_QUERYBUF, &b) < 0) { perror("QUERYBUF"); continue; }
        printf("buf %u len=%u offset=0x%x\n", i, b.length, b.m.offset);
        struct v4l2_exportbuffer eb; memset(&eb,0,sizeof eb);
        eb.type = V4L2_BUF_TYPE_VIDEO_CAPTURE; eb.index = i; eb.plane = 0;
        eb.flags = O_CLOEXEC | O_RDONLY;
        int rc = ioctl(fd, VIDIOC_EXPBUF, &eb);
        printf("EXPBUF %u rc=%d errno=%d(%s) fd=%d\n", i, rc, errno, strerror(errno), eb.fd);
        if (rc == 0 && eb.fd >= 0) close(eb.fd);
    }
    close(fd);
    return 0;
}
