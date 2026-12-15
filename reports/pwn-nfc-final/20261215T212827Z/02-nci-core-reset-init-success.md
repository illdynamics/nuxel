# PWN NFC FINAL — NCI CORE_RESET / CORE_INIT now succeed on real hardware

## Iteration 1 (wake-line fix, boot c816a7c5...)
Flash: boot c816a7c5... (see 01-wake-fix-build-flash.md). Booted safe (kernel #4).
Enable:
  s3fwrn5_i2c 7-0027: NUXEL nci rx: 40 00 03 00 10 01   (CORE_RESET_RSP, status 00)
  s3fwrn5_i2c 7-0027: NUXEL nci rx: 40 01 14 00 02 0e 02 00 03 01 02 03 02 2e 04 ff  (CORE_INIT_RSP, status 00)
  nfc nfc0: NCI mode entered; sending CORE_RESET
  ... then CORE_RESET attempt 1/5 failed: -110 (post_setup).

Finding: s3fwrn5_nci_post_setup() calls s3fwrn5_session_begin() which
power_cycles the part (VEN=1 rail off, FIRM=0, mode COLD) and raises hold;
with hold>0 set_mode() only toggles FIRM and never brings VEN low again.
post_setup then sends its CORE_RESET to an UNPOWERED part -> -110.

## Iteration 2 (post_setup re-power fix, patch 0033, boot 429386ff...)
New patch kernel/s10plus/patches/0033-nuxel-s3nrn82-nci-wake-and-reinit.patch:
 - i2c.c: s3fwrn5_i2c_set_wake() drives FIRM/wake for board_pins (same as
   mainline s3fwrn5_nci_open + Samsung SEC_NFC_WAKEUP).
 - core.c: post_setup, no firmware download path: power-cycle into NCI via
   the vendor sequence (COLD -> NCI: VEN off, VEN on with FIRM low, wake FIRM
   high) then CORE_RESET (5x retry) + CORE_INIT; session hold only when
   force_fw_update.
Build: Image a5fff00720ad175659245ec0ddff895b1fa78259b4782e9b0193db8f57a9cfde
Boot image: 429386ffd238ca0a3283fda7ac4c37ecc4671fc6079ee659d75935b82aefae0f
  (57,671,680 bytes; header/ramdisk/dtb identical to golden; kernel-only diff)
Flash (TWRP adb, R58M75KDB2X):
  pre boot c816a7c5... / recovery 4cc71d62...
  dd ... of=/dev/block/by-name/boot bs=4096 -> 14080+0, DD_EXIT=0
  post boot 429386ff... == image; recovery 4cc71d62... unchanged

## Live result after boot (kernel #5 SMP PREEMPT Dec 15 22:34:47 2026)
  /usr/libexec/nuxel/nuxel-nfc enable  -> success True state READY
  dmesg:
   [62.801] NUXEL nci rx: 40 00 03 00 10 01                       CORE_RESET_RSP status=0
   [62.803] NUXEL nci rx: 40 01 14 00 02 0e 02 00 03 01 02 03 02 2e 04 ff  CORE_INIT_RSP status=0
   [62.947] nfc nfc0: NCI mode entered; sending CORE_RESET
   [62.958] NUXEL nci rx: 40 00 03 00 10 01                       CORE_RESET_RSP (post_setup) status=0
   [62.960] NUXEL nci rx: 40 01 14 00 ...                         CORE_INIT_RSP (post_setup) status=0
   [62.962] NUXEL nci rx: 41 00 01 00                             RF discovery response status=0
   [63.424] NUXEL nci rx: 41 03 01 00                             status=0
   [63.424] NUXEL nci rx: 6f 3f 01 81/82/83 (proprietary NTF, "unsupported ntf opcode 0xf3f" - logged, harmless)
  daemon state: {"state": "READY", "enabled": true, "kernel_nci": true}
  scan --timeout 8 -> NO_TAG (no tag/pixel was present at the time)
  disable -> RF deactivate rsp 41 06 01 00; enable again -> same successful init.

## Classification
- Kernel wake + reinit fix: SOURCE VERIFIED + BUILT + DEPLOYED (boot 429386ff) + PROVED_LIVE.
- NCI CORE_RESET / CORE_INIT: PROVED_LIVE (real controller responses, status 0).
- RF discovery: command accepted (status 0); physical target discovery NOT YET TESTED.
