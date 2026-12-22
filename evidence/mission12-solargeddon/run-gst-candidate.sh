#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon
Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire
export SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp
export NUXEL_QUAL_NODE=org.nuxel.Camera.m12gst
export NUXEL_QUAL_OUTPUT="$R/gst-candidate-10.json"
rm -f "$NUXEL_QUAL_OUTPUT"
cd "$Q"
python3 qualsensor-rel.py rear_main 3 0 > "$R/gst-candidate-3.log" 2>&1 || true
tail -30 "$R/gst-candidate-3.log"
