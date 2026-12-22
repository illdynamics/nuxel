#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon
G=$R/gst-probe
rm -rf "$G"; mkdir -p "$G/src"
cp /root/pw-fix/src-stock/src/gst/gstpipewiresrc.c /root/pw-fix/src-stock/src/gst/gstpipewirepool.c /root/pw-fix/src-stock/src/gst/gstpipewire*.c /root/pw-fix/src-stock/src/gst/gstpipewire*.h "$G/src/"
cp /root/pw-fix/src-stock/src/gst/gstpipewire.c "$G/src/" 2>/dev/null || true
# inspect meson gst target for exact source list
sed -n '25,70p' /root/pw-fix/src-stock/src/gst/meson.build
