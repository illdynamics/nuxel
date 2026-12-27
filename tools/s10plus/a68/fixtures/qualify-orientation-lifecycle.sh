#!/bin/sh
# PERF18W ACTION-02 acceptance table on the live device.
#
# For each previous owner policy (portrait/landscape/reverse-portrait/auto) this
# maps a real xdg-toplevel "Stremio", opens the app scope, verifies the live
# compositor transform, then kills the toplevel (application exit/crash) and
# verifies the previous mode AND transform are restored exactly.
#
# Usage: qualify-orientation-lifecycle.sh [ssh-target]
# No production change; it uses the installed daemon + bridge defaults.
set -eu
HOST="${1:-nuxel-s10}"
ssh "$HOST" '
export XDG_RUNTIME_DIR=/run/nuxel-wayland WAYLAND_DISPLAY=wayland-0
TD=/usr/libexec/nuxel/nuxel-orientationd
bridge() { runuser -u nuxel-bridge -- "$TD" "$@"; }
live() { python3 -c "import json;d=json.load(open(\"/run/nuxel-orientation/status.json\"));print(d[\"mode\"], d[\"display\"][\"transform\"], d[\"effective_orientation\"])"; }
expect() {
  label=$1; want_mode=$2; want_tr=$3
  got=$(live)
  case "$got" in "$want_mode $want_tr "*) echo "  PASS $label -> $got" ;; *)
     echo "  FAIL $label -> $got (wanted $want_mode $want_tr)" ;; esac
}
cleanup() {
  for _ in 1 2 3 4 5; do
    apps=$(python3 -c "import json;print(\" \".join(f[\"app_id\"] for f in json.load(open(\"/var/lib/nuxel/orientation/scopes.json\"))[\"stack\"]))" 2>/dev/null)
    [ -z "$apps" ] && return 0
    for a in $apps; do bridge app-scope release "$a" >/dev/null 2>&1; done
    sleep 0.5
  done
}

/usr/libexec/nuxel/nuxel-orientationd selftest >/dev/null

for spec in "portrait normal 0" "landscape 270 90" "reverse-portrait 180 180" "auto 180 180"; do
  set -- $spec; MODE=$1; TR=$2; EFF=$3
  echo "== previous: $MODE =="
  cleanup; sleep 0.3
  # Settle any in-flight scope release from the previous case before baseline.
  sleep 1.5
  bridge set "$MODE" --apply >/dev/null 2>&1; sleep 0.8
  expect "baseline" "$MODE" "$TR"
  /tmp/ft-build/fake-toplevel Stremio >/dev/null 2>&1 & FT=$!
  sleep 0.8
  bridge app-scope set com.stremio.Stremio landscape --surface Stremio >/dev/null 2>&1
  sleep 1
  expect "stremio open" landscape 270
  kill $FT 2>/dev/null || true
  # Let the compositor tear down the toplevel and the bridge reaper observe it
  # on at least one full 0.75 s poll cycle before evaluating (observed
  # 300-900 ms restore on the S10+).
  sleep 1
  # The bridge reaper sees the toplevel vanish within one 0.75 s tick; the
  # scope release + transform verification then runs (measured 300-900 ms on
  # the S10+).  Poll instead of a fixed sleep.
  i=0
  while [ $i -lt 120 ]; do
    case "$(live)" in "$MODE $TR "*) break ;; esac
    sleep 0.2; i=$((i+1))
  done
  expect "after exit" "$MODE" "$TR"
  echo
done
cleanup
echo "-- final cleanup stack --"
python3 -c "import json;print(json.load(open(\"/var/lib/nuxel/orientation/scopes.json\"))[\"stack\"])"
'
