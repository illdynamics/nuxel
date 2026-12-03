/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef NUXEL_STATUS_BOOT_POLL_H
#define NUXEL_STATUS_BOOT_POLL_H

#include <stdbool.h>
#include <stdint.h>

/* Startup-only adjustment to the existing read-only status sweep. */
#define STATUS_BOOT_WINDOW_MS 60000u
#define STATUS_BOOT_FAST_WRAPS 3u
#define STATUS_BOOT_WRAP_DELAY_MS 5000u
#define STATUS_NORMAL_STEP_MS 1000u
#define STATUS_NORMAL_WRAP_MS 60000u

struct status_boot_poll {
    uint64_t deadline_ms;
    unsigned remaining;
};

static inline void status_boot_poll_init(struct status_boot_poll *p,
                                         uint64_t now, bool enabled)
{
    p->deadline_ms = now + STATUS_BOOT_WINDOW_MS;
    p->remaining = enabled ? STATUS_BOOT_FAST_WRAPS : 0;
}

/* Once ready, disabled or expired, never rearm on a CP flap or user action. */
static inline void status_boot_poll_observe(struct status_boot_poll *p,
                                            uint64_t now, bool mobile_enabled,
                                            bool sim_ready)
{
    if (!mobile_enabled || sim_ready || now >= p->deadline_ms)
        p->remaining = 0;
}

/* Called only after a successful existing status write and cursor advance. */
static inline unsigned status_boot_poll_delay(struct status_boot_poll *p,
                                              uint64_t now, unsigned next_query)
{
    if (now >= p->deadline_ms) p->remaining = 0;
    if (next_query) return STATUS_NORMAL_STEP_MS;
    if (p->remaining) {
        --p->remaining;
        return STATUS_BOOT_WRAP_DELAY_MS;
    }
    return STATUS_NORMAL_WRAP_MS;
}
#endif
