# Operation LII — Onyx | SETUP to autonomous native GNSS

Execute immediately in ~/x/nuxel-pwn-gnss-final on cs/pwn-gnss-final, PR #127.
Target the owner's Galaxy S10+ SM-G975F beyond2lte, Exynos 9820, BCM47752.
Finish the working native stack through physical reboot acceptance. Zero Android userspace dependencies.
This is the active mission. Treat older prompts and logs as evidence only.

## 00 — Resume from the last physical result

Verify branch, status, HEAD, origin and pending local work. Preserve owner changes including pwn-gps.md and untracked experiments. Inspect the delta since 6997e194 and any newer evidence before running anything twice. Verify deployed hashes, actual boot ID, kernel, CMA, firmware, service and lease ownership. Keep one shared bridge. Recheck generation after firmware initialization settles. LI showed serial 2 at flash completion and 3 at E3 end. Match live tl_session_generation() and bridge generation before and after each trial. Abort on changes. Never bypass authorization.

Run from repository root:

    python3 tools/gnss/oplii_preflight.py
    python3 -m unittest discover -s services/nuxel-gnss/tests -p test_nuxel_meif_8002.py

If matched .tmp-xlv-re/ram_image.bin exists, also run the checker with --image .tmp-xlv-re/ram_image.bin. Verify artifact identity locally. Investigate discrepancies before trusting absolute addresses. Keep binaries private.

E-opli-3 on physical hardware, +seconds from start, archived in the owner's pwn-gps-run(20261223-202748).log and handset evidence/opli. The following summary is sufficient if that file is absent.

- 5.2 RPC-28 Start(1) timed out, no correlated reply despite ok=true.
- 5.7 ctrl_off target 2 got 0x1001 decoded 1→0. Audit raw error field widths and ordering. Never infer OFF=0 from this discrepancy.
- 11.5–28.9 raw and stuffed GetOutOfLegacy OFF and HW version timed out.
- 29.3 ctrl_setup STATE_REPORT current=1 SETUP, requested=1 SETUP, rx=0x0102, tx=2, ok=false. Real non-RESET observation. No same-generation proof of what induced SETUP. A same-state request may only echo state.
- 35.1 and 41.0 GetOutOfLegacy SETUP attempts timed out. Silence alone cannot settle transport choice.
- 41.4 version_8002 NACK 0x0300 reason 0 detail 3 rx=0x0103 tx=3. No init acceptance, RF, measurements or fix.
- E1 IDLE used stale serial after NACK. It cannot settle whether SETUP permits IDLE.

## 01 — OWNER AUTHORIZATION AND HARDWARE SAFETY

The owner authorizes all necessary scoped engineering actions:

- Source inspection and modification.
- Reverse engineering of matched owner-local vendor binaries and firmware.
- Offline emulation and reference harnesses.
- Native protocol implementation.
- Compilation and deployment.
- SSH and ADB operations.
- Physical handset experiments.
- Controlled MCU recovery.
- Verified firmware loading.
- Service installation and restart.
- Kernel changes where causally required.
- Verified boot-image flashing.
- Controlled normal or recovery reboot.
- Application installation and graphical testing.
- Settings and Quick Settings changes.
- GeoClue and Flatpak integration.
- Permission enforcement.
- Regression testing.
- Production packaging.
- Scoped Git commits and pushes.

Coordinate disruptive hardware operations with parallel camera, fingerprint and sensor agents.

Preserve CMA 256 MB and all newer validated hardware improvements.

Prefer live deployment. Avoid unnecessary kernel rebuilds and handset reboots.

Use the Mac for suitable builds and analysis. Use the handset or available Linux build environment for Linux-specific components when necessary.

Maintain verified rollback images and recovery readiness.

Never interrupt active flashing.

Never perform speculative persistent firmware, EFS, calibration or NVRAM mutations.

Do not bypass security boundaries.

Vendor binaries are offline analysis references only.

Never fabricate hardware evidence.

---

## 02 — Resolve the first unverified transition

Inspect .tmp-opli/e3_getoutoflegacy.py, .tmp-xlv-re/ctrl_handler.asm, services/nuxel-orientation/nuxel_ssp_bridge.py and services/nuxel-gnss/src/{nuxel_gnss_transport,nuxel_meif_8002}.py. Use focused reads.

1. Correct LI's final disassembly calculation. Thumb TBB at 0x81c464 uses 0x81c468 + 2 * unsigned byte indexed by current-1 after the range check. Bytes 04 0b 12 98 74 6d 4e give 81c470, 81c47e, 81c48c, 81c598, 81c550, 81c542, 81c504. The 0x98 entry was mistakenly sign extended. Check earlier same-state shortcuts and outer requested-state dispatch before interpreting any target. Confirm enum against matched firmware.
2. Trace the SETUP case 0x81c470 through 0x81c49a and indirect call +0x8c at 0x81c4b2. Inspect output byte sp+4 and halfword sp+6. Zero byte reaches +0x118 with r1=0x8006. Both paths appear to converge on +0xe8 at 0x81c4d4. Resolve callees and callbacks, actual state writes and prerequisites. Do not send 0x8006 on this basis. Verify whether IDLE is required or another state or resource is necessary.
3. Before probing, audit the producer AND client of provisional STATE_REPORT. The bridge publishes provisional results while holding a pending slot. Check if the reader returns early or overwrites the next token. Test report then ACK, report then NACK, report alone until deadline, delayed prior token, unrelated async report, mismatched generation and two clients. Separate valid observations, terminal outcomes and successful initialization. Confirm E3 deployed code against HEAD. Fix demonstrated races and add regression tests.
4. Preserve empty payloads for RPC 0/1/58, required RPC-30 u16 length and vendor reason-0 NACK sync from reply buffer byte 5. Track MEIF TX, RX high/low bytes, inner PacketManager and BBD separately. Verify actual outgoing bytes against client intent. Reject invalid control values before truncation. No blind serial sweeps, hardcoded test serials or arbitrary message probes.
5. Establish a clean generation and verify fresh sensors. Capture passive initial reports if available. Use vendor-supported Start(1), then minimum justified observation of SETUP. Omit E3 OFF and legacy probes unless required by evidence. If confirmed, test CONTROL IDLE(4) with the bridge's live counter and correct prerequisites. Record complete timestamped TX/RX, token, asynchronous events, all counters, state and firmware generation. Wait for transaction closure before the next request. Verify current state independently of requested state. Reproduce the shortest successful path with an independent clean start. Do not force RESET just to obtain a before sample.
6. On NACK resolve the first serial divergence. On illegal transition inspect true state and prerequisites. On silence compare actual bridge transmission, pending window, firmware events and vendor path. On 0x8006 decode status and identify the failed resource. On RPC-24, RX-zero storm, sensor loss or reset stop traffic, preserve evidence and restore shared service health. No identical failed loops.
7. Trace matched DTK9 gpsd/lhd ESW, BRI, resource grants, measurement-engine load and pass-through activation as needed. Recover the actual required state and envelope for parameter programming. If 0x8002 is unsupported in a proven operational state, follow the hardware-specific vendor route and document the evidence for any replacement. Do not require an irrelevant transaction for success.

Gate A requires reproducible startup to a physically confirmed operational state with the causal sequence documented. Continue immediately through every following gate. The downstream instructions refer to the verified required application path wherever 0x8002 is mentioned.

## 03 — COMPLETE GENUINE MEIF APPLICATION ACCEPTANCE

Once the receiver enters the appropriate operational state, repeat the smallest valid 0x8002 application transaction.

Verify:

- Correct message direction.
- Correct envelope.
- Correct MEIF counter domain.
- Correct inner PacketManager sequence.
- Correct message type.
- Correct transaction state.
- Genuine correlated application acceptance.

If `0x1007` persists outside RESET, investigate message availability, sub-block dispatch, receiver configuration and startup prerequisites independently.

Do not assume leaving RESET automatically resolves every application-layer defect.

Preserve the vendor-derived NACK synchronization correction.

Do not reintroduce the old detail-based serial rewind.

Distinguish:

- BBD transport ACK.
- Reliable queue acceptance.
- MEIF serial acceptance.
- MEIF application acceptance.
- Receiver transaction completion.

### Mandatory Gate B

Obtain genuine successful application acceptance for the required receiver initialization transaction.

No unsupported-message response.
No serial NACK.
No silent timeout interpreted as success.

**MEIF APPLICATION BAM.**

---

## 04 — FINISH FULL RECEIVER INITIALIZATION

Recover and implement the complete required startup lifecycle:

- ESW readiness.
- Navigation RPC-28 Start(1).
- Correct MEIF state-control sequence.
- BRI startup.
- ASIC identification.
- Required read-only NVRAM retrieval.
- RF subtype selection.
- Receiver object initialization.
- Receiver parameter programming.
- Transaction Complete and flush behavior.
- Receiver readiness.
- Acquisition readiness.

Resolve the outstanding NVRAM illegal-length response if it is a mandatory prerequisite.

Recover the actual read-only request format.

Never modify persistent NVRAM merely to force initialization.

Verify the existing 1072-byte receiver-parameter transaction and approximately 1094-byte MEIF envelope against the reference implementation.

Preserve validated fragmentation where appropriate.

Audit:

- Required parameter records.
- Ordering.
- Hardware-specific values.
- Checksums.
- Escaping.
- Inner and outer sequence domains.
- Fragment boundaries.
- Completion events.
- Application responses.

Deploy the corrected native production implementation.

Execute the complete physical startup sequence.

### Mandatory Gate C

Genuine receiver initialization completes and the receiver enters a physically demonstrated acquisition-ready state.

**RECEIVER INITIALIZATION BAM.**

---

## 05 — WAKE THE BLOODY SATELLITES

Immediately implement and execute genuine acquisition.

Recover the exact matched vendor acquisition contract using:

- `GlMeSrdAcqMgr`
- `GlReqSm`
- Receiver acquisition state machines.
- Measurement subscription handlers.
- Navigation data handlers.
- Ephemeris handlers.
- Existing MEIF message catalog.
- Existing native acquisition lifecycle.

Complete:

- RF initialization.
- Acquisition start.
- Receiver time initialization.
- Satellite search.
- Satellite tracking.
- Measurement subscriptions.
- Navigation message reception.
- Ephemeris reception.
- Acquisition stop.
- Cancellation.
- Reacquisition.
- Error recovery.
- Firmware-generation invalidation.

Capture genuine physical receiver-originated:

- Satellite identifiers.
- Constellations.
- C/N0.
- Tracking state.
- Receiver time.
- Measurement epochs.
- Navigation data.
- Ephemeris.
- Usable measurements.

Attempt indoor acquisition first.

Do not request outdoor testing before the receiver has genuinely completed initialization and entered acquisition.

If indoor RF reception is insufficient, implement a persistent outdoor acquisition recorder that:

- Runs on the handset.
- Survives temporary SSH disconnection.
- Captures complete relevant receiver events.
- Records acquisition state and elapsed time.
- Records satellite visibility and C/N0.
- Records fix validity and measurement availability.
- Uses bounded resource consumption.
- Stops cleanly.
- Preserves shared MCU functionality.
- Allows retrieval after reconnection.

Provide the owner with one concise outdoor-test procedure only when physical relocation is genuinely required.

While waiting for unavoidable owner interaction, complete all independent downstream work.

### Mandatory Gate D

Genuine physical satellite observations from the BCM47752.

No replayed observations.
No network-derived coordinates.
No fabricated satellite counts.
No fixture data presented as live.

**SATELLITE FIRST-LIGHT BAM.**

---

## 06 — FIRST AUTONOMOUS NATIVE GPS FIX

Integrate the genuine receiver measurements with the existing native positioning engine.

Reuse the offline RTKLIB-validated SPP implementation.

Do not replace a validated solver merely because live measurements are not yet correctly decoded.

Complete:

- Measurement normalization.
- Receiver-time interpretation.
- Absolute pseudorange decoding.
- Clock bias and drift handling.
- Ephemeris integration.
- Satellite position calculation.
- Satellite clock corrections.
- Measurement quality filtering.
- Position validity.
- Accuracy estimation.
- Continuous position updates.

Investigate the already recovered MEIF compact measurement and position paths:

- `0x8001` compact measurement listener.
- `GlPosEng::SetBlobData`.
- `GlPeBatchMgr::ProcessBlobData`.
- `DecodeGnssBlob`.
- `DecodePositionBlob`.
- Existing native MEIF decoder.

Recover remaining epoch and measurement semantics from genuine vectors.

Do not interpret compact residuals as absolute pseudoranges without evidence.

Do not interpret MicroNav blobs as general autonomous positioning without verifying their semantics.

A genuine receiver-computed satellite fix may also be used if its provenance and validity are conclusively established. Do not misrepresent receiver-side computation as host-side SPP.

Prove standalone positioning with network positioning and GNSS assistance disabled.

Preserve ordinary networking and recovery connectivity.

Capture:

- Genuine latitude and longitude.
- Altitude where supported.
- Timestamp.
- Fix age.
- Horizontal accuracy.
- Vertical accuracy where supported.
- Satellites used.
- Positioning source.
- Continuous updates.
- Cold and warm acquisition.
- Physical movement.
- Signal loss.
- Reacquisition.

Keep precise physical coordinates in owner-local evidence rather than public Git commits.

### Mandatory Gate E

A fresh, genuine, autonomous satellite-derived position on the physical handset.

**THE PENGUIN HAS REACHED SPACE.**

---

## 07 — QUALIFY TRANSPORT UNDER ACTUAL ACQUISITION LOAD

Perform representative physical qualification after receiver initialization succeeds.

Require:

- At least five minutes of continuous representative traffic.
- At least ten consecutive successful correlated application exchanges.
- Actual initialization traffic.
- Actual acquisition traffic.
- Actual measurement delivery.
- One firmware generation throughout.
- Zero unexpected RPC-24 assertions.
- Zero unexpected MCU resets.
- Zero SSI RX-zero storms.
- One authoritative shared transport owner.
- Fresh accelerometer and gyroscope data.

Preserve adaptive idle polling and low CPU consumption.

The previous 120/120 small-RPC qualification remains valid for its original scope but does not satisfy this gate.

If real acquisition exposes another transport defect, isolate and correct it immediately.

Do not allow GNSS to break auto-rotation or other shared MCU functionality.

---

## 08 — FINISH THE PRODUCTION LOCATION PIPELINE

Connect the genuine receiver output to:

- Native Nuxel GNSS service.
- Native Nuxel location provider.
- GeoClue.
- Nuxel permission service.
- Nuxel geolocation bridge.
- Native application APIs.
- Flatpak location integration.

Implement and validate:

- Trusted source provenance.
- Accuracy.
- Timestamp.
- Freshness.
- Satellite counts where supported.
- Searching state.
- No-fix state.
- Unavailable state.
- Error state.
- Concurrent acquisition leases.
- Cancellation.
- Stale-result rejection.
- Immediate permission revocation.
- Firmware-generation invalidation.

Multiple authorized clients must share one acquisition.

Closing the final client must release the acquisition lease and permit the receiver to stop.

Recover from provider restart, receiver reset and temporary signal loss.

No competing transport owners.

No production dependency on temporary diagnostic files.

No stale coordinates presented as fresh.

No network position presented as satellite-derived.

---

## 09 — FINISH GRAPHENEOS-INSPIRED LOCATION PRIVACY

Complete the actual graphical Settings interface and authoritative backend.

Reuse existing validated policy infrastructure.

### Global master switch

One authoritative switch controlling all system-managed location acquisition and delivery.

Master OFF overrides every subordinate setting.

### Independent GNSS positioning

Provide an independent GNSS/GPS switch.

Support genuine standalone satellite positioning without internet-based positioning or assistance.

### Independent network positioning

Provide independent network-location controls.

Expose Wi-Fi, mobile-network and IP-based positioning separately where genuinely supported.

Support:

- GNSS-only.
- Network-only.
- Combined positioning.
- Both sources disabled.

Never silently enable network positioning.

### Assisted GNSS

Implement independent controls for genuinely supported assistance mechanisms:

- SUPL.
- Predicted satellite orbit data.
- Assistance data downloads.
- Receiver time assistance.
- Assistance provider selection.
- User-selected or privacy-preserving endpoints where supported.

Document actual provider involvement and transmitted data.

No undocumented fallback servers.

No cosmetic controls for unsupported mechanisms.

### Per-application permissions

Integrate native and Flatpak clients with the existing Nuxel permission architecture.

Provide supported controls for:

- Allow.
- Deny.
- Ask.
- Immediate revocation.
- Foreground-only access.
- Background access.
- Approximate versus precise location.

Implement optional permission mechanisms only where secure enforcement is genuinely supported.

### Master-OFF enforcement

Turning master location OFF must:

- Stop active GNSS acquisition.
- Stop system-managed network positioning.
- Cancel assistance transactions.
- Revoke active location leases.
- Invalidate provider caches.
- Invalidate in-flight results.
- Prevent further location delivery.
- Prevent applications from silently re-enabling location.

Preserve:

- Ordinary internet access.
- Wi-Fi and cellular connectivity.
- Calls and SMS.
- Accelerometer and gyroscope.
- Auto-rotation.
- Shared MCU operation.
- Manual map browsing.
- Manual Weather city selection.

Do not power down the shared MCU merely to disable GNSS.

Persist policy atomically.

Fail closed on invalid policy.

Restore previously selected subordinate preferences when master location is re-enabled.

Distinguish system-managed location enforcement from independent location inference by websites or remote services.

Do not claim that revocation can erase information already legitimately delivered to an application.

---

## 10 — FINISH QUICK SETTINGS

Deploy and physically validate the actual graphical location tile.

Require:

- Visible location icon.
- Authoritative ON/OFF state.
- Tap toggles master location.
- OFF disables all system-managed location sources.
- ON restores subordinate preferences.
- Settings and Quick Settings remain synchronized.
- Long-press opens Location Settings.
- Long-press does not accidentally toggle location.
- Correct suspend/resume behavior.
- Reboot persistence.

A cosmetic toggle is not acceptance.

Verify actual backend enforcement while using the graphical interface.

---

## 11 — FINISH ALL THREE APPLICATIONS

### Nuxel Maps

Deploy and open the actual application.

Activate its actual Locate button.

Verify:

- Genuine satellite-derived position.
- Correct marker.
- Accuracy circle.
- Source indication.
- Freshness.
- Continuous updates.
- Recenter behavior.
- Physical movement.
- Searching and no-fix states.
- Permission denied state.
- Master OFF behavior.
- Permission revocation.
- Recovery after re-enabling location.
- Offline cached map rendering.

Map tile networking must remain independent of internet-based positioning.

### GNOME Maps

Install genuine GNOME Maps, preferably `org.gnome.Maps` through supported aarch64 Flatpak infrastructure.

Otherwise use a supported native package.

Only substitute another genuine independent GeoClue-compatible Maps application if GNOME Maps cannot reasonably be supported.

Verify:

- Working launcher entry.
- Normal graphical startup.
- Standard location authorization.
- Same genuine physical GNSS position as Nuxel Maps.
- Concurrent operation.
- Shared acquisition.
- Master OFF enforcement.
- Source restrictions.
- Permission revocation.
- Provider restart recovery.
- Reboot persistence.

No application-specific fake location path.

### Nuxel Weather

Deploy and open the actual application.

Verify:

- Current-location weather using an authorized fresh GNSS fix.
- Correct coordinate propagation.
- Correct forecast retrieval.
- Source and freshness handling.
- No stale coordinate reuse.
- Master OFF enforcement.
- Permission revocation.
- Acquisition lease release.
- Manual city selection.
- Recovery after location is re-enabled.
- Reboot persistence.

Forecast networking is distinct from network-based positioning.

No application may silently enable master location.

---

## 12 — FULL PHYSICAL PRIVACY ACCEPTANCE MATRIX

Execute and record:

1. Master OFF.
2. Master ON with GNSS only.
3. Master ON with network positioning only.
4. Master ON with both sources enabled.
5. Master ON with both sources disabled.
6. Assisted GNSS disabled.
7. Assisted GNSS enabled where supported.
8. Per-app permission denied.
9. Per-app permission granted.
10. Permission revoked during acquisition.
11. Master OFF during acquisition.
12. Multiple simultaneous applications.
13. Closing the final acquisition client.
14. Native application access.
15. Flatpak application access.
16. Provider restart.
17. Receiver reset.
18. Suspend and resume.
19. Actual reboot.

Inspect actual backend state and network activity.

Distinguish:

- Positioning requests.
- Assistance requests.
- Map tile requests.
- Weather forecast requests.
- Ordinary unrelated network traffic.

Verify forbidden system-managed positioning and assistance traffic does not occur.

Verify stale caches and in-flight results cannot bypass revocation.

Preserve ordinary internet access.

No security or permission bypasses.

---

## 13 — PRODUCTION PERSISTENCE AND ACTUAL REBOOT

Ensure all required components are installed persistently.

Verify:

- Production service units.
- Boot ordering.
- Service dependencies.
- Permissions.
- Required configuration.
- Firmware availability.
- Shared MCU ownership.
- Location policy persistence.
- Application installation.
- Launcher entries.
- Quick Settings integration.
- Settings integration.
- Provider availability.

Coordinate an actual controlled reboot with parallel hardware agents.

After reboot verify:

- Correct kernel and CMA configuration.
- Healthy MCU firmware loading.
- Working shared sensors.
- Persisted location preferences.
- Genuine receiver initialization.
- Genuine GNSS acquisition.
- Genuine autonomous fix.
- Nuxel Maps.
- GNOME Maps.
- Nuxel Weather.
- Privacy enforcement.
- Quick Settings.
- No failed GNSS-related units.
- No manual diagnostic intervention required.

A service restart is not reboot acceptance.

---

## 14 — PERFORMANCE AND HARDWARE REGRESSION

Measure actual:

- Cold time to first fix.
- Warm time to first fix.
- Reacquisition time.
- Horizontal accuracy.
- Fix update frequency.
- Acquisition CPU usage.
- Idle CPU usage.
- Memory usage.
- Shared transport health.

Engineering targets under suitable reception conditions:

- Cold fix within 300 seconds.
- Warm fix within 60 seconds.
- Horizontal accuracy within 50 metres or better.

These are targets, not permission to fabricate acceptance results.

Optimize evidence-supported bottlenecks.

Preserve adaptive polling.

Check for regressions in:

- Accelerometer.
- Gyroscope.
- Auto-rotation.
- Camera.
- Fingerprint.
- NFC.
- Telephony.
- Audio.
- Wi-Fi.
- Cellular networking.
- Bluetooth.
- Suspend and resume.

Coordinate with respective hardware agents.

Do not overwrite their work or claim unrelated hardware features have passed without evidence.

---

## 15 — PRODUCTION PACKAGING AND GIT

Ensure every required production component is included in:

- Rootfs build.
- Live deployment tooling.
- Rootfs verification.
- Service installation.
- Configuration installation.
- Application assets.
- Permission policy.
- Regression suites.

Remove dependencies on temporary diagnostic paths.

Keep diagnostic tooling separate from production execution.

Update:

- Current-state document.
- Implementation plan.
- Acceptance matrix.
- Evidence ledger.
- Relevant hardware documentation.

Run all relevant regression suites.

Preserve the 353 previously passing GNSS and orientation tests and the existing location/Maps regression coverage.

Add focused regressions for every newly recovered protocol contract.

Commit scoped changes with meaningful messages.

Push to `cs/pwn-gnss-final`.

Verify local and remote HEAD agreement.

Do not merge unrelated branches.

Do not publish proprietary vendor binaries, credentials or precise owner location evidence.

A successful Git push is not mission completion.

---

## 16 — ONYX CONTEXT AND EXECUTION DISCIPLINE

You are operating locally with a large but finite context budget.

Use it for engineering, not repetitive narration.

Maintain a concise incremental evidence ledger containing:

- Current HEAD.
- Current firmware generation.
- Last verified successful transition.
- First unresolved transition.
- Last experiment.
- Actual result.
- Falsified hypotheses.
- Next justified experiment.
- Production deployment hashes.
- Mandatory gate status.

Use targeted file reads and searches.

Do not repeatedly load the entire historical run log.

Do not repeatedly rediscover established contracts.

Do not dump thousands of irrelevant disassembly instructions into context.

Do not produce long speculative monologues without executing a corresponding evidence-producing action.

Use the following continuous execution loop:

**OBSERVE → ISOLATE → RECOVER CONTRACT → IMPLEMENT → TEST → DEPLOY → PHYSICALLY VERIFY → NEXT BLOCKER.**

When an approach fails, change the approach based on evidence.

If static reverse engineering stalls, use an isolated reference harness.

If a reference harness stalls, recover the missing constructor, callback or state prerequisite.

If a physical transaction fails, compare its first divergence against the reference contract.

If an application fails, trace the real provider pipeline.

If a regression fails, correct the causal defect and rerun it.

If a deployment fails, restore safely and correct the deployment mechanism.

Never use passing unit tests as a substitute for missing physical acceptance.

Never weaken acceptance tests merely to obtain a green result.

Do not finish with a list of things the next agent should do while those actions remain executable by you.

---

## 17 — ABSOLUTE CONTINUOUS EXECUTION CONTRACT

This mission is not complete when:

- A hypothesis is discovered.
- A state enum is decoded.
- A control message is recovered.
- A patch is written.
- A test suite passes.
- A patch is deployed.
- A transport ACK arrives.
- A serial gate passes.
- RESET is exited.
- MEIF application acceptance occurs.
- Receiver initialization succeeds.
- Satellite first light occurs.
- A fix occurs without application integration.
- Applications work without privacy enforcement.
- Privacy enforcement works without persistence.
- A commit is pushed.
- An intermediate checkpoint is documented.

Every achievement must immediately lead to the next unresolved mandatory acceptance gate.

Do not ask whether to continue.

Do not voluntarily stop with an actionable blocker remaining.

Do not use the size of the task as a reason to stop prematurely.

If a genuine external execution limit, unavailable hardware, unsafe recovery condition, insufficient physical reception or unavoidable owner interaction prevents progress:

- Preserve verified work.
- Record the exact external blocker.
- Complete all independent remaining tasks.
- State precisely what owner action is required.
- Never claim the blocked gate passed.

Do not manufacture completion.

---

## 18 — FINAL DEFINITION OF DONE

Every applicable mandatory gate must genuinely pass:

- [ ] Correct native BBD transport.
- [ ] Stable shared MCU ownership.
- [ ] Correct bare-RPC payload contract.
- [ ] Correct vendor-derived NACK synchronization.
- [ ] Reproducible physical startup through SETUP to the required operational state.
- [ ] Correct MEIF state-machine lifecycle.
- [ ] Genuine MEIF application acceptance.
- [ ] Full physical receiver initialization.
- [ ] Acquisition readiness.
- [ ] Genuine satellite first light.
- [ ] Genuine satellite measurements.
- [ ] Autonomous native satellite-derived fix.
- [ ] Standalone offline GNSS positioning.
- [ ] Continuous position updates.
- [ ] Representative acquisition-load transport qualification.
- [ ] Zero unexpected RPC-24 assertions during qualification.
- [ ] Zero unexpected MCU resets or RX-zero storms.
- [ ] Native location provider.
- [ ] GeoClue integration.
- [ ] Flatpak location integration.
- [ ] Working Nuxel Maps.
- [ ] Working GNOME Maps or justified independent alternative.
- [ ] Working Nuxel Weather.
- [ ] Global location master switch.
- [ ] Independent GNSS and network positioning controls.
- [ ] Supported assistance configuration.
- [ ] Supported per-app permission controls.
- [ ] Immediate permission revocation.
- [ ] Complete master-OFF enforcement.
- [ ] Quick Settings integration.
- [ ] Graphical Settings integration.
- [ ] Shared acquisition leases.
- [ ] Stale-fix rejection.
- [ ] Physical privacy acceptance matrix.
- [ ] Suspend/resume acceptance.
- [ ] Actual reboot persistence.
- [ ] Production packaging.
- [ ] Relevant regression suites passed.
- [ ] Existing hardware functionality preserved.
- [ ] Final scoped commits pushed.
- [ ] Zero Android userspace dependencies.

Explicitly document unsupported optional mechanisms.

Only when all applicable mandatory acceptance gates genuinely pass may you declare:

`NUXEL_NATIVE_GNSS_FULLY_FUNCTIONAL`

Provide actual physical evidence supporting that declaration.

---

Begin now. Preserve concise evidence per gate, redact coordinates and report remaining physical blockers honestly. VIVA LA BAMELLITE.
