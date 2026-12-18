// Bounded rear-main format/control negotiation for ONYX mission 05 first light.
// Reads/writes only the native s5k2l4 subdev, the 17030000 CSIS subdev and video0.
// No STREAMON here; capture is camera-first-light.py's job. Build natively on device:
//   gcc -O2 -Wall -I/root/usbc-kernel-candidate/include/uapi -o /root/cam-m05-negotiate /root/cam-m05-negotiate.c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <linux/types.h>
#include <linux/videodev2.h>
#include <linux/media.h>
#include <linux/v4l2-subdev.h>
#include <linux/v4l2-mediabus.h>

#define SENSOR_DEV "/dev/v4l-subdev1"   /* s5k2l4 0-0010 */
#define CSIS_DEV   "/dev/v4l-subdev0"   /* csis-17030000.camera-csis */
#define VIDEO_DEV  "/dev/video0"        /* exynos9820-csis capture (17030000) */
#define W 2016
#define H 1512

static int open_dev(const char *path)
{
	int fd = open(path, O_RDWR | O_NONBLOCK);
	if (fd < 0) {
		fprintf(stderr, "open %s: %m\n", path);
		exit(1);
	}
	return fd;
}

static void show_mbus(const char *tag, const struct v4l2_subdev_format *f)
{
	printf("%s pad=%u which=%u code=0x%08x %ux%u field=%u\n", tag, f->pad, f->which,
	       f->format.code, f->format.width, f->format.height, f->format.field);
}

static void query_ctrl(int fd, __u32 id)
{
	struct v4l2_queryctrl qc;
	memset(&qc, 0, sizeof qc);
	qc.id = id;
	if (ioctl(fd, VIDIOC_QUERYCTRL, &qc)) {
		printf("ctrl %u: QUERYCTRL failed: %m\n", id);
		return;
	}
	printf("ctrl %-16s type=%d min=%d max=%d step=%d def=%d flags=0x%x\n",
	       qc.name, qc.type, qc.minimum, qc.maximum, qc.step, qc.default_value, qc.flags);
	struct v4l2_control c = { .id = id };
	if (!ioctl(fd, VIDIOC_G_CTRL, &c))
		printf("  current value = %d\n", c.value);
}

static void set_ctrl(int fd, __u32 id, int value)
{
	struct v4l2_control c = { .id = id, .value = value };
	if (ioctl(fd, VIDIOC_S_CTRL, &c)) {
		fprintf(stderr, "S_CTRL %u=%d failed: %m\n", id, value);
		exit(1);
	}
	printf("S_CTRL id=%u value=%d ok\n", id, value);
}

int main(int argc, char **argv)
{
	int exposure = -1, gain = -1;
	for (int i = 1; i < argc; i++) {
		if (!strcmp(argv[i], "--set-exposure") && i + 1 < argc)
			exposure = atoi(argv[++i]);
		else if (!strcmp(argv[i], "--set-gain") && i + 1 < argc)
			gain = atoi(argv[++i]);
		else {
			fprintf(stderr, "usage: %s [--set-exposure N] [--set-gain M]\n", argv[0]);
			return 2;
		}
	}

	int sfd = open_dev(SENSOR_DEV);
	int cfd = open_dev(CSIS_DEV);
	int vfd = open_dev(VIDEO_DEV);

	/* Sensor: negotiate GRBG10_1X10 @ 2016x1512 (mode[1], link freq 676 MHz). */
	struct v4l2_subdev_format f;
	memset(&f, 0, sizeof f);
	f.which = V4L2_SUBDEV_FORMAT_ACTIVE;
	f.pad = 0;
	if (ioctl(sfd, VIDIOC_SUBDEV_G_FMT, &f)) { fprintf(stderr, "sensor G_FMT: %m\n"); return 1; }
	show_mbus("sensor before", &f);
	f.format.code = MEDIA_BUS_FMT_SGRBG10_1X10;
	f.format.width = W;
	f.format.height = H;
	if (ioctl(sfd, VIDIOC_SUBDEV_S_FMT, &f)) { fprintf(stderr, "sensor S_FMT: %m\n"); return 1; }
	if (ioctl(sfd, VIDIOC_SUBDEV_G_FMT, &f)) { fprintf(stderr, "sensor G_FMT2: %m\n"); return 1; }
	show_mbus("sensor after ", &f);

	/* CSIS sink pad follows the sensor; source pad mirrors the sink. */
	memset(&f, 0, sizeof f);
	f.which = V4L2_SUBDEV_FORMAT_ACTIVE;
	f.pad = 0;
	f.format.code = MEDIA_BUS_FMT_SGRBG10_1X10;
	f.format.width = W;
	f.format.height = H;
	if (ioctl(cfd, VIDIOC_SUBDEV_S_FMT, &f)) { fprintf(stderr, "csis S_FMT: %m\n"); return 1; }
	if (ioctl(cfd, VIDIOC_SUBDEV_G_FMT, &f)) { fprintf(stderr, "csis G_FMT sink: %m\n"); return 1; }
	show_mbus("csis sink   ", &f);
	f.pad = 1;
	if (ioctl(cfd, VIDIOC_SUBDEV_G_FMT, &f)) { fprintf(stderr, "csis G_FMT src: %m\n"); return 1; }
	show_mbus("csis source ", &f);

	/* Capture node: SGRBG10 ('BA10') @ 2016x1512, stride 4032. */
	struct v4l2_format vf;
	memset(&vf, 0, sizeof vf);
	vf.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
	vf.fmt.pix.pixelformat = V4L2_PIX_FMT_SGRBG10;
	vf.fmt.pix.width = W;
	vf.fmt.pix.height = H;
	if (ioctl(vfd, VIDIOC_S_FMT, &vf)) { fprintf(stderr, "video S_FMT: %m\n"); return 1; }
	if (ioctl(vfd, VIDIOC_G_FMT, &vf)) { fprintf(stderr, "video G_FMT: %m\n"); return 1; }
	printf("video fourcc=%.4s %ux%u field=%u bytesperline=%u sizeimage=%u\n",
	       (char *)&vf.fmt.pix.pixelformat, vf.fmt.pix.width, vf.fmt.pix.height,
	       vf.fmt.pix.field, vf.fmt.pix.bytesperline, vf.fmt.pix.sizeimage);

	query_ctrl(sfd, V4L2_CID_LINK_FREQ);
	query_ctrl(sfd, V4L2_CID_PIXEL_RATE);
	query_ctrl(sfd, V4L2_CID_EXPOSURE);
	query_ctrl(sfd, V4L2_CID_ANALOGUE_GAIN);
	query_ctrl(sfd, V4L2_CID_VBLANK);

	if (exposure >= 0) set_ctrl(sfd, V4L2_CID_EXPOSURE, exposure);
	if (gain >= 0) set_ctrl(sfd, V4L2_CID_ANALOGUE_GAIN, gain);

	close(sfd); close(cfd); close(vfd);
	printf("NEGOTIATE_OK\n");
	return 0;
}
