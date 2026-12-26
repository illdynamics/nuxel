#!/bin/bash
# ONYX M16 diag — discriminate tap-dead vs frames-dead per role (post-boot#3)
G=/root/m16/diag; mkdir -p "$G"
ACT="XDG_RUNTIME_DIR=/run/nuxel-wayland /usr/lib/nuxel/nuxel-foreign-toplevel activate org.gnome.Snapshot"
KF=/home/nuxel/.var/app/org.gnome.Snapshot/config/glib-2.0/settings/keyfile
PICDIR=/home/nuxel/Pictures/Camera
VIDDIR=/home/nuxel/Videos/Camera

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

try_capture() { # $1=label ; photo mode, tap shutter, poll 15s
  local L=$1
  stop_units; set_mode photo
  BEFORE=$(ls "$PICDIR" | wc -l)
  launch_app
  sleep 30
  U=$(latest_unit); echo "UNIT=$U ACTIVE=$(systemctl is-active $U)"
  eval $ACT; sleep 1
  echo "tap 360 1425" >> /tmp/touch.in; echo "$L tap sent $(date +%T)"
  OK=0; for i in $(seq 1 15); do sleep 1; N=$(ls "$PICDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
  echo "${L}_RESULT ok=$OK before=$BEFORE after=$(ls "$PICDIR" | wc -l) role=$(cur_role)"
  echo "--- unit journal (filtered, tail 45) ---"
  journalctl -u "$U" --no-pager 2>/dev/null | grep -viE "vulkan|MESA|TU: error|panfrost|radv|asahi|freedreno|hk_physical" | tail -45
}

{
echo "=== DIAG $(date) ==="
echo "--- owner PRE ---"; cat /run/nuxel-camera/owner.json 2>/dev/null; echo
echo "--- provider journal (filtered tail 60) ---"
journalctl -u nuxel-camera-provider --no-pager -n 300 2>/dev/null | grep -viE "vulkan|MESA|TU: error" | tail -60
echo "--- runtime journal (filtered tail 30) ---"
journalctl -u nuxel-camera-runtime --no-pager -n 100 2>/dev/null | grep -viE "vulkan|MESA" | tail -30
echo "--- pw camera nodes ---"
XDG_RUNTIME_DIR=/run/nuxel-wayland pw-dump > /tmp/pwdump.json 2>/dev/null
python3 /root/m16/diag-pwdump.py

# T1: current role (rear_wide) photo capture attempt
try_capture T1_rearwide

# T2: switch to rear_tele, retry
stop_units
systemctl start nuxel-camera-switch@rear_tele.service 2>&1; echo "switch rc=$?"
sleep 30; echo "--- owner after rear_tele switch ---"; cat /run/nuxel-camera/owner.json 2>/dev/null; echo
try_capture T2_rearteleg

# T3: switch to front_main, retry
stop_units
systemctl start nuxel-camera-switch@front_main.service 2>&1; echo "switch rc=$?"
sleep 30; echo "--- owner after front_main switch ---"; cat /run/nuxel-camera/owner.json 2>/dev/null; echo
try_capture T3_frontmain

echo "DIAG DONE $(date)"
} > "$G/diag.log" 2>&1
