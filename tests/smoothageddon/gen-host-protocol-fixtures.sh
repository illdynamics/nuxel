#!/usr/bin/env bash
set -Eeuo pipefail
out=$(cd "$(dirname "$0")" && pwd)/host-protocol-fixtures
target="${1:-$out}"
mkdir -p "$target"
src=../../tools/s10plus/a45
wayland-scanner client-header "$src/wlr-layer-shell-unstable-v1.xml" "$target/wlr-layer-shell-unstable-v1-client-protocol.h"
wayland-scanner private-code "$src/wlr-layer-shell-unstable-v1.xml" "$target/wlr-layer-shell-unstable-v1-protocol.c"
wayland-scanner client-header "$src/xdg-shell.xml" "$target/xdg-shell-client-protocol.h"
wayland-scanner private-code "$src/xdg-shell.xml" "$target/xdg-shell-protocol.c"
echo "generated host protocol fixtures in $target"
