/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include "gatekeeper.h"

#include <string.h>
#include <stdio.h>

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
        (r = gk_alloc_buf(&gs->ctx, &gs->pwd, GK_PWD_SIZE)) != TG_SUCCESS ||
        (r = gk_alloc_buf(&gs->ctx, &gs->pwd_new, GK_PWD_SIZE)) != TG_SUCCESS) {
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
        /* The password buffers are confidential: scrub before release. */
        memset(gs->pwd.buffer, 0, gs->pwd.size);
    }
    if (gs->pwd_new.buffer) {
        memset(gs->pwd_new.buffer, 0, gs->pwd_new.size);
    }
    tg_release_shared_memory(&gs->pwd_new);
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
    if (!gs->cmd.buffer || !gs->pwd.buffer || !gs->pwd_handle.buffer ||
        !gs->pwd_new.buffer)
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
    memcpy(c + 0, &challenge, sizeof(challenge));
    memcpy(c + 8, &uid, sizeof(uid));
    uint32_t none = 0xffffffffu;
    memcpy(c + 12, &none, sizeof(none));
    uint32_t len = 0x00000400u;
    memcpy(c + 21, &len, sizeof(len));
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

/* Marshal the ENROLL command buffer (1040 B, cmd_id=0, paramTypes=0x5557):
 *   cmd[ 0.. 4] = uid            (uint32 LE)
 *   cmd[ 4.. 8] = 0xffffffff     (no-existing-handle sentinel)
 *   cmd[ 8..12] = 0x00000400
 *   cmd[12..1040] = zeroed
 * Recovered byte-exactly from gk_enroll_handler (gatekeeper.exynos9820.so):
 * `str w24,[sp,#32]` (uid), `stur d0,[sp,#36]` ({0xffffffff,0x400}),
 * `memset(cmd+12, 0, 1028)`, paramTypes 0x5557, params[0] size 0x410. */
static void gk_marshal_enroll_cmd(gk_session *gs, uint32_t uid)
{
    uint8_t *c = gs->cmd.buffer;
    memset(c, 0, gs->cmd.size);
    uint32_t sentinel = 0xffffffffu;
    uint32_t len = 0x00000400u;
    memcpy(c + 0, &uid, sizeof(uid));
    memcpy(c + 4, &sentinel, sizeof(sentinel));
    memcpy(c + 8, &len, sizeof(len));
}

/* Copy a SizedBuffer payload into a destination shared buffer. Confidential
 * for password input; zero the remainder. Returns success even for an empty
 * source (an empty current handle/password is legitimate on first enroll). */
static tg_result gk_copy_sized(tg_shmem *dst, const void *src, uint32_t src_len)
{
    if (!dst || !dst->buffer)
        return TG_ERROR_BAD_STATE;
    memset(dst->buffer, 0, dst->size);
    if (!src_len)
        return TG_SUCCESS;
    if (!src || src_len > dst->size)
        return TG_ERROR_BAD_PARAMETERS;
    memcpy(dst->buffer, src, src_len);
    return TG_SUCCESS;
}

tg_result gk_parse_enroll_reply(const void *cmd, void *out_handle,
    uint32_t *out_handle_len)
{
    if (!cmd)
        return TG_ERROR_BAD_PARAMETERS;
    if (out_handle && !out_handle_len)
        return TG_ERROR_BAD_PARAMETERS;
    const uint8_t *c = cmd;
    uint32_t status = 0;
    memcpy(&status, c + 4, sizeof(status));
    if (status != 0) {
        if (out_handle_len)
            *out_handle_len = 0;
        return TG_ERROR_GENERIC;
    }
    uint32_t hl = 0;
    memcpy(&hl, c + 8, sizeof(hl));
    if (hl < GK_SIZED_BUFFER || hl > GK_PWD_HANDLE_SIZE) {
        if (out_handle_len)
            *out_handle_len = 0;
        return TG_ERROR_GENERIC;
    }
    if (!out_handle)
        return TG_SUCCESS;
    uint32_t capacity = *out_handle_len;
    if (capacity < hl) {
        *out_handle_len = 0;
        return TG_ERROR_SHORT_BUFFER;
    }
    memcpy(out_handle, c + 0x10, hl);
    *out_handle_len = hl;
    return TG_SUCCESS;
}

tg_result gk_parse_verify_reply(const void *cmd, hw_auth_token_t *token)
{
    if (!cmd)
        return TG_ERROR_BAD_PARAMETERS;
    const uint8_t *c = cmd;
    uint32_t status = 0;
    memcpy(&status, c + 12, sizeof(status));
    if (status != 0)
        return TG_ERROR_GENERIC;
    if (!token)
        return TG_SUCCESS;
    uint32_t token_len = 0;
    memcpy(&token_len, c + 21, sizeof(token_len));  /* unaligned */
    if (token_len != sizeof(*token)) {
        memset(token, 0, sizeof(*token));
        return TG_ERROR_GENERIC;
    }
    memcpy(token, c + 25, sizeof(*token));
    return TG_SUCCESS;
}

tg_result gk_enroll(gk_session *gs, uint32_t uid,
    const void *current_handle, uint32_t current_handle_len,
    const void *current_password, uint32_t current_password_len,
    const void *desired_password, uint32_t desired_password_len,
    void *out_handle, uint32_t *out_handle_len,
    uint32_t *origin, int allow_live)
{
    if (origin) *origin = TG_ORIGIN_API;
    if (out_handle && !out_handle_len)
        return TG_ERROR_BAD_PARAMETERS;

    /* The approval gate validates inputs + a live session. desired_password
     * is the credential being enrolled and MUST be present + non-empty for a
     * real (non-default) enrollment. */
    tg_result r = gk_gate(gs, desired_password, desired_password_len, allow_live);
    if (r != TG_SUCCESS)
        return r;
    if (current_handle_len && (!current_handle ||
        current_handle_len > GK_PWD_HANDLE_SIZE))
        return TG_ERROR_BAD_PARAMETERS;
    if (!desired_password_len || !desired_password)
        return TG_ERROR_BAD_PARAMETERS;

    gk_marshal_enroll_cmd(gs, uid);

    /* params[1] = current password handle (SizedBuffer; may be empty). */
    r = gk_copy_sized(&gs->pwd_handle, current_handle, current_handle_len);
    if (r != TG_SUCCESS)
        return r;
    /* params[2] = current password (may be empty on first enroll). */
    r = gk_copy_sized(&gs->pwd, current_password, current_password_len);
    if (r != TG_SUCCESS) {
        memset(gs->pwd.buffer, 0, gs->pwd.size);
        return r;
    }
    /* params[3] = desired (new) password. */
    r = gk_copy_sized(&gs->pwd_new, desired_password, desired_password_len);
    if (r != TG_SUCCESS) {
        memset(gs->pwd.buffer, 0, gs->pwd.size);
        memset(gs->pwd_new.buffer, 0, gs->pwd_new.size);
        return r;
    }

    /* ENROLL = TEMP_INOUT, TEMP_INPUT, TEMP_INPUT, TEMP_INPUT = 0x5557.
     * params[0] = cmd (TEMP_INOUT, 1040), params[1] = current handle,
     * params[2] = current pwd, params[3] = desired pwd.
     *
     * Per the authoritative GATEKE TA dispatch, params[1] (current handle)
     * is accepted as EITHER {buffer!=NULL, size==58} (change credential) OR
     * {buffer==NULL, size==0} (first enrollment). The version-compatible
     * vendor HAL (gk_enroll_handler) passes params[1].buffer=NULL/size=0 when
     * current_handle_len==0 (mov x19,xzr at 0x22d4). The same empty encoding
     * applies to params[2] (current password) on first enrollment. We mirror
     * that exactly: empty inputs marshal as an empty memref, never a guessed
     * 64-byte zero buffer. */
    tg_operation op;
    memset(&op, 0, sizeof(op));
    /* Local encoding: registered shmem buffers are PARTIAL memrefs (so
     * tg_marshal_param reads .regmemref); empty current handle/password are
     * {NULL,0} TEMP_INPUT memrefs. tg_marshal_param normalizes them back into
     * the canonical wire form GK_PARAM_TYPES_ENROLL (0x5557) for w2. */
    op.param_types = TG_PARAM_TYPES(
        GK_PT_INOUT,
        current_handle_len ? GK_PT_IN : GK_PT_EMPTY,
        current_password_len ? GK_PT_IN : GK_PT_EMPTY,
        GK_PT_IN);
    op.params[0].regmemref.parent = &gs->cmd;
    op.params[0].regmemref.offset = 0;
    op.params[0].regmemref.size = GK_ENROLL_BUF_SIZE;
    if (current_handle_len) {
        /* Existing handle on enroll carries the 58-byte wire length. */
        op.params[1].regmemref.parent = &gs->pwd_handle;
        op.params[1].regmemref.offset = 0;
        op.params[1].regmemref.size = GK_SIZED_BUFFER;
    } else {
        /* First enrollment: the vendor HAL passes params[1] = {NULL, 0}
         * (empty current handle). Encode via an explicitly empty temp
         * memref, which the client marshals as {offset,size,id} == {0,0,0}. */
        op.params[1].tmpref.buffer = NULL;
        op.params[1].tmpref.size = 0;
    }
    if (current_password_len) {
        op.params[2].regmemref.parent = &gs->pwd;
        op.params[2].regmemref.offset = 0;
        op.params[2].regmemref.size = gs->pwd.size;
    } else {
        /* First enrollment also passes an empty current password. */
        op.params[2].tmpref.buffer = NULL;
        op.params[2].tmpref.size = 0;
    }
    op.params[3].regmemref.parent = &gs->pwd_new;
    op.params[3].regmemref.offset = 0;
    op.params[3].regmemref.size = gs->pwd_new.size;

    r = tg_invoke_command(&gs->sess, GK_INVOKE_ENROLL, &op, origin);

    /* On success the TA writes the ENROLL reply into the cmd buffer
     * (layout in gk_parse_enroll_reply). Copy WITHOUT logging/persisting. */
    if (r == TG_SUCCESS && out_handle)
        r = gk_parse_enroll_reply(gs->cmd.buffer, out_handle, out_handle_len);

    /* Scrub the confidential password buffers after the invoke. */
    memset(gs->pwd.buffer, 0, gs->pwd.size);
    memset(gs->pwd_new.buffer, 0, gs->pwd_new.size);
    return r;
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
    /* Local encoding: all three memrefs are non-empty registered shmem
     * buffers -> PARTIAL. tg_marshal_param normalizes to canonical wire form
     * GK_PARAM_TYPES_VERIFY (0x0557) for w2. */
    op.param_types = TG_PARAM_TYPES(
        GK_PT_INOUT, GK_PT_IN, GK_PT_IN, TG_NONE);
    op.params[0].regmemref.parent = &gs->cmd;
    op.params[0].regmemref.offset = 0;
    op.params[0].regmemref.size = GK_VERIFY_BUF_SIZE;
    /* The GATEKE TA validates params[1].size MUST == 0x3a (58): Samsung's
     * fixed enrolled-password-handle WIRE length, distinct from the 64-byte
     * buffer capacity (GK_PWD_HANDLE_SIZE). Marshal the handle as a partial
     * memref of exactly 58 bytes, never the full 64-byte buffer. */
    op.params[1].regmemref.parent = &gs->pwd_handle;
    op.params[1].regmemref.offset = 0;
    op.params[1].regmemref.size = GK_SIZED_BUFFER;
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
    /* On success the TA writes the 69-byte hw_auth_token_t reply
     * (layout in gk_parse_verify_reply). Copy WITHOUT logging/persisting. */
    if (r == TG_SUCCESS && token)
        r = gk_parse_verify_reply(gs->cmd.buffer, token);
    /* Scrub the confidential password buffer after the invoke. */
    memset(gs->pwd.buffer, 0, gs->pwd.size);
    return r;
}
