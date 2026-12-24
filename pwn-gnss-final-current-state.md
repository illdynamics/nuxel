# PWN GNSS FINAL — current state (2026-12-13)

## Operation XLII continuation (2026-12-21)

The handset currently runs kernel #18 with MCU firmware loaded (boot
`a1f27aaa-596c-4e5f-9879-a151ba3b46e2`, serial 2), an active shared SSP
bridge and no GNSS acquisition. The prior post-ACK result-file absence was
caused by an 8-second client poll against the bridge's 10-second probe window;
it is not evidence of a zero-byte firmware response. The XLI log still shows
only one correlated RPC-3 per healthy firmware instance, followed by RPC-24
notifications and the SSI RX-zero storm. No sustained transport BAM or
satellite first light has been demonstrated. See `evidence/opxli/LEDGER.md`
for the bounded next experiment and exact rollback gate.

## Scope and evidence
Baseline main 122f48d1cfc6ac2787bf14fdcdfb71334e24bf6f, v0.9.73-beta, tree c206b0677378675cd842b5255d0e8279fd51700b. Target SM-G975F/beyond2lte Exynos 9820. GitHub recursive tree: 24,991 entries, not truncated. Relevant source files and historic evidence inspected through GitHub, not a local full clone/build. No handset access, no newly observed fix, no flash. The legacy branch nuxel/r25-gps-gnss-openstreetmaps is diverged (2 ahead, 683 behind; merge base e2aaf66951570a8e86211cb8b48060e6cd6773dd); only unique file PROMPT-R25.md, planning only. Relevant requirements carried forward in the mission rather than merging stale history. Sole open PR at inspection #123, release/v0.9.71-beta, 39 filenames and no GNSS/GPS/location/maps/weather/SSP/GeoClue filename matches. Other generically named branches still require local all-ref content audit before claiming exhaustive coverage. No main modifications.

## Evidence chronology and real blockers
- docs/beta-finalization/live/PWNAGE-64000-GNSS-REPORT.md and diagnostics/pwnage-91000/hardware/gnss-status.txt report /dev/ttyBCM, SPI17.0 bound to brcm gps spi, /dev/bbd_patch loader, no NMEA, no consumer, BLOCKED_FIRMWARE. Historical, not current truth.
- docs/hardware/gps/GPS-TEST-REPORT.md sections 2 and 6: kernel embedded patch read from /dev/bbd_patch 897113 bytes, AsicVersion 0x004775B0, Name bcm_sensorhub_a1, decoded length 438895; file SHA-256 0b53f3b04bfb3d5c19727aac1e33e7a44693a2c01be37bfd1ea3b0ef4e859d72; blob SHA-256 56e8b1ea4b34077f0c5c31b54c8619343d95d4f109c8ae54b99ed54a6b1e6d2d. Historical power 0→1→0, open transport, control writes, hardware rev AP=2 HW=1. These do NOT prove patch acceptance or running firmware.
- docs/hardware/gps/GPS-BLOCKERS.md B0 (2026-11-12): zero bytes in 3 s passive receive window, SPI counters zero, TX frames no RX, mcu_test NG,NG,NG, reset reports lhd is NULL or resetting, opening bbd_sensor and writing ESW:READY did not fix; chip-ID retries, ssp_down true. B1: proprietary initialization/acquisition and solution RPC semantics missing. B2 outdoor tests not reached. Old suggestion of Android compatibility is NOT a production option for this mission.
- services/nuxel-gnss/README.md is newer: labels BCM47752, says matched Samsung lhd/runtime recovered for isolated analysis; run_session returns INITIALIZATION_PROTOCOL_UNVERIFIED before touching hardware, exit 2 accepted by optional service. Historical BCM4773 labels are inconsistent with newer analysis. Do not equate chip marketing family, DT name and ASIC identity; resolve on exact board and matched firmware.
- tools/s10plus/ssp-runtime/README.md documents static initializer inspection, exact matched binary, strict hardware-denied trial, Unicorn synthetic callback and wire replay, version comparison and DONE cleanup, F1 record serializer and reliable queue, synchronization continuation. Simulated ACK or queue drain does not prove MCU acceptance. No live hardware mode in that trial. References reports/SSP-PROTOCOL-CONTRACT-2026-11-17.md and reports/SSP-FIRST-LIGHT-FINAL-RECOVERY.md; the former returned 404 on main, locate moved reports in checkout or history. Recover local owner-only artifacts; do not assume public binaries exist.
- Native BBD helpers services/nuxel-gnss/src/nuxel_bbd_tl.py, nuxel_control.py, nuxel_lhd.py; tests for framing, firmware parser, protocol gate. tools/s10plus/ssp-native/Makefile and tools/s10plus/ssp-runtime contain additional shared work. /dev/ttyBCM is binary BBD, not NMEA. Do not run generic gpsd against it.
- services/nuxel-bridge/src/gnss_inventory.py still has BCM4773-only labels, empty verified hash table, rejects names containing 47752, treats /dev/bbd_patch only as loader and reports missing standalone firmware. It correctly distinguishes file presence from accepted firmware but fails to describe known historical embedded patch evidence. Canonical inventory must use exact device identity and safe verified metadata, not read hardware from the sandboxed bridge or blindly trust cached historical evidence. configs/nuxel/gnss/gnss.json and tools/s10plus/a33/nuxel-gnss-diag.sh share legacy taxonomy. Inventory still reports fix_supported false; correct until native provider proven.
- services/nuxel-bridge/src/bridge.py LocationConnector holds a single global location policy at /var/lib/nuxel/permissions/location-policy.json, GeoClue client, cached fix and acquisition leases. GeoClueConnector uses free-text Description for source identification; before this prep GPS substrings won over network words. Source-only correction on this branch prevents free text alone establishing GNSS and gives known network evidence precedence. New native trusted adapter required.
- pwa/nuxel-common/geolocation.js and maps-core.js previously allowed conflicting network/satellite flags to present a GNSS fix. Prep normalizes network evidence ahead of satellite flags, with regression cases in tests/pwnage42000/test_geolocation_shim.js. tests/a72/test_location_provider.py adds a classifier test. These are source changes only, not executed or built here. Run complete suite and review other consumers.
- services/nuxel-s10/geoclue/geoclue.conf enables IP + Wi-Fi, disables network-nmea/modem GPS/3g/static source. configs/s10plus/geoclue/geoclue.conf is another configuration; resolve deployment precedence. Existing per-app permissions, native GeoClue agent and policy must remain intact. Global on/off is not independent source control.
- Settings pwa/nuxel-apps/settings/location-maps.js renders diagnostics, acquisition and tile config; independent source controls missing. pwa/nuxel-apps/maps/js/maps.js and pwa/nuxel-apps/weather/js/weather.js use shared geolocation/bridge. Map tile network and forecast HTTP are different from network location. Historic November 12 Maps used network_wifi ±25000 m and Weather loaded live forecast; permissions and lease fixes verified then. No satellite coordinates proved.
- Historic test report cites 67 Python + 35 Node tests (historical counts, not a current run). Existing tests/a72/test_location_provider.py, test_maps_location_integration.py, test_maps_core.mjs, tests/pwnage42000/test_gnss_provider.py, test_geolocation_shim.js, tests/pwnage64000/test_gnss_completion.py, services/nuxel-gnss/tests, A33 fixtures. Re-run and distinguish fixture from live tests.
- Third-party app via Software, system-wide permission enforcement, standalone GPS policy, assisted GNSS isolation, cold/warm fix, physical movement, suspend/resume and reboot all remain unverified.

## Completion gates
G0 baseline identity/rollback; G1 verified matching patch and protocol semantics; G2 real acknowledged firmware init and stable MCU; G3 real receiver-originated solution; G4 native daemon/provider/leases; G5 independent privacy policy across bridge and native clients; G6 Maps, Weather and third-party maps live; G7 cold/warm/movement/offline/revocation/reboot/regressions. Only G0 historical inventory and portions of G1 transport have evidence. No claim of current hardware completion. See pwn-gnss-final-implementation-plan.md.

## Follow-up cross-branch SSP audit and selective import
Branch cs/ssp is 21 commits ahead / 474 behind main (compare capped at 300 files); ds/ssp is 6 ahead / 474 behind; feat/ssp is 1 ahead / 476 behind and planning-only filename. Current parallel cs/pwn-sens-final snapshot cd0621b0005d0f5577d9e33ed9c64d554a591b1c is 2 ahead / 0 behind, 197 changes. This is the preferred source of shared native tooling, not a wholesale merge. Four files imported byte-for-byte from that pinned snapshot: tools/s10plus/ssp-native/Makefile, tools/s10plus/ssp-native/nuxel_bbd_flash.c, tools/s10plus/ssp-native/tests/test_nuxel_bbd_flash.c, tools/s10plus/ssp-native/tests/test_nuxel_bbd_negative.c. This includes the distinct ROM-only probe, full download boundary, negative tests and Makefile gate. They are experimental tools and NOT auto-started or physically verified. Do not execute live modes without separate owner permission and prior kernel/transport safety audit. Other SSP changes (especially old 0023/0025/0027/0028/0029 kernel patches and orientation service) are not blindly imported; main already contains a native downloader and patch history, and parallel sensor work owns that integration.

Read cs/ssp reports SSP-06_01-GNSS-SERVICE-REMEDIATION.md, SSP-06_01-MCU-ROOT-CAUSE.md, SSP-06_01-STAGE-06-HANDOFF.md and SSP-05_16-GNSS-POWER-TIMELINE.md. On 2026-11-23 the older deployed LHD had asserted GPS_PWR_EN for ~24 seconds at boot and sent synthetic ESW:READY; it was replaced with the fail-closed code, disabled, and gated by a runtime authorization file. Historical live proof: exit 2, no hardware calls, rail 0, no tty/control/sensor holders, no failed units; rollback hashes verified. The change was device-local, not reflected in the main unit. This branch adds the same missing start condition and disables automatic retries in the unit itself. Do not enable the authorization file automatically; retain boot-safe policy and check packaging/install presets. Unit and imported tools are not executed here.

SSP report root-cause and handoff disagree about whether MCU_REQ/RESP is a readiness signal: root-cause notes SPI I/O aborts before handshake; final handoff explicitly classifies it as per-burst preamble, not proof of ROM readiness. Treat latter as conservative constraint, verify exact deployed kernel. Stage 06_01 reports native downloader RPC ids 0/3/5/46/55 and structural patch verification, but ROM identity and post-download version were NOT_RUN. Unknowns: RF rail/ROM-ready settle, autobaud 32 vs 36, domain sharing and recovery of actual MCU state. Do not infer firmware first light. Separate approved ROM identity test (S1) from actual patch/application start (S2); no exploratory regulator cold-cycle; no automatic nuxel_bringup sysfs path (historic patch could cold-cycle regulator). The final report requires valid ROM id-3 GetVersion and post-download ASIC 0x4775b0 with owner health check. These gates are shared with sensor work; coordinate before deploying conflicting kernel or opening transport.

## 2026-12-15 execution checkpoint (live handset + policy implementation)

- Live SSH to `root@10.11.12.99` verified the target as SM-G975F/beyond2lte
  (`Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820`), kernel
  `4.14.253-g73727632c863-dirty #6`. Required device nodes and `spi17.0 -> brcm gps spi`
  are present. `nuxel-gnss-lhd.service` is disabled/inactive with condition unmet;
  no `/dev/ttyBCM` holder; MCU remains `mcu_probe=1 shutdown=1 resetting=1`,
  `sensor_state=0x3feff`, enable `0x0`; no live GNSS fix.
- Fixed a live userspace-state defect: `nuxel-interface-state.service` had restored
  `gps=on` from `/var/lib/nuxel/interfaces.json` despite location policy OFF,
  asserting `GPS_PWR_EN=1` at boot. Set persisted GPS intent off, verified rail `0`,
  and hardened `services/nuxel-s10/bin/nuxel-interface-state` to fail closed unless
  both master and `gnss_enabled` policy are enabled. No hardware trial or flash.
- Implemented independent persisted policy switches in the bridge: master,
  standalone GNSS, internet location, assisted GNSS (`set_source_policy`,
  `LocationSetSourcePolicy`, source filtering, cache/lease invalidation), wired
  Settings controls and HTTP API mapping, plus scoped root helper
  `services/nuxel-bridge/src/location_source_policy.py` for GeoClue IP/Wi-Fi
  provider flags. GeoClue currently still has IP/Wi-Fi enabled until the helper/unit
  is deployed; strict provider-side enforcement is not yet live-verified.
- Deployed userspace bridge/API/interface-state/Settings files to the handset with
  rollback snapshot under `/var/lib/nuxel/pwn-gnss-final/rollback-20261215T1225Z/`;
  bridge active, status reports location disabled/no coordinate, rail `0`.
- Offline validation: native SSP Makefile check PASS; runtime helpers check PASS;
  protocol replay PASS (simulated `hardware_verified=false`); 57 passed/1 skipped
  hash-matched `lhd` Unicorn tests; 20 nuxel-gnss tests; 64 bridge/location/maps
  pytest tests including 10 new source-policy tests; Node geolocation (23) and
  maps-core (17) checks PASS.
- Remaining gate is unchanged: no owner-approved S1/S2 MCU trial, no physical
  GetVersion/download acceptance, no recovered GNSS acquisition/position RPC
  contract, no receiver-originated fix, and no application acceptance pass. See
  `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md` for full matrix and rollback.

## 2026-12-15 session 2 — provider-side source enforcement live-verified

- Regression found on the branch: `tests/a72/test_location_provider.py` had
  8 failures after `4f82a406` tightened unknown-source handling. A legacy
  master-only toggle (`set_enabled(True)` on a document with no independent
  source keys) lost its historical internet-location meaning. Fixed in
  `LocationConnector._write_policy` (only a legacy document gains
  `network_enabled=True`; explicit source preferences are never rewritten) and
  covered by two new tests. Whole relevant suite now 94 passed.
- Root GeoClue reconciliation is now real and live-verified on the handset:
  - `services/nuxel-bridge/src/location_source_policy.py` was rewritten to
    verify the effective on-disk `[ip]`/`[wifi]` `enable=` readback (success
    only when it matches the persisted policy), offer `--check`, and
    `systemctl try-restart` a *running* geoclue after an actual change.
  - New `nuxel-geoclue-source-config.path` systemd unit triggers the root-owned
    helper whenever the unprivileged bridge atomically replaces
    `/var/lib/nuxel/permissions/location-policy.json`; the `.service` oneshot
    is boot-ordered `Before=geoclue.service nuxel-bridge.service`.
  - `bridge.GeoClueConnector._apply_source_config` no longer assumes its own
    (unprivileged) write: `source_policy_enforced` is derived from effective
    readback with a bounded (1.5 s) convergence wait.
  - Packaged in `images/s10plus/build-phone-rootfs-inside-fedora.sh`,
    `scripts/nuxel-deploy-live.py`, `tools/s10plus/verify-fedora-phone-rootfs.py`.
  - Live on the handset: deployed with rollback under
    `/var/lib/nuxel/pwn-gnss-final/rollback-20261215T113253Z/`, units enabled and
    `nuxel-geoclue-source-config.path` active, `NRestarts=0`.
    `LocationSetSourcePolicy` network→gnss-only and gnss-only→network both
    returned `source_policy_enforced: true`, the helper journal showed
    `changed:true` with effective readback, and `/etc/geoclue/geoclue.conf`
    followed the policy (`enable=true`↔`false`). Policy was restored to the
    pre-session `{"enabled": false}` state afterwards; rail remains `0`,
    `nuxel-gnss-lhd` inactive, MCU still `mcu_probe=1 shutdown=1 resetting=1`,
    no failed units.
- Matching vendor artifacts now extracted from the owner-local Android 10
  G975FXXS9DTK9 `vendor.img`: the hash-matched `lhd`
  (`6362e80d…`, the Unicorn-tested binary) plus the matching `gpsd`
  (`50244738…`) and `libwrappergps.so`. Architecture established: `lhd` owns
  the BBD transport; the position engine (`GlPe*`) and `ME2PE_*` measurement
  stream decoding live in `gpsd` (aarch64 only, not used in production). The
  ME2PE message-id/format decode remains unrecovered — no guessed decoder was
  merged.
- Handset availability: the handset rebooted once mid-session (12:23 local,
  not caused by any command in this session); it was reachable again and every
  probe was re-verified after the reboot.

## 2026-12-15 session 8 — MEIF compact-measurement listener resolved (offline)

- Recovered the checkpoint (`4746bbf2`), verified live handset reachability
  (`root@10.11.12.99`, beyond2lte/Exynos9820, kernel 4.14.253-g73727632c863-dirty).
  The sensor agent's `nuxel-ssp-bridge.service` is the active shared-MCU owner
  (firmware RAM-loaded `WHOAMI 0x55`, `nuxel_stream enable=3`, rail=1, stable
  after an earlier recovery loop). No GNSS/SPP hardware trial was run.
- Resolved the 0x8001 compact-measurement listener by tracing constructor call
  sites, vtables and ELF relocations in the hash-matched `gpsd`
  (SHA-256 50244738…):
  - codec stores its `GlPe<If>&` (3rd ctor arg) at `this+0xc28`; the handler's
    indirect vtable call slot `+0x18` reaches `GlPosEng::SetBlobData`
    (vtable @0x78e218, called slot @+0x28), not a listener.
  - `GlPosEng::SetBlobData` -> `GlPeBatchMgr::ProcessBlobData` (0x3ce60c),
    dispatched by 3-bit `MEIF_BATCH_BLOB_TYPE` to `DecodeGnssBlob` (0),
    `DecodeNoMotionBlob` (2), `DecodePositionBlob` (3), `DecodeSensorBlob` (5),
    host/MCU time-delta (6); 1=WiFi unsupported.
  - Bit order is LSB-first across little-endian u32 words (GlBitBuffer::GetU
    0x34af48); GetS is two's-complement.
  - Recovered the enum name tables (BATCH_BLOB_TYPE @0x78e0e8, reason
    @0x78e120) and the byte jump table @0x131ea8.
  - Recovered the full DecodeGnssBlob layout: header GetU(4 num SV)/GetU(32
    batch time)/GetU(30 epoch A)/GetU(27 epoch B); per-SV 6(SV code),6(flags),
    5(CN0*2),24s(code-phase/doppler *3/1e9, GPS SV 1..32 only or SV 52..65
    alternate),5(uncertainty),17s(pseudorange /1e10),4((v+1)*1e-9). Both 24-bit
    reads are mutually-exclusive constellation paths, verified from the two
    b.hi guards (0x3cebb4 / 0x3cec08).
  - Verified `.rodata` scaling constants: 1000.0, 1e9, 1e10, c=299792448.0 m/s,
    0.001, 1e-9.
- Implemented `tools/s10plus/ssp-runtime/meif_codec.py` (bounds-checked native
  decoder) and `test_meif_codec.py` (18 passing offline tests), wired into the
  ssp-runtime Makefile `check` target. New validated doc
  `docs/hardware/gps/PWN-GNSS-MEIF-CODEC-LISTENER-RESOLVED.md`.
- Committed as `3f7b1e61` on cs/pwn-gnss-final. No push yet (pending review of
  remaining session work), no merge, no flash, no position claimed.

Still open: acquisition start/stop RPC contract (GlMeSrdAcqMgr/GlReqSm side),
the exact numeric semantics of the 32/30/27-bit header time fields and the
flag-word bit meanings (require genuine vectors), native navigation engine
integration, and the physical S2/powered acquisition session (owner-authorized
but requires sensor-agent coordination and is not yet exercised).

## 2026-12-15 session 10 — host->firmware MEIF command encoder implemented (offline)

- Recovered the checkpoint `7c6ad25f` (fast-forward from `80c3795e` through
  `545da57a`), verified all five matched vendor artifacts
  (`~/nuxel-gnss-artifacts-DTK9/`) hash-identical via
  `verify_gnss_artifacts.py` (lhd 6362e80d…, gpsd 50244738…, libwrappergps
  4e362933…, gps.default.so, android.hardware.gnss@2.0-impl.so).
- Live handset `root@10.11.12.99` (WIN-CLIENT spoof hostname, beyond2lte /
  Exynos 9820, kernel 4.14.253-g73727632c863-dirty) reachable over ZeroTier.
  The sensor agent's `nuxel-ssp-bridge.service` is the active single
  `/dev/ttyBCM`+`/dev/bbd_sensor` owner (pid 68232); `GPS_PWR_EN=1`, MCU
  `mcu_probe=1 shutdown=0 resetting=0 enable=0x3`, live accel+gyro. No second
  transport was opened, no firmware re-supplied, no reset-on-read attributes
  read during passive work.
- Implemented the exact host->firmware command encoder from direct disassembly
  of `gpsd` (GlMeMeifCodec): `WrapPacketAndSend` 0x485b08 (frame `a5 93`,
  0xa5 byte-stuffing, `a5 68` tail), `SendMicroNavConfig` 0x8183 (18-byte,
  +0x114 byte-sum checksum), `SetHeartbeat` 0x8185 (14-byte, +0x112 checksum),
  and `EncodeData` 0x8002 envelope (vtable-dispatched, no direct caller).
  New `tools/s10plus/ssp-runtime/meif_command_frame.py` +
  `test_meif_command_frame.py` (16 passing fixed-byte tests), wired into the
  ssp-runtime Makefile check.
- Answered Phase 3 definitively: `DecodePositionBlob` (0x3cf0fc) decodes a
  MicroNav low-power batching/geofence `GlMicroNavFixStatus`, NOT general
  autonomous PVT; the three 32-bit coordinate words are stored raw (0x30be84
  is a plain `array[selector]=raw` store) and converted elsewhere; general
  continuous navigation is host-side `GlPosEng` (GlPeLsq/GlPeKF) consuming raw
  `BLOB_GNSS_MEAS`. No general on-chip PVT shortcut exists.
- New doc `docs/hardware/gps/PWN-GNSS-MEIF-COMMAND-ENCODER.md` records the
  exact wire format and the Phase 3 conclusion.

Still open and unchanged in priority order: the exact `j`/`t` MicroNav Config
payload words and the complete minimal acquisition command ORDER (GlReqSm /
GlMeSrdCtrlSm / GlMeSrdAcqMgr / GlMeSrdReceiverParametersProgrammer vtable
trace), normal continuous measurement decoding (ephemeris / absolute
pseudorange / receiver time — the 17-bit residual is NOT a pseudorange), the
native host navigation engine (RTKLIB adapter or reimplementation), the
physical powered acquisition trial through the single shared owner, production
service/GeoClue/portal integration, both Maps applications, offline sky test,
reboot persistence, and regression. No hardware command was sent, no fix
claimed, no merge/release.

## 2026-12-15 session IX — full MEIF send-direction catalog + transport path verified (offline)

- Checkpoint `7c6ad25f` confirmed (matches `origin/cs/pwn-gnss-final`); all five
  DTK9 artifacts hash-verified via `verify_gnss_artifacts.py` (identity ok,
  `hardware_verified=false`). Sensor infrastructure live on handset: `nuxel-ssp-bridge`
  active (supervisor 67109 + bridge 68232), single owner of `/dev/ttyBCM` and
  `/dev/bbd_sensor`, MCU `whoami 0x55`, `enable=0x3`, rail 1, fresh accel+gyro.
  No second transport opened, no hardware trial, no fix claimed.
- Recovered the complete send-direction MEIF message-id catalog by cross-referencing
  immediate `mov wN,#0x81xx` constants against producer-family symbol boundaries in
  the matched `gpsd`. Three families own the ids:
  - `GlPePexHostEncoder` (0x47d490..0x47e2f8): 0x8181/0x8182 (SendMicroNavLto),
    0x8183 (SendMicroNavConfig), 0x8187 (SendAsstTime), 0x818b (SendAsstPos),
    0x818c (SendMicroNavFixStatus), 0x818e (SendReqInfo/SendUtcTimeAiding),
    0x81d0 (SendNvMemInfoToMicroNav).
  - `GlMeMeifCodec` (0x485b08..0x487528): 0x8002/0x8004, 0x8183, 0x8185, 0x818c.
  - `GlMeSrdReceiverParametersProgrammer` (0x5497d4..): 0x8101..0x81f9 receiver
    search/track/common parameter blocks, funnelled through transaction helper
    0x5d0094 (serialization walk 0x74acd0..0x74b1c0). 0x81b5 (27 refs) left UNKNOWN.
  New modules `meif_message_catalog.py` + 6 tests, wired into ssp-runtime `make check`
  (all pass). Documented in PWN-GNSS-MEIF-COMMAND-ENCODER.md §6.
- Established the `j`/`t` MicroNav Config args are opaque passthrough values:
  `GlPePexHostEncoder::SendMicroNavConfig(j,t)` (0x47d974) stores them verbatim;
  they are produced by `GlReqSm` (not the encoder). `GlDineCtrl::SetSensorHubConfig`
  (0x4815f8) masks t with 0xffffffe8 (low 3 bits cleared) — recorded fact, semantic
  not yet reduced. No bit-level j/t meaning claimed.
- Confirmed the transport path: `gpsd` (GlPe position engine + GlMeMeifCodec) ->
  `GlLhdInterface::SendMessage` (lhd 0x1b17c) -> `LhdAsicCom` -> `/dev/ttyBCM`.
  `lhd` is the BBD transport owner; the MeifCodec `WrapPacketAndSend` vtable slot
  +112 (0x5d0094 analogue) is the final send callback. BBD TL/RPC framing over
  ttyBCM is already handled by the shared sensor bridge/loader (nuxel_bbd_flash.c
  TL/RPC CRC-8), so GNSS must multiplex over the same owner rather than re-own it.

Still open (unchanged priority): the exact acquisition ORDER and receiver/aiding
argument values (GlReqSm + GlMeSrdUpstreamMgr + GlMeSrdReceiverParametersProgrammer
vtable trace end-to-end), normal continuous measurement decoding, the host-side
navigation solver (RTKLIB or reimplementation), and the physical powered
acquisition trial through the single shared owner. No hardware command sent, no
merge/release.

## 2026-12-15 session Xi — native GPS SPP navigation engine COMPLETE + validated (Phase 4 done)

- Recovered checkpoint `296e86f6`, verified all required commits
  (`a4152536`/`382e9226`/`a879b513`/`77c78a29`/`296e86f6`) and the parallel
  sensor branch `cs/pwn-sens-final` at `280174d6`/`d02d3e14`.
- Live handset `root@10.11.12.99` reachable over ZeroTier; `nuxel-ssp-bridge`
  service is the single active MCU owner (firmware loaded, WHOAMI 0x55,
  `enable=0x3`, rail 1), accel + gyro streaming fresh samples, `--failed` empty.
  The working MCU foundation was NOT disturbed; no firmware reload, no second
  `/dev/ttyBCM` transport, no flash.
- Vendor artifacts re-verified (`identity_verified=true`): lhd 6362e80d…,
  gpsd 50244738…, libwrappergps 4e362933…, plus the two GNSS HAL libs.
- **PHASE 4 COMPLETE — native GPS single-point-positioning navigation engine**:
  new `tools/s10plus/ssp-runtime/gnss_navigation.py` implements WGS-84
  conversions, GPS LNAV Kepler orbits (Table 20-IV), satellite clock +
  relativity + TGD, Sagnac, Klobuchar (semi-circles, 1-day wrap), Saastamoinen
  (standard atmosphere), transmit-time/light-time iteration, and weighted
  least-squares with receiver-clock state + LM damping + cold start.
- **Independently validated against RTKLIB `rnx2rtkp`** (built from source) on
  public IGS ALGO station data (2026 DOY 345).  Satellite ECEF position and
  clock were confirmed bit-for-bit identical to RTKLIB `eph2pos`/`geodist`;
  the solved position agrees with RTKLIB's independent solution to **0.8 m
  3-D** (post-fit RMS 0.66 m, 11 SV).  The critical missing term was the
  transmit-time (light-time) iteration — before it, agreement was ~45 m; after,
  sub-metre.
- Observation normalization adapter `gnss_observation_adapter.py`: explicit
  epistemic gate that range-checks every field and refuses to treat the compact
  17-bit residual / code-phase word as an absolute pseudorange (Phase 5 adapter
  half).
- Tests: 10 navigation + 9 adapter tests added, wired into ssp-runtime
  `make check` (85 total across 7 modules). Full regression re-verified:
  76 Python location/maps/GNSS tests, ssp-native build/check, Node geolocation
  and maps-core all PASS. No regressions.
- Committed `a0830721` (navigation engine) and `0ee658b3` (adapter) on
  `cs/pwn-gnss-final`; no push yet, no merge, no release.

### Status of the Definition of Done (updated)

- [x] Native navigation engine tested against independent data (Phase 4 done).
- [ ] Native acquisition commands verified (still gated on wire-level recovery).
- [ ] Genuine satellite measurements captured (still needs supervised hardware).
- [ ] First genuine native satellite position (needs 2+3 above).
- [ ] Persistent GNSS service / Maps / Weather / settings / reboot (downstream).

### Next decisive blockers (require either deep protocol recovery or owner action)

1. Recover the actual wire-level acquisition ORDER + argument bytes via the
   hardware-denied reference harness (intercept `GlMeMeifCodec::WrapPacketAndSend`
   0x485b08 in `gpsd` / `GlLhdInterface::SendMessage` in `lhd`), not more static
   symbol catalogs.
2. Recover the NORMAL `MEIF_MEASUREMENT_MSG` absolute-pseudorange + ephemeris +
   receiver-time semantics (the 17-bit residual is NOT a range).
3. Then: supervised powered acquisition through the single shared owner, capture
   genuine observations, feed the normalized observations into the now-complete
   solver, and obtain the first real fix.  If a clear-sky outdoor test is needed,
   the owner must place the phone outdoors with the fallback PIN 3838 available.

## 2026-12-15 session XII — solver qualification + vendor serializer harness + measurement-message recovery

- Recovered checkpoint `7796a8ab` (all five required commits verified,
  `origin/cs/pwn-gnss-final`); fetched origin and reviewed merged sensor PR #128
  (`9cdf9990`, v0.9.80-beta). Live handset re-verified: WIN-CLIENT, beyond2lte
  Exynos9820, kernel 4.14.253-g73727632c863-dirty; `nuxel-ssp-bridge` active
  (supervisor + bridge), single `/dev/ttyBCM` holder (pid 12153), rail 1,
  WHOAMI 0x55, accel+gyro streaming; no failed units. No firmware reload, no
  second owner, no reset-on-read attributes touched, no boot image change.
- **PHASE 2 solver hardening** (commit `d549bcf1`): `gnss_navigation.py`
  now rejects singular/rank-deficient normal matrices (scale-invariant
  condition gate, no Cholesky pivot clamping, no silent regularization), rejects
  non-finite inputs and duplicate PRNs, enforces the configured elevation mask
  from iteration 3 onward, adds residual outlier rejection + GDOP gate,
  computes real weighted-corrected DOP/sigma. RINEX2/3 parser fixes: TGD parsed
  in both formats (RINEX2 previously uninitialized), real TOC/week, full GPS
  week, SV health, fit interval, IODC; malformed records rejected. ALGO
  integration test asserts decoded epoch count (no vacuous pass). Result:
  ALGO first epoch 0.731 m, next 0.529 m, 0.784 m 3D vs RTKLIB; 34 navigation
  tests + 13 adapter tests pass.
- **PHASE 3 hardware-denied reference harness** (commit `f4a1fbac`):
  `reference_harness.py` emulates the matched vendor `gpsd` serializer
  machine code under AArch64 Unicorn (SendMicroNavConfig 0x487208, SetHeartbeat
  0x48735c, EncodeData 0x48637c; PEX SendMicroNavConfig 0x47d974, SendAsstTime
  0x47dbd0) with synthetic object layouts and an intercepted transport send.
  All three codec serializers matched our encoder byte-for-byte after fixing
  two real 0x8002 EncodeData bugs: checksum now sums the whole envelope header
  + payload + pad (not payload only), and total_len is rounded up to even with
  payload zero-padding. Sequence-advance confirmed (0x12ff->0x1200,
  0xffff->0xff00); PEX path uses an 8-bit seq (0x0018xx). `test_reference_harness.py`
  wired into `make check` (105 ssp-runtime tests pass).
- **MEIF receive catalog + measurement-message structure** (this commit):
  recovered the full GlPe_MeIfImpl::ProcessData (0x47aaf8) receive-direction
  dispatch (ids 0x00..0x16 at table 0x154bbc) and MeIfMsgId2Str names: notable
  **0x0b = MEIF_MEASUREMENT_MSG -> meif_measurement_message 0x47ee28**, plus
  0x0c MEIF_DATA_MSG, 0x08 CONFIG_VALUES, 0x14-0x16 ASIC/platf. Documented the
  normal measurement message layout: header (u32 receiver time at +8, u16 block
  count at +0x10), blocks 0x2001/0x2002/0x2003, per-SV entry stride 0x28 with
  verified field offsets (SV id, flags, 64-bit fixed-point received satellite
  time, C/N0-like power, Doppler-like f32, range uncertainties). The absolute
  pseudorange still must be reconstructed (the 17-bit compact residual is not a
  range). New doc: docs/hardware/gps/PWN-GNSS-MEIF-MEASUREMENT-MSG.md.

Still open (unchanged priority): exact acquisition command ordering + receiver
parameter payload semantics (the transactional state machine
GlMeSrdCtrlSm/AcqMgrSm + ProgramCommonParameters is not yet end-to-end
emulated); ephemeris/navigation-message wire layout (0x2001 listener / GlPeEphemerisMgr);
a genuine MEIF_MEASUREMENT_MSG capture through the shared owner to confirm
field semantics; the physical outdoor fix; production service/GeoClue/portal;
Nuxel Maps + GNOME Maps + Weather live; offline/reboot/regression acceptance.

## 2026-12-16 session XIII — driver slice executed + vendor GPS config recovered

- Recovered checkpoint `8fbc7ae3`; all required commits (`7796a8ab`, `d549bcf1`,
  `f4a1fbac`, `3e5b13cc`, `6eb31db8`, `9cdf9990`) verified as ancestors; origin
  fetched (origin/main still `9cdf9990`, v0.9.80-beta).
- Live handset re-verified (`root@10.11.12.99`): WIN-CLIENT hostname,
  beyond2lte/Exynos9820, kernel `4.14.253-gf7194c1d15ed-dirty #5`.  Single
  `nuxel-ssp-bridge.service` owner (supervisor 7264 + bridge 11914, `/dev/bbd_sensor`
  fd 3 and `/dev/ttyBCM` fd 4), `nuxel_hub_diag` `mcu_probe=1 shutdown=0
  resetting=0 enable=0x3`, fresh firmware (`/run/nuxel-mcu` firmware_loaded
  true), zero failed units.  No transport opened, no reset-on-read attribute
  read, no firmware reload, no flash.
- Phase 2: `make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check`
  passes; `test_meif_measurement_layout.py` 4/4 explicitly re-run.  Decoder
  facts preserved unchanged.
- Phase 3 progress (commit on top of `8fbc7ae3`): `0x54ade8` is symbol-resolved
  as `GlMeSrdReceiverParametersProgrammer::ProgramReceiverParameters(GlMeSrdTransportIfc&,
  GlMeSrdAsicConfigIfc const&, void(*)(void*), void*)`.  New
  `ReceiverParametersDriverSlice` in `reference_harness.py` runs the real
  vendor machine code with all-stub synthetic interfaces and records the
  interface call sequence; it stops at the entry of `ProgramCommonParameters`
  (0x54b2c8).  4 new tests pin the call order, the nine 7-byte
  `ProgramCommonJobManagers` rows (owner+0x25+7*i), the two 63-byte `.rodata`
  table variants (differ at bytes 17/18), and the stop point.  Harness suite
  now 11 tests (was 7); all ssp-runtime suites PASS.
  `ProgramCommonParameters` itself is a 0x1ec8-byte state-driven serializer; it
  reaches the first accessors under the stub interfaces and then a debug-log
  helper (`GlDbgMath::Log10` 0x2fb0e4) unavailable without relocations — the
  next step is to stub the debug-log entries and/or model the
  `GlMeSrdAsicConfigIfc` accessors.
- Recovered the vendor GPS XML from the owner-local DTK9 `vendor.raw.img`
  (`/etc/gnss/gps.xml`, 1,847 bytes): `FrqPlan=FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB`,
  `RfType=GL_RF_4755_BRCM_EXT_LNA`, `LPmode=false`, `EnableBeidou/Galileo=true`,
  `WarmStandbyTimeout1Seconds=10` — configuration facts the Program*
  serializers consume (not a wire-format claim).
- Still open (unchanged): the actual serialized acquisition command bytes and
  their order; the 0x000B absolute pseudorange/ephemeris reconstruction; any
  hardware trial (no command sent); production service/GeoClue/portal; both
  Maps apps; offline/reboot acceptance.

## 2026-12-16 session XIV — transaction serializer + ESW RPC catalog recovered

- Live handset re-verified over ZeroTier (`root@10.11.12.99`, WIN-CLIENT spoof
  hostname, Exynos 9820 beyond2lte, kernel `4.14.253-gf7194c1d15ed-dirty #5`).
  The phone had been boot-looping on `nuxel-ssp-bridge` firmware flash
  (`reliable_rpc write: Operation canceled` -> exit 70 -> rail release); on the
  latest boot (bf315ac6) the flash succeeded after 50.7s (`rc=0`, WHOAMI 0x55,
  `nuxel_stream accept enable=3`), and the MCU is now out of reset with fresh
  accel+gyro streaming, a single `/dev/ttyBCM`+`/dev/bbd_sensor` owner, and zero
  failed units.  No firmware reload, no second transport, no reset-on-read
  attributes, no flash from this session.
- Phase 2: `make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check`
  passes; `test_meif_measurement_layout.py` 4/4 re-run, decoder facts preserved.
- Phase 3 (transaction serializer recovered, commit 7fcb356c):
  - Recovered GlMeSrdTransaction layout and Add/AddMethodHeader/AddMethodData/
    Complete (0x49541c/0x4954b0/0x495520/0x495674) plus SetDacData (0x494c3c)
    method-record wire layout: `byte0 flags`, then records
    `payload_len(u8) method_id(u8) sub_id(u8) payload(len)`.
  - Add builds a 3-byte method header `[len&0xff, ((len>>2)&0xc0)|(method_id&0xff)
    |((len>>5)&0x20), sub_id]`, bit-packed by AddMethodData.
  - Recovered the complete ESW RPC (method_id, sub_id) catalog: 7 families
    (GCM 0x0, STM 0x1, HRM 0x2, TIM 0x3, JD 0x4, RM 0x5, SAT 0x6, GEOMGR 0x7)
    with ~70 methods, each read from immediate operands before the Add call.
    GNSS acquisition crosses GCM (RF/freq-plan/standby), TIM (measurement
    interval), JD (aiding), RM (receiver/search pivot/limits), SAT (init/aid/
    track/kill).
  - `TransactionRpcSlice` executes real `esw_gcm_rpc_get_version` and
    `esw_gcm_rpc_standby` machine code under Unicorn and confirms the exact Add
    sequences: get_version = (method 0, sub 0), standby = (method 0, sub 0xd).
  - `meif_transaction.py` + `test_meif_transaction.py` (21 tests) and
    `extract_rpc_methods.py` wired into `make check` (137 runtime tests total).
- Still open (unchanged priority): the exact bit-buffer vtable semantics
  (+24/+32/+56/+352) for byte-exact output, the per-command payload struct
  layouts, the exact cross-`GlReqSm`/`GlMeSrdCtrlSm` ordering, ephemeris/nav
  message wire layout, then the supervised acquisition trial.  No acquisition
  command sent, no fix claimed, no merge/release.

## 2026-12-16 session XV — Phase 1/2 re-verified + two acquisition serializers byte-exact recovered

- Live handset re-verified over ZeroTier (`root@10.11.12.99`, WIN-CLIENT spoof
  hostname, beyond2lte/Exynos9820, kernel 4.14.253-g73727632c863-dirty #9).
  `nuxel-ssp-bridge.service` active (Main PID 8960 supervisor + 12299 bridge),
  single owner of `/dev/ttyBCM`+`/dev/bbd_sensor` (kind `ssp-sensors`), WHOAMI
  0x55, firmware loaded (`/run/nuxel-mcu/state.json` firmware_loaded true),
  `enable=0x3`, rail 1, `nuxel-orientationd` active (auto-rotation), zero failed
  units.  Accel (iio:device1) + gyro (iio:device4)/uncal_gyro (iio:device5)
  present with buffered IIO streams.  No transport opened, no reset-on-read
  attribute read, no firmware reload, no flash.
- Phase 2: `make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check`
  passes; `test_meif_measurement_layout.py` 4/4 re-run; corrected measurement
  facts preserved verbatim.
- Phase 3 (two commits `a5292c37`, `4c0acf2b`): recovered the ESW RPC struct
  stream writer (0x49e6f0/49e70c/49ea0c/49eab8/49eba0) and the MSB-first
  bitfield packer (0x49f71c), and byte-exact verified TWO acquisition serializers
  against the hash-matched gpsd running under Unicorn:
  - `gcm_rf_set_frequency_plan` (0x498d88, method 0/sub 1): 44B rf_init + 24B
    rf_rccal interleave + u32 h + h*8B rf_apb.  The 24-byte rccal interleave
    (`r0,0,0,0, r1,r2,0,0, ...`) was initially mis-decoded by static analysis
    and corrected by the byte-exact harness.
  - `esw_sat_rpc_init` (0x49c11c, method 6/sub 0): 17-byte payload, single
    sv_param_type + 8-bit control word packed MSB-first (bit0 -> MSB).
  New `esw_rpc_stream.py` + `test_esw_rpc_stream.py` (12 tests, 6 machine-code
  byte-exact), wired into make check (149 runtime tests). See
  PWN-GNSS-TRANSACTION-SERIALIZER.md §8.
- Still open (unchanged priority): gps.xml FrqPlan/RfType -> rf_init_type/
  rf_rccal_type field-VALUE mapping (the struct layouts are now verified, the
  numeric values still need the GlMeSrdAsicConfig accessor + NV/gps.xml chain),
  the remaining Program*/RM/TIM/JD serializers, the cross-GlReqSm/GlMeSrdCtrlSm
  command ORDER, normal-measurement absolute pseudorange/ephemeris reconstruction,
  the supervised hardware acquisition trial, and all app/provider/offline/reboot
  acceptance.  No acquisition command sent, no fix claimed, no merge/release.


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


## Session XXVII checkpoint (2026-12-19)

Baseline local/remote/PR #127 HEAD verified as
`2bd6324c58e8c10da044b7608249c0d04f275f5c`. Existing untracked mission
notes preserved. `_drain_gnss_ipc` observes leases only;
`send_verified_meif` still refuses transmission. No transport implementation
or live acceptance is claimed by this checkpoint. The documented RPC/MEIF
envelope remains unresolved; the refusal gate is retained.

Runner now exposes reception-independent `--acquire`, retaining `--outdoor`
as a compatibility alias with identical behavior. Neither requires relocation.
The active plan uses the current indoor placement and distinguishes recorded
movement regression from physical verification. Runner regression: 7 passed
(`python3 -m pytest -q services/nuxel-gnss/tests/test_nuxel_gnss_runner.py`).
No handset mutation or deployment occurred; runtime and rollback state were
not revalidated. Next executable work: recover and independently validate the
version-request RPC/MEIF/TL envelope, implement correlated shared-owner IPC,
and exercise negative-response and firmware-generation tests before deployment.
All live GNSS, four-source, application and persistence gates remain unverified.


## Session XXIX (2026-12-19) — Operation XXIX transport work

Live baseline re-verified at `042dcd8d` on SM-G975F beyond2lte with running
kernel `4.14.253-g73727632c863-dirty #16` (boot ID
`d9293f06-36d2-4498-9929-24ce7d2badbe`). BOOT mapping verified from
`/sys/class/block/sda14/uevent` (`PARTNAME=boot`, 8:14, 56 MiB; `ANDROID!`
header). Live BOOT SHA256
`7d25e1ff6efae58a29f6b3249259225eaf1e11e304d1ae6fcc8693f45070ba96`;
verified rollback image `/root/cam-m06-cma256/boot-rollback.img`
SHA256 `7565422bf0a454f2385a04d0cdaeac7020e8fd472bdc19afdd1050d0df9f7c20`.
Running kernel config `CONFIG_CMA_SIZE_MBYTES=64`; `/proc/meminfo` CmaTotal
360448 kB across crypto_heap/reserved/vstream (the separate
`/root/usbc-kernel-candidate` tree has CMA256 but was not used for flashing).

The running kernel source confirms the receive blocker: `bbd_rpc_lh.c` sends
RPC-33 sensor replies to `bbd_sensor_write()` and returns `sensor > 0`, while
all non-sensor RPCs (RPC-30/31 GNSS and RPC-3 firmware) fall through to
`bcm_on_packet_received()`. `bcm_gps_spi.c::bcm_on_packet_received()` calls
`bbd_nuxel_peer_rx()` when a peer is active, which invokes
`callback_bbd_on_packet()` (SSP `ssp_msg` parser), so GNSS TL replies vanish
instead of reaching `ttyBCM`. Live counters (`tx > 20000`, `rx=0`; no
`Nuxel peer rx`) confirm this. No kernel patch was applied or flashed in this
run; no TWRP operation was possible because no verified new BOOT image was
built.

Userspace work completed: shared-owner bridge now uses the bounded
`nuxel_bbd_tl.TransportLayerParser` for receive (fragmented/concatenated/multi
RPC safe), dispatches only RPC-30/31 by verified RPC id, preserves kernel
RPC-33 sensor handling, adds bounded payload-free RX diagnostics and
`/run/nuxel-ssp-bridge/stats.json`, and wakes on either `bbd_sensor` or
`ttyBCM` with `poll`. Added `SharedOwnerVersionClient` / strict
`version_result()` IPC in `nuxel_gnss_transport.py`, gated `--version-query`
in `nuxel_gnss_runner.py`, and supervisor subprocess hardening. Added
fragment/concatenation/stale-RPC and IPC timeout tests; **212 passed** across
`services/nuxel-gnss/tests` and `services/nuxel-orientation/tests`, plus
`ssp-runtime make check` passes. No live RPC-30 response, RF/CNTIN acceptance,
satellite observation, fix, provider/Maps/Settings/reboot qualification was
obtained; all remain explicit open gates. See
`docs/beta-finalization/live/OPERATION-XXIX-TRANSPORT-LEDGER.md` for the full
evidence and rollback record.

## Session XXX (2026-12-19 17:05 CET) — corrected GNSS kernel built + Quick Settings global master fixed

### Reconcile (PHASE A)
- Live handset re-verified over SSH (`root@10.11.12.99`, WIN-CLIENT hostname):
  beyond2lte/Exynos9820, kernel `4.14.253-g73727632c863-dirty #16`, boot ID
  `452eb42e-efee-4e3f-ac35-e6388d14a240`, `CONFIG_CMA_SIZE_MBYTES=256`,
  CmaTotal 360448 kB. Single `/dev/ttyBCM`+`/dev/bbd_sensor` owner PID 12923
  (nuxel-ssp-bridge), firmware loaded (WHOAMI healthy), accel+gyro streaming,
  GPS_PWR_EN hi, battery 100% Full, no critical failed units.
- Confirmed the failed gnss-op29 candidate's actual root causes:
  1. `CONFIG_CMA_SIZE_MBYTES=64` (config reset vs required 256).
  2. Build hit `-Werror=strict-prototypes` because the KCFLAGS warning
     relaxation was lost (build3.log), i.e. the build never completed cleanly.
  3. The display/framebuffer lock (`FB_OWNER_BUSY`) at first boot was a
     separate post-kernel issue, not the GNSS patch itself.

### Kernel fix (PHASE B/C completed offline)
- Applied the GNSS non-sensor RX demux patch to the COREECT build tree
  `/root/usbc-kernel-candidate` (HEAD 73727632c863, CMA256, the tree that
  produced the working #16 kernel), NOT the divergent kbuild-clean tree.
- Rebuilt natively (GCC 15.3.1) with the exact working KCFLAGS recipe:
  `make ARCH=arm64 CROSS_COMPILE= -j8 Image` -> BUILD_EXIT=0.
  New Image SHA `3750e877258d389cf9621c582d2ddbee4ab68263643450dd073b18192e972c51`
  (43896840 bytes, +64 KiB vs working 43831304). GNSS diag strings confirmed.
- BOOT image built with the general v1 container builder
  `tools/s10plus/pack-boot-v1.py` (size grew, so the equal-size
  swap-kernel.py is not applicable): kernel+ramdisk repacked, addresses
  preserved (kernel 0x10008000 / ramdisk 0x11000000 / tags 0x10000100).
  Candidate `boot-to-flash.img` SHA `d3430cb7f84b1cb01cfb0cfa0f2de053d64210387782b22556d1f55191abce1f`.
  Rollback `boot-restore.img` == known-good #16 `boot-cma256.img` SHA
  `7d25e1ff6efae58a29f6b3249259225eaf1e11e304d1ae6fcc8693f45070ba96`.
  Structural unpack verification PASSED (kernel+ramdisk byte-equal to source).
- Added the GNSS demux patch to the repo as tracked
  `kernel/s10plus/patches/0034-nuxel-bbd-nonsensor-rx-demux.patch` + `.required`
  (commit c7d476f3, pushed).

### Quick Settings global master switch (PHASE H) — FIXED
- Pre-fix, the QS location tile was a satellite-only toggle: state was
  `st.enabled && st.gnss_enabled`, and toggling mutated `gnss_enabled` only,
  leaving the network provider and master switch active when "off".
- Fixed pwa/nuxel-home/js/qs.js: tile now reflects `st.enabled` (global
  master), toggling sets only `enabled`, preserving gnss/network/assistance
  preferences. Label GPS -> Location; tooltip states global master semantics.
- New test test-qs-location-master-switch.js: 7 assertions pass (commit
  1fc033ef). Existing location tests (44 passed), maps/GNSS tests (37 passed).

### BLOCKER — physical TWRP entry required for the BOOT flash (PHASE C)
- The phone is USB-connected but enumerates as `acm,cdc_ethernet` (Live
  Console), NOT ADB. No adbd in Nuxel; `adb devices` (host) is empty.
- TWRP entry is the hardware key combo (Vol Up + Bixby + Power), which
  requires owner physical interaction. No software BCB write tool exists in
  the repo, and improvising a `param`/`misc` BCB mutation is outside the
  proven recovery surface.
- Once in TWRP (ADB `R58M75KDB2X`), flash is `dd of=/dev/block/by-name/boot`
  (sda14, verified) with the verified candidate + rollback both on handset
  (`/root/gnss-op29/boot-to-flash.img`, `/root/gnss-op29/boot-restore.img`).

### Remaining open gates (unchanged until kernel is flashed)
- Genuine RPC-30 application response (needs the patched kernel).
- RF/CNTIN acceptance, satellite observations, first native fix.
- Live Maps/Weather/third-party acceptance, full privacy matrix, reboot
  persistence.

## Session XXXI (2026-12-19 18:20 CET) — post-flash verification and remaining GNSS blocker

- The prepared BOOT candidate (`d3430cb7f84b1cb01cfb0cfa0f2de053d64210387782b22556d1f55191abce1f`)
  was flashed BOOT-only in TWRP, read back, and the handset booted normally
  into Nuxel (`4.14.253-g73727632c863-dirty #17`, `CONFIG_CMA_SIZE_MBYTES=256`,
  `CmaTotal: 360448 kB`, SSH healthy, single bridge owner, Wi-Fi/USB/ZeroTier
  networking, camera real-frame provider, Panfrost GPU/display, fresh
  accelerometer/gyro, orientation active, no failed units). See the appended
  Operation XXIX ledger for exact hashes and evidence.
- The patched kernel receive demux is confirmed live (`peer_rx_packets=`,
  `peer_rx_bytes=`, `peer_rx_dropped=0`). RPC-30 queries are transmitted by
  the sole bridge and the MCU returns TL reliable ACKs, but there is still no
  RPC-30/31 application payload (`gnss_rx_rpcs=0`, `last_rx_rpc=null`); even
  after `GPSD:CORE_ON` makes the kernel report `GPS: true`, a fresh query
  times out. This is the current GNSS application-transport blocker.
- Synced the bridge pending-timeout fix into tracked source and deployed it
  (`9a0724f0...` installed); regression 213 passed and `ssp-runtime make check`
  OK. Commit `3633fea3` pushed.
- Remaining open gates: RPC-30 application response; RF/CNTIN production
  transaction placement and calibration; genuine satellite observations,
  navigation data/absolute pseudoranges and native fix; provider/GeoClue,
  location privacy controls, Settings/Quick Settings, Nuxel Maps, GNOME Maps,
  Weather; three-reboot persistence/regressions. No READY/fix fabricated.

## Session XXXII (2026-12-19, Operation XXXI) — root cause + RF recovery (offline)

- Live handset re-verified: kernel #17 (`4.14.253-g73727632c863-dirty`, boot
  `a32a8f0f`), CMA256 (CmaTotal 360448 kB), MCU firmware loaded (WHOAMI 0x55,
  serial 2), single bridge owner, sensors live, no failed units.
- Kernel RX demux confirmed live: `peer_rx_packets=2 peer_rx_bytes=20
  peer_rx_dropped=0`. SPI `tx=123072 rx=0`; `rx` counts MCU-initiated
  standalone transfers only.
- Bridge stats: `gnss_requests=2`, `gnss_rx_packets=2`, `gnss_rx_rpcs=0`,
  `last_rx_rpc=null`; `recent_packets` = 2x pure transport ACK (payload 0).

### Definitive root cause (Blocker #1)
The GNSS application (MEIF 0x8002 responder, RPC-30/31) is NOT answering
because it has never been initialized. The bridge sends a bare
`gcm_get_version` with no preceding receiver initialization; the sensor-hub
firmware ACKs transport reliably (2 ACK packets) but the uninitialized GNSS
app emits no application payload. Four prior hypotheses disproven with kernel
source (`bbd.c`/`ssp_bbd.c`/`bcm_gps_spi.c`) and live counters:
- `GPSD:CORE_ON` only sets the kernel `IsGpsWorking` debug flag (no MCU cmd).
- `ESW:READY` only marks the sensor hub ready (WHOAMI), not the GNSS app.
- RX demux and serialization are BOTH correct (patch live; `test_version_wire`
  proves `version_request` == reference `RpcTxNavigationEncoder` byte-for-byte).

### RF init constants recovered (Blocker #2 progress)
`GlMeSrdRfInit4755::GetRfInit` (0x4baffc) writes CONSTANT `.rodata` register
tables (not runtime NV calibration), so the Pike/BCM47752 RF init values are
statically recoverable. Genuine 44-byte `rf_init_type` recovered for the 4755
branch (RF version 4, family 3):
  `df3cc67e8457e9c1bc4fc4528bec2e90e77f5d04b30e0000`
  `eccbb12756c8ea88dc8f1577002b2d0022686300`
(Dumped from relocated-image execution, not guessed; values trace to rodata
tables 0xe2140/0xe2390.) rf_rccal (11B) + rf_apb arrays remain to recover.

### Remaining (ordered, all serializers byte-exact verified already)
1. Recover rf_rccal + rf_apb from the RfInit4755 object graph.
2. Implement native init orchestration (SetAsicParams RF26MHz+CNTIN49.152MHz
   -> ProgramReceiverParameters 271 records -> gcm_rf_set_frequency_plan ->
   esw_sat_rpc_init -> gcm_get_version).
3. Deploy + live acceptance (genuine RPC-30/31 application payload).
4. Acquisition start/stop + measurement decode -> native fix (nav engine done).
5. Production stack (daemon/GeoClue/Settings/QS/Maps/Weather/reboot matrix).

No gate emitted; no fix/fabrication claimed. Offline analysis only. See
docs/hardware/gps/PWN-GNSS-OP31-ROOT-CAUSE.md.

## Session XXXII (2026-12-19, Operation XXXII) — multi-carrier RF recovered + native constants

- Live handset re-verified: kernel #17 (`4.14.253-g73727632c863-dirty`, boot
  `a32a8f0f`), CMA256, bridge active (single owner), `gnss_requests=2`
  `gnss_rx_packets=2` `gnss_rx_rpcs=0` (transport ACK only, app uninitialized).
- **Multi-carrier RF frequency plan recovered** (the production Pike path the
  prior sessions missed): `PikeEswRpcGcmEncImp::esw_gcm_rpc_rf_set_frequency_plan_multi_carr`
  (0x4a0d74) uses **GCM sub_id 0x12**, not the single-carrier Carp sub_id 1.
  Complete wire format recovered byte-exact: multi_carr_rf_init_type (13 u32 +
  u16 + u8 + pad = 56B) + rf_rccal (24B interleave) + radio count/mode/flag
  (4B) + rf_multi_carr_apb array (stride 8: b0,pad,reg u16,value u32).
  See docs/hardware/gps/PWN-GNSS-MULTICARR-RF-RECOVERED.md.
- **RF calibration constants recovered** (relocated-image execution, not
  guessed): rf_init_type 44B `df3cc67e...22686300`, rf_rccal 11B
  `1a000064d0000000000000` (rccal[0]=26 from 26 MHz ref clock, 0xD0640000
  constant), analog-radio APB entry (0xe0 0xef 0x80).  Ref/CNTIN clock values
  confirmed (26 MHz ref / 49.152 MHz CNTIN, 2000ppm+300ppb / 300+1000ms).
- **RF init subtype gate identified**: `GlMeSrdAsicConfig` field +0x14 (ctor
  sentinel 0xff) selects the RF version and hence the exact rf_apb register
  set; it is only written by firmware NV-RAM bring-up
  (`Bri_RequestNvRamWord7` during `GlMeSrdAsicinit::InitializeAsic`), not by
  any software SetRfType/SetHwAsicVersion/SetConfigParameters path.  This is
  the precise reason a genuine NV-RAM response through the shared MCU owner is
  still required before deterministic rf_apb selection on the physical device.
- Implemented: `esw_rpc_stream` multi-carrier serializer + 6 tests (18/18);
  `nuxel_rf_config.py` native constants + 5 tests; `nuxel_gnss_transaction`
  corrected to sub_id 0x12.  ssp-runtime `make check` 185 pass (1 skip);
  services/nuxel-gnss 72 pass.  Commits 8a2f4150, 58c974fd, 7912c45f pushed.

Remaining gates (unchanged priority): native init orchestration assembling the
verified SetAsicParams + 271-record receiver parameters + multi-carrier RF plan
+ esw_sat_rpc_init + gcm_get_version sequence; deploy + genuine RPC-30/31
application response; satellite acquisition + measurement decode + native fix;
production daemon/GeoClue/Settings/QS/Maps/Weather/reboot matrix.

## Operation XXXIII (Session 1, 2026-12-19 21:20 CET) — both protocol bloqqahs recovered

### Blocker #1 resolved — MEIF 0x8002 initialization envelope verified byte-exact
- Confirmed the complete 3-layer nesting with machine-code evidence (not guessed):
  1. INNER  GlMeSrdPacketManager 0xe0 packet (`e0 00 | escaped(body) | e0 01`,
             0xe0/0x11/0x13 escaped as e0 02/03/04; body = tx_seq + payload + CRC-8).
  2. MIDDLE GlMeMeifCodec::EncodeData 0x8002 envelope (0x48637c):
             +0 u16 0x8002 | +2 u16 total | +4 u16 next_meif | +6 u16 declared
             +8 payload | byte-sum checksum.
  3. OUTER  GlMeMeifCodec::WrapPacketAndSend 0x93a5 (`a5 93 | 0xa5-stuffed | a5 68`).
- The existing get_version envelope (version_meif) already implements all three
  layers byte-exact; the "distinct receiver-parameter envelope" is the SAME
  envelope with a different inner payload. Implemented nuxel_meif_8002.py
  (build_inner_packet / build_8002_envelope / build_full_meif_8002) generalizing
  to arbitrary DAC payloads; differential test (test_meif_8002_envelope.py) proves
  byte-exact equality with the vendor EncodeData under Unicorn for a 190-byte
  receiver-param stream + zeros (3 tests).

### Blocker #2 recovered — NV-RAM RF subtype (Bri_RequestNvRamWord7)
- Recovered the exact word-7 request records from gpsd rodata (byte-exact):
    Pike family 3: fe 00 fd 43 6c 00 00 c0 07 00 00 00 fc (13B)
                   ff 00 fd 09 6c 00 00 c0 fc (9B)
                   ff 00 fd 09 68 00 00 c0 fc (9B)
    single-radio:  fe 00 fd 00 1b 07 00 00 00 fc (10B)
  plus the 16-byte 0x80-filled selector word in the complete bri_wait4version
  ordering (word7 -> 0x80 word -> word7). Serializer 0x48e330 uses the same
  0xe0 byte-stuffing. Implemented nuxel_rf_subtype.py with a fail-closed query
  (RfSubtypeQuery) that refuses the 0xff sentinel and only accepts a genuine
  firmware-originated 5-bit subtype. 11 tests.

### Integration
- nuxel_gnss_init.py now has NVRAM_SUBTYPE/SUBTYPE_RESOLVED lifecycle stages,
  query_nvram_subtype() and on_nvram_subtype(), and emit_init_records() wraps the
  DAC in the 0x8002 envelope (no more bare DAC writes).
- GnssTransport.send_init_request() emits the 0x8002-wrapped DAC as an RPC-30
  reliable request through the shared owner (authorization + single-flight +
  short-write-fatal + correlated application completion only). 4 tests.

### Next precise gap (unchanged blocker now narrowly characterized)
- The exact inner-packet header for receiver-parameter vs get_version: whether
  the 0x8002 payload is the raw ESW RPC Add() DAC stream, or additionally carries
  a 0x81xx receiver-parameter message id header. The 0x81xx ids (GlMeSrdReceiver
  ParametersProgrammer, 0x5d0094 queued) are a candidate second addressing layer.
- The NV-RAM query's exact firmware RPC channel (Bri path uses transport vtable
  slot +40 through [this+136], NOT the RPC-30 MEIF envelope; gcm_get_nvram is
  ESW method 0x00/sub 0x0A post-app).
- Live wiring of the recovered sequence on the handset (remains gated on the
  above + shared-owner coordination).

### Test status
- services/nuxel-gnss: 114 passed (was 80).
- ssp-runtime make check: all OK (incl. new differential test_meif_8002_envelope).
- No live handset mutation; kernel #17 unchanged; bridge active single owner.

Commits this session: 2177cae1, 41c567de, 0f796296 (pushed).

### Operation XXXIII session-1 final ledger (21:30 CET)

**Verified facts:**
- MEIF 0x8002 envelope: 3-layer (0xe0 inner → 0x8002 → 0x93a5) verified byte-exact
  against EncodeData (0x48637c) machine code for DAC streams (test_meif_8002_envelope).
- NV-RAM word7 records + 0x80 selector recovered byte-exact (Bri_RequestNvRamWord7).
- PacketManager object layout pinned: builder=mgr+0x20 (vtable 0x79e530),
  PacketManager=mgr+0x48 (vtable 0x79e580), output buffer +0x10aa, cursor +0x1690.
- Get_version envelope (version_meif) reproduces all 3 layers byte-exact.

**Disproved:**
- "Distinct receiver-parameter 0x8002 envelope" — same envelope as get_version,
  only the inner payload differs.
- PacketManager output at wrong offset (+0x48 as pointer) — correct is builder+8.

**Current blocker (precisely characterized):**
- The exact bit-packed ESW RPC wire bytes inside the 0xe0 inner packet. The
  acquisition harness captures the 271 Add() records (semantic content) but uses
  a synthetic builder ifc, so Complete dispatches to a heap stub (0x300052fb8)
  instead of the real PacketManager SendTransaction (0x496c64). Capturing the
  final bitstream requires wiring the real builder vtable 0x79e530 into the
  harness's SetDacData transaction path.

**Next decisive experiment:**
- In acquisition_driver_harness, supply the real builder ifc (mgr+0x20 with
  vtable 0x79e530, which dispatches StartTransaction 0x495338 / AppendData
  0x495348 / SendTransaction 0x495368 → PacketManager 0x496c64/0x4977a8) to the
  transaction's [transaction+24], then capture the transport send (buffer, len)
  at 0x496e00 to obtain the exact 271-record bitstream.

**Commit set this session (all pushed):** 2177cae1, 41c567de, 0f796296, 933ca126,
  192c97bd, 33b8efe3, 01035375, f5799380, 1715d52f.

**Test status:** services/nuxel-gnss 114 pass; services/nuxel-orientation 146 pass;
  ssp-runtime make check OK (14 modules); location/provider 58 pass; Node geo 6 + maps 17 pass.
  Kernel #17 unchanged; no live handset mutation.

## Operation XXXIII (Session 2, 2026-12-20) — transaction wire format + transport chain recovered

### Reconciled live handset
- On arrival the handset had REBOOTED since session 1 (boot ID `6d9d40be`,
  booted Dec 19 21:23) and `nuxel-ssp-bridge` was `inactive/dead` with
  firmware `rail powered off by release`.  This was a clean shutdown (systemd
  `Result=success`), not a crash.  Restarted the bridge; verified the working
  foundation restored: firmware loaded (`fresh firmware initialize_mcu ok`,
  serial 2), rail 1, MCU `mcu_probe=1 shutdown=0 resetting=0 enable=0x3`,
  fresh accel+gyro samples, zero failed units.  Kernel #17 unchanged.

### Blocker resolved precisely — transaction wire format
- Recovered (disassembly + `.rela.dyn`, byte-exact) the complete builder
  vtable 0x79e530 and the transport-send object chain (Complete →
  SendTransaction → PacketManager flush → `[pm+152]`=mgr+0x10 forwarder →
  `[mgr+0x3b48]`=cb_obj → cb_obj.vtable[+24](buf,len)).  See
  PWN-GNSS-TRANSACTION-SERIALIZER.md §12.
- **Corrected the native serializer**: `records_to_dac` (the SetDacData DAC
  feed, u8 lengths + leading flags byte) was being wrapped straight into the
  0x8002 envelope — WRONG.  The wire format is the bit-packed 3-byte method
  header (`_method_header`: 11-bit length, 5-bit method) + payload, with no
  per-record flags byte.  Added `records_to_wire`/`to_wire`; the 0x8002 inner
  payload now uses the wire format, notably so the 904-byte common-params
  record (JD 4/15, exceeds the u8 DAC length) is representable.
- `_method_header` byte-exact matches meif_transaction._method_header across
  the full 5-bit method × 11-bit length space.  121 nuxel-gnss tests pass
  (was 114); ssp-runtime make check OK.  Committed `87566a7e`.

### Next precise gap (unchanged, now narrowed)
1. The acquisition-harness transport-capture still faults after 12 Add records
   because the PacketManager chunk-queue ctor (0x3e1710) nested callback is
   unwired (documented root cause §12e).  Fixing it (wire cb_obj.vtable+24 +
   stub 0x3e1710/0x39bb84) would capture the exact 271-record 0xe0 inner
   packet for final byte-exact confirmation of records_to_wire.
2. Live wiring of the recovered init sequence through the shared owner to
   obtain a genuine RPC-30/31 application response (still the primary live
   blocker; transport ACKs only, app uninitialized).
3. NV-RAM subtype query's exact firmware RPC channel (Bri path transport
   vtable +40 vs RPC-30), before deterministic rf_apb selection.

No live handset mutation beyond the foundation restore (bridge restart,
already-authorized service restart).  No fix claimed for the application
protocol; no hardware command sent this session.

## Operation XXXIV (2026-12-20) — TL reliable sequence + vendor chunking + u16 inner seq

### Session outcome (live evidence, same boot 6d9d40be, kernel #17)
- Reconciled deployed bridge/gnss modules vs repo source; deployed the Op
  XXXIII + XXXIV GNSS sources (incl. `nuxel_meif_8002`, `nuxel_rf_*`,
  `nuxel_gnss_init_transactions.json`, `nuxel_gnss_transport` fix).
- First live `--version-query`: MCU replied `flags=9` (F_ACK|F_REL_NACK,
  detail 0) — not a simple ACK. Root cause: the TL reliable sequence is ONE
  shared session counter; the firmware loader ends at reliable seq 0, so the
  next accepted sequence is 1, and the bridge had been sending 0.
- Fixed in the bridge (`gnss-reliable-seq.json` per-boot next-seq; ACK detail
  d -> next d+1; NACK detail d -> retry once at d+1). Live: seq 1 accepted
  (`flags=5`, reliable_ack_seq=1).
- Second blocker: the lhd RPC-30 path drops any RPC record >= 0x400 bytes
  (lhd 0x3e514) and chunks the a5 MEIF stream into <= 0x3e8-byte RPC-30
  messages (lhd 0x36068 loop). The bridge sent the 1111-byte txn as one
  RPC-30 (no ACK, no NACK). Fixed: chunk the MEIF frame at 1000 bytes; each
  chunk is an own reliable RPC-30; next chunk follows the previous ACK.
- Added `--init-send` + `request_init` IPC and the 7 verified
  `GlMeSrdTransaction`s (Complete boundaries [12,41,70,99,126,227,271],
  digest b5d6dd.. identical to the vendor walk).
- Third correction: the inner PacketManager tx_seq is u16 LE (TransactionWire
  Harness: e0 00 | 01 00 | wire | crc | e0 01). `build_inner_packet` was u8;
  fixed and redeployed.
- Live after all fixes: all 7 receiver-parameter transactions / 9 chunks
  reliable-ACKed by the BCM47752 (reliable seq 1..9). `gcm_get_version`
  reliable-ACKed. Still **no RPC-31 application payload** (`gnss_rx_rpcs=0`).

### Remaining blocker (precise)
The GNSS receiver application still gives no application-layer response after
the 271-record receiver-parameter walk. Not yet sent: the multi-carrier RF
frequency plan (GCM 0/0x12; multi_carr rf_init is 13 u32 + u16 + u8 — only 10
u32 recovered from GetRfInit) and `esw_sat_rpc_init` (SAT 6/0). SetAsicParams
is local-only. No application response, satellite observation, fix, provider,
Settings/QS, Maps/Weather or reboot gate was obtained.

### Commits this operation
- 4abed136 gnss: unblock TL reliable sequence + vendor 1000-byte MEIF RPC-30 chunking
- b036edc5 gnss: correct inner PacketManager tx_seq to u16 LE (vendor-verified)

## Operation XXXV (2026-12-20) — 14-u32 multi-carrier rf_init + Pike sat-init format (SAT 6/6)

### Findings (Unicorn-verified against hash-matched DTK9 gpsd)
- The production multi-carrier `multi_carr_rf_init_type` is **14 u32** words
  (0x4a0e0c loads offsets 0..52), then u16@56 and u8@58 — not 13 u32.  The
  whole 59-byte struct is `GlMeSrdRfInit4755::GetRfInit(3)` at RF version
  3/4 (26 MHz ref clock, RF subtype 1..3).  Recovered production values:
  u32 = 7ec63cdf c1e95784 52c44fbc 902eec8b 045d7fe7 00000eb3 27b1cbec
  88eac856 77158fdc 002d2b00 00636822 01070108 00010002 00003030;
  u16 0x21a1; u8 3.  (u32[9] is 0x002D2B00 — the earlier 0x002B2D00 was a
  byte-order typo, fixed in RF_INIT_U32S too.)
- `GetESWRadioMode(GL_MULTI_CARR_RF_MODE_L1)` = 0; `[asic_config+553]` = 1;
  debug poke AR/DR list empty → h = 0.  Native serializer now byte-exact
  against the vendor 88-byte GCM 0/0x12 payload.
- Pike satellite init is `PikeEswRpcSatEncImp::esw_sat_rpc_init_multi_carr`
  (0x49f9c0) = **method 6, sub 6** (Carp 6/0 is not the BCM47752 path).
  Byte-exact serializer added (verified under Unicorn).
- Added `nuxel_gnss_rf_transaction.json` (91B wire) + `--rf-send` /
  `--init-send --with-rf` in the native runner.

### Live (boot 10b94685, kernel #17)
- Handset rebooted (6d9d40be → 10b94685); bridge active, firmware reloaded
  fresh (serial 2).  Deployed updated runner/rf_config/rf_transaction.json.
  Owner-authorization marker created (`/run/nuxel/ssp-06_01/gnss-owner-authorized`).
- `--init-send --with-rf` → 7 receiver-parameter txns + RF txn reliably
  ACKed (rel seq 1..10 after reboot).  **gnss_rx_rpcs = 0** still: no RPC-31.
- SAT init transaction not yet sent (production params still to assemble).
- Bridge was stopped once at 13:59 by a consumer release (`rail powered off
  by release`); restarted with `systemctl start nuxel-ssp-bridge` (firmware
  reloaded fresh).

Tests: 125 nuxel-gnss, 151 nuxel-orientation, ssp-runtime make check OK
(esw_rpc_stream 21).  Commits c6049c43, e148ed4b pushed.

## Operation XXXVI (2026-12-20) — Pike SAT 6/6, GCM 0x14 DR serializer, live init execution and RX forensics

### Reconcile
- Local/remote HEAD started at `858f518c`; dirty tree contained only pre-existing
  owner mission notes. Handset reachable at `root@10.11.12.99`, kernel
  `4.14.253-g73727632c863-dirty #17`, boot `10b94685…`, BCM47752 firmware loaded
  with `WHOAMI 0x55`, bridge the single `/dev/ttyBCM` owner, sensors fresh.
- The source serializer in `tools/s10plus/ssp-runtime/esw_rpc_stream.py` recovered
  SAT 6/6; the native production module/runner did not yet have a SAT builder or
  sender. The prior 7 receiver-parameter + RF transactions had been reliably ACKed
  but there was no RPC-31 application response.

### Implemented / deployed
- Added the native Pike SAT 6/6 serializer, capacity profile and artifact:
  `production_sat_init_payload()` emits 70 Pike SV slots (`GetMaxNumSats()==70`),
  L1 multi-carrier mode (3 carriers), zero-cold aiding/control fields, 580-byte
  payload, 583-byte wire with method header `44 86 06`. The recovered method
  header and the 28-byte synthetic vector are regression-tested; the vector is
  byte-identical to the vendor 0x49f9c0 execution.
- Added `nuxel_gnss_sat_transaction.json`, `--sat-send`, and
  `--init-send --with-sat`. Changed the init-plan SAT record selector to SAT 6/6
  (`SAT_INIT_MULTI_CARR`). Deployed the native transaction/runner/SAT artifact
  to `/usr/lib/nuxel/nuxel-gnss/` with rollback under
  `/var/lib/nuxel/live-deploy/gnss-op36-safety/`.
- Recovered GCM 0x14 as
  `PikeEswRpcGcmEncImp::esw_gcm_rpc_rf_set_dr_init` (0x4a10c0): payload = u8 h,
  u8 radio_mode, u8 flag, u8 pad, then h x (u8 b0, u8 pad, u16 reg, u32 value),
  called from `GlMeSrdAsicinit::ProgramDRRegisters` (0x48ca7c). Added the native
  `serialize_rf_set_dr_init()` model. It is a companion digital-radio init step,
  not the RF frequency plan (GCM 0/0x12); its exact production register table
  remains gated on the real RF subtype/NV state and was not sent.

### Live results (same boot, kernel #17)
- `--sat-send --seq 38` transmitted the 583-byte SAT 6/6 transaction; the shared
  owner reports reliable ACK (`rel_ack`), and the bridge source shows the
  expected 15/1000-byte MEIF chunk reassembly path (620-byte envelope). No
  RPC-31 application payload (`gnss_rx_rpcs=0`).
- Full `--init-send --with-rf --with-sat --seq 41` transmitted all 7 receiver
  parameter transactions, GCM 0/0x12 RF plan, and SAT 6/6 transaction. All 9
  logical requests were reliably ACKed by the transport (seq 1..11 including
  the known first-frame retry), but still produced zero RPC-31 application
  payloads. This is transport acceptance only, never application readiness.
- Added bounded payload-free/raw RX diagnostics to the shared owner
  (`payload_hex`, bounded raw file under `/run/nuxel-ssp-bridge/`). No raw
  application payload has arrived; the 12 received TL packets are transport
  ACK frames with `payload_size=0`, and kernel peer RX counters are nonzero with
  `peer_rx_dropped=0`. SPI standalone `rx=0` remains expected for MCU-initiated
  transfers; it is not a substitute for RPC-31 evidence.
- A bridge restart reflashed firmware (serial 2) and reset the reliable sequence
  to 1; sequence synchronization recovered correctly. The `sensors` lease held
  the rail on through the session; no last-consumer release occurred during the
  active experiments.

### Tests / commits
- Native GNSS unit tests: 127 passed (added SAT builder/artifact tests); combined
  GNSS + bridge/location tests: 162 passed. Commits:
  `4fd94b59` (SAT 6/6 builder/runner), `0cd1af23` (GCM 0x14 serializer + bounded
  raw RX diagnostics), `fba876ca` (wire-format documentation correction).

### Remaining blockers (unchanged acceptance matrix)
- No verified correlated RPC-31 application response (A04), no receiver
  initialization proof, no satellite observations (A05/A06), no fix (A07).
- The 70-slot SAT parameter profile is a capacity/state-derived candidate;
  production per-SV aid/control values and exact vendor transaction ordering
  have not been captured under a running initialized receiver. No RPC-31
  silence root cause has yet been proven beyond transport ACK vs application
  initialization; continue with a verified response-producing query and
  full `esw_wait4initasic` lifecycle recovery.
- RF subtype remains unresolved from actual firmware NV-RAM response; the
  `GetRfInit(3)` payload is a verified table but not proof of this handset's
  final subtype. Do not alter NV-RAM/calibration.
- A08-A36 remain unverified: satellite-derived coordinates, native provider,
  GeoClue/D-Bus/bridge, Settings/QS privacy matrix, Maps/Weather/UI,
  concurrency/idle/power/suspend/reboot/persistence, and regression packaging.

## Operation XXXVII (2026-12-20) — lifecycle table, DR profile, and live verification

### Recovered from the hash-matched DTK9 gpsd
- `GlMeSrdAsicinit` (ctor 0x487490, table 0x7ab6c8) has 16 QHsm dispatch
  entries; the recovery path is initial(0x48818c) → bri_startup_asic →
  bri_wait4flowcontrol → bri_wait4version → loading → bri_wait4bri →
  bri_wait4asic_ready → bri_doubleClkRate → esw_wait4version →
  bri_wait4patchload → bri_wait4RetentionCheck → bri_wait4patchblockload →
  bri_normalClkRate → esw_loading → esw_wait4initasic (0x48bb84).
- `esw_wait4initasic` has a 12-entry detail switch at 0x48bc04/0x48bc7c.
  The flags at `[this+0x29c]` set by details 1/4/5/6/9/10 are
  0x002/0x010/0x020/0x040/0x200(after 3 hits)/0x400; completion gate at
  0x48c210 requires `(flags & 0x52)==0x52` and `(flags & 0x400)` or
  `config+0x17`.  Machine-readable transition table:
  `services/nuxel-gnss/src/nuxel_gnss_lifecycle_transitions.json` and
  native model `nuxel_gnss_lifecycle.py`.
- `ProgramDRRegisters` (0x48ca7c) executed against the real beyond2lte
  `GlMeSrdAsicConfig` (RfType normalized 0x22, gps.xml loaded) emits the exact
  GCM 0/0x14 payload `00000000` (radio_count 0, mode 0, flag 0) and wire
  `04 00 14 00 00 00 00`; added `nuxel_gnss_dr_transaction.json`,
  `production_dr_init_payload()`, and `--with-dr`/`--dr-send`.
- `Bri_RequestNvRamWord7` (0x4878d8) execution against the real config emits
  the three Pike records 13/9/9 bytes through 0x48e330 unchanged; exposed in
  `nuxel_gnss_nvram.py`.
- `InitMachine.emit_init_records` now keeps one vendor Complete per logical
  transaction (params, RF 0/0x12, DR 0/0x14, SAT 6/6) and the runner emits
  RF → DR → SAT in production order.

### Live execution (same boot `10b94685`, kernel #17, bridge active)
- After a fresh bridge firmware load the bridge and MCU exchanged reliable
  ACKs; version query (seq 201) was reliably ACKed (rel 1), then the full
  init stream (params + RF + DR + SAT, seq 210) transmitted 10 logical
  transactions / 13 MEIF chunks, all transport-ACKed (reliable seq 2..14);
  version query at reliable 14 was also ACKed. `gnss_rx_rpcs=0`,
  `last_rx_rpc=null`, all 14 received TL packets pure ACK payload=0.
- Shared reliable-sequence handling now detects a new firmware generation
  per request (boot id + serial + load timestamp), resetting to reliable 1
  after a reload rather than trusting the stale per-boot file.
- No correlated application response yet; no BAM beyond BAM 0.  A04/A05 etc.
  remain unverified.

## Operation XXXVIII (2026-12-20) — network positioning live (APP BAM 1), QS master switch + location deep link

### Live findings (same boot `10b94685`, kernel #17, handset 10.11.12.99)
- **Internet/IP positioning works end-to-end on the physical handset.**
  With the authoritative policy at `enabled=true, network_enabled=true`
  (gnss/assistance off), the root source helper converged
  `geoclue.conf [ip]/[wifi] enable=true`, GeoClue restarted and returned a
  genuine fresh fix through the bridge for `org.nuxel.Maps`:
  `source=network_wifi`, `source_detail="ipf fallback (from WiFi data)"`,
  `kind=network`, `accuracy=25000 m`, provider timestamp, `fix_freshness=fresh`
  (evidence: `evidence/op38/app-bam1-netloc-*.txt`, coordinates redacted).
  Lantern: this is GeoClue IP/WiFi positioning, never labelled GNSS.
- **Master OFF enforced across providers.** `LocationSetEnabled false` ->
  state `disabled`, `GetLocation` returns `LOCATION_DISABLED`, the path unit
  re-ran the root helper and `geoclue.conf` flipped `ip/wifi enable=false`,
  GeoClue went idle. The persisted source preferences (`network_enabled=true`)
  stayed intact underneath the master. Restoring the owner's original policy
  (`gnss_only`) restored `geoclue.conf enable=false` and GeoClue reports
  "No sources enabled".
- **Permission revocation enforced live.** `RevokeCapability(org.nuxel.Maps,
  location:read)` -> `GetLocation` returns `CAPABILITY_DENIED`; re-grant via
  the stored record restored `CheckPermission=true`.
  (Side finding: `RevokeCapability` of a delegate capability currently clears
  every key whose canonical capability matches — a delegate is removed along
  with the grant. This is pre-existing and was undone by re-writing the
  canonical record; flagged for follow-up.)
- **GNSS receiver unchanged (BAM 0 only).** A fresh `--version-query --seq 310`
  again produced a transport ACK-only TL packet (`gnss_rx_packets` 2->,
  `gnss_rx_rpcs=0`, `tty_rx_bytes=20`, `last_rx_rpc=null`). Still no correlated
  RPC-31 application payload; no receiver-init, satellite or fix evidence.
- **GNOME Maps 51.3 installed** from flathub (`org.gnome.Maps`, aarch64,
  Version 51.3). It launches a `Maps` window; the session exposes the
  xdg-desktop-portal `org.freedesktop.portal.Location` interface. A portal
  consent dialog appeared and the app's GL DRM access is limited (`/dev/dri`
  root-only); GNOME Maps location was not exercised through to a fix.
- **Session note.** `/dev/uinput` (the `nuxel-touch-inject` virtual device)
  release wedges `phoc` in `evdev_release -> synchronize_rcu` (D state); a
  `systemctl restart nuxel-wayland.service` recovers the UI and leaves the
  SSP bridge, sensors and GNSS state intact. `ydotool` (persistent virtual
  pointer) does not wedge and was used for input. Avoid `/dev/uinput` on this
  kernel.

### Implemented / deployed
- Quick Settings Location tile: **global master switch** restored (tile state
  = `enabled`, toggle writes only `{enabled}`, provider preferences persist),
  plus **long-press / contextmenu opens the Settings Location tab**.
  Deployed `/usr/share/nuxel/pwa/nuxel-home/js/qs.js` from the handset's
  newer deployed copy (fingerprint overlay era) merged with the master +
  long-press change; backup at `/var/backups/nuxel/op38-pwa-20261220T163328Z`.
- Launcher `openSettingsTab(tab)` + `window.nuxelHome` + `nuxel:open-settings-tab`
  listener; Settings PWA selects a tab from the relay or `#tab-<id>` and
  refreshes the Location tab (`window.NuxelLocationTabRefresh`).
- Tests: `tests/pwnage140000/test_location_deeplink.py` (5). Existing suites:
  134 nuxel-gnss, 86 location/provider/maps/permissions, Node maps-core /
  geolocation shim / QS gesture all pass. `test_topbar_contrast` fails at
  clean HEAD too (pre-existing, unrelated).

### Still unverified
- A04/A05/A06/A07/A08 (correlated receiver application response, receiver
  init, satellites, satellite fix, tracked updates); BAM 1..5 hardware gates
  remain blocked on the receiver application-layer silence.
- Assisted GNSS / SUPL / provider selection beyond the persisted
  `assistance_enabled` preference.
- Live UI interaction proof of the QS tap/long-press (blocked on uinput
  wedge; logic covered by source-contract + backend tests).
- GNOME Maps live location to a fix; Weather live fix with network on.
- Reboot/suspend persistence for the master switch and location tab.

## Operation XXXIX (2026-12-20) — interrupted OFF test resumed, BRI NV-RAM read wired, delegate revoke scoped

### Resume — interrupted reboot test (boot 25f346df, kernel #17, 17:50 CET)
- Arrived with boot `25f346df-7bc4-4b4a-b511-b4f7c117e7c7` (fresh 16:50:13 CET),
  policy `{enabled:false, gnss_enabled:true, network_enabled:false,
  assistance_enabled:false}` (the intentional OP38 test OFF; original gnss_only
  per OP38 evidence). Bridge active, firmware loaded serial 2, owners ['sensors'].
- OFF survived reboot by evidence: LocationGetStatus state=disabled/fix_valid
  false/lat-lon null/active_clients 0; GetLocation + LocationAcquire ->
  LOCATION_DISABLED; geoclue.conf [ip]/[wifi] enable=false; GeoClue started
  16:51:01 "No sources enabled", restarted 16:51:06/21, idle-shutdown 16:52:21;
  no maps/LocationGet call and no transient acquisition in the boot journal.
- Restored owner original gnss_only via LocationSetSourcePolicy (supported API).

### Hardware — first missing event and the BRI NV-RAM read
- Static (hash-matched DTK9 gpsd 502447..933fd): the whole BRI layer
  (GetOutOfLegacy, flow control, HW version, patch/retention, clock rates) goes
  through the 0x48e330 0xe0-stuffer to `[this+136].vtable[+40]`, NOT the MEIF
  0x8002 envelope; Bri_RequestNvRamWord7 uses that serializer and its answer is
  parsed by 0x487b00/0x48e4b0 (0xfe..0xfc; subtype byte 0x80/0x86 at +749).
  esw_wait4initasic needs detail bits 0x2/0x10/0x40 (mask 0x52) + 0x400 from
  firmware events; none observed. MEIF SetInputPacket map re-validated
  (0x00 ACK, 0x01 NACK, 0x02 ERROR, 0x04 STATE_REPORT, 0x0d DEBUG, 0x8001
  compactmeas, 0x8002 PASS_THRU, 0x8004 DAC, 0x8100/1/2/0xa2).
- Wired `kind=nvram` in the shared owner (bridge) + SharedOwnerVersionClient
  .request_nvram + runner --nvram-send (NvRamQueryPlan.pike_full: word7 13B,
  0x80 word 16B, word7 9B, word7 9B). Deployed (backup op39-*Z); live
  --nvram-send --seq 320 (boot 25f346df, firmware reload serial 2): 4 reliable
  ACKs (rel 1..4) then only payload-0 ACKs; gnss_rx_rpcs=0, kernel peer_rx 4
  packets / 40 bytes / 0 dropped. No firmware application reply (BAM 0 only).
- Conclusion: the ESW/BRI channel acknowledges transport but the receiver app
  remains silent; the first required firmware-originated event is still the
  BRI-layer start / NV-RAM reply. No readiness bit forced, no reply invented.

### App/privacy — master OFF and delegate permissions (live)
- network_only: LocationAcquire -> GeoClue network_wifi 25000 m fresh.
- master OFF: state disabled, LOCATION_DISABLED to two authorized clients,
  geoclue.conf ip/wifi false, geoclue inactive, no cached lat/lon/active clients.
  Restored gnss_only (policy file + conf off + state no_fix).
- RevokeCapability collateral fix: bridge and permD now treat a delegate revoke
  as its own switch (sibling location:manage survives); canonical revoke clears
  the family. Live permD deny/revoke/re-grant of location:read verified; bridge
  CheckPermission false + CAPABILITY_DENIED while denied, true after re-grant;
  Maps grants end [location, location:manage, location:read]. Tests: 28 permD
  tests + test-revoke-delegate.py; 150 gnss/orientation tests pass.
- UI note: nuxel-wl-snapshot wlr-screencopy wedged phoc (EGL fence); systemctl
  restart nuxel-wayland recovered, snapshot works after. pwa-host control FIFO
  found (/run/nuxel-pwa-host.cmd), state log /run/nuxel-home.state.
- Still unverified: QS tap/long-press live UI proof, Gnome Maps/Weather live,
  4 GrapheneOS-style setting controls audit, GNSS reply/init/satellites/fix
  (A04..A08), suspend/reboot persistence of the master switch beyond the OFF case.

## Operation XL-B (2026-12-21, Flash) — handover reconcile + decisive trigger isolated

### Reconcile at handover (~09:06 CET)
- Inherited boot 25f346df (up 16:22), kernel #17, HEAD e312214e. `nuxel-ssp-bridge`
  inactive since 08:27:25; /run/nuxel-mcu/state.json firmware_loaded=false (release).
  Kernel SSP state: `shutdown=1 resetting=1 enable=0x3` (stuck from E8h/E8i/E8j).
- E8i did NOT complete: probe B (t+8.5s) and C (t+18.9s) were RPC-3-absent; `nuxel_bringup=1`
  was EBUSY. E8j (last, 09:02) same shape (B t+9s OK, C/D/E/F absent, reset_mcu x2).
  No Onyx experiment processes alive (deathwatch/snapshot/touchd are passive monitors).

### Recovery of stable MCU operation (supervisor-driven, no overrides)
- `systemctl start nuxel-ssp-bridge` -> supervisor saw the stale `resetting=1` flag,
  adoption failed (nuxel_bringup EBUSY), flash failed (ttyBCM held by its own fresh peer),
  exited for systemd restart; the restart's restart-path re-flashed cleanly (flash rc=0
  50.5s) and `initialize_mcu` returned WHOAMI 0x55 -> **stable**: shutdown=0 resetting=0,
  enable=0x3, fresh accel+gyro, 0 timeouts / 0 resets for minutes.
- In that stable state a shared-owner probe reproduced the genuine firmware reply:
  `--rpc-probe --probe-ids 0,1` -> **RPC-0 -> RPC-3 12B `b07547001f43060000000000` @4ms**
  (then only autonomous RPC-24 `rpc_engine.cpp` 36B notifications). Second probe after
  ~4 min healthy: RPC-3 @1ms. So the firmware RPC-3 path is real and reachable with the
  shared owner in a healthy instance (no reload needed).

### Decisive trigger isolated — the GNSS probe kills the SSP bypass stream
- Timeline on the healthy 09:21:11 instance: no GNSS traffic -> stable 4 minutes
  (RX-zero lines 0, resets 0). Sending ONE RPC-30 probe (RPC-0) at 09:25:07 ->
  within <1 s `bcm_ssi_rx @ RX length is still read to 0. Set 254` storm begins, the
  kernel's `SSP_MCU ... Sensor_Bypass` bypass stream stops (~09:25:08), `check_wait_event`
  (7 s no-event watchdog) fires at 09:25:15 -> `reset_mcu` -> ssp_enable(false) ->
  `resetting=1` (sticky) -> nuxel_bringup EBUSY -> supervisor flash-reload cycle.
  The 09:17 instance behaved identically (probe 09:19:22 -> storm 09:19:23 -> reset 09:19:31).
- The kernel `bcm_rxtx_work_func` spins on the stuck `host_req` with 0-length SSI reads
  (SPI clock-set rate jumps ~8/s -> 100-300/s; "load average 13").
- Therefore Onyx's "3-6 s survival window after flash" is exactly this: the probe is
  answered (RPC-3) and then the MCU stops the bypass stream / the link goes incoherent.
  It is NOT a timer and NOT the kernel polling loop itself (killing polling changed nothing).

### Direction (next)
- The MCU's RPC-24 notifications (`rpc_engine.cpp`, `pvt_api_internal.cpp`) correlate with
  the GNSS app being engaged. In vendor lhd the RPC-24 handler (0x3d388, id 0x18) reads
  five fields (size/filled/remain/ReliableAvailableSize via vtable+0x70, a byte via +0x48
  and a pointer via +0x78) and calls the navigation-data sender (0x35ef4, chunk loop
  1000 B via vtable+0x48) — i.e. the AP must act on the notification (send the next
  chunk / advance the window). Our bridge drops all non-30/31 RPCs -> the MCU's
  transaction stalls -> bypass stream dies -> watchdog reset.
- Implement AP-side RPC-24 handling (credit/window advance + next-chunk send) in the
  shared owner, keep sensors alive, then re-probe RPC-0/58 and the BRI/MEIF init.

### Flash session 1 (2026-12-21 ~10:44–11:10 CET) — kernel #18, timestamp gating, ACK gap found
- Live at session start: boot a731a89b (booted ~09:50), kernel `#18`
  (4.14.253-g73727632c863-dirty; #17 + untracked patch 0035
  nuxel-ssp-reset-peer-ownership, built 09:48). Supervisor flashed cleanly
  09:51:27→09:52:18 (rc=0, WHOAMI 0x55), stable; `nuxel-ssp-bridge` active.
  E8i/E8j had NOT completed (B/C probes RPC-3-absent). No Onyx experiments alive.
- Re-ran E9a on the healthy instance (10:51): ONE shared-owner `kind=probe`
  rpc_id=0 → RPC-3 `b07547001f43060000000000` @1ms + rel_ack @1ms. Within ~1s
  the `bcm_ssi_rx @ RX length is still read to 0. Set 254` storm starts (0-length
  SSI reads, host_req stuck high), bypass data (0x37) stops, 7s later
  `check_wait_event` → reset_mcu → shutdown=1 resetting=1. 0035 keeps the
  bridge alive (no SIGKILL). No `completion is timeout` in this session's log.
- Deployed bridge ordering fix (ca7b6d49…, backup .bak-opxlb-1048): relay the
  kernel peer frames BEFORE the periodic timestamp, and only emit the
  synthetic MSG2SSP_INST_CURRENT_TIMESTAMP when no GNSS request is pending and
  no kernel peer frame was relayed for ≥1s (NUXEL_SSP_TIMESTAMP_MIN_QUIET_S).
  Tests added; 168 orientation tests pass. This is a safety/ownership change;
  it did NOT prevent the probe desync (a storm still happened).
- ACK gap (matched source, bbd_rpc_lh.c): the kernel TL parser computes
  usAckFlags (F_PACKET_ACK / F_RELIABLE_ACK / F_RELIABLE_NACK) but never sends
  any ACK frame; the bridge also only reads MCU ACKs and never sends TL ACKs.
  Vendor lhd's TransportLayer had a Tx half. RPC-24 payloads report
  ReliableAvailableSize=0. Candidate root cause of the MCU stall: AP never
  ACKs the MCU's TL packets (RPC-3 replies, RPC-24 notifications, RPC-33).
  Next: E9b bridge TL-ACK experiment, then kernel 0036 ACK path.
- Evidence: evidence/opxl-b/FLASH-SESSION-1.md, /tmp/opxlb-dmesg.log (device),
  evidence/opxl-b/20261221-1055/nuxel_ssp_bridge.patched.py.

### Flash session 1 checkpoint (11:16 CET)
- Healthy instance restored after E9b/E9c: fresh flash 11:14:19→11:15:09
  (rc=0, WHOAMI 0x55, stream accepted), shutdown=0 resetting=0, enable=0x3,
  accel/gyro live, gen a731a89b:1:1797848109.96.  Bridge deployed
  b206a501… (HEAD 5ec9da87: timestamp gating, TL ACK for decoded non-sensor
  packets, non-reliable probe option, tests).  No probe sent after restart.
- E9b (bridge TL-ACK for non-sensor packets) and E9c (non-reliable probe) both
  reproduced the RPC-30 stall: RPC-3 reply, RPC-24 (size=222, filled=0,
  remain=0, ReliableAvailableSize=0) loop, `RX length … 0` storm,
  check_wait_event reset; bypass data freezes afterwards.
- 0035 `nuxel_bringup` on a resetting instance clears resetting (no EBUSY)
  but initialize_mcu -> reading ID -1 -> power-cycle retry kills RAM
  firmware -> EIO; recovery requires flash.
- E9d (11:16): RPC-1 probe → RPC-4 @56ms → same RPC-24 loop/storm/reset →
  any answered TL RPC request stalls the hub (not id-specific).
- Checkpoint 2 (11:18): healthy instance restored (flash 11:16:29→11:17:20,
  WHOAMI ok, stream accepted, gen a731a89b:1:1797848240.24, shutdown=0
  resetting=0, accel live); no probe sent.

## Operation XLIV continuation (2026-12-21 18:45 CET)

- Recovered the live handset after the previous session had already rebooted
  (boot `acc5a30a-2d49-4a83-9819-2b08867fb0f9`, kernel
  `4.14.253-g73727632c863-dirty #18`, firmware serial 2, shared owner and
  sensors active). Backed up the deployed bridge and deployed commit 685f372d
  with the bounded-event observable (`689b7122...`).
- Executed the corrected-deadline experiment (10-second window, 20-second
  client poll): RPC-0 → RPC-3 `b07547001f43060000000000` at 1-4 ms with the
  correct firmware generation. On the same instance the RPC-1 → RPC-4 reply
  (`00000000`) and RPC-58 → RPC-59 (155-byte Broadcom 4775.B0 version) were
  also captured. Every answered navigation RPC was followed within <1 s by
  repeated 36-byte RPC-24 `rpc_engine.cpp` notifications (flags 0x280,
  size=222, filled=0, remain=0, ReliableAvailableSize=0) and then the
  `bcm_ssi_rx @ RX length is still read to 0` storm and MCU reset. This
  reproduces E9 on a fresh generation and proves the collapse is not
  generation- or deadline-specific.
- Root-cause refinement from matched lhd: the RPC-24 notification uses TL
  INTERNAL|IGNORE_SEQID (`flags 0x280`). The bridge's ACK-intent path was
  transmitting a TL ACK for those packets, interleaving an extra AP->MCU
  frame. Added suppression of ACK intents for INTERNAL/IGNORE_SEQID packets,
  reliable matching of ACK intents to their source packet, and immediate
  bounded status flush for non-completed notification bursts. Offline:
  40 orientation GNSS tests pass, including the live-format RPC-24 suppression
  regression; deployed bridge sha256 `b9aafd74...` with rollback
  `/var/lib/nuxel/pwn-gnss-final/rollback-20261221T173848Z/nuxel-ssp-bridge`.
- Live re-test after that deployment: the one RPC-0 request still received
  RPC-3 + 11 RPC-24 notifications and still entered the same SSI storm and
  reset. The ACK suppression eliminated one ACK interleave but did not cure
  the MCU-side navigation-data transaction stall. Remaining blocker is now
  isolated to the RPC-24 navigation-data credit/transaction state (vendor
  `OnRpcTxNavigationDataTransactionNotification` / `RpcEngine` reliable
  window), not framing, reliable sequence allocation, the 8s client deadline,
  or ACKing internal notifications.
- No satellite measurement, genuine fix, provider/app live acceptance or
  production persistence gate passed. The handset's supervisor/firmware path
  remains intact and no acquisition is active; after the final probe the MCU
  was in `shutdown=1 resetting=1`, so the next executable action is
  `systemctl restart nuxel-ssp-bridge` to re-flash and return to
  `shutdown=0 resetting=0` before resuming RPC-24 transaction recovery.


## Operation XLV correction (2026-12-21)

The matched owner-local DTK9 lhd receive path proves RPC-24 is an assertion
record. `0xde` is firmware source line 222 in `rpc_engine.cpp`; the following
words are diagnostic arguments and timestamp. The distinct AP send-path log
string `ReliableAvailableSize` does not describe this RPC-24 payload. The
pre-existing source correction in `nuxel_ssp_bridge.py` now decodes that
record, and malformed records without a source name fail closed. No credit,
next-chunk or reliable-queue action is justified by RPC-24 itself.

The observed TL flags 0x280 are EXTENDED|IGNORE_SEQID, without INTERNAL.
An earlier regression constructed 0x380 and checked only a 0x280 bitmask;
the regression now constructs and asserts the exact observed 0x280 flags.
The XLIV ACK suppression is preserved. Its live test did not prevent the
SSI zero-length storm; no transport BAM follows from ACK policy alone.

Current read-only handset state: boot acc5a30a-2d49-4a83-9819-2b08867fb0f9,
kernel #18, firmware loaded serial 2, active SSP/Nuxel/orientation services,
MCU test BCM47752KUB1G,NG,OK, deployed bridge hash b9aafd740680c1bae54b16df6f55c2afab7fdafdcc35d4a3807aaeef0590b952.
No pending GNSS request in status. No GNSS request, service restart, firmware
reload, kernel flash or reboot was performed in this correction pass.

Actual remaining root cause: firmware assert at rpc_engine.cpp:222 is genuine,
but its source predicate is unavailable; the matched lhd confirms only how
the AP receives the diagnostic. Kernel bcm_ssi_rx reads a zero SSI length,
substitutes 254, and repeats while HOST_REQ remains high. Evidence does not
establish whether firmware asserted HOST_REQ due to its internal error,
malformed AP startup state, or an independent SSI flow-control fault.
Do not send a guessed navigation chunk or claim a corrected transaction.
Shared-hardware coordination was requested before any physical experiment.

XLV additional verification: exact /dev/bbd_patch export and decoded blob
matched pinned hashes. The blob contains `patch_rpc_engine.cpp`, not the
base firmware's rpc_engine.cpp:222 assertion predicate. Read-only phone
check found sole ttyBCM/bbd_sensor owner PID 319106, zero SSI-zero storm and
zero reset_mcu journal entries over five minutes. `mcu_test` said
BCM47752KUB1G,NG,OK. The source diagnostic correction is not deployed;
shared-hardware coordination remains pending. Current requested regression
suite: 407 passed; focused bridge/TL cases: 61 passed.

Kernel journal causality: first reset at 18:18:37 preceded impossible FC
`Bwritten 65535 of 30` at 18:19:16; RX-zero storm began 18:19:29 and a
second reset followed 18:19:37. The FC path has a false-success return
bug, but chronology rules it out as the initial trigger in this trial.
See `evidence/opxlv/RPC24-CONTRACT.md`.

## Operation XLV — TL internal-sync experiment result (2026-12-21)

Deployed the matched-lhd TL internal-sync handshake (commits 2c5bbab0,
1264b7a3, 3900dd69; bridge sha256 51bbe74d…, tl 76981873…; rollback
/var/lib/nuxel/pwn-gnss-final/rollback-20261221T183210Z). Bounded live RPC-0
probe against a freshly re-flashed healthy MCU (WHOAMI 0x55, stream accepted,
shutdown=0 resetting=0).

GENUINE RESULT: the firmware DOES answer the internal sync request (opcode-0)
with the 8-byte opcode-1 response (token echoed, packet-seq byte 213,
reliable-send-base byte 0). The sync handshake is therefore real and
necessary, but NOT sufficient: after the acknowledged RPC-0, the firmware
still emits the rpc_engine.cpp:222 assertion loop, the SSI RX-zero storm and
the watchdog reset recur exactly as before. The RPC-3 version reply still
arrives (correct asic id b0754700, 4 ms).

Disassembly of lhd 0x40b10 corrected the opcode-1 field layout: the
reliable-send-base byte is 0, so the bridge's reliable seq 1 was correct.
The internal-sync hypothesis for the assert is falsified. The remaining
defect is the firmware's own post-answer assert, whose predicate is in the
closed ROM; the fixed diagnostic word 0x008fae78 observed across two
generations is recorded for further reverse engineering.

Framing, ACK policy, reliable sequence, and internal sync have now each been
eliminated as the assert trigger. Handset was restored healthy afterward
(shutdown=0 resetting=0, no storm, no reset). No transport BAM or satellite
first light is claimed.


## Operation XLVII recovery + live execution (2026-12-22)

- Recovered exact state after `pwn-gps-run.log` (DeepSeek XLVI) + handset inspection:
  HEAD 61c68343, uncommitted work preserved in commit 39e31d2a (tracked + .tmp-xlv-re);
  handset boot `acc5a30a-2d49-4a83-9819-2b08867fb0f9`, kernel #18, shared owner
  active, rail 1, sensors enable=3.
- E26 integrity defect found and fixed: `def main():` had been inserted before the
  probe helpers, causing `NameError: name 'main' is not defined`. Corrected script
  (sha256 524a826d…) compiled, deployed and executed; results in
  `.tmp-xlv-re/e26_clean.py` / `evidence/opxlv/OPXLV-RUN-LEDGER.md`.
  E26 result: RPC-28(1) + RPC-30 v94 got transport ACKs only; state RPC-1 returned
  RPC-4 + three RPC-24 `rpc_engine.cpp:222` assertions. No receiver activation.
- **Sustained transport re-qualified**: 20 cycles x 6 correlated exchanges =
  120/120 application replies (RPC-3, RPC-4, RPC-59 families) over 306.4 s on a
  single firmware generation `acc5a30a…:2:1797939805.3032632`, zero RPC-24, zero
  SSI RX-zero storm, zero resets, one shared owner, fresh accel 20/20 & gyro 15/20
  (still = unchanged when stationary). This is small-RPC-only, not receiver-startup
  qualified. Evidence: `/var/lib/nuxel/evidence/opxl/mt2-results.json`.
- **Activation chain reproduced after a supervised reload (fresh gen
  `:2:1797940446.5570521`)**: `start28` (RPC-28 `01`) -> RPC-31 MEIF ACK + NACK
  `0x016c` + STATE_REPORT 0x0004; `passctrl` RPC-30 Data (MEIF control frame
  `a593 0300080003000a001800 a568`, u16-prefixed) -> RPC-31 ACK 0x0000 + STATE;
  `nvram_outer` RPC-30 Data (MEIF `a593 fe00fd436c0000c007000000fc a568`) -> RPC-31
  NACK `0x016c`. Reproduced twice (E39/E41/E42). `start28` must precede the MEIF
  control frame: E38 without it got zero responses; the chain stays responsive to
  RPC-1 afterward.
- **MEIF 0x8002 receiver-parameter init still NACKed (UNRESOLVED)**: after the
  activation chain, get_version and init0 (full 1072 B receiver params) return
  genuine NACK `msg 0x0001` with reason 0 (unexpected serial) and detail equal to
  the low byte of our envelope `next_meif`; sequences 0..16 all rejected (E43-E55).
  Static re-check: `meif_nack_msg` (0x47ed7c) stores request seq high byte into the
  codec TX counter on NACK; SetInputPacket mismatch at 0x486688 only counts. Exact
  producer remains to be disassembled; E44/E47/E49/E52 inner-seq variants were
  silent, not accepted.
- Kernel/state anomaly: after the E26 state probe at 12:24 three RPC-24 assertions
  appeared and later one `reset_mcu` (dmesg 74064.3 s) occurred. All subsequent
  hardware experiments were preceded by a supervised bridge restart/reload; final
  handset healthy: firmware_loaded=true, serial 2, rail 1, sensors streaming, shared
  owner active, no failed units.
- Tests re-run: 242 Python (orientation+GNSS+location provider) PASS, Node QS and
  Weather-policy PASS. No physical GNSS acceptance, fix, Maps or reboot gate passed.


## Operation XLIX resume (2026-12-22) — rpc_engine.cpp:222 cause isolated

The recurring RPC-24 `rpc_engine.cpp:222` assertion is caused by the u16
length prefix on the bare query RPCs (0 GetVersion, 1 GetState, 58
GetVersionExt).  Recovered X22-X25 from the interrupted Flashbang run and
reproduced the cause three times on the physical handset:

- Fresh generation, zero-length records (no u16 prefix): RPC-0 -> RPC-3,
  RPC-1 -> RPC-4, RPC-58 -> RPC-59 all correlated, zero RPC-24.
- Same generation then RPC-1 with `u16_prefix=True` (payload `0000`, or a
  prefixed non-empty payload): RPC-4 + 2 RPC-24, MCU application wedged
  (no further RPC answers, sensor stream stops, MCU TX timeouts) until a
  supervised firmware reload.
- RPC-30 navigation traffic keeps its vendor u16 prefix; the activation
  chain (RPC-28 Start -> pass-control -> NVRAM outer) stays clean.
- 30/30 correlated zero-length exchanges over 37.8 s, one generation, zero
  RPC-24, re-qualified the sustained transport.

Correction: `request_probe` default `u16_prefix=False`; bridge probe path
defaults to no prefix and fails closed on a u16 prefix for ids 0/1/58 or an
empty payload (explicit `rpc_engine.cpp:222` error); runner `rpc_probe`
default no prefix, `--probe-u16` opt-in.  Deployed bridge 25a429c5…,
transport 3628b3e4…, runner 051c6bb1…; 351 GNSS+orientation tests and 87
location/Maps tests pass.

The receiver init0 acceptance remains unresolved: after activation, 0x8002
version/init frames are NACKed (detail = our wire next_meif) or dropped, and
one earlier trial saw MEIF ERROR 0x1007 (sub-block 0x8002, offset 0).  No
satellite, fix, provider or reboot gate is claimed.

## Operation LII resume (2026-12-23) — SETUP reached, IDLE rejected ("GPS BB not responding")

- HEAD de529c79 (pushed to cs/pwn-gnss-final). Owner pwn-gps.md preserved.
- Handset boot `1bef27f4-7082-432f-bf22-0ccf4bd46220`, kernel #… 4.14.253
  g73727632c863-dirty. Fresh firmware generation after a supervised bridge
  reload (rollback /var/backups/nuxel/oplii-20261223T215116Z):
  `1bef27f4-…:2:1798059136.8773541`. Transport healthy, zero RX-zero storm.
- Deployed bridge 1905b9e3… and transport e848f9e8… == HEAD.
- **MEIF state machine recovered** from the matched BBD patch ram_image
  (base 0x800000): outer `tbh` 0x81c41a maps requested state →
  handler; a secondary `tbb` 0x81c464 (index = current-1) inside the
  IDLE(4) handler selects by the CURRENT state.  SETUP request always
  yields ERROR 0x1001.  OFF/SLEEP/TEST/SHUTDOWN require current IDLE;
  ON requires IDLE or POWER_SAVE; POWER_SAVE requires ON; IDLE is allowed
  from SETUP/OFF/SLEEP/ON/POWER_SAVE/TEST.  PASSTHROUGH(10) has a
  dedicated path (0x81c35e) outside the `tbh`.
- **ACK is not acceptance**: the control handler emits MEIF ACK (msg 0)
  at 0x81c2fe before the transition dispatch for every control message.
  A bridge that clears its pending slot on msg 0 therefore drops the
  subsequent ERROR/STATE_REPORT.
- **Physical E-opli-4/8**: RPC-28 Start(1) puts the ME in SETUP; CONTROL
  SETUP echoes STATE_REPORT current=1 requested=1 (provisional, no terminal
  reply); CONTROL IDLE(4) from SETUP returns ERROR **0x8000**, whose raw
  body is the ASCII text **"GPS BB not responding -- ERR\n"** (firmware
  GlMe_PeIfImpl::CommunicationBreakdown, ram_image 0x8146e0).  This is the
  first unresolved transition: the receiver's GPS baseband/measurement
  engine does not respond during the SETUP→IDLE transition.
- Fixed: bridge 0x1001 operands are two u32 words (vendor ldp w3,w4,[x19,#8]);
  transport client now skips a provisional STATE_REPORT interim document and
  waits for the terminal reply (E-opli-8 surfaced it: ctrl_setup_probe now
  times out with provisional=true + the report, not a fake ok).
  Tests: GNSS+orientation 222 passed.
- No MEIF application acceptance, receiver initialization, acquisition,
  fix, applications, privacy or reboot acceptance claimed.
