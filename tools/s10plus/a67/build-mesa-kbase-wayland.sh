#!/usr/bin/env bash
# Native Nuxel Mesa build: surfaceless compositor and Wayland clients share
# the pinned kbase driver. Stages outputs only; does not activate a session.
# Existing source/build trees are preserved. Already applied patches permit an
# incremental build; differing edits require reconciliation before proceeding.
set -euo pipefail
[ "$(uname -m)" = aarch64 ] && [ -c /dev/mali0 ] || {
  echo "Native Nuxel phone with /dev/mali0 required" >&2; exit 1;
}
ROOT="${ROOT:-/nuxel}"
WORK="${WORK:-/work/mesa-wayland}"
OUT="${OUT:-/work/mesa-wayland-out}"
REPO="${REPO:-$WORK/mesa-unified-drivers}"
BUILD="${BUILD:-$REPO/build-wayland-wsi}"
# shellcheck source=gpu-build-pins.env
. "$ROOT/tools/s10plus/a67/gpu-build-pins.env"

mkdir -p "$WORK" "$OUT"
if [ ! -d "$REPO/.git" ]; then
  git clone "$MESA_REPO" "$REPO"
fi
if ! git -C "$REPO" cat-file -e "$MESA_COMMIT^{commit}" 2>/dev/null; then
  git -C "$REPO" fetch origin "$MESA_COMMIT"
fi
if [ "$(git -C "$REPO" rev-parse HEAD)" != "$MESA_COMMIT" ]; then
  if [ -n "$(git -C "$REPO" status --porcelain --untracked-files=no)" ]; then
    echo "ERROR: refusing to change revision of modified Mesa tree: $REPO" >&2
    exit 1
  fi
  git -C "$REPO" checkout --detach "$MESA_COMMIT"
fi
PATCH="$ROOT/$MESA_PATCH"
if git -C "$REPO" apply --reverse --check "$PATCH" 2>/dev/null; then
  echo "canonical Mesa patch already applied; reusing native build"
else
  git -C "$REPO" apply --check "$PATCH"
  git -C "$REPO" apply "$PATCH"
fi
echo "mesa pinned: $MESA_VERSION commit=$MESA_COMMIT patch=$PATCH"

if [ "${SKIP_DEPENDENCIES:-0}" != 1 ]; then
 dnf -y install meson ninja-build flex bison pkgconf-pkg-config \
  python3-mako python3-packaging python3-pyyaml llvm-devel clang clang-devel \
  libclc-devel spirv-llvm-translator-devel spirv-tools-devel spirv-headers-devel \
  libglvnd-devel zlib-devel expat-devel libdrm-devel wayland-devel \
  wayland-protocols-devel vulkan-headers patchelf >/dev/null
fi

if [ ! -f "$BUILD/build.ninja" ]; then
  meson setup "$BUILD" "$REPO" \
    -Dbuildtype=release -Db_ndebug=true -Dwerror=false \
    -Dplatforms=wayland -Dgallium-drivers=panfrost -Dvulkan-drivers= \
    -Degl=enabled -Dgles1=disabled -Dgles2=enabled -Dglx=disabled -Dgbm=disabled \
    -Dllvm=enabled -Dmesa-clc=enabled -Dprecomp-compiler=enabled \
    -Dglvnd=enabled -Degl-lib-suffix= -Dgles-lib-suffix=_mesa \
    -Dunversion-libgallium=true -Dvideo-codecs= -Dtools= \
    -Dzstd=disabled -Dlmsensors=disabled \
    -Dallow-fallback-for=libdrm --force-fallback-for=libdrm \
    -Dlibdrm:default_library=static
fi

ninja -C "$BUILD" -j "${BUILD_JOBS:-2}" src/egl/libEGL_mesa.so.0.0.0 \
  src/gallium/targets/dri/libgallium_dri.so
cp -f "$BUILD/src/egl/libEGL_mesa.so.0.0.0" "$OUT/libEGL_mesa.so.0.0.0"
cp -f "$BUILD/src/gallium/targets/dri/libgallium_dri.so" "$OUT/libgallium_dri.so"
patchelf --set-rpath '$ORIGIN' "$OUT/libEGL_mesa.so.0.0.0"
printf 'staged native kbase Mesa: %s\n' "$OUT"
