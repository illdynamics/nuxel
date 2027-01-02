#!/bin/bash
# Combine only the current Home and application payloads. No parent directory
# entries: extraction must leave /usr, /usr/lib and the existing desktop intact.
set -euo pipefail
out=$(realpath -e "$1")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$out"
name=nuxel-graphical-overlay-armhf.tar.xz
for component in nuxel-home-r6-armhf nuxel-apps-r7-armhf; do
  sha256sum -c "$component.tar.xz.sha256"
  tar --keep-old-files -C "$tmp" -xJf "$component.tar.xz"
done
paths=(usr/lib/nuxel-home-r6 usr/lib/nuxel-apps-r7
       usr/share/applications/org.nuxel.HomeLegacyR6.desktop
       usr/share/applications/org.nuxel.LegacyR7.{Browser,Calculator,Contacts,Files,Notes,Settings}.desktop)
[[ -z $(find "$tmp" ! -type d ! -type f -print -quit) ]]
test -x "$tmp/usr/lib/nuxel-home-r6/home.py"
test -x "$tmp/usr/lib/nuxel-apps-r7/apps.py"
tar --sort=name --numeric-owner --owner=0 --group=0 --mtime="@${SOURCE_DATE_EPOCH:-0}" \
    -C "$tmp" -cJf "$name" "${paths[@]}"
tar -tJf "$name" >"$name.list"
sha256sum "$name" >"$name.sha256"
