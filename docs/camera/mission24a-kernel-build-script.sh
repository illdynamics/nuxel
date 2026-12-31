#!/bin/bash
set -x
NUXEL=/Users/wicked/x/nuxel-cam-m24
KSRC=$NUXEL/kernel/s10plus/.build/src
KOUT=$NUXEL/kernel/s10plus/.build/out
mkdir -p "$KOUT"
bash $NUXEL/tools/kernel-relax-werror.sh "$KSRC" || echo RELAX_FAIL
[ "$(uname -s)" = "Darwin" ] && bash $NUXEL/tools/kernel-case-collision-fix.sh "$KSRC" || true
# apply repo patches (skip stubs; non-required failures tolerated)
for p in $NUXEL/kernel/s10plus/patches/*.patch; do
  grep -qE '^# STUB([[:space:]]|$)' "$p" && continue
  if git -C "$KSRC" apply --reverse --check "$p" >/dev/null 2>&1; then echo "ALREADY $p"; continue; fi
  req=0; [ -f "$p.required" ] && req=1
  if git -C "$KSRC" apply "$p" >>$KOUT/patch-application.log 2>&1; then echo "APPLIED $(basename $p)";
  elif [ $req = 1 ]; then echo "REQUIRED_FAIL $(basename $p)"; fi
done
python3 $NUXEL/tools/s10plus/camera-stage-kernel.py --tree "$KSRC" --drivers $NUXEL/drivers/s10-camera-v4l2 || exit 11
cd "$KSRC"
make O="$KOUT" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- exynos9820-beyond2lte_defconfig || exit 12
cp "$KOUT/.config" "$KOUT/.config.pre-camera"
for pair in MEDIA_CONTROLLER=y VIDEO_V4L2_SUBDEV_API=y V4L2_FWNODE=m VIDEOBUF2_DMA_CONTIG=m VIDEO_S10_CAMERA=m MUX_GPIO=m; do
  k=${pair%%=*}; v=${pair#*=}
  if [[ "$v" = m && "$k" != VIDEO_S10_CAMERA ]] && grep -qx "CONFIG_$k=y" "$KOUT/.config.pre-camera"; then continue; fi
  $KSRC/scripts/config --file "$KOUT/.config" --set-val "$k" "$v"
done
make O="$KOUT" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig >/dev/null || exit 13
python3 $NUXEL/tools/s10plus/camera-stage-kernel.py --verify-config "$KOUT/.config" --baseline "$KOUT/.config.pre-camera" || exit 14
make O="$KOUT" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- prepare || exit 145
make O="$KOUT" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- HOSTCFLAGS="-I$KSRC/arch/arm64/include/uapi -I$KSRC/include/uapi" -j8 M=drivers/media/platform/s10-camera-v4l2 || exit 15
echo MODULE_BUILD_OK
find "$KOUT/drivers/media/platform/s10-camera-v4l2" -name '*.ko' -o -name '*.o' | head
