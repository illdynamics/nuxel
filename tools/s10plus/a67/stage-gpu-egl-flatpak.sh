#!/usr/bin/env bash
# Stage the manifest-qualified installed Kbase Mesa for Flatpak.
# Run as root during a controlled graphics deployment, with consuming apps stopped.
set -euo pipefail

DEST="${1:-/var/lib/nuxel/gpu-egl}"
LICENSE_BIN="${LICENSE_BIN:-/usr/lib64}"
MANIFEST="${NUXEL_GPU_MANIFEST:-/usr/share/nuxel/gpu-manifest.json}"
# Only an explicitly selected build directory is allowed, and its two assets
# must match the qualified manifest. Never prefer an incidental stale build.
SOURCE="${MESA_OUT:-$LICENSE_BIN}"
RUNTIME_DEST="${NUXEL_GPU_EGL_RUNTIME_DEST:-$DEST}"
[[ "$DEST" = /* && "$RUNTIME_DEST" = /* && "$DEST" != / && ! -L "$DEST" ]] || exit 1

python3 - "$MANIFEST" "$SOURCE" <<'PY'
import hashlib, json, pathlib, sys
manifest = json.loads(pathlib.Path(sys.argv[1]).read_text())
source = pathlib.Path(sys.argv[2])
for name in ("libgallium_dri.so", "libEGL_mesa.so.0.0.0"):
    matches = [item for item in manifest["files"] if item["source"] == name]
    if len(matches) != 1:
        raise SystemExit("missing or duplicate qualified manifest asset: " + name)
    with (source / name).open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != matches[0]["sha256"]:
        raise SystemExit("refusing unqualified Flatpak Mesa artifact: " + name)
PY

mkdir -p "$DEST/lib/dri"
exec 9>"$DEST/.stage.lock"
flock -n 9 || { echo "GPU vendor staging already active" >&2; exit 1; }
# Replace files atomically, never truncate an inode that an existing process
# may still have mapped. The deployment must stop consumers for generation
# consistency across the pair.
stage=$(mktemp -d "$DEST/.stage.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
install -m 0644 "$SOURCE/libgallium_dri.so" "$stage/libgallium_dri.so"
install -m 0644 "$SOURCE/libEGL_mesa.so.0.0.0" "$stage/libEGL_mesa.so.0.0.0"
for dep in libxml2.so.2 libedit.so.0 libSPIRV-Tools.so; do
  if [ -f "$LICENSE_BIN/$dep" ]; then
    install -m 0644 "$LICENSE_BIN/$dep" "$stage/$dep"
  fi
done
# Revalidate the actual copied bytes before publication.
python3 - "$MANIFEST" "$stage" "$RUNTIME_DEST" <<'PY'
import hashlib, json, pathlib, sys
manifest = json.loads(pathlib.Path(sys.argv[1]).read_text())
stage = pathlib.Path(sys.argv[2])
for name in ("libgallium_dri.so", "libEGL_mesa.so.0.0.0"):
    expected = next(item["sha256"] for item in manifest["files"] if item["source"] == name)
    with (stage / name).open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise SystemExit("staged artifact mismatch: " + name)
(stage / "egl-kbase.json").write_text(json.dumps({
    "file_format_version": "1.0.0",
    "ICD": {"library_path": str(pathlib.Path(sys.argv[3]).absolute() / "lib/libEGL_mesa.so.0.0.0")},
}, indent=2) + "\n")
PY
# Files were already staged on the destination filesystem. Publish each
# complete file with rename(2), not install(1)'s unlink/copy sequence.
# Individual renames are atomic, NOT an atomic multi-file transaction:
# stop all vendor consumers before running this script.
python3 - "$stage" "$DEST" <<'PY'
import os, pathlib, sys
stage, dest = map(pathlib.Path, sys.argv[1:])
lib = dest / "lib"
dri = lib / "dri"
for directory in (lib, dri):
    if directory.is_symlink() or not directory.is_dir():
        raise SystemExit("unsafe vendor destination: " + str(directory))
for file in sorted(stage.glob("lib*")):
    os.replace(file, lib / file.name)
link = stage / "panfrost_dri.so"
link.symlink_to("../libgallium_dri.so")
os.replace(link, dri / link.name)
os.chmod(stage / "egl-kbase.json", 0o644)
os.replace(stage / "egl-kbase.json", dest / "egl-kbase.json")
PY
for dep in libxml2.so.2 libedit.so.0 libSPIRV-Tools.so; do
  [ -f "$LICENSE_BIN/$dep" ] || rm -f -- "$DEST/lib/$dep"
done
sha256sum "$DEST/lib/libgallium_dri.so" "$DEST/lib/libEGL_mesa.so.0.0.0"
echo "staged manifest-qualified Flatpak kbase EGL set in $DEST"
