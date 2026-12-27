/* SPDX-License-Identifier: Apache-2.0
 * Offline ABI + semantic checks for the Bionic property-service stub
 * (tools/fingerprint/teecompat/propcore.c). These fixtures never reach the
 * TEE, a real property service, or any credential. The struct layout and the
 * SET-frame validation are the only things exercised here.
 */
#define main propcore_main
#include "../../tools/fingerprint/teecompat/propcore.c"
#undef main

#include <assert.h>

int main(void)
{
    /* The socket protocol frame is cmd(4) + name(32) + value(92): NO serial
     * field. Regressing to a serial-bearing struct shifts every read by four
     * bytes and mangles property names (observed as "or.tzdaemon" instead of
     * "vendor.tzdaemon"). */
    assert(sizeof(struct prop_msg) == 128);
    assert(sizeof(struct prop_msg) == sizeof(uint32_t) + PROP_NAME_MAX + PROP_VALUE_MAX);

    /* A well-formed SET frame for a legitimate vendor property is accepted. */
    struct prop_msg ok;
    memset(&ok, 0, sizeof ok);
    ok.cmd = PROP_MSG_SETPROP;
    strcpy(ok.name, "vendor.tzdaemon");
    strcpy(ok.value, "Ready");
    char nm[PROP_NAME_MAX] = {0}, vl[PROP_VALUE_MAX] = {0};
    assert(validate_set(&ok, nm, vl) == 0);
    assert(strcmp(nm, "vendor.tzdaemon") == 0);
    assert(strcmp(vl, "Ready") == 0);

    /* An empty name is not a property. */
    memset(&ok, 0, sizeof ok);
    ok.cmd = PROP_MSG_SETPROP;
    assert(validate_set(&ok, nm, vl) != 0);

    /* An unknown command id is rejected, never acknowledged. */
    memset(&ok, 0, sizeof ok);
    ok.cmd = 0xdeadbeefu;
    strcpy(ok.name, "vendor.tzdaemon");
    strcpy(ok.value, "Ready");
    assert(validate_set(&ok, nm, vl) != 0);

    /* The second legitimate SET command form is also accepted. */
    memset(&ok, 0, sizeof ok);
    ok.cmd = PROP_MSG_SETPROP2;
    strcpy(ok.name, "vendor.tzts_daemon");
    strcpy(ok.value, "Ready");
    assert(validate_set(&ok, nm, vl) == 0);
    assert(strcmp(nm, "vendor.tzts_daemon") == 0);

    return 0;
}
