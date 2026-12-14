/* SPDX-License-Identifier: Apache-2.0
 * Minimal Android property service for running the original, version-matched
 * Samsung TEEGris normal-world daemons (tzdaemon, tzts_daemon) inside an
 * isolated Bionic (API 30) compatibility chroot on native glibc Linux.
 *
 * Android's bionic libc __system_property_set() connects to the filesystem
 * socket /dev/socket/property_service. Without init's property service the
 * original daemons exit during early secure-userland initialization. This
 * small service accepts SET requests and replies with PROP_SUCCESS(0); GETs
 * are served by bionic's legacy ".prop" file reader (see the setup script).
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
#include <sys/socket.h>
#include <sys/un.h>
#include <signal.h>

#define PROP_NAME_MAX 32
#define PROP_VALUE_MAX 92
#define SOCK_PATH "/dev/socket/property_service"

/* Bionic >= 26 prop_msg: u32 cmd, u32 serial, fixed name/value arrays. */
struct prop_msg {
    unsigned int cmd;
    unsigned int serial;
    char name[PROP_NAME_MAX];
    char value[PROP_VALUE_MAX];
};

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
    fprintf(stderr, "[propcore] listening on %s (%d props)\n", SOCK_PATH, nprops);
    for (;;) {
        int c = accept(s, NULL, NULL);
        if (c < 0) { if (errno == EINTR) continue; perror("accept"); continue; }
        struct prop_msg m;
        memset(&m, 0, sizeof m);
        ssize_t n = read(c, &m, sizeof m);
        if (n > 0) {
            char nm[PROP_NAME_MAX + 1] = {0};
            char vl[PROP_VALUE_MAX + 1] = {0};
            memcpy(nm, m.name, PROP_NAME_MAX);
            memcpy(vl, m.value, PROP_VALUE_MAX);
            fprintf(stderr, "[propcore] set cmd=0x%x name=%s value=%s\n", m.cmd, nm, vl);
            set_prop(nm, vl);
            unsigned int ok = 0; /* PROP_SUCCESS */
            (void)write(c, &ok, sizeof ok);
        }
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
