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
NODE=org.nuxel.Camera.m12stand
python3 "$Q/qualsensor-rel.py" rear_main 10 0 >/dev/null 2>&1 & p=$!
# Actually directly launch ISP instead of qualsensor to avoid extra complexity
