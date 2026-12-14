/* SPDX-License-Identifier: GPL-2.0-only
 * Diagnostic only. Wire ABI: Linux4 exynos9820 f7194c1d15ed,
 * drivers/misc/tzdev/{tz_common.h,teec/iw_messages.h,teec/context.c}.
 * Uses its real executable identity; optional preparation only, no TA invoke.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

struct data { uint64_t buffer, size; uint32_t flags; } __attribute__((packed));
struct request { uint32_t cmd, serial; };
struct reply { uint32_t cmd, serial, result, origin, context, group; };
_Static_assert(sizeof(struct data) == 20, "TZDEV data ABI");
_Static_assert(sizeof(struct reply) == 24, "context reply ABI");
#define CONNECT _IOW('c', 130, int)
#define SEND _IOW('c', 132, int)
#define RECV _IOWR('c', 133, int)

static uint32_t context_id;

static int valid_reply(const struct reply *rep, int bytes, size_t expected_size,
                       uint32_t expected_cmd, uint32_t serial)
{
    return bytes == (int)expected_size && rep->cmd == expected_cmd &&
           rep->serial == serial && rep->origin >= 1 && rep->origin <= 4;
}

static int exchange(int fd, uint32_t cmd, uint32_t serial, size_t size)
{
    struct request req = {cmd, serial};
    struct reply rep = {0};
    struct data tx = {(uintptr_t)&req, sizeof(req), 0};
    struct data rx = {(uintptr_t)&rep, sizeof(rep), 0};
    int n = ioctl(fd, SEND, &tx);
    if (n != (int)sizeof(req)) {
        fprintf(stderr, "stage=send command=%u bytes=%d errno=%d\n", cmd, n, n < 0 ? errno : 0);
        return 1;
    }
    n = ioctl(fd, RECV, &rx);
    if (!valid_reply(&rep, n, size, cmd + 11, serial)) {
        fprintf(stderr, "stage=reply command=%u bytes=%d errno=%d malformed=1\n", cmd, n, n < 0 ? errno : 0);
        return 1;
    }
    printf("stage=%s result=0x%08x origin=%u fingerprint_ready=false\n",
           cmd == 1 ? "initialize_context" : "finalize_context", rep.result, rep.origin);
    if (cmd == 1 && rep.result == 0) context_id = rep.context;
    return rep.result != 0;
}

/* Session preparation is source-defined root-task lookup, not a TA command.
 * No image supplied: this cannot import a substitute or alter a trustlet. */
static int prepare_fingerprint(void)
{
    struct __attribute__((packed)) {
        struct request base;
        uint8_t uuid[16];
        uint32_t context, offset, size, id;
    } req = {{4, 0}, {0}, 0, 0, 0, 0};
    _Static_assert(sizeof(req) == 40, "prepare ABI");
    const uint8_t tail[8] = {0, 0, 0x46, 0x49, 0x4e, 0x47, 0x45, 0x02};
    memcpy(req.uuid + 8, tail, sizeof(tail));
    req.context = context_id;
    struct reply rep = {0};
    struct data tx = {(uintptr_t)&req, sizeof(req), 0};
    struct data rx = {(uintptr_t)&rep, sizeof(rep), 0};
    char name[256] = "socket://root_task_iwd_sock";
    int fd = open("/dev/tziwsock", O_RDWR | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) { fprintf(stderr, "stage=session_socket errno=%d\n", errno); return 1; }
    int result = 1;
    if (ioctl(fd, CONNECT, name) < 0) {
        fprintf(stderr, "stage=session_connect errno=%d\n", errno);
        goto done;
    }
    int n = ioctl(fd, SEND, &tx);
    if (n != (int)sizeof(req)) {
        fprintf(stderr, "stage=prepare_send bytes=%d errno=%d\n", n, n < 0 ? errno : 0);
        goto done;
    }
    n = ioctl(fd, RECV, &rx);
    if (!valid_reply(&rep, n, 16, 14, 0)) {
        fprintf(stderr, "stage=prepare_reply bytes=%d errno=%d malformed=1\n", n, n < 0 ? errno : 0);
        goto done;
    }
    printf("stage=prepare_fingerprint result=0x%08x origin=%u fingerprint_ready=false\n", rep.result, rep.origin);
    result = rep.result != 0;
done:
    close(fd);
    return result;
}

int main(int argc, char **argv)
{
    if (argc != 2 || (strcmp(argv[1], "--context-only") != 0 && strcmp(argv[1], "--prepare-fingerprint") != 0)) {
        fprintf(stderr, "Usage: %s --context-only | --prepare-fingerprint\nReview live TZDEV lifecycle/config before running. No fingerprint operations.\n", argv[0]);
        return 2;
    }
    setvbuf(stdout, NULL, _IONBF, 0);
    /* SIGALRM requests process termination; an uninterruptible kernel wait
     * may delay delivery. This is not a secure-world cancellation guarantee.
     * Closing a connected client socket was reviewed; no listener is created. */
    alarm(10);
    int fd = open("/dev/tziwsock", O_RDWR | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) { fprintf(stderr, "stage=open errno=%d\n", errno); return 1; }
    char name[256] = "socket://root_task_iwd_sock";
    int result = 1;
    if (ioctl(fd, CONNECT, name) < 0)
        fprintf(stderr, "stage=connect errno=%d\n", errno);
    else if (exchange(fd, 1, 0, 24) == 0) {
        result = strcmp(argv[1], "--prepare-fingerprint") == 0 ? prepare_fingerprint() : 0;
        if (exchange(fd, 2, 1, 16) != 0) result = 1;
    }
    close(fd);
    alarm(0);
    return result;
}
