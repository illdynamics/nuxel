#!/usr/bin/env bash
# Bounded MemFd forced-termination and post-idle reacquisition test.
# Run as root on beyond2lte.  Kills only the exact test client PID group,
# verifies demand release, idle STREAMOFF/CSIS suspend and reopen without a
# service restart, then re-runs the previously failing post-idle DMA-BUF run.
# Usage: mission21-forced-death-idle.sh /tmp/out [cycles]
set -u
if ! grep -q 'BEYOND2LTE EUR OPEN 26' /proc/device-tree/model; then echo 'wrong board' >&2; exit 2; fi
out=${1:?output directory required}
cycles=${2:-3}
consumer=${M21_CONSUMER_BIN:-/tmp/mission21-pw-gst-consumer}
[[ -x $consumer ]] || { echo "counted consumer missing" >&2; exit 2; }
mkdir -p "$out"; chmod 700 "$out"
boot=$(cat /proc/sys/kernel/random/boot_id)
isp=$(sha256sum /usr/libexec/nuxel/nuxel-isp | cut -d' ' -f1)
printf 'boot=%s isp=%s\n' "$boot" "$isp" | tee "$out/run.txt"
pw_user() { runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
    DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
    PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland "$@"; }
resolve() { pw_user pw-dump | python3 -c '
import json,sys
nodes=[(o["id"],o.get("info",{}).get("props",{}).get("object.serial"))
 for o in json.load(sys.stdin)
 if o.get("info",{}).get("props",{}).get("node.name")=="org.nuxel.Camera.main"]
if len(nodes)!=1 or nodes[0][1] is None: sys.exit("camera node/serial ambiguous")
print(*nodes[0])'; }
csis_active() { grep -L suspended /sys/devices/platform/*camera-csis*/power/runtime_status 2>/dev/null | wc -l; }
cpid=
cleanup() { [[ -n $cpid ]] && kill -TERM -- "-$cpid" 2>/dev/null; }
trap cleanup EXIT
fail() { echo "FAIL: $*" | tee -a "$out/run.txt"; exit 1; }

for c in $(seq 1 "$cycles"); do
    flock -n /run/nuxel-camera/app-switch.lock true || fail 'lease busy'
    read -r node serial <<< "$(resolve)" || fail resolve
    printf 'cycle=%s node=%s serial=%s\n' "$c" "$node" "$serial" | tee -a "$out/run.txt"
    pw_user pw-dump > "$out/c$c-before-kill.json"
    setsid timeout -k 2 40 runuser -u nuxel -- env \
        XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
        PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland GST_DEBUG_NO_COLOR=1 \
        "$consumer" nv12 "$node" 3600 35 > "$out/c$c-kill.log" 2>&1 &
    cpid=$!
    for _ in $(seq 1 50); do grep -q '^sample=' "$out/c$c-kill.log" && break; sleep 0.1; done
    grep -q '^sample=' "$out/c$c-kill.log" || fail "client $c never delivered a buffer"
    kill_ts=$(date +%s.%N)
    kill -9 -- "-$cpid" 2>/dev/null || kill -9 "$cpid"
    wait "$cpid" 2>/dev/null; krc=$?
    printf 'cycle=%s killed pid=%s group_rc=%s ts=%s\n' "$c" "$cpid" "$krc" "$kill_ts" | tee -a "$out/run.txt"
    sleep 1
    pw_user pw-dump > "$out/c$c-after-kill.json"
    # wait past the idle STREAMOFF interval (5 s) plus margin
    sleep 7
    act=$(csis_active)
    printf 'cycle=%s csis_active_after_idle=%s\n' "$c" "$act" | tee -a "$out/run.txt"
    [[ $act == 0 ]] || fail "CSIS still active after idle interval (cycle $c)"
    pw_user pw-dump > "$out/c$c-idle.json"
    # reopen without any service restart
    setsid timeout -k 2 24 runuser -u nuxel -- env \
        XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
        PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland GST_DEBUG_NO_COLOR=1 \
        "$consumer" nv12 "$node" 60 20 > "$out/c$c-reopen.log" 2>&1 &
    rpid=$!; wait "$rpid"; rc=$?
    res=$(grep '^result ' "$out/c$c-reopen.log" | tail -1)
    printf 'cycle=%s reopen rc=%s %s\n' "$c" "$rc" "$res" | tee -a "$out/run.txt"
    [[ $rc == 0 ]] || fail "reopen after forced death failed (cycle $c)"
    grep -q 'received=60 .*memfd=60' <<< "$res" || fail "reopen identity mismatch (cycle $c)"
    [[ $(sha256sum /usr/libexec/nuxel/nuxel-isp | cut -d' ' -f1) == "$isp" ]] || fail 'ISP changed mid-run'
done

# Post-idle DMA-BUF control: the exact previously failing transition.
sleep 7
act=$(csis_active); printf 'post_idle_csis_active=%s\n' "$act" | tee -a "$out/run.txt"
read -r node serial <<< "$(resolve)" || fail resolve
setsid timeout -k 2 90 runuser -u nuxel -- env \
    XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
    PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland GST_DEBUG_NO_COLOR=1 \
    "$consumer" dma "$node" 3600 80 > "$out/post-idle-dma.log" 2>&1 &
dpid=$!; wait "$dpid"; rc=$?
res=$(grep '^result ' "$out/post-idle-dma.log" | tail -1)
printf 'post_idle_dma rc=%s %s\n' "$rc" "$res" | tee -a "$out/run.txt"
[[ $rc == 0 ]] || fail 'post-idle DMA-BUF reacquisition failed'
grep -q 'received=3600 .*dma=3600' <<< "$res" || fail 'post-idle DMA identity mismatch'
# Immediate MemFd after the long DMA run (generation boundary)
setsid timeout -k 2 24 runuser -u nuxel -- env \
    XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
    PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland GST_DEBUG_NO_COLOR=1 \
    "$consumer" nv12 "$node" 60 20 > "$out/post-dma-nv12.log" 2>&1 &
npid=$!; wait "$npid"; rc=$?
res=$(grep '^result ' "$out/post-dma-nv12.log" | tail -1)
printf 'post_dma_nv12 rc=%s %s\n' "$rc" "$res" | tee -a "$out/run.txt"
[[ $rc == 0 ]] || fail 'MemFd after long DMA run failed'
grep -q 'received=60 .*memfd=60' <<< "$res" || fail 'post-DMA MemFd identity mismatch'
echo 'PASS: forced death, idle suspend, reopen and post-idle DMA reacquisition' | tee -a "$out/run.txt"
