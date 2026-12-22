#!/bin/sh
# Build and install the Nuxel Mission 12 PipeWire module-client-node ownership
# correction for this image's stock PipeWire 1.4.11.
#
# The correction adds a single server-side retirement in
# src/modules/module-client-node/client-node.c: when a consumer's exported
# input client-node resource is destroyed (normal close, crash, SIGKILL), the
# exact spa_meta_busy references still held by that dead endpoint are retired
# with a compare-exchange that only converts a stable count==1 (that endpoint's
# own claim) to 0.  A count>1 means another live consumer still owns the buffer
# and is left untouched, preserving the producer's normal EBUSY contract.
#
# Upstream: PipeWire 1.4.11 (libpipewire-0.3.so.0.1411.0 ABI retained; the core
# library, the GStreamer pipewire plugin, and every other module are untouched).
# Provenance, hashes and the rollback procedure are in
# docs/camera/mission12-native-image-processing.md.
#
# Usage:
#   install-pipewire-client-node.sh [--source DIR] [--build DIR] [--no-install]
#     --source DIR  pristine PipeWire 1.4.11 tree to patch (default: needs patched tree)
#     --build  DIR  meson build directory (default: gcc build of client-node.c alone)
#     --no-install  build the module but do not replace the installed one
#
# With no --source the script compiles the single patched translation unit from
# PIPEWIRE_SRC (default /root/pw-fix/src-stock, the pristine 1.4.11 tree) in a
# private copy and links it as the module, using the system libpipewire-0.3.
set -eu

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
PATCH_FILE="$SRC_DIR/pipewire/0001-client-node-retire-dead-consumer-busy.patch"
DEST="/usr/lib64/pipewire-0.3/libpipewire-module-client-node.so"
STAMP="$(date +%Y%m%dT%H%M%S)"
PW_SRC="${PIPEWIRE_SRC:-/root/pw-fix/src-stock}"
WORK=""
DO_INSTALL=1

while [ $# -gt 0 ]; do
    case "$1" in
        --source) PW_SRC="$2"; shift 2 ;;
        --build)  WORK="$2"; shift 2 ;;
        --no-install) DO_INSTALL=0; shift ;;
        *) echo "unknown argument: $1" >&2; exit 2 ;;
    esac
done

[ -f "$PATCH_FILE" ] || { echo "missing patch: $PATCH_FILE" >&2; exit 1; }

trap 'rm -rf "${BUILD_TMP:-}"' EXIT
if [ -z "$WORK" ]; then
    WORK="$(mktemp -d "${TMPDIR:-/tmp}/nuxel-pw-client-node.XXXXXX")"
fi

# 1. pristine source + the tracked patch
if [ ! -f "$PW_SRC/src/modules/module-client-node/client-node.c" ]; then
    echo "PipeWire source tree not found at $PW_SRC (set PIPEWIRE_SRC)" >&2
    exit 1
fi
cp -a "$PW_SRC" "$WORK/src"
( cd "$WORK/src" && patch -p1 --forward < "$PATCH_FILE" )

# 2. configure a build that only needs the client-node module.  These are the
#    same feature-disabled options used for the qualification build so the
#    object is compiled from the same configuration and ABI as the stock one.
meson setup "$WORK/build" "$WORK/src" \
    -Dprefix="$WORK/inst" -Dlibdir=lib \
    -Dtests=disabled -Dexamples=disabled -Ddocs=disabled -Dman=disabled \
    -Dgstreamer=disabled -Dsystemd=disabled -Dspa-plugins=enabled -Dsupport=enabled \
    -Dpipewire-alsa=disabled -Dpipewire-jack=disabled -Dpipewire-v4l2=disabled \
    -Dbluez5=disabled -Dalsa=disabled -Dlibcamera=disabled -Dudev=disabled \
    -Ddbus=disabled -Dreadline=disabled -Davb=disabled -Dffmpeg=disabled \
    -Dsdl2=disabled -Dvulkan=disabled -Droc=disabled -Draop=disabled -Dlv2=disabled \
    "-Dsession-managers=[]" -Dpw-cat=disabled -Dpw-cat-ffmpeg=disabled -Djack=disabled \
    -Dlibusb=disabled -Dlibpulse=disabled -Dlibcanberra=disabled -Dlibffado=disabled \
    -Dx11=disabled -Daudiomixer=disabled -Daudiotestsrc=disabled -Dcontrol=disabled \
    -Dvideoconvert=enabled -Dvideotestsrc=disabled -Dtest=disabled -Dv4l2=disabled \
    -Daudioconvert=enabled >/dev/null
ninja -C "$WORK/build" src/modules/libpipewire-module-client-node.so

CANDIDATE="$WORK/build/src/modules/libpipewire-module-client-node.so"
echo "built: $(sha256sum "$CANDIDATE")"

if [ "$DO_INSTALL" = 0 ]; then
    echo "candidate: $CANDIDATE (not installed)"
    trap - EXIT
    exit 0
fi

# 3. back up the exact prior module, then install atomically.
mkdir -p /root/nuxel-camera-rollback
cp -a "$DEST" "/root/nuxel-camera-rollback/libpipewire-module-client-node.so.bak-$STAMP"
cp -a "$CANDIDATE" "$DEST.nuxel-new-$STAMP"
chmod 0755 "$DEST.nuxel-new-$STAMP"
mv -f "$DEST.nuxel-new-$STAMP" "$DEST"
echo "installed: $(sha256sum "$DEST")"
echo "rollback:  cp -a /root/nuxel-camera-rollback/libpipewire-module-client-node.so.bak-$STAMP $DEST"
echo "restart the audio session for daemon pickup: systemctl restart nuxel-audio-session.service"
