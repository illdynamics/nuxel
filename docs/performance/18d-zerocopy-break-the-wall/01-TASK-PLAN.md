# PERF18D — Structured Engineering Task Plan

Status log (latest first). Each stage maps to the mission's numbered stages.

## DONE
- Stage 01 (root cause investigation): refuted 42MB myth, mapped kbase import
  failure surface, reproduced watchdog-panic/reboot, corrected DRM-is-not-set
  claim. -> ROOT-CAUSE-EGL-BAD-ALLOC.md + 00-WORKING-STATE.md.
- Stage 02 (allocator evaluation): established LINEAR udmabuf import is
  metadata-lazy (does not map pages until render), kbase import collapses all
  failures to -ENOMEM.
- Stage 05 (first step): enabled CONFIG_DRM_VGEM in nuxel-drm-kbase.fragment
  (dummy /dev/dri/renderD128 for WebKit drmMainDevice probe). NOT yet built/f
  lashed.
- Stage 03 (evidence): confirmed WebKit kbase context grows unboundedly
  (32k->46k pages idle); bounded-cache fix needed.

## DONE
- Stage 07 (kernel build): BUILT on-device (EXIT 0, 4.14.253-g73727632c863-dirty #3).
  VGEM=y + SND_EXYNOS_USB_AUDIO=y restored (tree was missing it vs running).
  Config diff vs running = exactly CONFIG_DRM_VGEM=y. BOOT candidate packed + verified.
  -> KERNEL-BUILD-CHECKPOINT.md

## IN PROGRESS
- Stage 07 kernel build: on-device native kernel tree exists at
  /root/usbc-kernel-candidate (git HEAD 73727632, pinned f7194c1d15ed is an
  ancestor) and /root/kbuild/kernel (build output). Need a clean tree at the
  EXACT pinned commit f7194c1d15ed with the repo patches + nuxel-drm-kbase
  fragment (now with VGEM), then `make Image.gz dtbs`.

## NEXT (ordered)
1. Re-checkout a clean kernel tree at f7194c1d15ed (case-sensitive Linux fs,
   on-device), apply kernel/s10plus/patches/*.patch, apply
   configs/nuxel-drm-kbase.fragment, build Image.gz + beyond2lte dtb.
2. Inspect flash tooling: heimdall (BOOT) or TWRP adb+dd. Confirm BOOT = sda14
   per PERF18B, verify size/checksum, resolve ramdisk/AVB handling.
3. Flash candidate (mandatory TWRP agreement), reboot, verify kernel identity +
   boot ID + /dev/dri/renderD128 appears + EXYNOS_DPU20 still owns panel.
4. Re-run nuxel-drm-main-device-probe + nuxel-kbase-egl-probe to confirm
   drmMainDevice() now returns a render node and EGL still initializes.
5. Then Stage 04 (native DECON output backend or bounded watchdog-safe present
   path) + Stage 08 (sync) + Stage 03 (WebKit memory bound).

## BLOCKERS / RISKS
- macOS-side kernel source symlink (.build/src -> /Volumes/kernelbuild/src) is
  BROKEN and the macOS filesystem is case-insensitive (header pollution). Use
  the on-device Linux tree instead, or a fresh case-sensitive checkout.
- Kernel build with GCC 15.2.0 on 4.14.253 requires the -Wno-error relaxations
  the wrapper already provides.
- Flashing requires careful TWRP entry + rollback; do NOT run the zero-copy
  presenter against the production session in the meantime (watchdog risk).

## DEVICE STATE (safe, known-good)
- Kernel 4.14.253-gf7194c1d15ed-dirty, CPU bridge nuxel-wl-fb active, phoc
  active, nuxel-present inactive, 0 failed systemd units.
- Rollback verified: /usr/local/bin/nuxel-perf18c-rollback.sh + boot image
  backup at release/s10plus/nuxel-installed-s10plus-boot.img.gz.
