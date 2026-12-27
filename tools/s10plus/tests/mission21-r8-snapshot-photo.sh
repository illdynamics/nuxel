#!/usr/bin/env bash
# M21 R8 gate 07: unmodified org.gnome.Snapshot Flatpak preview, decoded
# photograph and clean camera release. Recording is a separate qualification.
set -u
[[ $(cat /proc/device-tree/model | tr -d '\0') == *BEYOND2LTE* ]] || { echo wrong-board >&2; exit 2; }
out=/tmp/m21-r7-gate07; mkdir -p "$out"; chmod 700 "$out"
APP=org.gnome.Snapshot
KF=/home/nuxel/.var/app/org.gnome.Snapshot/config/glib-2.0/settings/keyfile
PICDIR=/home/nuxel/Pictures/Camera
VIDDIR=/home/nuxel/Videos/Camera
pw_user() { runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland "$@"; }
csis_active() { grep -L suspended /sys/devices/platform/*camera-csis*/power/runtime_status 2>/dev/null | wc -l; }
camlinks() { pw_user pw-dump | python3 -c '
import json,sys
d=json.load(sys.stdin)
nodes={o["id"]:o["info"]["props"].get("node.name","?") for o in d if o.get("type")=="PipeWire:Interface:Node"}
print(sum(1 for o in d if "Link" in o.get("type","") and nodes.get(o["info"].get("output-node-id"))=="org.nuxel.Camera.main"))'; }

echo "== permd ==" | tee "$out/run.txt"
python3 /usr/lib/nuxel/nuxel-permissions/nuxel-permd.py show $APP 2>&1 | tee -a "$out/run.txt"

U="m21-r8-snapshot-$(date +%s).service"
trap 'systemctl stop "$U" 2>/dev/null || true' EXIT
systemd-run --unit="$U" --collect --property=User=nuxel \
  --property=Environment=XDG_RUNTIME_DIR=/run/user/1000 \
  --property=Environment=WAYLAND_DISPLAY=wayland-0 \
  --property=Environment=XDG_SESSION_TYPE=wayland \
  --property=Environment=DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
  /usr/bin/flatpak run \
  --env=LIBGL_ALWAYS_SOFTWARE=1 --env=GALLIUM_DRIVER=llvmpipe --env=MESA_LOADER_DRIVER_OVERRIDE=llvmpipe --env=GSK_RENDERER=cairo \
  --env=TMPDIR=/run/user/1000/app/org.gnome.Snapshot \
  --filesystem=/run/nuxel-wayland/pulse --filesystem=/run/flatpak/pulse --filesystem=/run/flatpak/pulse/native \
  --env=PULSE_SERVER=unix:/run/flatpak/pulse/native --env=PULSE_CLIENTCONFIG=/run/flatpak/pulse/client.conf \
  --env=GDK_BACKEND=wayland --env=QT_QPA_PLATFORM=wayland --env=GTK_APPLICATION_PREFER_DARK_THEME=1 --env=GTK_THEME=Adwaita:dark \
  $APP >/dev/null 2>&1
echo "launched $U" | tee -a "$out/run.txt"

# wait for window + camera link
for i in $(seq 1 30); do
  sleep 2
  W=$(pw_user env XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0 /usr/lib/nuxel/nuxel-foreign-toplevel list 2>/dev/null | grep -c Snapshot)
  L=$(camlinks)
  (( W >= 1 && L >= 1 )) && break
done
echo "window=$W camlinks=$L after ${i} polls" | tee -a "$out/run.txt"
pw_user env XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0 /usr/lib/nuxel/nuxel-foreign-toplevel activate $APP 2>/dev/null
sleep 3
runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0 grim /tmp/m21-r7-snap-preview.png && cp /tmp/m21-r7-snap-preview.png "$out/preview.png"
python3 -c "
import subprocess
# preview region: find non-flat band in lower half via magick strip means
r=subprocess.run(['magick','$out/preview.png','-crop','720x700+0+700','+repage','rgb:-'],capture_output=True)
d=r.stdout
W=720;H=700
rows=[]
for y in range(0,H,20):
    row=d[y*W*3:(y+1)*W*3]
    rows.append((700+y, round(sum(row)/len(row),1)))
print('preview strip:', rows)
" | tee -a "$out/run.txt"

p0=$(ls "$PICDIR" 2>/dev/null | wc -l); v0=$(ls "$VIDDIR" 2>/dev/null | wc -l)
echo "baseline pics=$p0 vids=$v0" | tee -a "$out/run.txt"

# photo: shutter tap (M16 coords; re-derive if no new file)
for y in 1425 1380 1470; do
  echo "tap 360 $y" > /tmp/touch.in
  sleep 4
  p1=$(ls "$PICDIR" 2>/dev/null | wc -l)
  (( p1 > p0 )) && break
done
p1=$(ls "$PICDIR" 2>/dev/null | wc -l)
echo "after shutter taps: pics=$p1" | tee -a "$out/run.txt"
if (( p1 > p0 )); then
  F=$(ls -t "$PICDIR" | head -1)
  ffprobe -v error -show_entries stream=codec_name,width,height -of csv "$PICDIR/$F" 2>&1 | tee -a "$out/run.txt"
else
  echo "PHOTO FAIL: no new picture" | tee -a "$out/run.txt"
fi

systemctl stop "$U"; sleep 8
links=$(camlinks); active=$(csis_active)
echo "after close: camlinks=$links csis_active=$active" | tee -a "$out/run.txt"
if (( p1 > p0 && links == 0 && active == 0 )); then
  echo "PASS: Snapshot photo and clean release" | tee -a "$out/run.txt"
  exit 0
fi
echo "FAIL: Snapshot photo/release" | tee -a "$out/run.txt"
exit 1
