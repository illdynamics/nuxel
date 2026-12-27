#!/bin/bash
# Run on the qualified handset as root. No service restart or global cleanup.
set -u
if ! grep -q 'BEYOND2LTE EUR OPEN 26' /proc/device-tree/model; then
    echo 'wrong board' >&2; exit 2
fi
out=${1:-/tmp/m21-memfd-reconnect}
mkdir -p "$out" || exit 2
chmod 700 "$out"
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
printf 'boot=%s isp=' "$(cat /proc/sys/kernel/random/boot_id)" | tee "$out/run.txt"
sha256sum /usr/libexec/nuxel/nuxel-isp | tee -a "$out/run.txt"
snapshot before
failed=0
for spec in 'a 1' 'b 1' 'c 60' 'd 60'; do
    read -r label count <<< "$spec"
    if ! read -r node serial <<< "$(resolve)"; then exit 2; fi
    printf '%s start=%s node=%s serial=%s requested=%s\n' "$label" "$(date +%s.%N)" "$node" "$serial" "$count" | tee -a "$out/run.txt"
    snapshot "${label}-before"
    pw_user timeout -k 2 20 env GST_DEBUG_NO_COLOR=1 GST_DEBUG=pipewiresrc:5 \
        gst-launch-1.0 -v pipewiresrc path="$node" num-buffers="$count" \
        '!' video/x-raw,format=NV12 '!' identity silent=false \
        '!' fakesink sync=false > "$out/$label.log" 2>&1 &
    pid=$!
    sleep 1
    snapshot "${label}-during"
    wait "$pid"; rc=$?
    snapshot "${label}-after"
    eos=$(grep -c 'Got EOS' "$out/$label.log" || true)
    actual=$(grep -c 'last-message =.*chain' "$out/$label.log" || true)
    printf '%s end=%s rc=%s eos=%s identity=%s\n' "$label" "$(date +%s.%N)" \
        "$rc" "$eos" "$actual" | tee -a "$out/run.txt"
    if (( rc != 0 || eos != 1 || actual != count )); then failed=1; fi
done
exit "$failed"
