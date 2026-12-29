#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp
export NUXEL_RECONNECT_NODE=org.nuxel.Camera.m12long
export NUXEL_RECONNECT_KILLS=0
unset NUXEL_RECONNECT_NATIVE
rm -rf /root/.cache/gstreamer-1.0
cd "$Q"
python3 reconnect-final.py > "$R/long-reconnect.log" 2>&1 || true
grep -o '"reconnected": {[^}]*}' "$R/long-reconnect.log" | tail -1
python3 - <<'PY'
s=open('/root/cam-m12-final/solargeddon/long-reconnect.log','rb').read(); print('probes',s.count(b'PROBE_LOADED'),'gprocess',s.count(b'G_PROCESS'),'gdeq',s.count(b'G_DEQUEUE'),'gbusy',s.count(b'G_BUSY deq b'))
PY
