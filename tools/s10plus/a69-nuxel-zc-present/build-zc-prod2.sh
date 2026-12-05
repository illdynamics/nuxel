#!/bin/sh
# Canonical native build. No generated headers from a previous build required.
set -eu
SRC="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"
OUT="${1:-$SRC/build/nuxel-zc-present}"
GEN="${BUILD_DIR:-$SRC/build/protocols}"
mkdir -p "$GEN" "$(dirname "$OUT")"
for protocol in wlr-screencopy-unstable-v1 linux-dmabuf-unstable-v1; do
  wayland-scanner client-header "$SRC/gen/$protocol.xml" "$GEN/$protocol-client-protocol.h"
  wayland-scanner private-code "$SRC/gen/$protocol.xml" "$GEN/$protocol-protocol.c"
done
${CC:-cc} -O2 -g -std=gnu11 -Wall -Wextra -Werror -I"$GEN" \
  $(pkg-config --cflags wayland-client) -o "$OUT.new" \
  "$SRC/nuxel-zc-present-prod2.c" \
  "$GEN/wlr-screencopy-unstable-v1-protocol.c" \
  "$GEN/linux-dmabuf-unstable-v1-protocol.c" \
  $(pkg-config --libs wayland-client)
chmod 0755 "$OUT.new"
mv "$OUT.new" "$OUT"
printf 'built %s\n' "$OUT"
