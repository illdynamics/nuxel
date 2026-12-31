#!/bin/bash
# ONYX M16 — front_aux attempts 2-3; rear_wide attempt 4 (fps 30 override)
G=/root/m16/diag; ACT="XDG_RUNTIME_DIR=/run/nuxel-wayland /usr/lib/nuxel/nuxel-foreign-toplevel activate org.gnome.Snapshot"
KF=/home/nuxel/.var/app/org.gnome.Snapshot/config/glib-2.0/settings/keyfile
PICDIR=/home/nuxel/Pictures/Camera
CAL=/etc/nuxel/camera/calibration/s5k3p9-rear-ultrawide.json
set_mode() { python3 -c "
import re,sys
p=sys.argv[1]; s=open(p).read()
s=re.sub(r\"capture-mode='[^']*'\", \"capture-mode='%s'\" % sys.argv[2], s)
open(p,'w').write(s)" "$KF" "$1"; chown nuxel:nuxel "$KF"; }
stop_units() { for u in $(systemctl list-units --type=service --all | grep -oE "nuxel-app-snapshot-[0-9]+\.service"); do systemctl stop "$u" 2>/dev/null; done; sleep 3; }
latest_unit() { systemctl list-units --type=service --all | grep -oE "nuxel-app-snapshot-[0-9]+\.service" | sort | tail -1; }
launch_app() {
  local U="nuxel-app-snapshot-$(date +%s%3N).service"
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
    org.gnome.Snapshot >/dev/null 2>&1
  echo "launched $U"
}
cur_role() { python3 -c "import json;print(json.load(open('/run/nuxel-camera/owner.json'))['sensor'])" 2>/dev/null || echo unknown; }

photo_try() { # $1=label $2=settle_secs — assumes role already leased
  local L=$1 S=${2:-45}
  set_mode photo
  BEFORE=$(ls "$PICDIR" | wc -l)
  launch_app; sleep "$S"
  U=$(latest_unit); echo "UNIT=$U ACTIVE=$(systemctl is-active $U)"
  eval $ACT; sleep 1
  echo "tap 360 1425" >> /tmp/touch.in; echo "$L tap#1 sent $(date +%T)"
  OK=0; for i in $(seq 1 15); do sleep 1; N=$(ls "$PICDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
  if [ $OK -ne 1 ]; then eval $ACT; sleep 2; echo "tap 360 1425" >> /tmp/touch.in; echo "$L tap#2 sent $(date +%T)"; for i in $(seq 1 15); do sleep 1; N=$(ls "$PICDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done; fi
  echo "${L}_RESULT ok=$OK before=$BEFORE after=$(ls "$PICDIR" | wc -l) role=$(cur_role)"
}

{
echo "=== AUX/WIDE ATTEMPTS $(date) ==="
# front_aux attempt 2: longer settle + double tap (current lease already front_aux)
stop_units
echo "--- owner ---"; cat /run/nuxel-camera/owner.json; echo
photo_try F2_frontaux_retry 60

# front_aux attempt 3: fresh generation cycle rear_main -> front_aux
stop_units
systemctl start nuxel-camera-switch@rear_main.service; sleep 20
systemctl start nuxel-camera-switch@front_aux.service; sleep 45
echo "--- owner after cycle ---"; cat /run/nuxel-camera/owner.json; echo
photo_try F3_frontaux_cycle 60

# rear_wide attempt 4: fps 30 override
cp -a "$CAL" /root/m16/backup-calibration-s5k3p9.json
python3 -c "
import json
p='/etc/nuxel/camera/calibration/s5k3p9-rear-ultrawide.json'
d=json.load(open(p)); d['fps']=30; d['note']='M16 attempt4: 30fps override (60fps native post-boot#3 starved)'; json.dump(d,open(p,'w'),indent=2)"
echo "--- profile now ---"; python3 -c "import json;print(json.load(open('/etc/nuxel/camera/calibration/s5k3p9-rear-ultrawide.json'))['fps'])"
stop_units
systemctl start nuxel-camera-switch@rear_wide.service; sleep 45
echo "--- owner after rear_wide 30fps switch ---"; cat /run/nuxel-camera/owner.json; echo
journalctl -u nuxel-camera-provider --since "-1 min" --no-pager 2>/dev/null | grep -viE "vulkan|MESA|TU: error" | tail -15
photo_try W4_rearwide_30fps 60

echo "AUX/WIDE ATTEMPTS DONE $(date)"
} > "$G/aux-wide.log" 2>&1
