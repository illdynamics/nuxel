#!/bin/bash
#==============================================================================
# Nuxel — Reproducible CI kernel-build job (cross-compile, no flashing)
#
# Builds the Nuxel kernel for Google Pixel 10 Pro XL (mustang, Tensor G5) using
# an aarch64 cross-toolchain. This is a CI/verification job: it compiles the
# kernel far enough to surface real build errors and stores the boot artifacts
# (arch/arm64/boot/Image[.gz]) but does NOT flash or boot on physical hardware.
#
# Requirements (installed on the CI runner, not provided by this script):
#   * gcc-aarch64-linux-gnu (GNU AArch64 cross toolchain), or an equivalent
#     toolchain whose compilers are prefixed `aarch64-linux-gnu-`.
#   * A reasonably-provisioned runner (>= 8 GB RAM, >= 4 cores recommended).
#   * `git`, `make`, `python3` (for kconfig) and standard build tools.
#
# Verified source:
#   The canonical Google gs device-kernel repo resolves at
#     https://android.googlesource.com/kernel/gs
#   The canonical branch `android-gs-mustang-6.12` is NOT yet public on any
#   android.googlesource.com repo (checked 2026-08-11). Override KERNEL_REPO /
#   KERNEL_BRANCH to point at the published vendor tree when available, the
#   same way images/build.sh does.
#
# This job is intended to be invoked by the CI pipeline (see ci/*.sh). It
# never touches hardware.
#==============================================================================

set -euo pipefail

NUXEL_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK_DIR="${NUXEL_KERNEL_WORK_DIR:-${NUXEL_ROOT}/build/kernel-ci}"
ARTIFACT_DIR="${NUXEL_KERNEL_ARTIFACT_DIR:-${NUXEL_ROOT}/build/kernel-ci-artifacts}"

# Configurable via environment; defaults match images/build.sh.
KERNEL_REPO="${KERNEL_REPO:-https://android.googlesource.com/kernel/gs}"
KERNEL_BRANCH="${KERNEL_BRANCH:-android-gs-mustang-6.12}"
KERNEL_DEFCONFIG="${KERNEL_DEFCONFIG:-gs501_defconfig}"

# Cross-compile toolchain.
CROSS_COMPILE="${CROSS_COMPILE:-aarch64-linux-gnu-}"
ARCH="${ARCH:-arm64}"
JOBS="${JOBS:-$(nproc 2>/dev/null || echo 4)}"

log_info()  { echo -e "[INFO]  $*"; }
log_ok()    { echo -e "[OK]    $*"; }
log_step()  { echo -e "\n=== $* ==="; }

main() {
    log_step "Kernel cross-compile CI job"
    log_info "repo:    ${KERNEL_REPO}"
    log_info "branch:  ${KERNEL_BRANCH}"
    log_info "defconfig: ${KERNEL_DEFCONFIG}"
    log_info "arch:    ${ARCH}, cross: ${CROSS_COMPILE}, jobs: ${JOBS}"

    # 0. Toolchain preflight
    if ! command -v "${CROSS_COMPILE}gcc" >/dev/null 2>&1; then
        echo "ERROR: cross compiler '${CROSS_COMPILE}gcc' not found." >&2
        echo "Install e.g. Debian/Ubuntu package 'gcc-aarch64-linux-gnu' or" >&2
        echo "equivalently provide a toolchain prefixed 'aarch64-linux-gnu-'." >&2
        exit 1
    fi

    mkdir -p "$WORK_DIR" "$ARTIFACT_DIR"

    # 1. Clone (or reuse) the kernel source at the verified branch.
    if [ ! -d "$WORK_DIR/.git" ]; then
        log_step "Cloning kernel source"
        git clone --depth 1 --single-branch \
            -b "$KERNEL_BRANCH" \
            "$KERNEL_REPO" "$WORK_DIR"
    else
        log_info "Reusing existing kernel tree at ${WORK_DIR}"
    fi
    cd "$WORK_DIR"

    # 2. Apply Nuxel patches.
    log_step "Applying Nuxel kernel patches"
    if [ -d "${NUXEL_ROOT}/kernel/patches" ]; then
        for patch in "${NUXEL_ROOT}/kernel/patches"/*.patch; do
            [ -f "$patch" ] || continue
            log_info "applying ${patch}"
            patch -p1 --forward --batch < "$patch" 2>/dev/null
        done
    fi

    # 3. Clean and generate the base vendor defconfig.
    log_step "Generating ${KERNEL_DEFCONFIG}"
    make ARCH="$ARCH" CROSS_COMPILE="$CROSS_COMPILE" mrproper
    make ARCH="$ARCH" CROSS_COMPILE="$CROSS_COMPILE" "$KERNEL_DEFCONFIG"

    # 4. Merge the Nuxel defconfig (same method as images/build.sh): copy
    #    kernel/defconfig on top and re-run olddefconfig so the NUXEL symbols
    #    (backed by the Kconfig entries in kernel/patches/0001) are retained.
    log_step "Merging Nuxel defconfig additions"
    cp "${NUXEL_ROOT}/kernel/defconfig" "arch/${ARCH}/configs/nuxel_defconfig"
    cat "arch/${ARCH}/configs/${KERNEL_DEFCONFIG}" \
        >> "arch/${ARCH}/configs/nuxel_defconfig"
    make ARCH="$ARCH" CROSS_COMPILE="$CROSS_COMPILE" nuxel_defconfig

    # 5. Verify the NUXEL Kconfig symbols survived olddefconfig. If the 0001
    #    patch (Kconfig/Makefile stubs) failed to apply, olddefconfig would
    #    silently strip CONFIG_NUXEL*, so fail loudly if any is missing.
    log_step "Verifying NUXEL symbols retained in .config"
    for sym in CONFIG_NUXEL CONFIG_NUXEL_PHONE CONFIG_NUXEL_BOOT_PARAM; do
        if ! grep -q "^${sym}=y" .config; then
            echo "ERROR: ${sym} not set to 'y' in .config (patch may have failed to apply)." >&2
            echo "       The NUXEL Kconfig entry does not exist, so olddefconfig stripped it." >&2
            exit 1
        fi
        log_ok "${sym}=y present in .config"
    done

    # 6. Compile the kernel image (surfaces real compile errors in the
    #    changed subsystems). Full parallel build is accepted; we build at least
    #    arch/arm64/boot/Image.
    log_step "Building kernel image (this may take a while)"
    make ARCH="$ARCH" CROSS_COMPILE="$CROSS_COMPILE" \
        -j"$JOBS" arch/arm64/boot/Image

    # 7. Store boot artifacts.
    log_step "Storing boot artifacts"
    local src=""
    for candidate in \
        "arch/${ARCH}/boot/Image.gz" \
        "arch/${ARCH}/boot/Image"; do
        if [ -f "$candidate" ]; then
            src="$candidate"
            break
        fi
    done
    if [ -z "$src" ]; then
        echo "ERROR: expected kernel boot image not produced." >&2
        exit 1
    fi
    cp "$src" "$ARTIFACT_DIR/" 2>/dev/null || true
    # Optionally gzip the raw Image for convenience/`Image.gz` artifact parity.
    if [ -f "arch/${ARCH}/boot/Image" ] && \
       [ ! -f "arch/${ARCH}/boot/Image.gz" ] && command -v gzip >/dev/null 2>&1; then
        gzip -c "arch/${ARCH}/boot/Image" > "$ARTIFACT_DIR/Image.gz"
    fi
    log_ok "Kernel build artifacts stored in: ${ARTIFACT_DIR}"
    ls -la "$ARTIFACT_DIR"

    log_ok "Kernel CI build completed (no hardware was flashed or booted)."
}

main "$@"
