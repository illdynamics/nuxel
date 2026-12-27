#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_QUAL_NODE=org.nuxel.Camera.m12simple
export NUXEL_QUAL_OUTPUT="$R/simple.json"
rm -f "$NUXEL_QUAL_OUTPUT"; rm -rf /root/.cache/gstreamer-1.0
cd "$Q"
sed "s/from gi.repository import Gst/from gi.repository import Gst\nprint('PLUGIN='+Gst.Registry.get().find_plugin('pipewire').get_filename(), file=__import__('sys').stderr)/" gst-count.py > /tmp/gstcount-debug.py
NUXEL_QUAL_OUTPUT="$R/simple.json" python3 - <<'PY'
import importlib.util, os, subprocess, time
from pathlib import Path
spec=importlib.util.spec_from_file_location("q",Path("/root/cam-m12-final/qual-final/qualsensor-rel.py"))
q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
r='rear_main'; s=q.SENSORS[r]; cal=q.profile_for(r,s); marker='/run/nuxel-camera/qual-rear_main.marker'
argv=[q.RUNTIME,'--switch',r,'--command',q.ISP,'1920','1080',str(cal['black_level']),str(cal['white_level']),str(cal['red_gain']),str(cal['green_gain']),str(cal['blue_gain']),os.environ['NUXEL_QUAL_NODE'],'0',marker,str(s['w']),str(s['h']),s['dev'],'--ae','--subdev',q.subdev_node(r)]
isp=subprocess.Popen(argv,env=q.ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
time.sleep(2)
c=subprocess.run(['python3','/tmp/gstcount-debug.py','5',os.environ['NUXEL_QUAL_NODE'],'30'],env=q.ENV,capture_output=True,text=True,timeout=20)
print('OUT',c.stdout[-300:]); print('ERR',c.stderr[:1000])
q._kill_worker(marker); isp.communicate(timeout=10)
PY
