#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp NUXEL_RECONNECT_KILLS=3
unset NUXEL_RECONNECT_NATIVE
rm -rf /root/.cache/gstreamer-1.0
cd "$Q"
sed "s#here = Path(__file__).resolve().parent#here = Path('/root/cam-m12-final/qual-final')#" reconnect-final.py > "$R/reconnect6.py"
python3 - <<'PY'
from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/reconnect6.py')
s=p.read_text()
s=s.replace('''                ["python3", str(here / "gst-count.py"), str(duration), node_name, "30"])''','''                ["python3", str(here / "gst-count.py"), str(duration), node_name, "30"]])''')
s=s.replace('''    node_name = os.environ.get("NUXEL_RECONNECT_NODE", "org.nuxel.Camera.main")''','''    node_name = os.environ.get("NUXEL_RECONNECT_NODE", "org.nuxel.Camera.main")''')
p.write_text(s)
PY
NUXEL_RECONNECT_NODE=org.nuxel.Camera.m12g6 python3 "$R/reconnect6.py" > "$R/g6.log" 2>&1 || true
grep -o '"reconnected": {[^}]*}' "$R/g6.log" | tail -1
