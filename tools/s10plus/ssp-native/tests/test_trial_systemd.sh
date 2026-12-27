#!/bin/bash
# On-device systemd/cgroup containment + cleanup qualification (mock rail only).
#
# Proves that an INDEPENDENT systemd RuntimeMaxSec deadline fires BEFORE a
# deliberately-longer Python supervisor deadline (and even when the supervisor
# is unresponsive), while the ownership-gated ExecStopPost guard restores the
# rail only for a valid invocation.
#
# Key correctness points validated:
#   - Type=exec makes RuntimeMaxSec a genuine runtime deadline (a oneshot would
#     stop immediately after start, making the deadline meaningless).
#   - KillMode=control-group reaps detached descendants from a truly separate
#     session/process group (setsid).
#   - A timeout stop yields unit Result=timeout and an empty cgroup.
#   - A nonzero initial rail (preflight refusal) is NEVER zeroed.
#   - External SIGKILL/SIGTERM (terminal/SSH loss) still triggers guard restore.
#
# Never touches real sysfs: rail/control are disposable mktemp files.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WD="$ROOT/nuxel_bbd_trial_watchdog.sh"
GUARD="$ROOT/nuxel_bbd_trial_guard.sh"
FAIL=0
BOOT_ID_FILE=/proc/sys/kernel/random/boot_id
UNIT=nuxel-bbd-trial-qual

if [ ! -f "$BOOT_ID_FILE" ]; then
    echo "SKIP: no boot_id (not systemd Linux?)"
    exit 0
fi

tmp=$(mktemp -d)
MOCK_RAIL="$tmp/rail"
echo 0 > "$MOCK_RAIL"
LEASE="$tmp/lease"
LOCK="$tmp/lock"
CONTROL="$tmp/control"
MARKER="$tmp/marker"
DESC_PID="$tmp/desc.pid"
echo 0 > "$CONTROL"

check() {
    local name="$1" want="$2" got="$3"
    if [ "$want" = "$got" ]; then
        printf 'PASS %s\n' "$name"
    else
        printf 'FAIL %s (want=%s got=%s)\n' "$name" "$want" "$got" >&2
        FAIL=1
    fi
}

cleanup_unit() {
    rm -f "$LEASE" "$MARKER" "$LOCK" "$DESC_PID" "$tmp/child.sh"
    systemctl reset-failed "$UNIT.service" 2>/dev/null || true
}

trial_child() {
    local mode="$1"
    cat > "$tmp/child.sh" <<CHILD
#!/bin/bash
touch "$MARKER"
case "$1" in
  detach)
    setsid sh -c 'sleep 300' &
    echo \$! > "$DESC_PID"
    ;;
esac
exec sleep 300
CHILD
    chmod +x "$tmp/child.sh"
}

# Launch the transient unit with the given properties; returns the PID of the
# (blocking) systemd-run --wait process.
RUN_LOG="$tmp/sysdrun.log"

launch_unit() {
    local sysd_dl="$1" sup_dl="$2" child_mode="$3"
    systemd-run --wait --collect \
        --unit="$UNIT" \
        --property=KillMode=control-group \
        --property=Type=exec \
        --property=RemainAfterExit=no \
        --property=RuntimeMaxSec="$sysd_dl" \
        --property=TimeoutStopSec=10 \
        --property=SendSIGKILL=yes \
        --property=Environment=RAIL=$MOCK_RAIL \
        --property=Environment=NUXEL_TRIAL_LOCK=$LOCK \
        --property=Environment=NUXEL_TRIAL_LEASE=$LEASE \
        --property=Environment=DEADLINE_SECS=$sup_dl \
        --property=Environment=GUARD_RAIL=$MOCK_RAIL \
        --property=Environment=GUARD_LEASE=$LEASE \
        --property=Environment=GUARD_CONTROL=$CONTROL \
        --property=Environment=GUARD_PASSTHRU_CMD=BBD:PassThru=0 \
        --property=ExecStopPost="$GUARD" \
        "$WD" "$tmp/child.sh" "$child_mode" >"$RUN_LOG" 2>&1
}

# wait_for_start: block until either the marker appears or the unit finishes.
wait_for_start() {
    local i=0
    while [ ! -f "$MARKER" ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done
    [ -f "$MARKER" ]
}

# run_deadline: let RuntimeMaxSec fire on its own (blocking --wait).
run_deadline() {
    local mode="$1" sysd_dl="$2" sup_dl="$3" expect_start="$4"
    trial_child "$mode"
    launch_unit "$sysd_dl" "$sup_dl" "$mode"   # blocks until deadline fires
    local rc=$?
    inspect "$mode" "deadline" "$expect_start"
}

# run_signal: start in background, deliver a signal to the unit, then wait.
run_signal() {
    local mode="$1" sig="$2" expect_start="$3"
    trial_child "$mode"
    launch_unit "20" "15" "$mode" &
    local runpid=$!
    # Wait for the trial to actually start (or for a refusal to exit).
    local i=0
    while [ ! -f "$MARKER" ] && [ $i -lt 50 ]; do
        if ! kill -0 "$runpid" 2>/dev/null; then break; fi
        sleep 0.1; i=$((i+1))
    done
    if kill -0 "$runpid" 2>/dev/null; then
        systemctl kill --signal="$sig" "$UNIT.service" 2>/dev/null || true
    fi
    wait "$runpid" 2>/dev/null
    inspect "$mode" "$sig" "$expect_start"
}

# inspect <child-mode> <label> <expect-start>
inspect() {
    local mode="$1" label="$2" expect_start="$3"
    sleep 0.4   # allow ExecStopPost to finish
    local started=no
    [ -f "$MARKER" ] && started=yes
    check "sysd-$label-$mode trial-started=$expect_start" "$expect_start" "$started"

    local want_rail="0"
    [ "$expect_start" = "no" ] && want_rail="1"
    check "sysd-$label-$mode rail=$want_rail" "$want_rail" \
        "$(cat "$MOCK_RAIL" 2>/dev/null | tr -d '[:space:]')"

    if [ -f "$DESC_PID" ]; then
        local dp
        dp=$(cat "$DESC_PID" 2>/dev/null)
        if [ -n "$dp" ] && kill -0 "$dp" 2>/dev/null; then
            check "sysd-$label-$mode descendant-killed" "yes" "no"
        else
            check "sysd-$label-$mode descendant-killed" "yes" "yes"
        fi
    fi

    local cg="/sys/fs/cgroup/system.slice/$UNIT.service"
    local procs=""
    if [ -f "$cg/cgroup.procs" ]; then
        procs=$(grep -v '^$' "$cg/cgroup.procs" 2>/dev/null | tr -d ' \n')
    fi
    check "sysd-$label-$mode cgroup-empty" "" "$procs"

    if [ "$label" = "deadline" ]; then
        # systemd-run --wait with --collect unloads the unit, so systemctl
        # cannot report the result afterwards. Parse the authoritative
        # "Finished with result:" line emitted by systemd-run itself.
        local result
        result=$(sed -n 's/^[[:space:]]*Finished with result: //p' "$RUN_LOG" \
                 2>/dev/null | tail -n1 | tr -d '')
        check "sysd-deadline-$mode-result-timeout" "timeout" "$result"
    fi

    [ "$expect_start" = "no" ] || echo 0 > "$MOCK_RAIL"
    echo 0 > "$CONTROL"
    cleanup_unit
}

echo "=== systemd containment qualification (mock rail: $MOCK_RAIL) ==="

# Deadline: systemd 6s >> supervisor 120s (systemd must win), stuck child.
run_deadline stuck 6 120 yes
# Deadline: unresponsive supervisor (long deadline), systemd still enforces.
run_deadline sleep 6 120 yes
# External SIGKILL -> cleanup via guard.
run_signal sleep SIGKILL yes
# External SIGTERM (terminal/SSH drop) -> cleanup via guard.
run_signal sleep SIGTERM yes
# Detached descendant (own session) reaped by control-group kill.
run_signal detach SIGTERM yes

echo "=== preflight refusal: nonzero initial rail must NOT be zeroed ==="
echo 1 > "$MOCK_RAIL"
run_signal sleep SIGTERM no

# Cleanup.
rm -rf "$tmp"
printf 'systemd qualification done, FAIL=%s\n' "$FAIL"
exit "$FAIL"
