#!/bin/bash
# Test the requalified S1/S2 trial watchdog against its mandatory properties.
# The trial child runs `sleep 90` under a distinct marker so tests can target it
# precisely (and never the deadline-watcher subshell).
set -u

WD="$(cd "$(dirname "$0")/.." && pwd)/nuxel_bbd_trial_watchdog.sh"
TMP="$(mktemp -d /tmp/nuxel-wd-test.XXXXXX)"
RAIL_FILE="$TMP/rail"
PASS=0; FAIL=0
MARKER="nuxel_wd_trial_sleep"

setup_rail() { printf '0' > "$RAIL_FILE"; }
rail_val() { cat "$RAIL_FILE"; }
declare_ok()   { PASS=$((PASS+1)); echo "PASS $1"; }
declare_fail() { FAIL=$((FAIL+1)); echo "FAIL $1: $2"; }
check_rail0() {
  local label="$1" want_rc="$2" got_rc="$3"
  local rv; rv="$(rail_val)"
  if [ "$rv" = "0" ]; then
    if [ "$want_rc" = "$got_rc" ]; then declare_ok "$label (rail=0 rc=$got_rc)";
    else declare_fail "$label" "rail=0 but rc=$got_rc (want $want_rc)"; fi
  else declare_fail "$label" "rail=$rv (want 0)"; fi
}
# Launch watchdog with a child that sleeps under the marker.
launch() { RAIL="$RAIL_FILE" DEADLINE_SECS="$1" "$WD" bash -c "exec -a $MARKER sleep 90" >/dev/null 2>&1 & }
marker_pid() { pgrep -f "$MARKER" | head -1; }
kill_marker() { local m; m="$(marker_pid)"; [ -n "$m" ] && kill "$1" "$m" 2>/dev/null || true; }

# W1: normal non-zero child exit -> rail 0, exit = child rc (7)
setup_rail
RAIL="$RAIL_FILE" DEADLINE_SECS=5 "$WD" sh -c 'exit 7' >/dev/null 2>&1
check_rail0 "W1-nonzero-child-exit" 7 "$?"

# W1b: child success exit 0 -> rail 0
setup_rail
RAIL="$RAIL_FILE" DEADLINE_SECS=5 "$WD" sh -c 'exit 0' >/dev/null 2>&1
check_rail0 "W1b-child-success" 0 "$?"

# W2: SIGTERM to the child -> rail 0, exit 143
setup_rail
launch 15
wdp=$!
sleep 1
kill_marker -TERM
wait "$wdp" 2>/dev/null
check_rail0 "W2-sigterm-child" 143 "$?"

# W3: SIGINT to wrapper -> rail 0, exit 130
setup_rail
launch 15
wdp=$!
sleep 0.3
kill -INT "$wdp" 2>/dev/null
wait "$wdp" 2>/dev/null
check_rail0 "W3-sigint-ctrl-c" 130 "$?"

# W4: hard deadline exceeded -> child SIGKILLed, rail 0, exit 124
setup_rail
launch 1
wdp=$!
start=$(date +%s)
wait "$wdp" 2>/dev/null
rc=$?
elapsed=$(( $(date +%s) - start ))
if [ "$rc" = "124" ] && [ "$elapsed" -le 6 ]; then
  rv=$(rail_val)
  if [ "$rv" = "0" ]; then declare_ok "W4-deadline-kill (rail=0 rc=124 in ${elapsed}s)";
  else declare_fail "W4" "rail=$rv"; fi
else
  declare_fail "W4" "rc=$rc elapsed=$elapsed (want 124 <=6s)"
fi

# W5: child SIGKILL -9 (crash, skipping its own cleanup) -> WATCHDOG restores rail
setup_rail
launch 15
wdp=$!
sleep 1
kill_marker -9
wait "$wdp" 2>/dev/null
check_rail0 "W5-sigkill-child" 137 "$?"

# W6b: rail precondition guard refuses non-zero initial rail
setup_rail
printf '1' > "$RAIL_FILE"
RAIL="$RAIL_FILE" DEADLINE_SECS=5 "$WD" sh -c 'exit 0' >/dev/null 2>&1
if [ "$?" = "2" ]; then declare_ok "W6b-refuse-nonzero-initial-rail (rc=2)";
else declare_fail "W6b" "rc=$? (want 2)"; fi

echo
echo "RESULT: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ] && exit 0 || exit 1
