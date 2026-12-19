# PWN GNSS FINAL — next gates (2026-12-15)

Baseline e9070eb2, PR #127. Latest supplied run reports safe rail OFF, inactive LHD, no ROM or application response, no fix. Estimate 65% implementation, not hardware completion. New source-only changes: partial HTTP policy updates preserve omitted keys; single atomic settings policy request; GPS quick tile toggles GNSS preference and enables master on explicit ON, leaves network preference unchanged on OFF; unknown provider labels rejected in strict GNSS/no-source mode; persisted policy requires JSON booleans; missing enforcement acknowledgment no longer treated as success. These changes do not initialize hardware or prove live policy enforcement. Run tests before deployment.

## Priority gates
1. Coordinate shared SSP ownership; verify live kernel, rollback and health. Recover matched stock gpsd/libwrappergps acquisition and solution contract offline. Obtain separate scoped approval for bounded S1 ROM probe and S2 verified firmware application start. Do not synthesize ESW:READY, bypass reset gating, or flash without explicit approval.
2. Finish native single-owner receiver, cancellation, bounded retry, proven fix decoder and trusted provider; publish through supported GeoClue/portal interface. No direct stock gpsd on binary ttyBCM; no Android runtime in production.
3. Fix provider configuration lifecycle: current helper executable does not elevate privileges and boot oneshot alone cannot apply runtime policy or reload active GeoClue. Install root-owned helper and unit through actual image packaging; use narrowly scoped privileged service, boot ordering and change reconciliation, verify installed config precedence and effective service reload. Do not broaden sudo or grant bridge writes to /etc. Fail closed if policy not applied. Validate native/Flatpak client revocation and no network location in strict mode. Separate assistance preference from availability (not yet implemented); only expose additional Wi-Fi/IP/cell controls after actual source support and enforcement.
4. Make policy canonical; remove independent raw GPS rail restore/runtime paths once native lifecycle owns it. GPS Quick Settings OFF must stop receiver and clear satellite leases/fixes, preserve network location, ON must request native lifecycle without bypassing safety gates. Preserve master OFF and individual preferences across reboot, test toggles during active requests, confirm Settings and tile reflect backend readback. Do not claim a saved preference equals powered or working hardware. Audit existing QS tests and UI refresh race, packaging/service worker caches, permissions and permission checks.
5. On the handset install GNOME Maps via Software (org.gnome.Maps if available), use current-position action in foreground in both GNOME Maps and Nuxel Maps; include Nuxel Weather. Verify real satellite-origin fix, accuracy, age, physical movement, repeated acquisition, network-only and all-off negative tests, GNSS-only with assistance/network positioning disabled and internet unavailable. Reboot three times with GNSS on and off, confirm service lifecycle, policy and no stale coordinates; test suspend/resume and regressions. Preserve remote recovery and keep exact coordinates private.
6. Record results in PWN-GNSS-FINAL-RESULTS.md and current-state doc; push branch and update PR, no merge/version bump without approval.

## Status 2026-12-15 (session 2)

Gate 3 (provider configuration lifecycle) is now implemented, packaged and
**live-verified**: `nuxel-geoclue-source-config.path` triggers the root helper
when the unprivileged bridge replaces the policy file, the helper edits only
`[ip]`/`[wifi] enable=`, verifies effective readback and try-restarts a running
GeoClue; `LocationSetSourcePolicy` returns `source_policy_enforced: true` from
readback on network↔gnss-only transitions on the handset. Policy was restored
to master-off; rail 0; MCU still in reset state.

Still open: gate 1 (S1/S2 owner approval + ME2PE acquisition/solution protocol
recovery — matching `gpsd`, `lhd`, `libwrappergps` extracted owner-locally;
position engine/ME2PE decoding lives in gpsd, unrecovered), gates 2/4 (native
receiver daemon + provider still blocked by gate 1), gates 5/6 (application,
offline-sky and reboot acceptance). No hardware trial, no fix.


## Session 3 offline review — after 7f090ec8 (2026-12-15)

The attached second run's final log reports 95 passing tests and verified on-device IP/Wi-Fi config switches; the state document's 94 is an earlier checkpoint. The matching gpsd/libwrappergps/lhd artifacts are now owner-local. MCU still shut down/resetting; no physical fix or maps test. Approximate implementation estimate 70%, not hardware completion.

New hardening: both config readers must return unknown for missing, mixed, duplicate or invalid enable values; bridge invokes the helper only in read-only check mode; root helper queues GeoClue try-restart nonblocking to avoid waiting on the service that GeoClue Requires/After. Queued restart is not confirmation of runtime enforcement. Settings preserve unsaved per-field edits through polling, submit only changed fields, disable controls while saving and discard stale status responses from before a save. Added targeted regression tests. Run in complete checkout before deploying; no new handset test in this offline review.

Priority: use the recovered vendor artifacts to trace whether ME2PE contains complete solutions or raw measurements requiring a host position engine. Do not equate discovered symbols with a verified decoder. Coordinate S1/S2 separately with SSP agent and owner, confirm ROM/app identity expectations separately from actual firmware execution. Verify provider restart completion and third-party client revocation with live D-Bus/process evidence; configuration readback alone is insufficient. Verify full GPS lifecycle, source settings, real Nuxel Maps and GNOME Maps and repeated boot/offline acceptance. No speculative additional toggles, no automatic trial authorization or boot flash.


## Session 3 completed run — 2026-12-15; source-only follow-up

Baseline 4c107171; SSP PR #128 head a5fe57ab. Session 3 log reports 21 policy + 56 provider/maps + 20 GNSS Python tests passing (97 total) and passing Node checks. AArch64 downloader, host and download utilities cross-built and staged in /tmp on the handset; only usage was executed. Rebuild and recheck hashes rather than relying on /tmp surviving reboot. GPS_PWR_EN remained 0 at readback; disabled LHD, inactive GeoClue at baseline, MCU shutdown/resetting and NG factory result; no first light, no S1/S2. The factory crash log is evidence of unavailable application, not proof of electrical failure. The run did not relocate the previously extracted vendor binaries, so recover the original extraction from the earlier session or re-extract matched G975FXXS9DTK9 owner-local firmware; keep full hashes and a durable local artifact manifest outside Git. Interactive request_user_input failed twice in the local bridge; communicate explicit owner requests in normal output instead, then proceed with independent protocol work. No new hardware trial authorization is granted by this commit.

Review correction: historical gnss-bringup-probe.sh claimed read-only but wrote the GNSS rail and enable_irq. Replaced with passive snapshot; do not read mcu_reset, mcu_test, mcu_sleep_test or other factory attributes during passive preflight unless exact show handlers have been audited. Never use nuxel_bringup (historical regulator-cycle path). Matching config now also requires successful check-only helper; malformed UTF-8 is unconfirmed. This still does not establish daemon reload, direct-client revocation, actual receiver control, or a GNSS fix. Tests added, not run in full checkout here.

### Next execution order

1. Reconcile live kernel/build/SSP ownership, use passive snapshot, inspect exact show handlers and driver paths, preserve rollback and obtain supervised scoped S1 authorization in plain output. Do not substitute cached MCU name/revision, mcu_reset OK, successful write(), or a transport ACK for a ROM response. Resolve whether the boot ROM identity is documented separately from application ASIC identity; do not accept arbitrary RPC-3 as hardware identity. If the deployed kernel gates all raw SSI I/O before ROM response, diagnose the exact prerequisite rather than looping S1. Separate S2 authorization, post-start identity and independent sensor health. No boot flash unless justified and approved.
2. Recover ME2PE/GlPe acquisition and measurement/solution contract with actual matched artifacts and independently verified vectors. Determine host vs firmware navigation calculation; do not promise a simple coordinate decoder if raw measurements require a native navigation engine.
3. Reconcile root helper configuration and actual daemon restart/invocation completion, client revocation and reconnection. Verify direct native/Flatpak permissions. Add tests for restart queue failure, changes during restart and service crash. Preserve old source prefs on migration and distinguish persisted intent, configuration confirmation and runtime enforcement. Remove raw GPS rail manipulation from generic UI/boot paths when introducing the shared lifecycle; only one verified owner and no auto-created experimental marker.
4. Location Settings: independent master, satellite and internet positioning; assistance only when implemented, optional finer Wi-Fi/IP/cell/constellations only when supported and independently enforced. Mobile data bearer is not cell-tower positioning. GPS Quick Settings changes GNSS intent, preserves network preferences, actual lifecycle ON/OFF and no stale publication; master OFF revokes both. GPS OFF need not de-energize a shared hub required by verified sensor leases. Test rapid toggles, settings edits, service restart, fresh image and three controlled reboots.
5. Native provider -> Nuxel Maps, GNOME Maps (org.gnome.Maps installed through Software), Nuxel Weather; real foreground Locate, same receiver-origin fresh fix, accuracy/age, physical movement, GPS off/on, network-only, both-off, permission revoke, no-sky/clear-sky, no-internet standalone fix, suspend/resume and regressions. Use alternate recovery before disconnecting ZeroTier. No mock or IP location passed as GNSS. Record redacted evidence and push branch/PR without merge or release.

## Session 4 (2026-12-15) — vendor artifacts re-recovered + MEIF/GlPe analyzed + kernel gate pinpointed

- Re-extracted the matching `lhd` (`6362e80d…`), `gpsd` (`50244738…`),
  `libwrappergps.so` (`4e362933…`), `gps.default.so`, and
  `android.hardware.gnss@2.0-impl.so` from the owner-local G975FXXS9DTK9
  `vendor.raw.img` with e2fsprogs debugfs 1.47.4. Hashes match prior records
  exactly; durable manifest at `~/nuxel-gnss-artifacts-DTK9/MANIFEST.txt`
  (outside Git). New doc: PWN-GNSS-MEIF-PROTOCOL-RECOVERY.md.
- Confirmed the stack is Broadcom StarFlagtail GLL `477604404_456960`
  (BCM4775x): `lhd` owns the BBD transport/firmware downloader; `gpsd` holds
  the measurement engine (`GlMeSrd*`) + HOST-SIDE position engine
  (`GlPe*`/glposeng: `GlPeLsq`, `GlPeKFAltAsst`, `GlPeFirstFix`). Firmware
  supplies the raw MEIF measurement stream (`MEIF_MEASUREMENT_MSG`,
  per-SV `SvId/RcvdST/Unc/Dpplr/Unc/SatAidFlags` + per-constellation
  GPS/GLO/BDS/GAL week/TOW/TOD), NOT a computed fix. Position record:
  `#position(TimeStamp,Lat,Lon,Unc_maj,Unc_min,Orientation,Height,Height_unc)`.
- Kernel gate pinpointed live: running kernel 4.14.253-g73727632c863-dirty
  exports `bcm477x_rpc_get_version`, `bcm_get_bcm_gps`, `nuxel_ssp_bringup_hw`
  (phase-1 ROM-sync + bring-up symbols built in, patches 0020/0023/0026
  present); `CONFIG_BCM_GPS_SPI_DRIVER=y`, `CONFIG_BCM_GPS_TTY_DRIVER=n`.
  Live hub is `mcu_probe=1 shutdown=1 resetting=1`, `mcu_resp=1 irq_en=0`,
  `tx=0 rx=0` — so SSI RX is gated by `bcm477x_hello()`/IRQ until the MCU
  leaves reset, and no unapproved hardware trial was run. See
  PWN-GNSS-S1-S2-APPROVAL-REQUEST.md for the exact scoped owner approvals.
- Full `dfcbf77a` regression suite re-verified: 20 GNSS + 79 location/policy/
  maps Python tests, Node geolocation/maps-core checks, SSP native build/check
  (offline simulated framing), lhd static inspection all PASS.
- Still blocked: S1 ROM identity (owner approval + kernel reset-gate), S2
  firmware download/start (separate approval), native receiver/position engine
  (host-side GlPe reimplementation), app acceptance.

## Session 7 handoff — physical first light proven, navigation still open

GNSS `93abc3b8` imported the sensor R6 loader (`9dbb7d21`) with single-shot selection on top of genuine sync and first reliable sequence 0, and recovered mini-ELF symbols (`91592fc0`, `93abc3b8`). PR #128 `1cda518c` records physical S1/S2, 479/479 ACKs, ROM w1=0x0004527c vs app w1=0x0006431f and kernel sensor-init notification. The trial ended with rail 0; firmware is volatile. Do not repeat S1 solely to prove the same milestone. A new live S2/powered acquisition session requires scoped authorization and coordination with the active sensor owner, not two transport owners. The GNSS Python daemon still refuses startup and is not a persistent receiver.

Corrected static analysis: 116 is the memcpy destination capacity, not a proven fixed payload length; the first GetU widths are 4,16,3 and the next path is an indirect listener callback. Resolve it and independently test actual wire semantics, acquisition start/stop, navigation data/ephemeris and time. No production decoder guesses. The symbol tool's successful open path had an undefined variable; corrected and covered with mocked-ELF/XZ tests. Re-run with matched artifacts and actual pyelftools before relying on output. The new review is offline, not hardware-deployed.

Prioritize a single continuously owned session from firmware initialization through sensor/GNSS routing and acquisition; do not launch the current guarded one-shot loader then assume firmware survives cleanup. Separate production ownership from trial guards. Prove real GNSS fix, direct GeoClue/portal clients, both Maps foreground, source-policy enforcement, GPS tile lifecycle and three reboot modes as in prior gates. Do not expose assistance or per-technology source toggles unless independently enforceable. No boot flash indicated by the successful userspace trial; preserve owner approval for any new hardware-risk operations. No merge or release.

## Session 8 follow-up — decoder structural recovery, next live acquisition gate

Agent head 80c3795e reports 18 new decoder fixtures (30 runtime checks total), matching artifact hashes, resolved GlPosEng/GlPeBatchMgr dispatch and partial host framing. On the handset the sensor supervisor owned the transport and had loaded firmware and initialized WHOAMI 0x55 / enable=3; the journal also shows a bridge kill and recovery, so stability is not proven. The GNSS agent read mcu_reset despite prior reset-on-read warning; do not repeat or describe all inspection as passive. No GNSS acquisition trial or actual fix. Sensor PR #128 head 57d8f304 includes owner/supervisor 185dbf02. Coordinate integration with that service, not a second ttyBCM opener; audit ownership atomicity and recovery, remove competing raw rail writers, use actual policy as authority. An existing rail lease is not proof of GNSS acquisition. Preserve sensor leases and real freshness through GNSS ON/OFF, no speculative nuxel_bringup or reset reads.

New decoder review fixes unconditional time reads on empty epochs, raw/scaled uncertainty, residual preservation, invalid reason gating, strict single-envelope boundaries and bit limit. These remain diagnostic offline code, not a production GNSS provider. Prioritize (1) recover exact acquisition start/stop and MEIF transport/demultiplex including ACK/NACK, (2) investigate DecodePositionBlob and ordinary full-measurement path to determine whether autonomous PVT is available, (3) capture real frames through the single shared owner under a bounded approved trial and validate reference data, (4) if needed normalize real pseudorange/ephemeris/time into licensed native solver, (5) publish through supported GeoClue, enforce settings/QS and direct client permissions, (6) both real Maps apps, offline and reboot acceptance. No main merge, flash or release.

## Session 9 review — repeated upload, new sensor evidence and PositionBlob diagnostic

The supplied session VII log starts at 4746bbf2 and ends at 80c3795e; it predates the 545da57a review and does not establish a new GNSS milestone. Keep the 90% engineering estimate (zero real fixes). The prior source corrections still require execution against the actual checkout. Sensor branch PR #128 head 280174d6 now contains evidence/pwn-sens-final-20261215-r8/REPORT.md: real changing accel/gyro samples at ~180 ms, owner four-pose calibration, Auto landscape and return, repeated transitions, two controlled sensor/orientation reboots. Deep suspend was aborted by abox_pm_notifier, not verified. The report attributes the earlier bridge exit to SSI FIFO overflow and MCU_REQ_RESP timeout; recovery succeeded. Preserve these gains; avoid any second transport owner and investigate backpressure/recovery during simultaneous GNSS and sensor traffic. Sensor success does not prove GNSS acquisition.

This review adds a raw diagnostic PositionBlob prefix decoder (16 + 32 + 32 + 32 + 2 bits from the logged disassembly at 0x3cf148..0x3cf1cc), no coordinate conversion or validity claim. The actual field semantics and remaining branch-dependent bits are intentionally unresolved; no app or provider uses these fields. Added fixed synthetic byte vectors constructed independently of the module encoder and truncation tests. They are NOT vendor or live captures. No new tests executed or hardware actions in this review. Next: exact acquisition and normal measurement commands, real shared transport capture, evaluate position producer and provenance, if required implement native solver, standard GeoClue, source privacy and real apps, offline and reboot acceptance. Do not repeat the prior session from 4746bbf2. No boot flash indicated, no main merge/release.

## Session X review — native navigation is the critical path

Uploaded IX log and branch 77c78a29 record a4152536 / 382e9226 command encoder and result documentation, a879b513 catalog, and 77c78a29 high-level CreateMeJob trace. 60 offline runtime tests passed in the agent log. Sensor PR #128 still 280174d6; final handset readback reports bridge active, shutdown=0, resetting=0, enable=0x3, rail=1. No live GNSS commands or fix. Engineering estimate 92% (not an estimate of remaining development hours); native navigation is substantial. The current disassembly supports host-side general navigation and MicroNav batching/geofence reports, not a validated general autonomous PVT shortcut. Stop repeating the PositionBlob search unless genuinely new evidence appears.

This review adds strict offline AP frame validation and a no-truncation encoder entry point, direction metadata for receive references, mask/sequence clarification and regression tests; not executed against full checkout or deployed. These validate the current encoder model only, not receiver ACK or RX framing. Prioritize a hardware-denied reference capture of the concrete standalone job's serializer/send boundary rather than endless static catalogs; record branch predicates and actual argument values, never equate CreateMeJob call listing with wire order. Separately implement a native solver adapter using public known-answer GPS observation/ephemeris datasets and independently check position/clock residuals; do not wait for the Broadcom decoder to do this. Recover ordinary measurement and navigation-message semantics, not just compact residuals. Trace exact shared-owner RPC routing/demultiplex and add tested bounded IPC without second tty owner. Then one supervised acquisition session with verified start/stop, real captures, native solver fix and all apps/privacy/reboot gates. No flash, merge or release.


## Session XI review — independent solver milestone, strict normalized input gate

Agent log final head c9f8f20d includes a0830721 (SPP), 0ee658b3 (normalization) and c9f8f20d (state). Public ALGO recorded-data comparison to RTKLIB: first epoch 0.79 m 3D solution difference, 0.665 m post-fit RMS, 11 GPS SV; next epoch 0.83 m difference. This is agreement with the reference solution, not handset accuracy. Agent reports 85 runtime tests, 76 Python location/maps/GNSS tests, SSP native and Node checks passing. Final live sensor owner active, MCU out of reset, enable=3, zero failed units. Sensor PR #128 is merged at d02d3e14 head; reconcile current main and installed owner, avoid stale whole-branch imports. No GNSS acquisition or actual handset fix. Estimate 95% engineering milestone progress, not remaining time.

New source-only adapter review rejects duplicate/non-GPS PRNs, mismatched receiver epochs, nonfinite quality fields, missing/unhealthy/mismatched/nonfinite ephemerides, missing full week and stale ephemerides (conservative nominal +/-2h fit gate); rollover test and clock-bias documentation corrected. Existing synthetic fixtures now specify a full week. This is NOT a wire decoder and cannot establish provenance merely from plausible numbers. No new runtime tests executed here. The navigation module is a useful offline prototype; direct solver needs rank/geometry, finite/residual rejection, actual configured elevation mask and covariance/fix validity review; RINEX2 parser has uninitialized tgd and ignores real TOC, and parser needs correct week/health/field handling, mixed constellation and event records. Do not ship until fixed and tested with independently pinned multi-epoch reference datasets, no numpy fallback singular-matrix clamping, ARM64 tests and true measured inputs. Do not regress the measured reference agreement. Consider established RTKLIB as independently licensed production alternative if solver robustness warrants it.

Next focus: implement hardware-denied reference harness in bounded slices (emulate serializer call boundary, then exact start/stop job transactions and normal measurement/ephemeris/time decode; no Android runtime on Nuxel). Build shared-owner GNSS multiplex IPC; a rail held by sensors is not permission or proof of GPS. Confirm command ACK and actual acquisition before requesting sky test; retain recovery and single owner. Then genuine captured observations, fix, GeoClue/portal, independently enforced location policy, GPS tile real lifecycle, both Maps foreground, Weather, no-internet fix and reboot/regression acceptance. Never read reset-on-read factory sysfs in passive scans; verify SSH host identity instead of disabling host checking. No merge/release/flash in review.

## Session XII — normal measurement layout and final integration gate

Agent checkpoint 3e5b13cc: solver qualification (d549bcf1), offline serializer harness (f4a1fbac), receive catalog and normal measurement structure. Agent reports 105 runtime and 79 location/map checks; ALGO reference agreement 0.731/0.529/0.784 m, not handset accuracy. Main's merged sensor PR #128 (9cdf9990) must be reconciled in the local checkout before modifying shared ownership; preserve existing live sensor service. No full acquisition sequence or handset satellite observation/fix yet. New review adds a diagnostic parser for normal 0x000b, fixed synthetic fixtures and corrected signedness/scales. Read the updated measurement document. Next priority is capture of actual transaction-builder inputs and outputs, including constructor/Complete lifecycle (0x4953e8/0x495674), receiver configuration and start/stop, and genuine measurement/navigation input. Never infer absolute range from the raw time words alone. Compare independent vendor captures and native output; integrate with the shared owner and only then conduct supervised outdoor acquisition. Complete provider/GeoClue/portal, independent source controls, real GPS tile lifecycle, both actual Maps apps, Weather, offline and reboot acceptance. No main merge, flash or release in this review.

## Session XVIII (2026-12-18) — relocated-vtable loader unlocks config construction

Baseline `e38933ac`. The precise Session XVII blocker ("ProgramReceiverParameters
reaches 0x54d710 with zero `GlMeSrdTransaction::Add()` calls because
`GlMeSrdAsicConfigIfc` is stubbed") is mechanically explained: the reference
harness never applied the 12,634 `R_AARCH64_RELATIVE` relocations in gpsd's
`.rela.dyn`, so every `.data.rel.ro` vtable slot was a zero placeholder.
`gnss_elf_reloc.py` now applies them, and `asic_config_harness.py` executes the
*real* `GlMeSrdAsicConfig` ctor (0x4a6538), `SetRfType` (0x4a6a38) and the
gps.xml parser `SetConfigParameters` (0x4a8c68) under Unicorn with the real
vtable graph. 5 new offline tests pass; all prior suites remain green.

### Immediate next gates (offline, no hardware needed)

1. Map gps.xml + NV values through each `GlMeSrdAsicConfigIfc` accessor into the
   concrete serializer input structs (`rf_init_type`, `rf_rccal_type`, search,
   binning, TRM/JD/RM) that `ProgramCommonParameters` (0x54b2c8, 0x1ec8) and
   `ProgramSearchParameters` (0x54d190) emit.  The config *object* now
   constructs; the accessor→field→wire value mapping is the remaining piece to
   turn constructor output into nonzero `Add()` payloads.
2. Recover the `GL_RF_TYPE` / `GL_FRQ_PLAN` enum numeric values (strings are at
   gpsd rodata 0x5baac/0x5babc/0xdd9d0) so `SetRfType` can be driven with the
   gps.xml `RfType="GL_RF_4755_BRCM_EXT_LNA"` value rather than a guessed index.
3. Trace the cross-state-machine ORDER (`GlReqSm` 0x3a5a64 → `GlMeSrdCtrlSm` →
   `GlMeSrdAcqMgrSm` → `Program*`) and the actual transactional send/ACK/NACK
   boundary through `GlMeSrdTransactionManager::SetDacData` (0x494c3c).

### Hardware gates (unchanged, blocked on owner + outdoor)

- `/run/nuxel/ssp-06_01/gnss-owner-authorized` is **absent**; owner has not
  authorized acquisition.  The phone must also be moved outdoors with open sky.
- Measurement → absolute pseudorange, ephemeris decode, native SPP fix, GeoClue/
  portal, GPS Quick Setting lifecycle, both Maps apps, Weather, and the three
  reboot modes remain gated on a real owner-mediated acquisition trace.

## Session XIX (2026-12-18) — real gps.xml + enum value mapping recovered (Gate A in progress)

Baseline `65d209c8`. Extracted the *real* beyond2lte `/etc/gnss/gps.xml`
(1847 B) from the matched G975FXXS9DTK9 `vendor.raw.img` (debugfs 1.47.4) into
the owner-local artifact dir (NOT committed). Resolved the gps.xml attribute
strings to their numeric enum values using the *actual* string->enum tables
embedded in gpsd `.data.rel.ro` (recovered, not guessed):

- `RfType = GL_RF_4755_BRCM_EXT_LNA`            -> `GL_RF_TYPE = 0x23`
- `FrqPlan = FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB` -> `GL_FREQ_PLAN = 0x2f`
- `MultiCarrRFMode = GL_MULTI_CARR_RF_MODE_L1`  -> enum `0x1`
- `MultiCarrLnaMask = L1_EXT_ON`                -> bitmask (GpsReadMultiCarrLnaMask 0x2b4788)

New `asic_config_tables.py` reads the RF-type (base 0x787620), frequency-plan
(base 0x787870) and multi-carrier-mode (base 0x7881f0) tables from the
relocated image and `test_asic_config_tables.py` pins the three enum
resolutions. `asic_config_harness.py::drive_real_config` now applies the real
ASIC identity + RF type, and a new test proves `GetRfType -> 0x23` and
`GetHwAsicVersion -> 0x4775b0` after the drive (previously both were 0).

Key correction confirmed dynamically: `SetConfigParameters` (gps.xml parser)
does NOT populate RfType/FrqPlan; those come from the GL settings layer
(`GlSettingsImpl::SetRfType` 0x3894b0 / `SetFrequencyPlan` 0x387300).  The
config object has `SetRfType(0x4a6a38)`, `SetClockFrequency(0x4a88c4)`,
`SetCntinConfiguration(0x4a88b4)` but no own frequency-plan setter; FrqPlan is
materialized by `SetHwAsicVersion(0x4a7210)` + RF init register tables.

Still open (offline): drive `GlMeSrdRfInit4755::GetRfInit` (0x4baffc; RF version
at `[this+0x840]`, output `rf_init_type` at `[this+4]`) and the rccal table to
emit real `rf_init_type`/`rf_rccal_type`, then feed them through the already
byte-exact `esw_gcm_rpc_rf_set_frequency_plan` (0x498d88) to capture nonzero
`GlMeSrdTransaction::Add()` bytes. Hardware gates unchanged (owner absent).

### Session XIX continued — real-config accessor graph captured (Gate A boundary pinned)

The `acquisition_driver_harness.py::capture_config_accessors()` drives the real
config (ctor + SetHwAsicVersion(0x004775B0) + SetRfType(0x23) +
SetConfigParameters(gps.xml)) and records each serializer-input accessor.
Verified real values after offline construction:

- `GetRfType = 0x23`, `GetHwAsicVersion = 0x4775b0`,
  `GetImageAsicVersion = 0x4775b0` (BCM47752 confirmed).
- `GetNumMemoryBins = 0x6e` (110), `GetMILengthsMs = 0x3e8` (1000 ms),
  `GetMaxNumParallelAcqs = 0x10` (16), `GetMaxNumParallelTrks = 0x30` (48),
  `GetMaxNumParallelSnfs = 0x14` (20).
- `IsMiniMe = 0`, `IsMultiCarrSatSupported = 0`.

Firmware-capability-gated (stay zero without a live ASIC capability report, and
are deliberately NOT fabricated):

- `GetMaxNumSats = 0`, `GetMaxNumCarriers = 0`,
  `GetClockFrequencyHz = 0` (via `[+0x1c]`, set by `SetClockFrequency` 0x4a88c4),
  `GetSampleClockHz = 0.0` (a *double* returned in D0 from `[+0x30]`, NOT an
  integer pointer — prior readings misread X0).

Setter signatures recovered for the remaining config graph:
  `SetClockFrequency(this, u32 clock_hz, u16)` -> [+0x1c], [+0x20]  (0x4a88c4)
  `SetCntinConfiguration(this, u32, u16, u16)` -> [+0x38], [+0x3c], [+0x3e]  (0x4a88b4)

The FrqPlan `FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB` (0x2f) -> clock/cntin values
are materialized by the ASIC-init path, not by the config ctor/setters.  The full
0x54ade8 programmer walk additionally requires the GlReqSm/GlMeSrdCtrlSm
interface graph (its indirect dispatch reaches a deep .data.rel.ro vtable at
0x7a9278); that remains the next offline slice, still never fabricated.

### Session XIX continued — FrqPlan -> clock materialization recovered

`GlSettingsImpl::SetFrequencyPlan` (0x387300) uses a 52-entry jump table (base
0x1311f0, halfword offsets) over the GL_FREQ_PLAN enum.  For the beyond2lte
`FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB` (0x2f -> index 46 -> branch 0x3877e0):

  clock frequency = 0x2EE0000 = 49,152,000 Hz (49.152 MHz)
  2 ppm coefficient  = 2e-06 (double)
  300 ppb coefficient = 3e-07 (double)

The FrqPlan name is a literal encoding of these values.  Verified end-to-end:
`SetClockFrequency(config, 0x2EE0000)` (0x4a88c4) -> `GetClockFrequencyHz()`
(0x4a88d0) == 49152000, closing the `[+0x1c]` clock-frequency gap noted above.
This is recorded in `asic_config_tables.py` (`CLOCK_HZ_26MHZ_49_152MHZ_300PPB`)
and pinned by `test_asic_config_harness.py::test_frq_plan_clock_frequency_...`.

Remaining config-graph gaps (still not fabricated): the count-in (CNTIN) fields
(`SetCntinConfiguration` 0x4a88b4 -> [+0x38]/[+0x3c]/[+0x3e]) and the
firmware-capability resource limits (`GetMaxNumSats`/`GetMaxNumCarriers`).

### Session XX — capability claim CORRECTED + real object-graph walk

The last paragraph above is **superseded**.  `GetMaxNumSats` (0x4ad95c, reads
`[cfg+0x34f]`) and `GetMaxNumCarriers` (0x4ada4c, reads `[cfg+0x351]`) are NOT
firmware-capability gated.  They are populated by the per-chip branch of
`GlMeSrdAsicConfig::SetRfType` (0x4a6a38):

  0x22 GL_RF_4755_BRCM          -> asic family 3 (Pike)  sats 70 carriers 3
  0x24 GL_RF_4755_BRCM_1P3V     -> asic family 3 (Pike)  sats 70 carriers 3
  0x23 GL_RF_4755_BRCM_EXT_LNA  -> NOT HANDLED, family 0, sats 0 carriers 0

The beyond2lte gps.xml literal `GL_RF_4755_BRCM_EXT_LNA` is 0x23 and hits the
"not supported" log path (0x4a6be0).  With family 0 no EswRpc encoder is built
(0x4986c8) and `ProgramReceiverParameters` emits zero `Add()` calls.  Whether
the real product normalizes EXT_LNA to the base 4755 RF type before
`SetRfType` is unresolved — do not claim BAM-A until it is.

The harness now constructs the real `GlMeSrdTransactionManager` (0x494a98) and
real `GlMeSrdReceiverParametersProgrammer` (0x5497d4) and runs the real
0x54ade8 walk.  With Pike it emits 10 real `Add()` calls (method 0x4 sub 0x2
`0140301430000000`, then sub 0x4 sm_set_all rows incl. 0x6e=110 memory bins),
then stops at the `GlMeReceiverParametersIfc` virtual `[vtable+0x78]` in
`ProgramCommonParameters` (0x54b330).  That receiver-parameters object graph is
the next dependency (not fabricated).

CNTIN (`SetCntinConfiguration` 0x4a88b4), RF calibration, the remaining
serializers, start/stop and ACK/NACK remain open.

Test-fixture note: `test_lhd_response.py` needs the owner-local matched vendor
`lhd` binary at `packs/sensors/acquired/vendor-bin-hw-lhd` (sha256 6362e80d…,
318024 B; `packs/` is gitignored).  When present: 57 passed, 1 skipped; when
absent the suite now skips with an explicit fixture reason instead of failing.

## Session XXI (2026-12-18) — Pike unlock: RF 0x23 → 0x22 normalization

Baseline `2d596c2a`.  The Session XX open question "does the vendor normalize
EXT_LNA to the base 4755 type?" is **answered yes**: matched gpsd rewrites
`GL_RF_4755_BRCM_EXT_LNA` (0x23) → `GL_RF_4755_BRCM` (0x22) in
`GlDbgCodec::Write/Read(GL_RF_TYPE)` (0x2e75b0 / 0x2db148) and in
`GlPeAsicCfgData::Deserialize` (0x3e491c..0x3e4940).  The production branch is
the 0x22 Pike branch (family 3, 70 sats, 3 carriers); external LNA comes from
the LNA mask on 0x22.  `asic_config_tables.normalize_rf_type_for_config` and
`acquisition_driver_harness.run_receiver_parameters_real("production")`
implement it; tests pin it (`test_rf_type_0x23_normalizes_to_0x22_pike_branch`,
`test_production_rf_normalization_matches_pike_branch`).

Still open: the `GlMeRxParams` object graph (boundary mapped: vtable 0x79dfb0,
0x791580, rRxIfc 0x475924, static blob 0x7916f0), CNTIN, remaining serializers,
start/stop, ACK/NACK, the deployment disparity (installed bridge predates the
GNSS lease code) and the outdoor runner.  Outdoor readiness NOT claimed.

## Session XXII (2026-12-18) — receiver graph pinned + native lifecycle/runner deployed

Baseline `b9beda23`, ending `86689940`.  No acquisition (auth gate absent).

- **Receiver graph pinned** (not a blocker anymore): `GetAllCnstlTrkParams`
  (0x79dfb0+0x78 → rRxIfc 0x475924 → GlMeRxParamStd 0x791580+0x78 = 0x476da8)
  returns `dataobj[+0x30] + 0x38 + constellation*0xc8`.  Remaining gap is the
  *payload value* reconstruction, not a missing dispatch (see
  PWN-GNSS-TRANSACTION-SERIALIZER.md §12).
- **New native modules** (zero Android deps): `nuxel_gnss_acquisition.py`
  (bounded start/stop/ACK/NACK/timeout/cancel lifecycle), `nuxel_gnss_transaction.py`
  (10 genuine JD records + byte-exact rf/sat surfaces; DAC == reference), and
  `nuxel_gnss_runner.py` (preflight/dry-run/outdoor, fail-closed).  25 new tests.
- **Deployed + live-verified**: updated bridge/mcu_owner/meif_framing + 3 GNSS
  modules; firmware + sensors re-verified post targeted restart; GNSS lease idle.
- **Still open (block first genuine fix)**: full common/search/tracking payload
  serializers; CNTIN; RF calibration.  These are payload-value reductions now
  precisely located.  See PWN-GNSS-SESSION-XXII-OUTDOOR-READINESS.md.


## Session XXIII correction and checkpoint (2026-12-18)

See `docs/hardware/gps/PWN-GNSS-TOTAL-BLOQQAHGEDDON-FINAL-ACCEPTANCE.md`
for the current acceptance ledger. The real receiver adapter address point is
0x791570; +0x78 is 0x476cdc (array-base accessor), not 0x476da8.
Fixing the overly broad math hook and executing rRxIfc lets the bounded
receiver-parameter slice complete with 271 Add records. Native search/binning
serializers match all 259 reference outputs; the ten-record native prefix now
also matches after fixing a missing byte. This does NOT verify full production
initialization, CNTIN, RF calibration, acquisition ordering or tracking needs.
The outdoor runner was preparation-only and has no acquisition loop; it now
fails explicitly even with authorization. No genuine measurements, navigation
data, absolute pseudoranges, handset fix, app acceptance or reboot qualification
were obtained. Earlier readiness and completion estimates are superseded by
these explicit gates. Next: initialized RF subtype/reference-clock and CNTIN
caller values, common serializers, full start/stop ordering and owner IPC loop.


## Session XXIV (2026-12-18)

Native 904-byte common and 52-byte band-noise serializers now match the
reference walk and differential encoder tests. Real settings construction and
bounded SetAsicParams execution distinguish 26 MHz reference clock from
49.152 MHz CNTIN; the former 49.152 MHz SetClockFrequency round trip was not
production propagation evidence. Full production RF/CNTIN wire/transaction
and live acquisition remain blocked. No new measurement, navigation, provider,
Maps, UI or reboot acceptance. See the Session XXIV section in
`docs/hardware/gps/PWN-GNSS-TOTAL-BLOQQAHGEDDON-FINAL-ACCEPTANCE.md`.
