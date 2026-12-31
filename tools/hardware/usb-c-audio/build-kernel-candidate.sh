#!/bin/bash
# Offline candidate only. Never installs a module or writes any partition.
set -euo pipefail
src=${1:?matching prepared kernel source/build tree required}
out=${2:?new isolated build tree required}
relax=${3:?path to repository tools/kernel-relax-werror.sh required}
test ! -e "$out"
cp -a --reflink=auto "$src" "$out"
bash "$relax" "$out"
cd "$out"
cp .config .config.usbc-baseline
scripts/config --enable SND_USB_AUDIO --disable SND_EXYNOS_USB_AUDIO
export KCFLAGS='-fcommon -Wno-error=incompatible-pointer-types -Wno-error=implicit-function-declaration -Wno-error=int-conversion -Wno-error=implicit-int -Wno-error=strict-prototypes -Wno-error=date-time -Wno-error=designated-init -Wno-error=return-mismatch -Wno-error=discarded-qualifiers -Wno-error=pointer-sign -Wno-error'
make ARCH=arm64 CROSS_COMPILE= olddefconfig
grep -qx 'CONFIG_SND_USB_AUDIO=y' .config
for feature in USB USB_XHCI_HCD USB_XHCI_PLATFORM USB_DWC3 USB_DWC3_DUAL_ROLE USB_GADGET; do
    grep -qx "CONFIG_${feature}=y" .config || {
        echo "[kernel] missing required USB capability: $feature" >&2
        exit 1
    }
done
if grep -Eq '^CONFIG_SND_EXYNOS_USB_AUDIO=[ym]$' .config; then
    echo 'Samsung USB audio offload remains enabled' >&2; exit 1
fi
scripts/diffconfig .config.usbc-baseline .config
make ARCH=arm64 CROSS_COMPILE= -j4 Image modules
sha256sum arch/arm64/boot/Image
