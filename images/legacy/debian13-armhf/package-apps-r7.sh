#!/bin/bash
set -euo pipefail
out=$(realpath -m "${1:?output directory}")
cd "$(dirname "$0")"
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
base=usr/lib/nuxel-apps-r7
dest=$tmp/$base
desktop=usr/share/applications
mkdir -p "$dest/calculator" "$tmp/$desktop"
install -m755 r7/apps.py "$dest/"
install -m644 r7/model.py services.py binding.py "$dest/"
python3 -B - "$dest" "$tmp/$desktop" <<'PY'
from pathlib import Path
import sys
import re
dest, desktop = map(Path, sys.argv[1:])
sys.path.insert(0, str(dest))
from model import APPS
for name, icon in APPS.items():
    (desktop / f"org.nuxel.LegacyR7.{name}.desktop").write_text(f"""[Desktop Entry]
Type=Application
Name=Nuxel {name}
Exec=/usr/lib/nuxel-apps-r7/apps.py {name}
Icon={icon}
Categories=Utility;
Terminal=false
""")

# Ship only Calculator's offline assets, with no platform bridge or service worker.
pwa = Path("../../../pwa")
source = pwa / "nuxel-apps/calculator"
html = (source / "index.html").read_text()
html = re.sub(r'<script [^>]*src="[^"]*bridge.js"[^>]*></script>|<link rel="manifest"[^>]*>', '', html)
html = re.sub(r'<p class="hint">Stored on this device.*?</p>',
              '<p class="hint">History lasts until you close Calculator.</p>', html, flags=re.S)
for src in ("../../nuxel-common/responsive.css", "../../nuxel-common/zoom-policy.js",
            "css/calculator.css", "js/calculator.js"):
    data = (source / src).read_bytes()
    assert data and not data.startswith(b"version https://git-lfs")
    name = Path(src).name
    (dest / "calculator" / name).write_bytes(data)
    html = html.replace(src, name)
assert "bridge.js" not in html and "../" not in html
policy = "default-src 'none'; script-src 'self' file:; style-src 'self' file: 'unsafe-inline'; form-action 'none'"
html = html.replace("<head>", f'<head><meta http-equiv="Content-Security-Policy" content="{policy}">')
(dest / "calculator/index.html").write_text(html)
PY
python3 -B tests/apps-r7.py "$dest"
archive=nuxel-apps-r7-armhf.tar.xz
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime="@${SOURCE_DATE_EPOCH:-0}" \
    -C "$tmp" -cJf "$out/$archive" "$base" "$desktop"/org.nuxel.LegacyR7.{Browser,Calculator,Contacts,Files,Notes,Settings}.desktop
cd "$out"
sha256sum "$archive" >"$archive.sha256"
