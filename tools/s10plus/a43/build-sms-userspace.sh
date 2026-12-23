#!/usr/bin/env bash
# Build the S10+ SMS userspace binaries from repository sources.
#
# The Fedora phone rootfs builder installs nuxel-radiod, nuxel-radio-bridge and
# nuxel-messages from repo bytes; it does NOT compile them.  A release that
# changes any of these sources must therefore rebuild them explicitly, or the
# published image keeps the previous SMS behaviour (the exact class of bug that
# made the owner's first SMS only surface after ~10 minutes).
#
# Usage:
#   tools/s10plus/a43/build-sms-userspace.sh [OUT_DIR]
#
#   OUT_DIR  output directory (default: build/out)
#
# The link dependencies (libsystemd, sqlite, gtk4, libadwaita, json-glib, gio)
# are probed with pkg-config; run this inside an environment that has them
# (the CI release job runs it in the same aarch64 Fedora 43 container as the
# rootfs build).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
OUT="${1:-$ROOT/build/out}"
mkdir -p "$OUT"

RADIOD_DIR="$ROOT/tools/s10plus/s5000ap-05/src"
PHONE_DATA="$ROOT/shell/nuxel-shell/nuxel-phone-data"
CFLAGS_BASE=(-O2 -Wall -Wextra -Werror -std=gnu11
             -I "$RADIOD_DIR" -I "$PHONE_DATA")

build() {
    local out="$1" pkgs="$2"; shift 2
    echo "[sms-userspace] $out ($pkgs)"
    # shellcheck disable=SC2086
    gcc "${CFLAGS_BASE[@]}" $(pkg-config --cflags $pkgs) \
        -o "$OUT/$out" "$@" $(pkg-config --libs $pkgs) -lsqlite3 -lm
    file "$OUT/$out"
}

# Use the production source list and real voice codecs. A partial SMS-only
# link omits transport, calling, IMS and audio dependencies.
echo "[sms-userspace] nuxel-radiod"
bash "$RADIOD_DIR/../build-radiod.sh" "$OUT/nuxel-radiod"
file "$OUT/nuxel-radiod"

build nuxel-radio-bridge "gio-2.0 glib-2.0" \
    "$ROOT/services/nuxel-radio-bridge/nuxel-radio-bridge.c"

build nuxel-messages "gtk4 libadwaita-1 json-glib-1.0" \
    "$ROOT/shell/nuxel-shell/nuxel-messages/main.c" \
    "$PHONE_DATA/nuxel-phone-data.c" "$PHONE_DATA/nuxel-radio-client.c"

echo "[sms-userspace] built 3 binaries into $OUT"
