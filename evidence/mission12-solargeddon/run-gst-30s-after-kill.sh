#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp
NODE=org.nuxel.Camera.m12raw30
cd "$Q"
python3 - <<'PY' > "$R/raw30-provider.log" 2>&1 &
import importlib.util, os
from pathlib import Path
spec=importlib.util.spec_from_file_location("q",Path("qualsensor-rel.py")); q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
r='rear_main'; s=q.SENSORS[r]; cal=q.profile_for(r,s); marker='/run/nuxel-camera/qual-rear_main.marker'
argv=[q.RUNTIME,'--switch',r,'--command',q.ISP,'1920','1080',str(cal['black_level']),str(cal['white_level']),str(cal['red_gain']),str(cal['green_gain']),str(cal['blue_gain']),os.environ.get('NODE'),'0',marker,str(s['w']),str(s['h']),s['dev'],'--ae','--subdev',q.subdev_node(r)]
os.execv(argv[0],argv)
PY
pid=$!; sleep 2
rm -rf /root/.cache/gstreamer-1.0
# clean 10s then kill, then immediate 10s
python3 /root/cam-m12-final/solargeddon/root-gst-count.py org.nuxel.Camera.m12raw30 10 30 > "$R/raw30-first.json" 2> "$R/raw30-first.err" || true
python3 /root/cam-m12-final/solargeddon/root-gst-count.py org.nuxel.Camera.m12raw30 10 30 > "$R/raw30-second.json" 2> "$R/raw30-second.err" || true
kill -TERM $pid 2>/dev/null || true; wait $pid 2>/dev/null || true
cat "$R/raw30-first.json" "$R/raw30-second.json"; echo ERR; cat "$R/raw30-second.err" | head -20
