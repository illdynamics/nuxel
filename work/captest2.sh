#!/bin/bash
export XDG_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
rm -f /tmp/cap2.wav
echo "--- default source ---"; pactl info | grep "Default Source"
gst-launch-1.0 -q audiotestsrc is-live=true freq=600 volume=0.7 num-buffers=500 ! audio/x-raw,format=S16LE,rate=48000,channels=2 ! pulsesink device=alsa_output.hw_0_1 >/dev/null 2>&1 &
GP=$!
sleep 0.3
timeout 8 arecord -D pulse -f S16_LE -r 48000 -c 1 -d 4 /tmp/cap2.wav 2>/tmp/ar2.log
echo "arecord rc=$?"; tail -2 /tmp/ar2.log
wait $GP 2>/dev/null
ffprobe -hide_banner /tmp/cap2.wav 2>&1 | grep -E "Duration|Audio"
ffmpeg -hide_banner -i /tmp/cap2.wav -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"
