#!/bin/bash
set -euo pipefail
SRC=/root/pw-fix/src-stock
BUILD=/root/cam-m12-final/solargeddon/build-tests
if [ ! -f "$BUILD/build.ninja" ]; then
  meson setup "$BUILD" "$SRC" -Dprefix=/root/cam-m12-final/solargeddon/inst -Dlibdir=lib -Dtests=disabled -Dexamples=disabled -Ddocs=disabled -Dman=disabled -Dgstreamer=disabled -Dsystemd=disabled -Dspa-plugins=enabled -Dsupport=enabled -Dpipewire-alsa=disabled -Dpipewire-jack=disabled -Dpipewire-v4l2=disabled -Dbluez5=disabled -Dalsa=disabled -Dlibcamera=disabled -Dudev=disabled -Ddbus=disabled -Dreadline=disabled -Davb=disabled -Dffmpeg=disabled -Dsdl2=disabled -Dvulkan=disabled -Droc=disabled -Draop=disabled -Dlv2=disabled '-Dsession-managers=[]' -Dpw-cat=disabled -Dpw-cat-ffmpeg=disabled -Djack=disabled -Dlibusb=disabled -Dlibpulse=disabled -Dlibcanberra=disabled -Dlibffado=disabled -Dx11=disabled -Daudiomixer=disabled -Daudiotestsrc=disabled -Dcontrol=disabled -Dvideoconvert=enabled -Dvideotestsrc=disabled -Dtest=disabled -Dv4l2=disabled -Daudioconvert=enabled
fi
ninja -C "$BUILD" src/pipewire/libpipewire-0.3.so.0.1411.0 src/modules/libpipewire-module-client-node.so
