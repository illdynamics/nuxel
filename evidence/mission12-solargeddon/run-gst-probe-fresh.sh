#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp
export NUXEL_RECONNECT_NODE=org.nuxel.Camera.m12g8
export NUXEL_RECONNECT_KILLS=3
unset NUXEL_RECONNECT_NATIVE
rm -rf /root/.cache/gstreamer-1.0
# patch gst-count direct final output in-process, and use a fresh copy of reconnect-final with absolute dir
cd "$Q"
cp reconnect-final.py "$R/reconnect8.py"
python3 - <<'PY'
from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/reconnect8.py')
s=p.read_text().replace('here = Path(__file__).resolve().parent','here = Path("/root/cam-m12-final/qual-final")')
p.write_text(s)
PY
python3 "$R/reconnect8.py" > "$R/g8.log" 2>&1 || true
grep -o '"reconnected": {[^}]*}' "$R/g8.log" | tail -1
