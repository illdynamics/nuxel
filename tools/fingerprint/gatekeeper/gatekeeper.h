/* SPDX-License-Identifier: GPL-2.0-only
 * Native glibc Gatekeeper (GATEKE TA) client for TEEGris 3.1 on Exynos9820.
 *
 * Mirrors the version-compatible Samsung vendor HAL
 * (/vendor/lib64/hw/gatekeeper.exynos9820.so, links libteecl.so) against the
 * Samsung-signed GATEKE TA (UUID ...474154454b45). The GATEKE TA implements the
 * AOSP hardware gatekeeper HAL: it registers dev://gatekeeper_driver on session
 * open (gk_reg_drv -> TEES_RegisterDriver) and mints/verifies the 69-byte
 * hw_auth_token_t whose HMAC key lives only in Secure World (KEYMST +
 * TEES_DeriveKeyKDF + hal_pwd_hmac).
 *
 * SECURITY MODEL (non-negotiable):
 *  - gk_enroll / gk_verify are STORAGE-AFFECTING (fail counter + SID). They
 *    must NEVER be issued without explicit owner approval and private PIN
 *    entry. The provider refuses live enrollment/verification until a
 *    deliberate runtime allow flag is set by a caller that has obtained that
 *    approval; structural validation is still enforced.
 *  - The owner PIN is never stored, logged, or transferred to disk.
 *  - The resulting hw_auth_token_t is confidential bindata; never log it.
 *
 * See BAUTH-API.md and evidence/pwn-finger-breakthrough/20261214-gateke-*.md.
 */
#ifndef NUXEL_GATEKEEPER_H
#define NUXEL_GATEKEEPER_H

#include <stddef.h>
#include <stdint.h>

#include "../bauth/bauth.h"   /* hw_auth_token_t (69 bytes) */
#include "../teegris-client.h"

/* GATEKE TA UUID: 00000000-0000-0000-0000-474154454b45 ("GATEKE"). */
#define GK_TA_UUID_TAIL { 0x00, 0x00, 0x47, 0x41, 0x54, 0x45, 0x4b, 0x45 }

/* Invoke command ids (TA_InvokeCommandEntryPoint cmd_id, w1): 0=enroll,
 * 1=verify (verified by disassembly this session). */
#define GK_INVOKE_ENROLL 0u
#define GK_INVOKE_VERIFY 1u

/* GP TEEC param types (TA_InvokeCommandEntryPoint param_types, w2). These are
 * NOT a command magic; they are the 4-nibble TEEC parameter type bitmask.
 *   0x5557 = [MEMREF_TEMP_INOUT, MEMREF_TEMP_INPUT, TEMP_INPUT, TEMP_INPUT]
 *   0x0557 = [MEMREF_TEMP_INOUT, MEMREF_TEMP_INPUT, TEMP_INPUT, NONE]
 * Verified against both the GATEKE TA dispatch and gatekeeper.exynos9820.so.
 *
 * These two values are the CANONICAL WIRE form (what the Secure World sees in
 * w2); tg_marshal_param reconstructs them from the caller's local encoding by
 * normalizing PARTIAL memrefs back to TEMP. */
#define GK_PARAM_TYPES_ENROLL 0x5557u
#define GK_PARAM_TYPES_VERIFY 0x0557u

/* Local (client-side) invoke param encoding. The gk_session shared buffers are
 * REGISTERED shared memory, so a non-empty parameter must be declared as a
 * PARTIAL memref and populated through tg_param.regmemref (tg_marshal_param
 * reads the .regmemref union member ONLY for the PARTIAL branch). A first-
 * enrollment empty current-handle/current-password is the one exception: it is
 * a {buffer=NULL,size=0} temp memref, declared TEMP_INPUT so the marshaler
 * encodes {offset,size,id}=={0,0,0} for that slot while still contributing the
 * TEMP_INPUT wire nibble. */
#define GK_PT_INOUT   TG_MEMREF_PARTIAL_INOUT  /* registered, read+write */
#define GK_PT_IN      TG_MEMREF_PARTIAL_INPUT  /* registered, read-only  */
#define GK_PT_EMPTY   TG_MEMREF_TEMP_INPUT     /* empty {NULL,0} temp    */

/* The enroll command shared-memory buffer is 1040 bytes (0x410); verify is
 * 1049 bytes (0x419). */
#define GK_ENROLL_BUF_SIZE 0x410u
#define GK_VERIFY_BUF_SIZE 0x419u
#define GK_PWD_HANDLE_SIZE  0x40u   /* alloc size of the pwd_handle shmem (64) */
#define GK_PWD_SIZE         0x80u   /* alloc size of the pwd shmem (128) */
#define GK_SIZED_BUFFER     0x3au   /* EXACT TA-side params[1].size for an
                                      * enrolled password handle (58). This is
                                      * Samsung's fixed wire length, distinct
                                      * from GK_PWD_HANDLE_SIZE (the 64-byte
                                      * buffer capacity). Do NOT collapse. */

/* A ready GATEKE session: context + session + the three shared-memory
 * buffers the vendor HAL allocates (cmd 1080, pwd_handle 64, pwd 128). The
 * buffers are registered + granted to the Secure World on open. */
typedef struct gk_session {
    tg_context ctx;
    tg_session sess;
    tg_shmem cmd;          /* 0x438 command buffer */
    tg_shmem pwd_handle;   /* 0x40 enrolled password handle (58-byte wire) */
    tg_shmem pwd;          /* 0x80 current plaintext password (zeroed) */
    tg_shmem pwd_new;      /* 0x80 desired plaintext password (zeroed) */
} gk_session;

/* Open a GATEKE TA session. On success the Secure World registers
 * dev://gatekeeper_driver (non-mutating). Returns TG_SUCCESS, else TG_ERROR_*
 * with *origin set. */
tg_result gk_open(gk_session *gs, uint32_t *origin);

/* Release the session and finalize the context. */
void gk_close(gk_session *gs);

/* ------------------------------------------------------------------ ops
 * Enroll a new credential / verify an existing credential against GATEKE.
 * Both are storage-affecting and require explicit owner approval + private
 * PIN entry. Until `allow_live` is true (set only after approval), the
 * functions return TG_ERROR_ACCESS_DENIED without sending any command.
 *
 * On success, *token (if non-NULL) receives the 69-byte hw_auth_token_t minted
 * in Secure World. The caller is responsible for confidential handling. */
/* Enroll a credential against GATEKE. Mirrors the version-compatible
 * vendor HAL gk_enroll_handler + Gatekeeper::enroll (HIDL):
 *   uid, current_password_handle(+len), current_password(+len),
 *   desired_password(+len).
 * On success, *out_handle / *out_handle_len receive the NEW enrolled password
 * handle returned by the TA (authoritative 58-byte wire blob). Enroll returns
 * the handle only; the hw_auth_token_t is minted separately by gk_verify.
 * Storage-affecting: requires explicit owner approval + private PIN entry. */
tg_result gk_enroll(gk_session *gs, uint32_t uid,
    const void *current_handle, uint32_t current_handle_len,
    const void *current_password, uint32_t current_password_len,
    const void *desired_password, uint32_t desired_password_len,
    void *out_handle, uint32_t *out_handle_len,
    uint32_t *origin, int allow_live);

tg_result gk_verify(gk_session *gs, uint32_t uid, uint64_t challenge,
    const void *password, uint32_t password_len,
    const void *password_handle, uint32_t password_handle_len,
    hw_auth_token_t *token, uint32_t *origin, int allow_live);

#endif /* NUXEL_GATEKEEPER_H */

/* ------------------------------------------------------------------ reply
 * Offline, side-effect-free parsers for the TA reply buffers. These are
 * split out so the exact byte layout (recovered from the version-compatible
 * vendor HAL gatekeeper.exynos9820.so AND validated against a live throwaway-
 * uid enrollment) can be unit-tested without a live TEE session. They never
 * touch storage, credentials or the TEE.
 *
 * ENROLL reply layout:
 *   cmd[ 0.. 4] = uid (echoed)
 *   cmd[ 4.. 8] = status (0 == success, 2 == ERROR_RETRY)
 *   cmd[ 8..12] = enrolled handle length (< 0x401)
 *   cmd[12..16] = retry timeout (valid only when status == 2)
 *   cmd[16..  ] = enrolled handle payload
 *
 * VERIFY reply layout (vendor HAL gk_verify_handler read-back):
 *   cmd[12..16] = status (0 == success, 2 == ERROR_RETRY)
 *   cmd[20..21] = request-re-enroll flag (u8)
 *   cmd[21..25] = token length (u32, unaligned; 0x45 == 69 on success)
 *   cmd[25..  ] = 69-byte hw_auth_token_t payload
 */
tg_result gk_parse_enroll_reply(const void *cmd, void *out_handle,
    uint32_t *out_handle_len);
tg_result gk_parse_verify_reply(const void *cmd, hw_auth_token_t *token);
