#!/bin/bash
export XDG_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
PA=/proc/asound/card0/pcm1p/sub0/status
echo "control=$(cat /sys/devices/platform/18c50000.abox/power/control) ver=$(cat /sys/devices/platform/18c50000.abox/calliope_version | tr -d '\0')"
gst-launch-1.0 -q audiotestsrc is-live=true freq=440 num-buffers=300 ! audio/x-raw,format=S16LE,rate=48000,channels=2 ! pulsesink device=alsa_output.hw_0_1 >/tmp/gst.log 2>&1 &
GP=$!
sleep 1
for i in $(seq 1 10); do
  echo "t$i $(grep ^state $PA 2>/dev/null | head -1) $(grep hw_ptr $PA 2>/dev/null | head -1)"
  sleep 0.3
done
kill $GP 2>/dev/null
echo "--- gst errors ---"; grep -iE "error|invalid|stream" /tmp/gst.log | head
echo "--- kernel calliope during test ---"; journalctl -k --since "6 seconds ago" 2>/dev/null | grep -ciE "Invalid calliope"
