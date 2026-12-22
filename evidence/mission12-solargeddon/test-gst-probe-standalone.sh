#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp NUXEL_QUAL_NODE=org.nuxel.Camera.m12probestand
export NUXEL_QUAL_OUTPUT="$R/standalone-probe.json"
rm -f "$NUXEL_QUAL_OUTPUT"; rm -rf /root/.cache/gstreamer-1.0
cd "$Q"
python3 qualsensor-rel.py rear_main 5 0 > "$R/standalone-probe.log" 2>&1 || true
tail -5 "$R/standalone-probe.log"
python3 - <<'PY'
import json
s=open('/root/cam-m12-final/solargeddon/standalone-probe.log','rb').read()
for n in [b'G_PROCESS',b'G_CREATE',b'G_DBUF',b'G_OK',b'G_BUSY',b'G_POOL']:
 print(n.decode(),s.count(n))
PY
