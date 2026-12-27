#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon
Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire
export SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp
export NUXEL_RECONNECT_NODE=org.nuxel.Camera.m12test1
cd "$Q"
python3 reconnect-final.py > "$R/reconnect-stock-daemon.log" 2>&1 || true
tail -50 "$R/reconnect-stock-daemon.log"
