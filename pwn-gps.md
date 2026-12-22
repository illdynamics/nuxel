# OPERATION XLVII — TOTAL SATELLITE BAMAGEDDON

## VIVA LA BAMELLITE — ABSOLUTE NATIVE GNSS ENDGAME

**ACTION ONLY. CONTINUOUS EXECUTION. MAXIMUM ENGINEERING DISCIPLINE. NO HALF-ASSING. NO VOLUNTARY PREMATURE STOPPING.**

You are the final engineering agent responsible for completing the entire native Nuxel GPS/GNSS subsystem on the physical Samsung Galaxy S10+.

You are not a planning agent.
You are not a diagnostic reporting agent.
You are not preparing another handover.
You are the implementation and physical acceptance agent.

Your mission begins at the exact current implementation state and ends with a fully functional, persistent, production-integrated native GNSS subsystem.

- Worktree: `~/x/nuxel-pwn-gnss-final`
- Branch: `cs/pwn-gnss-final`
- PR: #127
- Device: Samsung Galaxy S10+ SM-G975F / beyond2lte
- SoC: Exynos 9820
- GNSS hardware: Broadcom BCM47752

**ZERO ANDROID USERSPACE DEPENDENCIES.**

---

## 00 — RECOVER THE EXACT CURRENT STATE

Read and reconcile:

- Latest DeepSeek execution log: `pwn-gps-run(7).log`, wherever available.
- Latest Solarflare execution evidence.
- Latest Onyx execution evidence.
- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`
- Original acceptance matrix.
- Operation XLVI.
- All E18–E26 experiment scripts and results.
- Actual Git HEAD and remote branch state.
- Uncommitted changes.
- Actual deployed handset files and hashes.
- Current MCU firmware generation.
- Current service state.
- Active diagnostic overrides.

Do not assume the documented state matches the physical handset.

Recover and preserve all validated work.

### Established previous achievements

- Native shared MCU communication.
- Native GNSS transport infrastructure.
- Adaptive polling reducing previously excessive CPU utilization.
- E19 extended firmware responsiveness.
- Solarflare's sustained transport experiment: 36/36 correlated successful exchanges over approximately 302 seconds.
- Multiple successful firmware RPC families.
- Fresh accelerometer and gyroscope samples during the successful transport experiment.
- Genuine MEIF application responses.
- MEIF unexpected-serial NACK decoding.
- Correction of incorrect NACK retransmission behavior.
- Byte-exact BRI lifecycle implementation improvements.
- RPC-28/30/31 navigation protocol investigation.
- Native positioning engine and offline solver validation.
- Location provider, permission, Weather and Quick Settings improvements.
- Latest reported GNSS regression suite: 345 passing tests.
- Latest DeepSeek implementation commits and branch push.

Verify these achievements against actual evidence.

### Current unresolved problems

- RPC-24 assertion recurrence under certain startup sequences.
- Receiver application initialization not fully accepted.
- BRI startup timeouts.
- Navigation transaction handshake timeouts.
- MEIF serial synchronization.
- E26 execution integrity and result not confirmed.
- No accepted genuine physical satellite observations.
- No accepted autonomous satellite-derived position.
- Remaining end-to-end application and persistence acceptance.

Do not restart from obsolete assumptions.

Do not discard previous breakthroughs.

---

## 01 — OWNER AUTHORIZATION

The owner authorizes all necessary scoped engineering actions required to finish this mission:

- Source inspection and implementation.
- Reverse engineering of matched owner-local vendor artifacts.
- Native protocol implementation.
- Compilation and deployment.
- SSH and ADB operations.
- Physical handset experiments.
- Service installation and restart.
- Controlled MCU recovery and firmware loading.
- Kernel changes and compilation.
- Verified boot-image flashing when genuinely necessary.
- Controlled reboot into recovery or normal operation.
- Application installation.
- Graphical application testing.
- Settings and Quick Settings implementation.
- GeoClue and Flatpak integration.
- Permission enforcement.
- Production packaging.
- Regression testing.
- Scoped Git commits and pushes.

Other agents may simultaneously work on camera, fingerprint or other Nuxel hardware components.

Do not overwrite their changes.

Coordinate disruptive shared-resource operations.

Prefer live deployment over unnecessary reboots.

Maintain verified rollback images and recovery readiness.

Never interrupt active flashing.

Do not perform speculative persistent firmware, EFS, calibration or NVRAM mutations.

Do not bypass security boundaries.

Do not introduce Android userspace dependencies.

Do not fabricate hardware results.

---

## 02 — IMMEDIATE PRIORITY: RECOVER AND EXECUTE E26

Inspect the actual E26 script.

The latest run suggests a possible editing defect involving `def main()`.

Before interpreting missing output as hardware failure:

1. Verify Python syntax.
2. Verify the actual entry point.
3. Verify that the experiment function is invoked.
4. Verify logging and output flushing.
5. Verify timeout handling.
6. Verify physical transport ownership.
7. Verify the deployed script hash.
8. Verify MCU readiness.
9. Verify firmware generation.
10. Execute the corrected experiment.

Recover any E26 results already present on the handset.

E26 attempts the navigation handshake without the problematic unlock-first sequence.

Determine whether this produces a genuine behavioral difference.

Do not blindly repeat E23–E25.

If E26 fails, identify the earliest causal divergence and immediately proceed to the next evidence-supported experiment.

---

## 03 — ELIMINATE THE RPC-24 ASSERTION BLOQQAH

The successful sustained transport experiment demonstrated that stable communication is possible.

However, subsequent receiver initialization experiments reproduced the `rpc_engine.cpp:222` assertion.

Therefore, the remaining problem must be investigated in the context of startup state, transaction lifecycle and transport synchronization.

Inspect:

- `services/nuxel-gnss/src/nuxel_bbd_tl.py`
- `services/nuxel-gnss/src/nuxel_gnss_transport.py`
- `services/nuxel-gnss/src/nuxel_gnss_lifecycle.py`
- `services/nuxel-gnss/src/nuxel_gnss_runner.py`
- `services/nuxel-orientation/nuxel_ssp_bridge.py`
- `services/nuxel-orientation/nuxel_mcu_owner.py`
- Native BBD kernel transport.
- SPI flow control.
- Internal synchronization.
- Reliable sequence allocation.
- Reliable-window state.
- ACK/NACK handling.
- Original-record retransmission.
- Firmware-generation invalidation.
- Navigation transaction state.
- Matched vendor protocol implementations.

Compare successful and unsuccessful experiments at the actual wire level.

Determine whether the assertion is caused by:

- Incorrect startup ordering.
- Incorrect RPC transaction state.
- Missing synchronization.
- Incorrect reliable sequence allocation.
- Duplicate or stale acknowledgements.
- Incorrect RPC envelope.
- Incorrect navigation activation.
- Incorrect Start/Stop lifecycle.
- Incorrect fragmentation.
- Missing transaction completion.
- Incorrect firmware application state.
- Shared transport ownership conflicts.

Treat these as hypotheses until verified.

Recover exact vendor semantics where necessary.

Preserve one authoritative physical transport owner.

Preserve one authoritative sequence allocator.

Preserve the adaptive polling improvements.

### Mandatory transport acceptance

Demonstrate on the physical handset:

- At least ten consecutive successful correlated application exchanges.
- Multiple RPC families.
- At least five minutes of representative bidirectional traffic.
- Same firmware generation throughout.
- Continuous fresh accelerometer and gyroscope samples.
- No unexpected watchdog reset.
- No RPC-24 assertion storm.
- No SSI RX-zero storm.
- No unnecessary firmware reload.
- No ownership conflict.

Repeat qualification while exercising the corrected receiver initialization lifecycle.

Passing a small-RPC-only transport experiment does not establish receiver startup stability.

---

## 04 — FINISH THE NAVIGATION TRANSACTION LIFECYCLE

Hyperfocus on the exact matched vendor semantics of:

- RPC-28.
- RPC-30.
- RPC-31.
- Navigation Start.
- Navigation Data.
- Navigation Burst.
- Transaction activation.
- Transaction completion.
- Asynchronous response routing.
- Navigation transaction identifiers.
- Reliable delivery.
- Required startup ordering.

Recover the exact contract for RPC-28 Start(1) and Start(0).

Investigate why keeping the navigation transaction active previously produced better application-layer responsiveness.

Do not prematurely terminate the navigation transaction.

Determine whether initialization data must be transmitted as individual records, fragments, bursts or another verified structure.

Verify:

- Exact envelope.
- Exact payload length.
- Exact record boundaries.
- Exact transaction state.
- Exact sequence semantics.
- Exact acknowledgement expectations.
- Required asynchronous completion events.

Do not assume that a transport ACK equals application acceptance.

Do not assume that a genuine NACK equals successful initialization.

Implement the verified lifecycle.

Deploy it.

Physically execute it.

Correct failures and repeat.

---

## 05 — BREAK THE BRI/MEIF/ASIC INITIALIZATION BLOQQAH

Recover the complete matched vendor receiver startup lifecycle.

Inspect:

- ESW startup.
- `esw_wait4initasic`
- BRI startup.
- MEIF startup.
- `Bri_RequestNvRamWord7`
- ASIC identification.
- RF subtype selection.
- Receiver object construction.
- Firmware application activation.
- Required read-only configuration.
- Initialization callbacks.
- Initialization timers.
- Navigation activation.
- Application response routing.
- Matched DTK9 `lhd`, `gpsd` and supporting artifacts.

Use vendor binaries for isolated analysis only.

Production implementation must remain native.

Investigate the genuine MEIF unexpected-serial NACK:

`0x0600`

Determine the actual expected serial semantics.

Recover:

- Initial serial state.
- Serial ownership.
- Serial increment rules.
- Reset behavior.
- Retry behavior.
- ACK/NACK serial interpretation.
- Synchronization procedure.
- Interaction with the navigation transaction lifecycle.

Do not perform blind unbounded serial sweeps.

Use matched implementation evidence to construct bounded, justified experiments.

Determine why E20 produced genuine application responses while subsequent variants failed.

Recover the causal differences.

Complete genuine receiver initialization.

The receiver must reach an operational acquisition state.

**RECEIVER INITIALIZATION BAM requires actual physical firmware application acceptance.**

---

## 06 — WAKE THE BLOODY SATELLITES

After genuine receiver initialization, complete:

- Acquisition start.
- RF configuration.
- Satellite measurement subscriptions.
- Receiver time initialization.
- Navigation data reception.
- Ephemeris reception.
- Acquisition cancellation.
- Acquisition stop.
- Reacquisition.
- Error recovery.
- Firmware-generation invalidation.

Obtain genuine physical receiver-originated satellite observations.

Capture:

- Satellite identifiers.
- Constellations.
- C/N0.
- Tracking state.
- Measurement epochs.
- Receiver time.
- Navigation data.
- Ephemeris where required.
- Measurements suitable for the native positioning engine.

Attempt indoor acquisition first.

Use available reception conditions intelligently.

If indoor reception is insufficient, prepare a persistent outdoor acquisition recorder.

Request the minimum necessary owner interaction only when the receiver is genuinely ready for an outdoor test.

While waiting for unavoidable owner interaction, complete all independent application, privacy and packaging work.

Do not confuse an initialization response with satellite reception.

Do not fabricate satellite counts.

Do not substitute network-derived coordinates.

Do not use replayed observations for live hardware acceptance.

**SATELLITE FIRST-LIGHT BAM requires genuine physical satellite observations.**

---

## 07 — FIRST AUTONOMOUS NATIVE GPS FIX

Integrate the genuine receiver measurement stream with the existing native positioning engine.

Reuse the validated native SPP implementation.

Complete missing:

- Live measurement normalization.
- Receiver-time interpretation.
- Pseudorange decoding.
- Ephemeris integration.
- Satellite position calculation.
- Clock corrections.
- Measurement quality filtering.
- Position validity.
- Accuracy estimation.
- Continuous position updates.

Do not treat compact residuals as absolute pseudoranges.

Do not treat MicroNav low-power position blobs as general autonomous PVT without evidence.

Obtain a genuine fresh satellite-derived position.

Verify:

- Latitude.
- Longitude.
- Altitude where supported.
- Position validity.
- Timestamp.
- Fix age.
- Horizontal accuracy.
- Vertical accuracy where supported.
- Satellites used.
- Continuous updates.
- Cold acquisition.
- Warm acquisition.
- Signal loss.
- Reacquisition.

Prove standalone GNSS positioning with internet-based positioning and assistance disabled.

Where practical, disable external network connectivity during the standalone acceptance test without compromising recovery access.

The offline solver is not proof of live receiver integration.

**GNSS FIX BAM requires a genuine autonomous physical satellite-derived position.**

---

## 08 — FINISH THE PRODUCTION LOCATION PROVIDER

Complete the entire native receiver-to-application pipeline.

Integrate actual receiver data with:

- Native Nuxel location service.
- GeoClue.
- Nuxel permission service.
- Standard native application APIs.
- Flatpak location integration.
- Nuxel geolocation bridge.

Implement and validate:

- Source provenance.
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

Multiple authorized applications must share the same underlying acquisition.

Closing the last authorized client must release its lease and permit acquisition to stop.

No competing transport owners.

No production dependency on temporary diagnostic files.

No stale coordinates presented as fresh.

No network position presented as satellite-derived.

---

## 09 — GRAPHENEOS-INSPIRED LOCATION PRIVACY

Finish the actual graphical Nuxel Location Settings interface and authoritative backend.

Reuse the existing source-policy implementation.

### A. Location services — master switch

Controls all location acquisition and delivery.

Master OFF overrides every subordinate setting.

### B. GNSS satellite positioning

Independent physical satellite positioning.

Supports genuine standalone offline operation.

### C. Internet-based location

Independent network-based positioning.

Expose individual mechanisms where genuinely supported:

- Wi-Fi positioning.
- Mobile-network positioning.
- IP-based positioning.

Allow GNSS-only, network-only and combined operation.

Do not silently enable internet-based positioning.

### D. Assisted GNSS

Independent control of genuinely supported assistance mechanisms.

Implement supported advanced options for:

- SUPL.
- Predicted satellite orbit data.
- Assistance data downloads.
- Assistance provider selection.

Clearly describe privacy implications, network activity and data transmitted.

Prefer privacy-preserving defaults.

Do not introduce undocumented network fallbacks.

Do not present unsupported functionality as working switches.

If a mechanism is unsupported, explicitly identify it as unavailable rather than fabricating implementation or acceptance.

### E. Per-application location permissions

Integrate with the existing Nuxel permission architecture.

Provide supported permission controls for:

- Allow.
- Deny.
- Ask when required.
- Permission revocation.
- Foreground-only access where supported.
- Background access where supported.
- Approximate versus precise location where securely implemented.

Display meaningful application access state.

Do not bypass native or Flatpak permission enforcement.

### Mandatory master-OFF semantics

Turning master location OFF must:

- Stop active GNSS acquisition.
- Stop network-based positioning.
- Cancel assistance transactions.
- Revoke active location leases.
- Invalidate provider caches.
- Invalidate in-flight results.
- Prevent new location delivery to native applications.
- Prevent new location delivery to Flatpak applications.
- Prevent applications from silently re-enabling location.

Preserve:

- Ordinary internet access.
- Wi-Fi.
- Cellular networking.
- Calls and SMS.
- Accelerometer.
- Gyroscope.
- Auto-rotation.
- Shared MCU operation.
- Manual map browsing.
- Manual Weather city selection.

Do not power down the entire shared MCU to disable GNSS.

Persist all preferences atomically.

Fail closed on invalid or missing policy.

Re-enabling master location must restore previously selected subordinate preferences.

---

## 10 — QUICK SETTINGS LOCATION TILE

Finish and physically validate the actual graphical Quick Settings location tile.

Requirements:

- Clearly visible location icon.
- Authoritative ON/OFF state.
- Tap toggles master location.
- OFF disables all location sources.
- ON restores subordinate preferences.
- Settings and Quick Settings remain synchronized.
- Long-press opens Location Settings.
- Long-press does not accidentally toggle location.
- Correct behavior after suspend and reboot.

Open the actual graphical Quick Settings interface.

Physically demonstrate its behavior.

Verify actual backend enforcement.

A cosmetic toggle is not acceptance.

---

## 11 — NUXEL MAPS

Deploy and open the actual Nuxel Maps application on the handset.

Activate its actual Locate button.

Verify:

- Genuine satellite-derived position.
- Correct map marker.
- Accuracy circle.
- Source indication.
- Freshness.
- Continuous position updates.
- Recenter behavior.
- Searching state.
- No-fix state.
- Permission denied state.
- Master OFF behavior.
- Permission revocation.
- Recovery after location is re-enabled.
- Offline cached map rendering.

Preserve existing Maps master-policy corrections.

Applications must never silently enable master location.

Keep map tile networking independent of internet-based positioning.

Preserve ordinary map browsing when location is disabled.

Run existing Maps and geolocation regression suites.

Physically open the application and demonstrate genuine functionality.

---

## 12 — GNOME MAPS

Install and physically validate genuine GNOME Maps.

Prefer `org.gnome.Maps` through supported Nuxel Flatpak infrastructure on aarch64.

Otherwise use a supported native package.

Only substitute another genuine independent GeoClue-compatible Maps application if GNOME Maps cannot reasonably be supported.

Ensure:

- Working launcher entry.
- Normal graphical startup.
- Standard location authorization.
- Same genuine physical GNSS position as Nuxel Maps.
- Correct marker and accuracy.
- Concurrent operation with Nuxel Maps.
- Master OFF enforcement.
- Source restrictions.
- Permission revocation.
- Recovery after provider restart.
- Persistence across reboot.

Open the actual third-party application.

Demonstrate genuine location functionality.

A diagnostic client is not third-party application acceptance.

Do not bypass standard application permissions.

---

## 13 — NUXEL WEATHER

Preserve and deploy the latest validated Weather improvements.

Complete genuine current-location integration.

Use authorized GNSS coordinates to obtain the correct forecast.

Verify:

- Actual current-location action.
- Correct location.
- Correct forecast request.
- No silent IP-based location fallback in GNSS-only mode.
- Master OFF behavior.
- Permission revocation.
- Acquisition lease release.
- Searching and unavailable states.
- Honest offline behavior.
- Stale forecast handling.
- Cached coordinate freshness.

Forecast networking must remain independent of internet-based positioning.

Manual city selection must remain available when location is disabled.

Do not fabricate weather or location data.

Physically open Nuxel Weather and demonstrate current-location functionality.

**APPLICATION BAM requires genuine live acceptance of Nuxel Maps, an independent third-party Maps application and Nuxel Weather.**

---

## 14 — COMPLETE PRIVACY ACCEPTANCE MATRIX

Physically validate:

- Master OFF.
- GNSS-only with assistance OFF.
- GNSS-only with supported assistance ON.
- Network-only.
- Combined positioning.
- Both positioning sources disabled.
- Master OFF during active acquisition.
- Assistance disabled during an assistance transaction.
- Permission denied.
- Permission granted.
- Permission revoked during acquisition.
- Concurrent authorized and unauthorized applications.
- Re-enabling location with preserved preferences.
- Manual map browsing with location disabled.
- Manual Weather city selection with location disabled.

Verify actual backend behavior and network activity.

Distinguish:

- Network positioning traffic.
- GNSS assistance traffic.
- Map tile traffic.
- Weather forecast traffic.
- Unrelated application internet traffic.

Verify that revocation prevents future unauthorized delivery and invalidates provider-side stale results.

Do not claim revocation can erase coordinates already received by an application.

Do not merely inspect UI switches.

---

## 15 — EVERYTHING MUST BE PERSISTENT

Ensure production behavior survives:

- Application restart.
- Native provider restart.
- Shared bridge restart.
- GeoClue restart.
- Shell restart.
- Suspend and resume.
- Complete handset reboot.
- Package reinstall and upgrade.

Persist:

- Master location state.
- GNSS preference.
- Network positioning preference.
- A-GNSS preference.
- Supported advanced assistance preferences.
- Per-app permissions.
- Installed applications.
- Launcher entries.
- Provider configuration.
- Service configuration.
- Required kernel changes.
- Settings integration.
- Quick Settings integration.

Verify correct boot ordering.

The handset must not enable location during boot when saved master state is OFF.

Perform an actual controlled reboot when coordinated with parallel agents and recovery is available.

Repeat physical acquisition and application acceptance after reboot.

Temporary scripts and manually started daemons do not constitute production persistence.

---

## 16 — PERFORMANCE AND HARDWARE REGRESSION

Measure actual:

- Satellite visibility.
- Satellite signal strength.
- Satellites used.
- Cold TTFF.
- Warm TTFF.
- Position accuracy.
- Position update frequency.
- Reacquisition.
- Sustained acquisition stability.
- CPU idle utilization.
- CPU acquisition utilization.
- Memory utilization.
- Thermal behavior.
- Battery behavior.
- MCU reset counts.

Historical performance targets:

- Cold TTFF within 300 seconds.
- Warm TTFF within 60 seconds.
- Accuracy within 50 metres where reception permits.

Report measured results, not target values as achievements.

Preserve and regression-test:

- Accelerometer.
- Gyroscope.
- Auto-rotation.
- Shared SSP MCU.
- Existing camera functionality.
- Parallel camera mission improvements.
- Fingerprint functionality.
- Wi-Fi.
- Cellular networking.
- Calls and SMS.
- Audio.
- NFC.
- Suspend/resume.
- Boot stability.
- SSH and ZeroTier.

Preserve Onyx's adaptive polling and low idle CPU improvements.

Do not leave the MCU in a recovery storm.

Run all applicable regression suites.

---

## 17 — PRODUCTION PACKAGING

Integrate all completed work into durable Nuxel-native packaging.

Verify:

- Kernel patch inclusion.
- Root filesystem build integration.
- Service installation.
- Systemd ordering.
- Default configuration.
- Native provider integration.
- GeoClue integration.
- Flatpak integration.
- Permissions.
- Settings assets.
- Quick Settings assets.
- Application integration.
- Weather assets.
- Upgrade behavior.
- Rollback behavior.

Preserve and extend the latest rootfs verifier improvements.

Remove temporary diagnostic overrides and experimental startup paths.

Preserve useful evidence without committing private coordinates, credentials, proprietary vendor binaries or unnecessary host-specific artifacts.

Update:

- Original acceptance matrix.
- Current-state document.
- Implementation ledger.
- Hardware documentation.
- Privacy documentation.
- Deployment documentation.
- Rollback documentation.

Commit and push validated scoped changes to `cs/pwn-gnss-final`.

Do not merge into main or publish a release.

---

## 18 — ABSOLUTE CONTINUOUS EXECUTION CONTRACT

Your execution loop is:

**OBSERVE → ANALYZE → IMPLEMENT → BUILD → DEPLOY → PHYSICALLY TEST → CORRECT → VALIDATE → NEXT UNFINISHED GATE.**

Use tools to execute rather than repeatedly narrating intentions.

Do not spend context restating the mission.

Do not repeat unchanged failed experiments.

Do not discard previous validated implementations.

Do not voluntarily stop after:

- Another hypothesis.
- Another disassembly report.
- Another instrumentation patch.
- Another successful regression suite.
- Another undeployed implementation.
- Another successful firmware response.
- Another failed experiment with an actionable next step.
- E26 completion.
- Transport stabilization.
- Receiver initialization.
- First satellite visibility.
- First genuine position.
- First working Maps application.
- Settings implementation without backend enforcement.
- Functionality without reboot persistence.
- A useful Git checkpoint.

**A CHECKPOINT IS FOR PRESERVING PROGRESS, NOT ENDING EXECUTION.**

If an experiment fails, determine why.

If implementation is incorrect, correct it.

If deployment fails, repair deployment.

If a test fails, diagnose and resolve it.

If a regression appears, fix it.

If a service fails, recover it.

If a hardware interaction is temporarily blocked, finish independent tasks and return to it.

If context pressure increases, maintain a concise durable execution ledger and continue using available session mechanisms.

Avoid unnecessary large rebuilds.

Do not invent an external blocker.

Do not conceal failures.

Do not claim completion without evidence.

A genuine external execution limit, unavailable hardware, insufficient physical satellite reception or necessary owner interaction may prevent completion.

Only in those circumstances:

1. Finish all independently executable work.
2. Leave the handset healthy and recoverable.
3. Preserve exact evidence and deployed hashes.
4. Commit and push validated changes.
5. Record the precise remaining blocker.
6. Record the next executable experiment or required owner action.
7. Clearly mark every unpassed acceptance gate.

Do not voluntarily conclude merely because meaningful progress has been made.

---

## 19 — FINAL ACCEPTANCE MATRIX

Every applicable gate must PASS with actual evidence.

- [ ] E26 execution integrity verified.
- [ ] Sustained native transport.
- [ ] RPC-24 failure resolved under representative receiver startup traffic.
- [ ] Stable shared sensor MCU.
- [ ] Correct navigation transaction lifecycle.
- [ ] Genuine BRI initialization.
- [ ] Genuine MEIF initialization.
- [ ] Genuine ASIC initialization.
- [ ] Genuine receiver application activation.
- [ ] Genuine satellite first light.
- [ ] Genuine satellite measurements.
- [ ] Genuine standalone satellite-derived position.
- [ ] Continuous position updates.
- [ ] Cold and warm acquisition.
- [ ] Signal-loss recovery.
- [ ] Native production provider.
- [ ] GeoClue integration.
- [ ] Flatpak location integration.
- [ ] Nuxel Maps.
- [ ] GNOME Maps or justified independent alternative.
- [ ] Nuxel Weather.
- [ ] Master location switch.
- [ ] Independent GNSS switch.
- [ ] Independent network-location switch.
- [ ] Functional supported A-GNSS controls.
- [ ] Supported advanced assistance configuration.
- [ ] Quick Settings.
- [ ] Per-app permissions.
- [ ] Immediate revocation.
- [ ] Privacy enforcement.
- [ ] Persistent configuration.
- [ ] Suspend/resume.
- [ ] Actual reboot acceptance.
- [ ] Hardware regression acceptance.
- [ ] Production packaging.
- [ ] Final committed and pushed implementation.
- [ ] Zero Android userspace dependencies.

Distinguish PASS, FAIL, BLOCKED, UNSUPPORTED and UNTESTED.

Unsupported optional mechanisms must be explicitly justified.

Core GNSS functionality cannot be marked unsupported to bypass acceptance.

Do not count offline unit tests as physical hardware acceptance.

Do not count network-derived positioning as GNSS acceptance.

Only after all applicable gates pass may you declare:

**NUXEL_NATIVE_GNSS_FULLY_FUNCTIONAL**

---

## FINAL EXECUTION ORDER

RECOVER DEEPSEEK'S EXACT CHECKPOINT.

VERIFY AND EXECUTE E26.

ELIMINATE THE RPC-24 BLOQQAH.

FINISH THE NAVIGATION HANDSHAKE.

SYNCHRONIZE MEIF.

INITIALIZE THE RECEIVER.

WAKE THE SATELLITES.

OBTAIN THE REAL FIX.

PUT THE PENGUIN ON THE MAP.

FINISH NUXEL MAPS.

FINISH GNOME MAPS.

FINISH NUXEL WEATHER.

FINISH GRAPHENEOS-INSPIRED LOCATION PRIVACY.

MAKE EVERYTHING PERSISTENT.

VALIDATE THE PHYSICAL HANDSET.

COMMIT AND PUSH.

NO HALF-ASSING.

NO CHECKPOINT-ONLY FINISHES.

NO VOLUNTARY PREMATURE STOPPING.

**ONE PENGUIN. ONE RECEIVER. ONE MISSION.**

**ONYX OPENED THE DOOR. SOLARFLARE STABILIZED THE TRANSPORT. DEEPSEEK DECODED THE HANDSHAKE. NOW FINISH THE BLOODY JOB.**

**VIVA LA BAMELLITE.**

**BNE BNE BOOMIN' TOTAL SATELLITE BAMAGEDDON.**

**BEGIN EXECUTION IMMEDIATELY.**
