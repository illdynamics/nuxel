#!/usr/bin/env bash
# M21 R9 gate 14: privacy / ownership on the installed accelerated stack.
#  A. baseline: CameraPWA granted, global camera unblocked, camera idle.
#  B. global camera block -> CameraPWA live preview + record/start refused,
#     no link / CSIS stays suspended; unblock restores access.
#  C. permission revoke -> app-bound live preview refused; grant restores.
#  D. concurrent clients on one node both receive real frames.
# Run as root on beyond2lte.  Restores all state at exit.
set -u
[[ $(tr -d '\0' </proc/device-tree/model) == *BEYOND2LTE* ]] || { echo wrong-board >&2; exit 2; }
out=/root/m21-r9-privacy-$(date +%Y%m%dT%H%M%S); mkdir -m 700 -p "$out"
boot=$(cat /proc/sys/kernel/random/boot_id)
printf 'boot=%s isp=%s bridge_api=%s start=%s\n' "$boot" \
  "$(sha256sum /usr/libexec/nuxel/nuxel-isp | cut -d' ' -f1)" \
  "$(sha256sum /usr/lib/nuxel/nuxel-bridge/api.py | cut -d' ' -f1)" "$(date -Is)" > "$out/run.txt"
SEC=$(cat /etc/nuxel/keyring-launcher.secret)
PERMD=/usr/lib/nuxel/nuxel-permissions/nuxel-permd.py
pw_user() { runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland "$@"; }
csis_active() { grep -L suspended /sys/devices/platform/*camera-csis*/power/runtime_status 2>/dev/null | wc -l; }
camlinks() { pw_user pw-dump 2>/dev/null | python3 -c '
import json,sys
try:
 d=json.load(sys.stdin)
 nodes={o["id"]:o["info"]["props"].get("node.name","?") for o in d if o.get("type")=="PipeWire:Interface:Node"}
 print(sum(1 for o in d if "Link" in o.get("type","") and nodes.get(o["info"].get("output-node-id"))=="org.nuxel.Camera.main"))
except Exception: print("ERR")'; }
node_id() { pw_user pw-dump 2>/dev/null | python3 -c '
import json,sys
try:
 d=json.load(sys.stdin)
 n=[o["id"] for o in d if o.get("type")=="PipeWire:Interface:Node" and o.get("info",{}).get("props",{}).get("node.name")=="org.nuxel.Camera.main"]
 print(n[0] if len(n)==1 else "")
except Exception: print("")'; }
token() { curl -s -X POST http://127.0.0.1:8080/api/v1/auth/app-token \
  -H "X-Nuxel-Launcher-Secret: $SEC" -H "Content-Type: application/json" \
  -d "{\"app_id\":\"$1\"}" | python3 -c 'import json,sys;print(json.load(sys.stdin).get("token",""))'; }
privacy_call() { # $1=Home token $2=verb $3=json-params
  curl -s -X POST http://127.0.0.1:8080/api/v1/rpc -H "Authorization: Bearer $1" \
    -H "Content-Type: application/json" \
    -d "{\"app_id\":\"org.nuxel.Home\",\"namespace\":\"privacy\",\"verb\":\"$2\",\"params\":$3}" ; }
fail=0
# ---- A. baseline ----
python3 "$PERMD" check org.nuxel.CameraPWA camera >/dev/null 2>&1; g=$?
echo "A baseline: permd_camera_check_rc=$g link=$(camlinks) csis=$(csis_active)" | tee -a "$out/run.txt"
(( g == 0 )) || fail=1
(( $(csis_active) == 0 )) || fail=1
# ---- B. global camera block ----
HT=$(token org.nuxel.Home)
r=$(privacy_call "$HT" camera-set '{"blocked":true}')
echo "B block: $r" | tee -a "$out/run.txt"
sleep 1
CT=$(token org.nuxel.CameraPWA)
live_code=$(curl -s -o "$out/live-blocked.txt" -w '%{http_code}' --max-time 4 -H "Authorization: Bearer $CT" "http://127.0.0.1:8080/api/v1/camera/live")
rec=$(curl -s -X POST http://127.0.0.1:8080/api/v1/camera/record/start -H "Authorization: Bearer $CT" -H "Content-Type: application/json" -d '{}')
echo "B blocked live_http=$live_code live_body=$(head -c 200 "$out/live-blocked.txt")" | tee -a "$out/run.txt"
echo "B blocked record/start=$rec" | tee -a "$out/run.txt"
sleep 2
echo "B blocked: link=$(camlinks) csis=$(csis_active)" | tee -a "$out/run.txt"
[[ $live_code == 403 ]] || fail=1
case "$rec" in *CAMERA_PRIVACY_BLOCKED*|*privacy*) ;; *) fail=1;; esac
(( $(csis_active) == 0 )) || fail=1
# unblock
r=$(privacy_call "$HT" camera-set '{"blocked":false}')
echo "B unblock: $r" | tee -a "$out/run.txt"
# restore capture: a fresh live request should now be accepted (200 stream starts)
live_code2=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 -H "Authorization: Bearer $CT" "http://127.0.0.1:8080/api/v1/camera/live")
echo "B unblocked live_http=$live_code2" | tee -a "$out/run.txt"
[[ $live_code2 == 200 ]] || fail=1
sleep 3
# the curl was killed by max-time; its helper must retire with it.  Wait for idle.
for i in $(seq 1 15); do sleep 1; a=$(csis_active); (( a == 0 )) && break; done
echo "B after live close: link=$(camlinks) csis=$(csis_active)" | tee -a "$out/run.txt"
(( $(csis_active) == 0 )) || fail=1
# ---- C. permission revoke / restore ----
PFA=/var/lib/nuxel/permissions/org.nuxel.CameraPWA.json
cp -a "$PFA" "$out/CameraPWA.json.pre"
sha256sum "$PFA" >> "$out/run.txt"
python3 "$PERMD" revoke org.nuxel.CameraPWA camera >/dev/null 2>&1
sleep 1
live_code3=$(curl -s -o "$out/live-revoked.txt" -w '%{http_code}' --max-time 4 -H "Authorization: Bearer $CT" "http://127.0.0.1:8080/api/v1/camera/live")
echo "C revoked live_http=$live_code3 body=$(head -c 200 "$out/live-revoked.txt")" | tee -a "$out/run.txt"
[[ $live_code3 == 403 ]] || { echo "C revoked: live preview was NOT refused" | tee -a "$out/run.txt"; fail=1; }
# recording must also refuse a revoked camera grant
rec_revoked=$(curl -s -X POST http://127.0.0.1:8080/api/v1/camera/record/start -H "Authorization: Bearer $CT" -H "Content-Type: application/json" -d '{}')
echo "C revoked record/start=$rec_revoked" | tee -a "$out/run.txt"
case "$rec_revoked" in *CAMERA_PERMISSION_DENIED*) ;; *) fail=1;; esac
# restore the exact pre-test grant record (duration=session) by name
cp -a "$out/CameraPWA.json.pre" "$PFA"
sleep 1
live_code4=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 -H "Authorization: Bearer $CT" "http://127.0.0.1:8080/api/v1/camera/live")
echo "C regranted live_http=$live_code4" | tee -a "$out/run.txt"
[[ $live_code4 == 200 ]] || fail=1
for i in $(seq 1 15); do sleep 1; a=$(csis_active); (( a == 0 )) && break; done
# ---- D. concurrent clients ----
NODE=$(node_id)
if [[ -z $NODE ]]; then echo "D: node missing" | tee -a "$out/run.txt"; fail=1; else
  (timeout 14 runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland /tmp/m21-r7-parity-consumer dma "$NODE" 60 12 > "$out/conc-a.log" 2>&1; echo $? > "$out/conc-a.rc") &
  (timeout 14 runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland /tmp/m21-r7-parity-consumer dma "$NODE" 60 12 > "$out/conc-b.log" 2>&1; echo $? > "$out/conc-b.rc") &
  wait
  ra=$(cat "$out/conc-a.rc"); rb=$(cat "$out/conc-b.rc")
  sa=$(grep '^result' "$out/conc-a.log" | tail -1); sb=$(grep '^result' "$out/conc-b.log" | tail -1)
  echo "D concurrent: a_rc=$ra [$sa]" | tee -a "$out/run.txt"
  echo "D concurrent: b_rc=$rb [$sb]" | tee -a "$out/run.txt"
  case "$sa" in *received=60*eos=1*dma=60*) ;; *) fail=1;; esac
  case "$sb" in *received=60*eos=1*dma=60*) ;; *) fail=1;; esac
fi
for i in $(seq 1 15); do sleep 1; a=$(csis_active); (( a == 0 )) && break; done
echo "final: link=$(camlinks) csis=$(csis_active) permd=$(python3 "$PERMD" check org.nuxel.CameraPWA camera >/dev/null 2>&1; echo $?) blocked=$(python3 -c 'import json;print(json.load(open("/etc/nuxel/privacy/camera.json")).get("blocked"))')" | tee -a "$out/run.txt"
echo "OUT=$out"
(( fail == 0 )) && echo "PASS: privacy/resource ownership" | tee -a "$out/run.txt"
exit $fail
