# PWN-SENS-FINAL — exact audited starting state (2026-12-13)

Scope: **accelerometer, gyroscope and automatic screen rotation only**. This filename is the literal filename requested by the owner; despite "cam" in the name, it is not the camera investigation. Rename to pwn-sens-final-current-state.md before any eventual merge if the parallel camera branch uses the same path. Do not overwrite another mission's report.

## Provenance and evidence quality

Repository illdynamics/nuxel, main at 122f48d1cfc6ac2787bf14fdcdfb71334e24bf6f (v0.9.73-beta, PR #125, 2026-12-11), base tree c206b0677378675cd842b5255d0e8279fd51700b. New branch cs/pwn-sens-final originates from that exact main commit. First integration commit 40f1fce084ef4db2fad5e6f169f576fca581b76f. Current analysis used GitHub branch listing (two pages), recursive trees, branch comparisons and selected source and report reads; not a full kernel checkout or executable test run. Git clone from the local sandbox could not resolve github.com; GitHub API read/write succeeded. There is no live phone access in this session. Every hardware fact below is historical unless explicitly labeled static source. Rebaseline on the handset before any changes.

## Branch reconciliation

| Branch | Head / ahead-behind relative to main | Disposition |
|---|---|---|
| cs/ssp | 9281b6f51964e9d1374b9d19d736a5e69ad6617c; 21 ahead, 474 behind | Recover native downloader, negative tests, protocol corpus, reports and selected evidence; quarantine incompatible candidate kernel/boot files |
| ds/ssp | 29c66402a3bc9a2f35dcda3f6858f94203310ea7; 6 ahead, 474 behind | Most sensor userspace/bridge changes already byte-identical to main and/or cs/ssp. Archive differing 0023 patch and old SSP prompt for comparison |
| feat/ssp | 32c8a8a7bdef23f2b99c7ace53ec00f577f8e8a7; 1 ahead, 476 behind | Only README change, no implementation to port |
| nuxel/r28-other-sensors | 2 ahead, 683 behind | Historical PROMPT-R28.md, no implementation to port |
| feature/v0.7.5-beta-rotation-gpu | 0 ahead, 574 behind | Already in ancestry |

The only open PR at initial enumeration was #123, release/v0.9.71-beta, not an SSP mission. cs/pwn-cam-final existed at the same main head and is excluded. cs/ssp compare output capped at 300 files, so direct recursive tree SHA comparisons were also used. The complete trees returned truncated=false. Branch names and obvious sensor paths were screened; not every unrelated historical branch commit was reviewed for hidden sensor changes. Do not merge an old branch wholesale: it would import camera keys/scripts, stale UI and release code. The latest main orientation daemon is 1800 lines versus 1349 in cs/ssp, with app orientation scopes and cleanup that would be lost if replaced.

## Hardware identity and last historical baseline

Samsung Galaxy S10+ SM-G975F / beyond2lte, Exynos9820; hub BCM47752KUB1G, revision BR0121080900,BR010; accelerometer and gyro LSM6DSO/DSL family through SSP factory ABI (verify exact die and scale against matched vendor). On 2026-11-23 the prior cs/ssp agent captured kernel 4.14.253-gf7194c1d15ed-dirty. That is not proof of current running kernel.

| Field | Last captured value | Meaning |
|---|---|---|
| nuxel_hub_diag | mcu_probe=1 shutdown=1 resetting=1 sensor_state=0x3feff enable=0x0 shub_irq=443 | hub enumerated, runtime not verified |
| mcu_test | NG,NG,NG | failed self-test |
| enable | 0 | accel and gyro not enabled |
| sensor_state | empty runtime node | no runtime state |
| accelerometer_sensor/raw_data | 0,0,0 | no valid gravity |
| gyro_sensor/raw_data | 0,0,0 | no motion stream demonstrated |
| iio:device1 | timestamp only, no in_* | enumeration does not prove a usable IIO device |
| IRQ 441 ttyBCM / 443 ssp-shub-int | 0 / 1 | no demonstrated SSI stream |
| reset_info / bcm_minidump | GPS OFF | historical GNSS domain disabled |
| GPIO 145/167/168 | GPS_PWR_EN low, MCU_REQ low, MCU_RESP high | level HIGH not ROM-ready proof |
| vdd_mcu_1p8 | enabled, 1800 mV | not permission to force-cycle |
| GNSS LHD / SSP bridge | disabled/inactive; masked/inactive | previous trial containment only; recheck current |

No verified MCU first light, no real sensor frames, no calibrated mount matrix, no physical Auto proof. Stage 06_01 ended READY_FOR_SPECIFIC_PHYSICAL_APPROVAL; Gate 06 BLOCKED_MCU. Historical offline results: native make check PASS, 17 negative cases, 10 runtime unit tests, 77 orientation tests; protocol replay hardware_verified=false. These receipts refer to an older branch and are not test results for this PR.

Read imported reports/SSP-ACCEL-GYRO-FIRST-REAL-SAMPLES.md, reports/SSP-06_XX-ACCEL-GYRO-BLOCKED.json, reports/SSP-06_01-STAGE-06-HANDOFF.md, reports/SSP-06_01-TIMING-EVIDENCE.md, reports/SSP-06_01-RECOVERY-VALIDATION.md, reports/SSP-06_01-FIRMWARE-COMPATIBILITY.md, reports/SSP-05_16-BBD-TRANSPORT-MAP.md, reports/SSP-05_16-ROM-VS-RPC-PROTOCOL.md and evidence/pwnage-ssp-06_01/final-verification.txt. Other imported SSP reports/evidence preserve provenance, not current status.

## End-to-end architecture

BCM47752 power/boot ROM -> bcm_gps_spi / SSI handshake MCU_REQ/MCU_RESP -> /dev/ttyBCM for raw ROM phase -> BBD TL framed RPC / firmware loader -> firmware app -> kernel BBD native peer + SSP -> enable bitmap + genuine IRQ/events -> kernel factory raw or IIO data -> nuxel_orientation/sensors.py -> policy.py / apply.py / scopes.py -> nuxel-orientationd single owner -> Phoc/wlroots/DECON -> compositor-confirmed transform + touch mapping. GNSS shares some transport/power dependencies; ownership must be coordinated without disabling working GNSS permanently.

Source paths: tools/s10plus/ssp-native/{nuxel_bbd_flash.c,nuxel_bbd_download.c,nuxel_bbd_host.c,Makefile,tests/}; tools/s10plus/ssp-runtime/ (static analysis, replay and new corpus); services/nuxel-orientation/nuxel_ssp_bridge.py; services/nuxel-orientation/systemd/nuxel-ssp-bridge.service; services/nuxel-orientation/nuxel-orientationd; services/nuxel-orientation/nuxel_orientation/{sensors,policy,apply,scopes}.py; configs/nuxel/sensors/sensors.json; tools/s10plus/a33/nuxel-sensors-diag.sh; tests/pwnage_ssp. Sensor manifest expected_on_s10plus means expectation only. Inspect actual config and install mapping before claiming service deployability.

## Kernel / firmware distinctions

- Main already contains 0013 experimental BBD patch, 0020 hub-power/PM patch, 0023 reconciled, 0025 rail coldcycle, 0026 ROM sync, 0027 downloader; actual active application determined by build script, suffix/required markers and receipts, not filename presence. The active series is unchanged here.
- cs/ssp has alternate 0020 SPI runtime reinit, reconciled 0023, 0025, retired 0026, alternate 0027, experimental 0028/0029 regulator force-enable/open-count changes. Archived outside active kernel patch directory under reports/ssp-final-candidates/cs-ssp/. ds/ssp 0023 is archived separately. No forced rail patch activated. 0027 has historical dangling extern nuxel_bbd_patch_bytes and duplicates userspace ownership; exclude or resolve only after source/build proof. Avoid stacking overlapping patches.
- Old cs/ssp strict kernel audit and BOOT packer are archived, not installed. Main packer expects an appended DTB/hash tail; old candidate assumes 57,671,680-byte BOOT-v1 with separate DTB/DTBO and zero tail. Neither assumption is safe without current readback. Preserve DTB/DTBO/recovery, verify exact partition and hashes, test packing offline. No flash performed.
- Vendor bcm477x_hello gates every TX/RX work item on MCU_RESP; high level can exist while MCU_REQ is low. It is not ROM readiness. bcm477x_rpc_get_version reported no callers in older tree. Re-audit pinned source. ROM settle bounds, shared GNSS domain dependency, 32 vs 36 byte autobaud acceptance remain unproven. Earlier root-cause report overstates handshake readiness; later TIMING-EVIDENCE supersedes it.
- Historical firmware: matched stock G975FXXS9DTK9 lhd analysis, ASIC 0x004775B0, F1 record count 479, entry 0x00800161, blob length 438895; first write destination 0x00800000, not entry. Hash prefix 56e8b1ea in prior reports. Verify complete hash from trusted firmware and independently validate each record before any RAM write. Header CRC and structural checks alone are not hash verification. The report's expected post-start w0 == ASIC is a provisional contract; lhd notes also refer to w1 comparison, so resolve using matched stock evidence and actual response before changing gate.
- Kernel bbd_mcu_reset historically sends host notification / kills host lhd, not physical die reset; no false recovery claim. GPIO readback and closing transport prove host containment only. No unapproved regulator cycling or boot writes; need verified recovery for physical trial.

## Implemented offline on cs/pwn-sens-final

1. Port newer native C downloader: ROM-only mode (exit 10), GetVersion request ID 0 / response ID 3, raw ttyBCM RX, no bbd_sensor peer during ROM, bounded autobaud candidates, negative-test target and protocol corpus.
2. Additional static corrections: require exactly 12-byte version response; matching ACK plus valid reply (ACK alone cannot finish GetVersion); post-start w0 expected ASIC gate before ready; short record-header bounds and runaway parse failure; cancellation errno; check control writes, cleanup only after pass-through attempted and before closing transport; advisory exclusive tty lock. Default verify mode reports container structure only, not hardware. The lock is advisory, not complete cross-service ownership.
3. Reject non-finite raw accel/gyro and parse_raw_gravity values; use hypot for numeric robustness; remove indefinitely cached successful status on zero/missing node; correct stale SensorHubControl ownership docstring. This does not yet solve a stale *nonzero* hardware snapshot (requires real sequence/timestamp/IRQ freshness).
4. Systemd bridge StartLimitIntervalSec/StartLimitBurst moved to [Unit], where they belong. Existing production daemon, app scopes, kernel series, boot packer, GNSS service and release machinery preserved. New negative cases cover short response, short header, non-finite samples, cached success invalidation; build/test not executed here. Historical tests archived if coupled to obsolete packer/daemon.

## Remaining blockers and known risks

P0: fresh device baseline, exact pinned source and installed hashes, exclusive shared ownership, verified rail/timing readiness and recovery; no evidence of real ROM reply. P0: resolve active kernel transport versus candidate series, check actual SSI raw routing, loader compatibility, firmware digest and address bounds, response identity fields and app start confirmation, prevent premature ESW:READY. P0: no hardware test or local compile performed on new branch. P1: production lifecycle from boot through suspend/resume, safe retry and GNSS coexistence, native sample timestamps and scale/mount matrix, gyro availability independent of stationary zero. P1: actual compositor/touch mapping in Auto, app-scope restoration and no forced fallback. P1: release payload and installed-image verification, fresh binaries, independent regression tests. No version bump or release requested. Do not declare PASS until all physical acceptance gates in pwn-sens-final-implementation-plan.md are evidenced.

---

# 2026-12-15 — live rebaseline and external blocker

Rechecked the handset over authenticated SSH (`root@10.11.12.99`, existing owner key, no key material recorded). Full raw snapshots and hashes are in `evidence/pwn-sens-final-20261215/`. This pass inspected the handset, wrote only README/evidence artifacts locally, and performed no rail/GPIO/firmware/boot write on the handset. A bounded diagnostic write of 4 raw bytes to `/dev/ttyBCM` was made to measure the transport and is called out below.

## Live state

- Running kernel: `4.14.253-g73727632c863-dirty #6 SMP PREEMPT Sat Dec 5 17:06:22 CET 2026 aarch64`; rootfs `/usr/share/nuxel/VERSION` says `v0.9.69-beta` (not the repository `v0.9.73-beta`). Source/deployed/oracle hashes are recorded in the evidence folder.
- The handset rebooted between the initial snapshot (11:12 UTC, uptime 959 s) and the post-check (11:16 UTC, uptime 43 s). No reboot command was issued by this session. After the reboot the hub diagnostic changed to `mcu_probe=1 shutdown=0 resetting=0 sensor_state=0x3feff enable=0x0 shub_irq=443`, while accel and gyro raw nodes remain `0,0,0`, `enable=0`, `mcu_test=BCM47752KUB1G,NG,OK`, and `sensor_state` is empty. The earlier `shutdown=1 resetting=1` snapshot is retained in `live-baseline-20261215.txt`; do not treat either boot flag as streaming proof.
- `nuxel-orientationd` is enabled and active; `nuxel-ssp-bridge.service` is masked and inactive; `nuxel-gnss-lhd.service` is disabled and inactive. `GPS_PWR_EN`, `MCU_REQ` are output low and `MCU_RESP` is input high; `vdd_mcu_1p8` is not force-cycled. Pinmux is still `spi17.0` for pinctrl groups 145/167/168/15/32.
- `orientationd status` reports portrait, effective 0, applied, display verified (`NUXEL-DECON-1`, 720x1520 mode, transform `normal`, scale 2.0, logical 360x760). Touch is matrix-derived but `verified=false` (physical corner test pending). `wlr-randr --json` agrees with that transform and geometry.
- `nuxel-orientationd sensor --start` still reports `available=false`, hub `raw_data=0,0,0`, `enable_bits=0`, `native_bridge_abi=true`, and `auto_state=blocked_sensor_unavailable` when Auto is selected.

## Implemented in this pass (offline only, pushed to PR #128)

- `SensorHubControl` now reports literal kernel hub diagnostics (`hub_diag`, `mcu_resetting`, `mcu_shutdown`) without claiming a sample; `ensure_streaming()` treats `auto_start=False` as a bounded read-only observation instead of sleeping for a live stream. Tests in `test_sensor_hub_diag.py`.
- The rootfs build now installs `scopes.py`, the native `nuxel-ssp-bridge` script and its (masked-by-default) systemd unit; the strict Fedora phone-rootfs verifier now requires those files and the bridge unit.
- Two stale static test assertions were aligned with the current production scope implementation (no behavior change). `pytest services/nuxel-orientation/tests` passes 94 tests; native SSP make checks, the sensors diagnostic runner, and the runtime isolation/Kernel-ID tests pass as documented in the final results.

## Exact external blocker (P0)

The live MCU has not reached a verified ROM identity or application first light. Kernel transport evidence is available: a bounded raw `/dev/ttyBCM` write showed TX reaching the SPI path (`tx` advanced in `nuxel_ssp_bcm_diag`), while `rx` stayed 0, `SSPBBD` logged HSI/MISO all-ones (`HSI_CTRL=FFFFFFFF`, RX `0xff`), and no ROM reply arrived. The diagnostic also confirmed the hub is `shutdown=0 resetting=0` after the reboot but still has no sensor stream.

The remaining gate is not a userspace parser: it is an owner-authorized physical MCU firmware/RAM transfer and application start (the previously documented S1/S2 boundary in `reports/SSP-06_01-PHYSICAL-TRIAL-AUTHORIZATION.md`). This session did not run `--rom-probe` or `--flash`, did not energize `GPS_PWR_EN`, and did not cycle `vdd_mcu_1p8`. A 32/36-byte autobaud and ROM timing repository-only search found no authoritative settle value; the non-destructive raw write also produced FIFO/flow-control all-ones, so a blind retry loop would be unsafe and would not be evidence.

### Smallest safe action needed to resume

With the handset physically present and the known-good BOOT/TWRP recovery path preserved, the owner must explicitly authorize **one bounded S1 physical trial** under `reports/SSP-06_01-PHYSICAL-TRIAL-AUTHORIZATION.md` (GNSS-domain energization + bounded ROM-autobaud/GetVersion only; no firmware write), using the reviewed native `nuxel_bbd_flash --rom-probe` with an independent host-side rail watchdog. A separate S2 grant is required after S1 succeeds for the 479-record RAM transfer and application start. Until that gate passes, accelerometer/gyroscope freshness, gyro motion, calibrated mount matrix, Auto rotation and compositor/touch verification remain **NOT_RUN / BLOCKED_MCU**; no landscape override or synthetic vector was used.
