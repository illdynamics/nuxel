#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon
Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire
export SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland
export PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp
export NUXEL_RECONNECT_NODE=org.nuxel.Camera.m12reconn2
export NUXEL_RECONNECT_KILLS=0
rm -rf /root/.cache/gstreamer-1.0
cd "$Q"
python3 reconnect-final.py > "$R/reconnect-fresh.log" 2>&1 || true
tail -20 "$R/reconnect-fresh.log"
grep -E 'G_BUSY deq|G_PROCESS|pw_nobuf|reconnected' "$R/reconnect-fresh.log" | tail -50
