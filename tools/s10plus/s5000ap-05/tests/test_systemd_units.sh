#!/usr/bin/env bash
# Offline systemd unit certification for the receiver/telephony/audio stack.
# Uses an isolated temporary root (no daemon start, no host unit changes).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT_REPO="$(cd "$HERE/../../../.." && pwd)"
command -v systemd-analyze >/dev/null 2>&1 || {
  echo "systemd-analyze unavailable; this Linux certification gate is required" >&2
  exit 127
}

ROOT="$(mktemp -d "${TMPDIR:-/tmp}/nuxel-systemd-ceremony.XXXXXX")"
cleanup() { rm -rf -- "$ROOT"; }
trap cleanup EXIT

SYSTEMD="$ROOT/etc/systemd/system"
mkdir -p "$SYSTEMD/nuxel-audio-session.service.d" \
         "$ROOT/usr/libexec/nuxel" "$ROOT/usr/lib/nuxel" \
         "$ROOT/usr/bin" "$ROOT/bin" "$ROOT/usr/lib/systemd"

install_u() { install -m 0644 "$1" "$SYSTEMD/$(basename "$1")"; }
install_u "$ROOT_REPO/tools/s10plus/s5000ap-05/nuxel-radiod.service"
install_u "$ROOT_REPO/services/nuxel-radio-bridge/systemd/nuxel-radio-bridge.service"
install_u "$ROOT_REPO/services/nuxel-ofono-bridge/systemd/nuxel-ofono-bridge.service"
install_u "$ROOT_REPO/services/nuxel-callaudio-bridge/systemd/nuxel-callaudio-bridge.service"
for f in \
  "$ROOT_REPO"/services/nuxel-s10/systemd/nuxel-audio-route.service \
  "$ROOT_REPO"/services/nuxel-s10/systemd/nuxel-audio-route-retry.service \
  "$ROOT_REPO"/services/nuxel-s10/systemd/nuxel-audio-route.timer \
  "$ROOT_REPO"/services/nuxel-s10/systemd/nuxel-audio-route-health.service \
  "$ROOT_REPO"/services/nuxel-s10/systemd/nuxel-audio-session.service \
  "$ROOT_REPO"/services/nuxel-s10/systemd/nuxel-flatpak-pulse-relay.service \
  "$ROOT_REPO"/services/nuxel-s10/systemd/nuxel-dbus-session-profile.service \
  "$ROOT_REPO"/services/nuxel-s10/systemd/nuxel-mic-route.service \
  "$ROOT_REPO"/services/nuxel-s10/systemd/nuxel-mic-route.path \
  "$ROOT_REPO"/services/nuxel-session/systemd/nuxel-wayland.service \
  "$ROOT_REPO"/services/nuxel-sound/nuxel-soundd.service \
  "$ROOT_REPO"/services/nuxel-sound/nuxel-media-volume.service \
  "$ROOT_REPO"/services/nuxel-sound/nuxel-usb-audio.service \
  "$ROOT_REPO"/services/nuxel-incoming-call/nuxel-incoming-call-watch.service; do
  install_u "$f"
done
install -m 0644 \
  "$ROOT_REPO/services/nuxel-s10/systemd/nuxel-audio-session.service.d/10-stop-bound.conf" \
  "$SYSTEMD/nuxel-audio-session.service.d/"

# Every ExecStart/ExecStartPre/ExecStop path must exist and be executable in
# the staged root.  These placeholders are never executed by systemd-analyze.
for rel in \
  usr/libexec/nuxel/nuxel-radiod \
  usr/libexec/nuxel/nuxel-radio-bridge \
  usr/libexec/nuxel/nuxel-ofono-bridge \
  usr/libexec/nuxel/nuxel-dbus-session-profile \
  usr/libexec/nuxel/nuxel-incoming-call-watch \
  usr/libexec/nuxel/install-sound-library \
  usr/libexec/nuxel/nuxel-soundd \
  usr/libexec/nuxel/nuxel-usb-audio \
  usr/lib/nuxel/nuxel-audio-route.sh \
  usr/lib/nuxel/nuxel-audio-session.sh \
  usr/lib/nuxel/nuxel-audio-stop.sh \
  usr/lib/nuxel/nuxel-mic-route.sh \
  usr/lib/nuxel/nuxel-flatpak-pulse-relay.py \
  usr/lib/nuxel/nuxel-wayland-gpu-wrapper.sh \
  usr/bin/python3 usr/bin/nuxel-media-volume bin/sh bin/mkdir bin/chmod; do
  mkdir -p "$ROOT/$(dirname "$rel")"
  : > "$ROOT/$rel"
  chmod 0755 "$ROOT/$rel"
done

# Provide the host's systemd base units so --recursive-errors checks the whole
# ordering/requirement graph.  Remove initramfs-only dangling dracut links that
# are generated at boot on a real root.
cp -a /usr/lib/systemd/system "$ROOT/usr/lib/systemd/"
find "$ROOT/usr/lib/systemd/system" -type l -name 'dracut-*' -delete 2>/dev/null || true

UNITS=(
  /etc/systemd/system/nuxel-wayland.service
  /etc/systemd/system/nuxel-radiod.service
  /etc/systemd/system/nuxel-radio-bridge.service
  /etc/systemd/system/nuxel-ofono-bridge.service
  /etc/systemd/system/nuxel-callaudio-bridge.service
  /etc/systemd/system/nuxel-audio-route.service
  /etc/systemd/system/nuxel-audio-route-retry.service
  /etc/systemd/system/nuxel-audio-route.timer
  /etc/systemd/system/nuxel-audio-route-health.service
  /etc/systemd/system/nuxel-audio-session.service
  /etc/systemd/system/nuxel-mic-route.service
  /etc/systemd/system/nuxel-mic-route.path
  /etc/systemd/system/nuxel-soundd.service
  /etc/systemd/system/nuxel-media-volume.service
  /etc/systemd/system/nuxel-usb-audio.service
  /etc/systemd/system/nuxel-flatpak-pulse-relay.service
  /etc/systemd/system/nuxel-dbus-session-profile.service
  /etc/systemd/system/nuxel-incoming-call-watch.service
)
out="$(systemd-analyze verify --root="$ROOT" --man=no --recursive-errors=yes \
  "${UNITS[@]}" 2>&1)"
if [ -n "$out" ]; then
  printf '%s\n' "$out" >&2
  echo "systemd unit verification reported diagnostics" >&2
  exit 1
fi
echo "systemd unit certification (${#UNITS[@]} units, recursive): PASS"
