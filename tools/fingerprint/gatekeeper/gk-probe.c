/* SPDX-License-Identifier: GPL-2.0-only
 * Non-mutating Gatekeeper (GATEKE) TA session probe.
 *
 * Opens a session to the Samsung-signed GATEKE Thread-App to trigger its
 * Secure-World driver registration (gk_reg_drv -> TEES_RegisterDriver ->
 * dev://gatekeeper_driver). This is the prerequisite the FINGERPRINT TA needs
 * to mint/verify a hw_auth_token_t for enrollment.
 *
 * This probe ONLY opens (and then closes) the session. It sends no enroll/
 * verify command, reads/writes no persistent object, and never mints, forges,
 * or replays an authentication token. A successful session open is only
 * non-mutating driver registration, not authentication.
 */
#include "../teegris-client.h"
#include <stdio.h>
#include <string.h>

/* GATEKE TA UUID: 00000000-0000-0000-0000-474154454b45. */
#define GK_TA_UUID_TAIL { 0x00, 0x00, 0x47, 0x41, 0x54, 0x45, 0x4b, 0x45 }

static void gk_uuid(tg_uuid *u)
{
    memset(u, 0, sizeof(*u));
    const uint8_t tail[8] = GK_TA_UUID_TAIL;
    memcpy(u->clock_seq_node, tail, 8);
}

int main(void)
{
    tg_context ctx;
    uint32_t origin = 0;
    tg_result r = tg_initialize_context("TEE Samsung GK", &ctx);
    printf("gk_initialize_context result=0x%08x\n", r);
    if (r != TG_SUCCESS)
        return 1;

    tg_uuid dst;
    gk_uuid(&dst);
    tg_session sess;
    r = tg_open_session(&ctx, &sess, &dst, TG_LOGIN_PUBLIC, NULL, NULL, &origin);
    printf("gk_open_session result=0x%08x origin=%u\n", r, origin);

    tg_close_session(&sess);
    tg_finalize_context(&ctx);
    return r == TG_SUCCESS ? 0 : 2;
}
