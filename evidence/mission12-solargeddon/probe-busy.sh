#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_QUAL_NODE=org.nuxel.Camera.m12probestand7
export NUXEL_QUAL_OUTPUT="$R/standalone-probe7.json"
rm -f "$NUXEL_QUAL_OUTPUT"; rm -rf /root/.cache/gstreamer-1.0
cd "$Q"
python3 - <<'PY' > "$R/provider7.log" 2>&1 &
import importlib.util, os
from pathlib import Path
spec=importlib.util.spec_from_file_location("q",Path("qualsensor-rel.py"))
q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
r="rear_main"; s=q.SENSORS[r]; cal=q.profile_for(r,s); marker="/run/nuxel-camera/qual-rear_main.marker"
argv=[q.RUNTIME,"--switch",r,"--command",q.ISP,"1920","1080",str(cal["black_level"]),str(cal["white_level"]),str(cal["red_gain"]),str(cal["green_gain"]),str(cal["blue_gain"]),os.environ["NUXEL_QUAL_NODE"],"0",marker,str(s["w"]),str(s["h"]),s["dev"]]
sub=q.subdev_node(r)
if sub: argv += ["--ae","--subdev",sub]
os.execv(argv[0],argv)
PY
pid=$!
sleep 1
python3 "$R/root-gst-count.py" org.nuxel.Camera.m12probestand7 4 30 > "$R/cont7.out" 2>"$R/cont7.err" || true
sleep 1
python3 "$R/root-gst-count.py" org.nuxel.Camera.m12probestand7 4 30 > "$R/cont7b.out" 2>"$R/cont7b.err" || true
kill -TERM $pid 2>/dev/null || true; wait $pid 2>/dev/null || true
cat "$R/cont7b.out"; grep -aE 'G_BUSY deq|G_PROCESS|PWU_BUSY|PWU_CLR|REMOTE_MIX' "$R/provider7.log" | tail -50
