#!/bin/bash
# ONYX M16 Gate 06 — permissions & lifecycle battery for org.gnome.Snapshot (independent Flatpak camera)
APP=org.gnome.Snapshot

# Mission 16 post-reboot: pwa-host FIFO launcher no-ops (fresh boot too — launcher registry lost);
# direct systemd-run transient unit is form-identical to pwa-host's own nuxel-app-snapshot-* units.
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
  log "launched $U"
}
PERMD="python3 /usr/lib/nuxel/nuxel-permissions/nuxel-permd.py"
KF=/home/nuxel/.var/app/org.gnome.Snapshot/config/glib-2.0/settings/keyfile
PICDIR=/home/nuxel/Pictures/Camera
VIDDIR=/home/nuxel/Videos/Camera
REC_DIR="/var/lib/nuxel/media/videos/Nuxel Camera"
G=/root/m16/gate06
ACT="XDG_RUNTIME_DIR=/run/nuxel-wayland /usr/lib/nuxel/nuxel-foreign-toplevel activate org.gnome.Snapshot"
mkdir -p "$G"
SUM=$G/SUMMARY.txt; : > "$SUM"
log() { echo "[$(date +%T)] $*"; }
note() { echo "$1: $2" | tee -a "$SUM"; }

stop_units() { for u in $(systemctl list-units --type=service --all | grep -oE "nuxel-app-snapshot-[0-9]+\.service"); do systemctl stop "$u" 2>/dev/null; done; sleep 3; }
latest_unit() { systemctl list-units --type=service --all | grep -oE "nuxel-app-snapshot-[0-9]+\.service" | sort | tail -1; }
set_mode() { python3 -c "
import re,sys
p=sys.argv[1]
s=open(p).read()
s=re.sub(r\"capture-mode='[^']*'\", \"capture-mode='%s'\" % sys.argv[2], s)
open(p,'w').write(s)
" "$KF" "$1"; chown nuxel:nuxel "$KF"; }
cur_role() { python3 -c "import json;print(json.load(open('/run/nuxel-camera/owner.json'))['sensor'])" 2>/dev/null || echo unknown; }
wait_for_role() { sleep 30; }

# ---------- P0 baseline ----------
{
echo "=== P0 BASELINE $(date) ==="; uptime
echo "--- permd show ---"; $PERMD show $APP 2>&1
echo "--- privacy camera.json ---"; cat /etc/nuxel/privacy/camera.json
echo "--- privacy microphone.json ---"; cat /etc/nuxel/privacy/microphone.json
echo "--- owner.json ---"; cat /run/nuxel-camera/owner.json 2>/dev/null; echo
echo "--- worker audit PRE ---"; ps -eo pid,etime,pcpu,args | grep -E "nuxel-camera|nuxel_camera|nuxel-isp" | grep -v grep
} > "$G/P0.log" 2>&1
note P0 "baseline captured; role=$(cur_role)"

# ---------- P1 camera granted functional photo ----------
{
echo "=== P1 CAMERA_GRANTED PHOTO $(date) ==="
stop_units; set_mode photo
R=$(cur_role); echo "ROLE=$R"
BEFORE=$(ls "$PICDIR" | wc -l)
launch_app
wait_for_role
U=$(latest_unit); echo "UNIT=$U ACTIVE=$(systemctl is-active $U)"
echo "tap 360 1425" >> /tmp/touch.in; log P1 tap sent
OK=0; for i in $(seq 1 10); do sleep 1; N=$(ls "$PICDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
if [ $OK -ne 1 ]; then eval $ACT; sleep 1; echo "tap 360 1425" >> /tmp/touch.in; for i in $(seq 1 10); do sleep 1; N=$(ls "$PICDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done; fi
AFTER=$(ls "$PICDIR" | wc -l)
NEW=$(ls -t "$PICDIR" | head -1)
echo "P1_RESULT ok=$OK before=$BEFORE after=$AFTER newest=$NEW"
ffprobe -v error -show_entries stream=codec_name,width,height -of default=nw=1 "$PICDIR/$NEW" 2>&1 | head -4
identify -verbose "$PICDIR/$NEW" 2>/dev/null | grep -iE "exif:(software|model)" | head -4
} > "$G/P1.log" 2>&1
P1_OK=$(grep -oP 'P1_RESULT ok=\d' "$G/P1.log" | grep -oP '\d$')
note P1 "camera-granted capture ok=$P1_OK role=$(cur_role)"

# ---------- P2 camera denied ----------
{
echo "=== P2 CAMERA_DENIED $(date) ==="
$PERMD revoke $APP camera 2>&1; echo "--- store after revoke ---"; cat /var/lib/nuxel/permissions/$APP.json 2>/dev/null; echo
stop_units; set_mode photo
BEFORE=$(ls "$PICDIR" | wc -l)
launch_app
wait_for_role
U=$(latest_unit); echo "UNIT=$U ACTIVE=$(systemctl is-active $U)"
echo "tap 360 1425" >> /tmp/touch.in; log P2 tap sent
sleep 12
AFTER=$(ls "$PICDIR" | wc -l)
echo "P2_RESULT before=$BEFORE after=$AFTER (expect no new file)"
echo "--- unit journal tail ---"; journalctl -u "$U" --no-pager -n 40 2>/dev/null | tail -30
} > "$G/P2.log" 2>&1
P2_NEW=$(grep -oP 'P2_RESULT before=\d+ after=\d+' "$G/P2.log")
note P2 "camera-denied: $P2_NEW"

# ---------- P3 restoration ----------
{
echo "=== P3 CAMERA_RESTORED $(date) ==="
$PERMD grant $APP camera --duration always 2>&1; echo "--- show ---"; $PERMD show $APP 2>&1 | head -6
stop_units; set_mode photo
BEFORE=$(ls "$PICDIR" | wc -l)
launch_app
wait_for_role
U=$(latest_unit); echo "UNIT=$U ACTIVE=$(systemctl is-active $U)"
echo "tap 360 1425" >> /tmp/touch.in; log P3 tap sent
OK=0; for i in $(seq 1 10); do sleep 1; N=$(ls "$PICDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
if [ $OK -ne 1 ]; then eval $ACT; sleep 1; echo "tap 360 1425" >> /tmp/touch.in; for i in $(seq 1 10); do sleep 1; N=$(ls "$PICDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done; fi
AFTER=$(ls "$PICDIR" | wc -l)
echo "P3_RESULT ok=$OK before=$BEFORE after=$AFTER newest=$(ls -t "$PICDIR" | head -1)"
} > "$G/P3.log" 2>&1
note P3 "restoration: $(grep -oP 'P3_RESULT ok=\d' "$G/P3.log")"

# ---------- record helper for P4-P7 ----------
record_once() { # $1=label $2=extra_cmd_before_stop(optional) -> writes /root/m16/gate06/rec-$1.env-ish lines
  local L=$1
  set_mode video
  stop_units
  BEFORE=$(ls "$VIDDIR" | wc -l)
  launch_app
  wait_for_role
  U=$(latest_unit); echo "UNIT=$U ACTIVE=$(systemctl is-active $U)"
  echo "tap 360 1425" >> /tmp/touch.in; log "$L record-start tap"
  OK=0; for i in $(seq 1 10); do sleep 1; N=$(ls "$VIDDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
  if [ $OK -ne 1 ]; then eval $ACT; sleep 1; echo "tap 360 1425" >> /tmp/touch.in; for i in $(seq 1 10); do sleep 1; N=$(ls "$VIDDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done; fi
  echo "${L}_REC_STARTED=$OK"
  DET=$(date +%s.%N)
  su -s /bin/bash nuxel -c "XDG_RUNTIME_DIR=/run/user/1000 pw-play /root/m16/beep.wav" &
  sleep 16
  eval $ACT; sleep 1
  echo "tap 360 1425" >> /tmp/touch.in; log "$L stop tap"
  sleep 6
  AFTER=$(ls "$VIDDIR" | wc -l)
  NEW=$(ls -t "$VIDDIR" | head -1)
  echo "${L}_RESULT started=$OK before=$BEFORE after=$AFTER newest=$NEW"
  ffprobe -v error -show_entries stream=codec_type,codec_name -show_entries format=duration -of default=nw=1 "$VIDDIR/$NEW" 2>&1 | head -8
  su -s /bin/bash nuxel -c "ffmpeg -hide_banner -i '$VIDDIR/$NEW' -af volumedetect -f null -" 2>&1 | grep -E "mean_volume|max_volume"
  echo "$NEW" > "$G/last-rec-$L.txt"
}

# ---------- P4 mic granted ----------
{
echo "=== P4 MIC_GRANTED $(date) ==="
$PERMD grant $APP microphone --duration always 2>&1
record_once P4
} > "$G/P4.log" 2>&1
note P4 "mic-granted: $(grep -oP 'P4_RESULT started=\d' "$G/P4.log") $(grep -E 'max_volume' "$G/P4.log" | head -1)"

# ---------- P5 mic denied ----------
{
echo "=== P5 MIC_DENIED $(date) ==="
$PERMD deny $APP microphone 2>&1; echo "--- store ---"; cat /var/lib/nuxel/permissions/$APP.json 2>/dev/null; echo
record_once P5
} > "$G/P5.log" 2>&1 || true
note P5 "mic-denied: $(grep -oP 'P5_RESULT started=\d' "$G/P5.log") $(grep -E 'max_volume|codec_type=audio' "$G/P5.log" | head -2 | tr '\n' ' ')"

# ---------- P6 mic restored ----------
{
echo "=== P6 MIC_RESTORED $(date) ==="
$PERMD grant $APP microphone --duration always 2>&1
record_once P6
} > "$G/P6.log" 2>&1 || true
note P6 "mic-restored: $(grep -oP 'P6_RESULT started=\d' "$G/P6.log") $(grep -E 'max_volume' "$G/P6.log" | head -1)"

# ---------- P7 live revocation mid-recording ----------
{
echo "=== P7 LIVE_REVOCATION $(date) ==="
set_mode video; stop_units
BEFORE=$(ls "$VIDDIR" | wc -l)
launch_app
wait_for_role
U=$(latest_unit); echo "UNIT=$U ACTIVE=$(systemctl is-active $U)"
echo "tap 360 1425" >> /tmp/touch.in; log P7 record-start tap
OK=0; for i in $(seq 1 10); do sleep 1; N=$(ls "$VIDDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
echo "P7_REC_STARTED=$OK"
sleep 8
NEW=$(ls -t "$VIDDIR" | head -1)
S1=$(stat -c %s "$VIDDIR/$NEW" 2>/dev/null)
$PERMD revoke $APP camera 2>&1; log P7 camera revoked MID-REC
sleep 4
S2=$(stat -c %s "$VIDDIR/$NEW" 2>/dev/null)
echo "P7_FILE_GROWTH size_before_revoke=$S1 size_after_4s=$S2 file=$NEW"
eval $ACT; sleep 1
echo "tap 360 1425" >> /tmp/touch.in; log P7 stop tap
sleep 6
AFTER=$(ls "$VIDDIR" | wc -l)
FINAL=$(ls -t "$VIDDIR" | head -1)
echo "P7_RESULT after=$AFTER final=$FINAL"
ffprobe -v error -show_entries format=duration,size -of default=nw=1 "$VIDDIR/$FINAL" 2>&1 | head -4; echo "ffprobe_rc=$?"
echo "--- unit journal tail ---"; journalctl -u "$U" --no-pager -n 30 2>/dev/null | tail -20
$PERMD grant $APP camera --duration always 2>&1
} > "$G/P7.log" 2>&1 || true
note P7 "live-revocation: $(grep -oP 'P7_FILE_GROWTH.*' "$G/P7.log" | head -1)"

# ---------- P8 identity isolation (Snapshot denied vs CameraPWA REST) ----------
{
echo "=== P8 IDENTITY_ISOLATION $(date) ==="
$PERMD revoke $APP camera 2>&1; echo "--- snapshot store ---"; cat /var/lib/nuxel/permissions/$APP.json 2>/dev/null; echo
ls /var/lib/nuxel/permissions/ ; echo "--- camerapwa store ---"; cat /var/lib/nuxel/permissions/org.nuxel.CameraPWA.json 2>/dev/null; echo
# Snapshot side: shutter dead while denied
set_mode photo; stop_units
BEFORE_P=$(ls "$PICDIR" | wc -l)
launch_app
wait_for_role
echo "tap 360 1425" >> /tmp/touch.in; log "P8 snapshot tap denied"
sleep 12
AFTER_P=$(ls "$PICDIR" | wc -l)
echo "P8_SNAPSHOT before=$BEFORE_P after=$AFTER_P (expect no new photo)"
# CameraPWA side: independent identity records via REST
TOK=$(/root/m16/tok.sh org.nuxel.CameraPWA)
echo "TOKEN_LEN=${#TOK}"
RSTART=$(curl -s -X POST http://127.0.0.1:8080/api/v1/camera/record/start -H "Authorization: Bearer $TOK" -H "Content-Type: application/json" -d '{"app_id":"org.nuxel.CameraPWA"}')
echo "P8_RECORD_START=$RSTART"
RID=$(python3 -c "import sys,json;print(json.loads(sys.argv[1]).get('recording_id',''))" "$RSTART")
sleep 6
su -s /bin/bash nuxel -c "XDG_RUNTIME_DIR=/run/user/1000 pw-play /root/m16/beep.wav" &
sleep 8
RSTOP=$(curl -s -X POST http://127.0.0.1:8080/api/v1/camera/record/stop -H "Authorization: Bearer $TOK" -H "Content-Type: application/json" -d "{\"app_id\":\"org.nuxel.CameraPWA\",\"recording_id\":\"$RID\"}")
echo "P8_RECORD_STOP=$RSTOP"
sleep 12
mkdir -p "$REC_DIR" 2>/dev/null
NEWEST_REC=$(ls -t "$REC_DIR" 2>/dev/null | head -1)
echo "P8_NEWEST_REC=$NEWEST_REC in $REC_DIR"
if [ -n "$NEWEST_REC" ]; then
  ffprobe -v error -show_entries stream=codec_type,codec_name,width,height -show_entries format=duration,size -of default=nw=1 "$REC_DIR/$NEWEST_REC" 2>&1 | head -10
  su -s /bin/bash nuxel -c "ffmpeg -hide_banner -i '$REC_DIR/$NEWEST_REC' -af volumedetect -f null -" 2>&1 | grep -E "mean_volume|max_volume"
fi
$PERMD grant $APP camera --duration always 2>&1; echo "--- snapshot restored ---"; $PERMD show $APP 2>&1 | head -4
} > "$G/P8.log" 2>&1 || true
note P8 "isolation: $(grep -oP 'P8_SNAPSHOT.*' "$G/P8.log" | head -1) | rec_start=$(grep -oP 'P8_RECORD_START=.{0,120}' "$G/P8.log" | head -1)"

# ---------- P9 global camera disable (privacy) ----------
{
echo "=== P9 GLOBAL_CAMERA_DISABLE $(date) ==="
python3 -c "
import json,time
p='/etc/nuxel/privacy/camera.json'
d=json.load(open(p))
d['blocked']=True; d['source']='user'; d['updated_at']=time.time()
json.dump(d,open(p,'w'),indent=2)
print('camera blocked=true')
"
cat /etc/nuxel/privacy/camera.json
set_mode photo; stop_units
BEFORE_P=$(ls "$PICDIR" | wc -l)
launch_app
wait_for_role
U=$(latest_unit); echo "UNIT=$U ACTIVE=$(systemctl is-active $U)"
echo "tap 360 1425" >> /tmp/touch.in; log P9 "tap (privacy blocked)"
sleep 12
AFTER_P=$(ls "$PICDIR" | wc -l)
echo "P9_SNAPSHOT before=$BEFORE_P after=$AFTER_P (expect no new photo)"
journalctl -u "$U" --no-pager -n 30 2>/dev/null | tail -15
TOK=$(/root/m16/tok.sh org.nuxel.CameraPWA)
RSTART=$(curl -s -X POST http://127.0.0.1:8080/api/v1/camera/record/start -H "Authorization: Bearer $TOK" -H "Content-Type: application/json" -d '{"app_id":"org.nuxel.CameraPWA"}')
echo "P9_CAMERAPWA_START=$RSTART (expect CAMERA_PRIVACY_BLOCKED 403)"
# restore
python3 -c "
import json,time
p='/etc/nuxel/privacy/camera.json'
d=json.load(open(p))
d['blocked']=False; d['updated_at']=time.time()
json.dump(d,open(p,'w'),indent=2)
print('camera blocked=false restored')
"
stop_units; set_mode photo
BEFORE_R=$(ls "$PICDIR" | wc -l)
launch_app
wait_for_role
echo "tap 360 1425" >> /tmp/touch.in; log P9 restore tap
OK=0; for i in $(seq 1 10); do sleep 1; N=$(ls "$PICDIR" | wc -l); [ "$N" -gt "$BEFORE_R" ] && OK=1 && break; done
if [ $OK -ne 1 ]; then eval $ACT; sleep 1; echo "tap 360 1425" >> /tmp/touch.in; for i in $(seq 1 10); do sleep 1; N=$(ls "$PICDIR" | wc -l); [ "$N" -gt "$BEFORE_R" ] && OK=1 && break; done; fi
echo "P9_RESTORE ok=$OK after=$(ls "$PICDIR" | wc -l)"
} > "$G/P9.log" 2>&1 || true
note P9 "global-disable: $(grep -oP 'P9_CAMERAPWA_START=.{0,80}' "$G/P9.log" | head -1) restore=$(grep -oP 'P9_RESTORE ok=\d' "$G/P9.log")"

# ---------- P10 privacy indication surfaces ----------
{
echo "=== P10 PRIVACY_INDICATION $(date) ==="
grep -n "privacy_blocked\|CAMERA_PRIVACY_BLOCKED\|MICROPHONE_BLOCKED" /usr/lib/nuxel/nuxel-bridge/api.py | head -12
systemctl is-active nuxel-notifications 2>&1
ls /sys/class/leds/
echo "NOTE: S10+ has no notification LED hardware; only torch-sec1/leds-sec1 sysfs. Indication surfaces = CAMERA_PRIVACY_BLOCKED error + privacy json state + CameraStatus.privacy_blocked."
} > "$G/P10.log" 2>&1 || true
note P10 "indication surfaces documented"

# ---------- P11 20 launch/close cycles ----------
{
echo "=== P11 LAUNCH_CLOSE x20 $(date) ==="
ACT_OK=0; EV_OK=0; STOP_OK=0
for i in $(seq 1 20); do
  stop_units
  launch_app
  sleep 8
  U=$(latest_unit)
  A=$(systemctl is-active "$U" 2>/dev/null)
  [ "$A" = active ] && ACT_OK=$((ACT_OK+1))
  E=$(journalctl -u "$U" --no-pager 2>/dev/null | grep -cE "surface_seen|native app evidence")
  [ "$E" -ge 1 ] && EV_OK=$((EV_OK+1))
  systemctl stop "$U" 2>/dev/null
  sleep 2
  S=$(systemctl is-active "$U" 2>/dev/null)
  [ "$S" != active ] && STOP_OK=$((STOP_OK+1))
  echo "cycle $i unit=$U active=$A evidence=$E stopped=$S"
done
echo "P11_RESULT active_ok=$ACT_OK/20 evidence_ok=$EV_OK/20 stop_ok=$STOP_OK/20"
} > "$G/P11.log" 2>&1 || true
note P11 "$(grep -oP 'P11_RESULT.*' "$G/P11.log")"

# ---------- P12 10 SIGKILL recovery cycles ----------
{
echo "=== P12 SIGKILL_RECOVERY x10 $(date) ==="
REC_OK=0; ASHPD_OK=0
for i in $(seq 1 10); do
  stop_units
  launch_app
  sleep 8
  U=$(latest_unit)
  PID=$(systemctl show -p MainPID --value "$U" 2>/dev/null)
  [ -z "$PID" ] || [ "$PID" = 0 ] && PID=$(pgrep -f "org.gnome.Snapshot" | head -1)
  echo "cycle $i unit=$U pid=$PID"
  if [ -n "$PID" ] && [ "$PID" != 0 ]; then kill -9 "$PID"; fi
  sleep 3
  launch_app
  sleep 12
  U2=$(latest_unit)
  A2=$(systemctl is-active "$U2" 2>/dev/null)
  [ "$A2" = active ] && REC_OK=$((REC_OK+1))
  J=$(journalctl -u "$U2" --no-pager 2>/dev/null | grep -cE "OpenPipeWireRemote|ashpd")
  [ "$J" -ge 1 ] && ASHPD_OK=$((ASHPD_OK+1))
  echo "cycle $i relaunch unit=$U2 active=$A2 ashpd_lines=$J"
done
echo "P12_RESULT recovered=$REC_OK/10 reacquisition_evidence=$ASHPD_OK/10"
} > "$G/P12.log" 2>&1 || true
note P12 "$(grep -oP 'P12_RESULT.*' "$G/P12.log")"

# ---------- P13 clean mic release ----------
{
echo "=== P13 MIC_RELEASE $(date) ==="
stop_units
su -s /bin/bash nuxel -c "XDG_RUNTIME_DIR=/run/user/1000 pactl list source-outputs short" 2>&1 | head -20
echo "--- grep snapshot clients ---"
su -s /bin/bash nuxel -c "XDG_RUNTIME_DIR=/run/user/1000 pactl list source-outputs" 2>&1 | grep -iC2 "snapshot\|gnome" | head -10
echo "P13: expect no Snapshot source-output clients after stops"
} > "$G/P13.log" 2>&1 || true
note P13 "mic release checked"

# ---------- P14 lease/worker audit POST ----------
{
echo "=== P14 WORKER_AUDIT_POST $(date) ==="
cat /run/nuxel-camera/owner.json 2>/dev/null; echo
ps -eo pid,etime,pcpu,args | grep -E "nuxel-camera|nuxel_camera|nuxel-isp" | grep -v grep
echo "--- snapshot units remaining ---"; systemctl list-units --type=service --all | grep -c nuxel-app-snapshot
} > "$G/P14.log" 2>&1 || true
note P14 "post-battery worker audit captured"

echo "=== GATE06 BATTERY DONE $(date) ===" | tee -a "$SUM"
