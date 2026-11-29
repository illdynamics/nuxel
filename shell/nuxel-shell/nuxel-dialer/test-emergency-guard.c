/* SPDX-License-Identifier: GPL-2.0-only
 *
 * test-emergency-guard.c — offline check of the Phone app's emergency-number
 * refusal. The guard is local and pure: no SIP/SMS is constructed, so nothing
 * here can reach any network.
 */
#include <stdio.h>
int nuxel_phone_is_emergency(const char *number);

int main(void)
{
    static const char *const refuse[] = { "112", "911", "999", "110", "118",
                                          "000", "+31112", "0031112", "+44999" };
    static const char *const allow[] = { "0612345678", "+31611234567",
                                         "31699999999", "+14155550123" };
    for (unsigned i = 0; i < sizeof refuse / sizeof refuse[0]; i++)
        if (!nuxel_phone_is_emergency(refuse[i])) {
            printf("FAIL: %s should be refused\n", refuse[i]);
            return 1;
        }
    for (unsigned i = 0; i < sizeof allow / sizeof allow[0]; i++)
        if (nuxel_phone_is_emergency(allow[i])) {
            printf("FAIL: %s must stay dialable\n", allow[i]);
            return 1;
        }
    printf("Phone emergency-number guard: PASS (refused locally, zero packets)\n");
    return 0;
}
