#!/usr/bin/env bash
# Stage the pinned Nuxel kbase EGL set for Flatpak sandboxes (PERF18O).
#
# Flatpak reserves /usr and /etc, so a sandbox cannot bind-mount the host
# /usr/lib64 Mesa.  This stage copies the pinned kbase EGL set (and the few
# shared deps that overlap with the GNOME runtime) into a non-reserved path
# that the flatpak_provider renders with --filesystem + __EGL_VENDOR_LIBRARY_
# FILENAMES.  It is derived from the ALREADY-BUILT/qualified host Mesa, never
# from an unrelated source tree, so the Flatpak GL path cannot silently drift
# from the compositor's GPU generation.
#
# The host Mesa is the single provenance authority: copy from the build output
# if it exists, otherwise from the installed qualified /usr/lib64 build.
set -euo pipefail

DEST="${1:-/var/lib/nuxel/gpu-egl}"
MESA_OUT="${MESA_OUT:-/work/mesa-wayland-out}"
LICENSE_BIN="${LICENSE_BIN:-/usr/lib64}"

mkdir -p "$DEST/lib/dri"

# Provenance: prefer the native build output; fall back to the qualified install.
if [ -f "$MESA_OUT/libgallium_dri.so" ]; then
  GALLIUM_SRC="$MESA_OUT/libgallium_dri.so"
  EGL_SRC="$MESA_OUT/libEGL_mesa.so.0.0.0"
else
  GALLIUM_SRC="$LICENSE_BIN/libgallium_dri.so"
  EGL_SRC="$LICENSE_BIN/libEGL_mesa.so.0.0.0"
fi

for src in "$GALLIUM_SRC" "$EGL_SRC"; do
  [ -f "$src" ] || { echo "missing qualified Mesa artifact: $src" >&2; exit 1; }
done

install -m 0644 "$GALLIUM_SRC" "$DEST/lib/libgallium_dri.so"
install -m 0644 "$EGL_SRC" "$DEST/lib/libEGL_mesa.so.0.0.0"

# Dependencies that can collide with the GNOME runtime's older copies. These are
# verbatim from the qualified host lib64 and are only picked up while the
# custom Mesa is loaded, so they stay generation-consistent with it.
for dep in libxml2.so.2 libedit.so.0 libSPIRV-Tools.so; do
  if [ -f "$LICENSE_BIN/$dep" ]; then
    install -m 0644 "$LICENSE_BIN/$dep" "$DEST/lib/$dep"
  fi
done

ln -sfn ../libgallium_dri.so "$DEST/lib/dri/panfrost_dri.so"

python3 - "$DEST/egl-kbase.json" <<'PY'
import json, sys
cfg = {
    "file_format_version": "1.0.0",
    "ICD": {"library_path": sys.argv[1].rsplit("/", 1)[0] + "/lib/libEGL_mesa.so.0.0.0"},
}
json.dump(cfg, open(sys.argv[1], "w"), indent=2)
PY

sha256sum "$DEST/lib/libgallium_dri.so" "$DEST/lib/libEGL_mesa.so.0.0.0"
echo "staged Flatpak kbase EGL set in $DEST"
