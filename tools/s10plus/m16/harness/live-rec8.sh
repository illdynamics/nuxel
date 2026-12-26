#!/bin/bash
# live-rec6: rear_tele A/V recording via direct User=nuxel systemd-run launch (pwa-host FIFO broken post-bridge-restart)
ROLE=rear_tele; DUR=20
KF=/home/nuxel/.var/app/org.gnome.Snapshot/config/glib-2.0/settings/keyfile
VIDDIR=/home/nuxel/Videos/Camera
LOG=/root/m16/liverec8-rear_tele.log
ACT="XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0 /usr/lib/nuxel/nuxel-foreign-toplevel activate org.gnome.Snapshot"
exec >"$LOG" 2>&1
echo "=== live-rec6 $ROLE $(date +%T) ==="
su -s /bin/bash nuxel -c "XDG_RUNTIME_DIR=/run/user/1000 pactl set-sink-volume alsa_output.hw_0_1 100%"
sleep 1
su -s /bin/bash nuxel -c "XDG_RUNTIME_DIR=/run/user/1000 pactl list sinks" 2>&1 | grep -iE "Volume:|Mute:" | head -4
for u in $(systemctl list-units --type=service --all | grep -oE "nuxel-app-snapshot-[0-9]+\.service"); do systemctl stop "$u"; done
sleep 3
rm -f "/home/nuxel/Videos/Camera/Recording from 2026-12-26 01-19-12.752066.mp4"
systemctl start nuxel-camera-switch@$ROLE.service; sleep 5
SENSOR=$(python3 -c "import json;print(json.load(open('/run/nuxel-camera/owner.json'))['sensor'])")
echo "OWNER_SENSOR=$SENSOR"
if [ "$SENSOR" != "$ROLE" ]; then systemctl start nuxel-camera-switch@$ROLE.service; sleep 5; SENSOR=$(python3 -c "import json;print(json.load(open('/run/nuxel-camera/owner.json'))['sensor'])"); echo "RETRY_SENSOR=$SENSOR"; fi
systemctl is-active nuxel-camera-provider
python3 -c "
import re,sys
p=sys.argv[1]
s=open(p).read()
s=re.sub(r\"capture-mode='[^']*'\", \"capture-mode='video'\", s)
open(p,'w').write(s)
" "$KF"; chown nuxel:nuxel "$KF"
BEFORE=$(ls "$VIDDIR" | wc -l)
TS=$(date +%s%3N); U="nuxel-app-snapshot-$TS.service"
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
  org.gnome.Snapshot
echo "UNIT=$U"
sleep 30
echo "ACTIVE=$(systemctl is-active $U)"
echo "CAMERABIN_ERRORS=$(journalctl -u "$U" -b --no-pager | grep -c 'Could not start camerabin')"
SENSOR2=$(python3 -c "import json;print(json.load(open('/run/nuxel-camera/owner.json'))['sensor'])")
echo "OWNER_SENSOR_PRE_TAP=$SENSOR2"
echo "tap 360 1425" >> /tmp/touch.in
echo "$(date +%T.%N) REC_START_TAP"
OK=0; N=0; for i in $(seq 1 12); do sleep 1; N=$(ls "$VIDDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
echo "ROUND1 started=$OK count=$N"
if [ $OK -ne 1 ]; then
  eval $ACT; sleep 1
  echo "tap 360 1425" >> /tmp/touch.in
  for i in $(seq 1 12); do sleep 1; N=$(ls "$VIDDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
  echo "ROUND2 started=$OK count=$N"
fi
DET=$(date +%s.%N)
echo "REC_DETECTED epoch=$DET started=$OK"
sleep 5
su -s /bin/bash nuxel -c "XDG_RUNTIME_DIR=/run/user/1000 pw-play /root/m16/beep.wav"
echo "$(date +%T.%N) BEEP_FIRED mid-recording"
sleep $((DUR-7))
eval $ACT; sleep 1
echo "tap 360 1425" >> /tmp/touch.in
echo "$(date +%T.%N) REC_STOP_TAP"
sleep 10
AFTER=$(ls "$VIDDIR" | wc -l)
NEW=$(ls -t "$VIDDIR" | head -1)
echo "VIDEO_RESULT started=$OK before=$BEFORE after=$AFTER newest=$NEW size=$(stat -c %s "$VIDDIR/$NEW" 2>/dev/null)"
if [ "$(stat -c %s "$VIDDIR/$NEW" 2>/dev/null)" = "0" ]; then
  echo "ZERO_BYTES — extra stop tap + wait"
  eval $ACT; sleep 1
  echo "tap 360 1425" >> /tmp/touch.in
  sleep 8
  echo "size_after_retry=$(stat -c %s "$VIDDIR/$NEW")"
fi
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate -show_entries format=duration,size -of default=nw=1 "$VIDDIR/$NEW" 2>&1 | head -10
echo "ffprobe_rc=$?"
su -s /bin/bash nuxel -c "ffmpeg -hide_banner -i '$VIDDIR/$NEW' -af volumedetect -f null -" 2>&1 | grep -E "mean_volume|max_volume"
ffmpeg -y -v info -i "$VIDDIR/$NEW" -vf signalstats,metadata=print -f null - 2>/root/m16/liverec8-yavg-rear_tele.txt
echo "YAVG lines=$(wc -l < /root/m16/liverec8-yavg-rear_tele.txt)"
python3 /root/m16/yavg-parse.py /root/m16/liverec8-yavg-rear_tele.txt 0 $DUR || true
ffmpeg -y -v error -i "$VIDDIR/$NEW" -vn -ac 1 -ar 44100 -f wav /root/m16/sync-audio-rear_tele.wav && echo WAV_OK
python3 /root/m16/sync-measure2.py /root/m16/sync-audio-rear_tele.wav /root/m16/liverec8-yavg-rear_tele.txt 1.5 || true
echo "=== DONE $(date +%T) ==="
