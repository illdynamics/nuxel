#!/bin/bash
export XDG_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
rm -f /tmp/cap1.wav /tmp/gst_loop.wav
# play something at the speaker while capturing the mic, so the mic should pick it up (acoustic loopback)
gst-launch-1.0 -q audiotestsrc is-live=true freq=600 volume=0.6 num-buffers=400 ! audio/x-raw,format=S16LE,rate=48000,channels=2 ! pulsesink device=alsa_output.hw_0_1 >/dev/null 2>&1 &
GP=$!
sleep 0.3
timeout 6 arecord -D default -f S16_LE -r 48000 -c 1 -d 3 /tmp/cap1.wav 2>/tmp/ar.log
wait $GP 2>/dev/null
echo "arecord rc=$?"; cat /tmp/ar.log | tail -3
echo "--- captured file ---"; ffprobe -hide_banner /tmp/cap1.wav 2>&1 | grep -E "Duration|Audio"
echo "--- level stats (mean/max volume) ---"
ffmpeg -hide_banner -i /tmp/cap1.wav -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"
