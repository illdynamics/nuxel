# OPERATION PWN GNSS FINAL — TOTAL BLOQQAHGEDDON: FIRST CONTACT

## FROM CURRENT STATE TO 100% FUNCTIONAL NATIVE GNSS

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: #127

Worktree: `~/x/nuxel-pwn-gnss-final`

Last reported checkpoint:

`0a65b8b2e5e597dbec6b2ff190f69df85eb5ac54`

Device: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820.

GNSS silicon: BCM47752KUB1G.

ASIC ID: `0x004775B0`.

SSH:

```bash
ssh -i ~/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes root@10.11.12.99
```

## 0. MISSION DIRECTIVE

Complete the entire native GNSS implementation from the actual current state to 100% functional, deployed, live-tested and persistent GNSS positioning.

This mission supersedes the previous preparation-only mission.

**The owner authorizes genuine indoor and outdoor satellite acquisition during this session.**

Do not terminate after completing offline implementation or deployment.

Do not terminate after receiving an acquisition ACK.

Do not terminate after receiving the first satellite measurements.

Continue through genuine native position calculation, GeoClue integration, GNOME Maps, Nuxel Maps, Settings, Quick Settings and reboot persistence.

The owner is available for physical interaction when required.

Start testing indoors near an open window. Going outside is a fallback, not a mandatory prerequisite.

ZERO Android userspace dependencies in production.

Action only. No unnecessary research reports. Implement, test, deploy, diagnose, fix and repeat until the acceptance criteria are satisfied or a genuine blocker requires owner intervention.

## 1. RECONCILE THE ACTUAL CURRENT STATE

Inspect actual local HEAD, remote HEAD, working tree and PR #127.

Preserve all newer work.

Read the relevant concluding sections of:

- `gnss-final6-run.log`
- `gnss-final6.md`
- `docs/hardware/gps/PWN-GNSS-SESSION-XXII-OUTDOOR-READINESS.md`
- `docs/hardware/gps/PWN-GNSS-OUTDOOR-TEST-HANDOFF.md`
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- `docs/hardware/gps/PWN-GNSS-TRANSACTION-SERIALIZER.md`
- `docs/hardware/gps/PWN-GNSS-MEIF-MEASUREMENT-MSG.md`
- `docs/hardware/gps/PWN-GNSS-NATIVE-NAVIGATION-ENGINE.md`
- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`

If newer Session XXIII work exists, incorporate it immediately.

Previously reported state:

- Overall GNSS completion approximately 90%.
- Acquisition preparation approximately 94%.
- Native acquisition lifecycle implemented.
- ACK/NACK handling offline tested.
- Start/stop lifecycle implemented, production payload incomplete.
- Cancellation and timeout implemented.
- Shared-owner GNSS lease implemented.
- Updated SSP bridge deployed.
- Native GNSS components deployed.
- Outdoor acquisition runner installed.
- Installed/running binary parity previously verified.
- MCU firmware previously healthy.
- Accelerometer and gyroscope previously healthy.
- Exactly one ttyBCM owner previously verified.
- 266 regression tests passed, plus additional suites.
- Production RF normalization established.
- Receiver parameter object graph boundary localized.
- Three major protocol-level implementation blockers remain.

Treat these as previous-session evidence, not proof of the current live handset state.

Do not repeat solved investigations.

Do not rebuild working infrastructure unnecessarily.

## 2. DESTROY THE TRIPLE BLOQQAHGEDDON

### BLOQQER A — COMMON, SEARCH AND TRACKING PARAMETERS

Recover the exact mandatory production receiver parameter payloads.

Resume directly from the previously localized concrete accessor and object storage.

Investigate:

- `GlMeReceiverParametersIfc`
- `GlMeRxParams`
- Common parameter accessors.
- Search parameter accessors.
- Tracking parameter accessors.
- Binning and acquisition-channel configuration.
- Actual transaction builders and RPC encoders.

Use the existing corrected ARM64 reference execution harness.

Prioritize:

- Actual constructor writes.
- Concrete object storage.
- Production configuration initialization.
- Accessor return semantics.
- Direct encoder execution.
- Matched production captures.
- Independently verified data tables.

Do not waste the entire session reconstructing the complete vendor C++ object graph if the required production fields and serializers can be independently recovered.

Establish actual production values, field widths, signedness, bit packing, byte ordering, message identifiers, payload lengths and transaction placement.

Distinguish mandatory initial acquisition parameters from optional later tracking parameters.

Implement native serializers.

Verify byte-for-byte equivalence against independent reference evidence.

Emit:

`BAM-PARAMS: PRODUCTION RECEIVER PARAMETERS VERIFIED`

### BLOQQER B — CNTIN

Recover the exact production CNTIN timing configuration and wire representation.

Preserve previously established configuration:

- ASIC identity: `0x4775b0`.
- Receiver clock: 49,152,000 Hz.
- Maximum satellite capacity: 70.
- Maximum carrier capacity: 3.

Trace actual timing initialization, configuration accessors, receiver/sample clock dependencies, transaction builders and RPC encoders.

Resolve the actual role of `bri_wait4asic_ready`.

Determine which fields are static and which genuinely depend on live firmware state.

Implement supported runtime retrieval where required.

Do not invent timing constants.

Verify exact native/reference payload equivalence and transaction ordering.

Emit:

`BAM-CNTIN: PRODUCTION TIMING CONFIGURATION VERIFIED`

### BLOQQER C — RF CALIBRATION

Recover the exact mandatory production RF initialization and calibration payloads.

Preserve previously verified configuration:

- Original RF enum: `0x23`.
- Effective Pike RF enum: `0x22`.
- Frequency plan: `0x2f`.

Do not repeat RF normalization research unless contradicted by new evidence.

Recover:

- Mandatory RF initialization commands.
- Board-specific calibration values.
- External LNA dependencies.
- ASIC-specific calibration requirements.
- Calibration ordering.
- Required receiver responses.
- Exact wire serialization.
- Supported runtime calibration retrieval, if necessary.

Do not invent calibration values.

Do not copy values from unrelated hardware.

Do not modify persistent RF calibration storage.

Implement native serializers and verify independent reference equivalence.

Emit:

`BAM-RFCAL: PRODUCTION RF CALIBRATION VERIFIED`

When all three genuinely pass:

`TRIPLE BLOQQAHGEDDON DESTROYED`

## 3. COMPLETE THE NATIVE ACQUISITION TRANSACTION

Assemble the complete minimum standalone acquisition transaction using the newly verified payloads and existing infrastructure.

Recover and verify actual ordering for all mandatory:

- Receiver initialization.
- RF initialization.
- Frequency-plan configuration.
- CNTIN configuration.
- RF calibration.
- Satellite initialization.
- Common receiver parameters.
- Search and binning parameters.
- Required tracking parameters.
- Acquisition start.
- Response handling.
- Cancellation.
- Acquisition stop.

The above checklist does not establish wire ordering.

Determine ordering from actual reference evidence.

Reuse the previously verified `rf_set_frequency_plan` and `sat_init` serializers.

For every mandatory command establish:

- RPC method/submethod.
- Message identifier.
- Payload length.
- Field encoding.
- Sequence identifiers.
- Transaction boundaries.
- Expected response.
- Evidence provenance.

Verify complete transaction execution offline.

No speculative commands.

No placeholder payloads.

No fabricated reference buffers.

No arbitrary accessor constants.

Emit:

`BAM-TRANSACTION: COMPLETE NATIVE ACQUISITION TRANSACTION VERIFIED`

## 4. COMPLETE THE ACQUISITION LIFECYCLE

Integrate the verified production transaction with the existing lifecycle and authoritative shared MCU supervisor.

Verify:

- Start transaction.
- ACK/NACK handling.
- Unexpected response handling.
- Partial transaction failure.
- Bounded timeout.
- Stale response rejection.
- Firmware-generation mismatch handling.
- Cancellation.
- Stop transaction.
- Stop response handling.
- Exclusive lease release.
- SSH disconnection cleanup.
- Sensor traffic coexistence.
- Raw MEIF capture.
- Measurement demultiplexing.

Preserve exactly one `/dev/ttyBCM` owner.

Preserve the existing authorization gate:

`/run/nuxel/ssp-06_01/gnss-owner-authorized`

The owner authorizes using the supported acquisition authorization procedure after successful qualification and exclusive hardware coordination.

Do not bypass the gate.

Do not leave stale authorization active.

Do not leave an acquisition process running indefinitely.

Emit:

`BAM-LIFECYCLE: NATIVE ACQUISITION START STOP AND CLEANUP VERIFIED`

## 5. OWNER AUTHORIZATION AND HARDWARE COORDINATION

The owner explicitly authorizes:

- Native GNSS implementation.
- Cross-building.
- Native userspace deployment.
- Updated SSP bridge deployment.
- Updated GNSS provider deployment.
- Updated native helper deployment.
- Updated Settings and Quick Settings integration.
- Updated systemd definitions.
- Targeted service stops and restarts.
- Supported MCU initialization through the authoritative supervisor.
- Supported acquisition authorization.
- Genuine indoor satellite acquisition.
- Genuine outdoor satellite acquisition.
- Bounded acquisition retries.
- Raw receiver frame capture.
- Genuine navigation data capture.
- Native position calculation.
- GNOME Maps and Nuxel Maps testing.
- GPS source-policy testing.
- Controlled normal reboot for final persistence testing.
- Rollback of failed deployment.

Before hardware mutation or acquisition:

- Establish exclusive coordination with all other hardware agents.
- Verify that no conflicting camera, sensor, fingerprint, NFC, audio or shared hardware deployment is underway.
- If exclusive coordination cannot be established, ask the owner to confirm.
- Verify actual boot ID and running kernel.
- Verify actual MCU firmware generation.
- Verify current hardware and service health.
- Prepare checksummed backups and rollback procedures.

Other agents may have changed the kernel or rebooted the handset since Session XXII.

Do not assume previous live evidence remains current.

The following remain unauthorized without separate explicit approval:

- TWRP flashing.
- Boot partition modification.
- Kernel replacement.
- Firmware modification.
- Persistent calibration writes.
- Independent shared power rail manipulation.
- Speculative hardware resets.
- Destructive filesystem operations.

Do not request redundant approval for explicitly authorized operations.

## 6. REGRESSION TEST, CROSS-BUILD AND DEPLOY

Run all applicable existing GNSS, sensor, orientation, location-policy and Maps integration suites.

At minimum:

```bash
pytest -q \
  services/nuxel-orientation/tests \
  services/nuxel-gnss/tests \
  tests/pwnage42000/test_gnss_provider.py \
  tests/pwnage64000/test_gnss_completion.py \
  tests/a72/test_location_provider.py \
  tests/a72/test_location_source_policy.py \
  tests/a72/test_maps_location_integration.py \
  tests/pwnage42000/test_mcu_shared_ownership.py
```

```bash
make -C tools/s10plus/ssp-runtime \
  OUT=/tmp/nuxel-ssp-helpers check
```

```bash
make -C tools/s10plus/ssp-native \
  OUT=/tmp/ssp-offline all check
```

Add regression tests for newly recovered production payloads, complete transaction ordering, lifecycle, authorization, firmware generation, cleanup and measurement decoding.

Cross-build the required native components for the actual handset architecture and ABI.

Deploy the qualified implementation.

Verify:

- Installed artifact checksums.
- Actual running executable parity.
- MCU firmware health.
- Current firmware-generation token.
- Exactly one ttyBCM owner.
- Shared-owner command queue.
- Exclusive GNSS lease functionality.
- Fresh accelerometer samples.
- Fresh gyroscope samples.
- Auto-rotation health.
- Native GNSS provider availability.
- Acquisition runner availability.
- Read-only preflight.
- Complete offline dry-run.
- Authorization enforcement.
- Rollback availability.

If deployment fails, restore the previous working components, diagnose and correct the actual failure.

Emit:

`BAM-DEPLOY: COMPLETE NATIVE GNSS STACK INSTALLED`

`BAM-PREFLIGHT: LIVE HANDSET READY FOR FIRST CONTACT`

Do not stop here.

## 7. FIRST CONTACT — INDOOR ACQUISITION

Once all mandatory acquisition readiness gates pass, notify the owner:

**PHYSICAL ACTION REQUIRED: PLACE THE NUXEL PHONE NEXT TO AN OPEN WINDOW WITH THE BEST POSSIBLE SKY VIEW. KEEP IT STATIONARY, POWERED ON AND CONNECTED TO WI-FI. TELL ME WHEN READY.**

Provide any additional physical requirements derived from the actual runner.

Wait for owner confirmation before starting the reception-dependent test.

Use the existing acquisition runner.

Use the actual supported authorization procedure.

Configure GNSS-only positioning for this test.

Keep Wi-Fi connectivity available for SSH, but disable Wi-Fi/network-based positioning as a location source.

Ensure cached, manually supplied and network-derived positions cannot be mistaken for a genuine GNSS fix.

Start bounded acquisition with continuous evidence capture.

Monitor:

- MCU readiness.
- Firmware generation.
- GNSS lease.
- Actual transmitted commands.
- Actual receiver responses.
- ACK/NACK.
- Receiver acquisition state.
- Raw MEIF traffic.
- Satellite measurements.
- Signal strength.
- Doppler.
- Satellite identifiers.
- Navigation data.
- Ephemeris.
- Receiver timing.
- Sensor health.

Emit only when genuinely observed:

`BAM-ACK: FIRST REAL NATIVE RECEIVER ACQUISITION ACK`

`BAM-FIRST-LIGHT: FIRST GENUINE SATELLITE OBSERVATION`

`BAM-NAVDATA: FIRST GENUINE SATELLITE NAVIGATION DATA`

If the receiver NACKs:

- Capture the exact failing command and response.
- Stop safely.
- Release the lease.
- Diagnose the actual failure.
- Correct the implementation.
- Requalify and redeploy.
- Retry within bounded limits.

If the receiver ACKs but no measurements arrive:

- Verify receiver state.
- Verify acquisition configuration.
- Verify measurement routing.
- Verify raw traffic independently of the decoder.
- Determine whether the problem is reception, receiver configuration or host decoding.

Allow a reasonable cold-start acquisition period, approximately 10–15 minutes if supported by the qualified runner.

Do not interpret poor indoor reception as proof of a protocol defect.

## 8. OUTDOOR FALLBACK — ONLY IF NECESSARY

If indoor reception is insufficient after a properly configured acquisition attempt, stop acquisition safely and tell the owner:

**INDOOR ACQUISITION TEST COMPLETE. PLEASE MOVE THE PHONE TO A LOCATION WITH CLEAR OPEN SKY WHILE MAINTAINING SSH CONNECTIVITY. TELL ME WHEN READY.**

Provide the actual connectivity requirements.

Wait for owner confirmation.

Revalidate live firmware generation, service health, ownership and authorization.

Repeat the bounded acquisition test outdoors.

Capture genuine satellite measurements and navigation data.

Do not force an outdoor test if sufficient genuine satellite reception and positioning have already been demonstrated indoors.

## 9. COMPLETE THE NATIVE MEASUREMENT AND NAVIGATION PIPELINE

Do not stop after first satellite reception.

Use the actual captured receiver frames to resolve remaining live-only measurement semantics.

Previously identified reference locations:

- Measurement listener `0x47ee28`.
- MEIF_DATA_MSG handler `0x47f6d0`.
- MEIF messages `0x000B` and `0x000C`.
- Measurement block types `0x2001`, `0x2002`, `0x2003`.

Verify these against the matched reference artifact.

Complete:

- Receiver epoch reconstruction.
- GPS week and time-of-week.
- Satellite transmit time.
- Receiver clock offset and drift.
- Absolute pseudorange reconstruction.
- Integer code-phase ambiguity resolution.
- Doppler decoding.
- Signal strength decoding.
- Measurement uncertainty.
- Satellite and constellation mapping.
- Navigation data assembly.
- Ephemeris decoding and validation.
- Satellite position calculation.
- Satellite clock corrections.
- Earth rotation correction.
- Applicable atmospheric corrections.
- Multi-epoch reconstruction.
- Native solver input validation.
- Position and velocity solution.
- Horizontal and vertical uncertainty estimation.

The compact 17-bit residual is NOT an absolute pseudorange.

Do not fabricate absolute time, ephemeris, pseudoranges, measurements or coordinates.

Use the existing native navigation engine.

Investigate and correct any remaining solver discrepancies using independent reference calculations, including RTKLIB where applicable.

Require a genuinely observable and mathematically valid solution.

Compare the native position with an independently obtained reference position for validation only.

Do not feed reference coordinates into the native solver to manufacture a successful result.

Verify multiple consecutive genuine position fixes.

Verify timestamps, uncertainty and freshness.

Emit:

`BAM-PSEUDORANGE: GENUINE ABSOLUTE SATELLITE MEASUREMENTS RECONSTRUCTED`

`BAM-SOLVER: NATIVE SATELLITE POSITION SOLUTION VERIFIED`

`FIRST NATIVE GNSS FIX — BAM-A-LAAAAAAAAAM`

## 10. COMPLETE THE PRODUCTION GNSS PROVIDER

Integrate the genuine native position solution into the production Nuxel GNSS provider.

The diagnostic runner must not be required for normal GPS operation.

Normal application location requests must activate the supported native acquisition lifecycle through the authoritative shared MCU owner.

Implement and verify:

- Normal acquisition startup.
- On-demand activation.
- Multiple application consumers.
- Exclusive shared-owner lease.
- Correct measurement processing.
- Fresh position publication.
- Latitude and longitude.
- Altitude where valid.
- Accuracy estimates.
- Speed and heading where valid.
- Timestamp.
- Fix validity.
- Loss-of-fix handling.
- Stale-position rejection.
- Application disconnection cleanup.
- Idle shutdown.
- GNSS disable handling.
- Bounded recovery from receiver failures.

Integrate with the existing location-provider architecture and GeoClue.

Do not publish fabricated or stale positions as live GNSS fixes.

Do not require manual SSH commands for ordinary GPS usage.

Ensure the production service authorization policy supports normal legitimate GNSS use without leaving a permanent diagnostic authorization bypass.

Preserve zero Android userspace dependencies.

Emit:

`BAM-PROVIDER: PRODUCTION NATIVE GNSS POSITIONING FUNCTIONAL`

## 11. GNOME MAPS AND NUXEL MAPS — LIVE ACCEPTANCE

Test both applications on the actual handset.

### GNOME Maps

- Launch GNOME Maps.
- Request current location.
- Verify the application receives the genuine native GNSS position through the supported location stack.
- Verify map position and accuracy indication.
- Verify location updates.
- Verify loss-of-fix behavior.
- Verify location disable behavior.

### Nuxel Maps

- Launch Nuxel Maps.
- Request current location.
- Verify genuine native GNSS position delivery.
- Verify correct map marker placement.
- Verify accuracy indication.
- Verify live location updates.
- Verify location disable behavior.

Use GNSS-only source policy during acceptance.

Do not mistake network location, cached coordinates or manually injected coordinates for GNSS success.

Verify both applications can consume the same native location service without creating competing ttyBCM owners.

Capture actual service evidence and application evidence.

Ask the owner for visual confirmation where necessary.

Emit:

`BAM-GNOME-MAPS: GENUINE NATIVE GNSS LOCATION VERIFIED`

`BAM-NUXEL-MAPS: GENUINE NATIVE GNSS LOCATION VERIFIED`

## 12. GPS QUICK SETTINGS AND LOCATION SETTINGS

Complete the production UI integration.

### Quick Settings

The GPS tile must:

- Enable native GNSS.
- Disable native GNSS.
- Reflect actual configured GNSS state.
- Trigger supported acquisition when an authorized application requests location.
- Stop GNSS acquisition when disabled.
- Release the GNSS lease when no longer required.
- Prevent further GNSS position publication while disabled.
- Preserve other shared MCU functions.

The tile must control the actual native GNSS subsystem, not merely change a cosmetic UI flag.

### Settings — Location

Provide independently configurable location sources:

- GNSS / satellite positioning.
- Network positioning using Wi-Fi, mobile data and internet-based location services.
- Additional genuinely supported location sources, if present.

Do not advertise unsupported sources.

Support and test:

- GNSS enabled, network location disabled.
- GNSS disabled, network location enabled.
- Both enabled.
- Both disabled.

Define deterministic source-selection behavior.

Respect privacy and application location permissions.

Persist source configuration.

Ensure Quick Settings and Settings remain synchronized.

Verify actual backend state transitions for every UI toggle.

Verify enabling and disabling GNSS repeatedly does not break sensors, orientation or shared MCU ownership.

Emit:

`BAM-QUICKSETTINGS: REAL GPS TOGGLE VERIFIED`

`BAM-LOCATION-SETTINGS: INDEPENDENT LOCATION SOURCE POLICY VERIFIED`

## 13. RELIABILITY AND REBOOT PERSISTENCE

Perform bounded repeated lifecycle testing.

At minimum verify:

- Three GNSS enable/disable cycles.
- Repeated acquisition start/stop.
- Repeated application location requests.
- Simultaneous GNOME Maps and Nuxel Maps consumers.
- Application closure and lease release.
- Receiver failure cleanup.
- Loss-of-signal behavior.
- Reacquisition.
- Sensor coexistence.
- Auto-rotation during GNSS acquisition.
- Suspend/resume behavior.
- Location source policy persistence.

Before reboot:

- Stop diagnostic acquisition.
- Release diagnostic leases.
- Remove temporary diagnostic authorization through the supported procedure.
- Verify stable handset state.
- Verify exclusive coordination with other hardware agents.
- Verify rollback and recovery availability.
- Notify the owner.

The owner authorizes one controlled normal reboot for persistence qualification.

Do not perform TWRP flashing.

After reboot verify:

- Successful normal boot.
- SSH connectivity.
- MCU firmware health.
- Exactly one ttyBCM owner.
- Sensor health.
- Auto-rotation.
- Production GNSS services.
- Installed component parity.
- Persisted GPS preference.
- Persisted independent location source preferences.
- Quick Settings state.
- Settings state.
- Genuine native GNSS reacquisition.
- GNOME Maps location.
- Nuxel Maps location.

Do not manually repair runtime state after reboot and then claim persistence.

If a manual repair is required, fix the actual boot-time integration and repeat qualification after obtaining any additional required reboot authorization.

Emit:

`BAM-PERSISTENCE: NATIVE GNSS SURVIVES NORMAL REBOOT`

## 14. STRICT 100% ACCEPTANCE MATRIX

Do not claim 100% completion until every applicable gate genuinely passes.

### Protocol

- [ ] Production common/search/tracking parameters verified.
- [ ] Production CNTIN verified.
- [ ] Production RF calibration verified.
- [ ] Complete acquisition transaction verified.
- [ ] Mandatory serializers independently verified.
- [ ] Actual receiver ACK observed.
- [ ] Genuine acquisition start verified.
- [ ] Genuine acquisition stop verified.

### Satellite positioning

- [ ] Genuine satellite observations captured.
- [ ] Genuine navigation data captured.
- [ ] Absolute pseudoranges reconstructed.
- [ ] Valid ephemeris decoded.
- [ ] Native position solution calculated.
- [ ] Position independently validated.
- [ ] Multiple consecutive genuine fixes verified.
- [ ] Accuracy and freshness handling verified.

### Production integration

- [ ] Native GNSS provider functional.
- [ ] GeoClue integration functional.
- [ ] GNOME Maps genuine GNSS positioning verified.
- [ ] Nuxel Maps genuine GNSS positioning verified.
- [ ] Quick Settings GPS toggle functional.
- [ ] Independent location source configuration functional.
- [ ] Location permissions respected.
- [ ] No diagnostic runner required for normal usage.

### Reliability

- [ ] Exactly one ttyBCM owner.
- [ ] MCU firmware healthy.
- [ ] Accelerometer healthy.
- [ ] Gyroscope healthy.
- [ ] Auto-rotation healthy.
- [ ] Shared-owner lease enforcement verified.
- [ ] Repeated acquisition lifecycle verified.
- [ ] Safe cancellation verified.
- [ ] Bounded failure cleanup verified.
- [ ] Suspend/resume verified.
- [ ] Normal reboot persistence verified.
- [ ] Genuine post-reboot reacquisition verified.

### Delivery

- [ ] All required components deployed.
- [ ] Installed and running component parity verified.
- [ ] Applicable regression suites passing.
- [ ] No unexplained critical regressions.
- [ ] ZERO Android userspace dependencies.
- [ ] Documentation complete.
- [ ] Changes committed and pushed.
- [ ] PR #127 updated.

No subjective percentage overrides a failed mandatory gate.

## 15. DOCUMENT, COMMIT AND PUSH

Update:

- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- `docs/hardware/gps/PWN-GNSS-TRANSACTION-SERIALIZER.md`
- `docs/hardware/gps/PWN-GNSS-MEIF-MEASUREMENT-MSG.md`
- `docs/hardware/gps/PWN-GNSS-NATIVE-NAVIGATION-ENGINE.md`

Create:

`docs/hardware/gps/PWN-GNSS-TOTAL-BLOQQAHGEDDON-FINAL-ACCEPTANCE.md`

Record:

- Exact implementation changes.
- Production configuration evidence.
- Serializer verification.
- Genuine receiver response evidence.
- Genuine satellite measurement evidence.
- Native solver validation.
- GNOME Maps acceptance.
- Nuxel Maps acceptance.
- Quick Settings acceptance.
- Location source policy acceptance.
- Reboot persistence acceptance.
- Regression results.
- Deployment manifest.
- Installed checksums.
- Rollback procedure.
- Final acceptance matrix.

Keep private coordinates and sensitive raw captures local.

Commit all relevant implementation, tests and sanitized documentation.

Push to:

`origin/cs/pwn-gnss-final`

Update PR #127.

Verify remote HEAD parity.

Do not merge into main.

Do not bump the release version.

Do not commit proprietary vendor artifacts, private coordinates, secrets or owner-local logs.

## 16. EXECUTION BEHAVIOR

Work autonomously through all implementation and qualification stages.

Only interrupt the owner when:

- Exclusive hardware coordination requires confirmation.
- Physical phone placement is required.
- Visual application verification is required.
- Outdoor reception becomes necessary.
- An operation outside existing authorization becomes genuinely necessary.
- A genuine blocker cannot be resolved without owner input.

When requesting physical action, state exactly what the owner must do and wait for confirmation.

Otherwise continue implementation.

Do not stop at an intermediate BAM milestone.

Do not repeatedly summarize instead of implementing.

Do not spend the entire context window on a single constructor when alternative evidence-driven approaches exist.

Maintain a concise persistent execution ledger and checkpoint meaningful progress so work can resume after context compaction.

If a genuine blocker remains, report its exact technical nature, evidence, attempted solutions and required next action.

Never fabricate completion.

## 17. FINAL REPORT

Only after full qualification, provide:

- Overall GNSS completion: 100%.
- Actual BAM-o-meter: 10/10.
- All three original blockers resolved.
- Genuine receiver acquisition verified.
- Genuine satellite measurements verified.
- Genuine native position fix verified.
- Independently validated positioning accuracy.
- GNOME Maps verified.
- Nuxel Maps verified.
- GPS Quick Settings verified.
- Independent location sources verified.
- Sensor coexistence verified.
- Reboot persistence verified.
- Regression test results.
- Final commit SHA.
- PR #127 status.
- Remaining limitations, if any.

If mandatory gates remain incomplete, report the actual percentage and failed gates instead.

## NON-NEGOTIABLE RESTRICTIONS

- ZERO Android userspace dependencies in production.
- Exactly one ttyBCM owner.
- Preserve sensors and auto-rotation.
- No fabricated production configuration.
- No fabricated reference encoder output.
- No fabricated ACKs.
- No fabricated satellite measurements.
- No fabricated navigation data.
- No fabricated coordinates.
- No fabricated position fixes.
- No guessed RF calibration.
- No guessed timing constants.
- No authorization bypass.
- No unauthorized flash or kernel replacement.
- No speculative hardware resets.
- No unbounded acquisition or retries.
- No destructive Git operations.
- No force pushes.
- No main merge.

## FINAL DIRECTIVE

DESTROY THE THREE BLOQQERS.

COMPLETE THE ACQUISITION TRANSACTION.

DEPLOY IT.

GET THE FIRST REAL RECEIVER ACK.

GET THE FIRST REAL SATELLITE MEASUREMENTS.

GET THE FIRST REAL NATIVE GNSS FIX.

MAKE GNOME MAPS WORK.

MAKE NUXEL MAPS WORK.

MAKE THE GPS TOGGLE WORK.

MAKE THE LOCATION SETTINGS WORK.

MAKE IT SURVIVE REBOOT.

NO ANDROID.

NO FAKE FIXES.

NO PREMATURE VICTORY.

ACTION ONLY.

TOTAL BLOQQAHGEDDON.

When every mandatory acceptance gate genuinely passes, emit:

**ULTIMATE GNSS BAM-A-LAAAAAAAAAM — 100% NATIVE GNSS FUNCTIONAL**

**THE PENGUIN KNOWS WHERE THE BLOODY PENGUIN IS.**

no other agent is busy GO FOR IT NOW
