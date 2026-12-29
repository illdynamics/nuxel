#!/usr/bin/env bash
# Bounded transport lifecycle checks; not a graphical application substitute.
set -u
[[ $(tr -d '\0' </proc/device-tree/model) == *BEYOND2LTE* ]] || exit 2
pw_user() { runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
  PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland "$@"; }
node=$(pw_user pw-dump | python3 -c '
import json,sys
d=json.load(sys.stdin)
n=[o["id"] for o in d if o.get("type")=="PipeWire:Interface:Node"
   and o.get("info",{}).get("props",{}).get("node.name")=="org.nuxel.Camera.main"]
if len(n)!=1: sys.exit("camera node ambiguous")
print(n[0])') || exit 2
out=/root/m21-r8-transport.log
printf 'boot=%s isp=%s node=%s\n' "$(cat /proc/sys/kernel/random/boot_id)" \
  "$(sha256sum /usr/libexec/nuxel/nuxel-isp | cut -d' ' -f1)" "$node" > "$out"
fail=0
test_one() {
  local label=$1 mode=$2 count=$3 rc result
  timeout 18 runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
    DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
    PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland \
    /tmp/m21-r7-parity-consumer "$mode" "$node" "$count" 16 \
    > /tmp/m21-r8-transport-client.log 2>&1
  rc=$?
  result=$(grep '^result ' /tmp/m21-r8-transport-client.log | tail -1)
  printf '%s rc=%s %s\n' "$label" "$rc" "$result" >> "$out"
  (( rc == 0 )) || fail=1
  if [[ $mode == dma ]]; then
    case "$result" in *"received=$count"*'eos=1'*"dma=$count"*) ;; *) fail=1;; esac
  else
    case "$result" in *"received=$count"*'eos=1'*"memfd=$count"*) ;; *) fail=1;; esac
  fi
}
for i in $(seq 1 20); do test_one "start_stop_$i" dma 60; done
for i in $(seq 1 10); do test_one "immediate_$i" dma 1; done
for transition in nv12-nv12 dma-dma nv12-dma dma-nv12; do
  first=${transition%-*}; second=${transition#*-}
  test_one "${transition}_first" "$first" 60
  test_one "${transition}_second" "$second" 60
done
sleep 7
active=$(grep -L suspended /sys/devices/platform/*camera-csis*/power/runtime_status 2>/dev/null | wc -l)
printf 'csis_active_after_idle=%s fail=%s\n' "$active" "$fail" >> "$out"
(( active == 0 )) || fail=1
cat "$out"
exit "$fail"
