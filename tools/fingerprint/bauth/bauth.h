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
 * low addresses; the output region starts at a large split offset. */
#define BAUTH_TCI_SIZE           0x002ee00cu   /* 3,014,668 bytes */
#define BAUTH_TCI_OUT_OFFSET     0x00177008u   /* output region base */
#define BAUTH_TCI_IN_LEN_OFF     0x0000a010u   /* input payload length */
#define BAUTH_TCI_OUT_LEN_OFF    0x0000a014u   /* output payload length */
#define BAUTH_TCI_OUT_DATA       0x00177014u   /* output data buffer */
#define BAUTH_TCI_OUT_STATUS     0x00181014u   /* result/data-length word */
#define BAUTH_TCI_OUT_STATUS2    0x002ee008u   /* authoritative TA app status (e.g. 0=ok, 0x33=51) */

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

#endif /* NUXEL_BAUTH_H */
