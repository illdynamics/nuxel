#!/bin/bash
export XDG_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
PA=/proc/asound/card0/pcm1p/sub0/status
gst-launch-1.0 -q audiotestsrc is-live=true freq=440 num-buffers=200 ! audio/x-raw,format=S16LE,rate=48000,channels=2 ! pulsesink device=alsa_output.hw_0_1 >/tmp/gst.log 2>&1 &
GP=$!
sleep 1
for i in 1 2 3 4 5 6 7 8; do
  st=$(grep -E "^state" $PA 2>/dev/null | head -1)
  hp=$(grep hw_ptr $PA 2>/dev/null | head -1)
  echo "t$i $st $hp"
  sleep 0.4
done
kill $GP 2>/dev/null
echo "--- err count in journal during test ---"
journalctl -k --since "10 seconds ago" 2>/dev/null | grep -ciE "Invalid calliope|deprecated|error|underrun"
journalctl -k --since "10 seconds ago" 2>/dev/null | grep -iE "calliope|deprecated|underrun" | tail -5
