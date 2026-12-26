#!/bin/bash
# Clean finalized rear_wide recording — append-mode taps, fresh launch
ROLE=rear_wide; DUR=26
KF=/home/nuxel/.var/app/org.gnome.Snapshot/config/glib-2.0/settings/keyfile
VIDDIR=/home/nuxel/Videos/Camera
LOG=/root/m16/liverec3-rear_wide.log
ACT="XDG_RUNTIME_DIR=/run/nuxel-wayland /usr/lib/nuxel/nuxel-foreign-toplevel activate org.gnome.Snapshot"
exec >"$LOG" 2>&1
echo "=== live-rec3 $ROLE $(date +%T) ==="
for u in $(systemctl list-units --type=service --all | grep -oE "nuxel-app-snapshot-[0-9]+\.service"); do systemctl stop "$u"; done
sleep 3
SENSOR=$(python3 -c "import json;print(json.load(open('/run/nuxel-camera/owner.json'))['sensor'])" 2>/dev/null)
echo "OWNER_SENSOR=$SENSOR"
if [ "$SENSOR" != "$ROLE" ]; then systemctl start nuxel-camera-switch@$ROLE.service; sleep 5; SENSOR=$(python3 -c "import json;print(json.load(open('/run/nuxel-camera/owner.json'))['sensor'])"); echo "AFTER_SWITCH=$SENSOR"; fi
systemctl is-active nuxel-camera-provider
python3 -c "
import re,sys
p=sys.argv[1]
s=open(p).read()
s=re.sub(r\"capture-mode='[^']*'\", \"capture-mode='video'\", s)
open(p,'w').write(s)
" "$KF"; chown nuxel:nuxel "$KF"
BEFORE=$(ls "$VIDDIR" | wc -l)
printf "launch org.gnome.Snapshot\n" > /run/nuxel-pwa-host.cmd
sleep 30
U=$(systemctl list-units --type=service --all | grep -oE "nuxel-app-snapshot-[0-9]+\.service" | sort | tail -1)
echo "UNIT=$U ACTIVE=$(systemctl is-active $U)"
echo "CAMERABIN_ERRORS=$(journalctl -u "$U" -b --no-pager 2>/dev/null | grep -c 'Could not start camerabin')"
echo "tap 360 1425" >> /tmp/touch.in
echo "$(date +%T.%N) REC_START_TAP_ROUND1"
OK=0; for i in $(seq 1 12); do sleep 1; N=$(ls "$VIDDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
echo "ROUND1 started=$OK count=$N"
if [ $OK -ne 1 ]; then
  eval $ACT; sleep 1
  echo "tap 360 1425" >> /tmp/touch.in
  echo "$(date +%T.%N) REC_START_TAP_ROUND2"
  for i in $(seq 1 12); do sleep 1; N=$(ls "$VIDDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
  echo "ROUND2 started=$OK count=$N"
fi
DET=$(date +%s.%N)
echo "REC_DETECTED epoch=$DET started=$OK"
sleep 5
echo 15 > /sys/class/leds/leds-sec1/brightness
echo "$(date +%T.%N) LEDS_ON brightness=15"
sleep 4
echo 0 > /sys/class/leds/leds-sec1/brightness
echo "$(date +%T.%N) LEDS_OFF"
sleep 6
su -s /bin/bash nuxel -c "XDG_RUNTIME_DIR=/run/user/1000 pw-play /root/m16/bass.wav" &
echo 15 > /sys/class/leds/torch-sec1/brightness
echo "$(date +%T.%N) BURST_BASS_PLAYING + TORCH_ON"
sleep 3
echo 0 > /sys/class/leds/torch-sec1/brightness
echo "$(date +%T.%N) TORCH_OFF"
sleep 8
eval $ACT; sleep 1
echo "tap 360 1425" >> /tmp/touch.in
echo "$(date +%T.%N) REC_STOP_TAP"
sleep 10
AFTER=$(ls "$VIDDIR" | wc -l)
NEW=$(ls -t "$VIDDIR" | head -1)
echo "VIDEO_RESULT started=$OK before=$BEFORE after=$AFTER newest=$NEW"
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate -show_entries format=duration,size -of default=nw=1 "$VIDDIR/$NEW" 2>&1 | head -10
echo "ffprobe_rc=$?"
su -s /bin/bash nuxel -c "ffmpeg -hide_banner -i '$VIDDIR/$NEW' -af volumedetect -f null -" 2>&1 | grep -E "mean_volume|max_volume"
ffmpeg -y -v error -i "$VIDDIR/$NEW" -vf signalstats,metadata=print -f null - 2>/root/m16/liverec3-yavg-rear_wide.txt
echo "YAVG lines=$(wc -l < /root/m16/liverec3-yavg-rear_wide.txt)"
python3 /root/m16/yavg-parse.py /root/m16/liverec3-yavg-rear_wide.txt 0 $DUR || true
echo "=== DONE $(date +%T) ==="
