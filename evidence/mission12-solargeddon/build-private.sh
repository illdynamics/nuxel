#!/bin/bash
set -euo pipefail
R=/root/cam-m12-final/solargeddon
B=$R/build-private
rm -rf "$B"
meson setup "$B" "$R/src-work" -Dprefix=$R/inst -Dlibdir=lib -Dtests=disabled -Dexamples=disabled -Ddocs=disabled -Dman=disabled -Dgstreamer=disabled -Dsystemd=disabled -Dspa-plugins=enabled -Dsupport=enabled -Dpipewire-alsa=disabled -Dpipewire-jack=disabled -Dpipewire-v4l2=disabled -Dbluez5=disabled -Dalsa=disabled -Dlibcamera=disabled -Dudev=disabled -Ddbus=disabled -Dreadline=disabled -Davb=disabled -Dffmpeg=disabled -Dsdl2=disabled -Dvulkan=disabled -Droc=disabled -Draop=disabled -Dlv2=disabled '-Dsession-managers=[]' -Dpw-cat=disabled -Dpw-cat-ffmpeg=disabled -Djack=disabled -Dlibusb=disabled -Dlibpulse=disabled -Dlibcanberra=disabled -Dlibffado=disabled -Dx11=disabled -Daudiomixer=disabled -Daudiotestsrc=disabled -Dcontrol=disabled -Dvideoconvert=enabled -Dvideotestsrc=disabled -Dtest=disabled -Dv4l2=disabled -Daudioconvert=enabled >/root/cam-m12-final/solargeddon/setup-private.log 2>&1
ninja -C "$B" src/pipewire/libpipewire-0.3.so.0.1411.0 src/modules/libpipewire-module-client-node.so
