#!/bin/sh
# Install the native rear-main camera provider (S5K2L4 software ISP) into a
# Nuxel rootfs.  Root-only: the qualified capture node /dev/video0 is root-owned.
#
# Deploys:
#   1. nuxel_camera_provider.py -> /usr/libexec/nuxel/nuxel_camera_provider.py
#   2. nuxel-camera-provider.service -> /etc/systemd/system/
#   3. polkit rule -> /etc/polkit-1/rules.d/50-nuxel-camera-provider.rules
#
# Idempotent and reversible (backups are timestamped alongside each replaced
# file).  Does NOT start the service (the camera portal impl starts it on an
# authorized camera open) and does NOT enable it at boot unless --boot is given.
set -eu

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
DEST_BIN="/usr/libexec/nuxel/nuxel_camera_provider.py"
DEST_UNIT="/etc/systemd/system/nuxel-camera-provider.service"
DEST_RULE="/etc/polkit-1/rules.d/50-nuxel-camera-provider.rules"
STAMP="$(date +%Y%m%dT%H%M%S)"

backup() {
    [ -e "$1" ] || return 0
    cp -a "$1" "$1.bak-camera-provider-$STAMP"
}

# Provider script
backup "$DEST_BIN"
install -Dm0755 "$SRC_DIR/nuxel_camera_provider.py" "$DEST_BIN"

# Native calibrated GStreamer ISP plugins (built against the target's
# GStreamer headers; skipped with a clear message if gcc/pkg-config absent).
GST_DIR="/usr/lib64/gstreamer-1.0"
GST_SRC_DIR="$SRC_DIR"
if command -v gcc >/dev/null 2>&1 && pkg-config --exists gstreamer-1.0 gstreamer-video-1.0 2>/dev/null; then
    mkdir -p "$GST_DIR"
    backup "$GST_DIR/libgstnuxelbayer.so"
    backup "$GST_DIR/libgstnuxelnv12.so"
    gcc $(pkg-config --cflags gstreamer-1.0 gstreamer-video-1.0) -shared -fPIC -O3 \
        -o "$GST_DIR/libgstnuxelbayer.so" "$GST_SRC_DIR/gstnuxelbayer.c" \
        $(pkg-config --libs gstreamer-1.0 gstreamer-video-1.0)
    gcc $(pkg-config --cflags gstreamer-1.0 gstreamer-video-1.0) -shared -fPIC -O3 \
        -o "$GST_DIR/libgstnuxelnv12.so" "$GST_SRC_DIR/gstnuxelnv12.c" \
        $(pkg-config --libs gstreamer-1.0 gstreamer-video-1.0)
elif [ -f "$GST_SRC_DIR/gstnuxelnv12.so" ]; then
    install -Dm0755 "$GST_SRC_DIR/gstnuxelnv12.so" "$GST_DIR/libgstnuxelnv12.so"
    install -Dm0755 "$GST_SRC_DIR/gstnuxelbayer.so" "$GST_DIR/libgstnuxelbayer.so"
else
    echo "nuxel camera provider: native GStreamer plugins not built (no gcc/pkg-config)" >&2
fi

# Calibration defaults (root-owned; provider falls back safely if absent).
if [ -f "$GST_SRC_DIR/m12-calibration.json" ]; then
    mkdir -p /etc/nuxel/camera
    backup /etc/nuxel/camera/m12-calibration.json
    install -m 0600 "$GST_SRC_DIR/m12-calibration.json" /etc/nuxel/camera/m12-calibration.json
fi
# Per-sensor calibration profiles (qualification metadata for all five eyes).
if [ -d "$GST_SRC_DIR/calibration" ]; then
    mkdir -p /etc/nuxel/camera/calibration
    for prof in "$GST_SRC_DIR"/calibration/*.json; do
        [ -f "$prof" ] || continue
        backup "/etc/nuxel/camera/calibration/$(basename "$prof")"
        install -m 0600 "$prof" "/etc/nuxel/camera/calibration/$(basename "$prof")"
    done
fi

# Native ISP engine (Mission 12 fast path): capture + integer-LUT demosaic
# + PipeWire in one native process.  Built on the target with gcc + GStreamer,
# optional openssl for the verified RAW SHA-256 marker.
build_isp() {
    local out="$1"
    local extra_libs=""
    pkg-config --exists libcrypto 2>/dev/null && extra_libs="-lcrypto"
    gcc $(pkg-config --cflags gstreamer-1.0 gstreamer-app-1.0 gstreamer-video-1.0) -O3 -march=armv8-a+crc \
        -o "$out" "$GST_SRC_DIR/nuxel-isp.c" \
        $(pkg-config --libs gstreamer-1.0 gstreamer-app-1.0 gstreamer-video-1.0) $extra_libs
}
ISP_BIN="/usr/libexec/nuxel/nuxel-isp"
if command -v gcc >/dev/null 2>&1 && pkg-config --exists gstreamer-1.0 gstreamer-app-1.0 2>/dev/null; then
    backup "$ISP_BIN"
    if build_isp "$ISP_BIN"; then
        echo "nuxel-isp built"
    else
        echo "nuxel-isp build failed; falling back to Python path" >&2
    fi
fi
gcc -shared -fPIC -O3 -march=armv8-a+crc -o /usr/lib64/libnuxelisp.so "$GST_SRC_DIR/nuxelisp.c" 2>/dev/null || true

# systemd unit
backup "$DEST_UNIT"
install -Dm0644 "$SRC_DIR/systemd/nuxel-camera-provider.service" "$DEST_UNIT"

# polkit rule
backup "$DEST_RULE"
install -Dm0644 "$SRC_DIR/polkit/50-nuxel-camera-provider.rules" "$DEST_RULE"

# Marker dir (root-only, world-readable/executable so the bridge can read).
mkdir -p /run/nuxel-camera
chmod 0755 /run/nuxel-camera

systemctl daemon-reload

if [ "${1:-}" = "--boot" ]; then
    systemctl enable nuxel-camera-provider.service
fi

echo "nuxel camera provider installed (boot=$([ "${1:-}" = "--boot" ] && echo yes || echo no))"
