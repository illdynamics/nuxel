# PWN-SENS-FINAL — results and acceptance matrix

**Date:** 2026-12-15 (Europe/Amsterdam)
**Branch:** `cs/pwn-sens-final` (PR #128)
**Target:** Samsung Galaxy S10+ SM-G975F / beyond2lte, BCM47752KUB1G + LSM6DSO
**Source HEAD at report time:** `fcd5a629330b807091dcf9fd587fd0054e35f6c0` (2026-12-15 R2 rebaseline; running kernel 4.14.253-g73727632c863-dirty #6, boot 7d13c016…)
**Scope:** real camera-independent accelerometer/gyroscope samples and automatic screen rotation, with no Android userspace dependency.

## Executive result

**Overall gate: BLOCKED_MCU — not PASS.** The native Linux userspace, protocol, orientation and packaging work is integrated and tested offline, but the handset is still at `accelerometer_sensor/raw_data = 0,0,0`, `gyro_sensor/raw_data = 0,0,0`, `enable = 0`, `sensor_state` empty, and no verified ROM GetVersion or MCU application first light. Therefore there is no accelerometer gravity vector, no gyroscope motion stream, no measured mount matrix, no owner-landscape Auto transition and no compositor/touch acceptance to claim. No synthetic values or forced landscape transform were used.

The physical MCU first-light boundary is the S1/S2 authorization boundary documented in `reports/SSP-06_01-PHYSICAL-TRIAL-AUTHORIZATION.md`; this session did not energize `GPS_PWR_EN` or cycle `vdd_mcu_1p8`, did not run `--rom-probe`/`--flash`, and did not flash BOOT/DTB/DTBO/recovery.

## Mandatory acceptance matrix

| Required gate | Status | Evidence / reason |
|---|---|---|
| Native ROM identity and application first light | **BLOCKED_MCU** | Kernel log `[SSP] mcu_factorytest_show - MCU Bin is crashed`; `mcu_probe=1 shutdown=1 resetting=1`, `mcu_test=NG,NG,NG`, `enable=0`, `sensor_state` empty. Deployed kernel bring-up (0023 `nuxel_ssp_bringup_hw` → `initialize_mcu` WHOAMI only, no firmware download) cannot succeed against a firmware-less MCU. No ROM GetVersion reply. |
| Continuously fresh accelerometer stream | **BLOCKED_MCU / NOT_RUN** | `accelerometer_sensor/raw_data=0,0,0`; no hardware sequence/timestamp. `nuxel-orientationd sensor --start` reports `available=false`, `raw_live=false`. |
| Genuine gyro motion and return to rest, calibrated units | **BLOCKED_MCU / NOT_RUN** | `gyro_sensor/raw_data=0,0,0`; no motion sample. Unit conversion (`0.07 dps/LSB`) is source-tested only. |
| Measured mount matrix / pose evidence | **NOT_RUN** | `orientation.json` remains `calibration_status=unverified`; no physical vectors. |
| Owner-landscape Auto-only test | **NOT_RUN / BLOCKED** | Owner handset was not manipulated; no Auto transition could be driven because sensor source is unavailable. |
| Stable rotation, compositor/touch/app policy | **OFFLINE PASS; physical NOT_RUN** | Current compositor is portrait `normal`, 720x1520/scale 2, logical 360x760; `display_verified=true`, touch `verified=false` (physical corner test pending). |
| Safe reboot/resume/recovery and regressions | **PARTIAL / NOT RUN** | Source/build/offline checks pass; no sensor reboot, suspend/resume, 20-transition, 10-minute stream or 60-minute Auto endurance was possible without first light. Handset booted between baseline and post-check; no ownership regression observed. |
| No Android userspace dependencies | **PASS (source) / gate blocked by MCU** | No lhd/Bionic/HAL execution or dependency in the Nuxel path; the bridge only uses kernel nodes. |
| Source/build/deployed/executing hashes match | **OFFLINE BUILD PASS; live image mismatch** | Repository offline sources were built/tested; live rootfs reports `v0.9.69-beta`, deployed orientationd `dbd66b92...`, while source/current checkout differs (`388831a5...` in the handset `/nuxel` non-git copy). Evidence: `evidence/pwn-sens-final-20261215/deployed-vs-source-hashes.txt`. No rootfs payload was promoted in this pass. |
| Offline suite and auditable evidence | **PASS** | Results and evidence paths below. |

## Refined MCU root cause (2026-12-15 R2)

The kernel now explicitly reports `[SSP] mcu_factorytest_show - MCU Bin is crashed`.
This is decisive: the BCM47752 is running neither its application firmware nor a
valid boot-ROM GetVersion loop.

- The deployed kernel's `nuxel_bringup` sysfs (patch **0023**, confirmed present in
  the running `/root/kbuild-clean`/`/root/usbc-kernel-candidate` trees at
  `ssp_sysfs.c:1096 nuxel_ssp_bringup_hw()`) performs only `enable + initialize_mcu()`
  (the SSP `MSG2SSP_*`/WHOAMI handshake that presumes a running MCU app) plus an
  optional `vdd_mcu_1p8` rail-cycle retry. It **does not download application firmware**.
- The application firmware transfer (autobaud + GetVersion + 479× MemoryWrite +
  StartScratchApp + ServiceStart + confirm) exists only in the userspace
  `tools/s10plus/ssp-native/nuxel_bbd_flash` (`--rom-probe` / `--flash`).
- The kernel-side downloader (patch **0027**) is experimental, has a known mutex
  re-acquisition hazard, overlaps 0023/0025/0026, and is **not deployed** (no
  `.required`, README explicitly forbids flashing as-is). 0025/0026 likewise have no
  `.required` marker and are not part of the verified active series.
- Therefore the remaining gate is **exactly** the S1 (ROM identity) then S2 (firmware
  download + app start) physical authorization boundary. No userspace parser or
  orientation-policy change can produce sensor data while the MCU firmware is absent.

### New deployment gap discovered this pass

`nuxel_bbd_flash` is **not installed** on the handset (`/usr/libexec/nuxel/nuxel_bbd_flash`
absent). Only the workstation source/binary trees exist. This pass cross-built the
aarch64 binaries (`nuxel_bbd_flash`, `nuxel_bbd_download`, `nuxel_bbd_host`) at
`tools/s10plus/ssp-native/build-aarch64/` (SHA-256 `a3e47e9f…`, `b5ff92f5…`,
`75867281…` respectively). The S1/S2 trial tool must be deployed (reversible) before any
authorized physical trial. The firmware payload is already served by the running kernel
at `/dev/bbd_patch` (`0b53f3b0…`, identity-verified three-way).

## Offline verification results (2026-12-15 R2 update)

## Live evidence (2026-12-15 UTC)

- `evidence/pwn-sens-final-20261215/live-baseline-20261215.txt` — initial SSH snapshot: kernel `4.14.253-g73727632c863-dirty #6`, devices, sysfs, GPIO, interrupts, orientation status, `wlr-randr --json`, sensor probe. At 11:12 UTC: `nuxel_hub_diag=mcu_probe=1 shutdown=1 resetting=1 sensor_state=0x3feff enable=0x0 shub_irq=441`, raw accel/gyro `0,0,0`, MCU powered, GNSS rail low.
- `evidence/pwn-sens-final-20261215/live-postcheck-20261215.txt` — handset rebooted between snapshots (uptime 43 s); after boot: `mcu_probe=1 shutdown=0 resetting=0 sensor_state=0x3feff enable=0x0 shub_irq=443`, raw accel/gyro still `0,0,0`, `mcu_test=BCM47752KUB1G,NG,OK`, `enable=0`, empty `sensor_state`. `nuxel-orientationd enabled/active`; `nuxel-ssp-bridge masked/inactive`; `nuxel-gnss-lhd disabled/inactive`. Pinctrl remains spi17.0 for pins 145/167/168/15/32. Orientation: portrait, effective 0, applied, display verified, transform `normal`, scale 2, logical 360x760, touch not physically verified.
- `evidence/pwn-sens-final-20261215/deployed-vs-source-hashes.txt` — read-only BOOT/DTB/DTBO hashes, deployed orientation files, source checkout hashes, kernel config and built image hashes. No partition write occurred.
- `evidence/pwn-sens-final-20261215/source-head.txt` — source HEAD before the final documentation/evidence commit.

### MCU diagnostic distinction

A bounded raw write to `/dev/ttyBCM` produced SPI TX (`tx=36`, `tx=72` in subsequent diagnostics) and the kernel logged a timeout, `HSI_CTRL=FFFFFFFF`, RX flow-control error, and RX `0xff(PE)` with `rx=0`; IRQ `ttyBCM` stayed 0 and `ssp-shub-int` stayed at its prior edge count 1. This confirms the userspace-to-kernel-to-SPI TX path is reachable and localises the current failure to MCU/ROM readiness/protocol exchange, not to the Nuxel orientation parser. This diagnostic write was not a ROM trial and does not constitute first light.

The handset reboot was not caused by a command from this session. The reboot state difference (`shutdown/resetting`) is preserved as observed evidence rather than silently normalised.

## Implemented and verified on the branch

1. **Kernel-aware sensor state** (`services/nuxel-orientation/nuxel_orientation/sensors.py`): parses only the literal `nuxel_hub_diag` key/value fields and exposes `hub_diag`, `mcu_resetting`, `mcu_shutdown`; `auto_start=False` is a read-only observation with no multi-second wait for a stream the caller is not allowed to request. Invalid/non-finite values and zero gravity still cannot make Auto available.
2. **Packaging/integrity** (`images/s10plus/build-phone-rootfs-inside-fedora.sh`, `tools/s10plus/verify-fedora-phone-rootfs.py`): fresh rootfs installs `nuxel_orientation/scopes.py`, the native `nuxel-ssp-bridge` script and its masked-by-default unit; the strict rootfs verifier requires those files and source parity.
3. **Regression coverage**: `services/nuxel-orientation/tests/test_sensor_hub_diag.py` covers diagnostic parsing, reset/shutdown reporting, read-only probes and non-finite values; two stale scope static assertions now match the production implementation. No orientation policy behavior was weakened.
4. **Production contract** (already on branch, retained): single `nuxel-orientationd` owner, exact seven modes, app-scope capture/restore, compositor readback, input matrix publication, no forced landscape fallback, no `ESW:READY` synthesis from orientationd.

## Offline verification results

| Check | Result |
|---|---|
| `make -C tools/s10plus/ssp-native clean check` | PASS — framing/CRC/negative tests, embedded patch verification, protocol replay marked `hardware_verified=false` |
| `python3 -m pytest -q services/nuxel-orientation/tests` | PASS — **96 tests** (was 94; +2 cached-snapshot-rejection tests in fcd5a629) |
| `python3 tools/s10plus/a33/tests/hw-subsystems/test-sensors-diag.py` | PASS — fixture-based enumeration/diagnostic checks; motion remains `NEEDS_OWNER_TEST` |
| `python3 -S -m unittest discover -s tools/s10plus/ssp-runtime -p 'test_*.py'` | 10 PASS; `test_lhd_response.py` (68 tests) **BLOCKED** — requires proprietary vendor `lhd` ELF (`6362e80d…`) at `packs/sensors/acquired/vendor-bin-hw-lhd`, owner-local, absent from repo/handset/host, hash-pinned (cannot fabricate). Unicorn 2.1.4 installed in disposable `.venv-unicorn`; `test_isolation` (7) + `test_kernel_identity` (3) pass under it. |
| `PYTHONPATH=services/nuxel-bridge/src:services/nuxel-orientation python3 tests/pwnage_ssp/test_app_orientation_{force,scope}.py` | PASS after aligning stale static assertions |
| `python3 tests/pwnage_ssp/test_sensor_hub_native.py`, `python3 tests/pwnage54000/test_orientation_ui.py` | PASS |
| `bash -n images/s10plus/build-phone-rootfs-inside-fedora.sh`, `py_compile tools/s10plus/verify-fedora-phone-rootfs.py`, `git diff --check` | PASS |

Known historical quarantine preserved: `0013` is experimental, `0027` kernel downloader is not deployed, and no force-regulator candidate was activated. Kernel source/build provenance is recorded in the evidence hashes file; no boot image was built or flashed in this pass because the remaining blocker is the physical MCU authorization gate, not a new boot artifact.

## Smallest safe action to resume

**Completed independently this pass (no owner action needed):** offline test suites
are green (96 orientation tests + native SSP + diag + isolation/identity), and the
aarch64 `nuxel_bbd_flash`/`nuxel_bbd_download`/`nuxel_bbd_host` binaries are now
cross-built at `tools/s10plus/ssp-native/build-aarch64/` (recorded SHA-256 in
`evidence/pwn-sens-final-20261215-r2/`). Deploying those binaries to
`/usr/libexec/nuxel/` is a reversible userspace-only action I can perform on request.

Provide explicit owner authorization for **one bounded S1 ROM-identity trial** under `reports/SSP-06_01-PHYSICAL-TRIAL-AUTHORIZATION.md`: with the handset accessible and recovery preserved, energize `GPS_PWR_EN` under the existing host watchdog and run the reviewed native `nuxel_bbd_flash --rom-probe`, recording complete TL frames, IRQ/GPIO state and cleanup. S1 must yield a CRC-valid RPC id 3 response with `w0 == 0x004775b0` (and any unresolved w1/w2 mapping recorded honestly). Only after a separate S2 grant should the 479 F1 MemoryWrite records, StartScratch/ServiceStart and post-download version check be attempted. After verified app readiness, enable accel+gyro through the single native owner, then run the owner-landscape Auto-only test and calibrate the mount matrix from real multi-pose data.

Until S1/S2 and the physical stream pass, the required gates above remain blocked and no hardware success is claimed.
