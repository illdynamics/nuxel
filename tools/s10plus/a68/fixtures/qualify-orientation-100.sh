#!/bin/sh
# PERF18W ACTION-06: repeated portrait<->landscape transitions with an app scope.
# Each transition: open Stremio (scope landscape) -> wait landscape -> close ->
# wait portrait.  Measured directly from the daemon status transform.
# Usage: qualify-orientation-100.sh [ssh-target] [transitions]
set -eu
HOST="${1:-nuxel-s10}"
N="${2:-100}"
SCRIPT=$(cat <<'INNER'
TD=/usr/libexec/nuxel/nuxel-orientationd
b() { runuser -u nuxel-bridge -- $TD "$@"; }
export XDG_RUNTIME_DIR=/run/nuxel-wayland WAYLAND_DISPLAY=wayland-0
tr_() { python3 -c 'import json;print(json.load(open("/run/nuxel-orientation/status.json"))["display"]["transform"])'; }
wait_tr() { i=0; while [ $i -lt 75 ]; do [ "$(tr_)" = "$1" ] && return 0; sleep 0.2; i=$((i+1)); done; return 1; }
b set portrait --apply >/dev/null 2>&1
wait_tr normal || true
ok=0; fail=0; t0=$(date +%s)
i=0
while [ $i -lt $N_TRANS ]; do
  i=$((i+1))
  /tmp/ft-build/fake-toplevel Stremio >/dev/null 2>/dev/null & F=$!
  sleep 1
  b app-scope set com.stremio.Stremio landscape --surface Stremio >/dev/null 2>&1
  a=0; wait_tr 270 && a=1
  kill -9 $F 2>/dev/null || true
  r=0; wait_tr normal && r=1
  if [ $a = 1 ] && [ $r = 1 ]; then ok=$((ok+1)); else fail=$((fail+1)); echo "  transition $i FAIL open=$a exit=$r"; fi
  b app-scope cleanup >/dev/null 2>&1 || true
done
t1=$(date +%s)
echo "transitions: $ok ok / $fail fail of $N_TRANS in $((t1-t0))s"
INNER
)
printf '%s\n' "$SCRIPT" | ssh "$HOST" "N_TRANS=$N sh -s"
