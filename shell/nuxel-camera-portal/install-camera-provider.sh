#!/bin/sh
# Install the native rear-main camera provider (S5K2L4 software ISP) into a
# Nuxel rootfs.  Root-only: the qualified capture node /dev/video0 is root-owned.
#
# Deploys:
#   1. nuxel_camera_provider.py -> /usr/libexec/nuxel/nuxel_camera_provider.py
#   2. nuxel-camera-provider.service -> /etc/systemd/system/
#   3. polkit rule -> /etc/polkit-1/rules.d/50-nuxel-camera-provider.rules
#   4. shared capability model (schema v2) -> /usr/share/nuxel/camera/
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

# Mission 24A shared capability model + preference/switch contract modules.
# The provider, the GTK camera app and the bridge all import these; deploying
# them with the provider keeps one installed copy that is byte-identical to the
# checkout and reachable at the device-layout paths the loaders search.
for mod in nuxel_camera_prefs.py nuxel_camera_switch.py; do
    if [ -f "$SRC_DIR/$mod" ]; then
        backup "/usr/lib/nuxel/nuxel-camera-portal/$mod"
        install -Dm0644 "$SRC_DIR/$mod" "/usr/lib/nuxel/nuxel-camera-portal/$mod"
    fi
done
CAPS_SRC="$SRC_DIR/../nuxel-camera-native/nuxel_camera_caps.py"
if [ -f "$CAPS_SRC" ]; then
    backup /usr/lib/nuxel/nuxel-camera-native/nuxel_camera_caps.py
    install -Dm0644 "$CAPS_SRC" /usr/lib/nuxel/nuxel-camera-native/nuxel_camera_caps.py
fi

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
# Mission 24A: the one authoritative capability model (schema v2) serving GTK,
# PWA and the bridge. World-readable; loaders also accept the live-deploy
# /etc/nuxel/camera location (nuxel-deploy-live.py mapping).
MODEL_SRC="$SRC_DIR/../../configs/nuxel/camera/capability-model.json"
if [ -f "$MODEL_SRC" ]; then
    mkdir -p /usr/share/nuxel/camera
    backup /usr/share/nuxel/camera/capability-model.json
    install -m 0644 "$MODEL_SRC" /usr/share/nuxel/camera/capability-model.json
else
    echo "nuxel camera provider: capability model not staged at $MODEL_SRC (skipped)" >&2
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

# Native ISP: V4L2 capture, bounded staging and synchronous PipeWire delivery.
# Build completely before replacing the installed executable.  The target rootfs
# ships the PipeWire runtime library without development headers; the headers
# may come from pkg-config (libpipewire-0.3) or from a source/staging include
# tree given as PIPEWIRE_INCLUDE_DIR (containing pipewire-0.3/ and spa-0.2/).
find_pw_include() {
    if [ -n "${PIPEWIRE_INCLUDE_DIR:-}" ] && \
       [ -f "$PIPEWIRE_INCLUDE_DIR/pipewire-0.3/pipewire/pipewire.h" ] && \
       [ -f "$PIPEWIRE_INCLUDE_DIR/spa-0.2/spa/param/video/format-utils.h" ]; then
        echo "$PIPEWIRE_INCLUDE_DIR"; return 0
    fi
    for d in /root/pw-fix/stage/root/pw-fix/inst/include \
             /root/pw1612/inst/include /usr/include /usr/local/include; do
        [ -f "$d/pipewire-0.3/pipewire/pipewire.h" ] && \
        [ -f "$d/spa-0.2/spa/param/video/format-utils.h" ] && { echo "$d"; return 0; }
    done
    return 1
}
find_pw_lib() {
    if pkg-config --exists libpipewire-0.3 2>/dev/null; then
        echo "-lpipewire-0.3"; return 0
    fi
    for l in /usr/lib64/libpipewire-0.3.so.0 /usr/lib/aarch64-linux-gnu/libpipewire-0.3.so.0 \
             /lib64/libpipewire-0.3.so.0; do
        [ -e "$l" ] && { echo "$l"; return 0; }
    done
    return 1
}
build_isp() {
    local pwinc pwlib pwflags="" glflags=""
    pwinc=$(find_pw_include) || return 1
    pwlib=$(find_pw_lib) || return 1
    if pkg-config --exists libpipewire-0.3 2>/dev/null; then pwflags="$(pkg-config --cflags libpipewire-0.3)"; else pwflags="-I$pwinc/pipewire-0.3 -I$pwinc/spa-0.2"; fi
    if pkg-config --exists egl glesv2 2>/dev/null; then
        glflags="$(pkg-config --libs egl glesv2)"
    else
        glflags="-lEGL -lGLESv2"
    fi
    gcc -O3 -march=armv8-a+crc -pthread $pwflags $(pkg-config --cflags libcrypto egl glesv2 2>/dev/null) \
        -o "$1" "$GST_SRC_DIR/nuxel-isp.c" \
        $pwlib $(pkg-config --libs libcrypto) $glflags -lm
}
ISP_BIN="/usr/libexec/nuxel/nuxel-isp"
if command -v gcc >/dev/null 2>&1 && pkg-config --exists libcrypto 2>/dev/null && find_pw_include >/dev/null; then
    ISP_STAGE=$(mktemp "${ISP_BIN}.XXXXXX")
    if build_isp "$ISP_STAGE"; then
        backup "$ISP_BIN"
        chmod 0755 "$ISP_STAGE"
        mv -f "$ISP_STAGE" "$ISP_BIN"
        echo "nuxel-isp built (native PipeWire, $(readelf -d "$ISP_BIN" 2>/dev/null | grep -o 'libpipewire-0.3.so.0' | head -1))"
    else
        rm -f "$ISP_STAGE"
        echo "nuxel-isp build failed; installed executable preserved" >&2
        exit 1
    fi
else
    echo "nuxel-isp requires gcc, libcrypto and PipeWire (libpipewire-0.3) development headers (set PIPEWIRE_INCLUDE_DIR if not in /usr/include)" >&2
    exit 1
fi
LIB_STAGE=$(mktemp /usr/lib64/libnuxelisp.so.XXXXXX)
if gcc -shared -fPIC -O3 -march=armv8-a+crc -o "$LIB_STAGE" "$GST_SRC_DIR/nuxelisp.c"; then
    backup /usr/lib64/libnuxelisp.so
    chmod 0755 "$LIB_STAGE"
    mv -f "$LIB_STAGE" /usr/lib64/libnuxelisp.so
else
    rm -f "$LIB_STAGE"
    echo "libnuxelisp build failed; installed library preserved" >&2
    exit 1
fi
install -Dm0644 "$GST_SRC_DIR/nuxel-tone-curve.h" /usr/include/nuxel/nuxel-tone-curve.h

# Standard XDG Camera portal backend (one org.freedesktop.portal.Camera
# implementation, backed by the canonical camera grant + the root provider).
STAMP="${STAMP:-$(date +%Y%m%dT%H%M%S)}"
DEST_CAMERA_IMPL="/usr/libexec/nuxel/nuxel-camera-portal-impl"
backup "$DEST_CAMERA_IMPL"
install -Dm0755 "$SRC_DIR/nuxel_camera_portal_impl.py" "$DEST_CAMERA_IMPL"
install -Dm0644 "$SRC_DIR/xdg-desktop-portal/nuxel-camera.portal"     /usr/share/xdg-desktop-portal/portals/nuxel-camera.portal
install -Dm0644 "$SRC_DIR/dbus/org.freedesktop.impl.portal.desktop.nuxel-camera.service"     /usr/share/dbus-1/services/org.freedesktop.impl.portal.desktop.nuxel-camera.service
install -Dm0644 "$SRC_DIR/systemd/nuxel-camera-portal-impl.service"     /etc/systemd/user/nuxel-camera-portal-impl.service

# Role-selection CLI (root): rewrites the provider role drop-in and restarts.
install -Dm0755 "$SRC_DIR/nuxel-camera-set-role" /usr/lib/nuxel/nuxel-camera-set-role
ln -sfn /usr/lib/nuxel/nuxel-camera-set-role /usr/bin/nuxel-camera-set-role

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
# If xdg-desktop-portal was started before the camera portal descriptor existed,
# it caches only a stubbed camera portal until it is restarted.  Restart the
# session frontend after installing the descriptor (never the user's shells).
systemctl --user daemon-reload 2>/dev/null || true
systemctl --user restart xdg-desktop-portal.service 2>/dev/null || true

if [ "${1:-}" = "--boot" ]; then
    systemctl enable nuxel-camera-provider.service
fi

echo "nuxel camera provider installed (boot=$([ "${1:-}" = "--boot" ] && echo yes || echo no))"
