#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon
Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire
export SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp
export NUXEL_QUAL_NODE=org.nuxel.Camera.m12direct
export NUXEL_QUAL_OUTPUT=$R/direct-q.json
NODE=org.nuxel.Camera.m12direct
python3 "$Q/qualsensor-rel.py" rear_main 10 0 > "$R/direct-q.json" 2>&1 || true
tail -5 "$R/direct-q.json"
