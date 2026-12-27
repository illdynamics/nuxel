#!/usr/bin/env bash
# Isolated native build candidate, not a production graphics installer.
set -euo pipefail
umask 077
pin=89aa956f43836798d1eaaab8ec32d3dc8b02eead
[[ $# -ge 1 && $# -le 2 ]] || { echo "usage: $0 ABSOLUTE_NEW_WORKSPACE [--build]" >&2; exit 2; }
[[ "$1" = /* && "$1" != *" "* ]] || exit 2
mode=${2:---fetch-only}
[[ "$mode" = --fetch-only || "$mode" = --build ]] || exit 2
[[ "$(uname -m)" = aarch64 ]] || { echo "Run natively on the phone" >&2; exit 1; }
mkdir -p "$1"
root=$(realpath "$1")
[[ "$root" != / && "$root" != /work && "$root" != /home && "$root" != /nuxel ]] || exit 2
exec 9>"$root/.trex-preparation.lock"
flock -n 9 || exit 1
src="$root/gfxbench"
if [[ ! -e "$src" ]]; then
    git init "$src"
    git -C "$src" remote add origin https://github.com/Kishonti-Opensource/gfxbench.git
fi
# Recover a fetch that was interrupted before the first checkout, without
# touching an existing checkout or deleting any files.
if ! git -C "$src" rev-parse --verify HEAD >/dev/null 2>&1; then
    [[ "$(git -C "$src" remote get-url origin)" = https://github.com/Kishonti-Opensource/gfxbench.git ]] || exit 1
    git -C "$src" fetch --depth=1 origin "$pin"
    git -C "$src" checkout --detach "$pin"
fi
[[ "$(git -C "$src" rev-parse HEAD)" = "$pin" ]] || { echo "Unexpected upstream revision" >&2; exit 1; }
[[ -z "$(git -C "$src" status --porcelain --untracked-files=no)" ]] || { echo "Tracked source modified; review patches manually" >&2; exit 1; }
test -f "$src/gfxbench-data40/data/gfx/trex/scene_trex.xml"
echo "Pinned source: $src"
if [[ "$mode" = --fetch-only ]]; then exit 0; fi
# Do not compete with any existing compiler/build process. Conservative guard,
# not a system-wide lock; operator must also reserve an idle measurement window.
if ps -eo comm= | grep -Ex 'ninja|ninja-build|make|gmake|cmake|cc1|cc1plus|clang(\+\+)?(-[0-9]+)?|gcc(-[0-9]+)?|g\+\+(-[0-9]+)?|rustc|ld|ld\.lld|lto1' >/dev/null; then
    echo "Existing build detected; not starting benchmark compilation" >&2; exit 75
fi
cd "$src"
export WORKSPACE="$src" PLATFORM=linux CONFIG=Release APPLICATION_TYPE=developer
export PRODUCT_ID=gfxbench_gl PRODUCT_VERSION=5.1.5 BUNDLE_DATA=true
export DISPLAY_PROTOCOL=WAYLAND USE_WAYLAND=true OGLX_DRIVER=ES3 OGLX_DRIVERS=ES3 OGLX_VARIANT=sys
export MP_COMPILE=false MAKEFLAGS=-j1 CMAKE_BUILD_PARALLEL_LEVEL=1
# No package installs or global library changes. Native 'linux' toolchain
# rather than upstream's cross-compiler-specific linux_arm64 configuration.
nice -n 10 bash scripts/build-3rdparty.sh 2>&1 | tee "$root/build-3rdparty.log"
nice -n 10 bash scripts/build.sh 2>&1 | tee "$root/build-main.log"
test -x "$src/tfw-pkg/bin/testfw_app"
test -f "$src/tfw-pkg/config/gl_trex_off.json"
echo "Candidate package: $src/tfw-pkg (requires live qualification)"
