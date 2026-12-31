#!/bin/bash
# Executed inside docker --platform linux/arm64 fedora:43, not on macOS.
set -Eeuo pipefail
# PWNAGE-60000: release images require the pinned kbase GPU set.  A developer
# image may opt into a software fallback explicitly with NUXEL_REQUIRE_KBASE=0.
GPU_REQUIRED="${NUXEL_REQUIRE_KBASE:-0}"
[ "${NUXEL_RELEASE:-0}" = "1" ] && GPU_REQUIRED=1
GPU_MANIFEST="${NUXEL_GPU_MANIFEST:-/nuxel/release/s10plus/gpu/gpu-manifest.json}"
[[ "$(uname -m)" == aarch64 ]] || { echo 'ERROR: expected aarch64 execution' >&2; exit 2; }
DEVICE="${NUXEL_DEVICE:-beyond2lte}"
case "$DEVICE" in
    beyond2lte) BOARD=beyond2lte; PROFILE=s10plus ;;
    beyond1ltexx) BOARD=beyond1lte; PROFILE=beyond1ltexx ;;
    *) echo "Invalid Exynos target" >&2; exit 2 ;;
esac
NAME="${NUXEL_IMAGE_NAME:?}"
MB="${NUXEL_IMAGE_MB:?}"
[[ "$NAME" != */* && "$NAME" == *.img ]] || { echo 'ERROR: invalid image name' >&2; exit 2; }
OUT="/deliver/$NAME"
[[ ! -e "$OUT" ]] || { echo 'ERROR: existing destination; refusing overwrite' >&2; exit 2; }
STAGE="$(mktemp -d /tmp/nuxel-fedora-stage.XXXXXX)"
cleanup() { rm -rf "$STAGE"; }
trap cleanup EXIT
trap 'rm -f "$OUT" "$OUT.sha256"' ERR
# DNF packages are resolved for Fedora 43/aarch64 by an ARM64 Fedora container.
# A dependency error must abort, rather than emitting a deceptive bare /etc tree.
# PWNAGE-54000: nuxel-contacts / nuxel-messages / nuxel-dialer are compiled
# from repo sources into the image and need the GTK4 + libadwaita headers.
dnf -y install tar gzip e2fsprogs findutils coreutils file rpm shadow-utils acl python3 python3-pip python3-pillow \
    gcc gcc-c++ cmake make pkgconf-pkg-config kernel-headers \
    wayland-devel wayland-protocols-devel \
    gtk3-devel webkit2gtk4.1-devel alsa-lib-devel git openssl \
    gtk4-devel libadwaita-devel json-glib-devel glib2-devel pulseaudio-libs-devel \
    systemd-devel sqlite-devel opencore-amr-devel vo-amrwbenc-devel
# --- BOTH Fedora 43 aarch64 repositories are REQUIRED (briq-04a) --------------
# The GA "Everything" repo alone is NOT enough and the failure is not cosmetic:
#   * `stevia` / `stevia-phosh-osk-provider` (the phosh on-screen keyboard) do
#     not exist in GA at all, so `dnf install stevia` aborts the whole build;
#   * `systemd-258.11-1.fc43` -- the exact NEVRA the carried kernel-4.14
#     libsystemd-shared patch was built from -- is in `updates` only (GA has
#     `systemd-258-1.fc43`).  Resolving GA's systemd silently drops the 4.14
#     spawn fix, and every unit start goes back to ENOSYS.
# `phosh`/`phoc` are also 0.49.0 in GA and 0.54.0 in updates.
# Explicit, reproducible repo definitions (no dependence on whatever the
# fedora:43 container image happens to ship, and no reliance on container repo
# ids).  DNF reads these through --setopt=reposdir= below.
REPODIR=/tmp/nuxel-repos
mkdir -p "$REPODIR"
GPGKEY=""
for cand in /etc/pki/rpm-gpg/RPM-GPG-KEY-fedora-43-primary \
            /etc/pki/rpm-gpg/RPM-GPG-KEY-fedora-43 \
            /etc/pki/rpm-gpg/RPM-GPG-KEY-fedora-aarch64; do
  [ -f "$cand" ] && { GPGKEY="$cand"; break; }
done
if [ -n "$GPGKEY" ]; then
  rpm --import "$GPGKEY"
  GPGCHECK=1
else
  echo 'ERROR: Fedora 43 signing key missing; refusing unsigned RPM installation' >&2
  exit 1
fi
for spec in "fedora|$GPGKEY|1" "updates|$GPGKEY|1" \
            "zerotier|/nuxel/configs/nuxel/zerotier/RPM-GPG-KEY-zerotier|1"; do
  rid="${spec%%|*}"; rest="${spec#*|}"; key="${rest%%|*}"
  case "$rid" in
    fedora)  url='https://dl.fedoraproject.org/pub/fedora/linux/releases/$releasever/Everything/$basearch/os' ;;
    updates) url='https://dl.fedoraproject.org/pub/fedora/linux/updates/$releasever/Everything/$basearch' ;;
    zerotier) url='https://download.zerotier.com/redhat/fc/$releasever' ;;
  esac
  {
    printf '[%s]\n' "$rid"
    printf 'name=Fedora 43 aarch64 (%s)\n' "$rid"
    printf 'baseurl=%s\n' "$url"
    printf 'enabled=1\n'
    printf 'metadata_expire=6h\n'
    printf 'gpgcheck=%s\n' "$GPGCHECK"
    printf 'repo_gpgcheck=0\n'
    if [ -n "$key" ]; then printf 'gpgkey=file://%s\n' "$key"; fi
  } > "$REPODIR/nuxel-$rid.repo"
done
# Verify the essential package list against REAL repo metadata before installing
# anything.  No --skip-unavailable: a package that does not exist must be seen.
python3 /nuxel/tools/s10plus/a33/verify-packages.py --quiet --report /tmp/nuxel-packages-report.json \
  || { echo 'ERROR: Fedora 43 essential package manifest did not resolve - see /tmp/nuxel-packages-report.json' >&2; exit 1; }
# Required in the target: real binaries and shared libraries, not .desktop shims.
# `basesystem` was RETIRED in Fedora 43 (0 occurrences in GA and updates); the
# real base is `filesystem` + `setup`.  webkit2gtk4.1/gtk3/alsa-lib are the
# RUNTIME libraries nuxel-pwa-host and nuxel-button-manager are linked against;
# seatd is required by services/nuxel-session/systemd/seatd.service.
# NetworkManager-wifi provides the Wi-Fi device plugin; without it NM creates
# wlan0 as a generic unmanaged device even when the BCM/DHD driver and firmware
# have registered a radio. wpa_supplicant is the configured backend and requires
# Fedora's split libnl3 + libnl3-cli runtime; iw and wireless-regdb provide
# truthful scan/regulatory diagnostics and its required regulatory database.
dnf -y --installroot="$STAGE" --releasever=43 --use-host-config \
    --setopt=reposdir="$REPODIR" --setopt=install_weak_deps=False --setopt=tsflags=nodocs install \
    filesystem setup fedora-release glibc glibc-langpack-en \
    bash coreutils util-linux findutils grep sed gawk \
    systemd-258.11-1.fc43 systemd-udev systemd-networkd dbus-broker dbus-daemon \
    python3 python3-pip python3-cryptography python3-dbus python3-gobject phosh phoc stevia stevia-phosh-osk-provider seatd \
    NetworkManager NetworkManager-wifi wpa_supplicant libnl3 libnl3-cli iw wireless-regdb ModemManager geoclue2 geoclue2-demos bluez bluez-deprecated bluez-obexd \
    mesa-dri-drivers mesa-libEGL mesa-libgbm libinput \
    gtk3 webkit2gtk4.1 gtk4 libadwaita glib-networking libproxy \
    pipewire wireplumber pipewire-utils alsa-lib pulseaudio-libs opencore-amr vo-amrwbenc sqlite-libs mpg123 mpv \
    pipewire-gstreamer gstreamer1 gstreamer1-plugins-base gstreamer1-plugins-good \
    flatpak pulseaudio-utils \
    polkit nftables upower greetd \
    wlr-randr xrandr \
    iproute procps-ng kmod e2fsprogs acl \
    shadow-utils ca-certificates curl \
    wayvnc wayland-utils xrdp xorgxrdp xorg-x11-server-Xorg xorg-x11-server-Xwayland wtype \
    openbox xterm firefox android-tools openssl \
    gnome-software PackageKit PackageKit-command-not-found lxpolkit xfce-polkit appstream \
    xdg-desktop-portal-gtk xdg-desktop-portal-wlr \
    NetworkManager-openvpn wireguard-tools openvpn zerotier-one \
    chocolate-doom freedoom freedoom2 freedoom-freedm
# Resolve Python dependencies in this network-capable Fedora ARM64 container.
# The stage is the same Fedora release but verify the actual interpreter ABI.
# No package-index request is ever made from the target chroot.
builder_abi="$(python3 -c 'import sys,sysconfig,platform; print(sys.implementation.cache_tag,sysconfig.get_config_var("SOABI"),platform.machine())')"
target_abi="$(chroot "$STAGE" python3 -c 'import sys,sysconfig,platform; print(sys.implementation.cache_tag,sysconfig.get_config_var("SOABI"),platform.machine())')"
[ "$builder_abi" = "$target_abi" ] || { echo "ERROR: PenGuru Python ABI mismatch: $builder_abi vs $target_abi" >&2; exit 1; }
WHEELHOUSE="$STAGE/tmp/nuxel-penguru-wheelhouse"
install -d -m 0700 "$WHEELHOUSE"
PIP_INDEX="${NUXEL_PIP_INDEX_URL:-${PIP_INDEX_URL:-${UV_INDEX_URL:-${PIP_DEFAULT_INDEX_URL:-}}}}"
index_args=()
if [ -n "$PIP_INDEX" ]; then index_args=(--index-url "$PIP_INDEX"); fi
# Do not silently switch indexes or downgrade pins. Download all transitive
# dependencies as wheels for the verified target ABI, not host x86 binaries.
# CI has observed transient "Temporary failure in name resolution" (host DNS
# flapping) that pip's single internal retry window does not survive. Retry the
# whole download attempt with bounded exponential backoff on that exact class of
# transient failure; never retry a deterministic resolver/pin/ABI error.
pip_wheel_download() {
  PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_DEFAULT_TIMEOUT=120 PIP_RETRIES=10 \
    python3 -m pip download --only-binary=:all: --dest "$WHEELHOUSE" \
      "${index_args[@]}" onnxruntime==1.32.0 tokenizers==0.22.2 numpy==2.5.5
}
pip_attempt=0
pip_last=''
until pip_wheel_download 2>"$WHEELHOUSE/pip-download.stderr"; do
  pip_attempt=$((pip_attempt + 1))
  pip_last="$(cat "$WHEELHOUSE/pip-download.stderr" 2>/dev/null)"
  # Retry only transient network/DNS conditions, up to a bounded ceiling.
  if ! printf '%s' "$pip_last" | grep -Eq 'name resolution|Temporary failure|connection .* (lost|reset|timed out)|Failed to establish a new connection|timed out'; then
    { echo "ERROR: PenGuru wheel resolution/download failed in the Fedora builder (non-transient); inspect index availability, network and target ABI"; echo "$pip_last"; } >&2
    rm -f "$WHEELHOUSE/pip-download.stderr"
    exit 1
  fi
  if [ "$pip_attempt" -ge 8 ]; then
    { echo "ERROR: PenGuru wheel download still failing after $pip_attempt transient retries:"; echo "$pip_last"; } >&2
    rm -f "$WHEELHOUSE/pip-download.stderr"
    exit 1
  fi
  sleep $(( (pip_attempt < 4) ? 15 : 30 ))
  echo "pip download transient failure (attempt $pip_attempt/8): retrying" >&2
done
rm -f "$WHEELHOUSE/pip-download.stderr"
python3 /nuxel/tools/s10plus/lock-penguru-wheelhouse.py "$WHEELHOUSE" > "$WHEELHOUSE/requirements.lock"
chroot "$STAGE" python3 -m venv --system-site-packages /opt/nuxel-penguru-venv
# Isolate ambient pip configuration; offline install must not contact an index.
chroot "$STAGE" env -i PATH=/usr/bin:/bin HOME=/root PIP_CONFIG_FILE=/dev/null \
  PIP_DISABLE_PIP_VERSION_CHECK=1 /opt/nuxel-penguru-venv/bin/python -m pip install \
  --no-index --find-links=/tmp/nuxel-penguru-wheelhouse --require-hashes \
  --ignore-installed -r /tmp/nuxel-penguru-wheelhouse/requirements.lock
chroot "$STAGE" /opt/nuxel-penguru-venv/bin/python -c \
  'import onnxruntime, tokenizers, numpy; assert "CPUExecutionProvider" in onnxruntime.get_available_providers(); assert numpy.arange(3).sum() == 3'
install -Dm0644 "$WHEELHOUSE/requirements.lock" "$STAGE/usr/share/nuxel/penguru-wheelhouse.lock"
rm -rf "$WHEELHOUSE"
# Keep the normal target resolver configuration under the image network policy.
# PWNAGE-47000 BOOT SAFETY: Nuxel runs systemd PID 1 and the initramfs live
# console from a kernel_t context.  The graphical remote-access packages
# (xrdp/xorgxrdp/tigervnc-selinux) pull in selinux-policy-targeted as a weak
# dependency; when that policy is loaded in enforcing mode, PID 1 cannot exec
# journald/udevd and the phone loops on the boot animation forever (measured on
# 2026-10-31).  Nuxel is documented as "SELinux not enabled by default", so pin
# the shipped image to disabled after the package transaction.  This is a
# rootfs configuration file, not a kernel argument; no bootloader change.
install -d "$STAGE/etc/selinux"
printf 'SELINUX=permissive\nSELINUXTYPE=targeted\n' > "$STAGE/etc/selinux/config"
chmod 0644 "$STAGE/etc/selinux/config"
grep -qx 'SELINUX=permissive' "$STAGE/etc/selinux/config" || {
  echo 'ERROR: SELinux guard failed to disable policy loading' >&2
  exit 1
}
# A newly installed policy must never be able to turn enforcement back on via a
# preset/autorelabel path.  The config above is authoritative for systemd.
rm -f "$STAGE/.autorelabel" 2>/dev/null || true

# The pinned systemd must be what actually landed, or the carried 4.14
# libsystemd-shared patch and the installed binaries do not line up.
INSTALLED_SYSTEMD="$(rpm --root "$STAGE" -q systemd)"
case "$INSTALLED_SYSTEMD" in
  systemd-258.11-1.fc43*) echo "[nuxel] systemd pin OK: $INSTALLED_SYSTEMD" ;;
  *) echo "ERROR: installed $INSTALLED_SYSTEMD, expected systemd-258.11-1.fc43 (carried 4.14 libsystemd patch)" >&2; exit 1 ;;
esac
# PWNAGE-31000: the pre-lockscreen controller invokes mpv by absolute path.  It
# --- current S10+ userspace binaries (A34 TOUCHDOWN) -----------------------
# Build the exact binaries the handset runs from the repository sources *inside
# this arm64 container*.  Earlier builders copied build/out/s10plus/a32/*,
# which only exists on a developer machine; a clean CI checkout has none, and
# those A32 binaries are not the current A34 display/button code.  Everything
# below is compiled natively for aarch64 here, so the release image is
# reproducible from a fresh clone.
B=/tmp/nuxel-current-userspace
mkdir -p "$B"
# The A34 display bridge includes the shared A33 handoff decision header.  Keep
# this repo source path explicit: the clean CI checkout must compile the same
# bridge that is staged onto the handset, without depending on a developer's
# generated include tree.
CFLAGS_COMMON="-O2 -Wall -Wextra -Wno-unused-parameter -std=gnu11 -I$B -I/nuxel/tools/s10plus/a33"
wayland-scanner client-header \
    /nuxel/tools/s10plus/a29/wlr-screencopy-unstable-v1.xml \
    "$B/wlr-screencopy-unstable-v1-client-protocol.h"
wayland-scanner private-code \
    /nuxel/tools/s10plus/a29/wlr-screencopy-unstable-v1.xml \
    "$B/wlr-screencopy-unstable-v1-protocol.c"

# A35-patched A34 bridge: frame-by-frame DECON PAN commits, real AMOLED blank,
# automatic first-frame presentation at boot, and current handoff/colour path.
# PWNAGE-53000: A67 bridge (adaptive idle capture + NEON 2x blit) is the
# active source.  The A34 file is kept for history only.
gcc $CFLAGS_COMMON $(pkg-config --cflags wayland-client) \
    -o "$B/nuxel-wl-fb" /nuxel/tools/s10plus/a67/nuxel-wl-fb.c \
    "$B/wlr-screencopy-unstable-v1-protocol.c" \
    $(pkg-config --libs wayland-client)

# PERF18D: use the same canonical source and protocol generation as native
# builds/deployment. Backend promotion is gated separately by runtime policy.
BUILD_DIR="$B/zc-protocols" \
    /nuxel/tools/s10plus/a69-nuxel-zc-present/build-zc-prod2.sh "$B/nuxel-zc-present"

# A34 screencopy diagnostic (deployed as /usr/local/bin/nuxel-wl-snapshot).
gcc $CFLAGS_COMMON $(pkg-config --cflags wayland-client) \
    -o "$B/nuxel-wl-snapshot" /nuxel/tools/s10plus/a34/nuxel-wl-snapshot.c \
    "$B/wlr-screencopy-unstable-v1-protocol.c" \
    $(pkg-config --libs wayland-client)

# PWNAGE-44000: the A45 PWA host executes SHOT_BIN=/usr/lib/nuxel/nuxel-screenshot
# with one argument (destination PPM).  The A68 helper has exactly that contract
# and bounded screencopy waits, so compile it from source and install it at the
# path the host actually uses.  It is a Wayland screencopy client, never a
# framebuffer writer.
gcc $CFLAGS_COMMON $(pkg-config --cflags wayland-client) \
    -o "$B/nuxel-screenshot" /nuxel/tools/s10plus/a68/nuxel-screenshot.c \
    "$B/wlr-screencopy-unstable-v1-protocol.c" \
    $(pkg-config --libs wayland-client)

# A45 PWA host: the current terminal-window close + host-action fixes, the
# lockscreen/navdock actions, and the lockhead indicator reader (sysfs + /proc,
# with an event-driven uevent refresh).  The source is deliberately compiled from
# tools/s10plus/a45 so the image and the live deployment cannot drift.
gcc $CFLAGS_COMMON $(pkg-config --cflags gtk+-3.0 webkit2gtk-4.1) \
    -I /nuxel/tools/s10plus/a45 -I /nuxel/tools/s10plus/a33 -o "$B/nuxel-pwa-host" \
    /nuxel/tools/s10plus/a45/nuxel-pwa-host.c \
    $(pkg-config --libs gtk+-3.0 webkit2gtk-4.1) -lutil

# PWNAGE-54000: the three GTK4/libadwaita phone apps are built from the
# repository source, not copied from a developer machine.  They share the
# dependency-free nuxel-phone-data layer and are installed into the image.
mkdir -p "$B/native-apps"
for _app in nuxel-contacts nuxel-messages nuxel-dialer; do
  # Messages and Dialer additionally link the Radio1 client (shared C11 GIO
  # code that resolves the per-user Radio1 and the system-bus Radio1Bridge).
  _radio_src=""
  case "$_app" in
    nuxel-messages|nuxel-dialer)
      _radio_src=/nuxel/shell/nuxel-shell/nuxel-phone-data/nuxel-radio-client.c ;;
  esac
  gcc -O2 -Wall -Wextra -Wno-unused-parameter -std=gnu11 \
      $(pkg-config --cflags gtk4 libadwaita-1 json-glib-1.0) \
      -I /nuxel/shell/nuxel-shell/nuxel-phone-data \
      -o "$B/native-apps/$_app" \
      "/nuxel/shell/nuxel-shell/$_app/main.c" \
      /nuxel/shell/nuxel-shell/nuxel-phone-data/nuxel-phone-data.c \
      $_radio_src \
      $(pkg-config --libs gtk4 libadwaita-1 json-glib-1.0)
  test -x "$B/native-apps/$_app" || { echo "ERROR: native app $_app missing" >&2; exit 1; }
done

# PWNAGE-43000/50000: persistent nav dock + native OSD + foreign-toplevel
# controller.  All are built from the same sources the handset runs.
cp -a /nuxel/tools/s10plus/a45 "$B/a45"
NUXEL_NAVDOCK_SKIP_FALLBACK=1 python3 "$B/a45/gen-navdock-art.py"
wayland-scanner client-header \
    /nuxel/tools/s10plus/a45/wlr-layer-shell-unstable-v1.xml \
    "$B/wlr-layer-shell-unstable-v1-client-protocol.h"
wayland-scanner private-code \
    /nuxel/tools/s10plus/a45/wlr-layer-shell-unstable-v1.xml \
    "$B/wlr-layer-shell-unstable-v1-protocol.c"
wayland-scanner client-header /nuxel/tools/s10plus/a45/xdg-shell.xml "$B/xdg-shell-client-protocol.h"
wayland-scanner private-code  /nuxel/tools/s10plus/a45/xdg-shell.xml "$B/xdg-shell-protocol.c"
gcc $CFLAGS_COMMON -I "$B/a45" $(pkg-config --cflags wayland-client) \
    -o "$B/nuxel-navdock" "$B/a45/nuxel-navdock.c" \
    "$B/wlr-layer-shell-unstable-v1-protocol.c" "$B/xdg-shell-protocol.c" \
    $(pkg-config --libs wayland-client)
# Native OSD survives a fullscreen native toplevel.  Reads the same
# /usr/share/nuxel/runtime/osd.json the PWA OSD used.
gcc $CFLAGS_COMMON $(pkg-config --cflags wayland-client cairo pangocairo) \
    -o "$B/nuxel-osd" /nuxel/tools/s10plus/a45/nuxel-osd.c \
    "$B/wlr-layer-shell-unstable-v1-protocol.c" "$B/xdg-shell-protocol.c" \
    $(pkg-config --libs wayland-client cairo pangocairo)
# PWNAGE-110001: persistent native TOP BAR (clock + Wi-Fi arcs + cellular bars
# + battery).  It is the only top surface over native apps and is installed by
# every image build, never silently skipped (a missing statusbar binary was how
# the top-bar icons disappeared).
gcc $CFLAGS_COMMON -I "$B/a45" $(pkg-config --cflags wayland-client cairo pangocairo pango) \
    -o "$B/nuxel-statusbar" "$B/a45/nuxel-statusbar.c" \
    "$B/wlr-layer-shell-unstable-v1-protocol.c" "$B/xdg-shell-protocol.c" \
    $(pkg-config --libs wayland-client cairo pangocairo pango) -lm
if [ ! -x "$B/nuxel-statusbar" ]; then
  echo "ERROR: nuxel-statusbar (top bar) failed to build" >&2
  exit 1
fi
gcc $CFLAGS_COMMON -o "$B/nuxel-foreign-toplevel" /nuxel/tools/s10plus/a59/nuxel-foreign-toplevel.c -ldl

# PWNAGE-50000 graphics probes.  They are diagnostics only and are built when
# the image build has the development headers; absence is not a boot failure.
if pkg-config --exists egl glesv2 wayland-client wayland-egl; then
  gcc $CFLAGS_COMMON -o "$B/nuxel-wayland-egl-probe" \
      /nuxel/tools/s10plus/a67/nuxel-wayland-egl-probe.c \
      "$B/xdg-shell-protocol.c" \
      $(pkg-config --cflags --libs egl glesv2 wayland-client wayland-egl) || true
fi
if ! gcc $CFLAGS_COMMON -o "$B/nuxel-kbase-egl-probe" \
    /nuxel/tools/s10plus/a67/nuxel-kbase-egl-probe.c \
    $(pkg-config --cflags --libs egl glesv2); then
  [ "$GPU_REQUIRED" = 1 ] && { echo "ERROR: required kbase EGL probe failed to build" >&2; exit 1; }
  rm -f "$B/nuxel-kbase-egl-probe"
fi
if pkg-config --exists gtk+-3.0 epoxy; then
  gcc $CFLAGS_COMMON $(pkg-config --cflags gtk+-3.0 epoxy) \
      -o "$B/nuxel-gtk3-gl-probe" /nuxel/tools/s10plus/a67/nuxel-gtk3-gl-probe.c \
      $(pkg-config --libs gtk+-3.0 epoxy) || true
fi
if pkg-config --exists gtk4; then
  gcc $CFLAGS_COMMON $(pkg-config --cflags gtk4) \
      -o "$B/nuxel-gtk4-gsk-probe" /nuxel/tools/s10plus/a67/nuxel-gtk4-gsk-probe.c \
      $(pkg-config --libs gtk4) || true
fi
if pkg-config --exists gtk+-3.0 webkit2gtk-4.1; then
  gcc $CFLAGS_COMMON $(pkg-config --cflags gtk+-3.0 webkit2gtk-4.1) \
      -o "$B/nuxel-webkit-probe" /nuxel/tools/s10plus/a67/nuxel-webkit-probe.c \
      $(pkg-config --libs gtk+-3.0 webkit2gtk-4.1) || true
fi

# A45 button manager: SYN_REPORT touch translation, power menu, Bixby cancel,
# PipeWire absolute volume steps and the central-sound cue fast path.  The
# shared FSM header remains in a34; compiling the old a34 source here silently
# dropped all owner-facing volume fixes from fresh images.
gcc $CFLAGS_COMMON $(pkg-config --cflags alsa) -I /nuxel/tools/s10plus/a34 \
    -o "$B/nuxel-button-manager" \
    /nuxel/tools/s10plus/a45/nuxel-button-manager.c \
    $(pkg-config --libs alsa)

# Minimal-latency soundd client (C, not the slower Python fallback).  The
# volume key path and clock scheduler both depend on this exact binary.
gcc -O2 -Wall -Wextra -Werror -std=gnu11 \
    -o "$B/nuxel-soundctl" /nuxel/services/nuxel-sound/nuxel-soundctl.c

# Current capability-based libinput path shim for the 4.14/udevd-less kernel.
gcc $CFLAGS_COMMON -shared -fPIC -o "$B/libnuxel-libinput-path.so" \
    /nuxel/tools/s10plus/a33/nuxel-libinput-path.c -ldl

# A40/A44 socket-activated Home hardware monitor. The live phone runs this
# collector; a fresh release image must build and install the same source, not
# depend on a previously deployed binary.
gcc -std=c11 -O2 -Wall -Wextra -Werror -o "$B/nuxel-metricsd" \
    /nuxel/services/nuxel-metrics/nuxel-metricsd.c

for _b in nuxel-wl-fb nuxel-wl-snapshot nuxel-screenshot nuxel-pwa-host \
          nuxel-button-manager nuxel-soundctl libnuxel-libinput-path.so \
          nuxel-metricsd nuxel-navdock nuxel-osd \
          nuxel-foreign-toplevel nuxel-zc-present; do
  file "$B/$_b" | grep -q 'ARM aarch64' || { echo "ERROR: $_b is not aarch64" >&2; exit 1; }
done
sha256sum "$B"/nuxel-wl-fb "$B"/nuxel-wl-snapshot "$B"/nuxel-screenshot "$B"/nuxel-pwa-host \
          "$B"/nuxel-button-manager "$B"/nuxel-soundctl \
          "$B"/libnuxel-libinput-path.so "$B"/nuxel-metricsd "$B"/nuxel-navdock \
          "$B"/nuxel-osd "$B"/nuxel-foreign-toplevel "$B"/nuxel-zc-present \
  | tee /tmp/nuxel-current-userspace.sha256

# Keep Nuxel's native phone-specific bits; do not import the G7 Power staging.
install -d "$STAGE/etc/nuxel/device/$DEVICE" "$STAGE/etc/udev/rules.d" \
    "$STAGE/usr/share/nuxel" "$STAGE/usr/lib/nuxel" "$STAGE/usr/bin" \
    "$STAGE/etc/systemd/system/multi-user.target.wants" "$STAGE/etc/nuxel"
if [[ "$DEVICE" == beyond2lte ]]; then
    cp -a /nuxel/configs/s10plus/. "$STAGE/etc/nuxel/device/$DEVICE/"
fi
install -m 0644 "/nuxel/device/$PROFILE/nuxel-$BOARD.conf" "$STAGE/etc/nuxel/nuxel-$BOARD.conf"
install -m 0644 "/nuxel/device/$PROFILE/90-nuxel-$BOARD.rules" "$STAGE/etc/udev/rules.d/90-nuxel-$BOARD.rules"
install -m 0644 "/nuxel/device/$PROFILE/deviceinfo" "$STAGE/etc/nuxel/device/$DEVICE/deviceinfo"
# The launcher is a PWA whose index.html imports `../nuxel-common/bridge.js`
# (pwa/nuxel-common/verify-wiring.js enforces it) and whose application registry
# (pwa/nuxel-home/js/apps.js) addresses the web apps as /pwa/nuxel-apps/... .
# The VM's services/nuxel-web.service therefore serves the REPOSITORY ROOT and the
# launcher URL is /pwa/nuxel-home/index.html.  Staging only pwa/nuxel-home (the
# A25..A29a behaviour) 404'd both the page and the bridge module on the handset
# (measured A29b) and left the WebKit view blank.  So the whole pwa/ tree is
# staged, and the old flat path stays as a symlink for the legacy consumers
# (verify-fedora-phone-rootfs.py checks /usr/share/nuxel/nuxel-home/index.html).
cp -a /nuxel/pwa "$STAGE/usr/share/nuxel/pwa"
# Root-relative /assets URLs used by launcher icons, Quick Settings and
# navigation images must exist in the STATIC WEBROOT, not just in the repo.
# Also stage the owner's real MP3 audio cues (no synthetic substitutes).
install -d "$STAGE/usr/share/nuxel/assets" "$STAGE/usr/share/nuxel/boot"
# PWNAGE-31000: the strict Fedora phone-image verifier requires the original
# pre-lockscreen implementation document and checks its checkout-byte parity.
# Ship the real source file, not a placeholder, in the same rootfs we release.
install -Dm0644 /nuxel/docs/pwnage-31000/IMPLEMENTATION.md \
    "$STAGE/usr/share/nuxel/doc/PWNAGE-31000.md"
cp -a /nuxel/assets/. "$STAGE/usr/share/nuxel/assets/"
# Native application artwork used by Home (Firefox/VLC/GNOME apps) is part of
# the runtime asset tree, not a build-only input.
if [ -d /nuxel/assets/native-app-icons ]; then
  cp -a /nuxel/assets/native-app-icons "$STAGE/usr/share/nuxel/assets/"
fi
for _cue in nuxel-pow.mp3; do
  test -s "$STAGE/usr/share/nuxel/assets/$_cue" || { echo "ERROR: missing cue $_cue" >&2; exit 1; }
done
install -Dm0755 /nuxel/tools/s10plus/a33/nuxel-sound-cue.py \
    "$STAGE/usr/libexec/nuxel/nuxel-sound-cue"
install -Dm0755 /nuxel/services/nuxel-sound/nuxel-soundd.py \
    "$STAGE/usr/libexec/nuxel/nuxel-soundd"
install -Dm0644 /nuxel/services/nuxel-sound/nuxel_audio_outputs.py \
    "$STAGE/usr/lib/nuxel/nuxel_audio_outputs.py"
install -Dm0644 /nuxel/tools/hardware/usb-c-audio/audio-status.py "$STAGE/usr/lib/nuxel/nuxel-audio-status.py"
install -Dm0755 /nuxel/services/nuxel-s10/bin/nuxel-audio-status "$STAGE/usr/bin/nuxel-audio-status"
# USB-C discovery and call interruption share the existing PipeWire session.
install -Dm0755 /nuxel/services/nuxel-sound/nuxel-usb-audio "$STAGE/usr/libexec/nuxel/nuxel-usb-audio"
install -Dm0644 /nuxel/services/nuxel-sound/nuxel-usb-audio.service "$STAGE/etc/systemd/system/nuxel-usb-audio.service"
cc -O2 -Wall -Wextra -Werror $(pkg-config --cflags gio-2.0 libpulse-simple) \
    /nuxel/services/nuxel-incoming-call/incoming-call-watch.c \
    -o "$B/nuxel-incoming-call-watch" $(pkg-config --libs gio-2.0 libpulse-simple) -lm
install -Dm0755 "$B/nuxel-incoming-call-watch" "$STAGE/usr/libexec/nuxel/nuxel-incoming-call-watch"
install -Dm0755 /nuxel/services/nuxel-incoming-call/present-phone.py "$STAGE/usr/libexec/nuxel/nuxel-present-incoming-phone"
install -Dm0644 /nuxel/services/nuxel-incoming-call/nuxel-incoming-call-watch.service "$STAGE/etc/systemd/system/nuxel-incoming-call-watch.service"
ln -sf ../nuxel-usb-audio.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-usb-audio.service"
ln -sf ../nuxel-incoming-call-watch.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-incoming-call-watch.service"

install -Dm0755 "$B/nuxel-soundctl" "$STAGE/usr/libexec/nuxel/nuxel-soundctl"
install -Dm0755 /nuxel/services/nuxel-sound/nuxel-soundctl \
    "$STAGE/usr/bin/nuxel-audio-ctl"
install -Dm0755 /nuxel/services/nuxel-sound/install-sound-library.sh \
    "$STAGE/usr/libexec/nuxel/install-sound-library"
install -Dm0755 /nuxel/services/nuxel-clock/nuxel-clockd.py \
    "$STAGE/usr/libexec/nuxel/nuxel-clockd"
install -Dm0644 /nuxel/services/nuxel-sound/nuxel-soundd.service \
    "$STAGE/etc/systemd/system/nuxel-soundd.service"
install -Dm0644 /nuxel/services/nuxel-clock/nuxel-clockd.service \
    "$STAGE/etc/systemd/system/nuxel-clockd.service"
ln -sf ../nuxel-soundd.service \
    "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-soundd.service"
ln -sf ../nuxel-clockd.service \
    "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-clockd.service"
# A40/A44 metrics daemon + socket activation. This is the same collector the
# live userspace reports through /metrics; without it a fresh image would lose
# the CPU/MEM/GPU/VRAM meters.
install -Dm0755 "$B/nuxel-metricsd" "$STAGE/usr/lib/nuxel/nuxel-metricsd"
install -Dm0644 /nuxel/services/nuxel-metrics/nuxel-metrics.service \
    "$STAGE/etc/systemd/system/nuxel-metrics.service"
install -Dm0644 /nuxel/services/nuxel-metrics/nuxel-metrics.socket \
    "$STAGE/etc/systemd/system/nuxel-metrics.socket"
install -d "$STAGE/etc/systemd/system/sockets.target.wants"
ln -sf ../nuxel-metrics.socket \
    "$STAGE/etc/systemd/system/sockets.target.wants/nuxel-metrics.socket"
# PWNAGE-58000: the idle/wakeup tuning that was committed in 794c879 is now
# part of the shipped image, not just the repository.  Three separate pieces:
#   1. the one-shot nuxel-perf-tune.service (I/O scheduler + dirty writeback +
#      swappiness; userspace-only and reversible on the next boot);
#   2. the journald drop-in that bounds the vendor kernel's driver-log volume on
#      a phone-sized rootfs;
#   3. a multi-user.target wants symlink so a fresh image actually enables 1.
# The build text itself is the boot-graph contract: verify-service-graph.py
# asserts the install and enablement lines, and verify-fedora-phone-rootfs.py
# proves the packaged bytes match these exact repository sources.
install -d "$STAGE/etc/systemd/journald.conf.d"
install -m 0755 /nuxel/services/nuxel-performance/bin/nuxel-perf-tune.sh \
    "$STAGE/usr/lib/nuxel/nuxel-perf-tune.sh"
install -m 0644 /nuxel/services/nuxel-performance/systemd/nuxel-perf-tune.service \
    "$STAGE/etc/systemd/system/nuxel-perf-tune.service"
install -m 0644 /nuxel/configs/nuxel/performance/journald.conf \
    "$STAGE/etc/systemd/journald.conf.d/50-nuxel-performance.conf"
ln -sf ../nuxel-perf-tune.service \
    "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-perf-tune.service"
# Package the already-existing haptics implementation and preferences. Do NOT
# enable an additional vibrator owner automatically: the older haptics bridge
# may already own the device on live phones. Physical owner test is required.
install -Dm0644 /nuxel/configs/nuxel/haptics/settings.json \
    "$STAGE/etc/nuxel/haptics/settings.json"
install -Dm0755 /nuxel/services/nuxel-haptics/nuxel-hapticsd.py \
    "$STAGE/usr/lib/nuxel/nuxel-hapticsd.py"
install -Dm0644 /nuxel/services/nuxel-haptics/nuxel-haptics.service \
    "$STAGE/etc/systemd/system/nuxel-haptics.service"
install -Dm0755 /nuxel/services/nuxel-haptics/nuxel-haptics-sleep \
    "$STAGE/usr/libexec/nuxel/nuxel-haptics-sleep"
ln -sfn pwa/nuxel-home "$STAGE/usr/share/nuxel/nuxel-home"
install -m 0755 /nuxel/tools/s10plus/nuxel-fb-phone-aarch64 "$STAGE/usr/bin/nuxel-fb-phone"
install -m 0644 /nuxel/assets/nuxel-background.png "$STAGE/usr/share/nuxel/nuxel-background.png"
# The launcher stylesheet (css/style.css:60) references
# ../assets/nuxel-background.png RELATIVE TO css/, i.e.
# pwa/nuxel-home/assets/nuxel-background.png.  That per-app copy is git-ignored
# (single-sourced in assets/, normally placed by tools/dedupe-assets.sh) and the
# A25..A29 staging never created it, so the handset rendered with no wallpaper
# (measured: HTTP 404 for that path, A31).  Stage it explicitly for the home PWA
# and for every PWA app, and keep the canonical path for legacy consumers.
for _d in "$STAGE/usr/share/nuxel/pwa/nuxel-home" \
          "$STAGE/usr/share/nuxel/pwa/nuxel-apps/calendar" \
          "$STAGE/usr/share/nuxel/pwa/nuxel-apps/camera-gallery" \
          "$STAGE/usr/share/nuxel/pwa/nuxel-apps/files" \
          "$STAGE/usr/share/nuxel/pwa/nuxel-apps/mail" \
          "$STAGE/usr/share/nuxel/pwa/nuxel-apps/notes"; do
  [ -d "$_d" ] || continue
  install -d "$_d/assets"
  install -m 0644 /nuxel/assets/nuxel-background.png "$_d/assets/nuxel-background.png"
done
# --- A29: the UTM launcher port (Wayland-only; /dev/fb0 output bridge) -------
# The launcher itself is not rebuilt here: pwa/nuxel-home is already staged above
# and the binaries below only carry it (display host + bridge + touch arming).
# See docs/s10plus-autonomous-boot-repair/UTM-LAUNCHER-PORT/A29-PORT-RECORD.md.
install -d "$STAGE/etc/nuxel" "$STAGE/usr/lib/nuxel"
# A31 is the shipped revision: single-owner framebuffer handoff, boot-animation
# ownership signal for the launcher, capability-aware WebKit permissions, web
# process supervision, and the libinput path shim that gives phoc the real
# touchscreen on a kernel with no VT and no usable udev daemon.
install -m 0755 /nuxel/tools/s10plus/a29/nuxel-touch-arm "$STAGE/usr/lib/nuxel/nuxel-touch-arm"
# A34 is the shipped revision (TOUCHDOWN): the A35-patched A34 display
# bridge (per-frame PAN + powerdown), the A34 button manager (SYN_REPORT touch translation,
# 11-entry power menu with Cancel first, deferred Bixby cancelled by Power) and
# the current PWA host (terminal surface close + host action fixes).  All were
# built from repository sources above, not copied from a developer's build tree.
install -m 0755 "$B/nuxel-wl-fb"               "$STAGE/usr/lib/nuxel/nuxel-wl-fb"
install -m 0755 "$B/nuxel-zc-present"          "$STAGE/usr/lib/nuxel/nuxel-zc-present"
# Native rebuild inputs match the live payload's layout, including shared headers.
install -d "$STAGE/usr/lib/nuxel/perf18c/src/gen" "$STAGE/usr/lib/nuxel/perf18c/common"
for _zc_src in nuxel-zc-present-prod2.c decon-uapi.h dmabuf-alloc.h present-state.h present-fence.h; do
  install -m 0644 "/nuxel/tools/s10plus/a69-nuxel-zc-present/$_zc_src" "$STAGE/usr/lib/nuxel/perf18c/src/"
done
install -m 0755 /nuxel/tools/s10plus/a69-nuxel-zc-present/build-zc-prod2.sh "$STAGE/usr/lib/nuxel/perf18c/src/"
install -m 0644 /nuxel/tools/s10plus/common/nuxel-display-owner.h "$STAGE/usr/lib/nuxel/perf18c/common/"
for _protocol in linux-dmabuf-unstable-v1 wlr-screencopy-unstable-v1; do
  install -m 0644 "/nuxel/tools/s10plus/a69-nuxel-zc-present/gen/$_protocol.xml" "$STAGE/usr/lib/nuxel/perf18c/src/gen/"
done
install -d "$STAGE/usr/lib/nuxel/perf18c/systemd"
install -m 0755 /nuxel/services/nuxel-present/bin/*.sh "$STAGE/usr/lib/nuxel/perf18c/"
install -m 0644 /nuxel/services/nuxel-present/systemd/*.service "$STAGE/usr/lib/nuxel/perf18c/systemd/"

install -m 0755 "$B/nuxel-pwa-host"            "$STAGE/usr/lib/nuxel/nuxel-pwa-host"
for _app in nuxel-contacts nuxel-messages nuxel-dialer; do
  install -m 0755 "$B/native-apps/$_app" "$STAGE/usr/bin/$_app"
done
install -m 0755 "$B/nuxel-button-manager"      "$STAGE/usr/lib/nuxel/nuxel-button-manager"
install -m 0755 "$B/libnuxel-libinput-path.so" "$STAGE/usr/lib/nuxel/libnuxel-libinput-path.so"
install -d "$STAGE/usr/local/bin"
install -m 0755 "$B/nuxel-wl-snapshot"         "$STAGE/usr/local/bin/nuxel-wl-snapshot"
install -m 0755 "$B/nuxel-screenshot"          "$STAGE/usr/lib/nuxel/nuxel-screenshot"
# console control for the same configuration the Settings app uses
install -m 0755 /nuxel/tools/s10plus/a32/nuxelctl                     "$STAGE/usr/bin/nuxelctl"
# Stage the same four binaries verified before image construction.
bash /nuxel/tools/s10plus/a43/stage-sms-userspace.sh "$STAGE" /nuxel
# GNOME Calls / callaudiod presentation is retired; shared Radio1 backend
# remains the sole native telephony owner.
# D-Bus policies and the corrected shared session-bus policy.
install -Dm0644 /nuxel/tools/s10plus/s5000ap-05/nl.nuxel.Radio1.conf \
    "$STAGE/etc/dbus-1/system.d/nl.nuxel.Radio1.conf"
install -Dm0644 /nuxel/services/nuxel-radio-bridge/dbus/nl.nuxel.Radio1-bridge.conf \
    "$STAGE/etc/dbus-1/system.d/nl.nuxel.Radio1-bridge.conf"
install -Dm0644 /nuxel/services/nuxel-ofono-bridge/dbus/org.ofono.conf \
    "$STAGE/etc/dbus-1/system.d/org.ofono.conf"
install -Dm0644 /nuxel/services/nuxel-s10/dbus/session-local.conf \
    "$STAGE/etc/dbus-1/session-local.conf"
install -Dm0644 /nuxel/services/nuxel-s10/dbus/session-local.conf \
    "$STAGE/usr/share/nuxel/etc/dbus-1/session-local.conf"
install -Dm0755 /nuxel/services/nuxel-s10/bin/nuxel-dbus-session-profile \
    "$STAGE/usr/libexec/nuxel/nuxel-dbus-session-profile"
# Units for every owner in the native telephony/audio path, enabled at boot.
install -Dm0644 /nuxel/services/nuxel-s10/systemd/nuxel-dbus-session-profile.service \
    "$STAGE/etc/systemd/system/nuxel-dbus-session-profile.service"
install -Dm0644 /nuxel/tools/s10plus/s5000ap-05/nuxel-radiod.service \
    "$STAGE/etc/systemd/system/nuxel-radiod.service"
install -Dm0644 /nuxel/services/nuxel-radio-bridge/systemd/nuxel-radio-bridge.service \
    "$STAGE/etc/systemd/system/nuxel-radio-bridge.service"
install -Dm0644 /nuxel/services/nuxel-ofono-bridge/systemd/nuxel-ofono-bridge.service \
    "$STAGE/etc/systemd/system/nuxel-ofono-bridge.service"
install -d "$STAGE/etc/systemd/system/multi-user.target.wants"
for _tel_unit in nuxel-dbus-session-profile.service nuxel-radiod.service \
                 nuxel-radio-bridge.service; do
  ln -sf "../$_tel_unit" "$STAGE/etc/systemd/system/multi-user.target.wants/$_tel_unit"
done
for _tel_bin in nuxel-radiod nuxel-radio-bridge nuxel-ofono-bridge nuxel-messages; do
  test -x "$STAGE/usr/libexec/nuxel/$_tel_bin" || {
    echo "ERROR: $_tel_bin missing from rootfs" >&2; exit 1; }
done

# --- PWNAGE-46000: one orientation owner + policy + presenter contract ------
# Bridge, Settings and Quick Settings all exec /usr/libexec/nuxel/nuxel-orientationd.
# Install the daemon and its importable package together, at the exact path the
# Bridge uses.  A clean image must never silently omit this feature again.
install -d "$STAGE/usr/libexec/nuxel/nuxel_orientation"            "$STAGE/etc/nuxel/orientation"            "$STAGE/var/lib/nuxel/orientation"
install -m 0755 /nuxel/services/nuxel-orientation/nuxel-orientationd     "$STAGE/usr/libexec/nuxel/nuxel-orientationd"
for _of in __init__.py policy.py sensors.py apply.py scopes.py; do
  install -m 0644 "/nuxel/services/nuxel-orientation/nuxel_orientation/$_of"       "$STAGE/usr/libexec/nuxel/nuxel_orientation/$_of"
done
install -m 0644 /nuxel/configs/nuxel/orientation/orientation.json     "$STAGE/etc/nuxel/orientation/orientation.json"
install -m 0644 /nuxel/configs/nuxel/orientation/orientation.schema.json     "$STAGE/etc/nuxel/orientation/orientation.schema.json"
install -m 0644 /nuxel/configs/nuxel/orientation/app-defaults.json     "$STAGE/etc/nuxel/orientation/app-defaults.json"
install -m 0644 /nuxel/services/nuxel-orientation/systemd/nuxel-orientationd.service     "$STAGE/etc/systemd/system/nuxel-orientationd.service"
install -m 0755 /nuxel/services/nuxel-orientation/nuxel_ssp_bridge.py     "$STAGE/usr/libexec/nuxel/nuxel-ssp-bridge"
install -m 0644 /nuxel/services/nuxel-orientation/nuxel_mcu_owner.py      "$STAGE/usr/libexec/nuxel/nuxel_mcu_owner.py"
install -m 0755 /nuxel/services/nuxel-orientation/nuxel_mcu_supervisor.py "$STAGE/usr/libexec/nuxel/nuxel-mcu-supervisor"
install -m 0644 /nuxel/services/nuxel-orientation/systemd/nuxel-ssp-bridge.service     "$STAGE/etc/systemd/system/nuxel-ssp-bridge.service"
# The SSP bridge is the sole physical ttyBCM owner.  Its native GNSS protocol
# modules are importable there and by the authorized location consumer; the
# obsolete standalone nuxel-gnss-lhd unit is deliberately not enabled.
install -d "$STAGE/usr/lib/nuxel/nuxel-gnss"
for _gnss_source in /nuxel/services/nuxel-gnss/src/*; do
  case "$_gnss_source" in
    *.py|*.json)
      install -m 0644 "$_gnss_source" "$STAGE/usr/lib/nuxel/nuxel-gnss/$(basename "$_gnss_source")" ;;
  esac
done
# SSP firmware tooling is built from source inside the ARM64 builder.
# Package only: no firmware trial, service enable, or device access at build time.
_ssp_build="$(mktemp -d /tmp/nuxel-ssp-tools.XXXXXX)"
make -C /nuxel/tools/s10plus/ssp-native OUT="$_ssp_build" CC=gcc all
for _ssp_tool in nuxel_bbd_flash nuxel_bbd_download nuxel_bbd_host; do
  file "$_ssp_build/$_ssp_tool" | grep -q 'ARM aarch64' || {
    echo "ERROR: $_ssp_tool is not an ARM64 ELF" >&2; exit 1;
  }
  install -m 0755 "$_ssp_build/$_ssp_tool" "$STAGE/usr/libexec/nuxel/$_ssp_tool"
done
rm -rf "$_ssp_build"
install -Dm0644 /nuxel/docs/beta-finalization/live/PWNAGE-46000-TODO.md     "$STAGE/usr/share/doc/nuxel/PWNAGE-46000.md"
install -m 0755 /nuxel/tools/pwnage46000/rotation-notes.py \
    "$STAGE/usr/local/bin/nuxel-rotation-notes"
install -m 0755 /nuxel/services/nuxel-remote-desktop/bin/nuxel-orientation-remote-sync \
    "$STAGE/usr/libexec/nuxel/nuxel-orientation-remote-sync"
# The service imports `nuxel_orientation` from its own directory.  Prove the
# installed copy is importable now, not after boot.
PYTHONPATH="$STAGE/usr/libexec/nuxel" python3 -c     'from nuxel_orientation.policy import SEVEN_MODES, MODE_ORDER; assert len(MODE_ORDER)==7 and len(SEVEN_MODES)==7'
test -x "$STAGE/usr/libexec/nuxel/nuxel-orientationd" || {
  echo "ERROR: orientation daemon missing from rootfs" >&2; exit 1; }
test -f "$STAGE/etc/nuxel/orientation/orientation.json" || {
  echo "ERROR: orientation config missing from rootfs" >&2; exit 1; }
test -f "$STAGE/etc/nuxel/orientation/app-defaults.json" || {
  echo "ERROR: per-app orientation defaults missing from rootfs" >&2; exit 1; }
test -f "$STAGE/etc/systemd/system/nuxel-orientationd.service" || {
  echo "ERROR: orientation service unit missing from rootfs" >&2; exit 1; }
# wlr-randr is the actual transform backend used by apply.py.  A rootfs with the
# daemon but without this executable reports "applied: false" forever.
test -x "$STAGE/usr/bin/wlr-randr" || {
  echo "ERROR: wlr-randr missing from rootfs (orientation transform backend)" >&2; exit 1; }
test -x "$STAGE/usr/libexec/nuxel/nuxel-orientation-remote-sync" || {
  echo "ERROR: orientation remote sync helper missing from rootfs" >&2; exit 1; }
for _app in nuxel-contacts nuxel-messages nuxel-dialer; do
  test -x "$STAGE/usr/bin/$_app" || {
    echo "ERROR: native phone app $_app missing from rootfs" >&2; exit 1; }
done
test -f "$STAGE/usr/share/nuxel/pwa/nuxel-apps/clipper/index.html" || {
  echo "ERROR: Clipper app missing from rootfs" >&2; exit 1; }
test -x "$STAGE/usr/bin/xrandr" || {
  echo "ERROR: xrandr missing from rootfs (XRDP geometry probe)" >&2; exit 1; }
# default device configuration: the S10+ port starts from its own profile, and a
# full rebuild must reproduce what the live deployment installed
install -d "$STAGE/etc/nuxel/display" "$STAGE/etc/nuxel/input"
install -m 0644 /nuxel/configs/nuxel/statusbar-safezones.json "$STAGE/etc/nuxel/display/statusbar-safezones.json"
# PWNAGE-52000: UI-only icon visibility.  Never clobber the owner's document on
# a rootfs refresh; the default is installed only when the file is absent.
if [ ! -e "$STAGE/etc/nuxel/display/statusbar-icons.json" ]; then
  install -m 0644 /nuxel/configs/nuxel/display/statusbar-icons.json "$STAGE/etc/nuxel/display/statusbar-icons.json"
fi
install -m 0644 /nuxel/configs/nuxel/buttons.json             "$STAGE/etc/nuxel/input/buttons.json"
install -m 0644 /nuxel/configs/nuxel/input/button-fsm.json    "$STAGE/etc/nuxel/input/button-fsm.json"
install -d "$STAGE/etc/nuxel/buttons" "$STAGE/etc/nuxel/leds" "$STAGE/var/cache/nuxel/thumbnails"
install -m 0644 /nuxel/configs/nuxel/buttons/reboot-gate.json "$STAGE/etc/nuxel/buttons/reboot-gate.json"
install -m 0644 /nuxel/configs/nuxel/leds/leds.json          "$STAGE/etc/nuxel/leds/leds.json"
# PWNAGE-45000: hardware/provider policy + diagnostics + explicit MTP share root.
install -d "$STAGE/etc/nuxel/notifications" "$STAGE/etc/nuxel/nfc" \
           "$STAGE/etc/nuxel/security" "$STAGE/var/lib/nuxel/security" \
           "$STAGE/var/lib/nuxel/notifications" "$STAGE/var/lib/nuxel/leds" \
           "$STAGE/home/nuxel/Shared/Downloads" "$STAGE/home/nuxel/Shared/Pictures" \
           "$STAGE/home/nuxel/Shared/Documents" "$STAGE/home/nuxel/Shared/Music" \
           "$STAGE/home/nuxel/Shared/Videos"
chmod 0700 "$STAGE/var/lib/nuxel/security"
chown -R 1000:1000 "$STAGE/home/nuxel/Shared"
install -d "$STAGE/usr/share/doc/nuxel"
# The notification daemon runs as nuxel-notifications and must be able to
# replace its canonical history file in /var/lib/nuxel without broad writes.
chgrp nuxel-notifications "$STAGE/var/lib/nuxel" 2>/dev/null || true
# 0771 = traverse for the bridge even if a future image tool drops POSIX ACLs;
# the directory is not listable by other users and its children stay 0700/0770.
chmod 0771 "$STAGE/var/lib/nuxel"
install -m 0644 /nuxel/configs/nuxel/notifications/dnd.json "$STAGE/etc/nuxel/notifications/dnd.json"
install -m 0644 /nuxel/configs/nuxel/notifications/README.md "$STAGE/usr/share/doc/nuxel/notifications-policy.md" 2>/dev/null || true
install -m 0644 /nuxel/configs/nuxel/nfc/nfc.json "$STAGE/etc/nuxel/nfc/nfc.json"
install -m 0644 /nuxel/configs/nuxel/nfc/README.md "$STAGE/usr/share/doc/nuxel/nfc.md" 2>/dev/null || true

# PWNAGE-65000: one root-owned NFC service owns /dev/sec-nfc.  It stays
# default-OFF and does not open the controller until an explicit enable/scan.
install -d "$STAGE/usr/lib/nuxel/nuxel-nfc/nuxel_nfc" "$STAGE/usr/libexec/nuxel" \
           "$STAGE/etc/udev/rules.d"
install -m 0644 /nuxel/services/nuxel-nfc/nuxel_nfc/*.py \
    "$STAGE/usr/lib/nuxel/nuxel-nfc/nuxel_nfc/"
install -m 0755 /nuxel/services/nuxel-nfc/nuxel-nfc "$STAGE/usr/libexec/nuxel/nuxel-nfc"
# Build from current source inside the ARM64 Fedora container. A clean
# checkout has no developer-built helper and NFC data I/O requires it.
gcc -O2 -Wall -Wextra -Werror -std=c11 \
    -o "$B/nuxel-nfc-aid" /nuxel/tools/nuxel-nfc-hce/nuxel-nfc-aid.c
file "$B/nuxel-nfc-aid" | grep -q 'ARM aarch64' || {
  echo 'ERROR: NFC helper is not an ARM64 ELF' >&2; exit 1; }
install -m 0755 "$B/nuxel-nfc-aid" "$STAGE/usr/libexec/nuxel/nuxel-nfc-aid"
install -m 0644 /nuxel/services/nuxel-nfc/nfcd-preflight.py \
    "$STAGE/usr/lib/nuxel/nuxel-nfc/nfcd-preflight.py"
install -m 0644 /nuxel/services/nuxel-nfc/nfc_provider.py \
    "$STAGE/usr/lib/nuxel/nuxel-nfc/nfc_provider.py"
test -x "$STAGE/usr/libexec/nuxel/nuxel-nfc-aid" || {
  echo 'ERROR: NFC helper missing from staged rootfs' >&2; exit 1; }
ln -sfn /usr/libexec/nuxel/nuxel-nfc "$STAGE/usr/bin/nuxel-nfc"
install -m 0644 /nuxel/services/nuxel-nfc/systemd/nuxel-nfcd.service \
    "$STAGE/etc/systemd/system/nuxel-nfcd.service"
install -m 0644 /nuxel/services/nuxel-nfc/90-nuxel-nfc.rules \
    "$STAGE/etc/udev/rules.d/90-nuxel-nfc.rules"
ln -sf ../nuxel-nfcd.service \
    "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-nfcd.service"
test -f "$STAGE/usr/lib/nuxel/nuxel-nfc/nuxel_nfc/daemon.py" || {
  echo 'ERROR: nuxel NFC service missing from staged rootfs' >&2; exit 1; }
# Read-only hardware diagnostics used by Settings > Mobile network / Camera /
# Sensors / NFC / GNSS and the LED pages.  A page whose tool is absent would
# either lie or fail with ENOENT; ship the complete allowlisted set.
install -d "$STAGE/etc/nuxel/modem" "$STAGE/etc/nuxel/camera" \
           "$STAGE/etc/nuxel/sensors" "$STAGE/etc/nuxel/gnss"
for _diag in nfc led modem camera sensors gnss power wifi bluetooth; do
  install -m 0755 "/nuxel/tools/s10plus/a33/nuxel-${_diag}-diag.sh" \
      "$STAGE/usr/local/bin/nuxel-${_diag}-diag.sh"
done
install -m 0644 /nuxel/configs/nuxel/modem/modem.json "$STAGE/etc/nuxel/modem/modem.json"
install -m 0644 /nuxel/configs/nuxel/camera/camera.json "$STAGE/etc/nuxel/camera/camera.json"
# PWNAGE-52000 system privacy gates (never clobber an owner choice).
if [ ! -e "$STAGE/etc/nuxel/security/biometric-unlock.json" ]; then
  install -Dm0644 /nuxel/configs/nuxel/security/biometric-unlock.json "$STAGE/etc/nuxel/security/biometric-unlock.json"
fi
for _priv in camera microphone; do
  if [ ! -e "$STAGE/etc/nuxel/privacy/$_priv.json" ]; then
    install -Dm0644 "/nuxel/configs/nuxel/privacy/$_priv.json" "$STAGE/etc/nuxel/privacy/$_priv.json"
  fi
done
install -m 0644 /nuxel/configs/nuxel/sensors/sensors.json "$STAGE/etc/nuxel/sensors/sensors.json"
install -m 0644 /nuxel/configs/nuxel/gnss/gnss.json "$STAGE/etc/nuxel/gnss/gnss.json"
install -m 0755 /nuxel/tools/s10plus/a45/nuxel-session.sh            "$STAGE/usr/lib/nuxel/nuxel-session.sh"
install -m 0755 /nuxel/tools/s10plus/a67/nuxel-wayland-gpu-wrapper.sh "$STAGE/usr/lib/nuxel/nuxel-wayland-gpu-wrapper.sh"
# The session hook is only useful if the guard binary is actually installed.
# A clean image previously relied on a previously-provisioned handset copy.
install -m 0755 /nuxel/tools/s10plus/a29/nuxel-gstreamer-guard.sh     "$STAGE/usr/lib/nuxel/nuxel-gstreamer-guard.sh"

# --- PWNAGE-61000: MFC diagnostics and truthful decoder policy -------------
# Installed read-only/inventory-first.  Nothing here starts at boot, login,
# package install or Settings render, and nothing opens /dev/video* by default.
# The helper is optional: a software-only image remains valid without it.
install -d "$STAGE/usr/lib/nuxel" "$STAGE/usr/share/nuxel" "$STAGE/etc/nuxel/mfc"
install -m 0755 /nuxel/tools/s10plus/a61/nuxel-mfc-diag     "$STAGE/usr/lib/nuxel/nuxel-mfc-diag"
install -m 0755 /nuxel/tools/s10plus/a61/nuxel-mfc-play     "$STAGE/usr/lib/nuxel/nuxel-mfc-play"
install -m 0755 /nuxel/tools/s10plus/a61/nuxel-mfc-safety-receipt.py     "$STAGE/usr/lib/nuxel/nuxel-mfc-safety-receipt.py"
install -m 0644 /nuxel/tools/s10plus/a61/mfc-status.schema.json     "$STAGE/usr/share/nuxel/mfc-status.schema.json"
install -m 0644 /nuxel/tools/s10plus/a61/mfc-safety-receipt.template.json     "$STAGE/etc/nuxel/mfc/safety-receipt.template.json"
# The decode helper is a real aarch64 binary, never a shell wrapper around an
# unsafe generic player.  Prefer a prebuilt artifact; otherwise cross-compile
# from the repository source when a toolchain is available.
_mfc_decode_bin="${NUXEL_MFC_DECODE_BIN:-/nuxel/build/pwnage61000/nuxel-mfc-decode}"
if [ ! -x "$_mfc_decode_bin" ] && [ -f /nuxel/tools/s10plus/a61/nuxel-mfc-decode.c ]; then
  if [ "$(uname -m)" = "aarch64" ] && command -v cc >/dev/null 2>&1; then
    cc -O2 -Wall -Wextra -Wno-unused-parameter -Wno-format-truncation       -o /tmp/nuxel-mfc-decode /nuxel/tools/s10plus/a61/nuxel-mfc-decode.c       && _mfc_decode_bin=/tmp/nuxel-mfc-decode
  elif command -v aarch64-linux-gnu-gcc >/dev/null 2>&1; then
    aarch64-linux-gnu-gcc -O2 -Wall -Wextra -Wno-unused-parameter -Wno-format-truncation       -o /tmp/nuxel-mfc-decode /nuxel/tools/s10plus/a61/nuxel-mfc-decode.c       && _mfc_decode_bin=/tmp/nuxel-mfc-decode
  fi
fi
if [ -x "$_mfc_decode_bin" ]; then
  install -m 0755 "$_mfc_decode_bin" "$STAGE/usr/lib/nuxel/nuxel-mfc-decode"
else
  echo "[nuxel] NOTE: nuxel-mfc-decode not built; software-only image remains valid" >&2
fi
# PWNAGE-60000: the PWN36000 boot bootstrap used to overwrite a newer deployed
# session on every boot.  Ship the guarded bootstrap and the same session in
# the stage so a cold boot cannot revert the production graphics policy.
if [ -d "$STAGE/usr/lib/nuxel/stage36000" ]; then
  install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-apply-pwnage36000.sh \
      "$STAGE/usr/lib/nuxel/stage36000/apply-pwnage36000.sh"
  install -Dm0755 /nuxel/tools/s10plus/a45/nuxel-session.sh \
      "$STAGE/usr/lib/nuxel/stage36000/session/nuxel-session.sh"
fi
install -m 0755 /nuxel/tools/s10plus/a67/nuxel-gpu-status             "$STAGE/usr/lib/nuxel/nuxel-gpu-status"
# v0.7.7-beta: native Doom engine comparison entry point (Chocolate/UZDoom/
# Crispy).  Nuxel Doom itself is the WebAssembly engine inside the PWA.
install -m 0755 /nuxel/tools/s10plus/a33/doom-engines/nuxel-doom-engine "$STAGE/usr/lib/nuxel/nuxel-doom-engine"
install -Dm0644 /nuxel/configs/nuxel/portals.conf                      "$STAGE/etc/xdg-desktop-portal/portals.conf"
# PWNAGE-96000: protocol-correct Nuxel FileChooser backend (Gallery + Files).
# org.nuxel.Portal remains the separate hardware-permission broker.
install -Dm0755 /nuxel/services/nuxel-portal-chooser/src/nuxel_portal_chooser.py \
    "$STAGE/usr/libexec/nuxel/nuxel-portal-chooser"
install -Dm0755 /nuxel/services/nuxel-portal-chooser/bin/nuxel-portal-status \
    "$STAGE/usr/bin/nuxel-portal-status"
install -Dm0644 /nuxel/services/nuxel-portal-chooser/dbus/org.freedesktop.impl.portal.desktop.nuxel.service \
    "$STAGE/usr/share/dbus-1/services/org.freedesktop.impl.portal.desktop.nuxel.service"
install -Dm0644 /nuxel/services/nuxel-portal-chooser/xdg-desktop-portal/nuxel.portal \
    "$STAGE/usr/share/xdg-desktop-portal/portals/nuxel.portal"
# PWNAGE-97000: shared policy library, Settings test client and MIME-open
# helper.  Gallery/Files receive a real MIME-open handoff through the bridge.
install -Dm0644 /nuxel/services/nuxel-file-handlers/src/nuxel_file_handlers.py \
    "$STAGE/usr/lib/nuxel/nuxel_file_handlers.py"
install -Dm0755 /nuxel/services/nuxel-file-handlers/bin/nuxel-file-handlers \
    "$STAGE/usr/bin/nuxel-file-handlers"
install -Dm0755 /nuxel/services/nuxel-file-handlers/bin/nuxel-open-file \
    "$STAGE/usr/libexec/nuxel/nuxel-open-file"
install -Dm0644 /nuxel/shell/config/org.nuxel.Photos.desktop \
    "$STAGE/usr/share/applications/org.nuxel.Photos.desktop"
install -Dm0644 /nuxel/shell/config/org.nuxel.Files.desktop \
    "$STAGE/usr/share/applications/org.nuxel.Files.desktop"
install -Dm0755 /nuxel/tools/s10plus/a45/nuxel-graphics-profile \
    "$STAGE/usr/lib/nuxel/nuxel-graphics-profile"
install -Dm0644 /nuxel/configs/nuxel/graphics/graphics-profile.json \
    "$STAGE/etc/nuxel/graphics/graphics-profile.json"
if [ -x "$B/nuxel-wayland-egl-probe" ]; then
  install -m 0755 "$B/nuxel-wayland-egl-probe" "$STAGE/usr/lib/nuxel/nuxel-wayland-egl-probe"
fi
if [ -x "$B/nuxel-kbase-egl-probe" ]; then
  install -m 0755 "$B/nuxel-kbase-egl-probe" "$STAGE/usr/lib/nuxel/nuxel-kbase-egl-probe"
fi
for _probe in nuxel-gtk3-gl-probe nuxel-gtk4-gsk-probe nuxel-webkit-probe; do
  if [ -x "$B/$_probe" ]; then
    install -m 0755 "$B/$_probe" "$STAGE/usr/lib/nuxel/$_probe"
  fi
done
if [ -x "$B/nuxel-kbase-egl-probe" ]; then
  install -m 0755 "$B/nuxel-kbase-egl-probe" "$STAGE/usr/lib/nuxel/nuxel-kbase-egl-probe"
elif [ "$GPU_REQUIRED" = 1 ]; then
  echo "ERROR: required kbase EGL probe is missing at $B/nuxel-kbase-egl-probe" >&2
  exit 1
fi

# PWNAGE-51000/53000: the S10+ GPU baseline is the vendor kbase Mali-G76 path,
# NOT a DRM render node.  Install the exact kbase Mesa/wlroots set that runs on
# the handset.  The canonical, hash-pinned copy lives in release/s10plus/gpu
# (recorded from the physical phone); build/out/s10plus/kbase-gpu is only a
# developer rebuild and is used when the canonical copy is absent.
KBASE_GPU=/nuxel/release/s10plus/gpu
if [ "$GPU_REQUIRED" = 1 ]; then
  # Release builds must use the canonical, manifest-pinned set.  Never silently
  # fall back to a developer tree or to stock Mesa/llvmpipe.
  [ -f "$GPU_MANIFEST" ] || { echo "ERROR: GPU manifest missing: $GPU_MANIFEST" >&2; exit 1; }
  [ -f "$KBASE_GPU/SHA256SUMS" ] || { echo "ERROR: $KBASE_GPU/SHA256SUMS missing" >&2; exit 1; }
  ( cd "$KBASE_GPU" && sha256sum -c SHA256SUMS --quiet ) || {
    echo "ERROR: release GPU assets failed SHA-256 verification in $KBASE_GPU" >&2; exit 1; }
else
  [ -f "$KBASE_GPU/libEGL_mesa.so.0.0.0" ] || KBASE_GPU=/nuxel/build/out/s10plus/kbase-gpu/lib
fi
if [ -f "$KBASE_GPU/libEGL_mesa.so.0.0.0" ] && \
   [ -f "$KBASE_GPU/libgallium_dri.so" ] && \
   [ -f "$KBASE_GPU/libwlroots-0.19.so" ]; then
  install -m 0644 "$KBASE_GPU/libEGL_mesa.so.0.0.0" "$STAGE/usr/lib64/libEGL_mesa.so.0.0.0"
  install -m 0755 "$KBASE_GPU/libgallium_dri.so"   "$STAGE/usr/lib64/libgallium_dri.so"
  install -m 0644 "$KBASE_GPU/libwlroots-0.19.so"   "$STAGE/usr/lib64/libwlroots-0.19.so"
  # Native output authorization is a Phoc integration, not just a wlroots
  # symbol. Never leave the distribution compositor paired with this backend.
  test -x "$KBASE_GPU/phoc" || { echo "ERROR: pinned native Phoc missing" >&2; exit 1; }
  install -m 0755 "$KBASE_GPU/phoc" "$STAGE/usr/sbin/phoc"
  # PERF18V: the custom WebKit/JSC generation is part of the same manifest.
  # Stock Fedora packages supply dependencies/data, not these qualified ELFs.
  # The release hash preflight above rejects missing LFS objects and pointers.
  if [ "$GPU_REQUIRED" = 1 ]; then
    python3 /nuxel/tools/s10plus/a67/install-webkit-release.py "$GPU_MANIFEST" "$STAGE"
  fi
  # glvnd vendor file: the canonical dir carries the phone's 50_mesa.json
  # content; the developer tree keeps it one level up.  Never ship a missing
  # file silently - glvnd would then pick the stock (llvmpipe) library.
  for _json in "$KBASE_GPU/50_mesa.json" "$KBASE_GPU/../50_mesa.json"; do
    [ -f "$_json" ] && break
  done
  [ -f "$_json" ] || { echo "ERROR: 50_mesa.json not found under $KBASE_GPU" >&2; exit 1; }
  install -m 0644 "$_json" "$STAGE/usr/share/glvnd/egl_vendor.d/50_mesa.json"
  # PWNAGE-53000/60000: pin the kbase EGL build by absolute path so a Mesa
  # package update cannot silently reset the glvnd symlink to the stock library.
  install -d -m 0755 "$STAGE/etc/nuxel"
  if [ "$GPU_REQUIRED" = 1 ] && [ -f "$KBASE_GPU/egl-kbase.json" ]; then
    install -m 0644 "$KBASE_GPU/egl-kbase.json" "$STAGE/etc/nuxel/egl-kbase.json"
    install -m 0755 "$KBASE_GPU/nuxel-graphics-profile" "$STAGE/usr/lib/nuxel/nuxel-graphics-profile"
    install -Dm0644 "$KBASE_GPU/graphics-profile.json" "$STAGE/etc/nuxel/graphics/graphics-profile.json"
    install -m 0755 "$KBASE_GPU/nuxel-gpu-status" "$STAGE/usr/lib/nuxel/nuxel-gpu-status"
    install -m 0755 "$KBASE_GPU/nuxel-wayland-gpu-wrapper.sh" "$STAGE/usr/lib/nuxel/nuxel-wayland-gpu-wrapper.sh"
    install -m 0755 "$KBASE_GPU/nuxel-session.sh" "$STAGE/usr/lib/nuxel/nuxel-session.sh"
  else
    printf '{\n  "file_format_version": "1.0.0",\n  "ICD": { "library_path": "/usr/lib64/libEGL_mesa.so.0.0.0" }\n}\n' \
        > "$STAGE/etc/nuxel/egl-kbase.json"
  fi
  ln -sfn libEGL_mesa.so.0.0.0 "$STAGE/usr/lib64/libEGL_mesa.so.0"
  ln -sfn ../libgallium_dri.so "$STAGE/usr/lib64/dri/panfrost_dri.so"
  ln -sfn ../libgallium_dri.so "$STAGE/usr/lib64/dri/exynos_dri.so"
  if [ -f "$GPU_MANIFEST" ]; then
    install -Dm0644 "$GPU_MANIFEST" "$STAGE/usr/share/nuxel/gpu-manifest.json"
    install -Dm0644 "$(dirname "$GPU_MANIFEST")/SHA256SUMS" "$STAGE/usr/share/nuxel/gpu-SHA256SUMS"
    # Ship the same qualified vendor into the Flatpak-visible tree. The ICD
    # must contain the handset path, never the temporary image staging path.
    if [ "$GPU_REQUIRED" = 1 ]; then
      NUXEL_GPU_MANIFEST="$GPU_MANIFEST" LICENSE_BIN="$STAGE/usr/lib64" \
        MESA_OUT="$STAGE/usr/lib64" NUXEL_GPU_EGL_RUNTIME_DEST=/var/lib/nuxel/gpu-egl \
        /nuxel/tools/s10plus/a67/stage-gpu-egl-flatpak.sh "$STAGE/var/lib/nuxel/gpu-egl"
    fi
  fi
  echo "[nuxel-rootfs] kbase GPU userspace installed (Mali-G76 / Panfrost)"
elif [ "$GPU_REQUIRED" = 1 ]; then
  echo "ERROR: kbase GPU userspace missing at $KBASE_GPU" >&2
  exit 1
else
  echo "WARNING: kbase GPU userspace absent at $KBASE_GPU; image will use software GL" >&2
fi
# PERF15: native on-demand monitor, no service or boot dependency.
install -Dm0755 /nuxel/apps/nuxel-performance-center/nuxel-performance-center "$STAGE/usr/bin/nuxel-performance-center"
install -Dm0644 /nuxel/shell/config/org.nuxel.PerformanceCenter.desktop "$STAGE/usr/share/applications/org.nuxel.PerformanceCenter.desktop"
install -Dm0644 /nuxel/assets/app-icons/128/nuxel-performance-center-appicon.png "$STAGE/usr/share/icons/hicolor/128x128/apps/org.nuxel.PerformanceCenter.png"
# Desktop entries for the installed native applications.  pwa/nuxel-common/
# app-registry.json names these files, so a launcher entry can never point at a
# desktop file that the image does not ship.
install -d "$STAGE/usr/share/applications"
for _desk in org.mozilla.firefox org.videolan.VLC org.signal.Signal com.stremio.Stremio \
             org.gnome.FileRoller org.gnome.Loupe org.gnome.Papers org.gnome.SystemMonitor \
             nuxel-software; do
  install -m 0644 "/nuxel/shell/config/$_desk.desktop" "$STAGE/usr/share/applications/$_desk.desktop"
done
install -m 0755 "$B/nuxel-navdock"            "$STAGE/usr/lib/nuxel/nuxel-navdock"
install -m 0755 "$B/nuxel-osd"                "$STAGE/usr/lib/nuxel/nuxel-osd"
install -m 0755 "$B/nuxel-statusbar"          "$STAGE/usr/lib/nuxel/nuxel-statusbar"
install -m 0755 /nuxel/tools/performance/nuxel-smooth-sample.py "$STAGE/usr/lib/nuxel/nuxel-smooth-sample.py"
install -m 0755 "$B/nuxel-foreign-toplevel"   "$STAGE/usr/lib/nuxel/nuxel-foreign-toplevel"
install -m 0755 /nuxel/tools/s10plus/a45/nuxel-shell-chrome.sh "$STAGE/usr/lib/nuxel/nuxel-shell-chrome.sh"
install -m 0755 /nuxel/tools/s10plus/a45/nuxel-security-lock-rpc "$STAGE/usr/lib/nuxel/nuxel-security-lock-rpc"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-focus-app.sh "$STAGE/usr/lib/nuxel/nuxel-focus-app.sh"
# PWNAGE-40000 pre-play amplifier/DAPM warm-up.  It starts an inaudible 8 s
# stream, repairs the CS35L41 driver cache and waits for DAPM SPEAKER=On so the
# 366 ms boot/volume cue is not swallowed by a cold speaker path.  The raw I2C
# register writer (/usr/local/bin/nuxel-cs35.py) is device-only and deliberately
# absent from a fresh image; the helper degrades to the driver-cache path and
# logs that the raw patch was not applied.
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-audio-warmup "$STAGE/usr/lib/nuxel/nuxel-audio-warmup"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-cs35l41-apply.sh "$STAGE/usr/lib/nuxel/nuxel-cs35l41-apply.sh"
install -m 0644 /nuxel/assets/nuxel-silence-8s.wav "$STAGE/usr/share/nuxel/assets/nuxel-silence-8s.wav"
# PWNAGE-43000 standalone audio + ABOX reload + Wi-Fi/charger policy
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-audio-session.sh "$STAGE/usr/lib/nuxel/nuxel-audio-session.sh"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-abox-keepawake.sh "$STAGE/usr/lib/nuxel/nuxel-abox-keepawake.sh"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-abox-firmware-pending.py "$STAGE/usr/lib/nuxel/nuxel-abox-firmware-pending.py"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-abox-firmware-reload.sh "$STAGE/usr/lib/nuxel/nuxel-abox-firmware-reload.sh"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-abox-firmware-reload-boot.sh "$STAGE/usr/lib/nuxel/nuxel-abox-firmware-reload-boot.sh"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-audio-route.sh "$STAGE/usr/lib/nuxel/nuxel-audio-route.sh"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-mic-route.sh "$STAGE/usr/lib/nuxel/nuxel-mic-route.sh"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-wifi-up.sh "$STAGE/usr/lib/nuxel/nuxel-wifi-up.sh"
# v0.8.5: Flatpak app wrappers + sandbox Pulse relay.  Without these the image
# could boot but the launcher's registry pointed at wrappers that did not
# exist, and sandboxed apps could not reach the session Pulse socket.
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-flatpak-stremio "$STAGE/usr/lib/nuxel/nuxel-flatpak-stremio"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-flatpak-signal "$STAGE/usr/lib/nuxel/nuxel-flatpak-signal"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-flatpak-pulse-relay.py "$STAGE/usr/lib/nuxel/nuxel-flatpak-pulse-relay.py"
install -Dm0644 /nuxel/services/nuxel-s10/systemd/nuxel-flatpak-pulse-relay.service \
    "$STAGE/etc/systemd/system/nuxel-flatpak-pulse-relay.service"
ln -sf ../nuxel-flatpak-pulse-relay.service \
    "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-flatpak-pulse-relay.service"
# v0.8.5: the Wi-Fi hotspot owner (hostapd + dnsmasq + dedicated NAT) and the
# durable tethering/routing sysctls.  The hotspot is owner-controlled at
# runtime; the unit is installed but not enabled by default.
install -Dm0755 /nuxel/services/nuxel-network/nuxel-hotspot.py "$STAGE/usr/libexec/nuxel/nuxel-hotspot"
install -d "$STAGE/etc/nuxel/hotspot"
install -Dm0644 /nuxel/services/nuxel-network/nuxel-hotspot.service "$STAGE/etc/systemd/system/nuxel-hotspot.service"
install -Dm0644 /nuxel/configs/nuxel/sysctl/90-nuxel-tether.conf "$STAGE/etc/sysctl.d/90-nuxel-tether.conf"
# Durable interface ON/OFF intent shared by Settings, Quick Settings and the
# boot restore.  Bluetooth/NFC/GNSS default OFF; Wi-Fi keeps NetworkManager as
# its owner and is not re-enabled when the owner persisted it OFF.
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-interface-state "$STAGE/usr/lib/nuxel/nuxel-interface-state"
install -Dm0644 /nuxel/docs/interface-state.md "$STAGE/usr/share/doc/nuxel/interface-state.md"
ln -sfn /usr/lib/nuxel/nuxel-interface-state "$STAGE/usr/local/bin/nuxel-interface-state"
# PWNAGE-52000: the existing boot-mode guard classifies charger/LPM and
# publishes /run/nuxel-bootmode.{state,json}.  It never reboots by itself
# (allow_reboot=false); the one-shot fallback below consumes its state.
install -Dm0755 /nuxel/tools/s10plus/a33/nuxel-bootmode-guard.py "$STAGE/usr/libexec/nuxel/nuxel-bootmode-guard.py"
install -Dm0644 /nuxel/configs/nuxel/touch/nuxel-bootmode-guard.service "$STAGE/etc/systemd/system/nuxel-bootmode-guard.service"
install -Dm0644 /nuxel/configs/nuxel/bootmode/bootmode-guard.json "$STAGE/etc/nuxel/bootmode/bootmode-guard.json"
install -Dm0644 /nuxel/configs/nuxel/touch/bootmode-guard.json "$STAGE/etc/nuxel/touch/bootmode-guard.json"
ln -sf ../nuxel-bootmode-guard.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-bootmode-guard.service"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-charger-mode-recovery.sh "$STAGE/usr/lib/nuxel/nuxel-charger-mode-recovery.sh"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-device-permissions.sh "$STAGE/usr/lib/nuxel/nuxel-device-permissions.sh"
# The USB gadget has ONE owner (nuxel-usb-mode.sh) for every composition:
# charging / file_transfer / usb_network / usb_tethering.  There is no second
# network helper that edits the same configfs tree.
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-usb-mode.sh "$STAGE/usr/lib/nuxel/nuxel-usb-mode.sh"
# PWNAGE-USBNET: USB network data plane (NCM + ACM) and its link monitor.
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-usb-net-monitor.sh "$STAGE/usr/lib/nuxel/nuxel-usb-net-monitor.sh"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-mtp-server "$STAGE/usr/lib/nuxel/nuxel-mtp-server"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-vlc-fallback "$STAGE/usr/lib/nuxel/nuxel-vlc-fallback"
install -Dm0755 /nuxel/shell/nuxel-camera-native/nuxel_camera_native.py \
    "$STAGE/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_native.py"
# Mission 24A: shared capability model + preference/switch contract modules.
install -Dm0644 /nuxel/shell/nuxel-camera-native/nuxel_camera_caps.py \
    "$STAGE/usr/lib/nuxel/nuxel-camera-native/nuxel_camera_caps.py"
install -Dm0644 /nuxel/shell/nuxel-camera-portal/nuxel_camera_prefs.py \
    "$STAGE/usr/lib/nuxel/nuxel-camera-portal/nuxel_camera_prefs.py"
install -Dm0644 /nuxel/shell/nuxel-camera-portal/nuxel_camera_switch.py \
    "$STAGE/usr/lib/nuxel/nuxel-camera-portal/nuxel_camera_switch.py"
install -Dm0644 /nuxel/configs/nuxel/camera/capability-model.json \
    "$STAGE/usr/share/nuxel/camera/capability-model.json"
install -Dm0644 /nuxel/configs/nuxel/camera/capability-model.json \
    "$STAGE/etc/nuxel/camera/capability-model.json"
install -Dm0644 /nuxel/shell/nuxel-camera-native/org.nuxel.CameraNative.desktop \
    "$STAGE/usr/share/applications/org.nuxel.CameraNative.desktop"
install -Dm0644 /nuxel/assets/app-icons/128/nuxel-camera-appicon.png \
    "$STAGE/usr/share/icons/hicolor/128x128/apps/org.nuxel.CameraNative.png"
# Override the vendor desktop ID without replacing package-owned files.
install -Dm0644 /nuxel/shell/config/google-chrome.desktop "$STAGE/usr/local/share/applications/google-chrome.desktop"
install -Dm0644 /nuxel/shell/config/org.gnome.Calls.desktop "$STAGE/usr/share/applications/org.gnome.Calls.desktop"
# Disabled unless an exact, locally tested rev26 probe has been approved.
install -Dm0755 /nuxel/services/nuxel-s10/bin/nuxel-camera-runtime "$STAGE/usr/lib/nuxel/nuxel-camera-runtime"
for unit in nuxel-camera-runtime.service nuxel-camera-runtime.timer nuxel-camera-boot.service; do
  install -Dm0644 "/nuxel/services/nuxel-s10/systemd/$unit" "$STAGE/usr/lib/systemd/system/$unit"
done
install -Dm0755 /nuxel/shell/nuxel-camera-portal/nuxel-camera-startup \
    "$STAGE/usr/libexec/nuxel/nuxel-camera-startup"
install -Dm0644 /nuxel/shell/nuxel-camera-portal/systemd/nuxel-camera-provider.service \
    "$STAGE/usr/lib/systemd/system/nuxel-camera-provider.service"
install -Dm0755 /nuxel/shell/nuxel-camera-portal/nuxel_camera_provider.py \
    "$STAGE/usr/libexec/nuxel/nuxel_camera_provider.py"
install -Dm0644 /nuxel/configs/nuxel/camera/runtime-approved.json \
    "$STAGE/etc/nuxel/camera/runtime-approved.json"
install -Dm0644 /nuxel/configs/nuxel/privacy/camera.json \
    "$STAGE/etc/nuxel/privacy/camera.json"
install -Dm0755 /nuxel/shell/nuxel-camera-portal/nuxel_camera_portal_impl.py \
    "$STAGE/usr/libexec/nuxel/nuxel-camera-portal-impl"
install -Dm0644 /nuxel/shell/nuxel-camera-portal/xdg-desktop-portal/nuxel-camera.portal \
    "$STAGE/usr/share/xdg-desktop-portal/portals/nuxel-camera.portal"
install -Dm0644 /nuxel/shell/nuxel-camera-portal/dbus/org.freedesktop.impl.portal.desktop.nuxel-camera.service \
    "$STAGE/usr/share/dbus-1/services/org.freedesktop.impl.portal.desktop.nuxel-camera.service"
install -Dm0644 /nuxel/shell/nuxel-camera-portal/systemd/nuxel-camera-portal-impl.service \
    "$STAGE/etc/systemd/user/nuxel-camera-portal-impl.service"
install -Dm0644 /nuxel/shell/nuxel-camera-portal/polkit/50-nuxel-camera-provider.rules \
    "$STAGE/etc/polkit-1/rules.d/50-nuxel-camera-provider.rules"
install -Dm0644 /nuxel/shell/nuxel-camera-portal/polkit/50-nuxel-camera-switch.rules \
    "$STAGE/etc/polkit-1/rules.d/50-nuxel-camera-switch.rules"
install -Dm0755 /nuxel/shell/nuxel-camera-portal/nuxel-camera-set-role \
    "$STAGE/usr/lib/nuxel/nuxel-camera-set-role"
install -Dm0755 /nuxel/shell/nuxel-camera-portal/nuxel-camera-switch-role \
    "$STAGE/usr/lib/nuxel/nuxel-camera-switch-role"
install -Dm0644 /nuxel/shell/nuxel-camera-portal/systemd/nuxel-camera-switch@.service \
    "$STAGE/usr/lib/systemd/system/nuxel-camera-switch@.service"
for _prof in /nuxel/shell/nuxel-camera-portal/calibration/*.json; do
  install -Dm0600 "$_prof" "$STAGE/etc/nuxel/camera/calibration/$(basename "$_prof")"
done
install -d -m 0755 "$STAGE/etc/systemd/system/multi-user.target.wants"
ln -sfn /usr/lib/systemd/system/nuxel-camera-provider.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-camera-provider.service"
install -m 0755 /nuxel/services/nuxel-software/nuxel-software "$STAGE/usr/lib/nuxel/nuxel-software"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-gps-status "$STAGE/usr/local/bin/nuxel-gps-status"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-audio-status "$STAGE/usr/local/bin/nuxel-audio-status"
for _w in firefox vlc signal stremio; do
  install -m 0755 "/nuxel/services/nuxel-s10/bin/nuxel-flatpak-$_w" "$STAGE/usr/lib/nuxel/nuxel-flatpak-$_w"
done
install -Dm0644 /nuxel/configs/nuxel/browser/firefox.json \
    "$STAGE/etc/nuxel/browser/firefox.json"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-audio-session.service "$STAGE/etc/systemd/system/nuxel-audio-session.service"
install -d -m 0755 "$STAGE/etc/systemd/system/nuxel-audio-session.service.d"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-audio-session.service.d/10-stop-bound.conf "$STAGE/etc/systemd/system/nuxel-audio-session.service.d/10-stop-bound.conf"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-audio-stop.sh "$STAGE/usr/lib/nuxel/nuxel-audio-stop.sh"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-abox-keepawake.service "$STAGE/etc/systemd/system/nuxel-abox-keepawake.service"
# Mirror the existing handset enablement; do not restore the radiod ordering edge.
ln -sf ../nuxel-abox-keepawake.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-abox-keepawake.service"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-abox-firmware-reload.service "$STAGE/etc/systemd/system/nuxel-abox-firmware-reload.service"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-audio-route.service "$STAGE/etc/systemd/system/nuxel-audio-route.service"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-audio-route-retry.service "$STAGE/etc/systemd/system/nuxel-audio-route-retry.service"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-audio-route.timer "$STAGE/etc/systemd/system/nuxel-audio-route.timer"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-mic-route.service "$STAGE/etc/systemd/system/nuxel-mic-route.service"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-mic-route.path "$STAGE/etc/systemd/system/nuxel-mic-route.path"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-wifi.service "$STAGE/etc/systemd/system/nuxel-wifi.service"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-bluetooth-up "$STAGE/usr/lib/nuxel/nuxel-bluetooth-up"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-bcm4375-patchram.py "$STAGE/usr/lib/nuxel/nuxel-bcm4375-patchram.py"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-bluetooth.service "$STAGE/etc/systemd/system/nuxel-bluetooth.service"
# BlueZ 5.87 reads ONE /etc/bluetooth/main.conf and does not load drop-ins
# from main.conf.d/ (its only config path is "%*s/main.conf").  Apply the
# reviewable Nuxel policy (configs/nuxel/bluetooth/main.conf.d/60-nuxel.conf:
# AutoEnable=false, ControllerMode=dual, Privacy=device, ...) into the real
# main.conf so it is effective.  Idempotent; unrelated keys are kept.
test -f "$STAGE/etc/bluetooth/main.conf"
python3 /nuxel/tools/s10plus/nuxel-bluez-mainconf.py \
    "$STAGE/etc/bluetooth/main.conf" \
    /nuxel/configs/nuxel/bluetooth/main.conf.d/60-nuxel.conf
python3 /nuxel/tools/s10plus/nuxel-bluez-mainconf.py --check \
    "$STAGE/etc/bluetooth/main.conf" \
    /nuxel/configs/nuxel/bluetooth/main.conf.d/60-nuxel.conf
install -d "$STAGE/etc/nuxel/bluetooth/main.conf.d"
install -m 0644 /nuxel/configs/nuxel/bluetooth/bluetooth.json "$STAGE/etc/nuxel/bluetooth/bluetooth.json"
install -m 0644 /nuxel/configs/nuxel/bluetooth/main.conf.d/60-nuxel.conf "$STAGE/etc/nuxel/bluetooth/main.conf.d/60-nuxel.conf"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-interface-state.service "$STAGE/etc/systemd/system/nuxel-interface-state.service"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-charger-mode-recovery.service "$STAGE/etc/systemd/system/nuxel-charger-mode-recovery.service"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-device-permissions.service "$STAGE/etc/systemd/system/nuxel-device-permissions.service"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-mtp.service "$STAGE/etc/systemd/system/nuxel-mtp.service"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-usb-mode-monitor.service "$STAGE/etc/systemd/system/nuxel-usb-mode-monitor.service"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-usb-net-restore.service "$STAGE/etc/systemd/system/nuxel-usb-net-restore.service"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-usb-net-monitor.service "$STAGE/etc/systemd/system/nuxel-usb-net-monitor.service"
ln -sf ../nuxel-usb-net-monitor.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-usb-net-monitor.service"
ln -sf ../nuxel-usb-net-restore.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-usb-net-restore.service"

install -d -m 0755 "$STAGE/etc/systemd/system/nuxel-wl-fb.service.d"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-wl-fb.service.d/15-idle-fps.conf "$STAGE/etc/systemd/system/nuxel-wl-fb.service.d/15-idle-fps.conf"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-wl-fb.service.d/25-reboot-hold.conf "$STAGE/etc/systemd/system/nuxel-wl-fb.service.d/25-reboot-hold.conf"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-wl-fb-hold.sh "$STAGE/usr/lib/nuxel/nuxel-wl-fb-hold.sh"
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-wayland-stop.sh "$STAGE/usr/lib/nuxel/nuxel-wayland-stop.sh"
# PWNAGE-42000: GeoClue2 queues Manager.GetClient until an agent is registered
# for the calling UID.  The agent must run in its own process (the bridge's
# single-threaded D-Bus loop deadlocks on the callback), as the same UID.
install -d "$STAGE/etc/systemd/system/geoclue.service.d"
install -m 0644 /nuxel/services/nuxel-s10/systemd/geoclue.service.d/10-nuxel-network.conf \
    "$STAGE/etc/systemd/system/geoclue.service.d/10-nuxel-network.conf"
# PWNAGE-91000: keep avahi off the network-online critical path while preserving
# interface ordering and bounded failure recovery.
install -d "$STAGE/etc/systemd/system/avahi-daemon.service.d"
install -m 0644 /nuxel/services/nuxel-s10/systemd/avahi-daemon.service.d/10-nuxel-boot-order.conf \
    "$STAGE/etc/systemd/system/avahi-daemon.service.d/10-nuxel-boot-order.conf"
install -d "$STAGE/etc/systemd/system/zerotier-one.service.d"
install -Dm0755 /nuxel/services/nuxel-remote-access/bin/nuxel-wait-zerotier \
    "$STAGE/usr/libexec/nuxel/nuxel-wait-zerotier"
install -Dm0644 /nuxel/services/nuxel-remote-access/systemd/sshd.service.d/30-nuxel-zerotier.conf \
    "$STAGE/etc/systemd/system/sshd.service.d/30-nuxel-zerotier.conf"
# Only the native CP and fingerprint consumers pull in the shared EFS gate.
install -Dm0755 /nuxel/tools/fingerprint/runtime/nuxel-efs-readonly \
    "$STAGE/usr/libexec/nuxel/nuxel-efs-readonly"
install -Dm0644 /nuxel/tools/fingerprint/runtime/nuxel-efs-readonly.service \
    "$STAGE/etc/systemd/system/nuxel-efs-readonly.service"
install -Dm0644 /nuxel/tools/fingerprint/runtime/20-efs-ordering.conf \
    "$STAGE/etc/systemd/system/nuxel-fp-ree-runtime.service.d/20-efs-ordering.conf"
install -m 0644 /nuxel/services/nuxel-s10/systemd/zerotier-one.service.d/10-nuxel-tun.conf \
    "$STAGE/etc/systemd/system/zerotier-one.service.d/10-nuxel-tun.conf"
install -m 0644 /nuxel/services/nuxel-bridge/systemd/nuxel-geoclue-agent.service \
    "$STAGE/etc/systemd/system/nuxel-geoclue-agent.service"
install -d "$STAGE/etc/systemd/system/nuxel-abox-firmware-reload.service.d" \
           "$STAGE/etc/systemd/system/nuxel-wl-fb.service.d"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-abox-firmware-reload.service.d/10-boot-priority.conf \
    "$STAGE/etc/systemd/system/nuxel-abox-firmware-reload.service.d/10-boot-priority.conf"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-wl-fb.service.d/10-display-priority.conf \
    "$STAGE/etc/systemd/system/nuxel-wl-fb.service.d/10-display-priority.conf"
for _svc in nuxel-bridge nuxel-button-manager nuxel-http-bridge nuxel-touch-arm nuxel-web nuxel-wl-fb; do
  install -d "$STAGE/etc/systemd/system/$_svc.service.d"
  install -m 0644 "/nuxel/services/nuxel-s10/systemd/fast-stop/$_svc.service.d.conf" \
      "$STAGE/etc/systemd/system/$_svc.service.d/20-fast-stop.conf"
done
# PWNAGE-89000: soundd owns the audio-session pull-in; audio-route is a
# Wayland-session background task; microphone capture is event-driven by
# nuxel-mic-route.path after the applied-route receipt.  None of these belong
# in multi-user.target.wants.
install -d "$STAGE/etc/systemd/system/nuxel-wayland.service.wants" \
           "$STAGE/etc/systemd/system/paths.target.wants" \
           "$STAGE/etc/systemd/system/timers.target.wants"
ln -sf ../nuxel-audio-route.service "$STAGE/etc/systemd/system/nuxel-wayland.service.wants/nuxel-audio-route.service"
ln -sf ../nuxel-mic-route.path "$STAGE/etc/systemd/system/paths.target.wants/nuxel-mic-route.path"
ln -sf ../nuxel-audio-route.timer "$STAGE/etc/systemd/system/timers.target.wants/nuxel-audio-route.timer"
ln -sf ../nuxel-wifi.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-wifi.service"
ln -sf ../nuxel-interface-state.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-interface-state.service"
# Bluetooth is OFF on a fresh boot.  Remove the package/older-image autostart
# links so the radio is not powered before nuxel-interface-state restores the
# owner's persisted choice.  The D-Bus alias remains, so an explicit ON can
# still start BlueZ.
rm -f "$STAGE/etc/systemd/system/bluetooth.target.wants/bluetooth.service" \
      "$STAGE/etc/systemd/system/bluetooth.target.wants/nuxel-bluetooth.service" \
      "$STAGE/etc/systemd/system/multi-user.target.wants/bluetooth.service" \
      "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-bluetooth.service" \
      "$STAGE/etc/systemd/system/dbus-org.bluez.service"
ln -sf ../nuxel-charger-mode-recovery.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-charger-mode-recovery.service"
ln -sf ../nuxel-device-permissions.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-device-permissions.service"
ln -sf ../nuxel-usb-mode-monitor.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-usb-mode-monitor.service"
ln -sf ../nuxel-geoclue-agent.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-geoclue-agent.service"
# PWNAGE-36000: S10+ audio/geoclue runtime configuration.
#   * static PipeWire ALSA sink on RDMA1 (hw:0,1, 44.1 kHz): the image has no
#     udev daemon, so WirePlumber's api.alsa.enum.udev monitor cannot enumerate
#     beyond-madera and would fall back to Dummy Output;
#   * WirePlumber video-capture disabled: the Samsung MFC V4L2 open blocks in
#     request_firmware/mfc_load_firmware and wedges the audio session manager;
#   * /etc/asound.conf points ALSA direct consumers at RDMA1 as well;
#   * geoclue runs WiFi/IP sources, with modem-GPS explicitly disabled (there is
#     no modem-GPS source on this device and leaving it enabled makes geoclue
#     treat it as the exclusive provider);
#   * the udev rules are a fallback; nuxel-session.sh also re-applies /dev/snd
#     group/mode every boot because this image does not run udev.
# PWNAGE-52000: bwrap 0.12's --ro-bind-fd/--bind-fd path resolution fails on
# the Samsung 4.14 kernel (it closes the source fd before resolving it, seen as
# "Can't find source path /proc/self/fd/N").  Flatpak 1.16 uses those options for
# every /usr and /app bind.  Install a transparent shim that rewrites them to
# the fd's real path; the real binary stays alongside it.
install -d "$STAGE/usr/libexec"
if [ -x "$STAGE/usr/bin/bwrap" ]; then
    install -m 0755 "$STAGE/usr/bin/bwrap" "$STAGE/usr/libexec/bwrap.real"
    install -m 0755 /nuxel/tools/s10plus/nuxel-bwrap-compat.py "$STAGE/usr/bin/bwrap"
fi
install -d "$STAGE/etc/pipewire/pipewire.conf.d" \
           "$STAGE/etc/wireplumber/wireplumber.conf.d" \
           "$STAGE/etc/dbus-1/system.d" \
           "$STAGE/etc/geoclue"
install -m 0644 /nuxel/configs/s10plus/pipewire/50-nuxel-s10-alsa.conf \
    "$STAGE/etc/pipewire/pipewire.conf.d/50-nuxel-s10-alsa.conf"
# PWNAGE-52000: static capture source for the built-in mics (WDMA1) plus the
# vendor-derived UAIF0 -> NSRC0 -> SIFM0/WDMA1 route.  Without this the privacy
# provider correctly reports UNSUPPORTED_NO_CAPTURE_SOURCE.
install -m 0644 /nuxel/configs/s10plus/pipewire/51-nuxel-s10-mic.conf \
    "$STAGE/etc/pipewire/pipewire.conf.d/51-nuxel-s10-mic.conf"
install -m 0644 /nuxel/configs/s10plus/wireplumber/99-nuxel-no-v4l2.conf \
    "$STAGE/etc/wireplumber/wireplumber.conf.d/99-nuxel-no-v4l2.conf"
install -m 0644 /nuxel/configs/s10plus/alsa/asound.conf "$STAGE/etc/asound.conf"
install -m 0644 /nuxel/configs/s10plus/geoclue/geoclue.conf "$STAGE/etc/geoclue/geoclue.conf"
install -m 0644 /nuxel/configs/nuxel/gnss/99-geoclue-nuxel.conf \
    "$STAGE/etc/dbus-1/system.d/99-geoclue-nuxel.conf"
install -m 0644 /nuxel/configs/s10plus/udev/90-nuxel-audio.rules \
    "$STAGE/etc/udev/rules.d/90-nuxel-audio.rules"
install -m 0644 /nuxel/configs/s10plus/udev/90-nuxel-bluetooth.rules \
    "$STAGE/etc/udev/rules.d/90-nuxel-bluetooth.rules"
install -m 0755 /nuxel/tools/s10plus/a29/nuxel-wait-wayland          "$STAGE/usr/lib/nuxel/nuxel-wait-wayland"
install -m 0755 /nuxel/tools/s10plus/a29/nuxel-launcher-ready-wait.sh "$STAGE/usr/lib/nuxel/nuxel-launcher-ready-wait"
install -m 0644 /nuxel/tools/s10plus/a29/phoc-phone.ini              "$STAGE/etc/nuxel/phoc-phone.ini"
# --- canonical service graph (briq-04b) --------------------------------------
# The units are installed from services/**, the ONE canonical repository source,
# NOT from the A29/A31/A32 tool directories they were measured in.  Provenance is
# checked by tools/s10plus/a33/verify-service-graph.py (it fails if a canonical
# unit loses an Environment=/ExecStart= line the shipped revision carried).
# Explicit, one line per unit: the boot graph must be readable and verifiable
# from this script (verify-service-graph.py proves install AND enablement textually).
install -m 0644 /nuxel/services/nuxel-session/systemd/seatd.service                "$STAGE/etc/systemd/system/seatd.service"
install -m 0644 /nuxel/services/nuxel-session/systemd/nuxel-touch-arm.service      "$STAGE/etc/systemd/system/nuxel-touch-arm.service"
install -m 0644 /nuxel/services/nuxel-session/systemd/nuxel-wayland.service        "$STAGE/etc/systemd/system/nuxel-wayland.service"
install -m 0644 /nuxel/services/nuxel-session/systemd/nuxel-wl-fb.service          "$STAGE/etc/systemd/system/nuxel-wl-fb.service"
install -m 0644 /nuxel/services/nuxel-present/systemd/nuxel-present.service         "$STAGE/etc/systemd/system/nuxel-present.service"
install -m 0644 /nuxel/services/nuxel-present/systemd/nuxel-present-fallback.service "$STAGE/etc/systemd/system/nuxel-present-fallback.service"
install -m 0755 /nuxel/services/nuxel-present/bin/nuxel-present-select.sh             "$STAGE/usr/lib/nuxel/nuxel-present-select.sh"
install -d -m 0755 "$STAGE/etc/systemd/system/nuxel-wayland.service.d"
install -m 0644 /nuxel/services/nuxel-session/systemd/nuxel-wayland.service.d/50-kbase-egl.conf \
    "$STAGE/etc/systemd/system/nuxel-wayland.service.d/50-kbase-egl.conf"
# PERF18: fail-closed runtime EGL symlink guardian.  Repairs a drifted glvnd
# link (mesa-libEGL reinstall resets it to the stock llvmpipe backup) before any
# unvested EGL consumer can silently pick software rendering.  Ordered before the
# Wayland session; the script never invents a GPU path and fails closed on a
# corrupt/unpinned kbase library.
install -m 0755 /nuxel/services/nuxel-s10/bin/nuxel-egl-guard.sh \
    "$STAGE/usr/lib/nuxel/nuxel-egl-guard.sh"
install -m 0755 /nuxel/tools/s10plus/a67/stage-gpu-egl-flatpak.sh \
    "$STAGE/usr/lib/nuxel/stage-gpu-egl-flatpak.sh"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-egl-guard.service \
    "$STAGE/etc/systemd/system/nuxel-egl-guard.service"
ln -sf ../nuxel-egl-guard.service \
    "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-egl-guard.service"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-wayland.service.d/30-fast-stop.conf \
    "$STAGE/etc/systemd/system/nuxel-wayland.service.d/30-fast-stop.conf"
install -m 0644 /nuxel/services/nuxel-s10/systemd/nuxel-wayland.service.d/40-bounded-stop.conf \
    "$STAGE/etc/systemd/system/nuxel-wayland.service.d/40-bounded-stop.conf"
install -m 0644 /nuxel/services/nuxel-session/systemd/nuxel-fallback.service       "$STAGE/etc/systemd/system/nuxel-fallback.service"
install -m 0644 /nuxel/services/nuxel-session/systemd/nuxel-button-manager.service "$STAGE/etc/systemd/system/nuxel-button-manager.service"
install -m 0644 /nuxel/services/nuxel-animation/systemd/nuxel-animation.service \
    "$STAGE/etc/systemd/system/nuxel-animation.service"
install -m 0755 /nuxel/services/nuxel-animation/bin/nuxel-animation-claim \
    "$STAGE/usr/lib/nuxel/nuxel-animation-claim"
# --- live console (briq-04b): INSTALLED, DELIBERATELY NOT ENABLED -------------
# build-a25-initramfs.sh packages a24-nuxel-console.c. That owner starts
# before systemd and does not take the A33 flock. Reserve the port explicitly,
# including on systems where the optional rootfs binary is installed later.
touch "$STAGE/etc/nuxel/initramfs-console"
install -m 0644 /nuxel/services/nuxel-console/systemd/nuxel-console.service \
    "$STAGE/etc/systemd/system/nuxel-console.service"
install -m 0755 /nuxel/services/nuxel-console/bin/nuxel-console-free \
    "$STAGE/usr/lib/nuxel/nuxel-console-free"
# NOT ENABLED ON PURPOSE - see above. No `ln -sf ../nuxel-console.service`.
# PERF-07: do not schedule the old framebuffer animation on launcher images.
# Its negative bridge condition always skips there, but its Conflicts= can
# still participate in the transaction. Preserve legacy non-launcher
# enablement and the unit's existing hardware/ownership guards.
if [ "${NUXEL_ENABLE_LAUNCHER:-1}" != "1" ]; then
  ln -sf ../nuxel-animation.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-animation.service"
fi
# The A27 fbdev UI unit must never be a second /dev/fb0 owner on this image:
# /init re-enables it every boot and the initramfs postboot supervisor restarts
# it every 30 s (measured: it took the panel back 9 s after `systemctl stop`).
# The condition makes those starts no-ops while the launcher bridge is installed;
# nuxel-fallback.service still runs /usr/bin/nuxel-ui as the fallback path.
install -Dm0644 /nuxel/tools/s10plus/a29/nuxel-ui-launcher-primary.conf \
    "$STAGE/etc/systemd/system/nuxel-ui.service.d/10-launcher-primary.conf"
# The touchscreen arm is safe to enable on its own (it changes no pixels).
ln -sf ../nuxel-touch-arm.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-touch-arm.service"
# The launcher path is the default screen.  NUXEL_ENABLE_LAUNCHER=0 builds the
# old A27-framebuffer-UI-only image instead.  Verified live on the handset this
# cycle (A29b): NUXEL_HOME_READY for /pwa/nuxel-home/index.html, bridge
# FRAMES_OK ... panel=1440x3040, 217 TOUCH_POINTs delivered from the panel to a
# userspace reader - see UTM-LAUNCHER-PORT/A29-PORT-RECORD.md §6-§8.
if [ "${NUXEL_ENABLE_LAUNCHER:-1}" = "1" ]; then
  # seatd is the backend session provider the libinput backend needs (A31).
  # One explicit symlink per unit (verify-service-graph.py reads these lines).
  ln -sf ../seatd.service                "$STAGE/etc/systemd/system/multi-user.target.wants/seatd.service"
  ln -sf ../nuxel-orientationd.service   "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-orientationd.service"
  # Shared BCM47752 MCU sensor lifecycle (native SSP bridge supervisor): the
  # accelerometer/gyroscope stream must come up at boot and own the rail
  # reference so a GPS power-off cannot cut the shared MCU.
  ln -sf ../nuxel-ssp-bridge.service     "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-ssp-bridge.service"
  ln -sf ../nuxel-wayland.service        "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-wayland.service"
  # PERF18C: zero-copy is the default; the CPU bridge is installed but only as
  # an explicitly-selected recovery fallback (never auto-enabled).
  ln -sf ../nuxel-present.service       "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-present.service"
  ln -sf ../nuxel-fallback.service       "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-fallback.service"
  ln -sf ../nuxel-button-manager.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-button-manager.service"
fi

# A28: the launcher's port record (nuxel-ui.service Documentation= points here)
install -Dm0644 /nuxel/docs/s10plus-autonomous-boot-repair/UTM-LAUNCHER-PORT/README.md \
    "$STAGE/usr/share/doc/nuxel/UTM-LAUNCHER-PORT.md"
# --- bridge / portal / notifications: code, shims, units, policies ----------
for service in nuxel-bridge nuxel-portal nuxel-notifications; do
  [[ -d "/nuxel/services/$service/src" ]] || { echo "ERROR: services/$service/src missing" >&2; exit 1; }
  install -d "$STAGE/usr/lib/nuxel/$service"
  cp -a "/nuxel/services/$service/src/." "$STAGE/usr/lib/nuxel/$service/"
  for shim in "/nuxel/services/$service/bin/"*; do
    [ -f "$shim" ] || continue
    install -m 0755 "$shim" "$STAGE/usr/bin/$(basename "$shim")"
  done
done
# PenGuru CPU runtime, service and public download trust. No model weights or
# private keys are included. The static services remain OFF until owner opt-in.
# CI compiles both CPU workers once on native ARM64. Local builds remain standalone.
if [[ "${NUXEL_USE_RUNTIME:-0}" == 1 ]]; then
    tar -xzf /runtime.tar.gz -C /tmp
    (cd /tmp && sha256sum --strict -c speech.sha256)
    (cd /tmp/penguru-runtime && sha256sum --strict -c SHA256SUMS)
    test -x /tmp/speech/whisper-cli
    test -x /tmp/penguru-runtime/penguru-llama-worker
    install -d "$STAGE/opt/nuxel-speech"
    cp -a /tmp/speech/. "$STAGE/opt/nuxel-speech/"
else
    bash /nuxel/services/nuxel-penguru/tools/build-speech.sh "$STAGE/opt/nuxel-speech" /tmp/penguru-whisper-source
    bash /nuxel/services/nuxel-penguru/tools/build-runtime.sh /tmp/penguru-runtime /tmp/penguru-llama-source
fi
install -d "$STAGE/opt/nuxel-llama" "$STAGE/opt/nuxel-penguru" \
    "$STAGE/etc/nuxel/penguru" "$STAGE/usr/share/nuxel-penguru/manifests"
cp -a /tmp/penguru-runtime/*.so* "$STAGE/opt/nuxel-llama/"
cp -a /nuxel/services/nuxel-penguru/. "$STAGE/opt/nuxel-penguru/"
find "$STAGE/opt/nuxel-penguru" -name '__pycache__' -type d -prune -exec rm -rf {} +
install -m 0755 /tmp/penguru-runtime/penguru-llama-worker \
    "$STAGE/opt/nuxel-penguru/runtime/llama_cpp/penguru-llama-worker"
install -m 0644 /nuxel/services/nuxel-penguru/systemd/*.service "$STAGE/etc/systemd/system/"
install -m 0644 /nuxel/services/nuxel-penguru/manifests/*.json "$STAGE/usr/share/nuxel-penguru/manifests/"
install -m 0644 /nuxel/services/nuxel-penguru/keys/owner-release-public.pem \
    "$STAGE/etc/nuxel/penguru/manifest-pubkey.pem"
chroot "$STAGE" useradd --system --user-group --no-create-home \
    --home-dir /var/lib/nuxel-penguru --shell /usr/sbin/nologin nuxel-penguru
install -d "$STAGE/var/lib/nuxel-penguru"
chroot "$STAGE" chown nuxel-penguru:nuxel-penguru /var/lib/nuxel-penguru
chmod 0700 "$STAGE/var/lib/nuxel-penguru"
install -Dm0644 /nuxel/assets/nuxel-penguru-squad.png "$STAGE/usr/share/nuxel/assets/nuxel-penguru-squad.png"

# Firewall package imported by nuxel-bridge/src/firewall_provider.py.  The
# bridge computes its search root as <bridge-dir>/../../nuxel-firewall, i.e.
# /usr/lib/nuxel/nuxel-firewall, so the package must land there exactly.
install -d "$STAGE/usr/lib/nuxel/nuxel-firewall"
cp -a /nuxel/services/nuxel-firewall/nuxel_firewall/.     "$STAGE/usr/lib/nuxel/nuxel-firewall/nuxel_firewall/"
# Never ship developer bytecode caches in the phone image.
find "$STAGE/usr/lib/nuxel/nuxel-firewall" -name '__pycache__' -type d -prune -exec rm -rf {} +
install -m 0755 /nuxel/services/nuxel-firewall/bin/nuxel-firewall \
    "$STAGE/usr/bin/nuxel-firewall"
install -d "$STAGE/etc/nuxel/firewall"
install -m 0644 /nuxel/configs/nuxel/firewall/policy.json \
    "$STAGE/etc/nuxel/firewall/policy.json"
install -m 0644 /nuxel/configs/nuxel/firewall/policy.schema.json \
    "$STAGE/etc/nuxel/firewall/policy.schema.json"
# GNSS source policy: the unprivileged bridge owns the persisted policy; the
# root-owned helper reconciles ONLY the GeoClue [ip]/[wifi] enable switches.
# The path unit applies runtime changes; the geoclue.service.d drop-in orders
# the boot reconciliation before the provider starts.
install -m 0755 /nuxel/services/nuxel-bridge/bin/nuxel-geoclue-source-config \
    "$STAGE/usr/lib/nuxel/nuxel-bridge/nuxel-geoclue-source-config"
install -m 0644 /nuxel/services/nuxel-bridge/systemd/nuxel-geoclue-source-config.service \
    "$STAGE/etc/systemd/system/nuxel-geoclue-source-config.service"
install -m 0644 /nuxel/services/nuxel-bridge/systemd/nuxel-geoclue-source-config.path \
    "$STAGE/etc/systemd/system/nuxel-geoclue-source-config.path"
install -m 0644 /nuxel/services/nuxel-s10/systemd/geoclue.service.d/20-nuxel-source-policy.conf \
    "$STAGE/etc/systemd/system/geoclue.service.d/20-nuxel-source-policy.conf"
ln -sf ../nuxel-geoclue-source-config.service \
    "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-geoclue-source-config.service"
ln -sf ../nuxel-geoclue-source-config.path \
    "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-geoclue-source-config.path"
# Units installed explicitly (not by glob) so the canonical set is greppable and
# verify-service-graph.py can prove install + enablement from the script text.
install -m 0644 /nuxel/services/nuxel-bridge/systemd/nuxel-bridge.service             "$STAGE/etc/systemd/system/nuxel-bridge.service"
install -m 0644 /nuxel/services/nuxel-bridge/systemd/nuxel-http-bridge.service        "$STAGE/etc/systemd/system/nuxel-http-bridge.service"
# PWNAGE-47000/92000 GUI remote access: separate provider, on-demand services,
# trusted-WLAN bindings on RDP 13389 / VNC 15900.  Nothing starts at boot.
install -d "$STAGE/usr/local/libexec/nuxel" "$STAGE/etc/nuxel/remote-desktop/vnc" \
         "$STAGE/etc/nuxel/remote-desktop/xrdp" "$STAGE/var/lib/nuxel/remote-desktop" \
         "$STAGE/usr/share/nuxel/remote-desktop"
install -m 0755 /nuxel/services/nuxel-remote-desktop/bin/nuxel-remote-desktop-ctl \
    "$STAGE/usr/local/libexec/nuxel/nuxel-remote-desktop-ctl"
install -m 0644 /nuxel/services/nuxel-remote-desktop/config/wayvnc.conf.example \
    "$STAGE/etc/nuxel/remote-desktop/vnc/wayvnc.conf.example"
install -m 0644 /nuxel/services/nuxel-remote-desktop/config/wayvnc.pam \
    "$STAGE/etc/pam.d/wayvnc"
install -m 0644 /nuxel/services/nuxel-remote-desktop/systemd/nuxel-remote-vnc.service \
    "$STAGE/etc/systemd/system/nuxel-remote-vnc.service"
# wayvnc prefers Phoc's ext-image/copy-with-damage protocols, but the S10+
# headless Phoc output can hand those paths an unfilled frame.  Ship the small
# ABI interposer built from this checkout so both direct VNC and XRDP's
# loopback mirror use stable plain zwlr-screencopy v1.  This must be built in
# the arm64 rootfs builder; a host-built dylib/ELF would not be runnable on the
# phone and was the reason a source-only fix did not reach the live service.
gcc -shared -fPIC -O2 -Wall -Wextra -Werror \
    /nuxel/tools/s10plus/a67/wayvnc-force-wlr-screencopy.c \
    -o "$STAGE/usr/lib/nuxel/libnuxel-wayvnc-wlr-screencopy.so" \
    $(pkg-config --cflags --libs wayland-client) -ldl
chmod 0755 "$STAGE/usr/lib/nuxel/libnuxel-wayvnc-wlr-screencopy.so"
# XRDP is a SEPARATE X11 session run as the canonical local owner account
# `nuxel` (uid 1000).  The retired `nuxel-remote` account is intentionally not
# created: PAM and the session launcher both refuse any other identity.
# The Android 4.14 paranoid-network policy requires gid 3003 for AF_INET.
# Create the group name here; the nuxel account is created later (the earlier
# usermod ran before useradd and aborted the v0.8.1 release).  Membership is
# written directly to the staged /etc/group below, after useradd.
chroot "$STAGE" /usr/sbin/groupadd -f -g 3003 inet
install -d "$STAGE/home/nuxel/.config/openbox" "$STAGE/home/nuxel/.mozilla/firefox/xrdp"
chown -R 1000:1000 "$STAGE/home/nuxel/.config/openbox" "$STAGE/home/nuxel/.mozilla/firefox/xrdp"
install -m 0644 /nuxel/services/nuxel-remote-desktop/config/xrdp.ini \
    "$STAGE/etc/xrdp/xrdp.ini"
install -m 0644 /nuxel/services/nuxel-remote-desktop/config/sesman.ini \
    "$STAGE/etc/xrdp/sesman.ini"
# RDP is restricted to the local nuxel account (uid 1000). The legacy
# nuxel-remote account must not authenticate over RDP.
install -m 0644 /nuxel/services/nuxel-remote-desktop/config/xrdp-sesman.pam \
    "$STAGE/etc/pam.d/xrdp-sesman"
install -m 0644 /nuxel/services/nuxel-remote-desktop/config/xorg.conf \
    "$STAGE/etc/xrdp/xorg-nuxel.conf"
install -m 0755 /nuxel/services/nuxel-remote-desktop/bin/nuxel-xrdp-session \
    "$STAGE/usr/local/bin/nuxel-xrdp-session"
install -m 0644 /nuxel/services/nuxel-remote-desktop/config/launcher.html \
    "$STAGE/usr/share/nuxel/remote-desktop/launcher.html"
# Generate per-image TLS material for xrdp.  Never ship a shared key.
openssl req -x509 -newkey rsa:2048 -nodes -days 825 -subj '/CN=nuxel-remote-desktop' \
    -addext 'subjectAltName=DNS:nuxel,DNS:localhost,IP:127.0.0.1' \
    -keyout "$STAGE/etc/xrdp/nuxel-key.pem" -out "$STAGE/etc/xrdp/nuxel-cert.pem" >/dev/null 2>&1
chmod 0640 "$STAGE/etc/xrdp/nuxel-key.pem" "$STAGE/etc/xrdp/nuxel-cert.pem"
chgrp xrdp "$STAGE/etc/xrdp/nuxel-key.pem" "$STAGE/etc/xrdp/nuxel-cert.pem" 2>/dev/null || true
# Per-image VNC material.  The controller regenerates only if these are absent;
# authentication is mandatory, so a failure here fails the image build.
install -d -m 0700 "$STAGE/etc/nuxel/remote-desktop/vnc"
openssl req -x509 -newkey rsa:2048 -nodes -days 825 -subj '/CN=nuxel-vnc' \
    -addext 'subjectAltName=DNS:nuxel,DNS:localhost,IP:127.0.0.1' \
    -keyout "$STAGE/etc/nuxel/remote-desktop/vnc/tls_key.pem" \
    -out "$STAGE/etc/nuxel/remote-desktop/vnc/tls_cert.pem" >/dev/null 2>&1
ssh-keygen -q -m pem -t rsa -b 2048 -N '' \
    -f "$STAGE/etc/nuxel/remote-desktop/vnc/rsa_key.pem" >/dev/null 2>&1
chmod 0600 "$STAGE/etc/nuxel/remote-desktop/vnc/tls_key.pem" \
             "$STAGE/etc/nuxel/remote-desktop/vnc/rsa_key.pem"
chmod 0644 "$STAGE/etc/nuxel/remote-desktop/vnc/tls_cert.pem"
# Clean-rootfs assertions: the supported binaries, unit and configs must exist.
for _rd in /usr/bin/wayvnc /usr/bin/wayvncctl /usr/bin/xrdp /usr/libexec/Xorg \
           /usr/bin/openbox /usr/bin/firefox /usr/local/bin/nuxel-xrdp-session \
           /usr/local/libexec/nuxel/nuxel-remote-desktop-ctl \
           /usr/lib/nuxel/libnuxel-wayvnc-wlr-screencopy.so \
           /etc/systemd/system/nuxel-remote-vnc.service \
           /etc/nuxel/remote-desktop/vnc/wayvnc.conf.example \
           /etc/nuxel/remote-desktop/vnc/tls_cert.pem \
           /etc/nuxel/remote-desktop/vnc/tls_key.pem \
           /etc/nuxel/remote-desktop/vnc/rsa_key.pem \
           /etc/pam.d/wayvnc \
           /etc/xrdp/xrdp.ini \
           /etc/xrdp/sesman.ini /etc/xrdp/xorg-nuxel.conf; do
  [ -e "$STAGE$_rd" ] || { echo "ERROR: remote-desktop missing $_rd" >&2; exit 1; }
done
# The remote services are activation-driven; do NOT create boot wants.
install -m 0644 /nuxel/services/nuxel-bridge/polkit/50-nuxel-bridge-network.rules     "$STAGE/etc/polkit-1/rules.d/50-nuxel-bridge-network.rules"
install -m 0644 /nuxel/services/nuxel-portal/systemd/nuxel-portal.service             "$STAGE/etc/systemd/system/nuxel-portal.service"
install -m 0644 /nuxel/services/nuxel-notifications/systemd/nuxel-notifications.service "$STAGE/etc/systemd/system/nuxel-notifications.service"
# The static PWA server that serves the launcher tree on :8000.
install -m 0755 /nuxel/services/nuxel-web/bin/nuxel-web "$STAGE/usr/bin/nuxel-web"
# The static server itself (briq-04c rev 2): explicit MIME types, ETag +
# Last-Modified revalidation, Service-Worker-Allowed for service-worker scripts,
# a cache policy per asset class and threaded serving. The shim resolves it from
# /usr/lib/nuxel first, so this path is what the phone uses.
install -m 0755 /nuxel/services/nuxel-web/bin/nuxel-web-server.py \
    "$STAGE/usr/lib/nuxel/nuxel-web-server.py"
install -m 0644 /nuxel/services/nuxel-web.service "$STAGE/etc/systemd/system/nuxel-web.service"
# System users the units run as (systemd-sysusers would do this at boot, but
# this kernel masks the units that consume it, so create them in the image).
for u in nuxel-bridge nuxel-portal nuxel-notifications; do
  chroot "$STAGE" /usr/sbin/useradd --system --no-create-home --home-dir /       --shell /usr/sbin/nologin "$u" 2>/dev/null || true
done
# The notification daemon must replace its canonical history file.  Grant only
# its group write on /var/lib/nuxel (the bridge remains root and owns policy).
# The chgrp above can be a no-op when the build host does not know the target
# group name; the authoritative numeric assignment happens AFTER the service
# users are created below.
chgrp nuxel-notifications "$STAGE/var/lib/nuxel" 2>/dev/null || true
chmod 0770 "$STAGE/var/lib/nuxel"
chroot "$STAGE" /usr/sbin/groupadd --system seat 2>/dev/null || true
# D-Bus system policies: configs/dbus/ is the canonical combined directory.
install -d "$STAGE/etc/dbus-1/system.d"
for conf in /nuxel/configs/dbus/*.conf; do
  [ -f "$conf" ] || continue
  install -m 0644 "$conf" "$STAGE/etc/dbus-1/system.d/$(basename "$conf")"
done
# The canonical application registry is a runtime file, so the shell, the bridge
# and the PWA all resolve the same source of truth (briq-04c).
install -d "$STAGE/etc/nuxel/app-registry"
install -m 0644 /nuxel/pwa/nuxel-common/app-registry.json \
    "$STAGE/etc/nuxel/app-registry/app_registry.json"
install -d "$STAGE/usr/share/nuxel"
install -m 0644 /nuxel/VERSION "$STAGE/usr/share/nuxel/VERSION"
install -m 0644 /nuxel/pwa/nuxel-common/bridge-version.json \
    "$STAGE/etc/nuxel/bridge-version.json"
# Virtual keyboard contract: Stevia is installed above, while this applier and
# its user units connect the Settings document to the active Phoc/Phosh session.
# These files were previously tested in-tree but omitted from the phone image.
install -Dm0644 /nuxel/configs/nuxel/keyboard/keyboard.json \
    "$STAGE/etc/nuxel/keyboard/keyboard.json"
install -Dm0644 /nuxel/configs/nuxel/keyboard/keyboard.schema.json \
    "$STAGE/usr/share/nuxel/schemas/keyboard.schema.json"
install -Dm0644 /nuxel/configs/nuxel/keyboard/README.md \
    "$STAGE/usr/share/doc/nuxel/keyboard/README.md"
install -Dm0755 /nuxel/tools/s10plus/a33/nuxel-keyboard-apply.sh \
    "$STAGE/usr/libexec/nuxel/nuxel-keyboard-apply"
install -Dm0644 /nuxel/configs/nuxel/keyboard/nuxel-keyboard-apply.service \
    "$STAGE/usr/lib/systemd/user/nuxel-keyboard-apply.service"
install -Dm0644 /nuxel/configs/nuxel/keyboard/nuxel-keyboard-apply.path \
    "$STAGE/usr/lib/systemd/user/nuxel-keyboard-apply.path"
install -d "$STAGE/etc/systemd/user/default.target.wants"
ln -sf /usr/lib/systemd/user/nuxel-keyboard-apply.path \
    "$STAGE/etc/systemd/user/default.target.wants/nuxel-keyboard-apply.path"
# docroot override for nuxel-web (the shim also probes the default locations)
printf 'NUXEL_WEBROOT=/usr/share/nuxel\nNUXEL_WEB_PORT=8000\nNUXEL_WEB_BIND=127.0.0.1\n' \
    > "$STAGE/etc/nuxel/web.conf"
# enablement: the boot graph must be reproducible from the repository
ln -sf ../nuxel-notifications.service "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-notifications.service"
ln -sf ../nuxel-portal.service        "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-portal.service"
ln -sf ../nuxel-bridge.service        "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-bridge.service"
ln -sf ../nuxel-http-bridge.service   "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-http-bridge.service"
ln -sf ../nuxel-remote-vnc.service  "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-remote-vnc.service"
# BlueZ OBEX Object Push (Files -> Send) is D-Bus activated from
# /usr/share/dbus-1/services/org.bluez.obex.service (Fedora ships the unit in
# /usr/lib/systemd/user/).  No system-unit symlink is created; the bridge's
# session-bus address is configured in nuxel-http-bridge.service.
ln -sf ../nuxel-web.service           "$STAGE/etc/systemd/system/multi-user.target.wants/nuxel-web.service"
install -Dm0644 /nuxel/images/s10plus/nuxel-firstlight.service \
    "$STAGE/etc/systemd/system/nuxel-firstlight.service"
# PERF-07: initramfs already retires this legacy diagnostic painter before
# switch_root (FIRSTLIGHT_PAINTER_RETIRED). Keep it available for explicit
# maintenance only; never recreate the obsolete boot link in a fresh image.
# Fedora systemd is a real OS boot, but needs compatible kernel cgroups,
# SELinux settings, devtmpfs, GPU and input drivers. Do not force Phosh
# autostart when on-device DRM/session support hasn't been established.
ln -sfn /usr/lib/systemd/system/multi-user.target "$STAGE/etc/systemd/system/default.target"
# Fedora /sbin/init is usually a symlink to systemd from the systemd RPM.
# Verify it below, do not fabricate one if the RPM installation omitted it.
[[ -e "$STAGE/sbin/init" ]] || { echo 'ERROR: missing Fedora /sbin/init' >&2; exit 1; }
# User for later phone session; login locked until recovery path established.
chroot "$STAGE" /usr/sbin/useradd -m -s /bin/bash nuxel
# PWNAGE-42000 ROOT CAUSE: /var/lib/nuxel is 0770 root:nuxel-notifications so
# the notification hub can replace its history file.  nuxel-bridge is not in
# that group, and without directory execute permission it could not read the
# persisted Location policy or any capability grant.  The bridge therefore
# silently reported Location OFF and CAPABILITY_DENIED.  Resolve the target
# users' numeric IDs from the staged passwd/group files (never from the macOS
# build host), then grant the bridge exactly:
#   /var/lib/nuxel               r-x  (traverse only)
#   /var/lib/nuxel/permissions   rwx  (read grants, persist its own policy)
# The notification hub keeps its group-write path; nothing becomes world-readable.
install -d -m 0770 "$STAGE/var/lib/nuxel/permissions"
NUXEL_UID="$(awk -F: '$1=="nuxel"{print $3; exit}' "$STAGE/etc/passwd")"
NUXEL_GID="$(awk -F: '$1=="nuxel"{print $4; exit}' "$STAGE/etc/passwd")"
[ -n "$NUXEL_UID" ] && [ -n "$NUXEL_GID" ] || {
  echo 'ERROR: nuxel interactive identity missing from staged passwd' >&2; exit 1; }
chown "$NUXEL_UID:$NUXEL_GID" "$STAGE/var/lib/nuxel/permissions"
chmod 0770 "$STAGE/var/lib/nuxel/permissions"
NUXEL_BRIDGE_UID="$(awk -F: '$1=="nuxel-bridge"{print $3; exit}' "$STAGE/etc/passwd")"
NUXEL_BRIDGE_GID="$(awk -F: '$1=="nuxel-bridge"{print $4; exit}' "$STAGE/etc/passwd")"
NUXEL_NOTIFY_GID="$(awk -F: '$1=="nuxel-notifications"{print $3; exit}' "$STAGE/etc/group")"
[ -n "$NUXEL_BRIDGE_UID" ] && [ -n "$NUXEL_BRIDGE_GID" ] || {
  echo 'ERROR: nuxel-bridge identity missing from staged passwd' >&2; exit 1; }
[ -n "$NUXEL_NOTIFY_GID" ] || {
  echo 'ERROR: nuxel-notifications group missing from staged group' >&2; exit 1; }
chown 0:"$NUXEL_NOTIFY_GID" "$STAGE/var/lib/nuxel"
chmod 0771 "$STAGE/var/lib/nuxel"
# PWNAGE-91000: persistent PenguInterface spoof profiles (global + per app).
install -d -m 0755 "$STAGE/var/lib/nuxel/spoof"
chown "$NUXEL_BRIDGE_UID:$NUXEL_BRIDGE_GID" "$STAGE/var/lib/nuxel/spoof"
setfacl -m "u:${NUXEL_BRIDGE_UID}:r-x" "$STAGE/var/lib/nuxel"
setfacl -m "u:${NUXEL_UID}:r-x" "$STAGE/var/lib/nuxel"
setfacl -m "u:${NUXEL_BRIDGE_UID}:rwx" "$STAGE/var/lib/nuxel/permissions"
# Prove the exact access path the bridge needs.  If the build host kernel has no
# ACL support this fails the build instead of shipping a silently broken policy.
getfacl -p "$STAGE/var/lib/nuxel" "$STAGE/var/lib/nuxel/permissions"
# PWNAGE-47000: this Android-derived 4.14 kernel is built with
# CONFIG_ANDROID_PARANOID_NETWORK=y.  A non-root process may only create an
# AF_INET socket when its supplementary groups include gid 3003 ("inet").
# Without this, unprivileged sshd sessions cannot open local port forwards and
# the GUI remote-access apps can never reach the loopback-bound servers.
# Direct /etc/group edit: groupadd/usermod in this kernel-less chroot can
# disagree through the NSS userdb path and abort a clean image build.  The
# resulting file is the authoritative source for sshd's supplementary groups.
python3 - "$STAGE/etc/group" <<'PYGROUP'
import sys
path = sys.argv[1]
entries = open(path).read().splitlines()
found = False
out = []
for line in entries:
    parts = line.split(":")
    if parts and parts[0] == "inet":
        found = True
        while len(parts) < 4:
            parts.append("")
        parts[2] = "3003"
        members = [m for m in parts[3].split(",") if m and m != "nuxel"]
        members.append("nuxel")
        parts[3] = ",".join(members)
        line = ":".join(parts)
    out.append(line)
if not found:
    out.append("inet:x:3003:nuxel")
with open(path, "w") as fh:
    fh.write("\n".join(out) + "\n")
PYGROUP
grep -q '^inet:x:3003:.*nuxel' "$STAGE/etc/group" || {
  echo 'ERROR: could not add nuxel to gid 3003 (inet)' >&2; exit 1;
}
mkdir -p "$STAGE/etc/nuxel"
cat > "$STAGE/etc/nuxel/phone-runtime-status" <<STATUS
NUXEL_DEVICE=$DEVICE
NUXEL_CODENAME=$BOARD
BASE_OS=fedora-43-aarch64
INIT_SYSTEM=systemd
PYTHON3=RPM-installed
PHOSH=RPM-installed
PHOC=RPM-installed
GRAPHICAL_PHONE_SESSION=not-enabled-until-on-device-drm-testing
MOTOROLA_OVERLAY=absent
HARDWARE_BOOT_VERIFIED=false
DISPLAY_DRIVER_VERIFIED=false
USERSERVICE_REVISION=A34-touchdown
TOUCHSCREEN=requires-current-image-physical-test
CLICKABLE=not-yet-owner-verified
VIRTUAL_KEYBOARD=stevia-installed-owner-test-pending
AUDIO=unverified-no-touchscreen-interaction
STATUS
# No proprietary vendor blobs are silently invented. They require a
# legitimate device-specific source and matching Samsung kernel modules.
[[ ! -e "$STAGE/etc/nuxel/device/g7power" ]] || { echo 'ERROR: g7power overlay included' >&2; exit 1; }
# --- A26: Fedora-on-Linux-4.14 compatibility repairs -------------------------
# Without these the Fedora systemd boot graph NEVER completes on the Exynos 9820
# (measured live; see docs/s10plus-autonomous-boot-repair/A26-SYSTEMD-BOOT-GRAPH-FIX.md):
#   * userdbd/dbus-broker cannot run (sd-event child watching is ENOSYS on 4.14)
#   * nsswitch's "systemd" module turns every user/group lookup into a varlink
#     call that hangs forever when userdbd is absent
#   * systemd-udevd cannot register workers, so it forks unboundedly
# Applied to the STAGING tree, so the shipped image needs no live fix.
bash /nuxel/tools/s10plus/a26/nuxel-rootfs-fixes.sh --root "$STAGE"
python3 /nuxel/tools/s10plus/verify-fedora-phone-rootfs.py --device "$DEVICE" --staging "$STAGE"
# Disk size must fit installed runtime before building; fail rather than truncate.
USED_KB="$(du -sk "$STAGE" | awk '{print $1}')"
if (( USED_KB + 512*1024 > MB*1024 )); then
  echo "ERROR: Fedora staging $(($USED_KB/1024)) MiB exceeds ${MB} MiB budget with 512 MiB slack" >&2
  exit 1
fi
truncate -s "${MB}M" "$OUT"
mkfs.ext4 -q -F -L "nuxel-$BOARD" -d "$STAGE" "$OUT"
# e2fsck -fn should exit 0 for a correct freshly-made filesystem.
e2fsck -fn "$OUT"
python3 /nuxel/tools/s10plus/verify-fedora-phone-rootfs.py --device "$DEVICE" --ext4 "$OUT"
sha256sum "$OUT" > "${OUT}.sha256"
echo "[nuxel] Fedora 43 aarch64 phone rootfs packaged: $OUT"

# PWNAGE-60000 FINAL GATE: verify the generated tree after every package and
# asset transaction.  This catches a DNF transaction resetting the GLVND vendor
# file or a missing probe before the image can be published.
if [ "$GPU_REQUIRED" = 1 ]; then
  /nuxel/tools/s10plus/a67/nuxel-gpu-image-verify.sh "$STAGE" --manifest "$GPU_MANIFEST" || {
    echo "ERROR: GPU image verification failed; refusing to publish this image" >&2
    exit 1
  }
fi
