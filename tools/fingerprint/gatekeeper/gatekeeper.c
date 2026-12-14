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

/* Allocate + register + grant one shared-memory buffer; roll back on failure. */
static tg_result gk_alloc_buf(tg_context *ctx, tg_shmem *sh, size_t size)
{
    memset(sh, 0, sizeof(*sh));
    sh->size = size;
    sh->flags = 0x1 | 0x2; /* TEEC_MEM_INPUT | TEEC_MEM_OUTPUT */
    tg_result r = tg_allocate_shared_memory(ctx, sh);
    if (r != TG_SUCCESS)
        return r;
    r = tg_grant_shared_memory_rights(ctx, sh);
    if (r != TG_SUCCESS) {
        tg_release_shared_memory(sh);
        return r;
    }
    return TG_SUCCESS;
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

    /* The vendor HAL allocates three shared buffers (cmd 1080, pwd_handle 64,
     * pwd 128). Allocate them here so enroll/verify can marshal; any failure
     * tears the session down cleanly. */
    if ((r = gk_alloc_buf(&gs->ctx, &gs->cmd, 0x438u)) != TG_SUCCESS ||
        (r = gk_alloc_buf(&gs->ctx, &gs->pwd_handle, GK_PWD_HANDLE_SIZE)) != TG_SUCCESS ||
        (r = gk_alloc_buf(&gs->ctx, &gs->pwd, GK_PWD_SIZE)) != TG_SUCCESS) {
        gk_close(gs);
        return r;
    }
    return TG_SUCCESS;
}

void gk_close(gk_session *gs)
{
    if (!gs)
        return;
    if (gs->pwd.buffer) {
        /* The password buffer is confidential: scrub before release. */
        memset(gs->pwd.buffer, 0, gs->pwd.size);
    }
    tg_release_shared_memory(&gs->pwd);
    tg_release_shared_memory(&gs->pwd_handle);
    tg_release_shared_memory(&gs->cmd);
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
    /* Approval gate first: without explicit owner approval every call fails
     * closed before any state inspection or buffer allocation. */
    if (!allow_live)
        return TG_ERROR_ACCESS_DENIED;
    if (!password || !password_len)
        return TG_ERROR_BAD_PARAMETERS;
    if (password_len > GK_PWD_SIZE)
        return TG_ERROR_BAD_PARAMETERS;
    if (!gs || !gs->sess.imp)
        return TG_ERROR_BAD_STATE;
    if (!gs->cmd.buffer || !gs->pwd.buffer || !gs->pwd_handle.buffer)
        return TG_ERROR_BAD_STATE;
    return TG_SUCCESS;
}

/* Marshal the VERIFY command header (1049 B, cmd_id=1, paramTypes=0x0557):
 *   cmd[ 0.. 8] = challenge (u64 LE)
 *   cmd[ 8..12] = uid
 *   cmd[12..16] = 0xffffffff
 *   cmd[16..20] = (5 zero bytes, untouched)
 *   cmd[21..25] = 0x00000400   (`stur w9,[x28,#21]`, w9=0x400)
 * Recovered byte-exactly from gk_verify_handler (gatekeeper.exynos9820.so
 * .gnu_debugdata) against the GATEKE TA dispatcher's 0x419 size check. */
static void gk_marshal_verify_cmd(gk_session *gs, uint32_t uid, uint64_t challenge)
{
    uint8_t *c = gs->cmd.buffer;
    memset(c, 0, gs->cmd.size);
    *(uint64_t *)(c + 0) = challenge;
    *(uint32_t *)(c + 8) = uid;
    *(uint32_t *)(c + 12) = 0xffffffffu;
    *(uint32_t *)(c + 21) = 0x00000400u;
}

/* Copy a SizedBuffer payload into the pwd shared buffer (confidential). */
static tg_result gk_copy_pwd(gk_session *gs, const void *password,
    uint32_t password_len)
{
    memset(gs->pwd.buffer, 0, gs->pwd.size);
    if (!password || !password_len)
        return TG_SUCCESS;
    if (password_len > gs->pwd.size)
        return TG_ERROR_BAD_PARAMETERS;
    memcpy(gs->pwd.buffer, password, password_len);
    return TG_SUCCESS;
}

/* Copy the enrolled password handle into its shared buffer. */
static tg_result gk_copy_handle(gk_session *gs, const void *handle,
    uint32_t handle_len)
{
    memset(gs->pwd_handle.buffer, 0, gs->pwd_handle.size);
    if (!handle || !handle_len)
        return TG_SUCCESS;
    if (handle_len > gs->pwd_handle.size)
        return TG_ERROR_BAD_PARAMETERS;
    memcpy(gs->pwd_handle.buffer, handle, handle_len);
    return TG_SUCCESS;
}

tg_result gk_enroll(gk_session *gs, uint32_t uid,
    const void *password, uint32_t password_len,
    const void *password_handle, uint32_t password_handle_len,
    hw_auth_token_t *token, uint32_t *origin, int allow_live)
{
    if (origin) *origin = TG_ORIGIN_API;
    (void)token; /* enroll returns an enrolled handle, not a token */

    /* The approval gate + input validation applies, but the full AOSP
     * enroll wire format carries THREE SizedBuffers (current password handle,
     * current password, desired password). The two-buffer gk_session
     * (pwd_handle + pwd) cannot represent the third; the exact serialization
     * recovered this session is documented, NOT issued with a guessed
     * permutation. A first-enrollment path needs a 3-buffer session variant,
     * which is deliberately deferred rather than inferred. */
    tg_result r = gk_gate(gs, password, password_len, allow_live);
    if (r != TG_SUCCESS)
        return r;
    (void)uid;
    (void)password_handle;
    (void)password_handle_len;
    return TG_ERROR_NOT_SUPPORTED;
}

tg_result gk_verify(gk_session *gs, uint32_t uid, uint64_t challenge,
    const void *password, uint32_t password_len,
    const void *password_handle, uint32_t password_handle_len,
    hw_auth_token_t *token, uint32_t *origin, int allow_live)
{
    if (origin) *origin = TG_ORIGIN_API;
    tg_result r = gk_gate(gs, password, password_len, allow_live);
    if (r != TG_SUCCESS)
        return r;
    if (!password_handle || !password_handle_len)
        return TG_ERROR_BAD_PARAMETERS;
    if (password_handle_len > GK_PWD_HANDLE_SIZE)
        return TG_ERROR_BAD_PARAMETERS;

    gk_marshal_verify_cmd(gs, uid, challenge);
    r = gk_copy_handle(gs, password_handle, password_handle_len);
    if (r != TG_SUCCESS)
        return r;
    r = gk_copy_pwd(gs, password, password_len);
    if (r != TG_SUCCESS)
        return r;

    /* WG = TEMP_INOUT, TEMP_INPUT, TEMP_INPUT, NONE = 0x0557.
     * params[0] = cmd (TEMP_INOUT, 1049), params[1] = pwd_handle (TEMP_INPUT),
     * params[2] = pwd (TEMP_INPUT). */
    tg_operation op;
    memset(&op, 0, sizeof(op));
    op.param_types = GK_PARAM_TYPES_VERIFY;
    op.params[0].regmemref.parent = &gs->cmd;
    op.params[0].regmemref.offset = 0;
    op.params[0].regmemref.size = GK_VERIFY_BUF_SIZE;
    op.params[1].regmemref.parent = &gs->pwd_handle;
    op.params[1].regmemref.offset = 0;
    op.params[1].regmemref.size = gs->pwd_handle.size;
    op.params[2].regmemref.parent = &gs->pwd;
    op.params[2].regmemref.offset = 0;
    op.params[2].regmemref.size = gs->pwd.size;

    r = tg_invoke_command(&gs->sess, GK_INVOKE_VERIFY, &op, origin);

    /* On success the TA writes the 69-byte hw_auth_token_t into the cmd
     * buffer at offset 0x19 (25) with its length (0x45=69) at cmd[0x15=21]
     * and the "request re-enroll" flag byte at cmd[0x14=20]; cmd[0x0c=12]
     * carries the status word. Recovered byte-exactly from gk_verify_handler
     * (gatekeeper.exynos9820.so): `ldur w0,[x28,#21]` (len), `ldrb
     * w8,[x28,#20]` (flag), copy from `x28,#0x19`. Copy the token WITHOUT
     * logging or persisting it. */
    if (r == TG_SUCCESS && token) {
        uint32_t token_len = *(uint32_t *)((uint8_t *)gs->cmd.buffer + 21);
        if (token_len == sizeof(*token))
            memcpy(token, (uint8_t *)gs->cmd.buffer + 25, sizeof(*token));
        else
            memset(token, 0, sizeof(*token));
    }
    /* Scrub the confidential password buffer after the invoke. */
    memset(gs->pwd.buffer, 0, gs->pwd.size);
    return r;
}
