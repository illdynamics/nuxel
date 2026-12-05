# REGRESSION-MATRIX.md — PERF18B

| Gate | Result | Evidence |
|---|---|---|
| Device identity (beyond2lte/exynos9820) | PASS | TWRP + Nuxel getprop/uname |
| Known-good Nuxel boot (Outcome A) | PASS | SSH up, boot_id 4c2d1993 |
| Kernel unchanged (`4.14.253-gf7194c1d15ed-dirty`) | PASS | uname |
| BOOT partition untouched (sha256 matches) | PASS | backup manifest |
| DTB/DTBO untouched | PASS | (not flashed) |
| /dev/fb0 single owner preserved | PASS | fb-owner = nuxel-wl-fb |
| systemd: 0 failed units | PASS | systemctl --failed |
| graphics units active (wayland/wl-fb/egl-guard) | PASS | systemctl is-active |
| DECON DMA-BUF first light (S3CFB_WIN_CONFIG) | PASS | ret=0, fault:0 |
| Zero-copy present (225 frames) | PASS | failed=0, fault:0 |
| SYSMMU/IOMMU fault-free during presentation | PASS | dmesg fault:0 |
| Clean return to nuxel-wl-fb after each test | PASS | decon_pan_failed=0 |
| LTE/IMS/telephony preserved | NOT_TESTED | no change made; not re-exercised |
| Audio preserved | NOT_TESTED | no change made; not re-exercised |
| Touch/input | NOT_TESTED | isolated tests; not re-exercised |
| Lockscreen security (Stage 11) | NOT_TESTED | GC path not yet default |
| GTK3/GTK4/WebKit live canary | NOT_TESTED | owner gate; path not default |
| Suspend/resume | NOT_TESTED | — |
| Owner physical acceptance | NOT_TESTED | owner gate |

**No regression was introduced** because no system/kernel component was mutated:
the zero-copy tests were isolated `/tmp` binaries run between clean
stop/start of the known-good `nuxel-wl-fb`, and the device returned to the
baseline presentation backend after each.
