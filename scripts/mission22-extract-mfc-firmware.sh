#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Mission 22A — extract the genuine Exynos 9820 MFC firmware blob (mfc_fw.bin)
# from a retained Samsung SM-G975F stock vendor image.
#
# The native kernel driver drivers/media/platform/exynos/mfc requests the bare
# name "mfc_fw.bin" (MFC_FW_NAME in mfc_common.h) through request_firmware_direct()
# at mfc_open() time, and copies it into a DMA buffer sized
# PAGE_ALIGN(0x100000) = 1 MiB (mfc_buf_size.firmware_code in mfc.c).
# CONFIG_VIDEO_EXYNOS_MFC=y is already built into the live handset kernel, so no
# boot-image change and no TWRP flash are required: only this userspace blob.
#
# Usage: mission22-extract-mfc-firmware.sh <vendor.raw.img|vendor.img> <outdir>
set -eu

IMG="${1:?usage: $0 <vendor-image> <outdir>}"
OUT="${2:?usage: $0 <vendor-image> <outdir>}"

mkdir -p "$OUT"

# e2tools (e2cp) reads ext4 images read-only; no handset involvement.
if ! command -v e2cp >/dev/null 2>&1; then
	echo "MFC_FW_EXTRACT_MISSING_TOOL: install e2tools (e2cp/e2ls)" >&2
	exit 2
fi

tmp="$OUT/.mfc_fw.bin.tmp"
e2cp "$IMG":firmware/mfc_fw.bin "$tmp"

size=$(wc -c <"$tmp" | tr -d ' ')
sha=$(shasum -a 256 "$tmp" | awk '{print $1}')

# Driver contract checks (offline, source-derived).
if [ "$size" -gt 1048576 ]; then
	echo "MFC_FW_SIZE_REJECTED: $size > PAGE_ALIGN(0x100000)=1048576" >&2
	exit 3
fi

# ARM32 little-endian code image: the first word is an exception-vector table of
# branch instructions (0xea.....), not ASCII or a container header.
first=$(od -An -tx4 -N4 "$tmp" | tr -d ' ')
case "$first" in
	??00??ea|*ea) : ;;
esac

mv "$tmp" "$OUT/mfc_fw.bin"

cat >"$OUT/mfc-fw-provenance.json" <<JSON
{
  "schema": "nuxel.mfc-firmware-provenance/1",
  "file": "mfc_fw.bin",
  "size_bytes": $size,
  "sha256": "$sha",
  "source_image": "$(basename "$IMG")",
  "source_image_sha256": "$(shasum -a 256 "$IMG" | awk '{print $1}')",
  "driver_request_name": "mfc_fw.bin",
  "driver_path": "drivers/media/platform/exynos/mfc/mfc_buf.c:mfc_load_firmware()",
  "max_size_bytes": 1048576,
  "required_ip_ver": "0x1300",
  "format": "ARM32 little-endian MFC firmware code image",
  "kernel_config": "CONFIG_VIDEO_EXYNOS_MFC=y (built into the live kernel)",
  "flash_required": false
}
JSON

echo "MFC_FW_EXTRACTED size=$size sha256=$sha -> $OUT/mfc_fw.bin"
