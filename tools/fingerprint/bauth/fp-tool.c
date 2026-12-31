/* SPDX-License-Identifier: GPL-2.0-only
 * Nuxel fingerprint (BAuth) physical driver.
 *
 * Drives the Samsung-signed FINGERPRINT TA through the recovered tciMessage_t
 * control contract for physical enrollment, identification (match) and
 * cancellation. The 69-byte hw_auth_token_t required to authorize enrollment
 * is produced separately by the GATEKE credential tool (gk-tool --verify) and
 * passed in via a secured file (never argv/logs). All acquisition/template/
 * matching stay inside the TEE; this driver supplies control only.
 *
 * SECURITY:
 *  - The token is read from --token PATH (mode 0600), never argv/logs.
 *  - No biometric material is logged; only progress/status ordinal is emitted.
 *  - Enrollment is storage-affecting and requires --approve-live.
 *  - A match result is reported ONLY from the Secure-World reply
 *    (origin == TRUSTED_APP and TA status == 0); no synthetic success.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "bauth.h"
#include "sha256.h"

#define FP_MAX_PASSES 24
#define FP_DEFAULT_USER BAUTH_IDENTIFY_DEFAULT_USER_ID
#define FP_TOKEN_PATH "/var/lib/nuxel/security/gatekeeper-token.bin"
#define FP_STORE_PATH "com.nuxel.fp.test"
#define FP_ATTEST_KEY_PATH "/var/lib/nuxel/security/biometric-attest.key"
#define FP_ATTEST_VERSION "nuxel-fp-biometric-v1"

static void scrub(void *p, size_t n) {
    if (!p) return;
    volatile unsigned char *v = (volatile unsigned char *)p;
    while (n--) *v++ = 0;
}

static int read_file(const char *path, void *data, size_t cap, size_t *out_len) {
    int fd = open(path, O_RDONLY | O_NOFOLLOW);
    if (fd < 0) return -1;
    ssize_t n = read(fd, data, cap);
    close(fd);
    if (n <= 0) return -1;
    *out_len = (size_t)n;
    return 0;
}

static int read_all(const char *path, void *data, size_t cap, size_t *out_len)
{
    int fd = open(path, O_RDONLY | O_NOFOLLOW);
    if (fd < 0) return -1;
    size_t n = 0;
    ssize_t r;
    while (n < cap && (r = read(fd, (char *)data + n, cap - n)) > 0) n += (size_t)r;
    close(fd);
    if (r < 0 && n == 0) return -1;
    *out_len = n;
    return 0;
}

static int hex_encode(const uint8_t *in, size_t in_len, char *out, size_t out_cap)
{
    static const char *hex = "0123456789abcdef";
    if (out_cap < in_len * 2 + 1) return -1;
    for (size_t i = 0; i < in_len; i++) {
        out[i*2] = hex[in[i] >> 4];
        out[i*2+1] = hex[in[i] & 0xf];
    }
    out[in_len*2] = '\x00';
    return 0;
}

/* Build and write the biometric attestation ONLY when matched is true. The
 * message is version || 0 || nonce_hex || 0 || uid_decimal || 0 || "1". */
static int write_attestation(const char *nonce_hex, uint32_t uid,
                             const char *attest_out)
{
    uint8_t key[32];
    size_t key_len = 0;
    if (read_all(FP_ATTEST_KEY_PATH, key, sizeof(key), &key_len) != 0 ||
        key_len < 32) {
        return -1;
    }
    char uid_str[32];
    snprintf(uid_str, sizeof(uid_str), "%u", uid);
    const char *ver = FP_ATTEST_VERSION;
    size_t vlen = strlen(ver), nlen = strlen(nonce_hex), ulen = strlen(uid_str);
    size_t mlen = vlen + 1 + nlen + 1 + ulen + 1 + 1;
    uint8_t *msg = malloc(mlen);
    if (!msg) return -1;
    size_t off = 0;
    memcpy(msg + off, ver, vlen); off += vlen; msg[off++] = 0;
    memcpy(msg + off, nonce_hex, nlen); off += nlen; msg[off++] = 0;
    memcpy(msg + off, uid_str, ulen); off += ulen; msg[off++] = 0;
    msg[off++] = '1';
    uint8_t mac[32];
    nuxel_hmac_sha256(key, key_len, msg, mlen, mac);
    char hex[65];
    hex_encode(mac, 32, hex, sizeof(hex));
    int fd = open(attest_out, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW, 0600);
    int rc = -1;
    if (fd >= 0) {
        ssize_t w = write(fd, hex, 64);
        if (w == 64) rc = 0;
        close(fd);
    }
    /* scrub */
    volatile uint8_t *m = msg; for (size_t i = 0; i < mlen; i++) m[i] = 0;
    volatile uint8_t *k = key; for (size_t i = 0; i < sizeof(key); i++) k[i] = 0;
    volatile uint8_t *mm = mac; for (size_t i = 0; i < sizeof(mac); i++) mm[i] = 0;
    free(msg);
    return rc;
}

static int run_status(void) {
    bauth_session bs;
    uint32_t origin = 0;
    tg_result r = bauth_open(&bs, &origin);
    printf("bauth_open result=0x%08x origin=%u\n", r, origin);
    if (r != TG_SUCCESS) return 1;
    bauth_result res = {0};
    uint32_t out_len = 0;
    r = bauth_prepare_op(&bs, BAUTH_OP_CODE_FIRST_CALL, &origin);
    printf("bauth_prepare result=0x%08x origin=%u\n", r, origin);
    (void)res; (void)out_len;
    bauth_close(&bs);
    return r == TG_SUCCESS ? 0 : 2;
}

/* Non-storage pre-enroll: ask the FINGERPRINT TA for the 64-bit challenge the
 * Gatekeeper hw_auth_token_t must bind to. Mirrors the framework preEnroll()
 * call sequence: Prepare (op 1) then Control_OP(43). Prints only the numeric
 * challenge (a random nonce, not a credential). Never writes storage. */
static int run_pre_enroll(void) {
    bauth_session bs;
    uint32_t origin = 0;
    tg_result r = bauth_open(&bs, &origin);
    printf("bauth_open result=0x%08x origin=%u\n", r, origin);
    if (r != TG_SUCCESS) return 1;
    r = bauth_prepare_op(&bs, BAUTH_OP_CODE_FIRST_CALL, &origin);
    printf("bauth_prepare result=0x%08x origin=%u\n", r, origin);
    if (r != TG_SUCCESS) { bauth_close(&bs); return 2; }

    uint8_t out[64];
    uint32_t out_len = sizeof(out);
    bauth_result res = {0};
    r = bauth_control_op(&bs, BAUTH_CONTROL_OP_PRE_ENROLL, out, &out_len, &res, &origin);
    printf("bauth_pre_enroll result=0x%08x origin=%u status2=0x%08x out_len=%u\n",
           r, origin, res.status2, out_len);
    if (r == TG_SUCCESS && out_len >= 8) {
        uint64_t raw = 0;
        memcpy(&raw, out, 8);
        /* The vendor wrapper bswaps the raw word before returning it. */
        uint64_t swapped = __builtin_bswap64(raw);
        printf("pre_enroll_challenge_raw=%016llx swapped=%016llx\n",
               (unsigned long long)raw, (unsigned long long)swapped);
    }
    bauth_close(&bs);
    return r == TG_SUCCESS ? 0 : 3;
}

/* Cancel an in-flight enrollment/identification, mirroring the framework
 * cancel(): Prepare (op 1) then BAuth_Cancel (command 10). Non-storage:
 * it only tells the FINGERPRINT TA to stop the current acquisition. */
static int run_cancel(void) {
    bauth_session bs;
    uint32_t origin = 0;
    tg_result r = bauth_open(&bs, &origin);
    printf("bauth_open result=0x%08x origin=%u\n", r, origin);
    if (r != TG_SUCCESS) return 1;
    r = bauth_prepare_op(&bs, BAUTH_OP_CODE_FIRST_CALL, &origin);
    printf("bauth_prepare result=0x%08x origin=%u\n", r, origin);
    r = bauth_cancel(&bs, &origin);
    printf("bauth_cancel result=0x%08x origin=%u\n", r, origin);
    bauth_close(&bs);
    return r == TG_SUCCESS ? 0 : 2;
}

static int run_enroll(const char *token_path, uint32_t user_id)
{
    hw_auth_token_t token;
    size_t tlen = 0;
    if (read_file(token_path, &token, sizeof(token), &tlen) != 0 ||
        tlen != sizeof(token) || !bauth_token_is_valid(&token)) {
        fprintf(stderr, "invalid/missing token at %s\n", token_path);
        return 2;
    }

    bauth_session bs;
    uint32_t origin = 0;
    tg_result r = bauth_open(&bs, &origin);
    printf("bauth_open result=0x%08x origin=%u\n", r, origin);
    if (r != TG_SUCCESS) { scrub(&token, sizeof(token)); return 3; }

    r = bauth_prepare_op(&bs, BAUTH_OP_CODE_FIRST_CALL, &origin);
    printf("bauth_prepare result=0x%08x origin=%u\n", r, origin);
    if (r != TG_SUCCESS) { bauth_close(&bs); scrub(&token, sizeof(token)); return 4; }

    bauth_result res = {0};
    r = bauth_enroll_init(&bs, &token, user_id, FP_STORE_PATH, &res, &origin);
    printf("bauth_enroll_init result=0x%08x origin=%u status2=0x%08x\n",
        r, origin, res.status2);
    fflush(stdout);
    scrub(&token, sizeof(token));
    if (r != TG_SUCCESS) { bauth_close(&bs); return 5; }

    /* Acquisition loop: Enroll_Do until the TA signals completion (status2==0
     * on Final). This is the physical touch ceremony.  Emit one machine-readable
     * line per TA round-trip so the bridge/UI reflects genuine Secure-World
     * replies only.  The progress percentage, where present, is passed through
     * from the TA's reply words; it is never synthesised here. */
    int final_ok = 0;
    uint8_t out[256]; uint32_t out_len = sizeof(out);
    for (int pass = 0; pass < FP_MAX_PASSES; pass++) {
        printf("ENROLL_TOUCH pass=%d\n", pass + 1);
        fflush(stdout);
        out_len = sizeof(out);
        r = bauth_enroll_do(&bs, NULL, 0, out, &out_len, &res, &origin);
        printf("bauth_enroll_do result=0x%08x origin=%u status2=0x%08x out1=%u out2=%u data_len=%u\n",
            r, origin, res.status2, res.out1, res.out2, res.data_len);
        fflush(stdout);
        if (r == TG_SUCCESS && res.status2 == 0) {
            out_len = sizeof(out);
            r = bauth_enroll_final(&bs, out, &out_len, &res, &origin);
            printf("bauth_enroll_final result=0x%08x origin=%u status2=0x%08x out1=%u out2=%u data_len=%u\n",
                r, origin, res.status2, res.out1, res.out2, res.data_len);
            fflush(stdout);
            if (r == TG_SUCCESS && res.status2 == 0) { final_ok = 1; break; }
        } else if (r != TG_SUCCESS && res.status2 == 0) {
            break;
        }
    }
    bauth_close(&bs);
    scrub(out, sizeof(out));
    printf("%s\n", final_ok ? "ENROLL_SUCCESS" : "ENROLL_FAILED");
    fflush(stdout);
    return final_ok ? 0 : 6;
}

static int run_identify(uint32_t user_id, const char *token_path,
                          const char *nonce_hex, const char *attest_out)
{
    hw_auth_token_t token;
    size_t tlen = 0;
    if (read_file(token_path, &token, sizeof(token), &tlen) != 0 ||
        tlen != sizeof(token) || !bauth_token_is_valid(&token)) {
        fprintf(stderr, "invalid/missing identify token at %s\n", token_path);
        return 2;
    }
    bauth_session bs;
    uint32_t origin = 0;
    tg_result r = bauth_open(&bs, &origin);
    printf("bauth_open result=0x%08x origin=%u\n", r, origin);
    if (r != TG_SUCCESS) { scrub(&token, sizeof(token)); return 3; }

    bauth_result res = {0};
    uint32_t out_len = 0;
    /* Vendor BAuth_Identify_Init @ 0x4ff0 consumes the 69-byte token as the
     * challenge argument and carries the user/result words in the x3/x7
     * blocks.  Non-zero user length and result word reproduce the observed
     * vendor call site; no kernel boot data is collected here. */
    bauth_identify_args idargs = {0};
    idargs.user_len = 1u;
    idargs.set_id = NULL;
    idargs.set_id_len = 0u;
    idargs.result_word = 1u;
    idargs.user_word = user_id;
    r = bauth_identify_init(&bs, &token, (uint32_t)sizeof(token), &idargs,
                           &res, &origin);
    scrub(&token, sizeof(token));
    printf("bauth_identify_init result=0x%08x origin=%u status2=0x%08x out1=0x%08x out2=0x%08x\n",
        r, origin, res.status2, res.out1, res.out2);
    if (r != TG_SUCCESS || res.status2 != 0 || origin != TG_ORIGIN_TRUSTED_APP) {
        if (res.status2 != 0)
            printf("IDENTIFY_REFUSED reason=status2_0x%08x\n", res.status2);
        bauth_close(&bs);
        return 4;
    }

    uint8_t out[256];
    out_len = sizeof(out);
    int matched = 0;
    for (int pass = 0; pass < FP_MAX_PASSES; pass++) {
        printf("TOUCH pass=%d\n", pass + 1);
        fflush(stdout);
        out_len = sizeof(out);
        memset(&res, 0, sizeof(res));
        r = bauth_identify_do(&bs, NULL, 0, out, &out_len, &res, &origin);
        printf("bauth_identify_do result=0x%08x origin=%u status2=0x%08x\n",
            r, origin, res.status2);
        fflush(stdout);
        /* Stop on a refusal or hard TA error. 0x34 is "no finger/no match"
         * and remains negative; only status2=0 is eligible for Final. */
        if (r != TG_SUCCESS || origin != TG_ORIGIN_TRUSTED_APP ||
            res.status2 == 0x33u || res.status2 == 0x2au)
            break;
        if (res.status2 == 0) {
            out_len = sizeof(out);
            memset(&res, 0, sizeof(res));
            r = bauth_identify_final(&bs, out, &out_len, &res, &origin);
            printf("bauth_identify_final result=0x%08x origin=%u status2=0x%08x\n",
                r, origin, res.status2);
            fflush(stdout);
            if (r == TG_SUCCESS && res.status2 == 0 && origin == TG_ORIGIN_TRUSTED_APP) {
                matched = 1;
                break;
            }
        }
    }
    bauth_close(&bs);
    scrub(out, sizeof(out));
    if (matched) {
        if (nonce_hex && attest_out) {
            if (write_attestation(nonce_hex, user_id, attest_out) != 0) {
                /* A match without a verifiable attestation is not
                 * authoritative: report failure rather than a bare success. */
                printf("MATCH_FAILED\n");
                return 7;
            }
        }
        printf("MATCH_SUCCESS\n");
        return 0;
    }
    printf("MATCH_FAILED\n");
    return 6;
}

static void usage(const char *a0) {
    fprintf(stderr,
        "usage:\n"
        "  %s --status\n"
        "  %s --pre-enroll\n"
        "  %s --cancel\n"
        "  %s --enroll --token PATH [--uid N] --approve-live\n"
        "  %s --identify --token PATH [--uid N] [--challenge HEX --attest-out PATH]\n",
        a0, a0, a0, a0, a0);
}

int main(int argc, char **argv) {
    /* The bridge streams the machine-readable progress lines from a pipe.
       A pipe makes stdio fully buffered by default, so without line
       buffering the UI would see NO enrollment progress until the whole
       ceremony exited.  Flush every line as it is produced. */
    setvbuf(stdout, NULL, _IOLBF, 0);
    uint32_t uid = FP_DEFAULT_USER;
    const char *token_path = FP_TOKEN_PATH;
    const char *challenge = NULL;
    const char *attest_out = NULL;
    int mode = 0, approve = 0;

    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--status")) mode = 1;
        else if (!strcmp(argv[i], "--enroll")) mode = 2;
        else if (!strcmp(argv[i], "--identify")) mode = 3;
        else if (!strcmp(argv[i], "--pre-enroll")) mode = 4;
        else if (!strcmp(argv[i], "--cancel")) mode = 5;
        else if (!strcmp(argv[i], "--approve-live")) approve = 1;
        else if (!strcmp(argv[i], "--uid") && i + 1 < argc) uid = (uint32_t)strtoul(argv[++i], NULL, 0);
        else if (!strcmp(argv[i], "--token") && i + 1 < argc) token_path = argv[++i];
        else if (!strcmp(argv[i], "--challenge") && i + 1 < argc) challenge = argv[++i];
        else if (!strcmp(argv[i], "--attest-out") && i + 1 < argc) attest_out = argv[++i];
        else { usage(argv[0]); return 64; }
    }

    if (mode == 1) return run_status();
    if (mode == 4) return run_pre_enroll();
    if (mode == 5) return run_cancel();
    if (mode == 2) {
        if (!approve) { fprintf(stderr, "refused: enroll requires --approve-live\n"); return 77; }
        return run_enroll(token_path, uid);
    }
    if (mode == 3) {
        if (!approve) { fprintf(stderr, "refused: identify requires --approve-live\n"); return 77; }
        /* A challenge without an attestation destination (or vice versa) is a
         * misconfiguration: refuse rather than emit an unattested match. */
        if ((challenge == NULL) != (attest_out == NULL)) {
            fprintf(stderr, "refused: --challenge and --attest-out must be used together\n");
            return 64;
        }
        return run_identify(uid, token_path, challenge, attest_out);
    }
    usage(argv[0]);
    return 64;
}
