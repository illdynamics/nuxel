/* SPDX-License-Identifier: GPL-2.0-only
 * Offline Gatekeeper (GATEKE) client structural + fail-closed tests.
 * No TEE hardware is opened; no enroll/verify is issued; no PIN/token is
 * processed. Fixtures are compile-time/static only.
 */
#include <assert.h>
#include <stdint.h>
#include <string.h>

#include "gatekeeper/gatekeeper.h"

static void test_constants(void)
{
    /* GATEKE UUID tail: "GATEKE" in ASCII. */
    const uint8_t tail[8] = GK_TA_UUID_TAIL;
    /* UUID ...0000-474154454b45 -> clock_seq_node = 00 00 47 41 54 45 4b 45 */
    assert(tail[0] == 0x00);
    assert(tail[1] == 0x00);
    assert(tail[2] == 0x47); /* G */
    assert(tail[3] == 0x41); /* A */
    assert(tail[4] == 0x54); /* T */
    assert(tail[5] == 0x45); /* E */
    assert(tail[6] == 0x4b); /* K */
    assert(tail[7] == 0x45); /* E */

    /* Invoke command ids (TA_InvokeCommandEntryPoint cmd_id, w1). */
    assert(GK_INVOKE_ENROLL == 0u);
    assert(GK_INVOKE_VERIFY == 1u);

    /* GP TEEC param types (TA_InvokeCommandEntryPoint param_types, w2). These
     * are NOT a command magic; they are the 4-nibble TEEC parameter bitmask. */
    assert(GK_PARAM_TYPES_ENROLL == 0x5557u);
    assert(GK_PARAM_TYPES_VERIFY == 0x0557u);

    /* Command buffer sizes decoded from the GATEKE TA dispatch. */
    assert(GK_ENROLL_BUF_SIZE == 0x410u); /* 1040 */
    assert(GK_VERIFY_BUF_SIZE == 0x419u); /* 1049 */
    assert(GK_PWD_HANDLE_SIZE == 0x40u);  /* 64  */
    assert(GK_PWD_SIZE == 0x80u);         /* 128 */
    assert(GK_SIZED_BUFFER == 0x3au);     /* 58  */

    /* hw_auth_token_t is exactly 69 packed bytes. */
    assert(sizeof(hw_auth_token_t) == 69u);

    /* The gk_session struct must hold the four vendor shared buffers. */
    assert(sizeof(gk_session) >=
        sizeof(tg_context) + sizeof(tg_session) + 4 * sizeof(tg_shmem));
}

static void test_fail_closed(void)
{
    gk_session gs;
    memset(&gs, 0, sizeof(gs));

    /* No session opened -> BAD_STATE even with approval. */
    const uint8_t pw[] = { '1', '2', '3', '4' };
    uint32_t origin = 99;
    tg_result r = gk_verify(&gs, 0, 0, pw, sizeof(pw), NULL, 0, NULL, &origin, 1);
    assert(r == TG_ERROR_BAD_STATE);

    /* A faked session handle (non-NULL imp) with allow_live=0 -> ACCESS_DENIED. */
    gs.sess.imp = (void *)0x1;
    r = gk_verify(&gs, 0, 0, pw, sizeof(pw), NULL, 0, NULL, &origin, 0);
    assert(r == TG_ERROR_ACCESS_DENIED);

    /* No password -> BAD_PARAMETERS. */
    r = gk_verify(&gs, 0, 0, NULL, 0, NULL, 0, NULL, &origin, 1);
    assert(r == TG_ERROR_BAD_PARAMETERS);

    /* Enroll fails closed the same way (allow_live=0). */
    uint8_t eh[0x40] = {0}; uint32_t ehl = sizeof(eh);
    r = gk_enroll(&gs, 0, NULL, 0, NULL, 0, pw, sizeof(pw), eh, &ehl, &origin, 0);
    assert(r == TG_ERROR_ACCESS_DENIED);

    /* Verify with allow_live=1 but no shared buffers allocated -> BAD_STATE. */
    r = gk_verify(&gs, 0, 0, pw, sizeof(pw), &pw, sizeof(pw), NULL, &origin, 1);
    assert(r == TG_ERROR_BAD_STATE);
}

/* Negative-only: an unapproved request must not modify even a fully
 * populated synthetic session. Never call gk_open or use live TEE buffers. */
static void test_denied_operations_preserve_buffers(void)
{
    gk_session gs = {0};
    uint8_t cmd[32], handle[16], pwd[16];
    const uint8_t input[] = {0x11, 0x22};
    uint8_t cmd_before[sizeof(cmd)], handle_before[sizeof(handle)];
    uint8_t pwd_before[sizeof(pwd)];
    memset(cmd, 0x31, sizeof(cmd));
    memset(handle, 0x42, sizeof(handle));
    memset(pwd, 0x53, sizeof(pwd));
    memcpy(cmd_before, cmd, sizeof(cmd));
    memcpy(handle_before, handle, sizeof(handle));
    memcpy(pwd_before, pwd, sizeof(pwd));
    gs.sess.imp = (void *)0x1;
    gs.cmd.buffer = cmd;
    gs.cmd.size = sizeof(cmd);
    gs.pwd_handle.buffer = handle;
    gs.pwd_handle.size = sizeof(handle);
    gs.pwd.buffer = pwd;
    gs.pwd.size = sizeof(pwd);

    uint32_t origin = 99;
    assert(gk_verify(&gs, 0, 0, input, sizeof(input), handle,
                     sizeof(handle), NULL, &origin, 0) == TG_ERROR_ACCESS_DENIED);
    assert(origin == TG_ORIGIN_API);
    origin = 99;
    assert(gk_enroll(&gs, 0, handle, sizeof(handle), input, sizeof(input),
                     input, sizeof(input), NULL, NULL, &origin, 0) == TG_ERROR_ACCESS_DENIED);
    assert(origin == TG_ORIGIN_API);
    assert(memcmp(cmd, cmd_before, sizeof(cmd)) == 0);
    assert(memcmp(handle, handle_before, sizeof(handle)) == 0);
    assert(memcmp(pwd, pwd_before, sizeof(pwd)) == 0);
}

/* Response-parsing regression: the reply layout must match the
 * version-compatible vendor HAL gatekeeper.exynos9820.so byte-for-byte.
 * These synthetic buffers contain no real credential/token material. */
static void test_enroll_reply_layout(void)
{
    uint8_t cmd[0x410];
    uint8_t handle[0x40];
    uint32_t hlen = sizeof(handle);
    memset(cmd, 0, sizeof(cmd));

    /* success: status@+4 = 0, handle length@+8 = 58, payload@+16. */
    *(uint32_t *)(cmd + 4) = 0;
    *(uint32_t *)(cmd + 8) = 0x3a;              /* 58 */
    /* 58-byte synthetic handle payload (never real credential material). */
    uint8_t marker[0x3a];
    for (unsigned i = 0; i < sizeof(marker); ++i)
        marker[i] = (uint8_t)(i + 1);
    memcpy(cmd + 16, marker, 0x3a);
    memset(handle, 0, sizeof(handle));
    hlen = sizeof(handle);
    assert(gk_parse_enroll_reply(cmd, handle, &hlen) == TG_SUCCESS);
    assert(hlen == 0x3a);
    assert(memcmp(handle, marker, 0x3a) == 0);

    /* Non-zero status (ERROR_RETRY or failure) must be rejected, and must NOT
     * copy the payload. */
    memset(handle, 0x7e, sizeof(handle));
    hlen = sizeof(handle);
    *(uint32_t *)(cmd + 4) = 2;
    assert(gk_parse_enroll_reply(cmd, handle, &hlen) == TG_ERROR_GENERIC);
    assert(hlen == 0);

    /* Out-of-range handle length must be rejected. */
    *(uint32_t *)(cmd + 4) = 0;
    *(uint32_t *)(cmd + 8) = 0x1000;            /* 4096, > 64 cap */
    hlen = sizeof(handle);
    assert(gk_parse_enroll_reply(cmd, handle, &hlen) == TG_ERROR_GENERIC);
    assert(hlen == 0);

    /* Too-small caller buffer must yield SHORT_BUFFER without copying. */
    *(uint32_t *)(cmd + 8) = 0x3a;
    memset(handle, 0x7e, sizeof(handle));
    hlen = 0x20;                                /* 32 < 58 */
    assert(gk_parse_enroll_reply(cmd, handle, &hlen) == TG_ERROR_SHORT_BUFFER);
}

static void test_verify_reply_layout(void)
{
    uint8_t cmd[0x419];
    memset(cmd, 0, sizeof(cmd));

    /* success: status@+12 = 0, token length@+21 = 69, payload@+25. */
    *(uint32_t *)(cmd + 12) = 0;
    uint8_t token_bytes[69];
    memset(token_bytes, 0x5a, sizeof(token_bytes));
    memcpy(cmd + 25, token_bytes, sizeof(token_bytes));
    /* write the unaligned u32 length 69 at offset 21 */
    uint32_t len = 69;
    memcpy(cmd + 21, &len, 4);

    hw_auth_token_t tok;
    memset(&tok, 0, sizeof(tok));
    assert(gk_parse_verify_reply(cmd, &tok) == TG_SUCCESS);
    assert(memcmp(&tok, token_bytes, sizeof(tok)) == 0);

    /* Non-zero status must reject and zero the token. */
    memset(&tok, 0x7e, sizeof(tok));
    *(uint32_t *)(cmd + 12) = 2;
    assert(gk_parse_verify_reply(cmd, &tok) == TG_ERROR_GENERIC);

    /* Wrong token length must reject and zero the token. */
    *(uint32_t *)(cmd + 12) = 0;
    uint32_t bad_len = 68;
    memcpy(cmd + 21, &bad_len, 4);
    memset(&tok, 0x7e, sizeof(tok));
    assert(gk_parse_verify_reply(cmd, &tok) == TG_ERROR_GENERIC);
}

int main(void)
{
    test_constants();
    test_fail_closed();
    test_denied_operations_preserve_buffers();
    test_enroll_reply_layout();
    test_verify_reply_layout();
    return 0;
}
