#!/bin/bash
# Build from a full checkout. No changes to the distribution rootfs.
set -euo pipefail
out=$(realpath -m "${1:?output directory}")
cd "$(dirname "$0")"
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
base=usr/lib/nuxel-home-r4
desktop=usr/share/applications/org.nuxel.HomeLegacy.desktop
mkdir -p "$tmp/$base" "$tmp/usr/share/applications"
python3 stage-home.py "$tmp"
mv "$tmp/usr/share/nuxel/preview" "$tmp/$base/web"
install -m755 home-r4.py "$tmp/$base/home.py"
install -m644 home-preview.py "$tmp/$base/assets.py"
install -m644 ../../../shell/nuxel-home-native/nuxel_home/app_model.py "$tmp/$base/"
cat >"$tmp/$desktop" <<'ENTRY'
[Desktop Entry]
Type=Application
Name=Nuxel Home R4
Comment=Test the ARMHF Home runtime inside Phosh
Exec=/usr/lib/nuxel-home-r4/home.py
Icon=user-home
Categories=Utility;
Terminal=false
ENTRY
python3 tests/home-r4.py "$tmp/$base"
archive=nuxel-home-r4-armhf.tar.xz
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime="@${SOURCE_DATE_EPOCH:-0}" \
    -C "$tmp" -cJf "$out/$archive" "$base" "$desktop"
tar -C "$tmp" --no-same-owner -tf "$out/$archive" >/dev/null
cd "$out"
sha256sum "$archive" >"$archive.sha256"
