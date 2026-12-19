// SPDX-License-Identifier: GPL-2.0-only
/*
 * Bounded read-only media topology dump for one /dev/mediaN node.
 * Enumerates entities with MEDIA_IOC_ENUM_ENTITIES and their pads/links with
 * MEDIA_IOC_ENUM_LINKS. No STREAMON, no buffer queueing, no sensor writes:
 * this only reads the registered graph. Compiled against the running kernel's
 * own include/uapi/linux/media.h so struct layout always matches.
 */
#include <fcntl.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <linux/media.h>
#include <linux/v4l2-subdev.h>

#define MAX_PADS 32
#define MAX_LINKS 64

/* Resolve only the device already identified by a media entity. Never probe
 * unrelated video nodes (this handset also has vendor codec/ISP devices). */
static int inspect_formats(const struct media_entity_desc *ent)
{
	char sysdev[128], target[512], node[128];
	struct stat st;
	const char *name;
	ssize_t len;
	unsigned int i;
	int fd, written, ret = 0;

	if (!ent->dev.major)
		return 0;
	snprintf(sysdev, sizeof(sysdev), "/sys/dev/char/%u:%u",
		 ent->dev.major, ent->dev.minor);
	len = readlink(sysdev, target, sizeof(target) - 1);
	if (len < 0 || len == sizeof(target) - 1) {
		fprintf(stderr, "cannot resolve %s\n", sysdev);
		return 1;
	}
	target[len] = '\0';
	name = strrchr(target, '/');
	if (!name || (strncmp(name + 1, "video", 5) &&
		      strncmp(name + 1, "v4l-subdev", 10)))
		return 1;
	written = snprintf(node, sizeof(node), "/dev/%s", name + 1);
	if (written < 0 || (size_t)written >= sizeof(node))
		return 1;
	fd = open(node, O_RDONLY | O_NONBLOCK | O_NOFOLLOW);
	if (fd < 0) {
		perror(node);
		return 1;
	}
	if (fstat(fd, &st) || !S_ISCHR(st.st_mode) ||
	    major(st.st_rdev) != ent->dev.major || minor(st.st_rdev) != ent->dev.minor) {
		fprintf(stderr, "%s does not match entity device\n", node);
		close(fd);
		return 1;
	}
	printf("  node=%s\n", node);
	if (!strncmp(name + 1, "v4l-subdev", 10)) {
		for (i = 0; i < ent->pads; i++) {
			struct v4l2_subdev_format fmt = {
				.which = V4L2_SUBDEV_FORMAT_ACTIVE, .pad = i,
			};
			if (ioctl(fd, VIDIOC_SUBDEV_G_FMT, &fmt)) {
				perror("SUBDEV_G_FMT");
				ret = 1;
				continue;
			}
			printf("  ACTIVE pad%u %ux%u code=%#x field=%u\n", i,
			       fmt.format.width, fmt.format.height,
			       fmt.format.code, fmt.format.field);
		}
	} else {
		struct v4l2_format fmt = { .type = V4L2_BUF_TYPE_VIDEO_CAPTURE };
		if (ioctl(fd, VIDIOC_G_FMT, &fmt)) {
			perror("G_FMT");
			ret = 1;
		} else {
			printf("  VIDEO %ux%u fourcc=%#x field=%u stride=%u size=%u\n",
			       fmt.fmt.pix.width, fmt.fmt.pix.height,
			       fmt.fmt.pix.pixelformat, fmt.fmt.pix.field,
			       fmt.fmt.pix.bytesperline, fmt.fmt.pix.sizeimage);
		}
	}
	close(fd);
	return ret;
}

static const char *entity_type(uint32_t type)
{
	switch (type) {
	case MEDIA_ENT_F_CAM_SENSOR:	return "cam-sensor";
	case MEDIA_ENT_F_IO_V4L:		return "io-v4l";
	default:				return "other";
	}
}

int main(int argc, char **argv)
{
	struct media_entity_desc ent;
	struct media_links_enum lenum;
	struct media_pad_desc pads[MAX_PADS];
	struct media_link_desc links[MAX_LINKS];
	const char *path = argc > 1 ? argv[1] : "/dev/media0";
	unsigned int id = 0;
	int fd, shown = 0, ret = 0;

	fd = open(path, O_RDONLY);
	if (fd < 0) {
		perror(path);
		return 1;
	}

	printf("== %s ==\n", path);
	for (;;) {
		memset(&ent, 0, sizeof(ent));
		ent.id = id | MEDIA_ENT_ID_FLAG_NEXT;
		if (ioctl(fd, MEDIA_IOC_ENUM_ENTITIES, &ent) < 0) {
			if (errno != EINVAL) {
				perror("ENUM_ENTITIES");
				ret = 1;
			}
			break;
		}
		printf("entity %u: name='%s' type=0x%08x (%s) revision=%u flags=0x%08x\n",
		       ent.id, ent.name, ent.type, entity_type(ent.type),
		       ent.revision, ent.flags);
		if (ent.pads > MAX_PADS || ent.links > MAX_LINKS || ent.id <= id) {
			fprintf(stderr, "entity exceeds bounded enumeration\n");
			ret = 1;
			break;
		}
		ret |= inspect_formats(&ent);

		memset(pads, 0, sizeof(pads));
		memset(links, 0, sizeof(links));
		memset(&lenum, 0, sizeof(lenum));
		lenum.entity = ent.id;
		lenum.pads = pads;
		lenum.links = links;
		if (ioctl(fd, MEDIA_IOC_ENUM_LINKS, &lenum) == 0) {
			int i, n = 0;
			for (i = 0; i < MAX_PADS; i++)
				if (pads[i].entity)
					n++;
			printf("  pads=%d", n);
			for (i = 0; i < MAX_LINKS; i++) {
				if (!links[i].source.entity && !links[i].sink.entity)
					break;
				printf("\n  link: src e%u p%u (flags 0x%x) -> sink e%u p%u (flags 0x%x) link_flags=0x%x",
				       links[i].source.entity, links[i].source.index,
				       links[i].source.flags, links[i].sink.entity,
				       links[i].sink.index, links[i].sink.flags, links[i].flags);
			}
			printf("\n");
		} else {
			printf("  pads/links enumeration failed\n");
			ret = 1;
		}
		shown++;
		/* NEXT requests the first entity strictly after this ID. */
		id = ent.id;
		if (shown >= 64) {
			ret = 1;
			break;
		}
	}
	close(fd);
	printf("entities enumerated: %d\n", shown);
	return ret || !shown;
}
