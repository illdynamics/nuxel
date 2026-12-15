#!/bin/bash
# Mock-file tests for the independent trial guard. Never access device sysfs.
#
# Lease is invocation-specific: boot_id, rail, nonce, pid. The guard refuses
# (NO_ACTION, exit 0) when the lease is missing/stale/mismatched, and only
# restores rail + pass-through when the lease proves THIS invocation claimed
# the rail and the supervising pid is dead.
#
# On hosts without /proc (e.g. macOS) the live boot_id is empty and liveness
# cannot be derived; provide TEST_BOOT_ID / GUARD_BOOT_ID and GUARD_PID_ALIVE
# to force deterministic values. The AUTHORITATIVE run happens on the handset
# where /proc/sys/kernel/random/boot_id is present.
set -u
GUARD="$(dirname "$0")/../nuxel_bbd_trial_guard.sh"
FAIL=0

if [ -n "${TEST_BOOT_ID:-}" ]; then
    LIVE="$TEST_BOOT_ID"
else
    LIVE=$(cat /proc/sys/kernel/random/boot_id 2>/dev/null || true)
fi

check() {
    local name="$1" want="$2" got="$3"
    if [ "$want" = "$got" ]; then
        printf 'PASS %s\n' "$name"
    else
        printf 'FAIL %s (want=%s got=%s)\n' "$name" "$want" "$got" >&2
        FAIL=1
    fi
}

# Helper to run the guard and capture exit code, skipping control-node restore
# when there is no real /dev/bbd_control (mock only).
run_guard() {
    local rc=0
    GUARD_RAIL="$r" GUARD_LEASE="$d/lease" GUARD_SKIP_CONTROL=1 \
        "$GUARD" "$@" 2>/dev/null
    rc=$?
    return $rc
}

# --- T1: no lease -> no action (rail untouched, exit 0) ---
d=$(mktemp -d)
r="$d/rail"; echo 1 > "$r"
GUARD_RAIL="$r" GUARD_LEASE="$d/lease" GUARD_BOOT_ID="$LIVE" GUARD_SKIP_CONTROL=1 "$GUARD" 2>/dev/null
check "T1 no-lease leaves rail" "1" "$(cat "$r")"
rm -rf "$d"

# --- T2: stale boot_id -> no action ---
d=$(mktemp -d)
r="$d/rail"; echo 1 > "$r"
printf 'boot_id=deadbeef\nrail=%s\nnonce=n\npid=1\n' "$r" > "$d/lease"
GUARD_RAIL="$r" GUARD_LEASE="$d/lease" GUARD_BOOT_ID="$LIVE" GUARD_SKIP_CONTROL=1 "$GUARD" 2>/dev/null
check "T2 stale-boot leaves rail" "1" "$(cat "$r")"
rm -rf "$d"

if [ -z "$LIVE" ]; then
    printf 'SKIP T3-T10 (no live boot_id on this host; run on Nuxel)\n'
    exit "$FAIL"
fi

# --- T3: lease rail mismatch -> no action ---
d=$(mktemp -d)
r="$d/rail"; echo 1 > "$r"
printf 'boot_id=%s\nrail=/elsewhere\nnonce=n\npid=1\n' "$LIVE" > "$d/lease"
GUARD_RAIL="$r" GUARD_LEASE="$d/lease" GUARD_BOOT_ID="$LIVE" GUARD_SKIP_CONTROL=1 "$GUARD" 2>/dev/null
check "T3 rail-mismatch leaves rail" "1" "$(cat "$r")"
rm -rf "$d"

# --- T4: missing nonce (not invocation-specific) -> no action ---
d=$(mktemp -d)
r="$d/rail"; echo 1 > "$r"
printf 'boot_id=%s\nrail=%s\npid=1\n' "$LIVE" "$r" > "$d/lease"
GUARD_RAIL="$r" GUARD_LEASE="$d/lease" GUARD_BOOT_ID="$LIVE" GUARD_SKIP_CONTROL=1 "$GUARD" 2>/dev/null
check "T4 missing-nonce leaves rail" "1" "$(cat "$r")"
rm -rf "$d"

# --- T5: invocation nonce mismatch -> no action (stale same-boot lease) ---
d=$(mktemp -d)
r="$d/rail"; echo 1 > "$r"
printf 'boot_id=%s\nrail=%s\nnonce=old-invocation\npid=1\n' "$LIVE" "$r" > "$d/lease"
GUARD_RAIL="$r" GUARD_LEASE="$d/lease" GUARD_BOOT_ID="$LIVE" GUARD_NONCE="new-invocation" GUARD_SKIP_CONTROL=1 "$GUARD" 2>/dev/null
check "T5 nonce-mismatch leaves rail" "1" "$(cat "$r")"
check "T5 lease preserved" "exists" "$([ -e "$d/lease" ] && echo exists || echo '')"
rm -rf "$d"

# --- T6: alive pid (subsequent owner still running) -> no action ---
d=$(mktemp -d)
r="$d/rail"; echo 1 > "$r"
printf 'boot_id=%s\nrail=%s\nnonce=n\npid=9\n' "$LIVE" "$r" > "$d/lease"
GUARD_RAIL="$r" GUARD_LEASE="$d/lease" GUARD_BOOT_ID="$LIVE" GUARD_PID_ALIVE=yes GUARD_SKIP_CONTROL=1 "$GUARD" 2>/dev/null
check "T6 alive-pid leaves rail" "1" "$(cat "$r")"
rm -rf "$d"

# --- T7: valid lease + dead pid + rail=1 -> restores to 0 + cleans lease ---
d=$(mktemp -d)
r="$d/rail"; echo 1 > "$r"
printf 'boot_id=%s\nrail=%s\nnonce=n\npid=1\n' "$LIVE" "$r" > "$d/lease"
GUARD_RAIL="$r" GUARD_LEASE="$d/lease" GUARD_BOOT_ID="$LIVE" GUARD_PID_ALIVE=no GUARD_SKIP_CONTROL=1 "$GUARD" 2>/dev/null
check "T7 valid-lease restores" "0" "$(cat "$r")"
check "T7 lease removed" "" "$([ -e "$d/lease" ] && echo exists || echo '')"
rm -rf "$d"

# --- T8: valid lease + rail already 0 -> no write, lease removed ---
d=$(mktemp -d)
r="$d/rail"; echo 0 > "$r"
printf 'boot_id=%s\nrail=%s\nnonce=n\npid=1\n' "$LIVE" "$r" > "$d/lease"
GUARD_RAIL="$r" GUARD_LEASE="$d/lease" GUARD_BOOT_ID="$LIVE" GUARD_PID_ALIVE=no GUARD_SKIP_CONTROL=1 "$GUARD" 2>/dev/null
check "T8 already-zero leaves rail" "0" "$(cat "$r")"
check "T8 lease removed" "" "$([ -e "$d/lease" ] && echo exists || echo '')"
rm -rf "$d"

# --- T9: failed rail write preserves lease and exits 74 ---
# The rail must be READABLE as "1" but UNWRITABLE. On Linux running as root,
# a read-only tmpfs mount is the only portable way to defeat root write
# permission; fall back to chmod for unprivileged hosts.
d=$(mktemp -d)
r="$d/rail"
ro_mount=""
if [ "$(id -u)" = "0" ] && command -v mount >/dev/null 2>&1; then
    ro_mount="$d/romnt"
    mkdir -p "$ro_mount"
    if mount -t tmpfs tmpfs "$ro_mount" 2>/dev/null; then
        echo 1 > "$ro_mount/rail"
        if mount -o remount,ro "$ro_mount" 2>/dev/null; then
            r="$ro_mount/rail"
        fi
    fi
fi
if [ ! -f "$r" ]; then
    echo 1 > "$r"
fi
if [ -z "$ro_mount" ] || [ "$r" != "$ro_mount/rail" ]; then
    chmod 444 "$r"   # unprivileged fallback
fi
printf 'boot_id=%s\nrail=%s\nnonce=n\npid=1\n' "$LIVE" "$r" > "$d/lease"
GUARD_RAIL="$r" GUARD_LEASE="$d/lease" GUARD_BOOT_ID="$LIVE" GUARD_PID_ALIVE=no \
    GUARD_SKIP_CONTROL=1 "$GUARD" 2>/dev/null
rc=$?
check "T9 unwritable-rail exit" "74" "$rc"
check "T9 lease preserved" "exists" "$([ -e "$d/lease" ] && echo exists || echo '')"
check "T9 original rail untouched" "1" "$(cat "$r" 2>/dev/null)"
if [ -n "$ro_mount" ]; then umount "$ro_mount" 2>/dev/null; fi
rm -rf "$d"

# --- T10: pass-through restore failure preserves lease and exits 74 ---
d=$(mktemp -d)
r="$d/rail"; echo 1 > "$r"
printf 'boot_id=%s\nrail=%s\nnonce=n\npid=1\n' "$LIVE" "$r" > "$d/lease"
# Do NOT skip control; point control at an unwritable path to force failure.
GUARD_RAIL="$r" GUARD_LEASE="$d/lease" GUARD_BOOT_ID="$LIVE" GUARD_PID_ALIVE=no \
    GUARD_CONTROL="/nonexistent/bbd_control" "$GUARD" 2>/dev/null
rc=$?
check "T10 passthru-fail exit" "74" "$rc"
check "T10 lease preserved" "exists" "$([ -e "$d/lease" ] && echo exists || echo '')"
rm -rf "$d"

printf 'guard tests done, FAIL=%s\n' "$FAIL"
exit "$FAIL"
