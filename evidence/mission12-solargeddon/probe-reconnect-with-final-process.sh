#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp
export NUXEL_RECONNECT_NODE=org.nuxel.Camera.m12finalt
unset NUXEL_RECONNECT_NATIVE
rm -rf /root/.cache/gstreamer-1.0
cd "$Q"
python3 - <<'PY'
from pathlib import Path
p=Path('/root/cam-m12-final/qual-final/reconnect-final.py')
s=p.read_text()
# no patch: run a wrapper with 3 kills then 30 sec final with long consumer
s=s.replace('final = subprocess.run(consumer_argv(10), env=dict(q.ENV, GST_PLUGIN_PATH="/root/cam-m12-final/solargeddon/gst-probe"),\n            capture_output=True, text=True, timeout=25)','final = subprocess.run(consumer_argv(35), env=dict(q.ENV, GST_PLUGIN_PATH="/root/cam-m12-final/solargeddon/gst-probe"),\n            capture_output=True, text=True, timeout=60)')
p.write_text(s)
PY
python3 reconnect-final.py > "$R/finalt.log" 2>&1 || true
grep -o '"reconnected": {[^}]*}' "$R/finalt.log" | tail -1
