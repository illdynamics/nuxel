#!/usr/bin/env bash
# Ten short DMA-BUF opens separated by the production idle STREAMOFF interval.
set -u
[[ $(tr -d '\0' </proc/device-tree/model) == *BEYOND2LTE* ]] || exit 2
user_pw() { runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
  PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland "$@"; }
node=$(user_pw pw-dump | python3 -c '
import json,sys
d=json.load(sys.stdin)
n=[o["id"] for o in d if o.get("type")=="PipeWire:Interface:Node"
   and o.get("info",{}).get("props",{}).get("node.name")=="org.nuxel.Camera.main"]
if len(n)!=1: sys.exit("camera node ambiguous")
print(n[0])') || exit 2
out=/root/m21-r8-idle-dma.log
printf 'boot=%s isp=%s node=%s\n' "$(cat /proc/sys/kernel/random/boot_id)" \
  "$(sha256sum /usr/libexec/nuxel/nuxel-isp | cut -d' ' -f1)" "$node" > "$out"
fail=0
for i in $(seq 1 10); do
  timeout 20 runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
    DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
    PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland \
    /tmp/m21-r7-parity-consumer dma "$node" 60 18 \
    > /tmp/m21-r8-idle-client.log 2>&1
  rc=$?
  result=$(grep '^result ' /tmp/m21-r8-idle-client.log | tail -1)
  printf 'cycle=%s rc=%s %s\n' "$i" "$rc" "$result" >> "$out"
  case "$result" in *'received=60'*'eos=1'*'dma=60'*) ;; *) fail=1;; esac
  (( rc == 0 )) || fail=1
  sleep 7
  active=$(grep -L suspended /sys/devices/platform/*camera-csis*/power/runtime_status 2>/dev/null | wc -l)
  printf 'cycle=%s csis_active_after_idle=%s\n' "$i" "$active" >> "$out"
  (( active == 0 )) || fail=1
done
printf 'fail=%s\n' "$fail" >> "$out"
cat "$out"
exit "$fail"
