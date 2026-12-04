#!/bin/sh
# deploy-perf18c.sh — canonical PERF18C zero-copy presentation deployment.
# Builds the DMA-BUF presenter on-device (aarch64) and installs the production
# presentation session (backend selector + systemd units + graphics profile).
# The old nuxel-wl-fb CPU bridge is preserved ONLY as the recovery fallback.
#
# Usage (run on the phone as root):
#   sh deploy-perf18c.sh [--build] [--activate]
set -eu

SRC=/usr/lib/nuxel/perf18c/src
GEN="$SRC/gen"
ZCBIN=/usr/lib/nuxel/nuxel-zc-present

log() { echo "[perf18c] $(date -u +%FT%TZ) $*"; }

# --- 1. install source + build on-device ------------------------------------
build() {
  log "building nuxel-zc-present (aarch64) from $SRC"
  cd "$SRC"
  cc -O2 -Wall -Wextra -I"$GEN" -o "$ZCBIN" \
    nuxel-zc-present-prod.c \
    "$GEN/wlr-screencopy-unstable-v1-protocol.c" \
    "$GEN/linux-dmabuf-unstable-v1-protocol.c" \
    -lwayland-client
  chmod 0755 "$ZCBIN"
  log "built $ZCBIN"
}

# --- 2. install selector + systemd units ------------------------------------
install_units() {
  log "installing backend selector"
  install -m 0755 /usr/lib/nuxel/perf18c/nuxel-present-select.sh /usr/lib/nuxel/nuxel-present-select.sh
  log "installing systemd units"
  install -m 0644 /usr/lib/nuxel/perf18c/systemd/nuxel-present.service /etc/systemd/system/nuxel-present.service
  install -m 0644 /usr/lib/nuxel/perf18c/systemd/nuxel-present-fallback.service /etc/systemd/system/nuxel-present-fallback.service
}

# --- 3. activate: zero-copy default, CPU bridge only as recovery -------------
activate() {
  log "activating zero-copy presentation (default), CPU bridge retired to fallback"
  systemctl disable nuxel-wl-fb.service 2>/dev/null || true
  systemctl daemon-reload
  systemctl enable nuxel-present.service 2>/dev/null || true
  log "enabled nuxel-present.service"
}

# --- 4. verify ----------------------------------------------------------------
verify() {
  systemctl daemon-reload
  systemctl restart nuxel-present.service 2>/dev/null || true
  sleep 4
  OWNER=$(cat /var/lib/nuxel/fb-owner 2>/dev/null | grep '^owner=' | cut -d= -f2)
  log "fb owner=$OWNER"
  systemctl is-active nuxel-present.service nuxel-wayland.service
  systemctl --failed --no-legend | wc -l
}

case "${1:-}" in
  --build) build ;;
  --activate) install_units; activate ;;
  --verify) verify ;;
  *) build; install_units; activate ;;
esac
