// SPDX-License-Identifier: GPL-2.0-only
/* Bounded native V4L2 control check; run only inside the camera switch lease.
 * No raw I2C, actuator/flash commands, frame persistence or permission changes.
 */
#include <errno.h>
#include <fcntl.h>
#include <linux/videodev2.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static int roundtrip(int fd, unsigned int id)
{
	struct v4l2_queryctrl q = { .id = id };
	struct v4l2_control saved = { .id = id }, value;
	int ret = 1;

	if (ioctl(fd, VIDIOC_QUERYCTRL, &q) || ioctl(fd, VIDIOC_G_CTRL, &saved))
		return 1;
	value = saved;
	value.value = saved.value < q.maximum ? saved.value + q.step : saved.value - q.step;
	if (value.value < q.minimum || ioctl(fd, VIDIOC_S_CTRL, &value))
		return 1;
	{
		struct v4l2_control readback = { .id = id };
		if (ioctl(fd, VIDIOC_G_CTRL, &readback) || readback.value != value.value)
			return 1;
	}
	printf("control %#x roundtrip %d -> %d", id, saved.value, value.value);
	value.value = q.minimum - 1;
	errno = 0;
	{
		int guard = ioctl(fd, VIDIOC_S_CTRL, &value);
		int saved_errno = errno;
		/* The native control layer clamps an out-of-range S_CTRL to its
		 * documented minimum instead of returning ERANGE.  Require that
		 * clamp result to be observable, then restore and verify it. */
		struct v4l2_control clamped = { .id = id };
		ret = guard == 0 && !errno && ioctl(fd, VIDIOC_G_CTRL, &clamped) == 0 &&
		      clamped.value == q.minimum ? 0 : 1;
		printf(" -> range_guard=%s(raw=%d/errno=%d,clamped=%d,min=%d)",
		       ret ? "FAIL" : "PASS", guard, saved_errno, clamped.value, q.minimum);
	}
	if (ioctl(fd, VIDIOC_S_CTRL, &saved)) {
		printf(" restore_errno=%d", errno);
		ret = 1;
	}
	value.id = id;
	if (ioctl(fd, VIDIOC_G_CTRL, &value) || value.value != saved.value) {
		printf(" readback=%d(want=%d)", value.value, saved.value);
		ret = 1;
	}
	printf(" restored=%s\n", ret ? "FAIL" : "PASS");
	if (ret)
		ioctl(fd, VIDIOC_S_CTRL, &saved);
	return ret;
}

int main(int argc, char **argv)
{
	static const unsigned int unsupported[] = {
		V4L2_CID_FOCUS_ABSOLUTE, V4L2_CID_FOCUS_AUTO, V4L2_CID_AUTO_FOCUS_START,
		V4L2_CID_IMAGE_STABILIZATION, V4L2_CID_FLASH_LED_MODE,
		V4L2_CID_HFLIP, V4L2_CID_VFLIP, V4L2_CID_ROTATE,
	};
	struct v4l2_queryctrl q = { .id = V4L2_CTRL_FLAG_NEXT_CTRL };
	unsigned int i, count = 0, writable = 0;
	int fd, ret = 0;

	if (argc != 2)
		return 2;
	fd = open(argv[1], O_RDWR | O_NONBLOCK);
	if (fd < 0) {
		perror(argv[1]);
		return 1;
	}
	while (!ioctl(fd, VIDIOC_QUERYCTRL, &q)) {
		printf("control %#x %s type=%u min=%d max=%d flags=%#x\n",
		       q.id, q.name, q.type, q.minimum, q.maximum, q.flags);
		if (++count > 32) { ret = 1; break; }
		if (q.type != V4L2_CTRL_TYPE_CTRL_CLASS && !(q.flags & V4L2_CTRL_FLAG_READ_ONLY)) {
			if (q.id != V4L2_CID_EXPOSURE && q.id != V4L2_CID_ANALOGUE_GAIN &&
			    q.id != V4L2_CID_VBLANK)
				ret = 1;
			writable++;
		}
		q.id |= V4L2_CTRL_FLAG_NEXT_CTRL;
	}
	if (errno != EINVAL || writable != 3)
		ret = 1;
	for (i = 0; i < sizeof(unsupported) / sizeof(unsupported[0]); i++) {
		memset(&q, 0, sizeof(q));
		q.id = unsupported[i];
		if (ioctl(fd, VIDIOC_QUERYCTRL, &q) != -1 || errno != EINVAL)
			ret = 1;
	}
	ret |= roundtrip(fd, V4L2_CID_EXPOSURE);
	ret |= roundtrip(fd, V4L2_CID_ANALOGUE_GAIN);
	printf("unsupported AF/stabilization/flash/dynamic-orientation absent; result=%s\n",
	       ret ? "FAIL" : "PASS");
	close(fd);
	return ret;
}
