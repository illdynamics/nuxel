#!/bin/sh
# Exercise the same paged FSM as the phone without invoking system actions.
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cc -std=gnu11 -DNUXEL_FSM_MAIN -DNUXEL_PAGED_MENU -x c ../a34/nuxel-button-fsm.h -o "$tmp/sim"
"$tmp/sim" >"$tmp/results" <<'TRACE'
cfg repeat=1
100 key power 0
200 key power 1
2300 tick
2350 key volume_up 1
2400 key power 0
3100 tick
3200 key volume_up 0
3300 key power 1
3400 key power 0
3500 key volume_down 1
3600 key volume_down 0
3700 key volume_up 1
3800 key volume_up 0
3900 key power 1
4000 key power 0
4100 key power 1
4200 key power 0
4300 key volume_down 1
4400 key volume_down 0
4600 key power 1
6700 key power 0
23000 tick
TRACE
sed -n 's/^ACTION .* name=//p' "$tmp/results" >"$tmp/actions"
diff -u - "$tmp/actions" <<'EXPECTED'
menu-open
menu-move-up
menu-open
menu-move-down
menu-move-up
menu-open
menu-select:cancel
menu-close
volume-down
menu-open
menu-close-timeout
EXPECTED
grep 'menu_open=0' "$tmp/results"
