#!/usr/bin/env bash
# M21 R7 gate 09: 10 genuine GTK close/reopen cycles + 10 forced consumer
# disconnects with demand release, idle STREAMOFF/CSIS suspend and reopen
# without a service restart. Run as root on beyond2lte. Kills only exact test PIDs.
set -u
[[ $(cat /proc/device-tree/model | tr -d '\0') == *BEYOND2LTE* ]] || { echo wrong-board >&2; exit 2; }
out=/tmp/m21-r7-gate09; mkdir -p "$out"; chmod 700 "$out"
boot=$(cat /proc/sys/kernel/random/boot_id)
isp=$(sha256sum /usr/libexec/nuxel/nuxel-isp | cut -d' ' -f1)
printf 'boot=%s isp=%s\n' "$boot" "$isp" | tee "$out/run.txt"
pw_user() { runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland "$@"; }
resolve() { pw_user pw-dump | python3 -c '
import json,sys
nodes=[(o["id"],o.get("info",{}).get("props",{}).get("object.serial"))
 for o in json.load(sys.stdin)
 if o.get("info",{}).get("props",{}).get("node.name")=="org.nuxel.Camera.main"]
if len(nodes)!=1 or nodes[0][1] is None: sys.exit("camera node/serial ambiguous")
print(*nodes[0])'; }
camlinks() { pw_user pw-dump | python3 -c '
import json,sys
d=json.load(sys.stdin)
nodes={o["id"]:o["info"]["props"].get("node.name","?") for o in d if o.get("type")=="PipeWire:Interface:Node"}
n=sum(1 for o in d if "Link" in o.get("type","") and nodes.get(o["info"].get("output-node-id"))=="org.nuxel.Camera.main")
print(n)'; }
csis_active() { grep -L suspended /sys/devices/platform/*camera-csis*/power/runtime_status 2>/dev/null | wc -l; }
app_pid() { pgrep -u nuxel -f nuxel_camera_native.py | head -1; }

launch_app() { # $1 unit name
  systemd-run --unit="$1" --collect --property=User=nuxel \
    --property=StandardOutput=append:/tmp/m21-gtk-app.log \
    --property=StandardError=append:/tmp/m21-gtk-app.log \
    --property=Environment="XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0 XDG_SESSION_TYPE=wayland DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native GDK_BACKEND=wayland" \
    /usr/bin/python3 /usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py >/dev/null 2>&1
}

fail=0
# ---- Part A: 10 genuine close/reopen cycles -------------------------------
for c in $(seq 1 10); do
  u="m21-r7-g9-$c"
  read -r node serial <<< "$(resolve)" || { echo "cycle $c resolve fail"; fail=1; break; }
  launch_app "$u"
  linked=""
  for i in $(seq 1 20); do
    sleep 1
    p=$(app_pid)
    [[ -n $p ]] || { echo "cycle $c: app died on launch"; fail=1; break; }
    n=$(camlinks)
    if (( n >= 1 )); then linked=$n; break; fi
  done
  [[ -n $linked ]] || { echo "cycle $c: no PipeWire link within 20s"; fail=1; break; }
  # second concurrent NV12 client proves multi-client on the live generation
  r=$(timeout 17 runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
      DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland \
      /tmp/m21-r7-parity-consumer nv12 "$node" 60 15 2>&1 | grep '^result' | tail -1)
  echo "cycle $c: node=$node serial=$serial link=$linked second=[$r]" | tee -a "$out/run.txt"
  case "$r" in *"received=60"*"eos=1"*"memfd=60"*) ;; *) echo "cycle $c: second client FAIL"; fail=1;; esac
  # genuine close: exact PID TERM, then idle suspend proof
  p=$(app_pid); [[ -n $p ]] && kill "$p"
  for i in $(seq 1 6); do sleep 1; [[ -z $(app_pid) ]] && break; done
  [[ -z $(app_pid) ]] || { echo "cycle $c: app survived TERM"; fail=1; }
  systemctl stop "$u" 2>/dev/null
  sleep 7
  ca=$(csis_active)
  echo "cycle $c closed: camlinks=$(camlinks) csis_active=$ca" | tee -a "$out/run.txt"
  (( ca == 0 )) || { echo "cycle $c: CSIS not suspended after close"; fail=1; }
done

# ---- Part B: 10 forced disconnects with reopen ----------------------------
for c in $(seq 1 10); do
  read -r node serial <<< "$(resolve)" || { echo "fd $c resolve fail"; fail=1; break; }
  setsid timeout -k 2 30 runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
    DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland \
    /tmp/m21-r7-parity-consumer nv12 "$node" 600 28 > "$out/fd-$c.log" 2>&1 &
  cpid=$!
  sleep 3
  # kill the exact client process group only
  pgrep -f "parity-consumer nv12 $node" | while read p; do kill -9 "$p"; done
  sleep 1
  links=$(camlinks)
  sleep 7
  ca=$(csis_active)
  echo "fd $c: killed, camlinks=$links csis_active=$ca" | tee -a "$out/run.txt"
  (( links == 0 && ca == 0 )) || { echo "fd $c: demand not released"; fail=1; }
  # reopen without any service restart
  r=$(timeout 17 runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
      DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland \
      /tmp/m21-r7-parity-consumer nv12 "$node" 60 15 2>&1 | grep '^result' | tail -1)
  echo "fd $c reopen=[$r]" | tee -a "$out/run.txt"
  case "$r" in *"received=60"*"eos=1"*"memfd=60"*) ;; *) echo "fd $c: reopen FAIL"; fail=1;; esac
done

(( fail == 0 )) && echo "PASS: gate09 10 close/reopen + 10 forced disconnects" | tee -a "$out/run.txt"
exit $fail
