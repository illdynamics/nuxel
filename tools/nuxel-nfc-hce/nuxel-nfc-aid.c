/*
 * nuxel-nfc-aid: bounded AF_NFC exchange on one connected socket.
 *
 * This is the native Linux (not Android) side of the benign test pair.  The
 * Nuxel daemon owns discovery. Multi-APDU mode retains one socket across
 * commands. Legacy single-frame mode releases the activation on exit.
 *
 * ABI: pinned Linux 4.14 include/uapi/linux/nfc.h
 *   AF_NFC = 39, NFC_SOCKPROTO_RAW = 0, struct sockaddr_nfc = 1+3*u32.
 * Root-only by intended deployment; this binary never opens I2C or /dev/nfc0.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>

/* Exact Linux 4.14 include/uapi/linux/nfc.h definitions.  They are copied
   here intentionally so the helper compiles against a normal libc sysroot;
   tests/pwnage65000/test_nfc_hce.py pins them to the kernel header. */
#ifndef AF_NFC
#define AF_NFC 39
#endif
#define NFC_SOCKPROTO_RAW 0
#define NFC_PROTO_ISO14443 4
struct sockaddr_nfc {
    sa_family_t sa_family;
    uint32_t dev_idx;
    uint32_t target_idx;
    uint32_t nfc_protocol;
};

#define MAX_APDU 1024
#define MAX_RX 4096

static int parse_u32(const char *s, uint32_t *out) {
    char *end = NULL;
    unsigned long v;
    if (!s || !*s) return -1;
    errno = 0;
    v = strtoul(s, &end, 10);
    if (errno || !end || *end || v > 0xffffffffUL) return -1;
    *out = (uint32_t)v;
    return 0;
}

static int hex_nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static int parse_hex(const char *s, unsigned char *out, size_t cap, size_t *len) {
    size_t n = strlen(s), i;
    if (n == 0 || (n & 1) || n / 2 > cap) return -1;
    for (i = 0; i < n / 2; i++) {
        int hi = hex_nibble(s[2*i]), lo = hex_nibble(s[2*i+1]);
        if (hi < 0 || lo < 0) return -1;
        out[i] = (unsigned char)((hi << 4) | lo);
    }
    *len = n / 2;
    return 0;
}

int main(int argc, char **argv) {
    uint32_t dev_idx, target_idx, protocol;
    double timeout_s;
    char *end = NULL;
    unsigned char tx[MAX_APDU], rx[MAX_RX];
    size_t tx_len = 0;
    struct sockaddr_nfc addr;
    struct timeval tv;
    struct timeval start, now;
    int fd, got, batch, i;
    long timeout_us;

    if (argc == 6 && strcmp(argv[5], "--session") == 0) {
        /* Interactive session mode: one AF_NFC activation, newline-delimited
           hex commands on stdin, one hex response per line on stdout.  Used
           by the production Type-2 reader so dynamically chosen READ frames
           stay on the same target activation. */
        if (parse_u32(argv[1], &dev_idx) || parse_u32(argv[2], &target_idx) ||
            parse_u32(argv[3], &protocol)) {
            fprintf(stderr, "invalid session arguments\n");
            return 64;
        }
        errno = 0;
        timeout_s = strtod(argv[4], &end);
        if (errno || !end || *end || !isfinite(timeout_s) || timeout_s <= 0.0 || timeout_s > 30.0) {
            fprintf(stderr, "invalid timeout\n");
            return 64;
        }
        timeout_us = (long)(timeout_s * 1000000.0);
        if (timeout_us < 50000) timeout_us = 50000;
        fd = socket(AF_NFC, SOCK_SEQPACKET, NFC_SOCKPROTO_RAW);
        if (fd < 0) {
            fprintf(stderr, "socket(AF_NFC) failed: %s\n", strerror(errno));
            return 1;
        }
        tv.tv_sec = timeout_us / 1000000;
        tv.tv_usec = timeout_us % 1000000;
        if (setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof(tv)) < 0) {
            perror("session send timeout");
            close(fd);
            return 1;
        }
        memset(&addr, 0, sizeof(addr));
        addr.sa_family = AF_NFC;
        addr.dev_idx = dev_idx;
        addr.target_idx = target_idx;
        addr.nfc_protocol = protocol;
        if (connect(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
            fprintf(stderr, "AF_NFC connect failed: %s\n", strerror(errno));
            close(fd);
            return 1;
        }
        for (;;) {
            char line[4096];
            if (!fgets(line, sizeof(line), stdin)) break;
            size_t l = strlen(line);
            while (l && (line[l-1] == '\n' || line[l-1] == '\r')) line[--l] = 0;
            if (!l) continue;
            if (parse_hex(line, tx, sizeof(tx), &tx_len)) {
                fprintf(stderr, "invalid session APDU\n");
                close(fd); return 64;
            }
            tv.tv_sec = timeout_us / 1000000;
            tv.tv_usec = timeout_us % 1000000;
            if (setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv)) < 0) {
                fprintf(stderr, "setsockopt failed: %s\n", strerror(errno));
                close(fd); return 1;
            }
            if (send(fd, tx, tx_len, 0) != (ssize_t)tx_len) {
                fprintf(stderr, "AF_NFC send failed: %s\n", strerror(errno));
                close(fd); return 1;
            }
            got = (int)recv(fd, rx, sizeof(rx), MSG_TRUNC);
            if (got < 1 || got > (int)sizeof(rx)) {
                fprintf(stderr, "AF_NFC session receive failed: %s\n", strerror(errno));
                close(fd); return 1;
            }
            for (int j = 0; j < got; j++) printf("%02x", (unsigned)rx[j]);
            if (putchar('\n') == EOF || fflush(stdout) == EOF) {
                close(fd); return 1;
            }
        }
        close(fd);
        return 0;
    }
    if (argc < 6 || argc > 13) {
        fprintf(stderr, "usage: %s DEV_IDX TARGET_IDX PROTOCOL TIMEOUT_S APDU_HEX [APDU_HEX ...]\n", argv[0]);
        return 64;
    }
    if (parse_u32(argv[1], &dev_idx) || parse_u32(argv[2], &target_idx) ||
        parse_u32(argv[3], &protocol) || parse_hex(argv[5], tx, sizeof(tx), &tx_len)) {
        fprintf(stderr, "invalid device/target/protocol/AID/APDU arguments\n");
        return 64;
    }
    batch = argc > 6;
    for (i = 5; i < argc; i++) {
        if (parse_hex(argv[i], tx, sizeof(tx), &tx_len)) {
            fprintf(stderr, "invalid APDU argument\n");
            return 64;
        }
    }
    errno = 0;
    timeout_s = strtod(argv[4], &end);
    if (errno || !end || *end || !isfinite(timeout_s) || timeout_s <= 0.0 || timeout_s > 30.0) {
        fprintf(stderr, "invalid timeout\n");
        return 64;
    }
    timeout_us = (long)(timeout_s * 1000000.0);
    if (timeout_us < 50000) timeout_us = 50000;
    tv.tv_sec = timeout_us / 1000000;
    tv.tv_usec = timeout_us % 1000000;

    fd = socket(AF_NFC, SOCK_SEQPACKET, NFC_SOCKPROTO_RAW);
    if (fd < 0) {
        fprintf(stderr, "socket(AF_NFC) failed: %s\n", strerror(errno));
        return 1;
    }
    if (setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv)) < 0 ||
        setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof(tv)) < 0) {
        fprintf(stderr, "setsockopt failed: %s\n", strerror(errno));
        close(fd);
        return 1;
    }
    memset(&addr, 0, sizeof(addr));
    addr.sa_family = AF_NFC;
    addr.dev_idx = dev_idx;
    addr.target_idx = target_idx;
    addr.nfc_protocol = protocol;
    if (connect(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        fprintf(stderr, "AF_NFC connect failed: %s\n", strerror(errno));
        close(fd);
        return 1;
    }
    if (fd >= FD_SETSIZE) { close(fd); return 1; }
    for (i = 5; i < argc; i++) {
    if (parse_hex(argv[i], tx, sizeof(tx), &tx_len)) { close(fd); return 64; }
    gettimeofday(&start, NULL);
    if (send(fd, tx, tx_len, 0) != (ssize_t)tx_len) {
        fprintf(stderr, "AF_NFC send failed: %s\n", strerror(errno));
        close(fd);
        return 1;
    }
    for (;;) {
        fd_set rfds;
        int ready;
        FD_ZERO(&rfds);
        FD_SET(fd, &rfds);
        gettimeofday(&now, NULL);
        tv.tv_sec = (start.tv_sec + timeout_us / 1000000) - now.tv_sec;
        tv.tv_usec = (start.tv_usec + timeout_us % 1000000) - now.tv_usec;
        if (tv.tv_usec < 0) { tv.tv_sec--; tv.tv_usec += 1000000; }
        if (tv.tv_sec < 0 || (tv.tv_sec == 0 && tv.tv_usec == 0)) {
            fprintf(stderr, "AF_NFC receive timeout\n");
            close(fd);
            return 1;
        }
        ready = select(fd + 1, &rfds, NULL, NULL, &tv);
        if (ready < 0 && errno == EINTR) continue;
        if (ready <= 0) {
            fprintf(stderr, "AF_NFC receive timeout\n");
            close(fd);
            return 1;
        }
        got = (int)recv(fd, rx, sizeof(rx), MSG_TRUNC);
        if (got < 0 && errno == EINTR) continue;
        if (got < 0) {
            fprintf(stderr, "AF_NFC recv failed: %s\n", strerror(errno));
            close(fd);
            return 1;
        }
        break;
    }
    if (got < 1 || got > (int)sizeof(rx)) {
        fprintf(stderr, "AF_NFC returned an empty or truncated datagram\n");
        close(fd);
        return 1;
    }
    /* Single command keeps binary output. Batch mode emits one hex datagram
       per line, and never advances after a non-9000 ISO-DEP status word. */
    if (batch) {
        int j;
        if (got < 3) {
            close(fd);
            return 1;
        }
        for (j = 0; j < got; j++) printf("%02x", (unsigned)rx[j]);
        if (putchar('\n') == EOF || fflush(stdout) == EOF) {
            close(fd); return 1;
        }
        /* A rejected command is a valid reply. Preserve SW1/SW2 for the
           caller and never send the next APDU after rejection. */
        if (rx[got-2] != 0x90 || rx[got-1] != 0x00) break;
    } else if (write(STDOUT_FILENO, rx, (size_t)got) != got) {
        fprintf(stderr, "write stdout failed\n");
        close(fd);
        return 1;
    }
    }
    close(fd);
    return 0;
}
