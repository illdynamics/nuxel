#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp
export NUXEL_RECONNECT_KILLS=3
unset NUXEL_RECONNECT_NATIVE
rm -rf /root/.cache/gstreamer-1.0
# invoke a fresh direct subprocess script for final consumer to avoid any python process state
cd "$Q"
python3 - <<'PY'
from pathlib import Path
p=Path('/root/cam-m12-final/qual-final/reconnect-final.py')
s=p.read_text()
print('gst scripts', [line for line in s.splitlines() if 'gst-count' in line])
PY
