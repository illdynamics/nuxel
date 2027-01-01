# OPERATION XXXIV — NUXEL GNSS ABSOLUTE COMPLETION

## EXECUTION DIRECTIVE

ACTION ONLY. CONTINUOUS EXECUTION. FULL IMPLEMENTATION.
ROOT-CAUSE FIXES. LIVE HARDWARE VALIDATION. COMPLETE INTEGRATION.

You are responsible for completing the entire native Nuxel GNSS
and location stack on the Samsung Galaxy S10+.

This mission continues directly from Operation XXXIII, session 2.

You own every remaining engineering problem encountered within
this mission.

Investigate it.
Understand it.
Fix it.
Build it.
Deploy it.
Exercise it.
Verify it.
Continue immediately.

Do not voluntarily terminate while another meaningful executable
action exists.

A discovery is an intermediate milestone.
A successful compilation is an intermediate milestone.
A commit is an intermediate milestone.
A deployment is an intermediate milestone.
A working receiver is an intermediate milestone.

The objective is a fully functional, persistent, production-ready
location experience across the entire operating system.

## 01 — OWNER AUTHORIZATION

The owner explicitly authorizes all necessary operations within
this mission, including:

- Source modifications and architectural corrections.
- Native protocol analysis and implementation.
- Kernel and device-tree modifications when required.
- Building and installing runtime dependencies.
- Incremental and complete builds where technically justified.
- Root SSH and ADB operations.
- Service installation, replacement and restart.
- Shared SSP bridge modifications with regression protection.
- Live GNSS receiver initialization and acquisition.
- Reversible hardware power sequencing through verified interfaces.
- Deployment of corrected binaries and configurations.
- Normal reboots and recovery reboots.
- Entering TWRP when necessary.
- Flashing verified compatible boot images when required.
- Restoring known-good images following boot failure.
- Application installation, repair and configuration.
- Settings and Quick Settings implementation.
- Automated UI interaction and functional testing.
- Git commits and pushes to the dedicated feature branch.

Do not request redundant owner approval for these operations.

Preserve unrelated owner data, encryption, device identity,
calibration, persistent radio storage and unrelated project work.

Do not factory reset, erase user data, overwrite EFS, modify
bootloader firmware or weaken platform security.

## 02 — TARGET AND WORKSPACE

Worktree:
~/x/nuxel-pwn-gnss-final

Branch:
cs/pwn-gnss-final

Pull request:
#127

Target:
Samsung Galaxy S10+
SM-G975F
beyond2lte
Exynos 9820
Hardware revision 26

Previously observed handset:
root@10.11.12.99

Discover and verify current connectivity and identity.

Read the latest versions of:

- pwn-gnss-final-current-state.md
- pwn-gnss-final-implementation-plan.md
- PWN-GNSS-TRANSACTION-SERIALIZER.md
- Relevant execution ledgers
- Relevant native GNSS and SSP source
- Latest branch commits
- Available Operation XXXIII evidence

Reconcile documentation against deployed binaries, running
processes, live firmware and actual source.

Preserve completed work.

Do not restart solved investigations from scratch.

## 03 — EXACT INHERITED CHECKPOINT

Operation XXXIII session 2 established:

- Native SSP bridge operational after restart.
- Firmware loaded with WHOAMI 0x55.
- Shared sensor infrastructure operational.
- Camera infrastructure previously verified.
- Transaction builder vtable recovered at 0x79e530.
- SendTransaction transport chain recovered.
- AddMethodData wire encoding recovered.
- Five-bit method identifiers.
- Eleven-bit payload lengths.
- Native records_to_wire implementation added.
- Incorrect records_to_dac envelope usage corrected.
- 904-byte common-parameters record now representable.
- NV-RAM request routed through a distinct lower-layer transport.
- Bri_RequestNvRamWord7 uses [this+136].vtable[+40].
- MEIF transport uses cb_obj.vtable[+24].
- 121 native GNSS tests passing.
- SSP runtime checks passing.

Relevant commits include:

87566a7e
95c9f84a
f2cddbf9
4adbf613
ed44fe63

Verify actual HEAD before continuing.

Outstanding evidence:

- No genuine correlated RPC-30/31 application response.
- No verified live execution of the corrected initialization.
- No verified satellite observation.
- No genuine satellite-derived coordinates.
- No complete end-to-end application qualification.
- No complete reboot-persistence qualification.

The previous session stopped immediately before live integration.

CONTINUE FROM THAT EXACT POINT.

## 04 — FIRST PRIORITY: EXECUTE THE RECOVERED PROTOCOL

Immediately implement and deploy the remaining native
initialization path through the existing shared transport owner.

The expected sequence to validate is:

1. Establish verified firmware and transport readiness.
2. Execute the genuine NV-RAM subtype query.
3. Resolve the real RF configuration from the response.
4. Execute SetAsicParams.
5. Serialize common parameters using records_to_wire.
6. Construct the correct 0x8002 envelope.
7. Initialize the appropriate RF configuration.
8. Initialize satellite acquisition configuration.
9. Execute the appropriate version/status transaction.
10. Capture and decode genuine application responses.
11. Continue into live acquisition.

Validate ordering, dependencies, transaction boundaries and
response semantics against matched implementation evidence.

Do not blindly assume the sequence is complete.

The existing bare gcm_get_version transport probe is insufficient.

Replace incomplete initialization behavior with the genuine
production initialization lifecycle.

Capture timestamped TX/RX evidence with transaction identifiers,
message types, lengths, checksums and decoded responses.

Distinguish:

- Transport acknowledgement.
- Firmware command acceptance.
- Application-layer response.
- Receiver initialization.
- Satellite acquisition.
- Valid position solution.

Never promote one into another without evidence.

## 05 — RESOLVE EVERY PROTOCOL BLOCKER

If any transaction fails, investigate and correct its root cause.

Inspect as necessary:

- Transaction boundaries.
- Bit ordering and alignment.
- Length units.
- Header fields.
- Endianness.
- Sequence identifiers.
- Fragmentation and reassembly.
- Packet-manager behavior.
- Callback registration.
- RPC channel routing.
- Firmware response dispatch.
- Transport synchronization.
- Receiver object lifecycle.
- Completion callbacks.
- Initialization dependencies.
- Configuration record ordering.
- RF subtype selection.
- Oscillator and timing configuration.
- Firmware-specific implementation differences.

Resolve the outstanding acquisition harness failure involving
packet-manager initialization and vector growth where useful.

Recover the complete 271-record capture for byte-level comparison
if necessary to diagnose live behavior.

Do not allow optional offline confirmation work to indefinitely
delay a justified live test.

If the live receiver returns only transport ACKs, determine why
the application layer remains silent and correct it.

Every failed attempt must produce evidence that changes or
narrows the next experiment.

Do not repeatedly transmit unchanged failing sequences.

Do not guess calibration values or fabricate firmware responses.

## 06 — LIVE SATELLITE ACQUISITION

After successful initialization, implement and validate:

- Receiver start.
- Receiver stop.
- Acquisition cancellation.
- Acquisition restart.
- Satellite search.
- Satellite visibility.
- Satellite identifiers.
- Constellation identification where supported.
- Signal strength and C/N0.
- Tracking state.
- Navigation data.
- Satellite measurements.
- Receiver time.
- Ephemeris handling.
- Position calculation.
- Accuracy estimation.
- Altitude.
- Speed.
- Bearing.
- Fix validity.
- Fix freshness.
- Loss and reacquisition of signal.

Use genuine receiver solutions or validated native calculations
from genuine live receiver measurements.

Support the actual capabilities of the installed hardware.

Attempt acquisition in the current physical environment first.

Use legitimate assistance when enabled.

Investigate hardware and software causes of failure before
attributing missing signals to indoor conditions.

If open-sky exposure is physically necessary, finish every
independent implementation and verification task first.

Then provide one concise physical instruction, maintain the
monitoring session and resume automatically when possible.

Never invent a satellite fix to satisfy an acceptance gate.

## 07 — NATIVE LINUX ARCHITECTURE

The finished Nuxel implementation must retain:

- Zero Android userspace dependencies.
- No Android HAL runtime.
- No Bionic runtime dependency.
- No Android gpsd production dependency.
- No compatibility container.
- No replay-based production provider.
- No synthetic satellite coordinates.
- No hardcoded owner location.

Matched vendor artifacts may be used for legitimate offline
analysis of protocol behavior.

Implement production functionality natively in Linux.

Integrate through the existing shared SSP ownership model.

Do not introduce a competing transport reader that breaks
sensors, rotation or other shared hardware.

## 08 — COMPLETE THE LOCATION PROVIDER

Implement and verify the complete path from physical receiver
to application consumers.

Cover:

- Native GNSS daemon.
- Shared SSP transport.
- Receiver lifecycle.
- Location provider.
- GeoClue integration.
- D-Bus interfaces.
- Nuxel Bridge.
- Application permissions.
- Location acquisition leases.
- Concurrent clients.
- Background behavior.
- Timeout handling.
- Cancellation.
- Service recovery.
- Power management.
- Suspend and resume.

Ensure receiver activity stops when no authorized consumers
require it.

Provide accurate source attribution.

A Wi-Fi, cellular or IP-derived position must never be reported
as a satellite-derived position.

Reject stale, invalid and fabricated solutions.

## 09 — GRAPHENEOS-INSPIRED LOCATION CONFIGURATION

Audit all existing Nuxel location settings and the relevant
GrapheneOS-inspired configuration requirements.

Inspect the actual implementation and available reference
material to identify every intended option.

Complete all applicable controls, including:

- Standalone GNSS.
- Assisted GNSS.
- Internet-backed location.
- Wi-Fi positioning.
- Cellular positioning.
- Network location provider selection.
- SUPL configuration where supported.
- Assistance data and predictive satellite data.
- Assistance server selection where applicable.
- Privacy-preserving provider options.
- Application-specific permissions.
- Precise and approximate location where supported.

Identify the intended fourth location configuration option
from the repository and historical requirements.

Do not invent a meaningless fourth checkbox.

Every exposed control must have a functional backend.

No decorative settings.
No disconnected checkboxes.
No silently ignored configuration.
No misleading provider descriptions.

Persist selections across service restarts and reboots.

Respect privacy choices during acquisition, background operation
and assistance downloads.

Verify standalone GNSS can operate without internet-backed
location being enabled.

Verify assisted GNSS cannot silently enable an unauthorized
network positioning provider.

## 10 — QUICK SETTINGS MASTER SWITCH

THIS IS A HARD PRODUCT REQUIREMENT.

The GPS/Location Quick Settings tile is the global master switch
for all Nuxel-managed location functionality.

### MASTER OFF

Immediately disable:

- GNSS acquisition.
- Assisted GNSS activity.
- Internet positioning.
- Wi-Fi positioning.
- Cellular positioning.
- IP geolocation through system providers.
- Assistance downloads.
- Background location acquisition.
- Active location leases.
- Pending requests.
- Location subscriptions.
- Location delivery to applications.
- Access to cached coordinates through location APIs.

Revoke ongoing access immediately.

Prevent applications from reactivating location while the master
switch is disabled.

Ensure alternative system provider paths cannot bypass it.

Do not disable ordinary Wi-Fi, mobile data, Bluetooth or internet
connectivity simply to enforce location policy.

Distinguish system-controlled location services from independent
IP inference by external websites. Document any unavoidable
boundary honestly.

### MASTER ON

Restore only the location methods explicitly selected in Settings.

Preserve the previous user configuration.

Do not silently enable every location method.

If no location method is selected, communicate that state clearly.

### SYNCHRONIZATION

The following must reflect one authoritative policy:

- Quick Settings tile.
- Location Settings.
- Native provider.
- Nuxel Bridge.
- GeoClue.
- Application permission layer.
- Active acquisition state.

Verify toggling immediately affects real backend activity.

Test repeated switching, active applications, concurrent requests,
service restarts, suspend/resume and reboot.

Verify master OFF survives reboot without a temporary location
activation during startup.

## 11 — APPLICATION COMPLETION

Install, repair, configure and validate:

1. Nuxel Maps.
2. GNOME Maps.
3. Nuxel Weather.
4. Nuxel Settings.
5. Relevant third-party location consumers.

Resolve encountered issues involving:

- Package installation.
- Repository errors.
- Flatpak configuration.
- Portals.
- D-Bus permissions.
- Missing dependencies.
- Launcher icons.
- Desktop entries.
- Sandbox integration.
- Application startup.
- Map rendering.
- Location requests.
- Permission dialogs.
- Position markers.
- Accuracy circles.
- Live tracking.
- Recentering.
- Location updates.
- Revocation.
- Error presentation.

Exercise the actual graphical applications on the handset.

Verify visible behavior using available UI automation,
screenshots, accessibility tooling and backend evidence.

A successful API call alone does not establish application
completion.

Nuxel Maps and GNOME Maps must display genuine current positions
when authorized.

Weather must obtain the authorized location and retrieve the
appropriate forecast.

All must respect the master switch and source configuration.

## 12 — BUILD, DEPLOYMENT AND FLASHING

Prefer incremental builds and userspace deployment whenever
sufficient.

If a kernel modification is genuinely required, implement it,
build it and deploy it within this mission.

The owner authorizes recovery reboot and TWRP flashing.

Before flashing:

- Verify target model and hardware identity.
- Verify current partition mapping dynamically.
- Verify sufficient battery and stable connectivity.
- Preserve the exact currently working boot image.
- Store a verified rollback copy outside the handset.
- Verify the candidate build and image integrity.
- Preserve current camera, CMA, sensors, networking and other
  unrelated working kernel changes.
- Ensure no conflicting hardware deployment is in progress.

Never assume an old partition mapping remains correct.

Explicitly distinguish:

- Running Nuxel.
- TWRP recovery.
- Samsung Download Mode.
- Bootloader state.
- Disconnected device.
- Bootloop.

A recovery reboot command does not prove recovery was entered.

Confirm TWRP identity before using the recovery deployment path.

If Download Mode appears unexpectedly, detect it and follow
the appropriate verified recovery procedure.

Do not blindly issue recovery commands into Download Mode.

After flashing:

- Verify write completion and readback where available.
- Reboot.
- Wait for actual operating-system readiness.
- Reconnect.
- Verify running kernel identity.
- Verify deployed functionality.
- Verify unrelated subsystem health.

If boot fails, recover the known-good state, diagnose the
failure, correct the candidate and continue.

Do not repeatedly flash an unchanged failed image.

## 13 — REGRESSION PROTECTION

Protect existing working functionality, including:

- Camera infrastructure and camera applications.
- Existing CMA configuration.
- Fingerprint infrastructure.
- Sensors and auto-rotation.
- NFC.
- Mobile networking.
- Telephony.
- Audio.
- Wi-Fi.
- Bluetooth.
- ZeroTier.
- SSH connectivity.
- Display and graphics.
- Charging.
- Suspend and resume.

Coordinate shared hardware ownership.

Preserve unrelated changes from other active feature branches
and deployed work.

Do not overwrite a newer working kernel with an older GNSS-only
build.

Fix any regression introduced by this mission immediately.

## 14 — MANDATORY ACCEPTANCE MATRIX

Maintain PASS, FAIL, BLOCKED or UNTESTED for every item.

A01  Correct native transaction serialization.
A02  Genuine NV-RAM RF subtype response.
A03  Correct ASIC and RF initialization.
A04  Genuine correlated application-layer response.
A05  Live satellite acquisition.
A06  Genuine satellite observations.
A07  Valid satellite-derived coordinates.
A08  Repeated fresh position updates.
A09  Standalone GNSS without network positioning.
A10  Assisted GNSS with verified assistance behavior.
A11  Internet-backed location independently working.
A12  Correct source attribution.
A13  GeoClue integration.
A14  Nuxel Bridge integration.
A15  Per-application permissions and revocation.
A16  Quick Settings master OFF enforcement.
A17  Quick Settings master ON restoration.
A18  Location Settings persistence.
A19  GrapheneOS-inspired controls verified.
A20  Nuxel Maps live location.
A21  GNOME Maps live location.
A22  Weather location integration.
A23  Concurrent application requests.
A24  Receiver cancellation and restart.
A25  Cold acquisition.
A26  Warm acquisition.
A27  Signal loss and reacquisition.
A28  Physical movement tracking.
A29  Suspend and resume.
A30  Service restart recovery.
A31  Normal reboot persistence.
A32  Master OFF reboot privacy.
A33  Receiver idle power management.
A34  Shared SSP and sensor regression checks.
A35  Camera and unrelated subsystem regression checks.
A36  Production packaging and reproducible installation.

Each PASS requires supporting evidence appropriate to that gate.

Unit tests establish software behavior.
Hardware gates require genuine hardware evidence.
Application gates require actual application behavior.
Persistence gates require real restart or reboot tests.

A blocked or untested gate is not a pass.

## 15 — CONTINUOUS EXECUTION RULE

Follow this loop throughout the mission:

OBSERVE
DIAGNOSE
IMPLEMENT
BUILD
DEPLOY
EXECUTE
CAPTURE
VERIFY
CONTINUE

When you discover the next required action, perform it.

Do not terminate with statements such as:

- The next session should implement this.
- The next step is now precisely identified.
- This is ready for live deployment.
- The remaining work is well understood.
- I have prepared a handoff.
- I have completed a productive session.
- The next mission can perform the hardware test.

If the action can be performed now, perform it now.

Documentation, commits, pushes and progress reports must happen
during execution without replacing execution.

If a particular approach fails, investigate another legitimate
approach.

If hardware access disappears, automatically attempt reconnection
and continue independent work while recovering access.

If external physical intervention becomes unavoidable, provide
the smallest precise instruction required and continue all
remaining independent work.

Respect genuine platform limits and technical safety boundaries.

Never conceal incomplete work.

## 16 — PROGRESS REPORTING

Provide concise progress updates at meaningful milestones.

Include:

- Current subsystem.
- Actual discovery.
- Implemented correction.
- Deployment status.
- Live hardware result.
- Acceptance gates passed.
- Outstanding blockers.
- Immediate action being executed.

Report engineering progress separately from verified functional
completion.

Calculate verified acceptance progress using passed gates out
of 36.

Do not inflate completion percentages based on code volume,
token expenditure or confidence.

Maintain the BAM-o-meter with evidence.

Announce major breakthroughs immediately, especially:

BAM 1 — First genuine application-layer receiver response.
BAM 2 — Successful receiver initialization.
BAM 3 — First genuine satellite observations.
BAM 4 — First genuine satellite-derived position.
BAM 5 — Live native application integration.
BAM 6 — Verified global location privacy enforcement.
FULL BAM — Complete persistent production functionality.

Continue working after each announcement.

## 17 — FINAL COMPLETION

Before declaring completion:

- Execute the full relevant regression suite.
- Validate deployed production binaries.
- Remove temporary diagnostic overrides.
- Remove experimental production shortcuts.
- Verify automatic startup.
- Verify clean shutdown.
- Verify reboot persistence.
- Verify location master switch behavior.
- Verify applications visibly working.
- Record reproducible deployment instructions.
- Update current-state documentation.
- Update implementation plan.
- Update execution ledger.
- Commit and push completed work to cs/pwn-gnss-final.
- Update PR #127 with accurate evidence.

Provide the final acceptance matrix, deployed versions,
commit hashes, rollback information and measured acquisition
results.

Redact personal coordinates and sensitive identifiers from
published evidence.

Declare FULL BAM only when every required acceptance gate has
genuinely passed.

## START IMMEDIATELY

Verify the current checkout and handset.

Integrate the recovered native initialization sequence.

Deploy the corrected implementation.

Execute the first genuine live receiver transaction.

Resolve whatever happens next.

Continue through satellite acquisition, positioning, providers,
applications, settings, privacy enforcement and reboot validation.

You have authorization.

You have the existing implementation.

You have the recovered protocol.

You have the hardware target.

GO FINISH NUXEL GNSS.
