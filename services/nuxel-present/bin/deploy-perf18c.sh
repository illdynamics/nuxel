#!/bin/sh
# deploy-perf18c.sh — canonical PERF18C zero-copy presentation deployment.
# Builds the improved bounded-pool DMA-BUF presenter on-device (aarch64) and
# installs the production presentation session (backend selector + systemd
# units + rollback script).
#
# IMPORTANT: the zero-copy path is OPT-IN only on this hardware (panfrost
# LINEAR udmabuf import is unstable under sustained load). The default remains
# the known-good CPU bridge (nuxel-wl-fb). This script installs the opt-in
# harness WITHOUT promoting zero-copy to default.
#
# Usage (run on the phone as root):
#   sh deploy-perf18c.sh [--build] [--install]
set -eu

SRC=/usr/lib/nuxel/perf18c/src
GEN="$SRC/gen"
ZCBIN=/usr/lib/nuxel/nuxel-zc-present
ZCBIN2=/usr/lib/nuxel/nuxel-zc-present-prod2

log() { echo "[perf18c] $(date -u +%FT%TZ) $*"; }

build() {
  log "building nuxel-zc-present-prod2 (aarch64) from $SRC"
  cd "$SRC"
  cc -O2 -Wall -Wextra -I"$GEN" -o "$ZCBIN2" \
    nuxel-zc-present-prod2.c \
    "$GEN/wlr-screencopy-unstable-v1-protocol.c" \
    "$GEN/linux-dmabuf-unstable-v1-protocol.c" \
    -lwayland-client
  chmod 0755 "$ZCBIN2"
  log "built $ZCBIN2"
}

install_units() {
  log "installing backend selector + systemd units + rollback"
  install -m 0755 /usr/lib/nuxel/perf18c/nuxel-present-select.sh /usr/lib/nuxel/nuxel-present-select.sh
  install -m 0644 /usr/lib/nuxel/perf18c/systemd/nuxel-present.service /etc/systemd/system/nuxel-present.service
  install -m 0644 /usr/lib/nuxel/perf18c/systemd/nuxel-present-fallback.service /etc/systemd/system/nuxel-present-fallback.service
  install -m 0755 /usr/lib/nuxel/perf18c/nuxel-perf18c-rollback.sh /usr/local/bin/nuxel-perf18c-rollback.sh
  systemctl daemon-reload
}

case "${1:-}" in
  --build) build ;;
  --install) install_units ;;
  *) build; install_units ;;
esac
