#!/bin/bash
# nuxel_bbd_trial_watchdog.sh — requalified S1/S2 host-side termination watchdog.
#
# Guarantees the shared GNSS rail (GPS_PWR_EN / gpio145) is restored to its
# authorized inactive value (0 = out-low) no matter how the wrapped trial process
# terminates: normal exit, SIGTERM/SIGINT/SIGHUP (terminal loss), hard-deadline
# timeout, or child SIGKILL. The rail restore runs in the EXIT trap on every
# unwinding path that bash can observe.
#
# Signal policy: TERM/INT/HUP received by the wrapper are FORWARDED to the child
# (so terminal loss actually terminates the trial), and the wrapper then reports
# the child's resulting rc. A separate background deadline killer enforces the
# hard wall-clock bound by SIGKILLing the child process group and recording the
# fact in a flag file (no PID-liveness race).
#
# Honest limitations (recorded, not hidden):
#  - If THIS wrapper is SIGKILL -9, no trap runs and the rail stays at its last
#    value. The ONLY true recovery is an operator reboot (auth A5).
#  - The single rail "1" write is the authorized RF energization (auth A1); it is
#    always followed by "0" on any observed exit.
#  - Never writes vdd_mcu_1p8 / mcu_power, never touches MCU_REQ, boot, DTB/DTBO.
#
# Usage: nuxel_bbd_trial_watchdog.sh <trial-command> [args...]
# Env:
#   RAIL=/path/to/GPS_PWR_EN/value   (default .../sec/gps/GPS_PWR_EN/value)
#   DEADLINE_SECS=N                  (default 30; 0 disables hard deadline)
#
# Exit codes: child rc, 124 deadline, 143/130/129 signals forwarded to child.

set -u

RAIL="${RAIL:-/sys/devices/virtual/sec/gps/GPS_PWR_EN/value}"
DEADLINE_SECS="${DEADLINE_SECS:-30}"
FLAG_DIR="$(mktemp -d /tmp/nuxel-wd.XXXXXX 2>/dev/null || echo /tmp)"
DEADLINE_FLAG="$FLAG_DIR/deadline_fired"

rail_state() { cat "$RAIL" 2>/dev/null | tr -d '[:space:]'; }
rail_off()  { printf '0' > "$RAIL" 2>/dev/null || true; }
rail_on()   { printf '1' > "$RAIL" 2>/dev/null || true; }
log()       { printf '[%s] %s\n' "$(date -u +%H:%M:%S)" "$*" >&2; }

CHILD_PID=""
DEADLINE_WATCHER_PID=""

cleanup() {
    local rc=$?
    local before after deadline
    before="$(rail_state)"
    rail_off
    after="$(rail_state)"
    deadline=0
    [ -f "$DEADLINE_FLAG" ] && deadline=1
    log "watchdog: rail before=$before after=$after trial_rc=$rc child=${CHILD_PID:-none} deadline=$deadline"
    if [ "$deadline" = "1" ]; then rc=124; fi
    exit "$rc"
}

trap cleanup EXIT

# Forward TERM/INT/HUP to the child (terminal loss => terminate the trial),
# then remember we were signaled so cleanup can map the final rc correctly.
forward_signal() {
    local sig="$1"
    if [ -n "${CHILD_PID:-}" ] && kill -0 "$CHILD_PID" 2>/dev/null; then
        kill "-$sig" "$CHILD_PID" 2>/dev/null || true
    fi
    # Do NOT exit here; let wait reap the child. The child's rc is authoritative.
}

trap 'forward_signal TERM' TERM
trap 'forward_signal INT' INT
trap 'forward_signal HUP' HUP

deadline_killer() {
    local pid="${1:-}"
    : > "$DEADLINE_FLAG" 2>/dev/null || true
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
        log "watchdog: hard deadline ${DEADLINE_SECS}s exceeded; SIGKILL group of $pid"
        kill -9 "-$pid" 2>/dev/null || kill -9 "$pid" 2>/dev/null || true
    fi
}

main() {
    if [ "$#" -lt 1 ]; then
        log "usage: $0 <trial-command> [args...]"
        exit 64
    fi

    local initial
    initial="$(rail_state)"
    log "watchdog: initial rail=$initial (must be 0)"
    if [ "$initial" != "0" ]; then
        log "watchdog: REFUSING to start: rail not 0 (unexpected pre-existing energization)"
        exit 2
    fi

    if ! rail_on; then
        log "watchdog: rail energization write failed; aborting"
        exit 2
    fi
    local energized
    energized="$(rail_state)"
    log "watchdog: GNSS rail energized -> $energized (RF window open)"
    if [ "$energized" != "1" ]; then
        log "watchdog: rail readback != 1 after write; aborting (fail-closed)"
        exit 2
    fi

    setsid "$@" &
    CHILD_PID=$!
    log "watchdog: trial child pid=$CHILD_PID cmd=$*"

    if [ "$DEADLINE_SECS" -gt 0 ]; then
        ( sleep "$DEADLINE_SECS"; deadline_killer "$CHILD_PID" ) &
        DEADLINE_WATCHER_PID=$!
    fi

    local child_rc=0
    wait "$CHILD_PID"
    child_rc=$?

    if [ -n "$DEADLINE_WATCHER_PID" ]; then
        kill "$DEADLINE_WATCHER_PID" 2>/dev/null || true
        wait "$DEADLINE_WATCHER_PID" 2>/dev/null || true
    fi

    log "watchdog: trial exited rc=$child_rc"
    # If the deadline flag exists, cleanup will map to 124; otherwise report child rc.
    exit "$child_rc"
}

main "$@"
