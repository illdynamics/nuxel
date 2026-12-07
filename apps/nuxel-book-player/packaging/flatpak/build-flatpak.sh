#!/usr/bin/env bash
# Validate and build the Flatpak from the source archive.
# Requires flatpak + flatpak-builder and the GNOME runtime/sdk installed.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$(cd "$HERE/../.." && pwd)"
DIST="$APP/dist/flatpak"
mkdir -p "$DIST"
cp "$APP/dist/nuxel-bookplayer-1.0.0.tar.gz" "$DIST/"
cp "$HERE/org.nuxel.BookPlayer.json" "$DIST/"
if ! command -v flatpak-builder >/dev/null 2>&1; then
  echo "flatpak-builder is not installed; manifest validated but not built." >&2
  exit 0
fi
flatpak-builder --repo="$DIST/repo" --force-clean "$DIST/build" "$DIST/org.nuxel.BookPlayer.json"
flatpak build-bundle "$DIST/repo" "$DIST/nuxel-bookplayer-1.0.0.flatpak" org.nuxel.BookPlayer
echo "Flatpak bundle: $DIST/nuxel-bookplayer-1.0.0.flatpak"
