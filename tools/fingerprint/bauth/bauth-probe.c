/* SPDX-License-Identifier: GPL-2.0-only
 * Non-mutating BAuth fingerprint-TA diagnostic probe.
 *
 * Opens a full fingerprint-TA session, then issues ONLY the Prepare command
 * (control handshake, no enrollment/identification/storage mutation). Reports
 * both the transport result and the TA's application-level status from the TCI
 * output region. Neither is a biometric match and must never be reported as
 * one.
 */
#include "bauth.h"
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv)
{
    bauth_session bs;
    uint32_t origin = 0;
    uint32_t opcode = 0;
    if (argc > 1)
        opcode = (uint32_t)strtoul(argv[1], NULL, 0);

    tg_result r = bauth_open(&bs, &origin);
    printf("bauth_open result=0x%08x origin=%u\n", r, origin);
    if (r != TG_SUCCESS)
        return 1;

    bauth_result res = {0};
    uint32_t out_len = 0;
    r = bauth_invoke_result(&bs, BAUTH_CMD_PREPARE, opcode, NULL, 0,
        NULL, &out_len, &res, &origin);
    printf("bauth_prepare(opcode=0x%x) result=0x%08x origin=%u\n", opcode, r, origin);
    printf("BAUTH TA status=0x%08x (%d) out1=0x%08x out2=0x%08x status2=0x%08x data_len=%u\n",
        res.status, res.status, res.out1, res.out2, res.status2, res.data_len);

    bauth_close(&bs);
    return 0;
}
