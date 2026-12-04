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
  (dummy /dev/dri/renderD128 for WebKit drmMainDevice probe).
- Stage 03 (evidence): confirmed WebKit kbase context grows unboundedly
  (32k->46k pages idle); bounded-cache fix needed.
- Stage 07 (kernel build): BUILT on-device (EXIT 0, 4.14.253-g73727632c863-dirty #3).
  VGEM=y + SND_EXYNOS_USB_AUDIO=y restored (tree was missing it vs running,
  would have regressed USB-C audio). Config diff vs running = exactly
  CONFIG_DRM_VGEM=y. BOOT candidate packed + verified (sha256 9b89046d…).
  -> KERNEL-BUILD-CHECKPOINT.md

## IN PROGRESS
- Stage 07 flash/verify: candidate BOOT image ready at
  /root/perf18d/nuxel-vgem-candidate-boot.img (46M). Recovery verified
  (sda14 readback sha256 == host backup == da02faee…). Flash via TWRP/heimdall
  is PENDING the mandatory TWRP agreement.

## NEXT (ordered)
1. Flash candidate (TWRP VolUp+Bixby+Power, dd to sda14, or heimdall --BOOT via
   Download Mode), readback-verify, normal reboot.
2. Verify: new boot ID, kernel identity #3, /dev/dri/renderD128 present,
   EXYNOS_DPU20 still owns panel, EGL still initializes, drmMainDevice() resolves.
3. Re-run nuxel-drm-main-device-probe + nuxel-kbase-egl-probe.
4. Then Stage 04 (native DECON output backend / bounded watchdog-safe present
   path) + Stage 08 (sync) + Stage 03 (WebKit memory bound).

## BLOCKERS / RISKS
- macOS-side kernel source symlink (.build/src -> /Volumes/kernelbuild/src) is
  BROKEN and the macOS filesystem is case-insensitive (header pollution). Use
  the on-device Linux tree instead (done for this build).
- Flashing requires careful TWRP entry + rollback; do NOT run the zero-copy
  presenter against the production session until the kernel + allocator fixes
  land (watchdog risk).

## DEVICE STATE (safe, known-good)
- Kernel 4.14.253-gf7194c1d15ed-dirty active, CPU bridge nuxel-wl-fb, phoc,
  0 failed systemd units.
- Rollback verified: /usr/local/bin/nuxel-perf18c-rollback.sh + boot image
  backup release/s10plus/nuxel-installed-s10plus-boot.img.gz (sha256 match).
