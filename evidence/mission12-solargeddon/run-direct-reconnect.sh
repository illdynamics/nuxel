#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp
export NUXEL_RECONNECT_NODE=org.nuxel.Camera.m12directreconn
python3 "$Q/qualsensor-rel.py" rear_main 2 0 >/dev/null 2>&1 || true
# launch publisher via qualsensor impossible; use reconnect script with no kills
cd "$Q"
NUXEL_RECONNECT_KILLS=0 python3 reconnect-final.py > "$R/direct-reconnect.log" 2>&1 || true
tail -25 "$R/direct-reconnect.log"
