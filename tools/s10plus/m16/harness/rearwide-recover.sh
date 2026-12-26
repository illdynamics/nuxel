#!/bin/bash
# ONYX M16 — attempt 2: heal rear_wide post-boot#3 (fresh switch; provider restart fallback)
G=/root/m16/diag; ACT="XDG_RUNTIME_DIR=/run/nuxel-wayland /usr/lib/nuxel/nuxel-foreign-toplevel activate org.gnome.Snapshot"
KF=/home/nuxel/.var/app/org.gnome.Snapshot/config/glib-2.0/settings/keyfile
PICDIR=/home/nuxel/Pictures/Camera; VIDDIR=/home/nuxel/Videos/Camera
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

{
echo "=== REARWIDE RECOVERY $(date) ==="
echo "--- provider journal since T1 connect (03:52+) ---"
journalctl -u nuxel-camera-provider --since "03:52:00" --no-pager 2>/dev/null | grep -viE "vulkan|MESA|TU: error" | tail -40

# W1: fresh switch to rear_wide (attempt 2)
stop_units
systemctl start nuxel-camera-switch@rear_wide.service 2>&1; echo "W1 switch rc=$?"
sleep 30; echo "--- owner after W1 switch ---"; cat /run/nuxel-camera/owner.json; echo
set_mode photo
BEFORE=$(ls "$PICDIR" | wc -l)
launch_app; sleep 30
U=$(latest_unit); echo "UNIT=$U ACTIVE=$(systemctl is-active $U)"
eval $ACT; sleep 1
echo "tap 360 1425" >> /tmp/touch.in; echo "W1 tap sent $(date +%T)"
OK=0; for i in $(seq 1 15); do sleep 1; N=$(ls "$PICDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
echo "W1_RESULT ok=$OK before=$BEFORE after=$(ls "$PICDIR" | wc -l) role=$(cur_role)"

if [ $OK -ne 1 ]; then
  # W2: provider restart fallback while leased rear_wide
  echo "--- W2: restarting provider ---"
  stop_units
  systemctl restart nuxel-camera-provider; sleep 25
  echo "--- owner after provider restart ---"; cat /run/nuxel-camera/owner.json; echo
  journalctl -u nuxel-camera-provider --since "-1 min" --no-pager 2>/dev/null | grep -viE "vulkan|MESA|TU: error" | tail -25
  set_mode photo
  BEFORE=$(ls "$PICDIR" | wc -l)
  launch_app; sleep 30
  U=$(latest_unit); echo "UNIT=$U ACTIVE=$(systemctl is-active $U)"
  eval $ACT; sleep 1
  echo "tap 360 1425" >> /tmp/touch.in; echo "W2 tap sent $(date +%T)"
  OK=0; for i in $(seq 1 15); do sleep 1; N=$(ls "$PICDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
  echo "W2_RESULT ok=$OK before=$BEFORE after=$(ls "$PICDIR" | wc -l) role=$(cur_role)"
fi
echo "RECOVERY DONE $(date)"
} > "$G/rearwide-recover.log" 2>&1
