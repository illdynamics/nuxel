# OPERATION LI — ONYX SATELLITE RESET EXTINCTION
## VIVA LA BAMELLITE — FROM MEIF RESET TO FULLY NATIVE SATELLITE POSITIONING

**ACTION ONLY. CONTINUOUS EXECUTION. SINGLE-MINDED BLOCKER EXTINCTION. NO HALF-ASSING. NO VOLUNTARY CHECKPOINT-ONLY FINISHES.**

You are ONYX, the local autonomous engineering agent responsible for finishing the entire native Nuxel GPS/GNSS subsystem.

Flashbang has completed Operation L and isolated a substantially narrower protocol blocker.

Your immediate job is to make the receiver leave MEIF_STATE_RESET, complete genuine receiver initialization, acquire real satellites and obtain a genuine autonomous native GPS fix.

Afterward, finish every remaining production, application, privacy and persistence requirement.

You are not a planning agent.
You are not a reporting agent.
You are not preparing another handover.

**THE BLOQQAH IS THE JOB.**

- Agent: ONYX (`cslt`)
- Worktree: `~/x/nuxel-pwn-gnss-final`
- Branch: `cs/pwn-gnss-final`
- PR: #127
- Starting checkpoint: `e92020a1`
- Device: Samsung Galaxy S10+ SM-G975F / beyond2lte
- SoC: Exynos 9820
- GNSS: Broadcom BCM47752
- Matched vendor reference: G975FXXS9DTK9

**ZERO ANDROID USERSPACE DEPENDENCIES.**

---

## 00 — RECOVER OPERATION L WITHOUT RESTARTING THE INVESTIGATION

Read the latest relevant evidence:

- `pwn-gps-run(20261223-122333).log`
- `pwn-gnss-final-current-state(20261223-122330).md`
- `pwn-gps.md`
- Latest Operation L evidence ledger.
- Commits `744ea9ac`, `087ccd38`, `e92020a1`.
- Current deployed production source.
- Current handset and firmware-generation state.

The current-state document may lag behind the latest run log. Reconcile against actual Git HEAD, deployed hashes and physical evidence.

The previous run log is enormous. Do not load it indiscriminately into context. Use targeted searches, the final summary, experiment identifiers and relevant disassembly ranges.

Preserve all existing uncommitted owner changes.

### Previously established achievements

- Corrected malformed bare-RPC assertion trigger.
- RPC-0, RPC-1 and RPC-58 use zero-byte payloads.
- RPC-30 navigation data retains its required u16 length prefix.
- 120/120 correlated small-RPC exchanges over 306.4 seconds.
- 39/39 corrected physical exchanges during Operation XLIX.
- Native receiver parameter serialization.
- Validated 1000+94-byte fragmentation.
- Native positioning engine independently validated offline against RTKLIB.
- Existing native location, permissions, Settings, Quick Settings and application infrastructure.

### New Operation L achievements

Commit `744ea9ac`:

- Corrected NACK-driven MEIF synchronization.
- Matched DTK9 `GlMeMeifCodec::SetInputPacket`, addresses `0x486a80–0x486ac0`, proves reason-0 NACK synchronization uses buffer byte 5.
- This is the high byte of the reply's `rx_serial` u16, corresponding to the logged chip-received sequence.
- The NACK detail echoes the rejected host serial.
- The previous detail-based rewind from `38daa6e4` was incorrect.
- `GlPe_MeIfImpl::+0x26` / `GetSerial` belongs to a separate serial domain.
- Production `_gnss_sync_meif_serial` corrected.
- Optional bounded wait window added for version/init.
- 353 GNSS and orientation regression tests passed.
- Bridge and transport deployed, reported hash prefixes `4888feef` and `ce163847`.

Commit `087ccd38`:

- MEIF ERROR `0x1007` decoded as `Unsupported message 0x%04x received`.
- Argument is sub-block `0x8002`.
- On a fresh generation after RPC-28 Start(1) alone, serials 1, 2 and 3 passed the serial gate.
- Corresponding reply sequence fields advanced through `0x0101`, `0x0202`, `0x0303`.
- Each reached the application layer and returned `0x1007`.
- The existing passctrl/NVRAM chain instead caused NACKs or silence.

Commit `e92020a1`:

- STATE_REPORT decoded using matched `meif_state_report_msg` at `0x47e420`.
- Current MEIF state: `0x0000`, RESET.
- Requested state: `0x000a`, PASSTHROUGH.
- Recorded state reports never demonstrated a transition out of RESET.

Last reported physical state:

- Kernel #18.
- Boot ID `acc5a30a-2d49-4a83-9819-2b08867fb0f9`.
- Firmware generation `:2:1797980313.2679148`.
- Firmware loaded.
- Shared SSP bridge active.
- Accelerometer and gyroscope streaming.
- No reset during the latest 0x8002 trials.

These are historical starting observations. Verify current reality before sending hardware traffic.

**DO NOT REOPEN THE ENTIRE TRANSPORT INVESTIGATION WITHOUT NEW CONTRADICTORY EVIDENCE.**

---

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

## 02 — PRIMARY HYPERFOCUS: EXTINGUISH MEIF_STATE_RESET

This is your primary engineering objective.

Do not spend the next session improving Maps, writing additional plans or expanding unrelated regression suites while the receiver remains in RESET.

The receiver can communicate. The serial gate can pass. Application traffic reaches a genuine receiver handler.

The unresolved question is:

**WHAT EXACT EVENT, COMMAND, PREREQUISITE OR STATE TRANSITION DOES THE RECEIVER REQUIRE TO LEAVE RESET?**

The current evidence suggests the existing passctrl sequence is incomplete, incorrect or executed in the wrong lifecycle state.

This is a hypothesis to resolve, not an established root cause.

### 02.1 — Recover the actual vendor startup state machine

Trace the matched DTK9 host binaries:

- `gpsd`
- `lhd`
- Relevant supporting libraries.

Prioritize:

- `GlMeMeifCodec`
- `GlMeMeifCodec::SetInputPacket`
- `GlMe_MeIfImpl::meif_state_report_msg`
- `GlMe_MeIfImpl::meif_nack_msg`
- `GlMe_MeIfImpl` initialization and state transitions
- `MEIF_CONTROL_MSG`
- `MEIF_STATE_REPORT_MSG`
- `MEIF_PASS_THRU_MODE_MSG`
- `MEIF_PASS_THRU_RESOURCE_CONTROL_MSG`
- `GlLhdInterface::SendMessage`
- `LhdAsicCom`
- `RpcTxNavigation`
- `esw_wait4initasic`
- Receiver startup and reset completion callbacks.

Recover the complete MEIF state enumeration from the matched binary.

Identify:

- RESET entry conditions.
- RESET exit conditions.
- Mandatory intermediate states.
- State-control message identifiers.
- Message direction.
- Actual payload structure.
- Required resource-control operations.
- Required acknowledgements.
- Asynchronous completion events.
- State-transition timeouts.
- Whether host and receiver maintain distinct state machines.
- Whether PASSTHROUGH is genuinely required for 0x8002 traffic.
- Whether another operational state is required instead.

Do not assume the previous requested PASSTHROUGH state is necessarily the correct destination.

Follow the actual matched vendor contract.

### 02.2 — Audit the existing passctrl frame

The existing experimental control frame was:

`a593 0300080003000a001800 a568`

Determine exactly what every field means.

Recover whether this frame:

- Requests a state transition.
- Reports a state.
- Configures a resource.
- Acknowledges an earlier request.
- Has the wrong message direction.
- Requires a prerequisite.
- Uses the wrong control opcode.
- Has incorrect transaction boundaries.
- Is valid but incomplete.

A transport ACK does not prove that the receiver executed the intended transition.

A STATE_REPORT containing requested state PASSTHROUGH does not prove the receiver entered PASSTHROUGH.

Do not repeat this frame unchanged unless it is part of a newly justified complete sequence.

### 02.3 — Recover a byte-exact reference startup sequence

Where static inspection is insufficient, construct or extend the existing isolated vendor-reference harness.

Use the matched binaries to recover:

- Constructor-initialized state.
- Initial outbound message sequence.
- State-machine callbacks.
- Control-message serialization.
- Resource allocation messages.
- Transaction completion behavior.
- Receiver initialization ordering.
- Counter evolution.
- Timing and asynchronous dependencies.

Use existing Unicorn and runtime-analysis tooling rather than rebuilding the entire analysis environment.

Capture outbound bytes and callback ordering.

Keep the reference harness hardware-denied.

Do not deploy vendor Android executables or Android compatibility layers to production.

Compare reference output against the native implementation.

Identify the first actual divergence.

Correct that divergence.

### 02.4 — Inspect firmware-side state handling where recoverable

Use the already verified matched firmware artifact.

Trace relevant strings, message dispatch tables, state enums and reachable handler references.

Prioritize:

- `meif_control_msg`
- `meif_state_report_msg`
- `meif_pass_thru_mode_p2m_msg`
- `meif_pass_thru_resource_control_msg`
- RESET completion logic.
- Unsupported-message dispatch.
- RF initialization prerequisites.

Distinguish executable instructions from string data and incorrectly aligned disassembly.

Account for firmware address mapping, relocations, instruction mode and patch-versus-ROM boundaries.

Do not claim a closed-ROM predicate has been recovered when only a patch-side string or handler name is available.

If one analysis method cannot resolve the transition, switch to another evidence-producing method.

### 02.5 — Execute the smallest discriminating physical experiment

For each experiment:

1. Verify the current handset identity.
2. Verify firmware generation.
3. Verify healthy MCU and fresh sensor data.
4. Verify one authoritative transport owner.
5. Establish independent counter state.
6. Apply the smallest vendor-supported startup sequence.
7. Capture complete TX/RX bytes.
8. Wait for the correct asynchronous completion event.
9. Decode the actual STATE_REPORT.
10. Identify the first divergence from the recovered reference sequence.
11. Implement the causal correction.
12. Execute the next justified experiment.

Use a fresh supervised firmware generation only when necessary.

Do not blindly sweep serials, message identifiers or arbitrary payloads.

Do not repeat unchanged failed experiments.

Do not advance the state machine using synthetic acknowledgements.

Do not treat RPC-24 assertions as successful continuation events.

Do not continue transmitting into an unhealthy MCU.

Recover safely before the next experiment.

### Mandatory Gate A

Obtain a genuine physical STATE_REPORT demonstrating a vendor-valid transition out of RESET.

Record:

- Exact preceding TX sequence.
- Exact RX response.
- Previous and new state.
- Firmware generation.
- Counter values.
- Shared MCU health.

**RESET EXTINCTION BAM IS EARNED ONLY WHEN THE PHYSICAL RECEIVER ACTUALLY LEAVES RESET.**

Immediately proceed to receiver initialization.

---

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
- [ ] Genuine physical MEIF transition out of RESET.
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

## 19 — ONYX BAMAGEDDON EXECUTION ORDER

Your priorities are strictly ordered:

1. RESET EXTINCTION.
2. MEIF APPLICATION ACCEPTANCE.
3. RECEIVER INITIALIZATION.
4. SATELLITE FIRST LIGHT.
5. AUTONOMOUS GPS FIX.
6. PRODUCTION LOCATION PIPELINE.
7. APPLICATIONS.
8. PRIVACY.
9. PERSISTENCE.
10. FINAL ACCEPTANCE.

Do not escape into downstream tasks while an actionable upstream blocker remains.

The exception is genuine external hardware or owner interaction dependency.

**FLASHBANG FOUND THE DOOR.**

**ONYX MUST OPEN IT.**

**RESET IS NOT THE DESTINATION.**

**THE BLOQQAH IS THE JOB.**

**ACTION ONLY. CONTINUOUS EXECUTION. FINISH EVERYTHING.**

**VIVA LA BAMELLITE.**

**BEGIN IMMEDIATELY.**
