#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp NUXEL_RECONNECT_NODE=org.nuxel.Camera.m12g11 NUXEL_RECONNECT_KILLS=3
unset NUXEL_RECONNECT_NATIVE
rm -rf /root/.cache/gstreamer-1.0
cd "$Q"
# Introduce a consumer-side environment wait so the final consumer starts after stale server state settles
python3 - <<'PY'
from pathlib import Path
p=Path('/root/cam-m12-final/qual-final/reconnect-final.py')
s=p.read_text().replace('here = Path(__file__).resolve().parent','here = Path("/root/cam-m12-final/qual-final")')
s=s.replace('''        final = subprocess.run(consumer_argv(10), env=q.ENV,''','''        time.sleep(float(os.environ.get("NUXEL_FINAL_DELAY", "0")))
        final = subprocess.run(consumer_argv(10), env=dict(q.ENV, GST_PLUGIN_PATH="/root/cam-m12-final/solargeddon/gst-probe"),''')
p.write_text(s)
PY
NUXEL_FINAL_DELAY=1 python3 reconnect-final.py > "$R/g11.log" 2>&1 || true
grep -o '"reconnected": {[^}]*}' "$R/g11.log" | tail -1
