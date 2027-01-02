#!/bin/bash
# Build from a full checkout. No changes to the distribution rootfs.
set -euo pipefail
out=$(realpath -m "${1:?output directory}")
cd "$(dirname "$0")"
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
profile=${2:-r4}
case "$profile" in
  r4) suffix= ;;
  r5|r6) suffix=${profile^^} ;;
  *) exit 2 ;;
esac
base=usr/lib/nuxel-home-$profile
desktop=usr/share/applications/org.nuxel.HomeLegacy$suffix.desktop
mkdir -p "$tmp/$base" "$tmp/usr/share/applications"
python3 stage-home.py "$tmp"
mv "$tmp/usr/share/nuxel/preview" "$tmp/$base/web"
install -m755 home-r4.py "$tmp/$base/home.py"
install -m644 home-preview.py "$tmp/$base/assets.py"
install -m644 ../../../shell/nuxel-home-native/nuxel_home/app_model.py "$tmp/$base/"
cat >"$tmp/$desktop" <<ENTRY
[Desktop Entry]
Type=Application
Name=Nuxel Home ${profile^^}
Comment=Test the ARMHF Home runtime inside Phosh
Exec=/$base/home.py
Icon=user-home
Categories=Utility;
Terminal=false
ENTRY
if [[ $profile == r6 ]]; then
    install -m644 session.py "$tmp/$base/"
fi
if [[ $profile != r4 ]]; then
    install -m644 services.py binding.py "$tmp/$base/"
    python3 tests/home-r5.py "$tmp/$base"
    if [[ $profile == r6 ]]; then python3 tests/home-r6.py "$tmp/$base"; fi
fi
python3 tests/home-r4.py "$tmp/$base"
archive=nuxel-home-$profile-armhf.tar.xz
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime="@${SOURCE_DATE_EPOCH:-0}" \
    -C "$tmp" -cJf "$out/$archive" "$base" "$desktop"
tar -C "$tmp" --no-same-owner -tf "$out/$archive" >/dev/null
cd "$out"
sha256sum "$archive" >"$archive.sha256"
