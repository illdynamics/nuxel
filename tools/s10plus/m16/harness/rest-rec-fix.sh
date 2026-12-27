#!/bin/bash
# stop the stale P8 recording, then fresh start/stop cycle on current role
G=/root/m16/diag; REC_DIR="/var/lib/nuxel/media/videos/Nuxel Camera"
{
echo "=== REST-REC-FIX $(date) ==="
ROLE=$(python3 -c "import json;print(json.load(open('/run/nuxel-camera/owner.json'))['sensor'])")
echo "ROLE=$ROLE"
TOK=$(/root/m16/tok.sh org.nuxel.CameraPWA); echo "TOKEN_LEN=${#TOK}"
RSTOP0=$(curl -s -X POST http://127.0.0.1:8080/api/v1/camera/record/stop -H "Authorization: Bearer $TOK" -H "Content-Type: application/json" -d '{"app_id":"org.nuxel.CameraPWA","recording_id":"433822a7d70d4da382256bfdf269d41f"}')
echo "STOP_STALE=$RSTOP0"
sleep 5
RSTART=$(curl -s -X POST http://127.0.0.1:8080/api/v1/camera/record/start -H "Authorization: Bearer $TOK" -H "Content-Type: application/json" -d '{"app_id":"org.nuxel.CameraPWA"}')
echo "START=$RSTART"
RID=$(python3 -c "import sys,json;print(json.loads(sys.argv[1]).get('recording_id',''))" "$RSTART")
echo "RID=$RID"
sleep 5
su -s /bin/bash nuxel -c "XDG_RUNTIME_DIR=/run/user/1000 pw-play /root/m16/beep.wav" &
sleep 12
RSTOP=$(curl -s -X POST http://127.0.0.1:8080/api/v1/camera/record/stop -H "Authorization: Bearer $TOK" -H "Content-Type: application/json" -d "{\"app_id\":\"org.nuxel.CameraPWA\",\"recording_id\":\"$RID\"}")
echo "STOP=$RSTOP"
sleep 8
NEWEST=$(ls -t "$REC_DIR" | head -1)
echo "NEWEST=$NEWEST"
F="$REC_DIR/$NEWEST"
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height -show_entries format=duration,size -of default=nw=1 "$F" 2>&1 | head -12
su -s /bin/bash nuxel -c "ffmpeg -hide_banner -i '$F' -af volumedetect -f null -" 2>&1 | grep -E "mean_volume|max_volume"
ls -la "$REC_DIR" | tail -4
echo "REST-REC-FIX DONE $(date)"
} > "$G/rest-rec-fix.log" 2>&1
