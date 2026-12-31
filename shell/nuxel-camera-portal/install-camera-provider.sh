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
# --root DIR stages every write under a disposable target root and never calls
# systemctl; this is the safe offline package lifecycle path.  --uninstall
# removes only the files owned by this helper (including timestamped backups)
# while preserving user media and preferences.
set -eu

ROOT="${NUXEL_CAMERA_STAGE_ROOT:-}"
UNINSTALL=no
BOOT=no
while [ $# -gt 0 ]; do
  case "$1" in
    --root)
      [ $# -ge 2 ] || { echo "usage: $0 [--root DIR] [--boot|--uninstall]" >&2; exit 2; }
      ROOT="$2"; shift 2 ;;
    --uninstall) UNINSTALL=yes; shift ;;
    --boot) BOOT=yes; shift ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done
if [ -n "$ROOT" ]; then
    case "$ROOT" in
      /|/etc|/usr|/bin|/sbin|/lib|/lib64|/var|/run|/tmp)
        echo "refusing unsafe staging root: $ROOT" >&2; exit 2 ;;
    esac
    ROOT="${ROOT%/}"
fi
T() { printf '%s%s\n' "$ROOT" "$1"; }
# GNU install's -D creates parents; the host BSD install does not.  Staging
# runs on either tool, so create the target parent before every install.
inst() {
    mode="$1"; src="$2"; dst="$3"
    mkdir -p "$(dirname "$dst")"
    install -m "$mode" "$src" "$dst"
}
if [ -n "$ROOT" ]; then
  mkdir -p "$ROOT"
  [ -w "$ROOT" ] || { echo "staging root is not writable: $ROOT" >&2; exit 2; }
fi

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
DEST_BIN="$(T /usr/libexec/nuxel/nuxel_camera_provider.py)"
DEST_UNIT="$(T /etc/systemd/system/nuxel-camera-provider.service)"
DEST_RULE="$(T /etc/polkit-1/rules.d/50-nuxel-camera-provider.rules)"
STAMP="$(date +%Y%m%dT%H%M%S)"

backup() {
    [ -e "$1" ] || return 0
    cp -a "$1" "$1.bak-camera-provider-$STAMP"
}
# Resolve source paths once so --root can be exercised from any cwd.
REPO_ROOT="$(cd "$SRC_DIR/../.." && pwd)"

if [ "$UNINSTALL" = yes ]; then
  for rel in \
    usr/libexec/nuxel/nuxel_camera_provider.py \
    usr/libexec/nuxel/nuxel_camera_prefs.py \
    usr/libexec/nuxel/nuxel_camera_switch.py \
    usr/libexec/nuxel/nuxel_camera_caps.py \
    usr/lib/nuxel/nuxel-camera-native/nuxel_camera_prefs.py \
    usr/lib/nuxel/nuxel-camera-native/nuxel_camera_switch.py \
    usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py \
    usr/libexec/nuxel/nuxel-camera-startup \
    usr/libexec/nuxel/nuxel-camera-portal-impl \
    usr/libexec/nuxel/nuxel-isp \
    usr/lib/nuxel/nuxel-camera-runtime \
    usr/lib/nuxel/nuxel-camera-portal/nuxel_camera_prefs.py \
    usr/lib/nuxel/nuxel-camera-portal/nuxel_camera_switch.py \
    usr/lib/nuxel/nuxel-camera-native/nuxel_camera_caps.py \
    usr/lib/nuxel/nuxel-camera-set-role \
    usr/lib/nuxel/nuxel-camera-switch-role \
    usr/lib64/libnuxelisp.so \
    usr/lib64/gstreamer-1.0/libgstnuxelbayer.so \
    usr/lib64/gstreamer-1.0/libgstnuxelnv12.so \
    etc/systemd/system/nuxel-camera-provider.service \
    etc/systemd/system/nuxel-camera-runtime.service \
    etc/systemd/system/nuxel-camera-runtime.timer \
    etc/systemd/system/nuxel-camera-boot.service \
    etc/systemd/system/nuxel-camera-switch@.service \
    etc/systemd/user/nuxel-camera-portal-impl.service \
    etc/polkit-1/rules.d/50-nuxel-camera-provider.rules \
    etc/polkit-1/rules.d/50-nuxel-camera-switch.rules \
    etc/systemd/system/multi-user.target.wants/nuxel-camera-provider.service \
    usr/share/xdg-desktop-portal/portals/nuxel-camera.portal \
    usr/share/dbus-1/services/org.freedesktop.impl.portal.desktop.nuxel-camera.service \
    etc/nuxel/camera/m12-calibration.json \
    etc/nuxel/camera/capability-model.json \
    usr/share/nuxel/camera/capability-model.json \
    etc/nuxel/camera/runtime-approved.json \
    etc/nuxel/privacy/camera.json; do
    target="$ROOT/$rel"
    if [ -e "$target" ] || [ -L "$target" ]; then rm -f "$target"; fi
    # Remove only this helper's timestamped rollback siblings.
    for backup in "$target".bak-camera-provider-*; do
      [ -e "$backup" ] && rm -f "$backup"
    done
  done
  if [ -d "$ROOT/etc/nuxel/camera/calibration" ]; then
    for p in "$ROOT"/etc/nuxel/camera/calibration/*.json "$ROOT"/etc/nuxel/camera/calibration/*.bak-camera-provider-*; do
      [ -e "$p" ] && rm -f "$p"
    done
    rmdir "$ROOT/etc/nuxel/camera/calibration" 2>/dev/null || true
  fi
  if [ -z "$ROOT" ]; then
    systemctl daemon-reload 2>/dev/null || true
  fi
  echo "nuxel camera provider removed (root=${ROOT:-/})"
  exit 0
fi

# Provider script
backup "$DEST_BIN"
inst 0755 "$REPO_ROOT/shell/nuxel-camera-portal/nuxel_camera_provider.py" "$DEST_BIN"

# Mission 24A shared capability model + preference/switch contract modules.
# The provider, the GTK camera app and the bridge all import these; deploying
# them with the provider keeps one installed copy that is byte-identical to the
# checkout and reachable at the device-layout paths the loaders search.
for mod in nuxel_camera_prefs.py nuxel_camera_switch.py; do
    if [ -f "$SRC_DIR/$mod" ]; then
        backup "$(T /usr/lib/nuxel/nuxel-camera-portal/$mod)"
        inst 0644 "$REPO_ROOT/shell/nuxel-camera-portal/$mod" "$(T /usr/lib/nuxel/nuxel-camera-portal/$mod)"
    fi
done
CAPS_SRC="$SRC_DIR/../nuxel-camera-native/nuxel_camera_caps.py"
if [ -f "$CAPS_SRC" ]; then
    backup "$(T /usr/lib/nuxel/nuxel-camera-native/nuxel_camera_caps.py)"
    inst 0644 "$REPO_ROOT/shell/nuxel-camera-native/nuxel_camera_caps.py" "$(T /usr/lib/nuxel/nuxel-camera-native/nuxel_camera_caps.py)"
fi
# Shared Python runtime dependencies of the installed provider/GTK/switch
# (previously only hand-installed by deployment tooling).  No source-tree
# imports are allowed after install.
for module in nuxel_camera_caps.py nuxel_camera_prefs.py nuxel_camera_switch.py; do
    src="$SRC_DIR/$module"
    [ -f "$src" ] || src="$SRC_DIR/../nuxel-camera-native/$module"
    [ -f "$src" ] || { echo "missing camera runtime helper $module" >&2; exit 1; }
    backup "$(T /usr/libexec/nuxel/$module)"
    inst 0755 "$src" "$(T /usr/libexec/nuxel/$module)"
done
# Native GTK camera application.  Registered production path is
# /usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py (app-registry.json);
# the helper modules it imports live in the same directory.
DEST_NATIVE_DIR="$(T /usr/lib/nuxel/nuxel-camera-native)"
NATIVE_SRC="$SRC_DIR/../nuxel-camera-native/nuxel_camera_native.py"
if [ -f "$NATIVE_SRC" ]; then
    backup "$DEST_NATIVE_DIR/nuxel_camera_native.py"
    inst 0755 "$NATIVE_SRC" "$DEST_NATIVE_DIR/nuxel_camera_native.py"
    for helper in nuxel_camera_caps.py nuxel_camera_prefs.py nuxel_camera_switch.py; do
        hsrc="$SRC_DIR/../nuxel-camera-native/$helper"
        [ -f "$hsrc" ] || hsrc="$SRC_DIR/$helper"
        backup "$DEST_NATIVE_DIR/$helper"
        inst 0755 "$hsrc" "$DEST_NATIVE_DIR/$helper"
    done
fi

# Native calibrated GStreamer ISP plugins (built against the target's
# GStreamer headers; skipped with a clear message if gcc/pkg-config absent).
GST_DIR="$(T /usr/lib64/gstreamer-1.0)"
GST_SRC_DIR="$REPO_ROOT/shell/nuxel-camera-portal"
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
    inst 0755 "$GST_SRC_DIR/gstnuxelnv12.so" "$GST_DIR/libgstnuxelnv12.so"
    inst 0755 "$GST_SRC_DIR/gstnuxelbayer.so" "$GST_DIR/libgstnuxelbayer.so"
else
    echo "nuxel camera provider: native GStreamer plugins not built (no gcc/pkg-config)" >&2
fi

# Calibration defaults (root-owned; provider falls back safely if absent).
if [ -f "$GST_SRC_DIR/m12-calibration.json" ]; then
    mkdir -p "$(T /etc/nuxel/camera)"
    backup "$(T /etc/nuxel/camera/m12-calibration.json)"
    install -m 0600 "$GST_SRC_DIR/m12-calibration.json" "$(T /etc/nuxel/camera/m12-calibration.json)"
fi
# Mission 24A: the one authoritative capability model (schema v2) serving GTK,
# PWA and the bridge. World-readable; loaders also accept the live-deploy
# /etc/nuxel/camera location (nuxel-deploy-live.py mapping).
MODEL_SRC="$SRC_DIR/../../configs/nuxel/camera/capability-model.json"
if [ -f "$MODEL_SRC" ]; then
    mkdir -p "$(T /usr/share/nuxel/camera)" "$(T /etc/nuxel/camera)"
    backup "$(T /usr/share/nuxel/camera/capability-model.json)"
    install -m 0644 "$MODEL_SRC" "$(T /usr/share/nuxel/camera/capability-model.json)"
    install -m 0644 "$MODEL_SRC" "$(T /etc/nuxel/camera/capability-model.json)"
else
    echo "nuxel camera provider: capability model not staged at $MODEL_SRC (skipped)" >&2
fi

# Per-sensor calibration profiles (qualification metadata for all five eyes).
if [ -d "$GST_SRC_DIR/calibration" ]; then
    mkdir -p "$(T /etc/nuxel/camera/calibration)"
    for prof in "$GST_SRC_DIR"/calibration/*.json; do
        [ -f "$prof" ] || continue
        backup "$(T /etc/nuxel/camera/calibration/$(basename "$prof"))"
        install -m 0600 "$prof" "$(T /etc/nuxel/camera/calibration/$(basename "$prof"))"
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
ISP_BIN="$(T /usr/libexec/nuxel/nuxel-isp)"
if [ -n "$ROOT" ] && [ -f "${NUXEL_CAMERA_PREBUILT_ISP:-/nonexistent}" ]; then
    mkdir -p "$(dirname "$ISP_BIN")"
    backup "$ISP_BIN"
    inst 0755 "${NUXEL_CAMERA_PREBUILT_ISP}" "$ISP_BIN"
    echo "nuxel-isp prebuilt staged"
elif [ -n "$ROOT" ]; then
    echo "nuxel-isp prebuilt source unavailable for staged root: $NUXEL_CAMERA_PREBUILT_ISP" >&2
    exit 1
# A verified prebuilt target binary may be supplied as NUXEL_ISP_PREBUILT (an
# ARM64 Linux ELF64 executable).  This is the deterministic path for offline
# deliverable builds where the target sysroot lacks PipeWire/EGL development
# headers; the staged binary is checked before installation.
elif [ -n "${NUXEL_ISP_PREBUILT:-}" ]; then
    if [ ! -x "$NUXEL_ISP_PREBUILT" ] || ! head -c 4 "$NUXEL_ISP_PREBUILT" | grep -q "$(printf '\177ELF')"; then
        echo "NUXEL_ISP_PREBUILT is not an executable ELF file: $NUXEL_ISP_PREBUILT" >&2
        exit 1
    fi
    backup "$ISP_BIN"
    inst 0755 "$NUXEL_ISP_PREBUILT" "$ISP_BIN"
    echo "nuxel-isp installed from prebuilt ELF ($(readelf -h "$ISP_BIN" 2>/dev/null | awk -F: '/Machine/{gsub(/^ +/,"",$2);print $2}'))"
elif command -v gcc >/dev/null 2>&1 && pkg-config --exists libcrypto 2>/dev/null && find_pw_include >/dev/null; then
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
mkdir -p "$(T /usr/lib64)" "$(T /usr/include/nuxel)"
LIB_STAGE=$(mktemp "$(T /usr/lib64)/libnuxelisp.so.XXXXXX")
if [ -n "$ROOT" ] && [ -f "${NUXEL_CAMERA_PREBUILT_LIB:-/nonexistent}" ]; then
    cp "${NUXEL_CAMERA_PREBUILT_LIB}" "$LIB_STAGE"
    rc=0
else
    gcc -shared -fPIC -O3 -march=armv8-a+crc -o "$LIB_STAGE" "$GST_SRC_DIR/nuxelisp.c"
    rc=$?
fi
if [ "$rc" -eq 0 ]; then
    backup "$(T /usr/lib64/libnuxelisp.so)"
    chmod 0755 "$LIB_STAGE"
    mv -f "$LIB_STAGE" "$(T /usr/lib64/libnuxelisp.so)"
else
    rm -f "$LIB_STAGE"
    echo "libnuxelisp build failed; installed library preserved" >&2
    exit 1
fi
inst 0644 "$GST_SRC_DIR/nuxel-tone-curve.h" "$(T /usr/include/nuxel/nuxel-tone-curve.h)"

# Standard XDG Camera portal backend (one org.freedesktop.portal.Camera
# implementation, backed by the canonical camera grant + the root provider).
STAMP="${STAMP:-$(date +%Y%m%dT%H%M%S)}"
DEST_CAMERA_IMPL="$(T /usr/libexec/nuxel/nuxel-camera-portal-impl)"
backup "$DEST_CAMERA_IMPL"
inst 0755 "$REPO_ROOT/shell/nuxel-camera-portal/nuxel_camera_portal_impl.py" "$DEST_CAMERA_IMPL"
inst 0644 "$REPO_ROOT/shell/nuxel-camera-portal/xdg-desktop-portal/nuxel-camera.portal" "$(T /usr/share/xdg-desktop-portal/portals/nuxel-camera.portal)"
inst 0644 "$REPO_ROOT/shell/nuxel-camera-portal/dbus/org.freedesktop.impl.portal.desktop.nuxel-camera.service" "$(T /usr/share/dbus-1/services/org.freedesktop.impl.portal.desktop.nuxel-camera.service)"
inst 0644 "$REPO_ROOT/shell/nuxel-camera-portal/systemd/nuxel-camera-portal-impl.service" "$(T /etc/systemd/user/nuxel-camera-portal-impl.service)"

# Role-selection CLI (root): rewrites the provider role drop-in and restarts.
inst 0755 "$REPO_ROOT/shell/nuxel-camera-portal/nuxel-camera-set-role" "$(T /usr/lib/nuxel/nuxel-camera-set-role)"
mkdir -p "$(T /usr/bin)"
ln -sfn ../lib/nuxel/nuxel-camera-set-role "$(T /usr/bin/nuxel-camera-set-role)"

# systemd unit
backup "$DEST_UNIT"
inst 0644 "$REPO_ROOT/shell/nuxel-camera-portal/systemd/nuxel-camera-provider.service" "$DEST_UNIT"
inst 0644 "$REPO_ROOT/services/nuxel-s10/systemd/nuxel-camera-runtime.service" "$(T /etc/systemd/system/nuxel-camera-runtime.service)"
inst 0644 "$REPO_ROOT/services/nuxel-s10/systemd/nuxel-camera-runtime.timer" "$(T /etc/systemd/system/nuxel-camera-runtime.timer)"
inst 0644 "$REPO_ROOT/services/nuxel-s10/systemd/nuxel-camera-boot.service" "$(T /etc/systemd/system/nuxel-camera-boot.service)"
inst 0755 "$REPO_ROOT/shell/nuxel-camera-portal/nuxel-camera-startup" "$(T /usr/libexec/nuxel/nuxel-camera-startup)"
inst 0644 "$REPO_ROOT/configs/nuxel/camera/runtime-approved.json" "$(T /etc/nuxel/camera/runtime-approved.json)"
inst 0644 "$REPO_ROOT/configs/nuxel/privacy/camera.json" "$(T /etc/nuxel/privacy/camera.json)"

# polkit rule
backup "$DEST_RULE"
inst 0644 "$REPO_ROOT/shell/nuxel-camera-portal/polkit/50-nuxel-camera-provider.rules" "$DEST_RULE"
inst 0644 "$REPO_ROOT/shell/nuxel-camera-portal/polkit/50-nuxel-camera-switch.rules" "$(T /etc/polkit-1/rules.d/50-nuxel-camera-switch.rules)"

# Marker dir (root-only, world-readable/executable so the bridge can read).
mkdir -p "$(T /run/nuxel-camera)"
chmod 0755 "$(T /run/nuxel-camera)"

if [ -z "$ROOT" ]; then
  systemctl daemon-reload
fi
# If xdg-desktop-portal was started before the camera portal descriptor existed,
# it caches only a stubbed camera portal until it is restarted.  Restart the
# session frontend after installing the descriptor (never the user's shells).
if [ -z "$ROOT" ]; then
  systemctl --user daemon-reload 2>/dev/null || true
  systemctl --user restart xdg-desktop-portal.service 2>/dev/null || true
fi

# The initial parser consumes flags before installation; when no option is
# left, --boot activation happens through the explicit install command below.
if [ -z "$ROOT" ] && [ "${BOOT:-no}" = yes ]; then
    systemctl enable nuxel-camera-provider.service
fi

echo "nuxel camera provider installed (boot=${BOOT:-no})"
