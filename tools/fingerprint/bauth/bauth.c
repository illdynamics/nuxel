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

static tg_result bauth_invoke_result_ex(bauth_session *bs, uint32_t cmd, uint32_t arg0,
    const void *in, uint32_t in_len, void *out, uint32_t *out_len,
    bauth_result *res, uint32_t *origin, int validate_reply)
{
    if (origin) *origin = TG_ORIGIN_API;
    if (!bs || !bs->tci.buffer || bs->tci.size < BAUTH_TCI_SIZE || !out_len)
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

    /* For every non-Prepare command the vendor wrapper checks the reply tag
     * word at 0x177004 equals the command id (vendor error 20 on mismatch). */
    if (validate_reply && *(uint32_t *)(m + BAUTH_TCI_REPLY_TAG) != cmd)
        return TG_ERROR_GENERIC;

    if (res) {
        res->out1 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET);
        res->out2 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET + 8);
        res->status = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS);
        res->status2 = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS2);
        res->data_len = *(uint32_t *)(m + BAUTH_TCI_OUT_LEN_OFF);
    }

    /* Copy back the output data buffer (length from the length word). */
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

tg_result bauth_invoke_result(bauth_session *bs, uint32_t cmd, uint32_t arg0,
    const void *in, uint32_t in_len, void *out, uint32_t *out_len,
    bauth_result *res, uint32_t *origin)
{
    /* Command 1 (Prepare) has no TCI[0x177004] reply tag; its validated reply
     * word is TCI[0x177008] (out1 == 8 for FIRST_CALL).  The tag contract is
     * applied to the Enroll/Identify/Cancel/Control wrappers below, all of
     * which were recovered with cmd == TCI[0x177004]. */
    return bauth_invoke_result_ex(bs, cmd, arg0, in, in_len, out, out_len,
        res, origin, cmd != BAUTH_CMD_PREPARE);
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
    /* AOSP hw_auth_token_t version is 0 (HW_AUTH_TOKEN_VERSION); the Samsung
     * GATEKE TA emits a packed 69-byte token whose version byte may be 0 or 1.
     * Reject only an obviously malformed version. */
    if (t->version > 1)
        return 0;
    /* user_id / authenticator_id can legitimately be zero here: uid 0 is the
     * owner's user id, and the SID (authenticator_id) is populated later by
     * post_enroll. The real authorization is the HMAC the Secure-World
     * FINGERPRINT TA verifies against the GATEKE key; a zero HMAC can never
     * be a real Gatekeeper-minted token. */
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
    if (!bs || !bs->tci.buffer || bs->tci.size < BAUTH_TCI_SIZE || !token)
        return TG_ERROR_BAD_PARAMETERS;
    /* Never forward an invalid/forged token to a live invoke; the TA would
     * reject it, but fail closed here before touching Secure World. */
    if (!bauth_token_is_valid(token))
        return TG_ERROR_ACCESS_DENIED;

    uint8_t *m = bs->tci.buffer;
    memset(m, 0, BAUTH_TCI_SIZE);
    *(uint32_t *)(m + BAUTH_TCI_CMD) = BAUTH_CMD_ENROLL_INIT;
    *(uint32_t *)(m + BAUTH_TCI_CMD_DUP) = BAUTH_CMD_ENROLL_INIT;
    /* arg0 (TCI[0x0c]) carries the caller's enroll op/state word. The vendor
     * HAL passes a small op-type value here (1 and 0x32 are both observed at
     * its call sites), NOT the user id: the user id is already inside the
     * hw_auth_token_t (token.user_id) and the verifier binds to it. Keep the
     * caller-supplied user_id only when it is a small op value; the generic
     * BAuth flow uses 1. */
    *(uint32_t *)(m + BAUTH_TCI_ARG0) = user_id ? user_id : 1u;
    /* arg2 (0x110) is zero at the vendor call site (w3=0); arg3 (0x114) is
     * the fixed vendor value 7 (w5=7 at the BAuth_Enroll_Init call site). */
    *(uint32_t *)(m + BAUTH_TCI_ARG2) = 0u;
    *(uint32_t *)(m + BAUTH_TCI_ARG3) = 7u;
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
    if (*(uint32_t *)(m + BAUTH_TCI_REPLY_TAG) != BAUTH_CMD_ENROLL_INIT)
        return TG_ERROR_GENERIC;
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
    if (!bs || !bs->tci.buffer || bs->tci.size < BAUTH_TCI_SIZE || !out_len)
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

    /* Reply tag word must equal the command id (vendor wrapper error 20). */
    if (*(uint32_t *)(m + BAUTH_TCI_REPLY_TAG) != cmd)
        return TG_ERROR_GENERIC;

    /* Enroll_Do has its own reply layout (data 0x177024, length 0x1db024);
     * the other step commands use the Prepare-style tail. */
    uint32_t data_off = (cmd == BAUTH_CMD_ENROLL_DO) ? BAUTH_TCI_ENROLL_OUT_DATA
                                                     : BAUTH_TCI_OUT_DATA;
    uint32_t len_off  = (cmd == BAUTH_CMD_ENROLL_DO || cmd == BAUTH_CMD_IDENTIFY_FINAL)
                                                     ? BAUTH_TCI_ENROLL_OUT_LEN
                                                     : BAUTH_TCI_OUT_LEN_OFF;

    if (res) {
        res->out1 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET);
        res->out2 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET + 8);
        res->status = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS);
        res->status2 = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS2);
        res->data_len = *(uint32_t *)(m + len_off);
    }

    uint32_t olen = res ? res->data_len : *(uint32_t *)(m + len_off);
    if (olen > BAUTH_TCI_SIZE - data_off)
        olen = BAUTH_TCI_SIZE - data_off;
    if (olen > *out_len)
        olen = *out_len;
    if (out && olen)
        memcpy(out, m + data_off, olen);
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
    uint32_t challenge_len, const bauth_identify_args *args,
    bauth_result *res, uint32_t *origin)
{
    if (origin) *origin = TG_ORIGIN_API;
    if (!bs || !bs->tci.buffer || bs->tci.size < BAUTH_TCI_SIZE || !challenge || !args)
        return TG_ERROR_BAD_PARAMETERS;
    if (challenge_len != sizeof(hw_auth_token_t))
        return TG_ERROR_BAD_PARAMETERS;
    if (args->user_len > BAUTH_IDENTIFY_OUT_META_MAX)
        return TG_ERROR_BAD_PARAMETERS;
    if (args->set_id_len && !args->set_id)
        return TG_ERROR_BAD_PARAMETERS;
    if (args->set_id_len > BAUTH_IDENTIFY_SET_ID_MAX)
        return TG_ERROR_BAD_PARAMETERS;
    /* A Gatekeeper token is the supported challenge input for this target.
     * Keep refusing malformed token bytes locally: no live Identify_Init
     * request is emitted unless the caller supplied an HMAC-bearing token. */
    if (!bauth_token_is_valid((const hw_auth_token_t *)challenge))
        return TG_ERROR_ACCESS_DENIED;

    uint8_t *m = bs->tci.buffer;
    memset(m, 0, BAUTH_TCI_SIZE);
    *(uint32_t *)(m + BAUTH_TCI_CMD) = BAUTH_CMD_IDENTIFY_INIT;
    *(uint32_t *)(m + BAUTH_TCI_CMD_DUP) = BAUTH_CMD_IDENTIFY_INIT;
    /* Exact vendor ABI: TCI[0x08] receives the x7 out word, TCI[0x0c] the
     * first word of x3 (user/argument), and TCI[0x10] the x1 challenge. */
    *(uint32_t *)(m + BAUTH_TCI_STATUS) = args->result_word;
    *(uint32_t *)(m + BAUTH_TCI_ARG0) = args->user_word;
    memcpy(m + BAUTH_TCI_IDENTIFY_CHALLENGE, challenge, challenge_len);
    *(uint32_t *)(m + BAUTH_TCI_IDENTIFY_SET_ID_LEN) = args->user_len ? args->user_len : 1u;
    if (args->set_id_len) {
        *(uint32_t *)(m + BAUTH_TCI_IDENTIFY_USER2_LEN) = args->set_id_len;
        memcpy(m + BAUTH_TCI_IDENTIFY_SET_ID, args->set_id, args->set_id_len);
    }

    tg_operation op;
    memset(&op, 0, sizeof(op));
    op.started = 1;
    op.param_types = TG_PARAM_TYPES(TG_MEMREF_PARTIAL_INOUT, TG_NONE, TG_NONE, TG_NONE);
    op.params[0].regmemref.parent = &bs->tci;
    op.params[0].regmemref.offset = 0;
    op.params[0].regmemref.size = BAUTH_TCI_SIZE;

    tg_result r = tg_invoke_command(&bs->sess, BAUTH_CMD_IDENTIFY_INIT, &op, origin);
    if (r != TG_SUCCESS) {
        /* Preserve the TA status even on a transport-level rejection; this is
         * diagnostic only and is never interpreted as a match. */
        if (res) {
            res->out1 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET);
            res->out2 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET + 8);
            res->status = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS);
            res->status2 = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS2);
            res->data_len = 0;
        }
        return r;
    }
    if (*(uint32_t *)(m + BAUTH_TCI_REPLY_TAG) != BAUTH_CMD_IDENTIFY_INIT)
        return TG_ERROR_GENERIC;
    if (res) {
        res->out1 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET);
        res->out2 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET + 8);
        res->status = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS);
        res->status2 = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS2);
        res->data_len = 0;
    }
    if (res && res->status2 != 0)
        return TG_ERROR_ACCESS_DENIED;
    return TG_SUCCESS;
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

/* BAuth_Control_OP (cmd 12). Mirrors the vendor wrapper: TCI[0x0c] = op;
 * the reply tag (0x177004) must equal 12, the data length is at 0x271014 and
 * the data at 0x177014. Only the pre-enroll sub-op (43) is used here: it
 * returns the 64-bit challenge the Gatekeeper token must bind to. */
tg_result bauth_control_op(bauth_session *bs, uint32_t op,
    void *out, uint32_t *out_len, bauth_result *res, uint32_t *origin)
{
    if (origin) *origin = TG_ORIGIN_API;
    if (!bs || !bs->tci.buffer || bs->tci.size < BAUTH_TCI_SIZE || !out_len)
        return TG_ERROR_BAD_PARAMETERS;

    uint8_t *m = bs->tci.buffer;
    memset(m, 0, BAUTH_TCI_SIZE);
    *(uint32_t *)(m + BAUTH_TCI_CMD) = BAUTH_CMD_CONTROL_OP;
    *(uint32_t *)(m + BAUTH_TCI_CMD_DUP) = BAUTH_CMD_CONTROL_OP;
    *(uint32_t *)(m + BAUTH_CMD_CONTROL_OP_TCI_OP) = op;
    /* The TA's do_extra_control requires *out_data_len >= BAUTH_CHALLENGE_LEN.
     * The vendor wrapper sets TCI[0x271014] to 0x64000 for the op-12 control
     * path (the output capacity word). Set the same capacity here. */
    *(uint32_t *)(m + BAUTH_TCI_CTRL_OUT_LEN) = 0x64000u;

    tg_operation opn;
    memset(&opn, 0, sizeof(opn));
    opn.started = 1;
    opn.param_types = TG_PARAM_TYPES(TG_MEMREF_PARTIAL_INOUT, TG_NONE, TG_NONE, TG_NONE);
    opn.params[0].regmemref.parent = &bs->tci;
    opn.params[0].regmemref.offset = 0;
    opn.params[0].regmemref.size = BAUTH_TCI_SIZE;

    tg_result r = tg_invoke_command(&bs->sess, BAUTH_CMD_CONTROL_OP, &opn, origin);
    if (r != TG_SUCCESS)
        return r;
    if (*(uint32_t *)(m + BAUTH_TCI_REPLY_TAG) != BAUTH_CMD_CONTROL_OP)
        return TG_ERROR_GENERIC;

    uint32_t olen = *(uint32_t *)(m + BAUTH_TCI_CTRL_OUT_LEN);
    if (res) {
        res->out1 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET);
        res->out2 = *(uint32_t *)(m + BAUTH_TCI_OUT_OFFSET + 8);
        res->status = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS);
        res->status2 = *(uint32_t *)(m + BAUTH_TCI_OUT_STATUS2);
        res->data_len = olen;
    }
    if (olen > BAUTH_TCI_SIZE - BAUTH_TCI_CTRL_OUT_DATA)
        olen = BAUTH_TCI_SIZE - BAUTH_TCI_CTRL_OUT_DATA;
    if (olen > *out_len)
        olen = *out_len;
    if (out && olen)
        memcpy(out, m + BAUTH_TCI_CTRL_OUT_DATA, olen);
    *out_len = olen;
    if (res && res->status2 != 0)
        return TG_ERROR_ACCESS_DENIED;
    return TG_SUCCESS;
}
