/* SPDX-License-Identifier: GPL-2.0-only */
#include "status_boot_poll.h"
#include <assert.h>
#include <stdio.h>

int main(void)
{
    struct status_boot_poll p;
    status_boot_poll_init(&p, 100, true);
    /* Preserve all 11 queries and their intra-sweep spacing. */
    uint64_t now = 100;
    for (unsigned round = 0; round < 4; ++round) {
        for (unsigned q = 0; q < 11; ++q) {
            unsigned next = (q + 1) % 11;
            status_boot_poll_observe(&p, now, true, false);
            unsigned delay = status_boot_poll_delay(&p, now, next);
            assert(delay == (next ? 1000u : (round < 3 ? 5000u : 60000u)));
            now += delay;
        }
        if (round < 3) assert(now == 100u + (round + 1u) * 15000u);
    }
    assert(p.remaining == 0);
    status_boot_poll_init(&p, 100, false);
    assert(status_boot_poll_delay(&p, 10100, 0) == 60000);
    status_boot_poll_init(&p, 100, true);
    status_boot_poll_observe(&p, 200, true, true);
    status_boot_poll_observe(&p, 300, true, false);
    assert(status_boot_poll_delay(&p, 10100, 0) == 60000);
    status_boot_poll_init(&p, 100, true);
    status_boot_poll_observe(&p, 200, false, false);
    status_boot_poll_observe(&p, 300, true, false);
    assert(status_boot_poll_delay(&p, 10100, 0) == 60000);
    status_boot_poll_init(&p, 100, true);
    assert(status_boot_poll_delay(&p, 60099, 0) == 5000);
    assert(status_boot_poll_delay(&p, 60100, 0) == 60000);
    assert(status_boot_poll_delay(&p, 60101, 2) == 1000);
    assert(p.remaining == 0);
    puts("PASS: startup status sweep cadence, budget, expiry, ready and disabled gates");
    return 0;
}
