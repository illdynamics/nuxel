#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
shellcheck -x build.sh provision.sh lumia-preflight.sh
for script in *.sh tests/*.sh; do bash -n "$script"; done
sh -n lumia-preflight.sh
test -s ../../../docs/legacy/lumia-handover.md
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Negative controls use synthetic ELF headers and never execute them.
python3 - "$tmp" <<'PY'
from pathlib import Path
import subprocess
import sys

for machine, flags, expected in [(40, 1024, 0), (40, 512, 1), (183, 0, 1), (62, 0, 1)]:
    header = bytearray(52)
    header[:6] = b'\x7fELF\x01\x01'
    header[18] = machine
    header[36:40] = flags.to_bytes(4, 'little')
    Path(sys.argv[1], 'probe').write_bytes(header)
    result = subprocess.run([sys.executable, 'tests/audit.py', sys.argv[1]], capture_output=True)
    if result.returncode != expected:
        sys.exit('ELF audit regression')
Path(sys.argv[1], 'probe').write_bytes(header[:18] + bytes([40, 0]))
assert subprocess.run([sys.executable, 'tests/audit.py', sys.argv[1]], capture_output=True).returncode == 1
PY
python3 -m py_compile stage-home.py home-preview.py
bash tests/graphics.sh
python3 -m py_compile r7/*.py
bash package-apps-r7.sh "$tmp/first"
bash package-apps-r7.sh "$tmp/second"
cmp "$tmp/first/nuxel-apps-r7-armhf.tar.xz" "$tmp/second/nuxel-apps-r7-armhf.tar.xz"
