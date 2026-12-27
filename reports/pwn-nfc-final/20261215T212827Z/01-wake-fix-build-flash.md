# PWN NFC FINAL — wake-line fix: build, flash, verification

## Change
kernel/s10plus/patches/0007-nuxel-sec-nfc-nci-transport.patch (+ .build/src applied):
s3fwrn5_i2c_set_wake() no longer no-ops for board_pins; it drives gpio_fw_wake
(FIRM/wake) like mainline s3fwrn5_nci_open() and Samsung sec_nfc SEC_NFC_WAKEUP.

## Build
- Applied source: kernel/s10plus/.build/src (HEAD f7194c1d15ed, pre-patched tree)
- make O=... Image.gz dtbs -j8 -> EXIT=0 (/tmp/nfc-wake-build.log)
- Image sha256: 213dd637d90900c00701d9f24af70f3a01853ce8004bc67255745dd96bf2ab12
- Image.gz sha256: 00a6551740c30d24c7e6101ec3c5e7eaa4465b3621d47bceaeee80ca4cfe7fe7
- patch 0007 i2c.c hunk dry-run applies cleanly to clean upstream HEAD (patch --dry-run)

## Boot image (pack-boot-v1.sh, golden ramdisk + golden DTB + new Image)
- /tmp/nuxel-nfc-wake-boot.img
- sha256: c816a7c5504d062c1eae461c438f91d420faa4542dc1fb6d9d8d3b1765b43a2c
- size 57,671,680 == golden
- byte-diff vs golden live-sda14-boot.img: header 0, ramdisk+dtb 0 (rest from
  45852672 == 0), kernel-region 31,748,531 differing bytes (kernel only)

## Pre-flash live state (TWRP adb R58M75KDB2X)
- /dev/block/by-name/boot -> /dev/block/sda14, recovery -> /dev/block/sda15
- boot before: 9cc4bf50... (previous safe NFC kernel)
- recovery    4cc71d62... (golden TWRP, intact)
- pushed image to /tmp/nuxel-nfc-wake-boot.img hash verified on device
- dd if=... of=/dev/block/by-name/boot bs=4096 -> 14080+0 records, DD_EXIT=0
- boot after: c816a7c5... (== new image)
- recovery after: 4cc71d62... (unchanged)
- rollback: golden live image /Users/wicked/x/camwork/device/live-sda14-boot.img (c14943d7)
  and TWRP (sda15) intact; previous safe image 9cc4bf50 also restorable.
