#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; Q=/root/cam-m12-final/qual-final
export LD_LIBRARY_PATH="$R/build-private/src/pipewire:${LD_LIBRARY_PATH:-}"
export PIPEWIRE_CONFIG_DIR=/usr/share/pipewire SPA_PLUGIN_DIR=/usr/lib64/spa-0.2
export PIPEWIRE_MODULE_DIR="$R/build-private/src/modules:/usr/lib64/pipewire-0.3"
export GST_PLUGIN_PATH="$R/gst-probe"
export XDG_RUNTIME_DIR=/run/nuxel-wayland PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
export NUXEL_ISP=/usr/libexec/nuxel/nuxel-isp
export NUXEL_RECONNECT_NODE=org.nuxel.Camera.m12gprobe4 NUXEL_RECONNECT_KILLS=3
unset NUXEL_RECONNECT_NATIVE
# use a local copy of gst-count that imports the patched plugin explicitly first
cp "$Q/gst-count.py" "$R/gst-count-probe.py"
python3 - <<'PY'
from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/gst-count-probe.py')
s=p.read_text().replace('from gi.repository import Gst, GLib','from gi.repository import Gst, GLib\nprint("PLUGIN="+Gst.Registry.get().find_plugin("pipewire").get_filename(),file=__import__("sys").stderr)')
p.write_text(s)
PY
rm -rf /root/.cache/gstreamer-1.0
cd "$Q"; sed "s#str(here / \"gst-count.py\")#\"$R/gst-count-probe.py\"#" reconnect-final.py > "$R/reconnect-probe3.py"
python3 "$R/reconnect-probe3.py" > "$R/gprobe4.log" 2>&1 || true
tail -15 "$R/gprobe4.log"
