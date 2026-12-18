// SPDX-License-Identifier: GPL-2.0-only
/*
 * Bounded read-only media topology dump for one /dev/mediaN node.
 * Enumerates entities with MEDIA_IOC_ENUM_ENTITIES and their pads/links with
 * MEDIA_IOC_ENUM_LINKS. No STREAMON, no buffer queueing, no sensor writes:
 * this only reads the registered graph. Compiled against the running kernel's
 * own include/uapi/linux/media.h so struct layout always matches.
 */
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <linux/media.h>

#define MAX_PADS 32
#define MAX_LINKS 64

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
	int fd, id = 0, shown = 0;

	fd = open(path, O_RDONLY);
	if (fd < 0) {
		perror(path);
		return 1;
	}

	printf("== %s ==\n", path);
	for (;;) {
		memset(&ent, 0, sizeof(ent));
		ent.id = id | MEDIA_ENT_ID_FLAG_NEXT;
		if (ioctl(fd, MEDIA_IOC_ENUM_ENTITIES, &ent) < 0)
			break;
		printf("entity %u: name='%s' type=0x%08x (%s) revision=%u flags=0x%08x\n",
		       ent.id, ent.name, ent.type, entity_type(ent.type),
		       ent.revision, ent.flags);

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
				printf("\n  link: src e%u p%u (flags 0x%x) -> sink e%u p%u (flags 0x%x)",
				       links[i].source.entity, links[i].source.index,
				       links[i].source.flags, links[i].sink.entity,
				       links[i].sink.index, links[i].sink.flags);
			}
			printf("\n");
		} else {
			printf("  pads/links enumeration failed\n");
		}
		shown++;
		id = ent.id + 1;
		if (shown > 64)
			break;
	}
	close(fd);
	printf("entities enumerated: %d\n", shown);
	return 0;
}
