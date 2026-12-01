#!/bin/bash
systemctl stop nuxel-audio-route-health.service 2>/dev/null
systemctl stop nuxel-audio-session.service 2>/dev/null
sleep 2
pgrep -x pipewire >/dev/null && { pkill -9 pipewire; sleep 1; }
pgrep -x pipewire-pulse >/dev/null && { pkill -9 pipewire-pulse; sleep 1; }
pgrep -x wireplumber >/dev/null && { pkill -9 wireplumber; sleep 1; }
echo "procs: $(pgrep -x pipewire) $(pgrep -x pipewire-pulse) $(pgrep -x wireplumber)"
cat /proc/asound/card0/pcm1p/sub0/status 2>&1 | head -2
echo "--- speaker-test direct hw:0,1 ---"
timeout 6 speaker-test -D hw:0,1 -c 2 -r 48000 -t sine -f 440 -l 1 >/tmp/st.log 2>&1 &
SP=$!
for i in 1 2 3 4 5 6; do
  hp=$(grep hw_ptr /proc/asound/card0/pcm1p/sub0/status 2>/dev/null | head -1)
  stt=$(grep ^state /proc/asound/card0/pcm1p/sub0/status 2>/dev/null | head -1)
  echo "t$i $stt $hp"
  sleep 0.5
done
wait $SP 2>/dev/null
echo "--- speaker-test output ---"; tail -8 /tmp/st.log
echo "--- kernel ---"; journalctl -k --since "10 seconds ago" 2>/dev/null | grep -iE "calliope|rdma|invalid|hw_params|start" | tail -6
