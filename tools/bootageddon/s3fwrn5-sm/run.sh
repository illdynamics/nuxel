#!/bin/sh
# Build + run the S3NRN82 NCI setup state-machine harness.
#
# The real drivers/nfc/s3fwrn5/core.c is compiled against a small fake kernel
# surface (s3fwrn5_sm_user.h) so the duplicate-init guard, the bounded retry
# budget, the autostart gate and the post_setup takeover can be exercised on a
# host without a phone.  This is a mockable state-machine unit test, NOT
# physical validation.
#
# Usage: tools/bootageddon/s3fwrn5-sm/run.sh [path-to-kernel-src]
#   default kernel source: kernel/s10plus/.build/src (apply the patch series first)
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
KSRC="${1:-$REPO/kernel/s10plus/.build/src}"
if [ ! -f "$KSRC/drivers/nfc/s3fwrn5/core.c" ]; then
    echo "s3fwrn5-sm: kernel source not found at $KSRC" >&2
    echo "  apply kernel/s10plus/patches/*.patch to the pinned tree first" >&2
    exit 2
fi
cc -std=gnu11 -Wall -Wextra -Wno-unused-function -Wno-unused-parameter \
   -Wno-sign-compare -I "$HERE/inc" -I "$HERE" -I "$KSRC/drivers/nfc/s3fwrn5" \
   "$HERE/s3fwrn5_sm_user.c" -o "$HERE/s3fwrn5_sm"
"$HERE/s3fwrn5_sm"
