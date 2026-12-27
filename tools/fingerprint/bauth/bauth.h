/* SPDX-License-Identifier: GPL-2.0-only
 * Native glibc BAuth client for the Samsung FINGERPRINT TA (TEEGris 3.1).
 *
 * Implements the normal-world control framing (tciMessage_t) reverse-engineered
 * from the owner's recovered libbauthtzcommon.so. This is a control client: it
 * formats enrollment/identification control commands and relays the Secure
 * World reply. It never stores, matches, or fabricates biometric data; all
 * acquisition and matching stay inside the Samsung-signed TA.
 *
 * See BAUTH-API.md for the reverse-engineered tciMessage_t layout provenance.
 */
#ifndef NUXEL_BAUTH_H
#define NUXEL_BAUTH_H

#include <stddef.h>
#include <stdint.h>

#include "../teegris-client.h"

/* Fingerprint TA UUID: 00000000-0000-0000-0000-46494e474502 ("FINGE"). */
#define BAUTH_TA_UUID_TAIL { 0x00, 0x00, 0x46, 0x49, 0x4e, 0x47, 0x45, 0x02 }

/* BAuth invoke command ids (== the TZ_CMD_* ids recovered from
 * libbauthtzcommon.so tlc_communicate call sites). */
/* BAUTH_OP_CODE for the Prepare handshake. FIRST_CALL=1 is VERIFIED live:
 * tl_prepare_stub accepts opcode 1 (status 0) and rejects 0/3/4 (status 0x33 ==
 * 51). The full opcode enum (SEND_STOREPATH, GET_AUTH_ID, ...) exists in
 * libbauthserver/disassembly but its numeric mapping is NOT yet verified and
 * must be confirmed before any enroll/identify op is issued. */
#define BAUTH_OP_CODE_FIRST_CALL 1u

enum bauth_cmd {
    BAUTH_CMD_PREPARE            = 1,
    BAUTH_CMD_ENROLL_INIT        = 2,
    BAUTH_CMD_ENROLL_DO          = 3,
    BAUTH_CMD_ENROLL_FINAL       = 4,
    BAUTH_CMD_IDENTIFY_INIT      = 5,
    BAUTH_CMD_IDENTIFY_DO        = 6,
    BAUTH_CMD_IDENTIFY_FINAL     = 7,
    BAUTH_CMD_SET_PASSWORD       = 8,
    BAUTH_CMD_VERIFY_PASSWORD    = 9,
    BAUTH_CMD_CANCEL             = 10,
    BAUTH_CMD_CONTROL_OP         = 12,
    BAUTH_CMD_HAT_OP             = 13,
    BAUTH_CMD_TEMPLATE_MIGRATION = 14,
    BAUTH_CMD_TYPE_CHECK         = 16,
};

/* TCI shared-memory gutter offsets (byte offsets within the ~3 MB fp_tci
 * buffer), as recovered from libbauthtzcommon.so. Input region occupies the
 * low addresses; the output region starts at a large split offset.
 *
 * The reply-word layout is NOT uniform across commands (confirmed by
 * byte-exact disassembly of the vendor libbauthtzcommon wrappers):
 *   - the reply tag word at 0x177004 equals the command id on every command
 *     (Prepare 1, Enroll_Init 2, Enroll_Do 3, Enroll_Final 4). The vendor
 *     wrapper returns its own error 20 (0x14) when the tag does not match;
 *   - Prepare   : out data 0x177014, length 0x181014;
 *   - Enroll_Do : out data 0x177024, length 0x1db024;
 *   - the authoritative TA application status is 0x2ee008 for all commands. */
#define BAUTH_TCI_SIZE           0x002ee00cu   /* 3,014,668 bytes */
#define BAUTH_TCI_OUT_OFFSET     0x00177008u   /* first reply word (out1) */
#define BAUTH_TCI_REPLY_TAG      0x00177004u   /* reply tag == command id */
#define BAUTH_TCI_ENTRY_OUT      0x0017700cu   /* Enroll_Do reply word 2 */
#define BAUTH_TCI_IN_LEN_OFF     0x0000a010u   /* input payload length */
#define BAUTH_TCI_OUT_DATA       0x00177014u   /* Prepare output data buffer */
#define BAUTH_TCI_OUT_LEN_OFF    0x00181014u   /* Prepare output data length */
#define BAUTH_TCI_ENROLL_OUT_DATA 0x00177024u  /* Enroll_Do output data buffer */
#define BAUTH_TCI_ENROLL_OUT_LEN  0x001db024u  /* Enroll_Do output data length */
#define BAUTH_TCI_OUT_STATUS     0x00181014u   /* result/data-length word */
#define BAUTH_TCI_OUT_STATUS2    0x002ee008u   /* authoritative TA app status (e.g. 0=ok, 0x33=51) */

/* BAuth_Identify_Init input layout, recovered byte-for-byte from the
 * version-matched vendor libbauthtzcommon.so (BAuth_Identify_Init @ 0x4ff0).
 * The vendor ABI has EIGHT arguments:
 *
 *   x0 ctx, x1 challenge, w2 challenge_len, x3 user,
 *   w4 user_len, x5 set_id, w6 set_id_len, x7 out
 *
 * and writes:
 *   - TCI[0x08] = *(uint32_t *)x7 (the one-word out/result block);
 *   - TCI[0x0c] = *(uint32_t *)x3 (user/argument word);
 *   - TCI[0x10] = TCI[0x100] challenge bytes (when x1 != NULL, clen <= 0x100);
 *   - TCI[0x110], length at TCI[0x6410c] (x5/x4, accepted max 0x64000);
 *   - TCI[0x64114], length at TCI[0x64118] (x6/x5, accepted max 0x400).
 *
 * This version exchanges the 69-byte Gatekeeper hw_auth_token_t as the
 * `challenge` argument itself.  Earlier code modeled a newer/different layout
 * with TCI[0x6410c]=0x64000 and TCI[0x64518]=token; that was NOT this TA's
 * vendor ABI and made the wrapper reject a valid token with BAD_PARAMETERS
 * before any Identify_Init command reached Secure World. */
#define BAUTH_TCI_IDENTIFY_CHALLENGE     0x00000010u
#define BAUTH_TCI_IDENTIFY_CHALLENGE_MAX 0x100u
#define BAUTH_TCI_IDENTIFY_SET_ID        0x00000110u
#define BAUTH_TCI_IDENTIFY_SET_ID_LEN    0x0006410cu
#define BAUTH_TCI_IDENTIFY_USER2         0x00064114u
#define BAUTH_TCI_IDENTIFY_USER2_LEN     0x00064118u
#define BAUTH_TCI_IDENTIFY_TOKEN         0x00000010u /* token is the challenge input */
#define BAUTH_TCI_IDENTIFY_OUT_CAP       0x00060000u
#define BAUTH_TCI_IDENTIFY_OUT_META      0x0006410cu
#define BAUTH_IDENTIFY_SET_ID_MAX        0x400u
#define BAUTH_IDENTIFY_OUT_META_MAX      0x00064000u
#define BAUTH_IDENTIFY_DEFAULT_USER_ID   2147483648u

/* The vendor wrapper uses this result-block convention for Identify_Init. */
typedef struct bauth_identify_args {
    uint32_t user_len;          /* w4; 0..0x64000 */
    const void *set_id;         /* x5 */
    uint32_t set_id_len;        /* w6; 0..0x400 */
    uint32_t result_word;       /* *x7; written to TCI[0x08] */
    uint32_t user_word;         /* *x3; written to TCI[0x0c] */
} bauth_identify_args;

/* tciMessage_t header (input region, low addresses). */
#define BAUTH_TCI_CMD            0x0000u        /* uint32 command id */
#define BAUTH_TCI_CMD_DUP        0x0004u        /* uint32 command id (dup) */
#define BAUTH_TCI_STATUS         0x0008u        /* uint32 version/status */
#define BAUTH_TCI_ARG0           0x000cu        /* uint32 arg0 (user_id/op) */
#define BAUTH_TCI_INPUT          0x0010u        /* input payload begins */
#define BAUTH_TCI_ARG2           0x0110u        /* uint32 arg2 */
#define BAUTH_TCI_ARG3           0x0114u        /* uint32 arg3 */
#define BAUTH_TCI_STORE_PATH     0x0118u        /* 100-byte path/string */

#define BAUTH_STORE_PATH_MAX     100u

/* A ready-to-invoke BAuth session: context + fingerprint-TA session + the
 * TCI shared-memory buffer. Caller opens/frees via the functions below. */
typedef struct bauth_session {
    tg_context ctx;
    tg_session sess;
    tg_shmem tci;                 /* ~3 MB input+output shared memory */
} bauth_session;

/* Application-level result returned in the TCI output region. */
typedef struct bauth_result {
    uint32_t out1;                /* TCI[0x177008] first output word */
    uint32_t out2;                /* TCI[0x177010] second output word */
    uint32_t status;              /* TCI[0x181014] result/data-length word */
    uint32_t status2;             /* TCI[0x2ee008] authoritative TA status */
    uint32_t data_len;            /* length of output data buffer */
} bauth_result;

/* Open a fingerprint-TA session and allocate/register the TCI buffer.
 * Returns TG_SUCCESS on success; otherwise a TG_ERROR_* code with *origin set
 * (if provided). This is the non-mutating diagnostic path. */
tg_result bauth_open(bauth_session *bs, uint32_t *origin);

/* Release the TCI buffer, close the TA session and finalize the context. */
void bauth_close(bauth_session *bs);

/* Low-level invoke: fills the TCI command header with `cmd`, `arg0`, and the
 * given input payload (`in`/`in_len`), invokes, and copies back the output
 * region (`out`/`*out_len`). Returns TG_SUCCESS only when the Secure World
 * reply origin is TRUSTED_APP and the result is success. */
tg_result bauth_invoke(bauth_session *bs, uint32_t cmd, uint32_t arg0,
    const void *in, uint32_t in_len, void *out, uint32_t *out_len,
    uint32_t *origin);
tg_result bauth_invoke_result(bauth_session *bs, uint32_t cmd, uint32_t arg0,
    const void *in, uint32_t in_len, void *out, uint32_t *out_len,
    bauth_result *res, uint32_t *origin);

/* Non-mutating diagnostics (never touch protected storage). */
tg_result bauth_prepare(bauth_session *bs, uint32_t *origin);
tg_result bauth_prepare_op(bauth_session *bs, uint32_t opcode, uint32_t *origin);
tg_result bauth_get_ta_version(bauth_session *bs, uint32_t *version,
    uint32_t *origin);


/* ------------------------------------------------------------------ auth
 * AOSP hw_auth_token_t (hardware/interfaces/security/2.0 gatekeeper), the
 * trusted enrollment/authentication authority forwarded to the FINGERPRINT TA.
 * 69 bytes total. Never fabricated: the TA validates the HMAC + challenge/SID
 * binding against the Gatekeeper TA in Secure World (see BAUTH-API.md). */
#define HW_AUTH_TOKEN_SIZE 69u
typedef struct {
    uint8_t version;                       /* == 1 */
    uint64_t challenge;
    uint64_t user_id;
    uint64_t authenticator_id;             /* SID */
    uint32_t authenticator_type;
    uint64_t timestamp;
    uint8_t hmac[32];
} __attribute__((packed)) hw_auth_token_t;
_Static_assert(sizeof(hw_auth_token_t) == HW_AUTH_TOKEN_SIZE,
    "hw_auth_token_t must be 69 bytes");

/* A zeroed token is NOT a valid authorization: the caller must obtain a real
 * Gatekeeper-minted token. bauth_enroll_init refuses a zero token. */
int bauth_token_is_valid(const hw_auth_token_t *t);

/* ------------------------------------------------------------------ backend
 * High-level operations. Each formats the reverse-engineered TCI layout and
 * relays the Secure-World reply. All acquisition, template construction and
 * matching stay inside the Samsung-signed TA; these functions NEVER produce or
 * fabricate a biometric result. Live enroll/identify must only be issued with
 * a genuine hw_auth_token_t and behind the owner approval gate.
 *
 * Return convention (all functions): TG_SUCCESS only when the transport result
 * is success AND the TA application status is 0 (status2==0). *origin receives
 * the Secure-World origin. */
tg_result bauth_enroll_init(bauth_session *bs, const hw_auth_token_t *token,
    uint32_t user_id, const char *store_path, bauth_result *res, uint32_t *origin);
tg_result bauth_enroll_do(bauth_session *bs, const void *in, uint32_t in_len,
    void *out, uint32_t *out_len, bauth_result *res, uint32_t *origin);
tg_result bauth_enroll_final(bauth_session *bs, void *out, uint32_t *out_len,
    bauth_result *res, uint32_t *origin);
tg_result bauth_identify_init(bauth_session *bs, const void *challenge,
    uint32_t challenge_len, const bauth_identify_args *args,
    bauth_result *res, uint32_t *origin);
tg_result bauth_identify_do(bauth_session *bs, const void *in, uint32_t in_len,
    void *out, uint32_t *out_len, bauth_result *res, uint32_t *origin);
tg_result bauth_identify_final(bauth_session *bs, void *out, uint32_t *out_len,
    bauth_result *res, uint32_t *origin);
tg_result bauth_cancel(bauth_session *bs, uint32_t *origin);

/* BAuth_Control_OP (command 12). The op code lives in TCI[0x0c]; the reply
 * data lives at 0x177014 with its length at 0x271014 (recovered from the
 * vendor libbauthtzcommon BAuth_Control_OP wrapper). */
#define BAUTH_CMD_CONTROL_OP_TCI_OP  BAUTH_TCI_ARG0
#define BAUTH_TCI_CTRL_OUT_DATA      0x00177014u
#define BAUTH_TCI_CTRL_OUT_LEN       0x00271014u
/* Pre-enroll sub-op: the framework calls preEnroll() before every enrollment
 * to obtain the 64-bit challenge that the Gatekeeper token must bind to
 * (TA: ctx->preEnrollChallenge.challenge == hat->challenge). Non-storage. */
#define BAUTH_CONTROL_OP_PRE_ENROLL  43u
tg_result bauth_control_op(bauth_session *bs, uint32_t op,
    void *out, uint32_t *out_len, bauth_result *res, uint32_t *origin);

#endif /* NUXEL_BAUTH_H */
