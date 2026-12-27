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

static unsigned invokes;

tg_result __wrap_tg_invoke_command(tg_session *session, uint32_t cmd,
                                  tg_operation *op, uint32_t *origin)
{
    (void)session;
    (void)cmd;
    (void)op;
    (void)origin;
    ++invokes;
    return TG_ERROR_GENERIC;
}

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
    static _Alignas(uint32_t) uint8_t fake_tci[BAUTH_TCI_SIZE];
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

    /* Identify_Init uses the byte-exact vendor ABI @0x4ff0: the Gatekeeper
     * token is the challenge argument, TCI[0x08]/0x0c carry the result/user
     * words, and TCI[0x6410c]/0x64118 carry the x4/x6 length words.  The old
     * 0x64518/0x64110 layout was a different wrapper contract and must not be
     * used. */
    assert(BAUTH_TCI_IDENTIFY_CHALLENGE == 0x10u);
    assert(BAUTH_TCI_IDENTIFY_TOKEN == 0x10u);
    assert(BAUTH_TCI_IDENTIFY_SET_ID == 0x110u);
    assert(BAUTH_TCI_IDENTIFY_SET_ID_LEN == 0x6410cu);
    assert(BAUTH_TCI_IDENTIFY_USER2 == 0x64114u);
    assert(BAUTH_TCI_IDENTIFY_USER2_LEN == 0x64118u);
    assert(BAUTH_IDENTIFY_SET_ID_MAX == 0x400u);
    bauth_identify_args ia = {0};
    assert(bauth_identify_init(NULL, &t, 69, &ia, NULL, &origin) ==
           TG_ERROR_BAD_PARAMETERS);
    uint8_t *fake_id_tci = fake_tci;
    bauth_session ids;
    memset(&ids, 0, sizeof ids);
    ids.tci.buffer = fake_id_tci;
    ids.tci.size = sizeof(fake_tci);
    fake_tci[0] = 0xa5;
    assert(bauth_identify_init(&ids, &t, sizeof(t) - 1, &ia, NULL, &origin) ==
           TG_ERROR_BAD_PARAMETERS);
    assert(origin == TG_ORIGIN_API && fake_tci[0] == 0xa5);
    ids.tci.size--;
    assert(bauth_identify_init(&ids, &t, sizeof(t), &ia, NULL, &origin) ==
           TG_ERROR_BAD_PARAMETERS);
    assert(origin == TG_ORIGIN_API && fake_tci[0] == 0xa5);
    ids.tci.size++;
    assert(bauth_identify_init(&ids, NULL, 69, &ia, NULL, &origin) ==
           TG_ERROR_BAD_PARAMETERS);
    assert(bauth_identify_init(&ids, &t, 0, &ia, NULL, &origin) ==
           TG_ERROR_BAD_PARAMETERS);
    assert(bauth_identify_init(&ids, &t, 69, NULL, NULL, &origin) ==
           TG_ERROR_BAD_PARAMETERS);
    ia.user_len = BAUTH_IDENTIFY_OUT_META_MAX + 1;
    assert(bauth_identify_init(&ids, &t, 69, &ia, NULL, &origin) ==
           TG_ERROR_BAD_PARAMETERS);
    ia.user_len = 1;
    ia.set_id_len = BAUTH_IDENTIFY_SET_ID_MAX + 1;
    assert(bauth_identify_init(&ids, &t, 69, &ia, NULL, &origin) ==
           TG_ERROR_BAD_PARAMETERS);
    ia.set_id_len = 0;
    memset(&t, 0, sizeof t);
    t.version = 1; memset(t.hmac, 0x5A, sizeof t.hmac);
    assert(BAUTH_IDENTIFY_DEFAULT_USER_ID == 0x80000000u);

    assert(invokes == 0);
    return 0;
}
