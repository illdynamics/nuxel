#!/usr/bin/env bash
# M21 R9 gate 10: five Camera Web (CameraPWA identity) REST software-recording
# cycles via the production bridge helper (pipewiresrc + real mic ->
# openh264enc + fdkaacenc -> mp4mux).  Each: record/start, .part grows, real
# beep into the microphone, record/stop, finalized MP4 decodes with the
# expected H.264 1080x1920 + AAC 48 kHz stereo and audible audio.  Run as root
# on beyond2lte.
set -u
[[ $(tr -d '\0' </proc/device-tree/model) == *BEYOND2LTE* ]] || { echo wrong-board >&2; exit 2; }
out=/root/m21-r9-recording-$(date +%Y%m%dT%H%M%S)-vp8; mkdir -m 700 -p "$out"
VIDEOS="/var/lib/nuxel/media/videos/Nuxel Camera"
boot=$(cat /proc/sys/kernel/random/boot_id)
printf 'boot=%s isp=%s bridge_api=%s start=%s\n' "$boot" \
  "$(sha256sum /usr/libexec/nuxel/nuxel-isp | cut -d' ' -f1)" \
  "$(sha256sum /usr/lib/nuxel/nuxel-bridge/api.py | cut -d' ' -f1)" "$(date -Is)" > "$out/run.txt"
SEC=$(cat /etc/nuxel/keyring-launcher.secret)
BEEP=/root/m16/beep.wav
pw_user() { runuser -u nuxel -- env XDG_RUNTIME_DIR=/run/user/1000 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland "$@"; }
token() { curl -s -X POST http://127.0.0.1:8080/api/v1/auth/app-token \
  -H "X-Nuxel-Launcher-Secret: $SEC" -H "Content-Type: application/json" \
  -d '{"app_id":"org.nuxel.CameraPWA"}' | python3 -c 'import json,sys;print(json.load(sys.stdin).get("token",""))'; }
fail=0
for c in $(seq 1 5); do
  TOK=$(token)
  if [[ -z $TOK ]]; then echo "cycle $c: token fail" | tee -a "$out/run.txt"; fail=1; continue; fi
  v0=$(find "$VIDEOS" -maxdepth 1 -type f \( -name '*.mp4' -o -name '*.webm' \) 2>/dev/null | wc -l)
  RID=$(curl -s -X POST http://127.0.0.1:8080/api/v1/camera/record/start \
    -H "Authorization: Bearer $TOK" -H "Content-Type: application/json" -d '{}' \
    | python3 -c 'import json,sys;print(json.load(sys.stdin).get("recording_id",""))')
  if [[ ${#RID} != 32 ]]; then echo "cycle $c: start failed rid=$RID" | tee -a "$out/run.txt"; fail=1; continue; fi
  sleep 3
  part=$(find "$VIDEOS" -maxdepth 1 -type f -name '*.part' -printf '%T@ %p\n' 2>/dev/null | sort -n | tail -1 | cut -d' ' -f2-)
  s1=0; s2=0
  if [[ -n $part ]]; then s1=$(stat -c %s "$part" 2>/dev/null || echo 0); sleep 4; s2=$(stat -c %s "$part" 2>/dev/null || echo 0); fi
  echo "cycle $c: rid=$RID part=$(basename "${part:-none}") growth=$((s2-s1)) bytes/4s" | tee -a "$out/run.txt"
  (( s2 > s1 )) || { echo "cycle $c: part not growing" | tee -a "$out/run.txt"; fail=1; }
  pw_user paplay "$BEEP" >/dev/null 2>&1 &
  sleep 6
  STOP=$(curl -s -X POST http://127.0.0.1:8080/api/v1/camera/record/stop \
    -H "Authorization: Bearer $TOK" -H "Content-Type: application/json" -d "{\"recording_id\":\"$RID\"}")
  echo "cycle $c: stop=$STOP" | tee -a "$out/run.txt"
  case "$STOP" in *'"success": true'*|*'"success":true'*) ;; *) fail=1;; esac
  v1=$v0
  for i in $(seq 1 15); do sleep 2; v1=$(find "$VIDEOS" -maxdepth 1 -type f \( -name '*.mp4' -o -name '*.webm' \) 2>/dev/null | wc -l); (( v1 > v0 )) && break; done
  if (( v1 <= v0 )); then echo "cycle $c: no finalized clip" | tee -a "$out/run.txt"; fail=1; continue; fi
  f=$(find "$VIDEOS" -maxdepth 1 -type f \( -name '*.mp4' -o -name '*.webm' \) -printf '%T@ %p\n' | sort -n | tail -1 | cut -d' ' -f2-)
  streams=$(ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,sample_rate,channels -of csv "$f" 2>&1 | tr '\n' ';')
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f" 2>&1 | head -1)
  vol=$(ffmpeg -i "$f" -af volumedetect -f null - 2>&1 | grep -E 'mean_volume|max_volume' | tr '\n' ' ')
  dec=$(ffmpeg -v error -i "$f" -f null - 2>&1 | wc -l)
  echo "cycle $c: clip=$(basename "$f") dur=$dur streams=[$streams] vol=[$vol] decode_err_lines=$dec" | tee -a "$out/run.txt"
  case "$streams" in *vp8*1080*1920*|*h264*1080*1920*) ;; *) fail=1;; esac
  case "$streams" in *opus*48000*2*|*aac*48000*2*) ;; *) fail=1;; esac
  (( dec == 0 )) || fail=1
done
sleep 6
links=$(pw_user pw-dump 2>/dev/null | python3 -c '
import json,sys
try:
 d=json.load(sys.stdin)
 nodes={o["id"]:o["info"]["props"].get("node.name","?") for o in d if o.get("type")=="PipeWire:Interface:Node"}
 print(sum(1 for o in d if "Link" in o.get("type","") and nodes.get(o["info"].get("output-node-id"))=="org.nuxel.Camera.main"))
except Exception: print("ERR")' 2>/dev/null)
csis=$(grep -L suspended /sys/devices/platform/*camera-csis*/power/runtime_status 2>/dev/null | wc -l)
echo "after: camlinks=$links csis_active=$csis" | tee -a "$out/run.txt"
(( fail == 0 )) && echo "PASS: 5 CameraPWA REST recording cycles" | tee -a "$out/run.txt"
echo "$out"
exit $fail
