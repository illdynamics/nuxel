# PERF18D — VGEM Kernel Build Checkpoint (Stage 07 DONE)

Date: 2026-12-04 ~21:10 CET

## Result: kernel BUILT successfully (EXIT 0), BOOT candidate packed + verified.

## What was built
- On-device native tree: /root/usbc-kernel-candidate (HEAD 73727632c863,
  pinned f7194c1d15ed is ancestor; tree already carries the baseline patch
  series 0001-0025 + post-0025/pre-0028 as commits).
- Toolchain: native gcc 15.3.1 (Red Hat), 8 cores, -j6 (bounded for thermals).
- Command: make ARCH=arm64 CROSS_COMPILE= -j6 Image.gz dtbs, with the
  standard -Wno-error KCFLAGS relaxations already baked into the dirty tree.
- Result: vmlinux (295M), Image (44M), Image.gz (16M), exynos9820.dtb.
  Version: 4.14.253-g73727632c863-dirty #3 SMP PREEMPT.

## Config delta (verified byte-identical to running kernel otherwise)
- CONFIG_DRM_VGEM=y  (added — Stage 05 render-node prerequisite)
- CONFIG_SND_EXYNOS_USB_AUDIO=y  (RESTORED: the tree .config was missing this
  vs the running kernel; without it the rebuild would have REGRESSED USB-C
  audio. Caught by diffing tree .config against /proc/config.gz.)
- Diff vs running /proc/config.gz = exactly ONE added line: CONFIG_DRM_VGEM=y.

## Gotchas handled
- The tree .config lacked CONFIG_SND_EXYNOS_USB_AUDIO (running kernel has it).
  Must NOT build from tree .config as-is or USB-C audio regresses.
- CONFIG_DRM_EXYNOS stays NOT set (avoids panel steal). EXYNOS_DPU20 stays =y.
- VGEM driver (drivers/gpu/drm/vgem/) present in this vendor tree and DOES
  register a render node (DRM_RENDER_ALLOW on fence ioctls, drm_dev_register
  with flags 0 -> /dev/dri/renderD128). Not upstream-identical, but render-node
  capable. This is memory-sharing only; NOT a Mali render driver.

## BOOT image produced
- Candidate: /root/perf18d/nuxel-vgem-candidate-boot.img (46M)
  sha256 9b89046d9eda90bc5a091aef50ce5c83fae72a52e567ba49ee33456df8b3c44e
- Kernel payload = raw uncompressed Image (S-Boot executes it as code; gzip is
  rejected). kernel_addr 0x10008000, ramdisk 0x11000000, tags 0x10000100,
  page 2048, header v1, ramdisk 2424832 (unchanged from current boot).
- Repacked on-device with mkbootimg (AOSP python) using the same addresses +
  cmdline read back from the current sda14 boot.

## Recovery verified (before any flash)
- Current BOOT (sda14) readback sha256:
  da02faee926fd2fa721de841244e192290c94589502937fe554c570ae313d920
- Host backup release/s10plus/nuxel-installed-s10plus-boot.img.gz decompresses
  to EXACTLY the same sha256 / 57671680 bytes. MATCH confirmed.
- On-device rollback: /usr/local/bin/nuxel-perf18c-rollback.sh (restores CPU
  bridge userspace; does not touch kernel/partitions).
- 0 failed systemd units at capture. Device in known-good CPU-bridge state.

## NEXT (still pending — not yet done)
- Flash candidate: enter TWRP (Vol Up + Bixby + Power), dd to sda14, or
  heimdall --BOOT via Download Mode. Mandatory TWRP agreement (§4).
- Verify: new boot, /dev/dri/renderD128 present, EXYNOS_DPU20 still owns panel,
  EGL still initializes, drmMainDevice() resolves.
- Then Stage 04/06 (DECON backend / allocator fix) + Stage 08 (sync)
  + Stage 03 (WebKit memory bound).
