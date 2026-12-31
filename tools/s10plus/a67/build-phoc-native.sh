#!/usr/bin/env bash
# Native aarch64 build, staged only: no service restart or live installation.
# Build wlroots with build-wlroots-kbase-linear.sh first, then supply its build
# directory as WLROOTS_BUILD. Preserve existing trees rather than resetting them.
set -euo pipefail
[ "$(uname -m)" = aarch64 ] && [ -c /dev/mali0 ] || {
  echo "Native Nuxel phone with /dev/mali0 required" >&2; exit 1;
}
ROOT=${ROOT:-$(cd "$(dirname "$0")/../../.." && pwd)}
. "$ROOT/tools/s10plus/a67/gpu-build-pins.env"
WORK=${WORK:?set WORK to a new Phoc build directory}
OUT=${OUT:?set OUT to a staging directory}
WLROOTS_BUILD=${WLROOTS_BUILD:?set WLROOTS_BUILD to the pinned wlroots build}
WLROOTS_LIB=${WLROOTS_LIB:-$WLROOTS_BUILD/libwlroots-0.19.so}
WLROOTS_PKGCONFIG=${WLROOTS_PKGCONFIG:-$WLROOTS_BUILD/meson-uninstalled/wlroots-0.19-uninstalled.pc}
TARBALL=${TARBALL:-$WORK/phoc-v$PHOC_VERSION.tar.gz}
test ! -e "$WORK/src" || { echo "refusing to overwrite $WORK/src" >&2; exit 1; }
test -r "$WLROOTS_PKGCONFIG"
test -r "$WLROOTS_LIB"
mkdir -p "$WORK" "$OUT"
if [ ! -f "$TARBALL" ]; then
  curl --fail --location "$PHOC_URL" -o "$TARBALL"
fi
printf '%s  %s\n' "$PHOC_ARCHIVE_SHA256" "$TARBALL" | sha256sum --check
mkdir "$WORK/src"
tar xzf "$TARBALL" -C "$WORK/src" --strip-components=1
PATCHES=(
  tools/s10plus/a76/phoc-text-input-v1.patch
  tools/s10plus/a77/phoc-input-auto-hide.patch
  tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-output.c-native-decon.diff
  tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-output.c-producer.diff
  tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-server.c-kbase-dmabuf.diff
  tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-surface-evidence.diff
  tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-render-cpu-readback.diff
  tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-boot-lock.diff
)
for patch in "${PATCHES[@]}"; do
  patch --batch --forward --fuzz=0 -d "$WORK/src" -p1 < "$ROOT/$patch"
done
install -m 0644 "$ROOT/tools/s10plus/a69-nuxel-zc-present/phoc-integration/nuxel-surface-evidence.h" "$WORK/src/src/"
# Meson omits wlroots' have_* feature variables from its uninstalled .pc.
# Carry the exact generated feature values into an isolated build-only .pc.
mkdir -p "$WORK/pkgconfig"
cat "$WLROOTS_PKGCONFIG" \
  > "$WORK/pkgconfig/wlroots-0.19.pc"
grep '^have_' "$WLROOTS_BUILD/meson-private/wlroots-0.19.pc" \
  >> "$WORK/pkgconfig/wlroots-0.19.pc"
export PKG_CONFIG_PATH="$WORK/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
test "$(pkg-config --modversion wlroots-0.19)" = "$WLROOTS_TAG"
meson setup "$WORK/build" "$WORK/src" --prefix=/usr --bindir=sbin \
  -Dembed-wlroots=disabled -Dxwayland=disabled -Dtests=false \
  -Dman=false -Dgtk_doc=false -Dbuildtype=release
ninja -C "$WORK/build" -j "${BUILD_JOBS:-2}"
# Meson removes build-tree RPATH when installing into DESTDIR.
DESTDIR="$OUT/rootfs" meson install -C "$WORK/build" --no-rebuild
install -m 0755 "$OUT/rootfs/usr/sbin/phoc" "$OUT/phoc"
nm -D "$OUT/phoc" | grep 'U wlr_nuxel_decon_authorize'
nm -D "$OUT/phoc" | grep 'U wlr_nuxel_decon_authorize_boot$'
nm -D "$OUT/phoc" | grep 'U wlr_linux_dmabuf_v1_create_with_formats'
{
  printf 'phoc_version=%s\nphoc_archive_sha256=%s\n' "$PHOC_VERSION" "$PHOC_ARCHIVE_SHA256"
  sha256sum "$TARBALL" "$WLROOTS_LIB" "$OUT/phoc"
  for patch in "${PATCHES[@]}"; do sha256sum "$ROOT/$patch"; done
  sha256sum "$ROOT/tools/s10plus/a69-nuxel-zc-present/phoc-integration/nuxel-surface-evidence.h"
} > "$OUT/phoc-build-receipt.txt"
cat "$OUT/phoc-build-receipt.txt"
