# OPERATION PWN GNSS FINAL — agent execution contract

## Mission and authority
Work only in cs/pwn-gnss-final, based on main 122f48d1cfc6ac2787bf14fdcdfb71334e24bf6f, current-state document pwn-gnss-final-current-state.md. Continue from actual checkout, inspect concurrent changes. Deliver genuinely native satellite positioning on SM-G975F/beyond2lte, no Android userspace runtime dependency in production. No fake fixes, no IP/Wi-Fi as GNSS, no mock-as-live, no bypass of permissions, no disabling failing tests to pass. Fix discovered blockers and iterate until gates pass, not just produce reports. When physical access, lawful owner-only artifacts or explicit approval for dangerous operations is unavailable, pursue all other independent work, preserve a precise reproducible blocker and never claim PASS. Do not merge main, tag or version bump without owner authorization; keep PR updated.

## 0. Baseline, audit and preservation
Fetch all refs/tags, verify clean worktree, pin main/branch SHAs, enumerate open PRs and all unmerged refs (including generic SSP branches). Use git log --left-right --cherry-pick, git diff with merge base, path-scoped diff plus grep of GNSS/BBD/SSP/GeoClue/location symbols. Recover only missing, reviewed GNSS-relevant hunks or commits with provenance. Do not wholesale merge stale R25 (only PROMPT-R25.md; incorporate its requirements here). Locate moved reports via git log --all --name-only and history. Check manifests, packaging, kernel tree sources/config/DT, boot and device live hashes, /proc/version, target model, SPI binding, GPIO/regulator/IRQ ownership, device nodes and logs, permissions, service states. No blind opening of BBD devices. Preserve current boot image and exact rollback instructions, verify recovery console, remote access and userspace rollback before any writes. Coordinate shared SSP ownership with parallel sensors work. Never touch modem/EFS/radio/bootloader or unrelated branches. Explicit owner approval before kernel/boot flash, risky power/reset or physical steps; no destructive test. Keep stock artifacts owner-local, provenance/hash and legal-use only; no proprietary binaries or private tracks in Git.

## 1. Firmware and protocol truth
Resolve BCM4773 historical labels vs BCM47752 newer module documentation using matching stock firmware, DT compatible, actual ASIC revision, embedded header and verified hash. Check docs/hardware/gps/{GPS-BLOCKERS,GPS-TEST-REPORT,GPS-IMPLEMENTATION}.md, services/nuxel-gnss/README.md, tools/s10plus/ssp-runtime/README.md, tools/s10plus/ssp-native, pwn-ssp, moved reports and kernel drivers/sensorhub/brcm/bbdpl. The old missing-firmware diagnostic is not sufficient. Make inventory distinct for embedded blob present/identity verified, actual download, operation ACK, firmware running, receiver started and fix valid. Keep host and device provenance separate and fail closed.
Use matched owner stock artifacts (lhd, gpsd, libwrappergps, configs, sensor HAL and dependencies as available) solely for lawful offline analysis or strictly isolated hardware-denied reference experiments. Inspect hashes, ELF imports, namespace and ABI closure. Reuse inspect_lhd_init.py and replay_lhd_response.py and exact-source native decoder. Recover request/response RPC IDs, length/endian, record sequence and validation, synchronization, reliable queue ACK vs application completion, state/version checks, patch chunks, startup/stop and error semantics. Use independently verified vectors, replay and negative tests; distinguish malformed callbacks that mutate state from actual accepted response. No guessed RPC, no arbitrary firmware writes, no speculative READY; document sources and invariants. A missing artifact must be actively searched in owner-authorized local stock images/backups and repo history; do not download mismatched firmware or share it publicly.

## 2. Native MCU bring-up
Build and run make -C tools/s10plus/ssp-native OUT=/tmp/ssp-offline all check and make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers all check; run check_protocol_replay.py and matching Unicorn tests per README; adjust for actual checkout. Implement only proven initialization operations in native Linux code. Retain refusal gate for incomplete protocol. Add single owner of BBD transport and GPS power shared with SSP, process lock, bounded nonblocking RX/TX, cancellation, retry budget/backoff, watchdog, safe cleanup and state restoration. Verify operation acknowledgements, sequence and timeout handling before moving to next stage. Add device mock/socketpair tests, malformed CRC/length/ACK tests, simulated disconnect and power failure. After rollback and approved hardware trial, capture before/after rail, IRQ, SPI counters, MCU chip ID, mcu_test, patch acceptance, actual bidirectional frames and journal. If silent, troubleshoot DT pinmux/regulator/reset/IRQ/wake, transport ownership, runtime power and kernel LHD reset handshake; compare stock boot and matched driver source, change the minimum proven kernel code only if necessary. Do not bypass reset gating blindly. Verify sensors not regressed, boot stable, power restored. Repeat safe bounded sessions until MCU ready or reproducible physical constraint; no falsely successful READY.

## 3. Native GNSS acquisition and position
Recover verified GNSS core start/stop, acquisition, assistance, solution and satellite status formats from matched protocol evidence. Implement decoder and producer with explicit provenance, valid fix type, finite/range-checked coordinates, nonnegative accuracy, receiver UTC/monotonic age, speed/course/altitude when available, satellite data only when actually measured. No zero/default coordinate, guessed timestamp, derived satellite count, or stale data as fresh. Keep 0,0 valid when actually received. Reject invalid flags, malformed data, replayed or implausibly future timestamps; tolerate no-sky and warm/cold start. Transport framing ACK is not fix. Use source-verified NMEA only after native decode if providing standards adapter; never attach stock gpsd to binary ttyBCM. Expose bounded native service, least privilege and protected socket/DBus, health/stage/last error, private logs, demand leases, refcounts and restart recovery. Connect source to GeoClue/portal via supported local mechanism (verify installed version and interface; local network-NMEA may be viable if authenticated/local-only and sourced solely from native decoder, not external network). Keep direct trusted GNSS provenance for Nuxel bridge, never infer from GeoClue Description/accuracy. Ensure native apps also use real provider. Do not implement parallel fake GeoClue service or unrestricted D-Bus. Package fresh source builds, units, dependencies, SELinux, manifests, clean image install and upgrade/rollback.

## 4. Independent source policy and privacy
Add persisted master location, standalone GPS/GNSS, internet/network location, optional separate assistance switch (default OFF when testing pure satellite). Preserve existing user's network setting on migration; GNSS opt-in and fail closed when unknown. Master OFF overrides both, source OFF revokes affected leases and invalidates caches/results/in-flight generation, no background starts from status polls. Policy changes authorized location:manage, read coordinates only consented location:read, native and Flatpak portal clients honor same policy; prevent direct GeoClue bypass and unauthenticated producer injection. Stop network source in GNSS-only mode at provider level, not just filter UI; disable Wi-Fi scans, IP/cell geolocation, SUPL/A-GNSS downloads and any location-provider outbound traffic in strict mode, keep map/weather content networking separately controlled. Avoid disrupting SSH or unrelated connectivity; use per-service deny/monitoring then owner-approved airplane/offline tests. Source mode matrix: master OFF neither; GNSS ON network OFF fresh satellite only; GNSS OFF network ON fresh approximate network only; both ON prefer valid GNSS with explicit fallback provenance; both OFF no provider. Unknown/mixed/conflicting sources cannot be satellite proof. Add source change race, stale cache, concurrent leases, app restart/revoke, upgrades/reboot, direct native/portal access and deny tests. Expose Settings Location & GPS toggles, Quick Settings master, source indicator, accuracy/fix age, searching/no fix/unavailable/error and diagnostic readiness. No private coordinates in unauthenticated status. Ensure no silent reenable on reboot.

## 5. Apps — real UI
Nuxel Maps: use actual Locate button, fresh GNSS-only fix, marker/accuracy circle, source and age; confirm repeated stationary updates and use independent recorded fixtures for movement regression; stop after watch closes/revocation. Cache map tiles before offline tests, attribution preserved; map data requests independent of internet positioning, obey cache-only mode. Nuxel Weather: Use my current location, consume same fresh satellite fix and verify request uses it (owner-local redacted evidence), show GNSS provenance; forecast requires network unless cached, never fallback to IP location in GNSS-only. With internet location OFF but forecast content allowed, verify real forecast. With network fully off, honest forecast offline state and still valid coordinate; no fake forecast. Third-party app: use Nuxel Software UI to find/install GNOME Maps (org.gnome.Maps if available for actual aarch64 remote), non-Google GTK/Flatpak; if unavailable choose another actual GTK/Flatpak map client that supports live GeoClue location, document why and package/architecture. Inspect Flatpak permissions, use standard portal/GeoClue and consent, click current location, prove GNSS-only result matches receiver, revoke while active, app closed stops lease. Do not hardcode coordinates or use test overrides. Demonstrate all three in foreground; capture screenshots with coordinates redacted and timestamps/source/accuracy preserved.

## 6. Mandatory tests and live GNSS acceptance
Run services/nuxel-gnss/tests, tests/a72/test_location_provider.py and test_maps_location_integration.py, tests/pwnage42000/test_gnss_provider.py, tests/pwnage64000/test_gnss_completion.py, Node tests/pwnage42000/test_geolocation_shim.js and tests/a72/test_maps_core.mjs, A33 GNSS diagnostic fixtures, complete relevant bridge/portal/permd and packaging CI. Review changed source-label tests for other GeoClue consumers. Add hardware protocol fixture suite, source-mode matrix, negative source spoof/mixed, time/accuracy, failure/recovery, concurrency, policy/cache/lease tests. Log exact commands, versions, exit codes and artifact hashes. Separate SOURCE_VERIFIED, HOST_TESTED, BUILT, DEPLOYED, LIVE_HARDWARE, OWNER_VERIFIED, BLOCKED, NOT_TESTED.
At the authorized current indoor handset placement: disable network location and assistance, invalidate caches, establish no location-provider outbound traffic (packet counters/redacted capture, no personal data); if needed disconnect Wi-Fi/data without losing recovery path. Record native receiver solution and same fresh position through all three apps. Target cold TTFF <=300s, warm <=60s, accuracy <=50m (historic acceptance targets, record actual and investigate failures); repeat at least three cold/warm cycles, recorded independent movement fixtures (report replay separately from physical verification), no-sky behavior, revocation, source switch, simultaneous apps, restart, suspend/resume and 3 reboots. Independent known reference comparison; exact coordinates only in restricted owner-local logs. Prove GNSS-only with networking unavailable, not merely UI switch. Repeat network-only and both-off negative controls; restore original connectivity and policy with owner consent. Validate Wi-Fi, cellular, calls/SMS, audio, graphics, sensors, battery and boot regressions. Genuine receiver evidence is mandatory; retain unverified gates honestly. Outdoor placement and owner relocation are not prerequisites. Continue independent acceptance work when live evidence is unavailable.

## 7. Finish
Update current-state doc after each verified milestone and write docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md with matrix, provenance, observed stage, root causes, fixes, commands, test results, redacted artifacts and rollback. Correct conflicting historical status without erasing history. Update README/features/docs only to actual evidence. Inspect git diff, no unrelated changes/secrets, run all applicable CI, git add explicit files, commit and push to cs/pwn-gnss-final, update existing PR with test matrix. Do not merge or publish release until explicitly requested and owner verification complete. Iterate on every safe actionable blocker. Final answer must clearly state which gates passed and remaining constraints. Completion is not a running daemon; it is independently verified native satellite fix in all three apps and enforced source controls.

## 8. Shared SSP branch work recovered (mandatory early checkpoint)
The GNSS branch imports the four native downloader/test files from cs/pwn-sens-final at cd0621b0005d0f5577d9e33ed9c64d554a591b1c; inspect these against main, run the extended Makefile check and review live mode safety. Read cs/ssp reports/SSP-06_01-GNSS-SERVICE-REMEDIATION.md, SSP-06_01-MCU-ROOT-CAUSE.md, SSP-06_01-STAGE-06-HANDOFF.md, SSP-05_16-GNSS-POWER-TIMELINE.md and timing/authorization/recovery reports. Fetch the exact source branches, not stale merge-base files. Do not merge the entire sensors branch; coordinate with its agent and reuse proven common lower-layer changes as a single owner. The new persistent unit condition mirrors prior live remediation: runtime authorization file absent by default and no auto-retry. Verify installed unit/hash, disabled state, no boot rail access or READY and no stale bytecode; never auto-create the authorization marker. Treat Stage 06_01 as ROM first light NOT_RUN. Separate S1 ROM-only from S2 download/start, get scoped approval, record correct recovery limits, validate actual ROM and application responses. MCU handshake is not sufficient proof; reconcile report disagreement. Do not write nuxel_bringup or cold-cycle regulator speculatively; audit actual kernel recovery side effects. Work through remaining native acquisition/position tasks even if physical trial awaits approval; do not activate RF/flash or bypass the gate by assuming a prior report authorizes this session.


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


## Session XXIX (2026-12-19)

- Verified live handset baseline, BOOT partition identity (`sda14`, PARTNAME
  boot, 56 MiB), live BOOT SHA256 and rollback SHA256; preserved CMA and other
  agents' work. No kernel/BOOT mutation occurred.
- Confirmed from the running kernel source and live dmesg that the remaining
  transport blocker is `bcm_on_packet_received()` routing non-sensor TL
  replies to `bbd_nuxel_peer_rx()`/`callback_bbd_on_packet()` instead of the
  userspace ttyBCM owner. `rx=0` and zero `Nuxel peer rx` prove the GNSS
  application receive path is not qualified.
- Implemented the userspace receive demultiplexer in the sole ttyBCM owner
  using `nuxel_bbd_tl.TransportLayerParser` (fragment/concatenation/multi-RPC
  safe), RPC-30/31 dispatch by verified RPC id, bounded payload-free
  diagnostics, non-blocking poll wakeups, shared-owner version IPC client
  (`SharedOwnerVersionClient`), gated `--version-query` runner command and
  supervisor robustness. Added regression tests; 212 Python tests pass and
  ssp-runtime `make check` passes.
- Next executable gate: implement and deploy the kernel non-sensor TL receive
  route to ttyBCM/the shared owner, rebuild the compatible running-kernel
  candidate, verify CMA256 if retained in the candidate config, prepare a
  verified BOOT image and execute the supervised TWRP/recovery flash. No
  RPC-30 response, RF/CNTIN acceptance, satellite observation, fix, provider,
  Maps, Settings, suspend/resume or reboot qualification was obtained.

## Session XXX (2026-12-19 17:10 CET) — TWRP flash handoff (exact commands)

### Candidate and rollback (already on handset, verified)
- Candidate BOOT: `/root/gnss-op29/boot-to-flash.img`
  SHA256 `d3430cb7f84b1cb01cfb0cfa0f2de053d64210387782b22556d1f55191abce1f`
- Rollback BOOT (known-good #16 CMA256): `/root/gnss-op29/boot-restore.img`
  SHA256 `7d25e1ff6efae58a29f6b3249259225eaf1e11e304d1ae6fcc8693f45070ba96`
- Target partition: `sda14` / `/dev/block/by-name/boot` (PARTNAME=boot, 57671680 B).

### Owner physical action (required — only outstanding blocker)
1. With the handset powered on, hold **Volume Up + Bixby + Power** until TWRP
   (3.7.0_9-2) starts. This is the only verified recovery entry; there is no
   software BCB tool and the phone is not exposing ADB in normal Nuxel mode.
2. Once TWRP boots, the host `adb devices` must show `R58M75KDB2X` (beyond2lte).

### Flash commands (execute once TWRP ADB is reachable, from the macOS host)
```bash
adb push boot-to-flash.img /tmp/boot-to-flash.img
adb shell "sha256sum /tmp/boot-to-flash.img"   # must equal d3430cb7...
# verify by-name mapping is sda14 before writing:
adb shell "readlink -f /dev/block/by-name/boot"
adb shell "dd if=/tmp/boot-to-flash.img of=/dev/block/by-name/boot bs=1M conv=fsync && sync"
# readback + byte-compare:
adb shell "dd if=/dev/block/by-name/boot bs=1M | sha256sum"   # must equal d3430cb7...
adb shell "reboot"
```

### Post-boot acceptance (normal Nuxel must boot)
- SSH `root@10.11.12.99` reachable; `uname -r` expected
  `4.14.253-g73727632c863-dirty` (version unchanged, patch is source-only).
- `CONFIG_CMA_SIZE_MBYTES=256` / CmaTotal 360448 kB (confirm via /proc/config.
- `dmesg | grep -i "nuxel diag"` must include `peer_rx_packets=` line (proves
  patched kernel is running).
- GPU/display, camera, sensors/auto-rotation, networking/telephony all healthy.

### Failure branch
- If it fails to boot: Vol Up + Bixby + Power back to TWRP, then flash
  `/root/gnss-op29/boot-restore.img` to the same partition (identical commands,
  substituting the file and SHA `7d25e1ff...`). Capture pstore/dmesg evidence.

## Session XXXII (Operation XXXII) checkpoint

### Completed this operation (committed + pushed)
- Recovered the Pike/BCM47752 **multi-carrier** RF frequency plan
  (`PikeEswRpcGcmEncImp::esw_gcm_rpc_rf_set_frequency_plan_multi_carr` 0x4a0d74,
  GCM sub_id 0x12) — the production path the prior single-carrier (sub_id 1)
  work did not cover.  Complete wire format byte-exact recovered.
- Recovered the RF calibration constants (relocated-image execution):
  rf_init_type 44B, rf_rccal 11B (26 MHz ref clock + 0xD0640000), analog-radio
  APB entry, ref/CNTIN clock production values.
- Identified the RF init subtype gate (GlMeSrdAsicConfig +0x14) as firmware
  NV-RAM-gated (not settable by any software path in the binary).
- Implemented: `esw_rpc_stream` multi-carrier serializer + tests,
  `nuxel_rf_config.py` native constants + tests, `nuxel_gnss_init.py` init
  orchestration state machine + tests, catalog + transaction corrections.

### Next decisive gate (unchanged blocker, now precisely characterized)
The receiver-parameter DAC records (`records_to_dac`) and the multi-carrier RF
plan + sat-init records must be wrapped in the **MEIF 0x8002 envelope for the
receiver-parameter/ASIC-data message** (via `GlMeMeifCodec::EncodeData` 0x48637c
/ `GlMeSrdPacketManager` 0x495a74/0x4969c8), NOT the get_version envelope
already recovered.  Recovering this distinct envelope wrapping + the genuine
NV-RAM RF subtype ([cfg+0x14]) response through the shared owner is the precise
remaining prerequisite before the physical receiver can be initialized and a
genuine RPC-30/31 application payload can be captured.

All live GNSS, four-source privacy, application and reboot-persistence gates
remain unverified.  No fabricated acceptance is claimed.

## Operation XXXIII session-1 checkpoint (2026-12-19 21:25 CET)

### Resolved this session
- MEIF 0x8002 receiver-parameter envelope: 3-layer structure verified byte-exact
  (GlMeSrdPacketManager 0xe0 packet -> EncodeData 0x8002 -> WrapPacketAndSend
  0x93a5). Implemented nuxel_meif_8002.py + differential test_meif_8002_envelope.py
  (proves byte-exact equality with EncodeData machine code for DAC streams).
- NV-RAM RF subtype (Bri_RequestNvRamWord7 0x4878d8): recovered exact word-7
  records (13B/9B/9B Pike + 10B single) + 0x80 selector + serializer 0x48e330
  contract. Implemented nuxel_rf_subtype.py (fail-closed).
- Transport: GnssTransport.send_init_request (0x8002-wrapped DAC via RPC-30).
- Init orchestration: NVRAM_SUBTYPE lifecycle stage + envelope-wrapped emit.

### Precise next executable action (unchanged blocker, now narrowed)
1. Recover the ESW RPC bit-level packing semantics: GlMeSrdTransactionBuilderIfc
   bit-buffer vtable +24(0x495348 AppendData)/+56(0x285948 returns [obj+24])/
   +352(0x498d50 returns obj+0x48)/+32(0x495368 SendTransaction) — nested
   accessor -> buffer -> bit-writer object graph. Capture the Complete() flush
   output in acquisition_driver_harness (hook 0x495674) to obtain the exact
   transaction bitstream for the 271 DAC records, then reconcile with
   records_to_dac (byte-stream input) vs the bit-packed wire output.
2. Determine whether the 0x8002 inner payload is the raw ESW RPC Add() DAC
   stream or additionally wrapped in a 0x81xx receiver-parameter message id
   header (0x81xx ids queued by GlMeSrdReceiverParametersProgrammer 0x5d0094).
3. Determine the NV-RAM query's exact firmware RPC channel (Bri path uses
   transport vtable +40 via [this+136], distinct from RPC-30; gcm_get_nvram is
   ESW method 0x00/sub 0x0A only post-app).
4. Wire the recovered init sequence live through the shared owner, deploy, and
   capture the genuine RPC-30/31 application response.

No live handset mutation this session; kernel #17 unchanged.

## Operation XXXIII session-2 checkpoint (2026-12-20)

### Resolved this session (committed + pushed)
1. **Transaction wire format recovered** (resolves the long-standing §5
   "bit-buffer vtable semantics" gap in PWN-GNSS-TRANSACTION-SERIALIZER.md):
   builder vtable 0x79e530 full slot map, Complete→SendTransaction→PacketManager
   flush→forwarder(mgr+0x10)→[mgr+0x3b48]=cb_obj→cb_obj.vtable[+24] send chain,
   and AddMethodData's 16-bit-accumulator bit-packing (5-bit method / 11-bit
   length).  See PWN-GNSS-TRANSACTION-SERIALIZER.md §12.
2. **Corrected the native serializer**: `records_to_dac` (SetDacData u8-length
   DAC feed with leading flags byte) was wrongly wrapped into the 0x8002
   envelope.  Added `records_to_wire` + byte-exact `_method_header`; the 0x8002
   inner payload now carries the wire format, so the 904-byte common-params
   record (JD 4/15) is representable.  121 nuxel-gnss tests (was 114).
3. **NV-RAM transport channel resolved**: `[this+136].vtable[+40]` send
   (distinct from the MEIF codec→cb_obj[+24] path).  PWN-GNSS-TRANSACTION-
   SERIALIZER.md §13.
4. Reconciled the live handset (restored nuxel-ssp-bridge after the session-1
   reboot; firmware/sensors/cameras re-verified, zero failed units).

### Precise next executable action
- The acquisition-harness 271-record byte-exact capture faults in libc++ vector
  growth (not protocol) — confirmation only, non-blocking for the wire format.
- **Live gate unchanged**: wire the recovered init sequence (NV-RAM query via
  [this+136].vtable[+40] + SetAsicParams + records_to_wire 0x8002 + RF + sat +
  get_version) through the shared owner, and capture a genuine correlated
  RPC-30/31 application payload.  Transport ACKs alone do not qualify.

No live GNSS fix, satellite observation, provider/GeoClue, Settings/QS, Maps,
Weather, or reboot-persistence gate was obtained; none is claimed.


## Operation XXXVI (2026-12-20) — execution ledger

- Objective: finish Pike SAT 6/6 parameter builder, GCM 0x14 DR init,
  esw_wait4initasic ordering, execute verified init on physical BCM47752 and
  break RPC-31 silence.
- Verified facts: native SAT 6/6 builder emits 580B payload/583B wire; artifact
  pinned; GCM 0x14 serializer is `esw_gcm_rpc_rf_set_dr_init` (0x4a10c0) with
  `ProgramDRRegisters` caller; 127 GNSS + 162 combined location tests pass;
  deployed runner/transaction/SAT artifact. Live full init (7 params + RF 0x12
  + SAT 6/6) got reliable ACKs for every request (seq 1..11, known retry) on
  boot 10b94685; no RPC-31 payload (`gnss_rx_rpcs=0`); kernel peer RX counters
  12 packets/120 bytes, dropped 0; raw RX capture added.
- Current hypothesis: transport and RX demux are working; receiver app still
  refuses application output because the complete vendor lifecycle/parameter
  state (NV-RAM subtype, exact SAT aid/control arrays, DR init, ordering) is
  not yet reproduced. `esw_wait4initasic` (0x48bb84) dispatch has 12 states;
  `ProgramDRRegisters` (0x48ca7c) and `ProgramRfFrequencyPlanPike` (0x48d33c)
  are required downstream of firmware-version/NV events.
- Last experiment: `--init-send --with-rf --with-sat --seq 41` on handset.
  Result: 9/9 transport ACKs, 0 application responses; bridge raw RX has only
  zero-payload ACKs.
- Next executable: recover an actual RPC-31 response-producing query and exact
  GCM 0x14 DR table/profile from real RF init state; validate production SAT
  aid/control values; then integrate acquisition start/stop. Do not claim A04.

## Operation LII (2026-12-23) — SETUP reached; first unresolved = SETUP->IDLE

- Recovered MEIF state machine (`GlMe_PeIfImpl` in the matched BBD patch
  ram_image): outer tbh 0x81c41a dispatched on requested state; secondary
  tbb 0x81c464 on CURRENT state inside the IDLE handler; SETUP request
  always -> ERROR 0x1001; OFF/SLEEP/TEST/SHUTDOWN require current IDLE;
  ON needs IDLE or POWER_SAVE; POWER_SAVE needs ON; PASSTHROUGH(10) has a
  dedicated path outside the tbh.  ACK (msg 0) is emitted BEFORE dispatch
  for every control message, so ACK is receipt-only, not acceptance.
- Physical: RPC-28 Start(1) reaches SETUP; same-state SETUP echoes a
  provisional STATE_REPORT; CONTROL IDLE(4) from SETUP returns ERROR 0x8000
  whose raw body is the ASCII text "GPS BB not responding -- ERR\n"
  (GlMe_PeIfImpl::CommunicationBreakdown, ram_image 0x8146e0).  The GPS
  baseband/ESW is not responding during that transition.
- Sending the vendor 148 B `bri_startup_asic` stream raw as RPC-30 + u16
  prefix silences the MEIF control app (E-opli-9) — the gpsd<->lhd pipe
  means lhd chooses the wire RPC id for those BRI records; this framing is
  not yet right.
- Fixed in the native code: 0x1001 operands are two u32 words; the shared-
  owner client skips the provisional STATE_REPORT interim document and waits
  for the terminal reply.
