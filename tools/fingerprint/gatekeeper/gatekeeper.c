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
    if (!gs->cmd.buffer || !gs->pwd.buffer)
        return TG_ERROR_BAD_STATE;
    return TG_SUCCESS;
}

/* Marshal the AOSP command header into the cmd shared buffer. The uid and the
 * 0x00000400FFFFFFFF "no existing handle" header are decoded from
 * gk_enroll_handler; the SizedBuffer payloads are carried in the separate
 * pwd_handle / pwd shared buffers and referenced from the command buffer by
 * the dedicated param slots. The full SizedBuffer serialization is still
 * being traced (see evidence 20261214-gatekeeper-wire-format-precise.md); it
 * is deliberately NOT guessed, so the live invoke below remains gated on a
 * completed serialization. */
static tg_result gk_marshal_enroll_cmd(gk_session *gs, uint32_t uid)
{
    uint8_t *c = gs->cmd.buffer;
    memset(c, 0, gs->cmd.size);
    *(uint32_t *)(c + 0) = uid;                 /* user id */
    /* cmd[4..12] = 0x00000400FFFFFFFF little-endian (rodata @0xb28). */
    c[4] = 0xff; c[5] = 0xff; c[6] = 0xff; c[7] = 0xff;
    c[8] = 0x00; c[9] = 0x04; c[10] = 0x00; c[11] = 0x00;
    return TG_SUCCESS;
}

tg_result gk_enroll(gk_session *gs, uint32_t uid,
    const void *password, uint32_t password_len,
    const void *password_handle, uint32_t password_handle_len,
    hw_auth_token_t *token, uint32_t *origin, int allow_live)
{
    if (origin) *origin = TG_ORIGIN_API;
    (void)token;
    tg_result r = gk_gate(gs, password, password_len, allow_live);
    if (r != TG_SUCCESS)
        return r;
    if (password_handle && password_handle_len > GK_PWD_HANDLE_SIZE)
        return TG_ERROR_BAD_PARAMETERS;

    gk_marshal_enroll_cmd(gs, uid);

    /* The enroll invoke (cmd_id=0, paramTypes=0x5557) is characterized but the
     * byte-exact SizedBuffer request serialization is still unqualified; do
     * not issue a guessed privileged/storage-affecting command. */
    return TG_ERROR_NOT_SUPPORTED;
}

tg_result gk_verify(gk_session *gs, uint32_t uid, uint64_t challenge,
    const void *password, uint32_t password_len,
    const void *password_handle, uint32_t password_handle_len,
    hw_auth_token_t *token, uint32_t *origin, int allow_live)
{
    if (origin) *origin = TG_ORIGIN_API;
    (void)uid;
    (void)challenge;
    (void)token;
    tg_result r = gk_gate(gs, password, password_len, allow_live);
    if (r != TG_SUCCESS)
        return r;
    if (!password_handle || !password_handle_len ||
        password_handle_len > GK_PWD_HANDLE_SIZE)
        return TG_ERROR_BAD_PARAMETERS;

    /* Verify invoke (cmd_id=1, paramTypes=0x557) is characterized but the
     * byte-exact SizedBuffer serialization + challenge binding is still
     * unqualified; do not issue a guessed privileged command. */
    return TG_ERROR_NOT_SUPPORTED;
}
