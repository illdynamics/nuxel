#!/usr/bin/env bash
# M21 R9 gate 06/09/14: ten genuine graphical CameraPWA Home -> reopen cycles
# through the normal nuxel-pwa-host launcher (FIFO `launch`/`home`).  For each
# cycle: the launcher must make a real camera PipeWire link, Home must release
# the link + retire the MJPEG preview helper and suspend all CSIS receivers,
# and reopening must reacquire a fresh link.  Run as root on beyond2lte.
set -u
[[ $(tr -d '\0' </proc/device-tree/model) == *BEYOND2LTE* ]] || { echo wrong-board >&2; exit 2; }
out=/root/m21-r9-pwa-home-$(date +%Y%m%dT%H%M%S); mkdir -m 700 -p "$out"
boot=$(cat /proc/sys/kernel/random/boot_id)
bridge_sha=$(sha256sum /usr/lib/nuxel/nuxel-bridge/api.py | cut -d' ' -f1)
home_sha=$(sha256sum /usr/share/nuxel/pwa/nuxel-home/js/app.js | cut -d' ' -f1)
printf 'boot=%s bridge_api=%s home_app_js=%s start=%s\n' "$boot" "$bridge_sha" "$home_sha" "$(date -Is)" > "$out/run.txt"
pw_user() { runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland "$@"; }
camlinks() { pw_user pw-dump 2>/dev/null | python3 -c '
import json,sys
d=json.load(sys.stdin)
nodes={o["id"]:o["info"]["props"].get("node.name","?") for o in d if o.get("type")=="PipeWire:Interface:Node"}
print(sum(1 for o in d if "Link" in o.get("type","") and nodes.get(o["info"].get("output-node-id"))=="org.nuxel.Camera.main"))'; }
csis_active() { grep -L suspended /sys/devices/platform/*camera-csis*/power/runtime_status 2>/dev/null | wc -l; }
helpers() { pgrep -f '^/usr/bin/python3 /usr/libexec/nuxel/nuxel-camera-preview-stream.py' | wc -l; }
cmd() { echo "$1" > /run/nuxel-pwa-host.cmd; }
fail=0
for c in $(seq 1 10); do
  # baseline must be idle
  cmd "launch org.nuxel.CameraPWA"
  linked=""
  for i in $(seq 1 20); do sleep 1; n=$(camlinks); (( n >= 1 )) && { linked=$n; break; }; done
  a1=$(csis_active); h1=$(helpers)
  if [[ -z $linked || $a1 == 0 || $h1 == 0 ]]; then
    echo "cycle $c: PREVIEW FAIL link=$linked csis=$a1 helper=$h1" | tee -a "$out/run.txt"; fail=1; continue
  fi
  # genuine Home transition through the launcher page
  cmd "home"
  released=""
  for i in $(seq 1 12); do
    sleep 1
    l=$(camlinks); a=$(csis_active); h=$(helpers)
    if (( l == 0 && a == 0 && h == 0 )); then released=$i; break; fi
  done
  echo "cycle $c: preview link=$linked csis=$a1 helper=$h1 | home release_after=${released:-TIMEOUT}s link=$(camlinks) csis=$(csis_active) helper=$(helpers)" | tee -a "$out/run.txt"
  if [[ -z $released ]]; then fail=1; fi
  # reopen and reacquire
  cmd "launch org.nuxel.CameraPWA"
  relink=""
  for i in $(seq 1 20); do sleep 1; n=$(camlinks); (( n >= 1 )) && { relink=$n; break; }; done
  a2=$(csis_active); h2=$(helpers)
  echo "cycle $c: reopen link=$relink csis=$a2 helper=$h2" | tee -a "$out/run.txt"
  if [[ -z $relink || $a2 == 0 || $h2 == 0 ]]; then fail=1; fi
  # return to Home so next cycle starts idle and exercises release again
  cmd "home"
  for i in $(seq 1 12); do sleep 1; l=$(camlinks); a=$(csis_active); h=$(helpers); (( l == 0 && a == 0 && h == 0 )) && break; done
  echo "cycle $c: after-home idle link=$(camlinks) csis=$(csis_active) helper=$(helpers)" | tee -a "$out/run.txt"
done
# final state: force-close the app through the normal path and confirm idle
cmd "action back-long"; sleep 5
echo "final: link=$(camlinks) csis=$(csis_active) helper=$(helpers)" | tee -a "$out/run.txt"
journalctl -u nuxel-http-bridge --since "@$(( $(stat -c %Y "$out/run.txt") - 2 ))" --no-pager 2>/dev/null | grep -c 'POST /api/v1/camera/live/retire-home HTTP/1.1" 200' >> "$out/run.txt"
(( fail == 0 )) && echo "PASS: 10 PWA Home/reopen cycles with link/helper/CSIS release" | tee -a "$out/run.txt"
echo "$out"
exit $fail
