#!/bin/sh
# Serial, checkpointed five-eye endurance on the installed native artifacts.
set -eu
dir=${NUXEL_FINAL_QUAL_DIR:-/root/cam-m12-final/qual-final}
mkdir -p "$dir"
cd "$dir"
cat /proc/sys/kernel/random/boot_id > boot-id.txt
uname -a > uname.txt
sha256sum /usr/libexec/nuxel/nuxel-isp /usr/lib64/libnuxelisp.so \
  /usr/lib/nuxel/nuxel-camera-runtime /etc/nuxel/camera/runtime-approved.json \
  /etc/nuxel/camera/calibration/*.json > installed-sha256.txt
sample_health() {
  date -Is
  grep -E '^(MemAvailable|MemFree|CmaFree|CmaTotal):' /proc/meminfo
  ps -eo pid,comm,%cpu,rss --sort=-%cpu | head -8
  for zone in /sys/class/thermal/thermal_zone*/temp; do
    [ -f "$zone" ] && printf '%s %s\n' "$zone" "$(cat "$zone")"
  done
}
sample_health > "$dir/health-before.log"
dmesg > "$dir/dmesg-before.log"
(while :; do sample_health; sleep 15; done) > "$dir/health-during.log" &
sampler=$!
trap 'kill "$sampler" 2>/dev/null || true; sleep 3; sample_health > "$dir/health-after.log"; dmesg > "$dir/dmesg-after.log"' EXIT HUP INT TERM
for role in rear_main rear_wide rear_tele front_main front_aux; do
  output="$dir/${role}-600.json"
  test ! -e "$output"
  NUXEL_QUAL_OUTPUT="$output" python3 "$dir/qualsensor-rel.py" "$role" 600 0 \
    > "$dir/${role}-600.log" 2>&1
  python3 - "$output" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
assert d['complete'] and len(d['results'])==1 and d['results'][0]['ok'], sys.argv[1]
PY
done
