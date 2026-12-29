# PWN-SENS-FINAL — 2026-12-15 R2 live rebaseline + MCU root-cause refinement

## Live handset (root@10.11.12.99, verified host identity WIN-CLIENT = spoofed Linux)

- Kernel: 4.14.253-g73727632c863-dirty #6 SMP PREEMPT Sat Dec 5 17:06:22 CET 2026 aarch64
- Boot ID: 7d13c016-6180-4f02-98e6-f70dbf26cff5
- Rootfs: v0.9.69-beta (branch source is v0.9.73-beta + sens commits)
- mcu_name=BCM47752KUB1G, mcu_rev=BR0121080900,BR010, mcu_test=NG,NG,NG
- nuxel_hub_diag=mcu_probe=1 shutdown=1 resetting=1 sensor_state=0x3feff enable=0x0 shub_irq=443
- enable=0, sensor_state=empty, accel_raw=0,0,0, gyro_raw=0,0,0
- GPS_PWR_EN=0, mcu_power=1 (vdd_mcu_1p8 enabled)
- IRQ 441 ttyBCM=0 edges, IRQ 443 ssp-shub-int=1 edge
- orientationd=active/enabled; ssp-bridge=inactive/masked; gnss-lhd=inactive/disabled
- Kernel repetitive log: "[SSP] debug_work_func ... GPS: false"; "[SSP] mcu_factorytest_show - MCU Bin is crashed"

## Decisive architectural finding (root cause, refined)

The kernel reports "MCU Bin is crashed": the BCM47752 has NO application firmware running.

- Active kernel bring-up (patch 0023, CONFIRMED present in deployed /root/kbuild-clean
  and /root/usbc-kernel-candidate at ssp_sysfs.c:1096 `nuxel_ssp_bringup_hw()`) does
  enable + initialize_mcu() (SSP WHOAMI/MSG2SSP handshake) + optional vdd_mcu_1p8
  rail-cycle retry.  It does NOT download application firmware.
- initialize_mcu() requires the MCU application to already be running; it cannot
  succeed against a boot-ROM-only / crashed MCU.
- The application firmware download (autobaud + GetVersion + 479x MemoryWrite +
  StartScratchApp + ServiceStart + confirm) lives ONLY in the userspace
  tools/s10plus/ssp-native/nuxel_bbd_flash (--rom-probe / --flash).
- The kernel-side downloader (patch 0027) is EXPERIMENTAL, deferred, NOT deployed
  (README: mutex re-acquisition hazard, overlaps 0023/0025/0026, no physical validation).
- 0025 (rail force cold-cycle) and 0026 (phase-1 ROM sync) also have NO .required
  markers and are not part of the verified deployed series.

Therefore the remaining gate is exactly the S1 (ROM identity) then S2 (firmware
download + app start) physical authorization boundary. No userspace parser fix
can produce sensor data while the MCU firmware is absent.

## Critical deployment gap discovered this pass

`nuxel_bbd_flash` is NOT installed on the handset (/usr/libexec/nuxel/nuxel_bbd_flash
absent). Only the aarch64 source builds on the workstation exist (tools/s10plus/
ssp-native/build/). The S1/S2 trial tool must be built for aarch64 and deployed
before any authorized physical trial. The firmware payload is served by the
running kernel at /dev/bbd_patch (sha256 0b53f3b0..., container), already identity-verified.

## Offline test status (this pass)

- make -C tools/s10plus/ssp-native clean check: PASS (framing/CRC/negative replay hardware_verified=false)
- pytest services/nuxel-orientation/tests: 96 passed (was 94; +2 new cached-snapshot rejection tests)
- test-sensors-diag.py: PASS (motion NEEDS_OWNER_TEST)
- unittest ssp-runtime: test_isolation (7) + test_kernel_identity (3) PASS with unicorn 2.1.4
- test_lhd_response.py (68 tests): BLOCKED — requires proprietary vendor lhd ELF
  (sha256 6362e80d...) at packs/sensors/acquired/vendor-bin-hw-lhd, owner-local,
  not in repo/handset/host; cannot be fabricated (hash-pinned).
- test_rotation_contract.py: 10 passed, 2 FAIL — PRE-EXISTING on main, unrelated to
  sensors (WWAN lockscreen indicator contract + Doom PWA intentionally locked landscape).
  Files byte-identical to main (git diff main -- ... empty).
- app_orientation_force/scope, sensor_hub_native, orientation_ui: PASS
- bash -n build-phone-rootfs, py_compile verify-fedora-phone-rootfs, git diff --check: PASS

## Smallest safe next action (owner decision required)

1. S1 authorization: bounded ROM-identity trial (GPS_PWR_EN=1 for seconds under host
   watchdog + nuxel_bbd_flash --rom-probe; no firmware write).
2. Requires first building + deploying the aarch64 nuxel_bbd_flash binary
   (I can do this offline now; deployment is reversible).
3. After S1 CRC-valid GetVersion w0=0x004775b0, separately request S2 (RAM firmware
   download + app start), then native bridge bring-up + accel/gyro streaming.
