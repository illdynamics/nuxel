#!/bin/sh
# PERF18W ACTION-02 soak: repeated clean open/close and crash cycles.
# Usage: qualify-orientation-soak.sh [ssh-target] [clean-cycles]
set -eu
HOST="${1:-nuxel-s10}"
CYCLES="${2:-25}"
SCRIPT=$(cat <<'INNER'
TD=/usr/libexec/nuxel/nuxel-orientationd
b() { runuser -u nuxel-bridge -- $TD "$@"; }
export XDG_RUNTIME_DIR=/run/nuxel-wayland WAYLAND_DISPLAY=wayland-0
tr_() { python3 -c 'import json;print(json.load(open("/run/nuxel-orientation/status.json"))["display"]["transform"])'; }
wait_tr() { k=0; while [ $k -lt 100 ]; do [ "$(tr_)" = "$1" ] && return 0; sleep 0.2; k=$((k+1)); done; return 1; }
stack_() { python3 -c 'import json;print(len(json.load(open("/var/lib/nuxel/orientation/scopes.json"))["stack"]))'; }

pkill -f /tmp/ft-build/fake-toplevel 2>/dev/null || true
b app-scope cleanup >/dev/null 2>&1
b set portrait --apply >/dev/null 2>&1
wait_tr normal || true

ok=0; fail=0; n=0
while [ $n -lt $CYCLES ]; do
  n=$((n+1))
  /tmp/ft-build/fake-toplevel Stremio >/dev/null 2>/dev/null & F=$!
  sleep 0.9
  b app-scope set com.stremio.Stremio landscape --surface Stremio >/dev/null 2>&1
  a=0; wait_tr 270 && a=1
  kill -9 $F 2>/dev/null || true
  r=0; wait_tr normal && r=1
  s=$(stack_)
  if [ $a = 1 ] && [ $r = 1 ] && [ $s = 0 ]; then ok=$((ok+1)); else fail=$((fail+1)); echo "  clean $n FAIL open=$a restore=$r stack=$s"; fi
  [ "$s" != 0 ] && { b app-scope cleanup >/dev/null 2>&1; b set portrait --apply >/dev/null 2>&1; wait_tr normal || true; }
  # Real users reopen an app after it has closed; give the owner policy a
  # settle window so the next claim captures the true pre-app state.
  sleep 1.0
done
echo "clean cycles: $ok ok / $fail fail of $CYCLES"

ok=0; fail=0; n=0
while [ $n -lt 5 ]; do
  n=$((n+1))
  /tmp/ft-build/fake-toplevel Stremio >/dev/null 2>/dev/null & F=$!
  sleep 0.9
  b app-scope set com.stremio.Stremio landscape --surface Stremio >/dev/null 2>&1
  wait_tr 270 || true
  kill -9 $F 2>/dev/null || true
  r=0; wait_tr normal && r=1
  s=$(stack_)
  if [ $r = 1 ] && [ $s = 0 ]; then ok=$((ok+1)); else fail=$((fail+1)); echo "  crash $n FAIL restore=$r stack=$s"; fi
  [ "$s" != 0 ] && { b app-scope cleanup >/dev/null 2>&1; b set portrait --apply >/dev/null 2>&1; wait_tr normal || true; }
done
echo "crash cycles: $ok restored / $fail stuck of 5"

# Direct switch between two landscape apps must not bounce through portrait.
b set portrait --apply >/dev/null 2>&1; wait_tr normal || true
/tmp/ft-build/fake-toplevel Stremio >/dev/null 2>/dev/null & A=$!; sleep 0.8
b app-scope set com.stremio.Stremio landscape --surface Stremio >/dev/null 2>&1; wait_tr 270 || true
/tmp/ft-build/fake-toplevel Doom >/dev/null 2>/dev/null & B=$!; sleep 0.8
b app-scope set org.nuxel.Doom landscape --surface Doom >/dev/null 2>&1
wait_tr 270 && echo "switch: stayed landscape" || echo "switch: FAIL"
kill $A $B 2>/dev/null || true
wait_tr normal && echo "switch exit: restored portrait" || { echo "switch exit: FAIL"; b app-scope cleanup >/dev/null 2>&1; }
echo "final stack: $(stack_)"
INNER
)
printf '%s\n' "$SCRIPT" | ssh "$HOST" "CYCLES=$CYCLES sh -s"
