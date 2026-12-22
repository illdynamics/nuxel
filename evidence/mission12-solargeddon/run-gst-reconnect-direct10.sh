#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp NUXEL_RECONNECT_NODE=org.nuxel.Camera.m12g10 NUXEL_RECONNECT_KILLS=3
unset NUXEL_RECONNECT_NATIVE
rm -rf /root/.cache/gstreamer-1.0
cd "$Q"
# make gst count write verbose to stderr and reconnect script put final stderr in file
cp gst-count.py /tmp/gstcount-verbose.py
python3 - <<'PY'
from pathlib import Path
p=Path('/tmp/gstcount-verbose.py'); s=p.read_text(); s=s.replace('import json, os, sys, time','import json, os, sys, time, signal'); p.write_text(s)
p=Path('/root/cam-m12-final/qual-final/reconnect-final.py'); s=p.read_text(); s=s.replace('here = Path(__file__).resolve().parent','here = Path("/root/cam-m12-final/qual-final")'); s=s.replace('str(here / "gst-count.py")','"/tmp/gstcount-verbose.py"'); s=s.replace('''        print(json.dumps({"node_name": node_name, "killed": killed, "reconnected": stats,
                          "consumer_rc": final.returncode,
                          "consumer_stderr": final.stderr[-500:],''','''        print(json.dumps({"node_name": node_name, "killed": killed, "reconnected": stats,
                          "consumer_rc": final.returncode, "final_stderr_len": len(final.stderr),
                          "final_stderr_head": final.stderr[:300],
                          "consumer_stderr": final.stderr[-500:],'''); p.write_text(s)
PY
python3 reconnect-final.py > "$R/g10.log" 2>&1 || true
grep -o '"final_stderr_head": "[^"]*' "$R/g10.log" | tail -1
grep -o '"reconnected": {[^}]*}' "$R/g10.log" | tail -1
