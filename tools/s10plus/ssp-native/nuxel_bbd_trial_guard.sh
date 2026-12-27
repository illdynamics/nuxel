#!/bin/bash
# Independent on-device rail + BBD pass-through restoration guardian.
#
# Invoked by systemd ExecStopPost (or manually) AFTER the trial cgroup has been
# torn down. It restores the GNSS rail and BBD pass-through to their inactive
# states ONLY when a valid ownership lease written by the supervisor proves
# THIS specific invocation claimed the rail.
#
# Ownership-gating rules (never alter another owner's rail):
#   - No lease file                 -> nothing was claimed; take no action.
#   - lease.boot_id != live boot_id -> stale lease from another boot; no action.
#   - lease.rail   != configured    -> this lease is for another rail; no action.
#   - lease.nonce  empty            -> not an invocation-specific lease; no action.
#   - lease.pid <= 0 / still alive  -> invocation not (yet) torn down; no action.
#   - rail already "0"              -> verify pass-through off, then clean lease.
#   - rail == "1" AND valid lease   -> restore "0", verify readback, then
#                                     restore BBD pass-through, then clean lease.
#
# The guard NEVER writes "1". It never touches vdd_mcu_1p8 / mcu_power.
# On ANY restoration failure the lease is PRESERVED for operator recovery, and
# the guard exits 74 so the unit records a failed stop.
#
# Env:
#   GUARD_RAIL          (default /sys/devices/virtual/sec/gps/GPS_PWR_EN/value)
#   GUARD_LEASE         (default /run/lock/nuxel-bbd-trial.lease)
#   GUARD_CONTROL       (default /dev/bbd_control)
#   GUARD_PASSTHRU_CMD  (default "BBD:PassThru=0")
#   GUARD_BOOT_ID       (optional override; used ONLY by mock tests)
#   GUARD_NONCE         (optional override; used ONLY by mock tests to pin the
#                        expected invocation nonce)
#   GUARD_PID           (optional override; used ONLY by mock tests, or when
#                        /proc is absent)
set -u

RAIL="${GUARD_RAIL:-/sys/devices/virtual/sec/gps/GPS_PWR_EN/value}"
LEASE="${GUARD_LEASE:-/run/lock/nuxel-bbd-trial.lease}"
CONTROL="${GUARD_CONTROL:-/dev/bbd_control}"
PASSTHRU_CMD="${GUARD_PASSTHRU_CMD:-BBD:PassThru=0}"

log() { printf 'guard: %s\n' "$*" >&2; }

# No action (refusal) is NOT an error: exit 0 so systemd does not flag it.
no_action() { log "NO_ACTION: $*"; exit 0; }

# 1. A lease must exist and be readable.
if [ ! -f "$LEASE" ]; then
    no_action "no lease at $LEASE (nothing claimed)"
fi
if [ ! -r "$LEASE" ]; then
    no_action "lease at $LEASE not readable (cannot verify ownership)"
fi

# 2. Parse lease fields (invocation-specific: boot_id, rail, nonce, pid).
lease_boot=$(sed -n 's/^boot_id=//p' "$LEASE" | head -n1)
lease_rail=$(sed -n 's/^rail=//p' "$LEASE" | head -n1)
lease_nonce=$(sed -n 's/^nonce=//p' "$LEASE" | head -n1)
lease_pid=$(sed -n 's/^pid=//p' "$LEASE" | head -n1)

# 3. Invocation-specific lease: nonce and pid must be present.
if [ -z "$lease_nonce" ]; then
    no_action "lease missing nonce (not an invocation-specific lease)"
fi
case "$lease_pid" in
    ''|*[!0-9]*|0|-*) no_action "lease pid '$lease_pid' invalid";;
esac

# 4. Boot id must match (reject stale leases from a prior boot).
if [ -n "${GUARD_BOOT_ID:-}" ]; then
    live_boot="$GUARD_BOOT_ID"
else
    live_boot=$(cat /proc/sys/kernel/random/boot_id 2>/dev/null || true)
fi
if [ -z "$live_boot" ] || [ "$lease_boot" != "$live_boot" ]; then
    no_action "lease boot_id mismatch (lease=$lease_boot live=$live_boot)"
fi

# 5. Lease rail must match configured rail.
if [ "$lease_rail" != "$RAIL" ]; then
    no_action "lease rail $lease_rail != configured $RAIL"
fi

# 6. Pin the specific invocation nonce when provided (mock/authoritative).
if [ -n "${GUARD_NONCE:-}" ] && [ "$lease_nonce" != "$GUARD_NONCE" ]; then
    no_action "lease nonce $lease_nonce != expected $GUARD_NONCE"
fi

# 7. Cgroup quiescence: the owning supervisor pid must be dead before the
#    guardian may claim ownership. A still-alive pid means either the trial is
#    still running or a subsequent owner has overwritten the lease; in both
#    cases restoring now could clobber a live owner.
pid_alive=no
if [ -n "${GUARD_PID_ALIVE:-}" ]; then
    # Mock override: set GUARD_PID_ALIVE=yes|no to force the liveness answer.
    pid_alive="$GUARD_PID_ALIVE"
else
    if [ -d /proc ] && [ -e "/proc/$lease_pid" ]; then
        state=$(awk '{print $3}' "/proc/$lease_pid/stat" 2>/dev/null || true)
        # A zombie (state "Z") is an exited, unreaped process: already dead.
        case "$state" in
            Z) pid_alive=no ;;
            *) pid_alive=yes ;;
        esac
    else
        pid_alive=no
    fi
fi
if [ "$pid_alive" = "yes" ]; then
    no_action "lease pid $lease_pid still alive (trial not torn down)"
fi

# 8. Rail must be readable.
if [ ! -r "$RAIL" ]; then
    no_action "rail $RAIL not readable"
fi
current=$(cat "$RAIL" 2>/dev/null | tr -d '[:space:]')

restore_rail_ok=yes
if [ "$current" != "0" ]; then
    # Rail is nonzero (claimed by this lease): restore it.
    if printf '0' > "$RAIL" 2>/dev/null; then
        after=$(cat "$RAIL" 2>/dev/null | tr -d '[:space:]')
        if [ "$after" = "0" ]; then
            log "rail restored and read back 0"
        else
            log "RAIL RESTORE FAILED: wrote 0 but read back '$after'"
            restore_rail_ok=no
        fi
    else
        log "RAIL RESTORE FAILED: write to $RAIL failed"
        restore_rail_ok=no
    fi
else
    log "rail already 0; no write"
fi

# 9. BBD pass-through restoration (best-effort, independent of rail). Write
#    the inactive control command only when the lease proves THIS invocation
#    claimed it. A write failure does not silently succeed.
passthru_ok=yes
if [ -w "$CONTROL" ] 2>/dev/null; then
    if printf '%s\n' "$PASSTHRU_CMD" > "$CONTROL" 2>/dev/null; then
        log "BBD pass-through restored ($PASSTHRU_CMD)"
    else
        log "PASSTHRU RESTORE FAILED: write to $CONTROL failed"
        passthru_ok=no
    fi
else
    # Control node absent or unwritable: not provable. Treat as failure so the
    # operator is informed, unless explicitly told it is a mock (no control to
    # restore) via GUARD_SKIP_CONTROL=1.
    if [ "${GUARD_SKIP_CONTROL:-0}" = "1" ]; then
        log "no control node to restore (GUARD_SKIP_CONTROL=1)"
        passthru_ok=yes
    else
        log "PASSTHRU RESTORE FAILED: $CONTROL not writable"
        passthru_ok=no
    fi
fi

# 10. Only remove the lease after ALL restoration has succeeded. Preserve it
#     for operator recovery otherwise.
if [ "$restore_rail_ok" = "yes" ] && [ "$passthru_ok" = "yes" ]; then
    rm -f "$LEASE"
    log "cleanup complete; lease removed"
    exit 0
fi
log "RECOVERY INCOMPLETE; lease preserved for operator recovery"
exit 74
