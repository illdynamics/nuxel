#!/bin/bash
echo "--- pcm info ---"
for p in /proc/asound/card0/pcm1p/info /proc/asound/card0/pcm0p/info /proc/asound/card0/pcm1c/info; do echo "## $p"; cat $p 2>&1 | grep -E "subdevices|subdevice|stream" ; done
echo "--- try speaker-test (RDMA1, hw:0,1) ---"
timeout 5 speaker-test -D hw:0,1 -c 2 -r 48000 -t sine -f 440 -l 1 2>&1 | tail -15
echo "rc=$?"
echo "--- kernel errors since ---"
journalctl -k --since "8 seconds ago" 2>/dev/null | grep -iE "calliope|rdma|hw_params|invalid|error" | tail -8
