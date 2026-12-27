#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon; G=$R/gst-probe
rm -rf $G/src; mkdir -p $G/inc/pipewire $G/src
cp /root/pw-fix/src-stock/src/gst/*.c /root/pw-fix/src-stock/src/gst/*.h $G/src/
cp $R/build-private/src/pipewire/version.h $G/inc/pipewire/version.h
python3 /root/cam-m12-final/solargeddon/apply-gst-probes.py
# no device provider in probe
python3 - <<'PY'
from pathlib import Path
p=Path('/root/cam-m12-final/solargeddon/gst-probe/src/gstpipewire.c')
s=p.read_text().replace('#include "gstpipewiredeviceprovider.h"','#undef HAVE_GSTREAMER_DEVICE_PROVIDER\n')
p.write_text(s)
PY
CFLAGS="-O2 $(pkg-config --cflags gstreamer-1.0 gstreamer-video-1.0 gstreamer-base-1.0 gstreamer-allocators-1.0 gstreamer-audio-1.0) -I/root/pw-fix/src-stock/spa/include -I/root/pw-fix/src-stock/spa/include-private -I/root/pw-fix/src-stock/src -I/root/pw-fix/src-stock/src/gst -I$G/src -I$R/build-private -I$R/build-private/spa -I$G/inc"
cc -shared -fPIC $CFLAGS $G/src/gstpipewire.c $G/src/gstpipewirecore.c $G/src/gstpipewireclock.c $G/src/gstpipewireformat.c $G/src/gstpipewirepool.c $G/src/gstpipewiresink.c $G/src/gstpipewiresrc.c $G/src/gstpipewirestream.c -o $G/libgstpipewire.so $(pkg-config --libs gstreamer-1.0 gstreamer-video-1.0 gstreamer-base-1.0 gstreamer-allocators-1.0 gstreamer-audio-1.0) -L$R/build-private/src/pipewire -lpipewire-0.3 -lpthread
rm -rf /root/.cache/gstreamer-1.0
