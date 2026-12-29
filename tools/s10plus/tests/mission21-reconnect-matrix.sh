#!/usr/bin/env bash
# Bounded, same-generation camera reconnect test. Run as root on beyond2lte.
# Examples: mission21-reconnect-matrix.sh /tmp/m21-control dma:1,dma:1,dma:60,dma:60
#           mission21-reconnect-matrix.sh /tmp/m21-mixed dma:1,nv12:1,dma:1
set -u
if ! grep -q 'BEYOND2LTE EUR OPEN 26' /proc/device-tree/model; then
    echo 'wrong board' >&2; exit 2
fi
out=${1:?output directory required}
specs=${2:?comma-separated mode:count sequence required}
consumer=${M21_CONSUMER_BIN:-/tmp/mission21-pw-gst-consumer}
[[ -x $consumer ]] || { echo "counted GStreamer consumer missing: $consumer" >&2; exit 2; }
mkdir -p "$out" || exit 2
chmod 700 "$out"
client_pid=
cleanup() {
    if [[ -n $client_pid ]]; then
        kill -TERM -- "-$client_pid" 2>/dev/null || true
        wait "$client_pid" 2>/dev/null || true
    fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
pw_user() {
    runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
        DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
        PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland "$@"
}
snapshot() { pw_user pw-dump > "$out/$1.json"; }
resolve() {
    pw_user pw-dump | python3 -c '
import json,sys
nodes=[(o["id"],o.get("info",{}).get("props",{}).get("object.serial"))
 for o in json.load(sys.stdin)
 if o.get("info",{}).get("props",{}).get("node.name")=="org.nuxel.Camera.main"]
if len(nodes)!=1 or nodes[0][1] is None: sys.exit("camera node/serial ambiguous")
print(*nodes[0])'
}
flock -n /run/nuxel-camera/app-switch.lock true || { echo 'camera switch lease busy' >&2; exit 2; }
printf 'boot=%s isp=' "$(cat /proc/sys/kernel/random/boot_id)" | tee "$out/run.txt"
sha256sum /usr/libexec/nuxel/nuxel-isp | tee -a "$out/run.txt"
expected_boot=$(cat /proc/sys/kernel/random/boot_id)
expected_isp=$(sha256sum /usr/libexec/nuxel/nuxel-isp | cut -d' ' -f1)
first=$(resolve) || exit 2
read -r first_node first_serial <<< "$first"
snapshot before
IFS=, read -ra items <<< "$specs"
for i in "${!items[@]}"; do
    IFS=: read -r mode count <<< "${items[i]}"
    if [[ $mode != nv12 && $mode != dma ]] || [[ ! $count =~ ^[1-9][0-9]*$ ]] || (( count > 3600 )); then
        echo "invalid spec ${items[i]}" >&2; exit 2
    fi
    [[ $(cat /proc/sys/kernel/random/boot_id) == "$expected_boot" ]] || { echo 'boot changed' >&2; exit 2; }
    [[ $(sha256sum /usr/libexec/nuxel/nuxel-isp | cut -d' ' -f1) == "$expected_isp" ]] || { echo 'ISP changed' >&2; exit 2; }
    flock -n /run/nuxel-camera/app-switch.lock true || { echo 'camera switch lease busy' >&2; exit 2; }
    resolved=$(resolve) || exit 2
    read -r node serial <<< "$resolved"
    [[ $node == "$first_node" && $serial == "$first_serial" ]] || { echo 'provider generation changed' >&2; exit 2; }
    label=$(printf '%02d-%s-%s' "$i" "$mode" "$count")
    printf '%s start=%s node=%s serial=%s requested=%s\n' \
        "$label" "$(date +%s.%N)" "$node" "$serial" "$count" | tee -a "$out/run.txt"
    snapshot "$label-before"
    seconds=12
    (( count > 1 )) && seconds=20
    (( count > 600 )) && seconds=80
    setsid timeout -k 2 "$((seconds + 2))" runuser -u nuxel -- env \
        XDG_RUNTIME_DIR=/run/user/1000 \
        DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
        PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland \
        GST_DEBUG_NO_COLOR=1 GST_DEBUG=pipewiresrc:3 \
        "$consumer" "$mode" "$node" "$count" "$seconds" > "$out/$label.log" 2>&1 &
    client_pid=$!
    sleep 0.6
    snapshot "$label-during"
    wait "$client_pid"; rc=$?
    client_pid=
    snapshot "$label-after"
    result=$(grep '^result ' "$out/$label.log" | tail -1)
    received=$(sed -n 's/.* received=\([0-9][0-9]*\).*/\1/p' <<< "$result")
    eos=$(sed -n 's/.* eos=\([01]\).*/\1/p' <<< "$result")
    dma=$(sed -n 's/.* dma=\([0-9][0-9]*\).*/\1/p' <<< "$result")
    memfd=$(sed -n 's/.* memfd=\([0-9][0-9]*\).*/\1/p' <<< "$result")
    other=$(sed -n 's/.* other=\([0-9][0-9]*\).*/\1/p' <<< "$result")
    empty=$(sed -n 's/.* empty=\([0-9][0-9]*\).*/\1/p' <<< "$result")
    printf '%s end=%s rc=%s eos=%s received=%s dma=%s memfd=%s empty=%s\n' \
        "$label" "$(date +%s.%N)" "$rc" "${eos:-?}" "${received:-?}" \
        "${dma:-?}" "${memfd:-?}" "${empty:-?}" | tee -a "$out/run.txt"
    if (( rc != 0 )) || [[ $eos != 1 || $received != "$count" || $empty != 0 || $other != 0 ]] ||
       { [[ $mode == dma && $dma != "$count" ]] || [[ $mode == nv12 && $memfd != "$count" ]]; }; then
        echo "FAIL: $label" | tee -a "$out/run.txt"
        exit 1
    fi
done
echo 'PASS: all clients reached EOS with requested identity counts' | tee -a "$out/run.txt"
