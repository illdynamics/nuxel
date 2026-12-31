#!/usr/bin/env bash
# Run on a clean native aarch64 runner with flatpak-builder installed.
set -euo pipefail
test "$(uname -m)" = aarch64
id=io.github.cosmic_utils.camera
rev=adad094191f6c5e0c29c6ca34e775b4ed0809616
mkdir -p out
git clone --quiet "https://github.com/flathub/$id.git" cosmic
git -C cosmic switch --detach "$rev"
cp docs/camera/evidence/m23b-r9/cosmic-hotplug.patch cosmic/
cd cosmic
echo "5e446d77a12c0c0498821a8fc83d483b2c196462516a7ff346bafe5c0c9ac129  $id.yml" | sha256sum -c
# Limit the candidate to DRI and authorized PipeWire nodes. Keep offline cargo
# sources and the Flathub-pinned upstream commit and build dependencies.
python3 - "$id.yml" <<'PYTHON'
from pathlib import Path
import sys
manifest = Path(sys.argv[1])
text = manifest.read_text()
digest = "927714fd2a97a3f5a6d2f0096946beb49fc5abe7b46242e17826b150cc6340c4"
for old, new in [
    ("  - --device=all", "  - --device=dri"),
    ("      - cargo-sources.json",
     "      - cargo-sources.json\n      - type: patch\n        path: cosmic-hotplug.patch"),
    ("      # Build the application with cargo",
     f'      - echo "{digest}  src/app/mod.rs" | sha256sum -c\n      # Build the application with cargo'),
]:
    if text.count(old) != 1:
        raise SystemExit(f"Unexpected manifest context at {old}")
    text = text.replace(old, new)
manifest.write_text(text)
PYTHON
grep -q 'path: cosmic-hotplug.patch' "$id.yml"
grep -q -- '--device=dri' "$id.yml"
if grep -q -- '--device=all' "$id.yml"; then exit 1; fi
cp "$id.yml" cosmic-hotplug.patch ../out/
flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
flatpak-builder --user --install-deps-from=flathub --repo=repo --default-branch=m23b-r9 \
  --jobs=3 build "$id.yml"
flatpak list --user --columns=application,branch,active > ../out/dependencies
flatpak build-bundle repo ../out/cosmic-m23b-r9.flatpak "$id" m23b-r9
sha256sum build/files/bin/camera > ../out/binary
cd ../out
sha256sum cosmic-m23b-r9.flatpak "$id.yml" cosmic-hotplug.patch binary dependencies > SHA256SUMS
