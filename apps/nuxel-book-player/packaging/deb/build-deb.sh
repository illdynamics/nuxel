#!/usr/bin/env bash
# Build a Debian package natively (needs dpkg-deb; runs on a Debian/Ubuntu host).
#   packaging/deb/build-deb.sh <tarball> [user@host]
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="${1:?usage: build-deb.sh <tarball> [user@host]}"
HOST="${2:-}"
APP="$(cd "$HERE/../.." && pwd)"
VERSION="$(cd "$APP" && python3 -c 'from nuxel_bookplayer import APP_VERSION; print(APP_VERSION)')"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Invalid Book Player version" >&2; exit 1; }
mkdir -p "$APP/dist/deb"

# Derive the package version from the tarball name (nuxel-bookplayer-<VERSION>.tar.gz)
# so the generated .deb is always named to match the shipped source archive.
BASE="$(basename "$SRC")"
if [[ ! "$BASE" =~ ^nuxel-bookplayer-([0-9]+\.[0-9]+\.[0-9]+)\.tar\.gz$ ]]; then
  echo "unable to derive version from tarball name: $SRC" >&2
  exit 2
fi
VER="${BASH_REMATCH[1]}"
[ "$VER" = "$VERSION" ] || { echo "Source archive version $VER != app version $VERSION" >&2; exit 1; }

if ! command -v dpkg-deb >/dev/null 2>&1; then
  echo "dpkg-deb not found; using the pure-Python builder"
  exec "$(command -v python3)" "$HERE/build_deb.py" "$SRC" "$APP/dist/deb/nuxel-bookplayer_${VERSION}_all.deb"
fi
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/src"
python3 "$HERE/source_archive.py" "$SRC" "$WORK/src"
SOURCE_VERSION="$(cd "$WORK/src" && python3 -c 'from nuxel_bookplayer import APP_VERSION; print(APP_VERSION)')"
[ "$SOURCE_VERSION" = "$VERSION" ] || { echo "Source archive version mismatch" >&2; exit 1; }
PKG="$WORK/nuxel-bookplayer_${VERSION}_any"
mkdir -p "$PKG/DEBIAN"
make -C "$WORK/src" install DESTDIR="$PKG" PREFIX=/usr PYTHON=/usr/bin/python3
cat > "$PKG/DEBIAN/control" <<CTL
Package: nuxel-bookplayer
Version: ${VERSION}
Section: sound
Priority: optional
Architecture: all
Depends: python3, python3-gi, python3-gi-cairo, gir1.2-gtk-4.0, gir1.2-adw-1, gir1.2-gstreamer-1.0, gir1.2-gst-plugins-base-1.0, gstreamer1.0-plugins-base, gstreamer1.0-plugins-good
Recommends: gstreamer1.0-plugins-bad, gstreamer1.0-plugins-ugly, gstreamer1.0-libav, pulseaudio-utils
Maintainer: Nuxel <nuxel@nuxel.dev>
Homepage: https://github.com/illdynamics/nuxel
Description: Native, privacy-friendly audiobook player
 Nuxel Book Player is a native GTK4 audiobook player with a folder-based
 library, reliable per-book resume, smart rewind, pitch-preserving speed,
 audio enhancement, sleep timer, bookmarks, statistics and MPRIS2 integration.
 It works fully offline with no account, telemetry or cloud dependency.
CTL
cat > "$PKG/DEBIAN/postinst" <<'PI'
#!/bin/sh
set -e
rm -rf /usr/share/nuxel-bookplayer/nuxel_bookplayer/__pycache__ 2>/dev/null || true
gtk-update-icon-cache -q -t /usr/share/icons/hicolor 2>/dev/null || true
update-desktop-database -q /usr/share/applications 2>/dev/null || true
PI
chmod 755 "$PKG/DEBIAN/postinst"
mkdir -p "$APP/dist/deb"
dpkg-deb --root-owner-group --build "$PKG" "$APP/dist/deb/nuxel-bookplayer_${VERSION}_all.deb"
echo "DEB written to dist/deb/"
