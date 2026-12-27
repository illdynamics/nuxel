#!/usr/bin/env bash
# One authorized camera transport at a time; run on beyond2lte as root.
set -u
mode=${1:-}
case "$mode" in nv12) count=19000; limit=720;; dma) count=36500; limit=680;; *) echo 'usage: mission21-r8-endurance.sh nv12|dma' >&2; exit 2;; esac
[[ $(tr -d '\0' </proc/device-tree/model) == *BEYOND2LTE* ]] || exit 2
bat=$(cat /sys/class/power_supply/*/capacity 2>/dev/null | head -1)
status=$(cat /sys/class/power_supply/*/status 2>/dev/null | head -1)
if (( bat < 40 )) || [[ $status != Charging ]]; then
  echo "battery reserve inadequate: ${bat}% ${status}" >&2; exit 3
fi
[[ $(systemctl is-active nuxel-camera-provider) == active ]] || exit 3
user_pw() { runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
  PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland "$@"; }
node=$(user_pw pw-dump | python3 -c '
import json,sys
d=json.load(sys.stdin)
n=[o["id"] for o in d if o.get("type")=="PipeWire:Interface:Node"
   and o.get("info",{}).get("props",{}).get("node.name")=="org.nuxel.Camera.main"]
if len(n)!=1: sys.exit("camera node ambiguous")
print(n[0])') || exit 3
out=/root/m21-r8-endurance-${mode}-$(date +%Y%m%dT%H%M%S)
mkdir -m 700 "$out"
date --iso-8601=seconds > "$out/start.txt"
printf 'boot=%s isp=%s node=%s mode=%s count=%s battery=%s status=%s\n' \
  "$(cat /proc/sys/kernel/random/boot_id)" \
  "$(sha256sum /usr/libexec/nuxel/nuxel-isp | cut -d' ' -f1)" \
  "$node" "$mode" "$count" "$bat" "$status" >> "$out/start.txt"
started=$(date +%s)
timeout "$limit" runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
  PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland \
  /tmp/m21-r7-parity-consumer "$mode" "$node" "$count" "$((limit-5))" \
  > "$out/consumer.log" 2>&1 &
consumer=$!
while kill -0 "$consumer" 2>/dev/null; do
  isp=$(pgrep -f '^/usr/libexec/nuxel/nuxel-isp ' | head -1)
  { date +%s; cat /proc/uptime | cut -d' ' -f1;
    printf 'battery='; cat /sys/class/power_supply/*/capacity 2>/dev/null | head -1;
    printf 'isp_pid=%s\n' "$isp";
    if [[ -n $isp ]]; then ps -p "$isp" -o '%cpu=,rss=,nlwp='; \
      printf 'fd='; find "/proc/$isp/fd" -maxdepth 1 -type l 2>/dev/null | wc -l; fi;
    printf 'mem_available_kb='; awk '/MemAvailable/ {print $2}' /proc/meminfo;
    if [[ -r /sys/devices/platform/18500000.mali/utilization ]]; then
      printf 'gpu_utilization='; cat /sys/devices/platform/18500000.mali/utilization;
    fi
    printf 'max_thermal_mc='; cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | sort -n | tail -1;
  } >> "$out/metrics.txt"
  sleep 10
done
wait "$consumer"; rc=$?
ended=$(date +%s)
printf 'rc=%s wall_seconds=%s\n' "$rc" "$((ended-started))" > "$out/result.txt"
tail -5 "$out/consumer.log" >> "$out/result.txt"
journalctl -b -u nuxel-camera-provider --since "@$started" --until "@$ended" \
  --no-pager > "$out/provider.log"
sleep 7
timeout 20 runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
  PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland \
  /tmp/m21-r7-parity-consumer "$mode" "$node" 60 18 \
  > "$out/reacquire.log" 2>&1
printf 'reacquire_rc=%s\n' "$?" >> "$out/result.txt"
for p in /sys/devices/platform/*camera-csis*/power/runtime_status; do cat "$p"; done \
  > "$out/csis-final.txt"
echo "$out"
cat "$out/result.txt"
exit "$rc"
