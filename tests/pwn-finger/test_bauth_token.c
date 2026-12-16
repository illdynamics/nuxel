/* SPDX-License-Identifier: GPL-2.0-only
 * Offline checks for the BAuth enrollment-authorization guard. No hardware,
 * transport, TEE session, or credential is touched. Verifies only that:
 *   - hw_auth_token_t is the exact 69-byte AOSP layout (packed).
 *   - bauth_token_is_valid() refuses zero/NULL/malformed tokens.
 *   - bauth_enroll_init() fails closed (no transport) on invalid/NULL inputs.
 */
#include "bauth/bauth.h"

#include <assert.h>
#include <string.h>

int main(void)
{
    assert(sizeof(hw_auth_token_t) == 69);

    /* NULL / zeroed / wrong-version tokens are never valid. */
    assert(bauth_token_is_valid(NULL) == 0);

    hw_auth_token_t t;
    memset(&t, 0, sizeof t);
    assert(bauth_token_is_valid(&t) == 0);

    t.version = 2;
    t.challenge = 1; t.user_id = 1; t.authenticator_id = 1;
    memset(t.hmac, 0xAB, sizeof t.hmac);
    assert(bauth_token_is_valid(&t) == 0);

    /* A well-formed token (non-zero challenge/user/sid + non-zero HMAC,
     * version 1) is structurally valid. */
    memset(&t, 0, sizeof t);
    t.version = 1;
    t.challenge = 0x1234ull;
    t.user_id = 0x80000000ull;
    t.authenticator_id = 0xdeadbeefcafeull;
    t.authenticator_type = 0x1u;
    t.timestamp = 1234567890ull;
    memset(t.hmac, 0x5A, sizeof t.hmac);
    assert(bauth_token_is_valid(&t) == 1);

    /* bauth_enroll_init fails closed before any transport:
     *   - NULL session                        -> TG_ERROR_BAD_PARAMETERS
     *   - zeroed session (no TCI buffer)      -> TG_ERROR_BAD_PARAMETERS
     *   - valid session, NULL token           -> TG_ERROR_BAD_PARAMETERS
     *   - valid session, structurally-invalid token -> TG_ERROR_ACCESS_DENIED
     */
    bauth_session bs;
    memset(&bs, 0, sizeof bs);
    uint32_t origin = 0;
    memset(&t, 0, sizeof t);
    assert(bauth_enroll_init(NULL, &t, 0, NULL, NULL, &origin) == TG_ERROR_BAD_PARAMETERS);
    assert(bauth_enroll_init(&bs, &t, 0, NULL, NULL, &origin) == TG_ERROR_BAD_PARAMETERS);
    assert(bauth_enroll_init(&bs, NULL, 0, NULL, NULL, &origin) == TG_ERROR_BAD_PARAMETERS);

    /* Give the session a nominal TCI buffer pointer so the authorization gate
     * (not the buffer check) is what rejects the structurally-invalid token. */
    uint8_t fake_tci[16] = {0};
    bs.tci.buffer = fake_tci;
    bs.tci.size = sizeof(fake_tci);
    assert(bauth_token_is_valid(&t) == 0);
    assert(bauth_enroll_init(&bs, &t, 0, NULL, NULL, &origin) == TG_ERROR_ACCESS_DENIED);

    /* BAuth_Cancel is command id 10 (the Settings Cancel button). It is
     * non-storage and fails closed with no session buffer: it can never
     * fabricate a token, template or success. */
    assert(BAUTH_CMD_CANCEL == 10u);
    bauth_session cs;
    memset(&cs, 0, sizeof cs);
    assert(bauth_cancel(&cs, &origin) == TG_ERROR_BAD_PARAMETERS);
    assert(bauth_cancel(NULL, &origin) == TG_ERROR_BAD_PARAMETERS);

    /* Identify_Init must fail closed before any transport on a missing,
     * zeroed or overlong set-id / invalid token.  This guards the recovered
     * 0x64518 token + 0x64110 set-id contract. */
    assert(BAUTH_TCI_IDENTIFY_TOKEN == 0x64518u);
    assert(BAUTH_TCI_IDENTIFY_SET_ID == 0x64110u);
    assert(BAUTH_TCI_IDENTIFY_SET_ID_LEN == 0x64114u);
    assert(BAUTH_TCI_IDENTIFY_OUT_META == 0x6410cu);
    assert(BAUTH_IDENTIFY_OUT_META_MAX == 0x64000u);
    assert(bauth_identify_init(NULL, NULL, NULL, 0, 0, NULL, &origin) ==
           TG_ERROR_BAD_PARAMETERS);
    uint8_t fake_id_tci[16] = {0};
    bauth_session ids;
    memset(&ids, 0, sizeof ids);
    ids.tci.buffer = fake_id_tci;
    ids.tci.size = sizeof(fake_id_tci);
    assert(bauth_identify_init(&ids, NULL, NULL, 0, 0, NULL, &origin) ==
           TG_ERROR_BAD_PARAMETERS);
    assert(bauth_identify_init(&ids, &t, NULL, 1, 0, NULL, &origin) ==
           TG_ERROR_BAD_PARAMETERS);
    assert(bauth_identify_init(&ids, &t, "x", BAUTH_IDENTIFY_SET_ID_MAX + 1,
                               0, NULL, &origin) == TG_ERROR_BAD_PARAMETERS);
    memset(&t, 0, sizeof t);
    t.version = 1; memset(t.hmac, 0x5A, sizeof t.hmac);
    assert(BAUTH_IDENTIFY_DEFAULT_USER_ID == 0x80000000u);

    return 0;
}
