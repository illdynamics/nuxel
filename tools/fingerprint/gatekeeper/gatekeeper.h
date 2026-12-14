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

/* AOSP hardware gatekeeper HAL command opcodes (verified against both the
 * GATEKE TA dispatch and gatekeeper.exynos9820.so). */
#define GK_CMD_ENROLL 0x5557u   /* TA dispatch: cmd_id 0, cmp 0x5557 */
#define GK_CMD_VERIFY 0x0557u   /* TA dispatch: cmd_id 1, cmp 0x557  */

/* The gatekeeper command shared-memory buffer is 1040 bytes (0x410). */
#define GK_CMD_BUF_SIZE 0x410u

/* A ready GATEKE session (context + session). No shared-memory buffer is
 * allocated until a command actually needs it. */
typedef struct gk_session {
    tg_context ctx;
    tg_session sess;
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

tg_result gk_verify(gk_session *gs, uint32_t uid,
    const void *password, uint32_t password_len,
    const void *password_handle, uint32_t password_handle_len,
    hw_auth_token_t *token, uint32_t *origin, int allow_live);

#endif /* NUXEL_GATEKEEPER_H */
