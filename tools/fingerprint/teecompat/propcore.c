/* SPDX-License-Identifier: Apache-2.0
 * Minimal Android property service for running the original, version-matched
 * Samsung TEEGris normal-world daemons (tzdaemon, tzts_daemon) inside an
 * isolated Bionic (API 30) compatibility chroot on native glibc Linux.
 *
 * Android's bionic libc __system_property_set() connects to the filesystem
 * socket /dev/socket/property_service. Without init's property service the
 * original daemons exit during early secure-userland initialization. This
 * small service accepts SET requests, validates their framing and replies with
 * PROP_SUCCESS; GETs are served by bionic's legacy ".prop" file reader (see
 * the setup script), never by this process.
 *
 * Wire ABI (AOSP bionic/libc/include/sys/_system_properties.h):
 *
 *   #define PROP_NAME_MAX   32
 *   #define PROP_VALUE_MAX  92
 *   struct prop_msg {              // packed, 128 bytes, NO serial field
 *       unsigned cmd;              // PROP_MSG_SETPROP(1) / SETPROP2(2)
 *       char name[PROP_NAME_MAX];  // NUL-terminated
 *       char value[PROP_VALUE_MAX];// NUL-terminated
 *   };
 *
 * The previous revision carried a spurious `unsigned serial` member between
 * `cmd` and `name`. That shifted every name/value read by four bytes, which is
 * why the diagnostic log showed "or.tzdaemon" instead of "vendor.tzdaemon"
 * and "ped" instead of "Stopped". The socket protocol has no serial field.
 *
 * This is diagnostic/infrastructure only. It performs no authentication,
 * enrollment, or authorization, and it never forges or relaxes secure-world
 * policy. It must not be pointed at production credential state until the
 * full safe-deploy and rollback procedure is approved by the owner.
 */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <stdint.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/stat.h>
#include <signal.h>

#define PROP_NAME_MAX 32
#define PROP_VALUE_MAX 92
#define SOCK_PATH "/dev/socket/property_service"

/* AOSP property_service reply codes (init/property_service.cpp). */
#define PROP_SUCCESS               0u
#define PROP_ERROR_READ_DATA       0xffffffffu
#define PROP_ERROR_INIT_FAILED     0xfffffffdu
#define PROP_ERROR_INVALID_NAME    0xfffffffcu
#define PROP_ERROR_INVALID_MSG     0xfffffffbu

/* AOSP property SET command ids (bionic/libc/system_property_api). */
#define PROP_MSG_SETPROP  1u
#define PROP_MSG_SETPROP2 2u

struct prop_msg {
	uint32_t cmd;
	char name[PROP_NAME_MAX];
	char value[PROP_VALUE_MAX];
};
_Static_assert(sizeof(struct prop_msg) == PROP_NAME_MAX + PROP_VALUE_MAX + 4,
    "prop_msg ABI: cmd(4) + name(32) + value(92), no serial field");

typedef struct { char *name; char *value; } prop_t;
static prop_t props[512];
static int nprops;

static void set_prop(const char *name, const char *value) {
	for (int i = 0; i < nprops; i++) {
		if (!strcmp(props[i].name, name)) {
			free(props[i].value);
			props[i].value = strdup(value ? value : "");
			return;
		}
	}
	if (nprops < (int)(sizeof(props) / sizeof(props[0]))) {
		props[nprops].name = strdup(name);
		props[nprops].value = strdup(value ? value : "");
		nprops++;
	}
}

static void load_prop_file(const char *path) {
	FILE *f = fopen(path, "r");
	if (!f) return;
	char line[1024];
	while (fgets(line, sizeof line, f)) {
		char *p = line;
		while (*p == ' ' || *p == '\t') p++;
		if (*p == '#' || *p == '\0' || *p == '\n') continue;
		char *eq = strchr(p, '=');
		if (!eq) continue;
		*eq = 0;
		char *val = eq + 1;
		char *nl = strchr(val, '\n');
		if (nl) *nl = 0;
		nl = strchr(val, '\r');
		if (nl) *nl = 0;
		set_prop(p, val);
	}
	fclose(f);
}

/* Validate a single property SET frame. Returns 0 on success and fills
 * `name`/`value` as NUL-terminated strings; returns a negative error and
 * closes/fails the request otherwise. */
static int validate_set(struct prop_msg *m, char *name, char *value) {
	if (m->cmd != PROP_MSG_SETPROP && m->cmd != PROP_MSG_SETPROP2)
		return -(int)PROP_ERROR_INVALID_MSG;

	/* Both fixed arrays must be NUL-terminated within their bounds. A
	 * non-terminated name/value is a malformed frame, never a property. */
	m->name[PROP_NAME_MAX - 1] = '\0';
	m->value[PROP_VALUE_MAX - 1] = '\0';
	memcpy(name, m->name, PROP_NAME_MAX);
	memcpy(value, m->value, PROP_VALUE_MAX);

	/* Android property names are dot-separated [A-Za-z0-9_.-]; an empty name
	 * (or a non-NUL-but-empty frame) is invalid. */
	if (name[0] == '\0')
		return -(int)PROP_ERROR_INVALID_NAME;

	/* A value may be empty (legitimate for "resetting" some properties), but
	 * the name must look like a property. Reject whitespace/control prefixes
	 * to avoid accepting garbage frames as authoritative state. */
	for (char *p = name; *p; p++) {
		unsigned char c = (unsigned char)*p;
		if (c <= 0x20 || c == 0x7f)
			return -(int)PROP_ERROR_INVALID_NAME;
	}
	return 0;
}

static void serve(void) {
	int s = socket(AF_UNIX, SOCK_STREAM, 0);
	if (s < 0) { perror("socket"); exit(1); }
	unlink(SOCK_PATH);
	struct sockaddr_un a;
	memset(&a, 0, sizeof a);
	a.sun_family = AF_UNIX;
	strncpy(a.sun_path, SOCK_PATH, sizeof(a.sun_path) - 1);
	if (bind(s, (struct sockaddr *)&a, sizeof a) < 0) { perror("bind"); exit(1); }
	if (listen(s, 16) < 0) { perror("listen"); exit(1); }
	if (chmod(SOCK_PATH, 0660) < 0) { /* best-effort; already 0600 by umask */ }
	fprintf(stderr, "[propcore] listening on %s (%d props)\n", SOCK_PATH, nprops);
	for (;;) {
		int c = accept(s, NULL, NULL);
		if (c < 0) { if (errno == EINTR) continue; perror("accept"); continue; }
		struct prop_msg m;
		memset(&m, 0, sizeof m);
		/* One request = exactly one SET frame. A short read is a malformed
		 * client, reported as a read error, never a success. */
		ssize_t n = 0;
		while (n < (ssize_t)sizeof(m)) {
			ssize_t r = read(c, (char *)&m + n, sizeof(m) - (size_t)n);
			if (r <= 0) break;
			n += r;
		}
		uint32_t reply = PROP_ERROR_READ_DATA;
		if (n == (ssize_t)sizeof(m)) {
			char nm[PROP_NAME_MAX] = {0};
			char vl[PROP_VALUE_MAX] = {0};
			if (validate_set(&m, nm, vl) == 0) {
				set_prop(nm, vl);
				reply = PROP_SUCCESS;
				/* Log command id only; never treat an ACK as security state. */
				fprintf(stderr, "[propcore] set cmd=%u name=%s value=%s\n",
					m.cmd, nm, vl);
			} else {
				reply = PROP_ERROR_INVALID_NAME;
			}
		}
		if (write(c, &reply, sizeof reply) != (ssize_t)sizeof reply)
			fprintf(stderr, "[propcore] write reply failed: %s\n", strerror(errno));
		close(c);
	}
}

int main(void) {
	signal(SIGPIPE, SIG_IGN);
	load_prop_file("/system/build.prop");
	load_prop_file("/vendor/build.prop");
	load_prop_file("/default.prop");
	load_prop_file("/product/build.prop");
	load_prop_file("/odm/build.prop");
	serve();
	return 0;
}
