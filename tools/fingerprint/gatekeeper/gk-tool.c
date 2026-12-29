/* SPDX-License-Identifier: GPL-2.0-only
 * Nuxel Gatekeeper (GATEKE) owner-facing credential tool.
 *
 * Legitimate normal-world front-end for the Samsung-signed GATEKE TA. It
 * performs the storage-affecting enroll/verify operations that the native
 * client (teegris-client + gatekeeper) implements, strictly behind an explicit
 * approval + private PIN input:
 *
 *   --status              non-mutating GATEKE session open only.
 *   --enroll  --uid N     first/set credential: prompt PIN (private, no echo),
 *                         send gk_enroll(uid, empty current, desired PIN),
 *                         persist the returned 58-byte handle (mode 0600).
 *   --verify  --uid N     verify the stored credential: prompt PIN (private),
 *         [--challenge H] send gk_verify, and on success emit the minted
 *          --token-out P  69-byte hw_auth_token_t to P (mode 0600).
 *
 * SECURITY (non-negotiable):
 *  - The PIN is read from fd 0 (a private pipe/terminal), NEVER from argv,
 *    environment, a file, or a log. It is scrubbed immediately.
 *  - The 69-byte hw_auth_token_t is confidential bindata: it is written only
 *    to the requested --token-out path (0600), never stdout/stderr/logs. On
 *    --verify without --token-out, only success/failure is reported.
 *  - The handle is also confidential: it is written only to the secured
 *    handle path, never printed.
 *  - Enroll/verify are STORAGE-AFFECTING and demand explicit approval. They
 *    refuse to run unless --approve-live is present AND the caller supplies a
 *    private PIN. No silent/fabricated authorization is produced.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <termios.h>
#include <unistd.h>
#include <stdint.h>
#include <time.h>

#include "gatekeeper.h"

#define GK_DEFAULT_HANDLE_PATH "/var/lib/nuxel/security/gatekeeper-handle.bin"
#define GK_MAX_PIN 128
#define GK_HANDLE_CAP 0x40

/* memset_s-style scrub without dependency; volatile to avoid elision. */
static void scrub(void *p, size_t n)
{
    if (!p) return;
    volatile unsigned char *v = (volatile unsigned char *)p;
    while (n--) *v++ = 0;
}

/* Read one line up to cap bytes from fd (may be a terminal or pipe).
 * Never echo when fd is a TTY. Returns length, or (size_t)-1 on EOF/error. */
static ssize_t read_secret_line(int fd, char *out, size_t cap)
{
    struct termios oldt, newt;
    int is_tty = isatty(fd);
    if (is_tty) {
        if (tcgetattr(fd, &oldt) != 0) return -1;
        newt = oldt;
        newt.c_lflag &= ~(unsigned)ECHO;
        tcsetattr(fd, TCSAFLUSH, &newt);
    }
    size_t n = 0;
    char c;
    while (n < cap) {
        ssize_t got = read(fd, &c, 1);
        if (got <= 0) { if (is_tty) tcsetattr(fd, TCSAFLUSH, &oldt); return -1; }
        if (c == '\n' || c == '\r') { if (is_tty) { write(1, "\n", 1); } break; }
        out[n++] = c;
    }
    out[n] = 0;
    if (is_tty) tcsetattr(fd, TCSAFLUSH, &oldt);
    return (ssize_t)n;
}

static int write_secure_file(const char *path, const void *data, size_t len)
{
    if (!path || !data || !len) return -1;
    int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0600);
    if (fd < 0) return -1;
    ssize_t w = write(fd, data, len);
    int rc = (w == (ssize_t)len) ? 0 : -1;
    close(fd);
    if (rc == 0) chmod(path, 0600);
    return rc;
}

static int read_file(const char *path, void *data, size_t cap, size_t *out_len)
{
    int fd = open(path, O_RDONLY | O_NOFOLLOW);
    if (fd < 0) return -1;
    ssize_t n = read(fd, data, cap);
    close(fd);
    if (n <= 0) return -1;
    *out_len = (size_t)n;
    return 0;
}

static int run_status(void)
{
    gk_session gs;
    memset(&gs, 0, sizeof(gs));
    uint32_t origin = 0;
    tg_result r = gk_open(&gs, &origin);
    printf("gk_open_session result=0x%08x origin=%u\n", r, origin);
    if (r != TG_SUCCESS) return 1;
    gk_close(&gs);
    return 0;
}

static int run_enroll(uint32_t uid, const char *handle_path)
{
    char pin[GK_MAX_PIN], pin2[GK_MAX_PIN];
    printf("Enter new credential (private, no echo): ");
    fflush(stdout);
    ssize_t n1 = read_secret_line(0, pin, sizeof(pin) - 1);
    if (n1 < 0 || n1 == 0) { printf("\nno credential entered\n"); return 2; }
    printf("Confirm credential: ");
    fflush(stdout);
    ssize_t n2 = read_secret_line(0, pin2, sizeof(pin2) - 1);
    if (n2 < 0) { scrub(pin, sizeof(pin)); scrub(pin2, sizeof(pin2)); return 2; }
    if (n1 != n2 || memcmp(pin, pin2, (size_t)n1) != 0) {
        printf("\nconfirmation mismatch\n");
        scrub(pin, sizeof(pin)); scrub(pin2, sizeof(pin2));
        return 3;
    }

    gk_session gs;
    memset(&gs, 0, sizeof(gs));
    uint32_t origin = 0;
    tg_result r = gk_open(&gs, &origin);
    if (r != TG_SUCCESS) {
        printf("\ngk_open failed 0x%08x\n", r);
        scrub(pin, sizeof(pin)); scrub(pin2, sizeof(pin2));
        return 4;
    }

    uint8_t handle[GK_HANDLE_CAP]; uint32_t hlen = sizeof(handle);
    r = gk_enroll(&gs, uid, NULL, 0, NULL, 0, pin, (uint32_t)n1,
                  handle, &hlen, &origin, 1 /* allow_live after approval */);
    scrub(pin, sizeof(pin)); scrub(pin2, sizeof(pin2));

    if (r != TG_SUCCESS) {
        printf("gk_enroll failed result=0x%08x origin=%u\n", r, origin);
        gk_close(&gs);
        return 5;
    }
    printf("gk_enroll OK handle_len=%u\n", hlen);
    int wrc = write_secure_file(handle_path, handle, hlen);
    gk_close(&gs);
    scrub(handle, sizeof(handle));
    if (wrc != 0) { printf("handle persist failed\n"); return 6; }
    return 0;
}

static int run_verify(uint32_t uid, const char *handle_path,
                      const char *token_path, uint64_t challenge)
{
    uint8_t handle[GK_HANDLE_CAP]; size_t hlen = 0;
    if (read_file(handle_path, handle, sizeof(handle), &hlen) != 0) {
        printf("no enrolled handle at %s\n", handle_path);
        return 2;
    }

    char pin[GK_MAX_PIN];
    printf("Enter credential (private, no echo): ");
    fflush(stdout);
    ssize_t n = read_secret_line(0, pin, sizeof(pin) - 1);
    if (n < 0 || n == 0) { printf("\nno credential entered\n"); return 3; }

    gk_session gs;
    memset(&gs, 0, sizeof(gs));
    uint32_t origin = 0;
    tg_result r = gk_open(&gs, &origin);
    if (r != TG_SUCCESS) {
        printf("\ngk_open failed 0x%08x\n", r);
        scrub(pin, sizeof(pin)); scrub(handle, sizeof(handle));
        return 4;
    }

    hw_auth_token_t token;
    memset(&token, 0, sizeof(token));
    r = gk_verify(&gs, uid, challenge, pin, (uint32_t)n,
                  handle, (uint32_t)hlen, &token, &origin,
                  1 /* allow_live after approval */);
    scrub(pin, sizeof(pin));
    scrub(handle, sizeof(handle));

    if (r != TG_SUCCESS || origin != TG_ORIGIN_TRUSTED_APP) {
        printf("\ngk_verify failed result=0x%08x origin=%u\n", r, origin);
        gk_close(&gs);
        return 5;
    }
    printf("\ngk_verify OK origin=%u\n", origin);
    if (token_path) {
        if (write_secure_file(token_path, &token, sizeof(token)) != 0) {
            printf("token write failed\n");
            gk_close(&gs); scrub(&token, sizeof(token));
            return 6;
        }
    }
    gk_close(&gs);
    scrub(&token, sizeof(token));
    return 0;
}

static void usage(const char *a0)
{
    fprintf(stderr,
        "usage:\n"
        "  %s --status\n"
        "  %s --enroll --uid N [--handle-out PATH] --approve-live\n"
        "  %s --verify  --uid N [--handle PATH] [--token-out PATH] [--challenge HEX] --approve-live\n"
        "  (challenge is the 64-bit value returned by fp-tool --pre-enroll;\n"
        "   it binds the Gatekeeper token to the FINGERPRINT TA pre-enroll state)\n",
        a0, a0, a0);
}

int main(int argc, char **argv)
{
    uint32_t uid = 0;
    int approve_live = 0;
    const char *handle_path = GK_DEFAULT_HANDLE_PATH;
    const char *token_path = NULL;
    int mode = 0; /* 1=status,2=enroll,3=verify */
    uint64_t challenge = 0; /* 0 => no-challenge default */

    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--status")) mode = 1;
        else if (!strcmp(argv[i], "--enroll")) mode = 2;
        else if (!strcmp(argv[i], "--verify")) mode = 3;
        else if (!strcmp(argv[i], "--approve-live")) approve_live = 1;
        else if (!strcmp(argv[i], "--uid") && i + 1 < argc) uid = (uint32_t)strtoul(argv[++i], NULL, 0);
        else if (!strcmp(argv[i], "--handle-out") && i + 1 < argc) handle_path = argv[++i];
        else if (!strcmp(argv[i], "--handle") && i + 1 < argc) handle_path = argv[++i];
        else if (!strcmp(argv[i], "--token-out") && i + 1 < argc) token_path = argv[++i];
        else if (!strcmp(argv[i], "--challenge") && i + 1 < argc)
            challenge = (uint64_t)strtoull(argv[++i], NULL, 16);
        else { usage(argv[0]); return 64; }
    }

    if (mode == 1) return run_status();

    /* enroll/verify are storage-affecting; without explicit approval they
     * refuse before prompting or touching the TEE. */
    if (!approve_live) {
        fprintf(stderr, "refused: storage-affecting operation requires --approve-live\n");
        return 77;
    }
    if (mode == 2) return run_enroll(uid, handle_path);
    if (mode == 3) return run_verify(uid, handle_path, token_path, challenge);
    usage(argv[0]);
    return 64;
}
