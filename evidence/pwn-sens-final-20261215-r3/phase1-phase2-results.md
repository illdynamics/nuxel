# PWN-SENS-FINAL R3 — Phase 1 & 2 results (2026-12-15)

## Phase 1: Rebaseline (COMPLETE)

Live handset (root@10.11.12.99, ZeroTier) identity & state captured fresh:
- boot_id=7d13c016-6180-4f02-98e6-f70dbf26cff5 (UNCHANGED since R2/R3 - no reboot, uptime ~37min)
- uname=Linux WIN-CLIENT 4.14.253-g73727632c863-dirty #6 SMP PREEMPT aarch64
- VERSION=v0.9.69-beta (rootfs), serialno=R58M75KDB2X, model=SM-G975F, bootloader=G975FXXSEFUL1
- mcu_name=BCM47752KUB1G, mcu_rev=BR0121080900,BR010, mcu_test=NG,NG,NG
- enable=0, enable_irq=0, sensor_state=(empty)
- nuxel_hub_diag=mcu_probe=1 shutdown=1 resetting=1 sensor_state=0x3feff enable=0x0 shub_irq=443
- accelerometer raw_data=0,0,0 (iio:device1), gyro raw_data=0,0,0 (iio:device4)
- GPS_PWR_EN=0 (gpio145 out lo), vdd_mcu_1p8 use_count=0
- IRQ441 ttyBCM=0 edges, IRQ443 ssp-shub-int=1 edge
- services: orientationd=active+enabled, ssp-bridge=inactive+masked, gnss-lhd=inactive+disabled
- no holders on /dev/ttyBCM /dev/bbd_control /dev/bbd_sensor /dev/bbd_patch
- MCU state = application firmware ABSENT ("MCU Bin is crashed" in prior dmesg; mcu_test=NG,NG,NG)

sysfs read-callback audit honored: no side-effect nodes (mcu_reset, bcm_minidump, reset_info,
nuxel_bringup, mcu_power, mcu_test store) were read/written during passive baseline.
The "shutdown=1 resetting=1" in nuxel_hub_diag are STALE flags from R2's side-effect read
of mcu_reset (confirmed by source audit evidence/pwn-sens-final-20261215-r3/sysfs-read-callback-audit.md),
NOT live device behavior.

## Phase 2: Native tool deployment gap (COMPLETE)

Three native SSP tools cross-built (aarch64 ELF, interpreter /lib/ld-linux-aarch64.so.1),
hashes match pinned records, deployed reversibly to /usr/libexec/nuxel/:

| tool | SHA-256 | size |
|---|---|---|
| nuxel_bbd_flash | a3e47e9fbf629d9d68804f110f88155dba285ff0d33969c5e38126adeb521178 | 115632 |
| nuxel_bbd_download | b5ff92f550728f1b4d572a2160309b018e867362c8c5be3320dd346eda3b0ab7 | 107328 |
| nuxel_bbd_host | 75867281e73bb94ffab869c56862d64de6fa75d32db52629376a823e15392731 | 98128 |

- No prior files existed (nothing to back up); deployed mode 0755 root:root.
- On-device ldd: all three resolve libc.so.6 => /lib64/libc.so.6 + /lib/ld-linux-aarch64.so.1 (glibc present).
- nuxel_bbd_flash (no args) on device: verifies container 897113 B, 479 F1 records, BCM47752,
  entry=0x00800161, exit 0 "CONTAINER_STRUCTURE_VERIFIED_ONLY; no hardware claim".
- After runs: no device holders, GPS_PWR_EN still 0. Reversible, no side effects.

Packaging change (commit 7d42cd12) validated:
- build-phone-rootfs-inside-fedora.sh: bash -n PASS
- verify-fedora-phone-rootfs.py: py_compile PASS
- ssp-native Makefile honors OUT= and CC= (fresh OUT dir + CC=gcc + CC=aarch64-linux-gnu-gcc smoke-tested)
- git diff --check clean

## Offline verification (all green except pre-existing rotation contracts)

| suite | result |
|---|---|
| pytest services/nuxel-orientation/tests | 96 passed |
| make -C tools/s10plus/ssp-native clean check | PASS |
| test-sensors-diag.py | PASS (motion NEEDS_OWNER_TEST) |
| ssp-runtime test_isolation (7) + test_kernel_identity (3) | PASS (unicorn 2.1.4) |
| test_lhd_response.py | **58 PASS (was 68 blocked on missing ELF)** |
| app_orientation_force/scope | PASS |
| sensor_hub_native + orientation_ui | PASS |
| test_rotation_contract.py | 11 pass, 2 FAIL (PRE-EXISTING on main, verified byte-identical) |

## Vendor lhd artifact: LOCATED

The original vendor lhd artifact is at packs/sensors/acquired/vendor-bin-hw-lhd (318024 B).
SHA-256 = 6362e80d1f2ae37c76dd5f468bf08abacb89e1c2d2b80976d5b1c3abbf761dfe
= matches pinned value EXACTLY. Real ARM64 ELF (interpreter /system/bin/linker64, stripped).
This unblocked the 58 vendor lhd replay tests (previously blocked on "missing hash-pinned ELF").
Previously-skipped test_actual_hash_matched_embedded_patch_records_offline now RUNS+passes:
kernel header bbd_patch_file_beyond.h fetched from handset /root/usbc-kernel-candidate
(992582 B) -> validates 479 write records, 435542 write bytes, 478 RPC packets, final state 0.
(Fetched header stored locally under kernel/s10plus/.build/... which is gitignored.)

## Rotation-contract failures: verified PRE-EXISTING on main

git diff main -- tests/pwnage46000/test_rotation_contract.py pwa/nuxel-apps/doom/manifest.json = EMPTY
=> the two failures (WWAN lockscreen indicator contract + Doom PWA locked landscape) are
byte-identical to main, unrelated to sensors. Correctly classified as NOT this branch's scope.
