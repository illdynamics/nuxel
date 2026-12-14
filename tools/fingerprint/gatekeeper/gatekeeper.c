/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include "gatekeeper.h"

#include <string.h>

static void gk_uuid(tg_uuid *u)
{
    memset(u, 0, sizeof(*u));
    const uint8_t tail[8] = GK_TA_UUID_TAIL;
    memcpy(u->clock_seq_node, tail, 8);
}

tg_result gk_open(gk_session *gs, uint32_t *origin)
{
    if (origin) *origin = TG_ORIGIN_API;
    if (!gs)
        return TG_ERROR_BAD_PARAMETERS;
    memset(gs, 0, sizeof(*gs));

    tg_result r = tg_initialize_context("TEE Samsung", &gs->ctx);
    if (r != TG_SUCCESS)
        return r;

    tg_uuid dst;
    gk_uuid(&dst);
    r = tg_open_session(&gs->ctx, &gs->sess, &dst, TG_LOGIN_PUBLIC, NULL, NULL, origin);
    if (r != TG_SUCCESS) {
        tg_finalize_context(&gs->ctx);
        memset(gs, 0, sizeof(*gs));
        return r;
    }
    return TG_SUCCESS;
}

void gk_close(gk_session *gs)
{
    if (!gs)
        return;
    tg_close_session(&gs->sess);
    tg_finalize_context(&gs->ctx);
    memset(gs, 0, sizeof(*gs));
}

/* Shared gating helper: enroll/verify are storage-affecting and may only be
 * issued after explicit owner approval. Without that approval every call fails
 * closed before allocating memory or touching the TEE. */
static tg_result gk_gate(const gk_session *gs, const void *password,
    uint32_t password_len, int allow_live)
{
    if (!gs || !gs->sess.imp)
        return TG_ERROR_BAD_STATE;
    if (!password || !password_len)
        return TG_ERROR_BAD_PARAMETERS;
    /* Structural guard only; the actual HMAC is produced by Secure World. */
    if (!allow_live)
        return TG_ERROR_ACCESS_DENIED;
    return TG_SUCCESS;
}

tg_result gk_enroll(gk_session *gs, uint32_t uid,
    const void *password, uint32_t password_len,
    const void *password_handle, uint32_t password_handle_len,
    hw_auth_token_t *token, uint32_t *origin, int allow_live)
{
    if (origin) *origin = TG_ORIGIN_API;
    (void)uid;
    (void)password_handle;
    (void)password_handle_len;
    (void)token;
    tg_result r = gk_gate(gs, password, password_len, allow_live);
    if (r != TG_SUCCESS)
        return r;

    /* The live enroll/verify command framing (GK_CMD_BUF_SIZE=0x410 shared
     * memory + the 0x5557/0x557 opcode) is characterized in
     * evidence/pwn-finger-breakthrough/20261214-gateke-command-abi.md and
     * 20261214-gatekeeper-vendor-hal.md. It is intentionally NOT issued here
     * until the owner approval gate is satisfied. */
    return TG_ERROR_NOT_SUPPORTED;
}

tg_result gk_verify(gk_session *gs, uint32_t uid,
    const void *password, uint32_t password_len,
    const void *password_handle, uint32_t password_handle_len,
    hw_auth_token_t *token, uint32_t *origin, int allow_live)
{
    if (origin) *origin = TG_ORIGIN_API;
    (void)uid;
    (void)password_handle;
    (void)password_handle_len;
    (void)token;
    tg_result r = gk_gate(gs, password, password_len, allow_live);
    if (r != TG_SUCCESS)
        return r;

    /* See gk_enroll: live framing exists but is gated on owner approval. */
    return TG_ERROR_NOT_SUPPORTED;
}
