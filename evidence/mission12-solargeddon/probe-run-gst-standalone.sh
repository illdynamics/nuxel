#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp
NODE=org.nuxel.Camera.m12gsolo
cd "$Q"
python3 - <<'PY' > "$R/solo-provider.log" 2>&1 &
import importlib.util, os, sys
from pathlib import Path
spec=importlib.util.spec_from_file_location("q",Path("qualsensor-rel.py")); q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
r='rear_main'; s=q.SENSORS[r]; cal=q.profile_for(r,s); marker='/run/nuxel-camera/qual-rear_main.marker'
argv=[q.RUNTIME,'--switch',r,'--command',q.ISP,'1920','1080',str(cal['black_level']),str(cal['white_level']),str(cal['red_gain']),str(cal['green_gain']),str(cal['blue_gain']),'org.nuxel.Camera.m12gsolo','0',marker,str(s['w']),str(s['h']),s['dev'],'--ae','--subdev',q.subdev_node(r)]
os.execv(argv[0],argv)
PY
pid=$!; sleep 2
rm -rf /root/.cache/gstreamer-1.0
python3 - <<'PY' > "$R/solo-consumer.out" 2> "$R/solo-consumer.err"
import gi; gi.require_version('Gst','1.0'); from gi.repository import Gst,GLib
import os,sys,time,json
Gst.init(None); print('REG='+Gst.Registry.get().find_plugin('pipewire').get_filename(),file=sys.stderr)
desc='pipewiresrc name=src target-object=org.nuxel.Camera.m12gsolo ! video/x-raw,format=NV12,width=1920,height=1080 ! appsink name=sink max-buffers=4 drop=false sync=false emit-signals=true'
p=Gst.parse_launch(desc); sink=p.get_by_name('sink'); st={'buffers':0}
def cb(s):
 sample=s.emit('pull-sample');
 if sample: st['buffers']+=1
 return Gst.FlowReturn.OK
sink.connect('new-sample',cb); p.set_state(Gst.State.PLAYING); end=time.monotonic()+5; ctx=GLib.MainContext.default()
while time.monotonic()<end:
 while ctx.pending(): ctx.iteration(False)
 time.sleep(.005)
p.set_state(Gst.State.NULL); print(json.dumps(st))
PY
kill -TERM $pid 2>/dev/null || true; wait $pid 2>/dev/null || true
cat "$R/solo-consumer.out"; head -30 "$R/solo-consumer.err"
