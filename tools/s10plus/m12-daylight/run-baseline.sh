#!/bin/bash
# Mission 12 daylight baseline: RAW capture per role under the guarded runtime lease.
set -u
RT=/usr/lib/nuxel/nuxel-camera-runtime
OUT=/root/m12dl
mkdir -p "$OUT"
cap() { # role dev w h sensor exp gain frames tag
  local role=$1 dev=$2 w=$3 h=$4 sensor=$5 exp=${6:--1} gain=${7:--1} frames=${8:-8} tag=${9:-}
  echo "=== $role ($sensor $dev ${w}x${h}) exp=$exp gain=$gain frames=$frames ==="
  "$RT" --switch "$role" --command /root/m12dl/cap "$dev" "$w" "$h" "$frames" "$OUT/${tag:-$role}" "auto:$sensor" "$exp" "$gain"
  echo "rc=$?"
}
cap rear_main   /dev/video0 2016 1512 s5k2l4 -1 -1 8 rear_main
cap rear_wide   /dev/video1 2304 1728 s5k3p9 -1 -1 8 rear_wide
cap rear_tele   /dev/video2 2016 1512 s5k3m3 -1 -1 8 rear_tele
cap front_main  /dev/video2 1824 1368 s5k3j1 -1 -1 8 front_main
cap front_aux   /dev/video3 3104 2326 s5k4ha -1 -1 8 front_aux
echo ALLDONE
