#!/usr/bin/env bash
# Build the S10+ telephony userspace binaries from repository sources.
#
# The Fedora phone rootfs builder and the release workflow both call this exact
# script so nuxel-radiod, nuxel-radio-bridge, nuxel-ofono-bridge and
# nuxel-messages cannot drift from repository source.  Every output is checked
# as a genuine AArch64 ELF before it can enter the image.
#
# Usage:
#   tools/s10plus/a43/build-sms-userspace.sh [OUT_DIR]
#
#   OUT_DIR  output directory (default: build/out)
#
# Cross-compilation reuses the canonical build-radiod procedure:
#   CC=aarch64-linux-gnu-gcc SYSROOT=/path/to/sysroot \
#   PKG_CONFIG_SYSROOT_DIR="$SYSROOT" \
#   PKG_CONFIG_LIBDIR="$SYSROOT/usr/lib64/pkgconfig:$SYSROOT/usr/share/pkgconfig" \
#   tools/s10plus/a43/build-sms-userspace.sh /tmp/arm64-out
#
# Native execution inside the aarch64 Fedora 43 release container needs no
# overrides.  The script always fails closed unless every output is genuine
# AArch64 ELF.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
OUT="${1:-$ROOT/build/out}"
mkdir -p "$OUT"

CC="${CC:-gcc}"
PKG_CONFIG="${PKG_CONFIG:-pkg-config}"
SYSROOT="${SYSROOT:-}"
PKG_CONFIG_SYSROOT_DIR="${PKG_CONFIG_SYSROOT_DIR:-$SYSROOT}"
PKG_CONFIG_LIBDIR="${PKG_CONFIG_LIBDIR:-}"
export CC PKG_CONFIG PKG_CONFIG_SYSROOT_DIR
if [[ -n "$PKG_CONFIG_LIBDIR" ]]; then export PKG_CONFIG_LIBDIR; else unset PKG_CONFIG_LIBDIR; fi
export PKG_CONFIG_PATH="${PKG_CONFIG_PATH:-}"

SYSROOT_FLAGS=()
if [[ -n "$SYSROOT" ]]; then
    [[ -d "$SYSROOT" ]] || { echo "SYSROOT is not a directory: $SYSROOT" >&2; exit 1; }
    SYSROOT_FLAGS=(--sysroot="$SYSROOT")
fi
command -v "$CC" >/dev/null 2>&1 || { echo "compiler not found: $CC" >&2; exit 127; }
command -v "$PKG_CONFIG" >/dev/null 2>&1 || { echo "pkg-config not found: $PKG_CONFIG" >&2; exit 127; }

PHONE_DATA="$ROOT/shell/nuxel-shell/nuxel-phone-data"
# nuxel-phone-data.c defines _GNU_SOURCE itself; passing -D_GNU_SOURCE here
# triggers a macro-redefinition error under Fedora GCC 15 -Werror.
CFLAGS_BASE=(-O2 -Wall -Wextra -Werror -std=gnu11
             -I "$PHONE_DATA")

WORK="$(mktemp -d "${TMPDIR:-/tmp}/nuxel-sms-userspace.XXXXXX")"
cleanup() { rm -rf -- "$WORK"; }
trap cleanup EXIT

pkg_flags() {
    local mode="$1" pkgs="$2" out
    out="$("$PKG_CONFIG" "$mode" $pkgs)"
    printf '%s' "$out"
}

build() {
    local out="$1" pkgs="$2" extra="$3"; shift 3
    echo "[telephony-userspace] $out ($pkgs)"
    local cflags libs
    cflags="$(pkg_flags --cflags "$pkgs")"
    libs="$(pkg_flags --libs "$pkgs")"
    # shellcheck disable=SC2086
    "$CC" "${SYSROOT_FLAGS[@]}" "${CFLAGS_BASE[@]}" $cflags \
        -o "$WORK/$out" "$@" $libs $extra
    install -m 0755 "$WORK/$out" "$OUT/$out"
}

# SMS and voice share the production daemon. Never substitute a partial
# SMS-only link for the complete IMS/call/audio implementation.
bash "$ROOT/tools/s10plus/s5000ap-05/build-radiod.sh" "$OUT/nuxel-radiod"

# The canonical production daemon (VoLTE, SMS, data, full-duplex call audio).
CC="$CC" SYSROOT="$SYSROOT" PKG_CONFIG="$PKG_CONFIG" \
PKG_CONFIG_SYSROOT_DIR="$PKG_CONFIG_SYSROOT_DIR" \
PKG_CONFIG_PATH="${PKG_CONFIG_PATH:-}" OUT="$OUT/nuxel-radiod" \
    bash "$ROOT/tools/s10plus/s5000ap-05/build-radiod.sh"

build nuxel-radio-bridge "gio-2.0 glib-2.0" "" \
    "$ROOT/services/nuxel-radio-bridge/nuxel-radio-bridge.c"

build nuxel-ofono-bridge "gio-2.0 glib-2.0" "" \
    "$ROOT/services/nuxel-ofono-bridge/nuxel-ofono-bridge.c"

BINS=(nuxel-radiod nuxel-radio-bridge nuxel-ofono-bridge)
if [[ "${NUXEL_SKIP_MESSAGES:-0}" != 1 ]]; then
    build nuxel-messages "gtk4 libadwaita-1 json-glib-1.0" "-lsqlite3 -lm" \
        "$ROOT/shell/nuxel-shell/nuxel-messages/main.c" \
        "$PHONE_DATA/nuxel-phone-data.c" "$PHONE_DATA/nuxel-radio-client.c"
    BINS+=(nuxel-messages)
fi

for bin in "${BINS[@]}"; do
    test -s "$OUT/$bin" || { echo "missing output: $OUT/$bin" >&2; exit 1; }
    readelf -h "$OUT/$bin" | grep -q 'Machine:.*AArch64' || {
        echo "non-AArch64 output rejected: $OUT/$bin" >&2
        exit 1
    }
    file "$OUT/$bin"
done
echo "[telephony-userspace] built ${#BINS[@]} AArch64 binaries into $OUT"
