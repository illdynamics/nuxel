/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include "bauth.h"

#include <stdio.h>
#include <string.h>

static void bauth_uuid(tg_uuid *u)
{
    memset(u, 0, sizeof(*u));
    const uint8_t tail[8] = BAUTH_TA_UUID_TAIL;
    memcpy(u->clock_seq_node, tail, 8);
}

tg_result bauth_open(bauth_session *bs, uint32_t *origin)
{
    if (origin) *origin = TG_ORIGIN_API;
    if (!bs)
        return TG_ERROR_BAD_PARAMETERS;
    memset(bs, 0, sizeof(*bs));

    tg_result r = tg_initialize_context("TEE Samsung", &bs->ctx);
    if (r != TG_SUCCESS)
        return r;

    tg_uuid dst;
    bauth_uuid(&dst);
    r = tg_open_session(&bs->ctx, &bs->sess, &dst, TG_LOGIN_PUBLIC, NULL, NULL, origin);
    if (r != TG_SUCCESS) {
        tg_finalize_context(&bs->ctx);
        return r;
    }

    /* Allocate/register the TCI shared-memory buffer (input+output). */
    bs->tci.size = BAUTH_TCI_SIZE;
    bs->tci.flags = 0x1 | 0x2; /* TEEC_MEM_INPUT | TEEC_MEM_OUTPUT */
    r = tg_allocate_shared_memory(&bs->ctx, &bs->tci);
    if (r != TG_SUCCESS) {
        tg_close_session(&bs->sess);
        tg_finalize_context(&bs->ctx);
        memset(bs, 0, sizeof(*bs));
        return r;
    }

    /* Grant the TEE access to the TCI region (CMD_SET_SHMEM_RIGHTS). */
    r = tg_grant_shared_memory_rights(&bs->ctx, &bs->tci);
    if (r != TG_SUCCESS) {
        tg_release_shared_memory(&bs->tci);
        tg_close_session(&bs->sess);
        tg_finalize_context(&bs->ctx);
        memset(bs, 0, sizeof(*bs));
        return r;
    }
    return TG_SUCCESS;
}

void bauth_close(bauth_session *bs)
{
    if (!bs)
        return;
    tg_release_shared_memory(&bs->tci);
    tg_close_session(&bs->sess);
    tg_finalize_context(&bs->ctx);
    memset(bs, 0, sizeof(*bs));
}

tg_result bauth_invoke_result(bauth_session *bs, uint32_t cmd, uint32_t arg0,
    const void *in, uint32_t in_len, void *out, uint32_t *out_len,
    bauth_result *res, uint32_t *origin)
{
    if (origin) *origin = TG_ORIGIN_API;
    if (!bs || !bs->tci.buffer || !out_len)
        return TG_ERROR_BAD_PARAMETERS;
    if (in_len && !in)
        return TG_ERROR_BAD_PARAMETERS;
    if (in_len > BAUTH_TCI_IN_LEN_OFF - BAUTH_TCI_INPUT)
        return TG_ERROR_BAD_PARAMETERS;

    uint8_t *m = bs->tci.buffer;
    memset(m, 0, BAUTH_TCI_SIZE);

    /* tciMessage_t header: command, duplicate command, arg0, input payload. */
    *(uint32_t *)(m + BAUTH_TCI_CMD) = cmd;
    *(uint32_t *)(m + BAUTH_TCI_CMD_DUP) = cmd;
    *(uint32_t *)(m + BAUTH_TCI_ARG0) = arg0;

    if (in && in_len)
        memcpy(m + BAUTH_TCI_INPUT, in, in_len);
    *(uint32_t *)(m + BAUTH_TCI_IN_LEN_OFF) = in_len;

    /* Pass the TCI as ONE partial input+output memref (param0), exactly like
     * libbauthtzcommon's tlc_communicate (paramTypes == TEEC_MEMREF_PARTIAL_INOUT). */
    tg_operation op;
    memset(&op, 0, sizeof(op));
    op.started = 1;
    op.param_types = TG_PARAM_TYPES(TG_MEMREF_PARTIAL_INOUT, TG_NONE, TG_NONE, TG_NONE);
    op.params[0].regmemref.parent = &bs->tci;
    op.params[0].regmemref.offset = 0;
    op.params[0].regmemref.size = BAUTH_TCI_SIZE;

    tg_result r = tg_invoke_command(&bs->sess, cmd, &op, origin);
    if (r != TG_SUCCESS)
        return r;

    if (res) {
        res->out1 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET);
        res->out2 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET + 8);
        res->status = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS);
        res->status2 = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS2);
        res->data_len = *(uint32_t *)(m + BAUTH_TCI_OUT_LEN_OFF);
    }

    /* Copy back the output data buffer (length from the status word). */
    uint32_t olen = res ? res->data_len : *(uint32_t *)(m + BAUTH_TCI_OUT_LEN_OFF);
    if (olen > BAUTH_TCI_SIZE - BAUTH_TCI_OUT_DATA)
        olen = BAUTH_TCI_SIZE - BAUTH_TCI_OUT_DATA;
    if (olen > *out_len)
        olen = *out_len;
    if (out && olen)
        memcpy(out, m + BAUTH_TCI_OUT_DATA, olen);
    *out_len = olen;
    return TG_SUCCESS;
}

tg_result bauth_invoke(bauth_session *bs, uint32_t cmd, uint32_t arg0,
    const void *in, uint32_t in_len, void *out, uint32_t *out_len,
    uint32_t *origin)
{
    return bauth_invoke_result(bs, cmd, arg0, in, in_len, out, out_len, NULL, origin);
}

tg_result bauth_prepare(bauth_session *bs, uint32_t *origin)
{
    return bauth_prepare_op(bs, 0, origin);
}

tg_result bauth_prepare_op(bauth_session *bs, uint32_t opcode, uint32_t *origin)
{
    uint32_t out_len = 0;
    return bauth_invoke(bs, BAUTH_CMD_PREPARE, opcode, NULL, 0, NULL, &out_len, origin);
}

tg_result bauth_get_ta_version(bauth_session *bs, uint32_t *version,
    uint32_t *origin)
{
    if (!version)
        return TG_ERROR_BAD_PARAMETERS;
    /* The TA version is exposed via SEC_TA_VERSION; the Prepare path reads the
     * status field back. A dedicated version query is diagnosed via Prepare. */
    uint32_t out[8] = {0};
    uint32_t out_len = sizeof(out);
    tg_result r = bauth_invoke(bs, BAUTH_CMD_PREPARE, 0, NULL, 0, out, &out_len, origin);
    *version = out_len ? out[0] : 0;
    return r;
}

int bauth_token_is_valid(const hw_auth_token_t *t)
{
    if (!t)
        return 0;
    if (t->version != 1)
        return 0;
    if (!t->challenge || !t->user_id || !t->authenticator_id)
        return 0;
    /* A zero HMAC cannot be a real Gatekeeper-minted token. */
    for (unsigned i = 0; i < sizeof(t->hmac); i++)
        if (t->hmac[i])
            return 1;
    return 0;
}

/* Enroll_Init sets the token at TCI[0x10] and the store path at TCI[0x118]
 * (both recovered from libbauthtzcommon BAuth_Enroll_Init). It also carries
 * the user_id at TCI[0x0c] (arg0). */
tg_result bauth_enroll_init(bauth_session *bs, const hw_auth_token_t *token,
    uint32_t user_id, const char *store_path, bauth_result *res, uint32_t *origin)
{
    if (origin) *origin = TG_ORIGIN_API;
    if (!bs || !bs->tci.buffer || !token)
        return TG_ERROR_BAD_PARAMETERS;
    /* Never forward an invalid/forged token to a live invoke; the TA would
     * reject it, but fail closed here before touching Secure World. */
    if (!bauth_token_is_valid(token))
        return TG_ERROR_ACCESS_DENIED;

    uint8_t *m = bs->tci.buffer;
    memset(m, 0, BAUTH_TCI_SIZE);
    *(uint32_t *)(m + BAUTH_TCI_CMD) = BAUTH_CMD_ENROLL_INIT;
    *(uint32_t *)(m + BAUTH_TCI_CMD_DUP) = BAUTH_CMD_ENROLL_INIT;
    *(uint32_t *)(m + BAUTH_TCI_ARG0) = user_id;
    memcpy(m + BAUTH_TCI_INPUT, token, sizeof(*token));
    *(uint32_t *)(m + BAUTH_TCI_IN_LEN_OFF) = (uint32_t)sizeof(*token);

    if (store_path) {
        size_t sl = strlen(store_path);
        if (sl > BAUTH_STORE_PATH_MAX - 1)
            return TG_ERROR_BAD_PARAMETERS;
        memcpy(m + BAUTH_TCI_STORE_PATH, store_path, sl);
        /* NUL-terminated by the memset above; run is bounded. */
    }

    tg_operation op;
    memset(&op, 0, sizeof(op));
    op.started = 1;
    op.param_types = TG_PARAM_TYPES(TG_MEMREF_PARTIAL_INOUT, TG_NONE, TG_NONE, TG_NONE);
    op.params[0].regmemref.parent = &bs->tci;
    op.params[0].regmemref.offset = 0;
    op.params[0].regmemref.size = BAUTH_TCI_SIZE;

    tg_result r = tg_invoke_command(&bs->sess, BAUTH_CMD_ENROLL_INIT, &op, origin);
    if (r != TG_SUCCESS)
        return r;
    if (res) {
        res->out1 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET);
        res->out2 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET + 8);
        res->status = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS);
        res->status2 = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS2);
        res->data_len = *(uint32_t *)(m + BAUTH_TCI_OUT_LEN_OFF);
    }
    /* The application status is authoritative; a non-zero status2 is a TA-side
     * refusal even when the transport command round-trip succeeded. */
    if (res && res->status2 != 0)
        return TG_ERROR_ACCESS_DENIED;
    return TG_SUCCESS;
}

/* Enroll_Do / Enroll_Final / Identify_Do / Identify_Final share the single
 * input-payload + status-report shape (command id differs). */
static tg_result bauth_step(bauth_session *bs, uint32_t cmd,
    const void *in, uint32_t in_len, void *out, uint32_t *out_len,
    bauth_result *res, uint32_t *origin)
{
    if (origin) *origin = TG_ORIGIN_API;
    if (!bs || !bs->tci.buffer || !out_len)
        return TG_ERROR_BAD_PARAMETERS;
    if (in_len && !in)
        return TG_ERROR_BAD_PARAMETERS;

    uint8_t *m = bs->tci.buffer;
    memset(m, 0, BAUTH_TCI_SIZE);
    *(uint32_t *)(m + BAUTH_TCI_CMD) = cmd;
    *(uint32_t *)(m + BAUTH_TCI_CMD_DUP) = cmd;
    if (in_len) {
        if (in_len > BAUTH_TCI_IN_LEN_OFF - BAUTH_TCI_INPUT)
            return TG_ERROR_BAD_PARAMETERS;
        memcpy(m + BAUTH_TCI_INPUT, in, in_len);
    }
    *(uint32_t *)(m + BAUTH_TCI_IN_LEN_OFF) = in_len;

    tg_operation op;
    memset(&op, 0, sizeof(op));
    op.started = 1;
    op.param_types = TG_PARAM_TYPES(TG_MEMREF_PARTIAL_INOUT, TG_NONE, TG_NONE, TG_NONE);
    op.params[0].regmemref.parent = &bs->tci;
    op.params[0].regmemref.offset = 0;
    op.params[0].regmemref.size = BAUTH_TCI_SIZE;

    tg_result r = tg_invoke_command(&bs->sess, cmd, &op, origin);
    if (r != TG_SUCCESS)
        return r;

    if (res) {
        res->out1 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET);
        res->out2 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET + 8);
        res->status = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS);
        res->status2 = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS2);
        res->data_len = *(uint32_t *)(m + BAUTH_TCI_OUT_LEN_OFF);
    }

    uint32_t olen = res ? res->data_len : *(uint32_t *)(m + BAUTH_TCI_OUT_LEN_OFF);
    if (olen > BAUTH_TCI_SIZE - BAUTH_TCI_OUT_DATA)
        olen = BAUTH_TCI_SIZE - BAUTH_TCI_OUT_DATA;
    if (olen > *out_len)
        olen = *out_len;
    if (out && olen)
        memcpy(out, m + BAUTH_TCI_OUT_DATA, olen);
    *out_len = olen;

    if (res && res->status2 != 0)
        return TG_ERROR_ACCESS_DENIED;
    return TG_SUCCESS;
}

tg_result bauth_enroll_do(bauth_session *bs, const void *in, uint32_t in_len,
    void *out, uint32_t *out_len, bauth_result *res, uint32_t *origin)
{
    return bauth_step(bs, BAUTH_CMD_ENROLL_DO, in, in_len, out, out_len, res, origin);
}

tg_result bauth_enroll_final(bauth_session *bs, void *out, uint32_t *out_len,
    bauth_result *res, uint32_t *origin)
{
    return bauth_step(bs, BAUTH_CMD_ENROLL_FINAL, NULL, 0, out, out_len, res, origin);
}

tg_result bauth_identify_init(bauth_session *bs, const void *challenge,
    uint32_t challenge_len, uint32_t user_id, bauth_result *res, uint32_t *origin)
{
    uint32_t out_len = 0;
    (void)user_id;
    return bauth_step(bs, BAUTH_CMD_IDENTIFY_INIT, challenge, challenge_len,
        NULL, &out_len, res, origin);
}

tg_result bauth_identify_do(bauth_session *bs, const void *in, uint32_t in_len,
    void *out, uint32_t *out_len, bauth_result *res, uint32_t *origin)
{
    return bauth_step(bs, BAUTH_CMD_IDENTIFY_DO, in, in_len, out, out_len, res, origin);
}

tg_result bauth_identify_final(bauth_session *bs, void *out, uint32_t *out_len,
    bauth_result *res, uint32_t *origin)
{
    return bauth_step(bs, BAUTH_CMD_IDENTIFY_FINAL, NULL, 0, out, out_len, res, origin);
}

tg_result bauth_cancel(bauth_session *bs, uint32_t *origin)
{
    uint32_t out_len = 0;
    return bauth_step(bs, BAUTH_CMD_CANCEL, NULL, 0, NULL, &out_len, NULL, origin);
}
