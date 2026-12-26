#!/bin/bash
# Physical integration test. Run as root on the authorized handset only.
set -euo pipefail

if [[ $(id -u) != 0 ]] || [[ $(cat /proc/device-tree/model 2>/dev/null | tr -d '\0') != *Samsung* ]]; then
    echo 'refusing non-target or non-root execution' >&2
    exit 2
fi
exec 9>/run/nuxel-camera/app-switch.lock
flock -n 9 || { echo 'camera role switch is owned' >&2; exit 2; }
systemctl is-active --quiet nuxel-camera-provider

node_id() {
    runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 pw-cli ls Node |
        awk '/id [0-9]+,/{id=$2; sub(",", "", id)} /node.name = "org.nuxel.Camera.main"/{print id}' | tail -1
}
node=$(node_id)
[[ -n $node ]] || { echo 'camera PipeWire node missing' >&2; exit 1; }

for cycle in $(seq 1 10); do
    sleep 7
    [[ $(node_id) == "$node" ]] || { echo "node changed before cycle $cycle" >&2; exit 1; }
    timeout 12 runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
        gst-launch-1.0 -q pipewiresrc path="$node" num-buffers=60 do-timestamp=true \
        '!' fakesink sync=false
    echo "cycle $cycle: 60 buffers delivered on node $node"
done
sleep 7
[[ $(cat /sys/bus/platform/devices/17040000.camera-csis/power/runtime_status) == suspended ]] || {
    echo 'CSIS did not suspend after last consumer' >&2
    exit 1
}
echo 'PASS: 10 idle shutdown/reacquisition cycles and CSIS suspend'
