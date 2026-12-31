#!/bin/bash
# Mission 24A R3 — complete kernel module packaging (MODPOST + genksyms).
#
# Reproduces, from a clean pinned Linux 4.14.253 tree, genuine CAMAGEDDON
# camera .ko packaging with MODVERSIONS CRCs:
#
#   genksyms  : scripts/genksyms/genksyms   (HOSTCC, host arch)
#   modpost   : scripts/mod/modpost         (HOSTCC, host arch)
#   vmlinux   : full kernel link -> authoritative Module.symvers (9983 symbols)
#   mux-core  : exports mux_control_* for s5k-cis (KBUILD_EXTRA_SYMBOLS)
#   camera    : 4 modules with real __versions CRCs, vermagic modversions
#
# Prerequisites: git, aarch64-linux-gnu cross GCC + binutils, host clang/GCC.
# On macOS the two kernel build-system assumptions that differ from Linux are
# bridged WITHOUT touching the source tree:
#   1. Linux `stat -c '%s'` -> macOS `stat -f '%z'` shim in PATH.
#   2. Host tools' <elf.h>/<asm/*.h> come from the cross toolchain sysroot
#      (HOSTCFLAGS shim include dir).
# Neither shim changes a single kernel source byte; both are host-only.
set -euo pipefail

NUXEL=${NUXEL_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}
KSRC=$NUXEL/kernel/s10plus/.build/src
KOUT=$NUXEL/kernel/s10plus/.build/out
CROSS=${CROSS_COMPILE:-aarch64-linux-gnu-}

# --- host-only compatibility shims (macOS) --------------------------------
SHIM=$(mktemp -d)
mkdir -p "$SHIM/bin" "$SHIM/inc/asm"
if [ "$(uname -s)" = "Darwin" ]; then
  cat > "$SHIM/bin/stat" <<'ST'
#!/bin/sh
if [ "$1" = "-c" ]; then
    shift 2
    /usr/bin/stat -f '%z' "$@"
else
    exec /usr/bin/stat "$@"
fi
ST
  chmod +x "$SHIM/bin/stat"
  export PATH="$SHIM/bin:$PATH"
fi
# Locate the cross sysroot <elf.h> and generated uapi asm headers for HOSTCC.
ELFH=$(find /opt/homebrew/Cellar -path '*aarch64*linux*gnu*/sysroot/usr/include/elf.h' 2>/dev/null | head -1)
if [ -n "$ELFH" ]; then
  cp "$ELFH" "$SHIM/inc/elf.h"
  sed -i.bak 's|#include <features.h>|#define __BEGIN_DECLS\n#define __END_DECLS\n#define __THROW|' "$SHIM/inc/elf.h"
fi
HOSTFLAGS=""
[ -f "$SHIM/inc/elf.h" ] && HOSTFLAGS="-I$SHIM/inc"

# --- prepare tree ---------------------------------------------------------
bash "$NUXEL/tools/kernel-relax-werror.sh" "$KSRC" || true
[ "$(uname -s)" = "Darwin" ] && bash "$NUXEL/tools/kernel-case-collision-fix.sh" "$KSRC" || true
python3 "$NUXEL/tools/s10plus/camera-stage-kernel.py" --tree "$KSRC" \
    --drivers "$NUXEL/drivers/s10-camera-v4l2"

make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" \
     exynos9820-beyond2lte_defconfig
cp "$KOUT/.config" "$KOUT/.config.pre-camera"
for pair in MEDIA_CONTROLLER=y VIDEO_V4L2_SUBDEV_API=y V4L2_FWNODE=m \
            VIDEOBUF2_DMA_CONTIG=m VIDEO_S10_CAMERA=m MUX_GPIO=m MULTIPLEXER=m; do
  k=${pair%%=*}; v=${pair#*=}
  if [[ "$v" = m && "$k" != VIDEO_S10_CAMERA ]] && grep -qx "CONFIG_$k=y" "$KOUT/.config.pre-camera"; then
    continue
  fi
  "$KSRC/scripts/config" --file "$KOUT/.config" --set-val "$k" "$v"
done
make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" olddefconfig
python3 "$NUXEL/tools/s10plus/camera-stage-kernel.py" --verify-config \
    "$KOUT/.config" --baseline "$KOUT/.config.pre-camera"

# --- host tools (genksyms, modpost, kallsyms, ...) ------------------------
# The uapi asm headers are only generated after `prepare`; generate them first
# by running `prepare` (needs fixdep/bin2c only) then build `scripts`.
make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" \
     HOSTCFLAGS="$HOSTFLAGS" prepare
# Populate the host shim with generated asm/uapi headers for the selinux
# genheaders hostprog (which includes <asm/types.h> etc.).
cp -R "$KOUT/arch/arm64/include/generated/uapi/asm/." "$SHIM/inc/asm/" 2>/dev/null || true
cp -R "$KSRC/arch/arm64/include/uapi/asm/." "$SHIM/inc/asm/" 2>/dev/null || true
make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" \
     HOSTCFLAGS="$HOSTFLAGS" scripts

# --- full kernel link: authoritative Module.symvers -----------------------
make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" \
     HOSTCFLAGS="$HOSTFLAGS" -j"$(nproc 2>/dev/null || sysctl -n hw.ncpu)" \
     vmlinux modules
test -s "$KOUT/Module.symvers"

# --- mux module exports + camera module packaging -------------------------
make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" \
     HOSTCFLAGS="$HOSTFLAGS" M=drivers/mux
make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" \
     HOSTCFLAGS="$HOSTFLAGS" M=drivers/media/platform/s10-camera-v4l2 \
     KBUILD_EXTRA_SYMBOLS="$KOUT/drivers/mux/Module.symvers"

# --- verify: ELF identity, vermagic, dependency, CRC table ----------------
python3 "$NUXEL/tools/s10plus/verify-kernel-modules.py" \
    "$KOUT/drivers/media/platform/s10-camera-v4l2"/ak7374.ko \
    "$KOUT/drivers/media/platform/s10-camera-v4l2"/exynos9820-csis.ko \
    "$KOUT/drivers/media/platform/s10-camera-v4l2"/s10-isppre-hold.ko \
    "$KOUT/drivers/media/platform/s10-camera-v4l2"/s5k-cis.ko \
    --symvers "$KOUT/Module.symvers" "$KOUT/drivers/mux/Module.symvers"
sha256sum "$KOUT/drivers/media/platform/s10-camera-v4l2"/*.ko \
          "$KOUT/drivers/mux/mux-core.ko" "$KOUT/drivers/mux/mux-gpio.ko"
rm -rf "$SHIM"
echo MODULE_PACKAGING_OK
