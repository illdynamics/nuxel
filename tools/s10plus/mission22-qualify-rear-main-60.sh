#!/bin/sh
# Device-side harness. Run only inside an explicitly handed-over maintenance window.
set -eu
[ "${1:-}" = --exclusive-handover ] || { echo 'Requires --exclusive-handover' >&2; exit 2; }
[ "$(cat /sys/module/s5k_cis/parameters/rear_main_60 2>/dev/null)" = Y ] || {
  echo 'Qualified candidate module is not armed' >&2; exit 2;
}
SUBFMT=${SUBFMT:-/root/cam-m07-final/subfmt}
VFMT=${VFMT:-/root/cam-m07-final/vfmt}
RAWCAP=${RAWCAP:-/root/cam-m07-final/rawcap3}
"$SUBFMT" set /dev/v4l-subdev1 4032 2268 0x300a
"$SUBFMT" set /dev/v4l-subdev0 4032 2268 0x300a
"$VFMT" set /dev/video0 4032 2268 BA10
for frames in 1 8 30 120 300; do
  "$RAWCAP" "$frames" 4 /dev/video0 0 0
done
n=0
while [ "$n" -lt 20 ]; do
  "$RAWCAP" 8 4 /dev/video0 0 0
  n=$((n+1))
done
# Approximately one minute at source rate. Check measured cadence and gaps
# from the native tool output before advancing to app and 10-minute gates.
"$RAWCAP" 3600 4 /dev/video0 0 0
