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

log() { echo "[perf18c] $(date -u +%FT%TZ) $*"; }

build() {
  log "building nuxel-zc-present-prod2 (aarch64) from $SRC"
  sh "$SRC/build-zc-prod2.sh" "$ZCBIN"
  log "built canonical $ZCBIN"
}

install_units() {
  log "installing backend selector + systemd units + rollback"
  install -m 0755 /usr/lib/nuxel/perf18c/nuxel-present-select.sh /usr/lib/nuxel/nuxel-present-select.sh
  install -m 0644 /usr/lib/nuxel/perf18c/systemd/nuxel-present.service /etc/systemd/system/nuxel-present.service
  install -m 0644 /usr/lib/nuxel/perf18c/systemd/nuxel-present-fallback.service /etc/systemd/system/nuxel-present-fallback.service
  systemctl daemon-reload
}

case "${1:-}" in
  --build) build ;;
  --install) install_units ;;
  *) build; install_units ;;
esac
