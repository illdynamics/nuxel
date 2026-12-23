#!/usr/bin/env bash
# =============================================================================
# Nuxel — strict artifact verifier (CI gate)
#
# Asserts that a device's build actually produced real, non-fabricated,
# structurally-valid artifacts. The release workflow runs this AFTER the image
# build and BEFORE packaging, so a job can never go green (and a release can
# never be published) when the kernel / initramfs / boot image / rootfs are
# missing or are not what they claim to be.
#
# This is deliberately FAIL-CLOSED:
#   * non-empty files (not just "exists");
#   * boot images must carry a real kernel + ramdisk + dtb (header sizes > 0);
#   * rootfs images must be valid ext4 AND contain the expected payload
#     (device configs + the Nuxel userspace core), so an empty/thin image that
#     merely has an ext4 magic number can never pass;
#   * rootfs images must carry the boot splash: the boot-animation MP4 and the
#     generated Plymouth theme (nuxel.plymouth + frame PNGs). This is the exact
#     content that went missing in CI (no ffmpeg -> theme step silently
#     skipped -> a ~20 MB rootfs instead of the ~60 MB local build);
#   * the s10plus BOOT image must be the A25 one: a RAW arm64 Image (never
#     Image.gz — S-Boot executes a gzip payload as code) with the initramfs
#     EMBEDDED (the bootloader never fills the initrd memory it advertises), plus
#     the merged board DTB. tools/s10plus/verify-a25-boot.py is the gate, and it
#     also proves the embedded archive is byte-identical to the archive the build
#     just produced;
#   * the s10plus rootfs is the Fedora 43 ARM64 phone userspace (built by
#     images/s10plus/build-phone-rootfs-fedora.sh), verified with
#     tools/s10plus/verify-fedora-phone-rootfs.py — the shared Plymouth/Flatpak
#     rootfs is intentionally disabled for s10plus;
#   * the s10plus U-Boot image is required only when the mainline set is
#     requested (NUXEL_S10PLUS_UBOOT=1) — matching images/s10plus/build.sh.
#
# Usage:
#   tools/verify-artifacts.sh --device g7power
#   tools/verify-artifacts.sh --device beyond2lte
#   NUXEL_S10PLUS_UBOOT=1 tools/verify-artifacts.sh --device beyond2lte
#
# Exit code: 0 = every required artifact present + valid; 1 = at least one
#            check failed (details printed with ::error:: for GitHub Actions).
# =============================================================================
set -euo pipefail

NUXEL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEVICE=""
FAIL=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --device) DEVICE="$2"; shift 2 ;;
        -h|--help) sed -n '2,26p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "Unknown: $1" >&2; exit 2 ;;
    esac
done
[ -n "${DEVICE}" ] || { echo "ERROR: --device is required" >&2; exit 2; }

_fail() { echo "::error::$*"; FAIL=1; }
_ok()   { echo "  [ok]   $*"; }

# require a non-empty regular file
_require() {
    local f="$1" label="${2:-$1}"
    if [ ! -s "${f}" ]; then
        _fail "missing/empty artifact: ${label} (${f})"
        return 1
    fi
    _ok "${label} ($(du -h "${f}" | awk '{print $1}'))"
}

# require a file whose first bytes at OFFSET match HEXBYTES (space separated)
_require_magic() {
    local f="$1" offset="$2" want="$3" label="$4"
    [ -s "${f}" ] || { _fail "missing artifact: ${label} (${f})"; return 1; }
    local got nwant
    nwant="$(printf '%s\n' ${want} | wc -l | tr -d ' ')"
    got="$(od -A n -t x1 -j "${offset}" -N "${nwant}" "${f}" 2>/dev/null | tr -s ' \n' ' ' | sed -e 's/^ *//' -e 's/ *$//')"
    if [ "${got}" != "${want}" ]; then
        _fail "${label}: magic mismatch (want '${want}' at ${offset}, got '${got}')"
        return 1
    fi
    _ok "${label} (magic ok)"
}

# read a little-endian u32 at byte OFFSET
_u32() { od -A n -t u4 -j "$2" -N 4 "$1" 2>/dev/null | tr -d ' \n'; }

# require an Android legacy boot image (v1) that actually carries a kernel,
# a ramdisk and a device tree — an empty/placeholder header must not pass.
_require_boot_image() {
    local f="$1" label="$2"
    [ -s "${f}" ] || { _fail "missing artifact: ${label} (${f})"; return 1; }
    _require_magic "${f}" 0 "41 4e 44 52 4f 49 44 21" "${label} (ANDROID!)" || return 1
    local k ram d
    k="$(_u32 "${f}" 8)"; ram="$(_u32 "${f}" 16)"; d="$(_u32 "${f}" 40)"
    if [ -z "${k}" ] || [ "${k}" -le 0 ] 2>/dev/null; then
        _fail "${label}: boot header kernel_size is empty/zero"; return 1
    fi
    if [ -z "${ram}" ] || [ "${ram}" -le 0 ] 2>/dev/null; then
        _fail "${label}: boot header ramdisk_size is empty/zero"; return 1
    fi
    if [ -z "${d}" ] || [ "${d}" -le 0 ] 2>/dev/null; then
        _fail "${label}: boot header dt_size is empty/zero"; return 1
    fi
    _ok "${label} (boot header kernel=${k}B ramdisk=${ram}B dt=${d}B)"
}

# require a gzip'd arm64 Image (decompresses, ARM64 header magic 0x644d5241)
_require_arm64_image() {
    local f="$1" label="$2"
    [ -s "${f}" ] || { _fail "missing kernel image: ${label} (${f})"; return 1; }
    gzip -t "${f}" 2>/dev/null || { _fail "${label}: not a valid gzip stream"; return 1; }
    local magic
    # Trim both ends: BSD od pads with spaces on both sides, GNU od on the left.
    magic="$(gunzip -c "${f}" 2>/dev/null | od -A n -t x1 -j 56 -N 4 | tr -s ' \n' ' ' | sed -e 's/^ *//' -e 's/ *$//' || true)"
    # ARM64 Image magic = 0x644d5241 -> LE bytes 41 52 4d 64
    if [ "${magic}" != "41 52 4d 64" ]; then
        _fail "${label}: not an ARM64 Linux Image (magic@56='${magic}')"
        return 1
    fi
    _ok "${label} (gzip + arm64 Image)"
}

# require an ext4 image that contains PATH (file or dir). Uses debugfs so we
# verify the *contents*, not just the filesystem magic.
_require_ext4_path() {
    local f="$1" path="$2" label="$3"
    [ -s "${f}" ] || { _fail "missing artifact: ${label} (${f})"; return 1; }
    if ! command -v debugfs >/dev/null 2>&1; then
        _fail "debugfs is required to verify rootfs content (${label}); install e2fsprogs"
        return 1
    fi
    if debugfs -R "stat ${path}" "${f}" 2>/dev/null | grep -q 'Inode:'; then
        _ok "${label}: ${path} present"
    else
        _fail "${label}: expected payload ${path} is missing from the image"
    fi
}

# require an ext4 image whose PATH exists and is at least MIN bytes. Guards
# against a placeholder/missing payload (e.g. an empty boot animation) passing.
_require_ext4_size_ge() {
    local f="$1" path="$2" min="$3" label="$4"
    [ -s "${f}" ] || { _fail "missing artifact: ${label} (${f})"; return 1; }
    if ! command -v debugfs >/dev/null 2>&1; then
        _fail "debugfs is required to verify rootfs content (${label}); install e2fsprogs"
        return 1
    fi
    local sz
    sz="$(debugfs -R "stat ${path}" "${f}" 2>/dev/null \
        | sed -n 's/.*Size: \([0-9][0-9]*\).*/\1/p' | head -1)"
    if [ -z "${sz}" ]; then
        _fail "${label}: expected payload ${path} is missing from the image"
        return 1
    fi
    if [ "${sz}" -lt "${min}" ] 2>/dev/null; then
        _fail "${label}: ${path} is only ${sz} bytes (< ${min}) — payload not populated"
        return 1
    fi
    _ok "${label}: ${path} present (${sz} bytes >= ${min})"
}

# require the A25 BOOT contract through the dedicated verifier (fail-closed).
_require_a25_boot() {
    local out="$1"
    local img="${out}/nuxel-beyond2lte-boot.img"
    local ker="${out}/Image-A25"
    local cpio="${out}/initramfs-A25.cpio"
    [ -s "${img}" ]  || { _fail "missing A25 boot image: ${img}"; return 1; }
    [ -s "${ker}" ]  || { _fail "missing A25 raw kernel Image: ${ker}"; return 1; }
    [ -s "${cpio}" ] || { _fail "missing A25 initramfs archive: ${cpio}"; return 1; }
    if python3 "${NUXEL_ROOT}/tools/s10plus/verify-a25-boot.py" \
            --device beyond2lte \
            --boot-image "${img}" --kernel "${ker}" --initramfs "${cpio}" \
            --partition-bytes "${NUXEL_BOOT_PARTITION_BYTES:-57671680}" --quiet; then
        _ok "nuxel-beyond2lte-boot.img: A25 contract verified (raw Image, embedded initramfs, merged DTB)"
    else
        _fail "nuxel-beyond2lte-boot.img: A25 contract verification FAILED (see the verifier output above)"
    fi
}

[ "$DEVICE" != s10plus ] || DEVICE=beyond2lte
[ "$DEVICE" != beyond1lte ] || DEVICE=beyond1ltexx
KDIR="$DEVICE"
[ "$DEVICE" != beyond2lte ] || KDIR=s10plus
KOUT="${NUXEL_ROOT}/kernel/${KDIR}/.build/out"
OUT="${NUXEL_ROOT}/build/out/${DEVICE}"

echo "== Verifying Nuxel ${DEVICE} artifacts =="

case "${DEVICE}" in
    g7power)
        _require_arm64_image "${KOUT}/arch/arm64/boot/Image.gz" "kernel Image.gz"
        _require_magic "${KOUT}/arch/arm64/boot/dts/qcom/sdm632-motorola-ocean.dtb" 0 "d0 0d fe ed" "ocean DTB"
        _require_boot_image "${OUT}/nuxel-ocean-boot.img" "nuxel-ocean-boot.img"
        _require_boot_image "${OUT}/lk2nd.img" "lk2nd.img"
        _require_magic "${OUT}/nuxel-ocean-rootfs.img" 1080 "53 ef" "nuxel-ocean-rootfs.img (ext4)"
        _require_ext4_path "${OUT}/nuxel-ocean-rootfs.img" "/etc/nuxel/device/g7power" "nuxel-ocean-rootfs.img"
        _require_ext4_path "${OUT}/nuxel-ocean-rootfs.img" "/etc/nuxel/nuxel-ocean.conf" "nuxel-ocean-rootfs.img"
        _require_ext4_path "${OUT}/nuxel-ocean-rootfs.img" "/usr/bin/nuxel-bridge" "nuxel-ocean-rootfs.img (userspace)"
        _require_ext4_size_ge "${OUT}/nuxel-ocean-rootfs.img" "/usr/share/nuxel/boot/nuxel-boot-animation.mp4" 1000000 "nuxel-ocean-rootfs.img (boot animation)"
        _require_ext4_path "${OUT}/nuxel-ocean-rootfs.img" "/usr/share/plymouth/themes/nuxel/nuxel.plymouth" "nuxel-ocean-rootfs.img (plymouth theme)"
        _require_ext4_path "${OUT}/nuxel-ocean-rootfs.img" "/usr/share/plymouth/themes/nuxel/frame-0001.png" "nuxel-ocean-rootfs.img (plymouth frames)"
        ;;
    beyond1ltexx)
        python3 "$NUXEL_ROOT/tools/exynos9820/beyond1.py" verify || _fail "SM-G973F candidate validation failed"
        python3 "$NUXEL_ROOT/tools/s10plus/verify-kernel-config.py" --config "$KOUT/.config" --quiet || _fail "kernel capabilities"
        (cd "$NUXEL_ROOT/release/s10plus/gpu" && sha256sum --strict -c SHA256SUMS) || _fail "GPU input integrity"
        ;;
    beyond2lte)
        _require_magic "${KOUT}/arch/arm64/boot/dts/samsung/exynos9820-beyond2lte.dtb" 0 "d0 0d fe ed" "beyond2lte merged board DTB"
        # The deliverable BOOT image is the A25 image: raw arm64 Image with the
        # initramfs embedded (NOT Image.gz, NOT a container-only ramdisk).
        _require_a25_boot "${OUT}"
        # The S10+ deliverable rootfs is the Fedora 43 ARM64 phone userspace
        # (real Python/systemd/Phosh/Phoc RPM binaries), built by
        # images/s10plus/build-phone-rootfs-fedora.sh. The shared
        # Plymouth/Flatpak/OpenRC rootfs is intentionally disabled for s10plus
        # (see images/s10plus/build.sh), so this verifies the Fedora image's
        # contents — never a thin skeleton — and then runs the strict S10+
        # userspace verifier against the ext4 image.
        s10_rootfs=""
        for s10_cand in "${OUT}"/nuxel-beyond2lte-rootfs-fedora-phone*.img; do
            [ -s "${s10_cand}" ] || continue
            s10_rootfs="${s10_cand}"
            break
        done
        if [ -z "${s10_rootfs}" ]; then
            _fail "missing S10+ Fedora phone rootfs: ${OUT}/nuxel-beyond2lte-rootfs-fedora-phone*.img"
        else
            s10_label="$(basename "${s10_rootfs}")"
            _require_magic "${s10_rootfs}" 1080 "53 ef" "${s10_label} (ext4)"
            _require_ext4_path "${s10_rootfs}" "/etc/nuxel/phone-runtime-status" "${s10_label} (runtime status)"
            _require_ext4_path "${s10_rootfs}" "/etc/nuxel/nuxel-beyond2lte.conf" "${s10_label} (device config)"
            _require_ext4_path "${s10_rootfs}" "/usr/share/nuxel/nuxel-home/index.html" "${s10_label} (Nuxel Home)"
            _require_ext4_path "${s10_rootfs}" "/usr/lib/systemd/systemd" "${s10_label} (Fedora systemd)"
            if command -v python3 >/dev/null 2>&1; then
                if python3 "${NUXEL_ROOT}/tools/s10plus/verify-fedora-phone-rootfs.py" --ext4 "${s10_rootfs}"; then
                    _ok "${s10_label}: Fedora ARM64 phone runtime verifier passed"
                else
                    _fail "${s10_label}: Fedora ARM64 phone runtime verifier FAILED"
                fi
            else
                _fail "python3 is required to run tools/s10plus/verify-fedora-phone-rootfs.py (${s10_label})"
            fi
        fi
        # The live userspace delta is generated from the same checkout and
        # ships inside the device archive. Its manifest must match the exact
        # bytes in build/out so a release can reproduce the phone userspace.
        live_payload=""
        for cand in "${OUT}"/nuxel-*-live-userspace.tar.gz; do
            [ -s "${cand}" ] || continue
            live_payload="${cand}"
            break
        done
        if [ -z "${live_payload}" ]; then
            _fail "missing live userspace payload: ${OUT}/nuxel-*-live-userspace.tar.gz"
        elif python3 "${NUXEL_ROOT}/tools/s10plus/a43/verify-live.py" "${live_payload}"; then
            _ok "$(basename "${live_payload}"): hash manifest and required A44 files verified"
        else
            _fail "$(basename "${live_payload}"): live userspace payload verification FAILED"
        fi
        # Fail-closed kernel capability parity: the built .config must carry the
        # kbase/UDMABUF/userns/NFC set read back from the running handset.
        if [ -s "${KOUT}/.config" ]; then
            if python3 "${NUXEL_ROOT}/tools/s10plus/verify-kernel-config.py" \
                    --config "${KOUT}/.config" --quiet; then
                _ok "kernel .config: live S10+ capability parity"
            else
                _fail "kernel .config is not the capability set running on the handset"
            fi
        else
            _fail "missing built kernel config: ${KOUT}/.config"
        fi
        # The pinned kbase GPU userspace is a release input, so its bytes must
        # still be the ones recorded from the phone.
        if [ -f "${NUXEL_ROOT}/release/s10plus/gpu/SHA256SUMS" ]; then
            if ( cd "${NUXEL_ROOT}/release/s10plus/gpu" && \
                 { sha256sum -c SHA256SUMS >/dev/null 2>&1 || shasum -a 256 -c SHA256SUMS >/dev/null 2>&1; } ); then
                _ok "release/s10plus/gpu: kbase Mesa/wlroots hashes match the capture"
            else
                _fail "release/s10plus/gpu does not match its SHA256SUMS (not the phone's GPU set)"
            fi
        else
            _fail "missing release/s10plus/gpu/SHA256SUMS (kbase GPU release input)"
        fi
        if [ "${NUXEL_S10PLUS_UBOOT:-0}" = "1" ]; then
            _require_boot_image "${OUT}/u-boot-beyond2lte.img" "u-boot-beyond2lte.img (mainline set)"
        fi
        ;;
    *)
        echo "ERROR: unknown device '${DEVICE}'" >&2; exit 2 ;;
esac

if [ "${FAIL}" -ne 0 ]; then
    echo "== ${DEVICE}: ARTIFACT VERIFICATION FAILED =="
    exit 1
fi
echo "== ${DEVICE}: all required artifacts present and valid =="
