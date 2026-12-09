#!/bin/sh
# On-device loop for qualify-orientation-device.sh.  N = iterations.
TD=/usr/libexec/nuxel/nuxel-orientationd
b() { runuser -u nuxel-bridge -- "$TD" "$@"; }
export XDG_RUNTIME_DIR=/run/nuxel-wayland WAYLAND_DISPLAY=wayland-0
tr_() { python3 -c 'import json;print(json.load(open("/run/nuxel-orientation/status.json"))["display"]["transform"])'; }
wait_tr() { i=0; while [ $i -lt 100 ]; do [ "$(tr_)" = "$1" ] && return 0; sleep 0.15; i=$((i+1)); done; return 1; }
stack_() { python3 -c 'import json;print(len(json.load(open("/var/lib/nuxel/orientation/scopes.json"))["stack"]))'; }

pkill -f /tmp/ft-build/fake-toplevel 2>/dev/null || true
b app-scope cleanup >/dev/null 2>&1
b set portrait --apply >/dev/null 2>&1
wait_tr normal || true

ok=0; bad_open=0; bad_exit=0; t0=$(date +%s); i=0
while [ "$i" -lt "${N:-100}" ]; do
  i=$((i+1))
  /tmp/ft-build/fake-toplevel Stremio >/dev/null 2>/dev/null & F=$!
  sleep 0.7
  b app-scope set com.stremio.Stremio landscape --surface Stremio >/dev/null 2>&1
  if wait_tr 270; then :; else bad_open=$((bad_open+1)); echo "TRANS $i BAD_OPEN stack=$(stack_)" ; fi
  kill -9 $F 2>/dev/null || true
  if wait_tr normal; then :; else
    bad_exit=$((bad_exit+1))
    echo "TRANS $i BAD_EXIT stack=$(stack_) transform=$(tr_)"
    for k in 1 2 3 4 5 6; do sleep 0.5; echo "  +$((k*500))ms stack=$(stack_) transform=$(tr_)"; done
    # recover deterministically before the next iteration
    b app-scope cleanup >/dev/null 2>&1
    b set portrait --apply >/dev/null 2>&1
    wait_tr normal || true
  fi
  if [ "$(stack_)" -gt 0 ]; then b app-scope cleanup >/dev/null 2>&1; fi
  ok=$((ok+1))
done
t1=$(date +%s)
echo "RESULT total=${N:-100} bad_open=$bad_open bad_exit=$bad_exit in $((t1-t0))s"
