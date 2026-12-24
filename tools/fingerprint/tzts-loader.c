/* SPDX-License-Identifier: GPL-2.0-only
 * Native glibc secure-driver (TA) loader, equivalent to Samsung tzts_daemon.
 *
 * Enumerates /vendor/tee/driver/ entries and, for each file whose name is a UUID,
 * delivers the Samsung-signed SEC2/SEC3 TA image to Secure World for signature
 * verification + load via TEECS_OpenSession (the same path the original
 * tzts_daemon takes). It sets the crypto clock, opens each driver session,
 * and reports the Secure World result.
 *
 * This is a DIAGNOSTIC loader. It does not authenticate, enroll, or authorize
 * anything; it only requests that Samsung-signed driver TAs be loaded by the
 * Secure World's own verifier. It must not be run against a live device
 * without owner-approved, isolated, rollback-safe deployment.
 */
#define _GNU_SOURCE
#include "teegris-client.h"

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>

#define DRIVER_DIR "/vendor/tee/driver"

/* Parse a filename of the form 00000000-0000-0000-0000-XXXXXXXXXXXX into a
 * 16-byte little-endian wire UUID. Returns 1 on success, 0 on non-UUID. */
static int parse_uuid_filename(const char *name, tg_uuid *out)
{
	if (strlen(name) != 36)
		return 0;
	if (name[8] != '-' || name[13] != '-' || name[18] != '-' || name[23] != '-')
		return 0;
	/* canonical all-nil prefix 00000000-0000-0000-0000- */
	static const char prefix[] = "00000000-0000-0000-0000-";
	if (strncmp(name, prefix, strlen(prefix)) != 0)
		return 0;
	const char *tail = name + strlen(prefix);
	if (strlen(tail) != 12)
		return 0;
	uint8_t b[6];
	for (int i = 0; i < 6; i++) {
		char hi = tail[i * 2], lo = tail[i * 2 + 1];
		int hv = hi <= '9' ? hi - '0' : (hi >= 'a' ? hi - 'a' + 10 : hi - 'A' + 10);
		int lv = lo <= '9' ? lo - '0' : (lo >= 'a' ? lo - 'a' + 10 : lo - 'A' + 10);
		if (hv < 0 || hv > 15 || lv < 0 || lv > 15)
			return 0;
		b[i] = (uint8_t)((hv << 4) | lv);
	}
	memset(out, 0, sizeof(*out));
	memcpy(out->clock_seq_node + 2, b, 6);
	return 1;
}

static int read_whole_file(const char *path, void **buf, size_t *len)
{
	int fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
	if (fd < 0)
		return -1;
	struct stat st;
	if (fstat(fd, &st) != 0 || !S_ISREG(st.st_mode)) { close(fd); return -1; }
	*len = (size_t)st.st_size;
	*buf = malloc(*len ? *len : 1);
	if (!*buf) { close(fd); return -1; }
	size_t got = 0;
	while (got < *len) {
		ssize_t n = read(fd, (char *)*buf + got, *len - got);
		if (n <= 0) { free(*buf); *buf = NULL; close(fd); return -1; }
		got += (size_t)n;
	}
	close(fd);
	return 0;
}

int main(void)
{
	DIR *d = opendir(DRIVER_DIR);
	if (!d) {
		fprintf(stderr, "stage=opendir path=%s errno=%d\n", DRIVER_DIR, errno);
		return 2;
	}

	tg_context ctx;
	tg_result r = tg_initialize_context("TEE Samsung", &ctx);
	if (r != TG_SUCCESS) {
		fprintf(stderr, "stage=initialize_context result=0x%08x\n", r);
		closedir(d);
		return 2;
	}

	int loaded = 0, failed = 0;
	struct dirent *de;
	while ((de = readdir(d)) != NULL) {
		if (de->d_name[0] == '.')
			continue;
		tg_uuid uuid;
		if (!parse_uuid_filename(de->d_name, &uuid))
			continue;

		char path[512];
		snprintf(path, sizeof(path), "%s/%s", DRIVER_DIR, de->d_name);
		void *img = NULL;
		size_t len = 0;
		if (read_whole_file(path, &img, &len) != 0) {
			fprintf(stderr, "stage=read_ta path=%s errno=%d\n", path, errno);
			failed++;
			continue;
		}

		/* Optional: turn the crypto clock on as tzts_daemon does via
		 * TEECS_SetCryptoClk (ioctl TZIO_CRYPTO_CLOCK_CONTROL on /dev/tzdev). */
		int tzfd = open("/dev/tzdev", O_RDWR | O_CLOEXEC | O_NOFOLLOW);
		if (tzfd >= 0) {
			(void)ioctl(tzfd, TG_IOC_CRYPTO_CLOCK, TG_CRYPTO_CLOCK_ON);
			close(tzfd);
		}

		tg_session sess;
		uint32_t origin = 0;
		r = tg_open_session_image(&ctx, &sess, &uuid, img, len,
			TG_LOGIN_PUBLIC, NULL, NULL, &origin);
		free(img);

		if (r != TG_SUCCESS) {
			fprintf(stderr, "stage=load_ta name=%s result=0x%08x origin=%u\n",
				de->d_name, r, origin);
			failed++;
			continue;
		}
		tg_close_session(&sess);
		printf("stage=loaded name=%s result=0x%08x\n", de->d_name, r);
		loaded++;
	}
	closedir(d);
	tg_finalize_context(&ctx);
	printf("stage=summary loaded=%d failed=%d\n", loaded, failed);
	return (failed == 0 && loaded > 0) ? 0 : 1;
}
