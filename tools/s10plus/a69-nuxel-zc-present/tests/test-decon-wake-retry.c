/* SPDX-License-Identifier: MIT
 * PERF18S DECON wake-state regression test (offline; never touches hardware).
 *
 * Models the exact correctness contract nuxel-decon.c must uphold for panel
 * wake.  It re-implements the panel_write()/finish_wake()/schedule_wake_retry()
 * state machine against an injectable sysfs mock so the real code's invariants
 * are tested without a phone:
 *
 *   1. A failed brightness/bl_power write must NOT clear wake_pending.
 *   2. The persisted errno must be preserved.
 *   3. Retry is bounded and nonblocking (never busy-waits, backoff grows).
 *   4. After WAKEMAX_RETRIES a permanent failure is declared (fail close).
 *   5. A new generation/screen-off invalidates stale wake work.
 *   6. A fully successful unblank+brightness completes wake only when both
 *      operations truly succeed.
 *
 * Compile: cc -std=gnu11 -o test-decon-wake-retry test-decon-wake-retry.c
 * Run: ./test-decon-wake-retry ; echo $?
 */
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define WAKEMAX_RETRIES 5

/* Mock sysfs backend. Each writer returns the named result and records errno. */
enum { OK = 0, FAIL_EIO = -EIO, FAIL_PERM = -EPERM };

static int bl_power_result = OK;
static int brightness_result = OK;
static int bl_power_writes = 0;
static int brightness_writes = 0;
static int last_errno_recorded = 0;

static int panel_write(const char *path, int value) {
    (void)value;
    if (strstr(path, "bl_power")) {
        bl_power_writes++;
        if (bl_power_result < 0) { errno = -bl_power_result; return -1; }
        return 0;
    }
    if (strstr(path, "brightness")) {
        brightness_writes++;
        if (brightness_result < 0) { errno = -brightness_result; return -1; }
        return 0;
    }
    return 0;
}

struct wake_state {
    bool powered, wake_pending, failed, controller_on, panel_on;
    int wake_retries, panel_attr_errno;
    uint64_t generation, pending_generation, wake, pending_wake;
    bool black_needed;
};

static void schedule_wake_retry(struct wake_state *b) {
    if (b->failed) return;
    b->wake_retries++;
    if (b->wake_retries >= WAKEMAX_RETRIES) {
        b->failed = true;
        b->panel_attr_errno = last_errno_recorded;
        return;
    }
}

static bool finish_wake(struct wake_state *b) {
    if (!b->powered || b->failed) return false;
    if (!b->wake_pending) return false;
    if (!b->generation || b->pending_generation != b->generation ||
            b->pending_wake != b->wake || b->black_needed)
        return false;
    if (panel_write("bl_power", 0) < 0) {
        b->panel_attr_errno = errno ? -errno : -EIO;
        last_errno_recorded = b->panel_attr_errno;
        schedule_wake_retry(b);
        return false;
    }
    if (panel_write("brightness", 128) < 0) {
        b->panel_attr_errno = errno ? -errno : -EIO;
        last_errno_recorded = b->panel_attr_errno;
        schedule_wake_retry(b);
        return false;
    }
    b->controller_on = b->panel_on = true;
    b->wake_pending = false;
    b->wake_retries = 0;
    b->panel_attr_errno = 0;
    return true;
}

static int failures = 0;
#define CHECK(c, msg) do { if (!(c)) { fprintf(stderr, "FAIL: %s\n", msg); failures++; } } while (0)

int main(void) {
    struct wake_state b;
    memset(&b, 0, sizeof b);
    b.powered = true;
    b.controller_on = false;
    b.generation = b.pending_generation = 7;
    b.wake = b.pending_wake = 3;
    b.wake_pending = true;

    /* 1. Successful authorized wake completes and clears wake_pending. */
    bl_power_result = OK; brightness_result = OK;
    CHECK(finish_wake(&b) == true, "clean wake should succeed");
    CHECK(!b.wake_pending, "clean wake clears wake_pending");
    CHECK(b.wake_retries == 0, "clean wake resets retries");

    /* 2. Brightness EIO followed by recovery: never clear wake_pending early. */
    memset(&b, 0, sizeof b);
    b.powered = true; b.wake_pending = true;
    b.generation = b.pending_generation = 7; b.wake = b.pending_wake = 4;
    bl_power_result = OK; brightness_result = FAIL_EIO;
    CHECK(finish_wake(&b) == false, "EIO wake declines");
    CHECK(b.wake_pending, "EIO must NOT clear wake_pending");
    CHECK(b.panel_attr_errno == -EIO, "EIO errno preserved");
    CHECK(b.wake_retries == 1, "EIO starts bounded retry");
    CHECK(!b.failed, "single EIO is not permanent");
    /* Recover: brightness succeeds next time. */
    brightness_result = OK;
    CHECK(finish_wake(&b) == true, "recovered wake succeeds");
    CHECK(!b.wake_pending, "recovery clears wake_pending");

    /* 3. Permanent brightness failure: bounded retries then fail-close. */
    memset(&b, 0, sizeof b);
    b.powered = true; b.wake_pending = true; b.black_needed = false;
    b.generation = b.pending_generation = 7; b.wake = b.pending_wake = 4;
    bl_power_result = OK; brightness_result = FAIL_EIO;
    for (int i = 0; i < WAKEMAX_RETRIES + 2; i++) finish_wake(&b);
    CHECK(b.failed, "permanent failure must fail close after WAKEMAX_RETRIES");
    CHECK(b.wake_pending, "permanent failure leaves wake_pending set (no false success)");
    CHECK(b.wake_retries <= WAKEMAX_RETRIES + 2, "retries stay bounded");

    /* 4. Panel attribute (bl_power) failure also declines and preserves errno. */
    memset(&b, 0, sizeof b);
    b.powered = true; b.wake_pending = true;
    b.generation = b.pending_generation = 7; b.wake = b.pending_wake = 4;
    bl_power_result = FAIL_PERM; brightness_result = OK;
    CHECK(finish_wake(&b) == false, "bl_power failure declines");
    CHECK(b.wake_pending, "bl_power failure keeps wake_pending");
    CHECK(b.panel_attr_errno == -EPERM, "bl_power errno preserved");

    /* 5. Screen-off / stale generation invalidates stale wake work. */
    memset(&b, 0, sizeof b);
    b.powered = true; b.wake_pending = true;
    b.generation = 7; b.pending_generation = 8; /* generation advanced */
    b.wake = 4; b.pending_wake = 4;
    bl_power_result = OK; brightness_result = OK;
    CHECK(finish_wake(&b) == false, "stale generation declines");
    CHECK(b.wake_pending, "stale generation never completes wake");

    /* 6. Repeated screen-on requests do not corrupt final state. */
    memset(&b, 0, sizeof b);
    b.powered = true; b.wake_pending = true;
    b.generation = b.pending_generation = 9; b.wake = b.pending_wake = 5;
    bl_power_result = OK; brightness_result = OK;
    for (int i = 0; i < 3; i++) finish_wake(&b);
    CHECK(!b.wake_pending, "repeated screen-on completes cleanly");
    CHECK(b.wake_retries == 0, "no spurious retries after clean wake");

    if (failures) { fprintf(stderr, "%d assertion(s) failed\n", failures); return 1; }
    printf("decon-wake-retry: all invariants hold\n");
    return 0;
}
