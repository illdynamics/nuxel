/* SPDX-License-Identifier: GPL-2.0-only
 * Non-mutating BAuth fingerprint-TA diagnostic probe.
 *
 * Opens a full fingerprint-TA session, then issues ONLY the Prepare command
 * (control handshake, no enrollment/identification/storage mutation). A
 * successful Prepare reply from origin TG_ORIGIN_TRUSTED_APP demonstrates the
 * invoke framing is accepted; it is NOT a biometric match and must never be
 * reported as one.
 */
#include "bauth.h"
#include <stdio.h>

int main(void)
{
    bauth_session bs;
    uint32_t origin = 0;

    tg_result r = bauth_open(&bs, &origin);
    printf("bauth_open result=0x%08x origin=%u\n", r, origin);
    if (r != TG_SUCCESS)
        return 1;

    r = bauth_prepare(&bs, &origin);
    printf("bauth_prepare result=0x%08x origin=%u (0x%x=success)\n",
        r, origin, TG_SUCCESS);

    if (r == TG_SUCCESS)
        printf("BAUTH PREPARE ACCEPTED\n");
    else
        printf("BAUTH PREPARE REJECTED (non-mutating; no enrollment performed)\n");

    bauth_close(&bs);
    return r == TG_SUCCESS ? 0 : 2;
}
