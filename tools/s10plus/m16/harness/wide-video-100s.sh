#!/bin/bash
# ONYX M16 — rear_wide@30fps post-boot: 100s Snapshot recording spanning burst cycle, dual beeps
G=/root/m16/diag; ACT="XDG_RUNTIME_DIR=/run/nuxel-wayland /usr/lib/nuxel/nuxel-foreign-toplevel activate org.gnome.Snapshot"
KF=/home/nuxel/.var/app/org.gnome.Snapshot/config/glib-2.0/settings/keyfile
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
{
echo "=== WIDE-VIDEO-100s $(date) ==="
ROLE=$(python3 -c "import json;print(json.load(open('/run/nuxel-camera/owner.json'))['sensor'])"); echo "ROLE=$ROLE"
set_mode video
stop_units
BEFORE=$(ls "$VIDDIR" | wc -l)
launch_app; sleep 35
U=$(latest_unit); echo "UNIT=$U ACTIVE=$(systemctl is-active $U)"
eval $ACT; sleep 1
echo "tap 360 1425" >> /tmp/touch.in; echo "record-start tap $(date +%T)"
OK=0; for i in $(seq 1 15); do sleep 1; N=$(ls "$VIDDIR" | wc -l); [ "$N" -gt "$BEFORE" ] && OK=1 && break; done
echo "REC_STARTED=$OK"
sleep 24
su -s /bin/bash nuxel -c "XDG_RUNTIME_DIR=/run/user/1000 pw-play /root/m16/beep.wav" &
echo "beep#1 at t~25s $(date +%T)"
sleep 40
su -s /bin/bash nuxel -c "XDG_RUNTIME_DIR=/run/user/1000 pw-play /root/m16/beep.wav" &
echo "beep#2 at t~65s $(date +%T)"
sleep 30
eval $ACT; sleep 1
echo "tap 360 1425" >> /tmp/touch.in; echo "stop tap $(date +%T) (t~100s)"
sleep 10
AFTER=$(ls "$VIDDIR" | wc -l)
NEW=$(ls -t "$VIDDIR" | head -1)
echo "WIDE100_RESULT started=$OK before=$BEFORE after=$AFTER newest=$NEW size=$(stat -c %s "$VIDDIR/$NEW" 2>/dev/null)"
F="$VIDDIR/$NEW"
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,nb_frames -show_entries format=duration,size -of default=nw=1 "$F" 2>&1 | head -16
su -s /bin/bash nuxel -c "ffmpeg -hide_banner -i '$F' -af volumedetect -f null -" 2>&1 | grep -E "mean_volume|max_volume"
ffmpeg -v error -i "$F" -af "astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.Peak_level:file=/tmp/wide100-meta.txt" -f null - 2>/dev/null
python3 -c "
import re
cur_t=None; events=[]
for ln in open('/tmp/wide100-meta.txt'):
    m=re.search(r'pts_time:([0-9.]+)',ln)
    if m: cur_t=float(m.group(1))
    m2=re.search(r'Peak_level=(-?[0-9.]+)',ln)
    if m2 and cur_t is not None: events.append((cur_t,float(m2.group(1))))
buckets={}
for t,v in events:
    b=int(t)
    if b not in buckets or v>buckets[b]: buckets[b]=v
loud=sorted([(b,round(v,1)) for b,v in buckets.items() if v>-45])
print('audio_events',len(events),'last_t',round(events[-1][0],1) if events else 0)
print('loud_seconds:',loud[:30])
" 2>/dev/null || echo "no audio stream or no meta"
ffmpeg -y -v info -ss 0 -t 40 -i "$F" -vf signalstats,metadata=print -f null - 2>/tmp/wide100-yavg.txt
python3 /root/m16/yavg-parse.py /tmp/wide100-yavg.txt 0 40 2>&1 | tail -5
echo "WIDE-VIDEO-100s DONE $(date)"
} > "$G/wide100.log" 2>&1
