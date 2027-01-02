#!/bin/bash
# New build or trusted offline ARMHF root with Debian runtime already installed.
set -euo pipefail
cd "$(dirname "$0")"
root=$(realpath -e "${1:?pass an offline root path}")
[[ $EUID == 0 && $root != / ]]
grep -q '^Nuxel experimental Debian 13 ARMHF ' "$root/etc/issue"
for pkg in python3-gi gir1.2-gtk-4.0 gir1.2-webkit-6.0; do
  if ! dpkg-query --admindir="$root/var/lib/dpkg" -W -f='${Status}' "$pkg" | grep -qx 'install ok installed'; then
    echo "Missing ARMHF runtime package: $pkg" >&2
    exit 1
  fi
done
python3 stage-home.py "$root"
install -Dm755 home-preview.py "$root/usr/bin/nuxel-home-preview"
cat >"$root/usr/share/applications/org.nuxel.HomePreview.desktop" <<'END'
[Desktop Entry]
Type=Application
Name=Nuxel Home Preview
Comment=Explore Home without device services or authentication
Exec=nuxel-home-preview
Icon=/usr/share/nuxel/background.png
Categories=Utility;
Terminal=false
END
