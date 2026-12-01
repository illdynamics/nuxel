#!/bin/bash
export XDG_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
rm -f /tmp/cap3.wav
gst-launch-1.0 -q audiotestsrc is-live=true freq=600 volume=0.7 num-buffers=600 ! audio/x-raw,format=S16LE,rate=48000,channels=2 ! pulsesink device=alsa_output.hw_0_1 >/dev/null 2>&1 &
GP=$!
sleep 0.3
timeout 8 parecord --device=alsa_input.hw_0_13 --format=s16le --rate=48000 --channels=1 --file-format=wav /tmp/cap3.wav 2>/tmp/pc.log &
PC=$!
sleep 4
kill $PC 2>/dev/null; wait $PC 2>/dev/null
wait $GP 2>/dev/null
echo "parecord log:"; tail -3 /tmp/pc.log
ffprobe -hide_banner /tmp/cap3.wav 2>&1 | grep -E "Duration|Audio"
ffmpeg -hide_banner -i /tmp/cap3.wav -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"
