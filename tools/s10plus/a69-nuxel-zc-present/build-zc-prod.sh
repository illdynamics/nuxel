#!/usr/bin/env bash
# build-zc-prod.sh — build the PERF18C production zero-copy DMA-BUF presenter.
# Runs natively on the phone (aarch64) OR via cross-compile.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
GEN="$HERE/gen"
CC="${CC:-cc}"
CFLAGS="${CFLAGS:--O2 -Wall -Wextra}"
OUT="${OUT:-$HERE/nuxel-zc-present-prod}"

# Regenerate the protocol code if wayland-scanner is available (reproducible).
if command -v wayland-scanner >/dev/null 2>&1; then
  wayland-scanner client-header "$GEN/wlr-screencopy-unstable-v1.xml" \
    "$GEN/wlr-screencopy-unstable-v1-client-protocol.h"
  wayland-scanner private-code "$GEN/wlr-screencopy-unstable-v1.xml" \
    "$GEN/wlr-screencopy-unstable-v1-protocol.c"
  wayland-scanner client-header "$GEN/linux-dmabuf-unstable-v1.xml" 2>/dev/null \
    "$GEN/linux-dmabuf-unstable-v1-client-protocol.h" || true
  wayland-scanner private-code "$GEN/linux-dmabuf-unstable-v1.xml" 2>/dev/null \
    "$GEN/linux-dmabuf-unstable-v1-protocol.c" || true
fi

$CC $CFLAGS -I"$GEN" -o "$OUT" \
  "$HERE/nuxel-zc-present-prod.c" \
  "$GEN/wlr-screencopy-unstable-v1-protocol.c" \
  "$GEN/linux-dmabuf-unstable-v1-protocol.c" \
  -lwayland-client

echo "built: $OUT"
ls -la "$OUT"
