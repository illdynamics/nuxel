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
