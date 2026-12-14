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
 * Verified against both the GATEKE TA dispatch and gatekeeper.exynos9820.so. */
#define GK_PARAM_TYPES_ENROLL 0x5557u
#define GK_PARAM_TYPES_VERIFY 0x0557u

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
    tg_shmem pwd_handle;   /* 0x40 enrolled password handle */
    tg_shmem pwd;          /* 0x80 plaintext password (confidential; zeroed) */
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
tg_result gk_enroll(gk_session *gs, uint32_t uid,
    const void *password, uint32_t password_len,
    const void *password_handle, uint32_t password_handle_len,
    hw_auth_token_t *token, uint32_t *origin, int allow_live);

tg_result gk_verify(gk_session *gs, uint32_t uid, uint64_t challenge,
    const void *password, uint32_t password_len,
    const void *password_handle, uint32_t password_handle_len,
    hw_auth_token_t *token, uint32_t *origin, int allow_live);

#endif /* NUXEL_GATEKEEPER_H */
