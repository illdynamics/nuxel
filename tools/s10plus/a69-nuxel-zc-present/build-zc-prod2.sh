#!/bin/sh
# build-zc-prod2.sh — build the PERF18C prod2 bounded-pool DMA-BUF presenter on-device.
set -eu
SRC="$(cd "$(dirname "$0")" && pwd)"
GEN="$SRC/gen"
OUT="${1:-/tmp/nuxel-zc-present-prod2}"
cc -O2 -Wall -Wextra -I"$GEN" -o "$OUT" \
  "$SRC/nuxel-zc-present-prod2.c" \
  "$GEN/wlr-screencopy-unstable-v1-protocol.c" \
  "$GEN/linux-dmabuf-unstable-v1-protocol.c" \
  -lwayland-client
chmod 0755 "$OUT"
echo "built $OUT"
