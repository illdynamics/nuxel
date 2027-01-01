# OPERATION LIII — THE ULTIMATE GNSS BASEBAND EXTINCTION
## VIVA LA BAMELLITE — AWAKEN THE GPS BASEBAND AND FINISH EVERYTHING

**ACTION ONLY. CONTINUOUS EXECUTION. NO VOLUNTARY PREMATURE STOPPING. FINISH THE ENTIRE NATIVE GNSS SUBSYSTEM.**

You are ONYX, responsible for completing native GPS/GNSS on Nuxel OS.

The transport works. MEIF communication works. SETUP has been physically observed. The receiver now exposes a specific baseband initialization failure.

Your immediate objective is to eliminate that failure, obtain genuine satellite first light, achieve autonomous positioning and complete the entire production location pipeline.

- Worktree: `~/x/nuxel-pwn-gnss-final`
- Branch: `cs/pwn-gnss-final`
- PR: #127
- Latest reported checkpoint: `f622497e`
- Target: Samsung Galaxy S10+ SM-G975F / beyond2lte
- SoC: Exynos 9820
- GNSS: Broadcom BCM47752
- Matched vendor reference: DTK9

**ZERO ANDROID USERSPACE DEPENDENCIES.**

## 00 — RECOVER THE EXACT CURRENT STATE

Immediately reconcile Git HEAD, remote branch, deployed production hashes, firmware generation, kernel, services and shared MCU ownership.

Read the latest sections of:

- `evidence/oplii/LEDGER.md`
- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`
- `onyx-gnss-operation-lii.md`
- Latest physical results and experiment scripts.
- `pwn-gps-run(20261223-211433).log`, if locally available.

Do not indiscriminately load historical logs.

Latest established evidence:

- Native BBD transport functions.
- RPC-0, RPC-1 and RPC-58 require empty payloads.
- RPC-30 navigation data retains its verified length prefix.
- Vendor-derived NACK synchronization uses reply buffer byte 5.
- MEIF SETUP has been physically demonstrated.
- E-opli-8 and E-opli-10 reproduced the SETUP-to-IDLE failure.
- MEIF ERROR 0x8000 carries `GPS BB not responding -- ERR`.
- This error originates from `GlMe_PeIfImpl::CommunicationBreakdown`, identified at matched RAM-image address 0x8146e0.
- The 0x8000 error is distinct from the static 0x8006 handler path.
- CONTROL ACKs are emitted before transition evaluation.
- CONTROL ACKs therefore establish receipt only.
- Illegal-transition error 0x1001 contains two u32 operands.
- Provisional STATE_REPORT handling has been corrected.
- CONTROL ACK handling has been corrected.
- E-opli-9 sent a 148-byte BRI startup stream inside RPC-30 and subsequently lost MEIF CONTROL responses.
- Small-RPC transport remained healthy.
- 223 GNSS and orientation regression tests passed.
- Offline preflight 3/3 passed.
- MEIF envelope tests 14/14 passed.
- Last deployed bridge hash prefix: `698226ea`.
- Last deployed transport hash prefix: `e848f9e8`.
- Handset sensors and shared MCU were healthy at session close.

Verify these facts against current reality.

No operational receiver state, satellite acquisition or autonomous GPS fix has yet been proven.

## 01 — OWNER AUTHORIZATION

The owner authorizes all scoped engineering actions required to finish:

- Source inspection and modification.
- Reverse engineering of matched owner-local vendor binaries and firmware.
- Isolated offline emulation.
- Native protocol implementation.
- Compilation and deployment.
- SSH and ADB operations.
- Physical handset experiments.
- Controlled MCU recovery and verified firmware loading.
- Service installation and restart.
- Kernel changes and compilation where causally required.
- Verified boot-image flashing.
- Controlled recovery and normal reboot.
- Graphical application installation and testing.
- Settings and Quick Settings changes.
- GeoClue and Flatpak integration.
- Permission enforcement.
- Regression testing.
- Production packaging.
- Scoped Git commits and pushes.

Coordinate disruptive operations with other hardware agents.

Preserve CMA 256 MB and all validated hardware improvements.

Prefer live deployment and avoid unnecessary multihour rebuilds.

Maintain verified rollback images and recovery readiness.

Never interrupt active flashing.

Do not perform speculative persistent firmware, EFS, calibration or NVRAM mutations.

Do not bypass security boundaries.

Keep vendor executables and proprietary firmware analysis artifacts owner-local.

## 02 — PRIMARY OBJECTIVE: AWAKEN THE GPS BASEBAND

The immediate blocker is:

`GPS BB not responding -- ERR`

Determine the exact causal reason why the GPS baseband or measurement engine fails to respond during SETUP-to-IDLE.

Investigate independently:

- Missing BRI startup transaction.
- Incorrect BRI routing or framing.
- Incorrect IPC message dispatch.
- Missing RF/baseband power initialization.
- Missing clock or reset sequencing.
- Missing ESW initialization.
- Incorrect ASIC identification.
- Missing measurement-engine patch loading.
- Missing resource allocation.
- Incorrect pass-through lifecycle.
- Incorrect initialization ordering.
- Missing asynchronous completion event.
- Incorrect baseband response interpretation.

These are hypotheses. Establish the cause experimentally.

Do not assume the previous 148-byte stream represents bytes that should be transmitted verbatim over BBD.

## 03 — RECOVER THE EXACT GPSD-TO-LHD-TO-BCM47752 CONTRACT

Use matched DTK9 artifacts in `~/nuxel-gnss-artifacts-DTK9`.

Trace the complete sender-to-receiver path.

Prioritize:

- `GlLhdInterface::SendMessage`
- `LhdDaemon::SendControl`
- `LhdAsicCom`
- `RpcTxNavigation`
- `IpcNamedPipe`
- `IpcInterfaceNamedPipeImpl`
- `IpcAnonymousPipe::WriteData`
- `RpcEngine`
- `GlMeSrdAsicinit::Bri_GetOutOfLegacy`
- `bri_startup_asic`
- `bri_wait4patchload`
- `GlPe_MeIfImpl::LoadEswPatch`
- `esw_wait4initasic`
- `GlMe_PeIfImpl::CommunicationBreakdown`

Existing matched lhd analysis anchors include:

- `GlLhdInterface::SendMessage` at 0x1b17c.
- `LhdDaemon::SendControl` at 0x21a54.
- `IpcAnonymousPipe::WriteData` at 0x2a4fc.
- RPC-30 sender at 0x3dc30.
- Shared RPC send path at 0x3ec44.

Verify address mapping against the matched binary.

Recover:

1. GPSD's actual outbound IPC message.
2. IPC message type.
3. IPC header and payload boundaries.
4. LHD's incoming message handler.
5. The selected LHD RPC sender.
6. Actual BBD RPC identifier.
7. Actual payload length and format.
8. Required ordering and acknowledgement.
9. Receiver callback.
10. Subsequent transaction or state transition.

Explicitly determine whether the startup stream's RPC-6, RPC-55, RPC-2 and RPC-52 records are:

- Independent physical RPCs.
- Internal BRI records.
- Embedded navigation transactions.
- LHD control commands.
- Another protocol layer.

The matching numeric identifiers alone do not prove that they belong to the same protocol namespace.

Do not blindly send each record as an independent physical RPC.

Construct an exact message-routing table containing the verified caller, message type, destination, serialization, expected response and next state.

## 04 — BUILD A BYTE-EXACT OFFLINE STARTUP ORACLE

Reuse the existing reverse-engineering and Unicorn infrastructure.

Do not recreate the analysis environment unnecessarily.

Execute matched vendor startup functions in an isolated, hardware-denied harness wherever static analysis is insufficient.

Intercept named-pipe writes, RPC send callbacks, timer registration and state-machine callbacks.

Recover actual outbound bytes and callback ordering from:

- Initial host object construction.
- BRI initialization.
- ASIC startup.
- Read-only NVRAM retrieval.
- ESW readiness.
- Measurement-engine patch loading.
- Baseband initialization.
- Resource allocation.
- Receiver parameter programming.
- Transition into the operational state.

Verify whether the correct route uses RPC-30 with a different payload, a different RPC family or a multi-stage lifecycle.

Do not infer a different physical RPC identifier solely from the previous timeout.

Compare the native implementation against the vendor-derived oracle.

Identify the first actual divergence and correct it.

Vendor binaries must never become production runtime dependencies.

## 05 — RECOVER THE FIRMWARE-SIDE FAILURE PATH

Use the matched RAM image, mapped at 0x800000.

Preserve the corrected unsigned Thumb TBB calculation.

Follow:

- Outer requested-state dispatch at 0x81c41a.
- Same-state shortcut at 0x81c3ca.
- CONTROL receipt ACK at 0x81c2fe.
- IDLE handler at 0x81c446.
- Current-state secondary dispatch at 0x81c464.
- SETUP-current branch at 0x81c470.
- Indirect call through vtable +0x8c at 0x81c4b2.
- Error path through vtable +0x118.
- Convergence through vtable +0xe8.
- Dedicated PASSTHROUGH path around 0x81c35e.
- CommunicationBreakdown around 0x8146e0.

Resolve the actual objects behind the indirect calls.

Determine:

- Which baseband transaction is attempted.
- Which component must respond.
- Required resource or hardware state.
- Exact response expected.
- Timeout conditions.
- State invalidation after failure.
- Whether firmware-side startup prerequisites are missing.

Follow the callers of CommunicationBreakdown and the corresponding baseband response handlers.

Recover the actual state-machine predicate when available.

Distinguish closed-ROM unknowns from proven patch-side logic.

Physical evidence shows that IDLE fails from the current SETUP configuration. It does not establish that SETUP-to-IDLE is universally illegal.

## 06 — EXECUTE THE FIRST CAUSALLY JUSTIFIED PHYSICAL INITIALIZATION

Once the vendor startup contract is recovered:

1. Verify device identity and recovery connectivity.
2. Establish one authoritative shared transport owner.
3. Verify sensors and MCU health.
4. Confirm authorization and exact firmware generation.
5. Establish independent counter state.
6. Begin a fresh supervised generation only when necessary.
7. Execute the exact recovered baseband initialization sequence.
8. Capture complete TX/RX records.
9. Verify each required response and callback.
10. Confirm the current MEIF state.
11. Execute the verified operational-state transition.
12. Capture the genuine terminal outcome.

Preserve:

- Correct empty bare-RPC payloads.
- Correct RPC-30 payload contract.
- Vendor-derived NACK synchronization.
- Independent transport, MEIF and inner transaction counters.
- Provisional STATE_REPORT handling.
- Receipt-only CONTROL ACK handling.

Audit asynchronous transition completion so that a successful state change can be recognized without inventing terminal acceptance.

Do not repeat E-opli-9 unchanged.

Do not repeatedly issue IDLE while baseband prerequisites remain unsatisfied.

Do not blindly sweep serials, RPC identifiers or control values.

On RPC-24 assertions, sensor loss, RX-zero storms or unexpected MCU resets, stop traffic and restore healthy shared operation.

For each failure, identify the first causal divergence and execute the next evidence-supported correction.

**MANDATORY BAM A: Genuine GPS baseband response and a physically confirmed operational receiver state.**

## 07 — FINISH THE ENTIRE RECEIVER INITIALIZATION

Immediately continue through every required startup stage:

- ESW readiness.
- ASIC identification.
- Read-only configuration retrieval.
- Measurement-engine readiness.
- RF subtype selection.
- Receiver object initialization.
- Receiver parameter programming.
- DR initialization.
- RF frequency plan.
- Satellite configuration.
- MEIF transaction completion.
- Acquisition readiness.

Reuse existing verified native serializers.

Audit the recovered 1072-byte parameter transaction and approximately 1094-byte envelope against the actual required vendor route.

Preserve verified 1000+94-byte fragmentation where applicable.

Correct the earlier assumption that 0x8002 is necessarily usable in every MEIF state.

Establish the actual required envelope and message type for this hardware.

Verify the full transaction ordering, record grouping, checksums, escaping, fragmentation and completion semantics.

**MANDATORY BAM B: Genuine receiver application acceptance.**

**MANDATORY BAM C: Complete physical receiver initialization and acquisition readiness.**

## 08 — WAKE THE BLOODY SATELLITES

Implement and physically execute:

- RF acquisition initialization.
- Receiver time initialization.
- Satellite search.
- Satellite tracking.
- Measurement subscriptions.
- Navigation message delivery.
- Ephemeris reception.
- Acquisition cancellation.
- Stop and restart.
- Reacquisition.
- Error recovery.
- Firmware-generation invalidation.

Capture genuine receiver-originated:

- Satellite identifiers.
- Constellations.
- C/N0.
- Tracking state.
- Measurement epochs.
- Receiver time.
- Ephemerides.
- Navigation messages.
- Measurements usable for positioning.

Attempt indoor reception first.

If indoor reception is insufficient, verify genuine acquisition is operational before requesting outdoor testing.

Install a persistent acquisition recorder that survives SSH disconnection and records receiver events, satellite visibility, C/N0, measurement availability, elapsed time and fix status.

The recorder must stop cleanly and preserve shared MCU health.

Do not fabricate observations.

Do not substitute network-derived coordinates.

Do not use replayed observations for live acceptance.

**MANDATORY BAM D: Genuine physical satellite first light.**

## 09 — FIRST AUTONOMOUS NATIVE GPS FIX

Integrate genuine live measurements with the existing RTKLIB-validated native positioning engine.

Finish:

- Receiver time conversion.
- Absolute pseudorange decoding.
- Satellite clock corrections.
- Ephemeris integration.
- Satellite position calculation.
- Clock bias and drift handling.
- Measurement quality filtering.
- Position calculation.
- Accuracy estimation.
- Freshness.
- Position validity.
- Continuous updates.

Do not interpret compact residuals as absolute pseudoranges without evidence.

A genuine receiver-computed satellite fix is acceptable when its provenance and validity are conclusively demonstrated.

Accurately distinguish receiver-side positioning from host-side SPP.

Prove autonomous positioning with internet-based positioning and assistance disabled.

Verify latitude, longitude, timestamp, fix age, horizontal accuracy, altitude where supported and satellites used.

Verify continuous updates, movement, signal loss and reacquisition.

Keep precise owner coordinates out of public Git history.

**MANDATORY BAM E: A genuine fresh autonomous satellite-derived position.**

## 10 — ACQUISITION-LOAD TRANSPORT QUALIFICATION

Validate at least five minutes of representative physical GNSS traffic.

Require:

- Actual initialization.
- Actual acquisition traffic.
- Actual satellite measurement delivery.
- At least ten successful correlated application exchanges.
- One firmware generation throughout.
- Zero unexpected RPC-24 assertions.
- Zero unexpected MCU resets.
- Zero SSI RX-zero storms.
- One authoritative shared owner.
- Fresh accelerometer and gyroscope samples.

Preserve adaptive polling and low CPU consumption.

Prior small-RPC qualification remains valid for its original scope.

## 11 — COMPLETE THE NATIVE LOCATION PROVIDER

Connect genuine satellite positions to:

- Nuxel GNSS service.
- Native Nuxel location provider.
- GeoClue.
- Nuxel permission service.
- Native application APIs.
- Nuxel geolocation bridge.
- Flatpak location integration.

Finish source provenance, accuracy, timestamp, freshness, availability, searching, no-fix, error and cancellation states.

Multiple authorized clients must share one underlying acquisition.

Closing the final client must release its lease.

Reject stale results and invalidate data after firmware-generation changes.

Recover from provider restart and signal loss.

No competing transport owners.

No temporary diagnostic files in the production pipeline.

## 12 — FINISH GRAPHENEOS-INSPIRED LOCATION PRIVACY

Complete graphical Location Settings and its authoritative backend.

Provide:

- Global location master switch.
- Independent satellite positioning.
- Independent network positioning.
- Separate supported Wi-Fi, mobile-network and IP positioning controls.
- Independent supported A-GNSS assistance controls.
- SUPL and assistance provider configuration where supported.
- Supported per-app Allow, Deny and Ask permissions.
- Immediate revocation.
- Foreground and background permission distinctions where securely supported.
- Approximate and precise location where securely supported.

Master OFF must:

- Stop GNSS acquisition.
- Stop system-managed network positioning.
- Cancel assistance transactions.
- Revoke active acquisition leases.
- Invalidate provider caches and in-flight results.
- Prevent further native and Flatpak location delivery.
- Prevent applications from silently re-enabling location.

Preserve ordinary networking, calls, SMS, accelerometer, gyroscope, auto-rotation, shared MCU services, manual map browsing and manual Weather city selection.

Persist policy atomically and fail closed.

Master ON must restore previously selected subordinate preferences.

Document actual assistance/network activity and supported mechanisms.

No undocumented fallback providers or cosmetic switches.

Distinguish system-managed location enforcement from independent location inference by websites and remote services.

## 13 — COMPLETE QUICK SETTINGS

Physically open the graphical Quick Settings interface and validate:

- Visible location icon.
- Authoritative ON/OFF state.
- Master switch behavior.
- Long-press opens Location Settings.
- Long-press does not toggle the switch.
- Settings synchronization.
- Actual backend enforcement.
- Suspend/resume behavior.
- Reboot persistence.

## 14 — COMPLETE NUXEL MAPS, GNOME MAPS AND WEATHER

Deploy and physically open all three applications.

### Nuxel Maps

Verify actual Locate button operation, genuine satellite-derived marker, accuracy circle, freshness, source, continuous movement, recentering, searching, denied and no-fix states.

Verify permission revocation, master OFF and recovery.

Preserve offline cached maps.

### GNOME Maps

Prefer genuine `org.gnome.Maps` through supported aarch64 Flatpak infrastructure.

Use a supported native package if necessary.

Use another independent GeoClue-compatible application only if GNOME Maps cannot reasonably be supported.

Verify real graphical startup, launcher entry, location authorization, genuine position, concurrent operation alongside Nuxel Maps, shared acquisition and persistence.

### Nuxel Weather

Verify actual authorized fresh GNSS coordinates propagate into the forecast request.

Verify correct forecast retrieval, freshness, revocation, master OFF, lease release and manual city selection.

Keep weather forecasting and map tile network traffic independent of network-based positioning.

No application-specific fake location providers.

## 15 — FULL PRIVACY ACCEPTANCE MATRIX

Physically verify:

- Master OFF.
- GNSS-only mode.
- Network-only mode.
- Combined mode.
- Both sources disabled.
- Supported assistance enabled and disabled.
- Per-app permission denial and grant.
- Permission revoked during acquisition.
- Master OFF during acquisition.
- Multiple simultaneous clients.
- Final-client lease release.
- Native and Flatpak integration.
- Provider restart.
- Receiver reset.
- Suspend and resume.
- Actual reboot.

Inspect actual backend and network activity.

Distinguish positioning traffic, assistance traffic, map tiles, forecasts and unrelated internet traffic.

Verify forbidden positioning and assistance requests do not occur.

Verify stale caches and in-flight results cannot bypass revocation.

## 16 — PRODUCTION PERSISTENCE AND PERFORMANCE

Ensure permanent installation through normal Nuxel packaging.

Verify required services, dependencies, boot ordering, firmware, configuration, permissions, launcher entries and application assets.

Coordinate an actual controlled reboot.

After reboot, demonstrate:

- Correct kernel and CMA configuration.
- Working shared MCU and sensors.
- Automatic GNSS initialization.
- Genuine satellite acquisition.
- Genuine autonomous fix.
- Persisted location preferences.
- Working applications.
- Quick Settings.
- Privacy enforcement.
- No manual diagnostic intervention.

Measure cold and warm time to first fix, reacquisition time, accuracy, update frequency, acquisition CPU usage, idle CPU usage and memory usage.

Targets under suitable reception conditions:

- Cold fix within 300 seconds.
- Warm fix within 60 seconds.
- Horizontal accuracy within 50 metres or better.

Record actual results.

Preserve camera, fingerprint, NFC, telephony, audio, Wi-Fi, cellular, Bluetooth and orientation functionality.

Coordinate with relevant hardware agents.

## 17 — PRODUCTION PACKAGING AND GIT

Include every required production component in:

- Rootfs build.
- Rootfs verification.
- Live deployment tooling.
- Service installation.
- Configuration installation.
- Application assets.
- Permission policy.
- Regression suites.

Remove temporary diagnostic dependencies.

Update the evidence ledger, current-state report, implementation plan and acceptance matrix.

Run all relevant regression suites.

Add focused regressions for newly recovered contracts.

Commit and push scoped changes to `cs/pwn-gnss-final`.

Verify local and remote HEAD agreement.

Preserve existing uncommitted owner changes.

Do not merge unrelated branches.

Do not publish proprietary binaries, credentials or precise owner coordinates.

## 18 — ONYX EXECUTION DISCIPLINE

Use your context budget efficiently.

Do not repeatedly reconstruct already verified transport contracts.

Maintain a concise incremental evidence ledger with:

- HEAD.
- Firmware generation.
- Last successful physical transition.
- First unresolved transition.
- Experiment result.
- Falsified hypothesis.
- Next justified experiment.
- Production deployment hashes.
- Mandatory acceptance status.

Follow this continuous execution loop:

**RECOVER CONTRACT → IMPLEMENT → TEST → DEPLOY → PHYSICALLY VERIFY → NEXT BLOCKER.**

When static analysis stalls, execute an isolated reference harness.

When the harness stalls, recover the required constructor, callback or event state.

When a physical experiment fails, identify the first difference from the verified contract.

When a test fails, fix the causal defect.

Do not repeatedly perform identical failed experiments.

Do not stop after reaching another intermediate checkpoint.

Do not ask whether to continue.

Do not escape into downstream application work while an actionable hardware blocker remains.

If genuine external hardware limitations or unavoidable owner interaction prevent further physical work, preserve verified progress and complete all independent remaining tasks.

Never invent success.

## 19 — ABSOLUTE DEFINITION OF DONE

Every applicable mandatory gate must genuinely pass:

- Native BBD communication.
- Healthy shared MCU ownership.
- Correct BRI/ESW startup contract.
- Genuine GPS baseband response.
- Complete receiver state lifecycle.
- Physical MEIF application acceptance.
- Complete receiver initialization.
- Satellite first light.
- Genuine measurement delivery.
- Autonomous native satellite-derived fix.
- Standalone offline positioning.
- Continuous position updates.
- Acquisition-load transport qualification.
- Native location provider.
- GeoClue integration.
- Flatpak integration.
- Working Nuxel Maps.
- Working GNOME Maps or justified independent alternative.
- Working Nuxel Weather.
- Global location master switch.
- Independent positioning controls.
- Supported assistance controls.
- Supported per-app permissions.
- Immediate permission revocation.
- Complete master-OFF enforcement.
- Stale-result rejection.
- Shared acquisition leases.
- Graphical Settings.
- Quick Settings.
- Privacy acceptance matrix.
- Suspend/resume.
- Actual reboot persistence.
- Production packaging.
- Regression tests.
- Existing hardware functionality preserved.
- Scoped commits pushed.
- Zero Android userspace dependencies.

Explicitly document unsupported optional mechanisms.

Only declare:

`NUXEL_NATIVE_GNSS_FULLY_FUNCTIONAL`

when every applicable mandatory acceptance gate genuinely passes with physical evidence.

**THE NEXT BLOQQAH IS THE GPS BASEBAND.**

**WAKE IT. INITIALIZE IT. TRACK THE SATELLITES. GET THE FIX. FINISH EVERYTHING.**

**VIVA LA BAMELLITE.**

**BEGIN IMMEDIATELY.**
