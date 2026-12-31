#!/bin/bash
# M23A R2 isolated kernel module build recipe (host-only; no handset access).
# Pinned source: Linux4/android_kernel_samsung_exynos9820@f7194c1d15ed, GCC 15.2.0.
set -euo pipefail
export PATH="/opt/homebrew/opt/coreutils/libexec/gnubin:/opt/homebrew/opt/gnu-sed/libexec/gnubin:$PATH"
NUXEL="$(cd "$(dirname "$0")/../.." && pwd)"
KSRC="$NUXEL/kernel/s10plus/.build/src"
KOUT="${M23_KOUT:-/tmp/m23a-build/out3}"
CROSS="${CROSS_COMPILE:-aarch64-linux-gnu-}"
JOBS="$(sysctl -n hw.ncpu 2>/dev/null || nproc)"
[ -d "$KSRC/.git" ] || git clone https://github.com/Linux4/android_kernel_samsung_exynos9820 "$KSRC"
git -C "$KSRC" checkout -q f7194c1d15eded1c2a1a4dc63825b26103435cc0
# macOS host-only shim: Linux `stat -c %s`; vendored ELF/UAPI headers for HOSTCC.
SHIM=/tmp/m23a-build/shim
mkdir -p "$SHIM/bin" "$SHIM/inc/asm"
printf '#!/bin/sh\nif [ "$1" = "-c" ]; then shift 2; /usr/bin/stat -f "%%z" "$@"; else exec /usr/bin/stat "$@"; fi\n' > "$SHIM/bin/stat"
chmod +x "$SHIM/bin/stat"; export PATH="$SHIM/bin:$PATH"
cp "$NUXEL/kernel/host-tools/include/"*.h "$SHIM/inc/" 2>/dev/null || true
sed -i.bak 's|#include <features.h>|#define __BEGIN_DECLS\n#define __END_DECLS\n#define __THROW|' "$SHIM/inc/elf.h" 2>/dev/null || true
HOSTFLAGS="-I$SHIM/inc"
KCFLAGS="-fcommon -Wno-error=incompatible-pointer-types -Wno-error=implicit-function-declaration -Wno-error=int-conversion -Wno-error=implicit-int -Wno-error=strict-prototypes -Wno-error=date-time -Wno-error=designated-init -Wno-error=return-mismatch -Wno-error=discarded-qualifiers -Wno-error=pointer-sign -Wno-error"
if [ ! -f "$KOUT/.config.done" ]; then
  mkdir -p "$KOUT"
  python3 "$NUXEL/tools/s10plus/camera-stage-kernel.py" --tree "$KSRC" --drivers "$NUXEL/drivers/s10-camera-v4l2"
  bash "$NUXEL/tools/kernel-case-collision-fix.sh" "$KSRC" || true
  make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" exynos9820-beyond2lte_defconfig
  "$KSRC/scripts/config" --file "$KOUT/.config" --enable MEDIA_SUPPORT --enable MEDIA_CAMERA_SUPPORT --enable VIDEO_V4L2 --enable VIDEO_DEV --enable V4L_PLATFORM_DRIVERS --enable MEDIA_CONTROLLER --enable VIDEO_V4L2_SUBDEV_API --module V4L2_FWNODE --module VIDEOBUF2_DMA_CONTIG --module VIDEOBUF2_CORE --module VIDEOBUF2_MEMOPS --enable MULTIPLEXER --module MUX_GPIO --module VIDEO_S10_CAMERA --disable BCM4375 --disable BCMDHD_PCIE
  yes "" | make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" oldconfig >/dev/null
  cp "$KOUT/.config" "$KOUT/.config.pre-camera"
  touch "$KOUT/.config.done"
fi
python3 "$NUXEL/tools/s10plus/camera-stage-kernel.py" --tree "$KSRC" --drivers "$NUXEL/drivers/s10-camera-v4l2"
python3 "$NUXEL/tools/s10plus/camera-stage-kernel.py" --verify-config "$KOUT/.config" --baseline "$KOUT/.config.pre-camera"
make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" HOSTCFLAGS="$HOSTFLAGS" prepare
cp -R "$KOUT/arch/arm64/include/generated/uapi/asm/." "$SHIM/inc/asm/" 2>/dev/null || true
cp -R "$KSRC/arch/arm64/include/uapi/asm/." "$SHIM/inc/asm/" 2>/dev/null || true
make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" HOSTCFLAGS="$HOSTFLAGS" scripts
make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" HOSTCFLAGS="$HOSTFLAGS" KCFLAGS="$KCFLAGS" -j"$JOBS" vmlinux modules
test -s "$KOUT/Module.symvers"
make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" HOSTCFLAGS="$HOSTFLAGS" KCFLAGS="$KCFLAGS" M=drivers/mux
make -C "$KSRC" O="$KOUT" ARCH=arm64 CROSS_COMPILE="$CROSS" HOSTCFLAGS="$HOSTFLAGS" KCFLAGS="$KCFLAGS" M=drivers/media/platform/s10-camera-v4l2 KBUILD_EXTRA_SYMBOLS="$KOUT/drivers/mux/Module.symvers"
echo MODULE_PACKAGING_OK
