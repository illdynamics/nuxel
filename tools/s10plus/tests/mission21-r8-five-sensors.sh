#!/usr/bin/env bash
# Five supported physical sensors, each with a >60-second direct DMA-BUF run.
set -u
[[ $(tr -d '\0' </proc/device-tree/model) == *BEYOND2LTE* ]] || exit 2
roles=(rear_main rear_wide rear_tele front_main front_aux)
counts=(1900 3800 1900 1900 1500)
node_id() { runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
  PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland pw-dump | python3 -c '
import json,sys
d=json.load(sys.stdin)
n=[o["id"] for o in d if o.get("type")=="PipeWire:Interface:Node"
   and o.get("info",{}).get("props",{}).get("node.name")=="org.nuxel.Camera.main"]
if len(n)!=1: sys.exit(2)
print(n[0])'; }
out=/root/m21-r8-five-sensors-$(date +%Y%m%dT%H%M%S)
mkdir -m 700 "$out"
printf 'boot=%s isp=%s start=%s\n' "$(cat /proc/sys/kernel/random/boot_id)" \
  "$(sha256sum /usr/libexec/nuxel/nuxel-isp | cut -d' ' -f1)" "$(date -Is)" \
  > "$out/summary.txt"
start=$(date +%s)
fail=0
for i in "${!roles[@]}"; do
  role=${roles[$i]}; count=${counts[$i]}
  /usr/lib/nuxel/nuxel-camera-set-role "$role" > "$out/role-$i.log" 2>&1
  set_rc=$?
  node=''
  if (( set_rc == 0 )); then
    for attempt in $(seq 1 12); do
      node=$(node_id 2>/dev/null) && break
      sleep 1
    done
  fi
  if [[ -z $node ]]; then
    printf 'sensor=%s set_rc=%s node=missing FAIL\n' "$role" "$set_rc" >> "$out/summary.txt"
    fail=1; break
  fi
  timeout 90 runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
    DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
    PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland \
    /tmp/m21-r7-parity-consumer dma "$node" "$count" 85 \
    > "$out/client-$i.log" 2>&1
  rc=$?
  result=$(grep '^result ' "$out/client-$i.log" | tail -1)
  printf 'sensor=%s node=%s set_rc=%s client_rc=%s %s\n' \
    "$role" "$node" "$set_rc" "$rc" "$result" >> "$out/summary.txt"
  if (( set_rc != 0 || rc != 0 )) || [[ $result != *"received=$count"*'eos=1'*"dma=$count"* ]]; then
    fail=1; break
  fi
done
sleep 7
active=$(grep -L suspended /sys/devices/platform/*camera-csis*/power/runtime_status 2>/dev/null | wc -l)
printf 'end=%s csis_active=%s fail=%s\n' "$(date -Is)" "$active" "$fail" >> "$out/summary.txt"
journalctl -b -u nuxel-camera-provider --since "@$start" --no-pager > "$out/provider.log"
echo "$out"
cat "$out/summary.txt"
(( active == 0 )) || fail=1
exit "$fail"
