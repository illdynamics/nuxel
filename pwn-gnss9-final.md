# OPERATION PWN GNSS FINAL X

## SATELLITE PENGUIN — ABSOLUTE NATIVE NAVIGATION BAMMIFICATION

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: #127

Mandatory checkpoint: `296e86f6` or newer.

Parallel sensor branch: `cs/pwn-sens-final`

Sensor PR: #128

Sensor checkpoint: `280174d6` or newer.

Current engineering progress estimate: 92%.

**MISSION: COMPLETE REAL NATIVE LINUX SATELLITE NAVIGATION, FULL APPLICATION INTEGRATION AND PERSISTENT GPS OPERATION.**

ZERO ANDROID USERSPACE DEPENDENCIES.

Do not restart the investigation. Do not spend another entire session cataloging symbols without implementing actionable functionality.

The firmware loader, shared MCU sensor infrastructure, command framing, compact measurement layout and high-level acquisition pipeline have already been established.

The remaining challenge is turning actual satellite measurements into genuine geographic coordinates.

## PHASE 0 — RECOVER THE LATEST CHECKPOINT

Fetch origin and verify that the branch includes:

- `a4152536` — native MEIF command encoder.
- `382e9226` — command encoder results.
- `a879b513` — MEIF message catalog.
- `77c78a29` — CreateMeJob acquisition pipeline.
- `296e86f6` — strict AP frame validation and command encoder hardening.

Read:

- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- `docs/hardware/gps/PWN-GNSS-MEIF-COMMAND-ENCODER.md`
- `docs/hardware/gps/PWN-GNSS-MEIF-CODEC-LISTENER-RESOLVED.md`
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`

Execute the complete relevant regression suite, including the newly added tests.

Connect to my Nuxel handset:

`ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99`

Verify the trusted SSH host identity. Windows hostname and OS identification are intentional spoofing.

I authorize reversible GNSS-related userspace development, installation, deployment and foreground application testing.

Preserve my working system, recovery access, sensor functionality and boot image.

## PHASE 1 — PRESERVE THE WORKING MCU FOUNDATION

The previous session ended with:

- Shared sensor bridge active.
- MCU shutdown=0.
- MCU resetting=0.
- Sensor enable=0x3.
- Shared power rail ON.
- Genuine accelerometer and gyroscope streaming.

The sensor branch has already proven firmware initialization, sensor streaming, Auto rotation and reboot persistence.

Reuse that implementation.

Do not reload the firmware unnecessarily.

Do not repeat S1 ROM first light.

Do not open a second competing `/dev/ttyBCM` transport.

Review the shared MCU owner, supervisor and transport relay.

Implement the GNSS routing extension through the same owner.

Use bounded IPC, validated message routing, coordinated sequence state, backpressure handling, cancellation and firmware generation tracking.

Investigate the previously observed SSI FIFO overflow and timeout.

GNSS acquisition must coexist with accelerometer and gyroscope streaming.

## PHASE 2 — FINISH THE ACQUISITION PROTOCOL USING REFERENCE CAPTURE

Reuse the existing matched vendor artifacts:

`~/nuxel-gnss-artifacts-DTK9/`

Verify their hashes.

The previous session established the high-level `GlReqSm::CreateMeJob` pipeline:

1. SetAsstFromPend
2. CreateNewReqFromPend
3. GetOscOff
4. StartCntin
5. SetOscOffsAiding
6. GenerateInitialDopplerBasedAiding
7. GenerateAiding
8. GetTimeoutSec
9. GetFactTestSvIds

Do not mistake this high-level call listing for the actual wire-level command sequence.

Focus on these remaining implementation boundaries:

- `GlReqSm::CreateMeJob` — 0x3a5a64.
- `GlPeCntinMgr::StartCntin` — 0x3ec610.
- `GlMeSrdReceiverParametersProgrammer` — 0x5497d4 onward.
- Serialization walk — 0x74acd0 through 0x74b1c0.
- Transaction helper — 0x5d0094.
- `GlMeMeifCodec::WrapPacketAndSend` — 0x485b08.
- `GlLhdInterface::SendMessage`.

Instead of tracing dozens of additional layers solely through static disassembly, evaluate a strictly hardware-denied isolated AArch64 reference harness.

Intercept the serializer or final transport-send boundary.

Recover actual emitted reference bytes for the standalone acquisition configuration.

Record command order, exact argument values, message sizes, checksums, branch conditions, acknowledgment handling and stop behavior.

The harness must not open real hardware, contact remote assistance servers or run proprietary Android userspace on Nuxel.

Use lawful owner-local artifacts exclusively for offline interoperability analysis.

Do not generate guessed hardware commands from symbol names.

## PHASE 3 — IMPLEMENT THE COMPLETE NATIVE ACQUISITION STATE MACHINE

Use the verified reference transaction evidence to implement:

- Receiver initialization.
- Standalone GPS acquisition configuration.
- Required receiver search parameters.
- Start continuous measurements.
- Measurement subscription.
- Heartbeat.
- Acknowledgment and error handling.
- Stop continuous measurements.
- Clean cancellation and recovery.

Reuse:

`tools/s10plus/ssp-runtime/meif_command_frame.py`

The known `0x8183` and `0x8185` commands are top-level frames, not automatically wrapped in `0x8002`.

The latest commit includes a strict AP frame inspector and strict encoder entry point.

Validate framing, escaping, payload lengths, checksums and sequence state.

Do not silently truncate oversized native commands.

Do not treat receive-side message catalog entries as transmit commands.

Keep unresolved operations gated.

## PHASE 4 — IMPLEMENT THE NATIVE NAVIGATION ENGINE IN PARALLEL

This phase is no longer optional.

Current evidence indicates general continuous positioning is calculated by the host-side `GlPosEng` navigation engine.

MicroNav PositionBlob is associated with low-power batching/geofencing and is not an established general autonomous PVT shortcut.

Do not spend another session investigating that same shortcut without genuinely new evidence.

Evaluate RTKLIB and other appropriately licensed native GNSS positioning libraries.

Prefer a maintained and tested native solver over implementing navigation mathematics from scratch.

Build a native GPS single-point-positioning adapter independently of the Broadcom decoder.

Use publicly available known-answer GNSS observation and broadcast ephemeris datasets, such as suitable RINEX observation/navigation pairs with independently established receiver coordinates.

Verify:

- Satellite orbital calculations.
- Satellite clock corrections.
- Earth-rotation correction.
- Receiver clock bias.
- Absolute pseudorange observations.
- GPS single-point positioning.
- Measurement residuals.
- Estimated accuracy.
- Fix validity.
- Receiver time.
- Satellite visibility and usage.

Add deterministic tests that do not depend on proprietary Broadcom binaries.

Validate numerical output against an independent reference solution.

Build for the Nuxel ARM64 target.

Do not wait for the Broadcom protocol recovery to finish before completing and testing this solver.

## PHASE 5 — COMPLETE THE CONTINUOUS MEASUREMENT DECODER

Recover the actual normal measurement message path.

Do not focus exclusively on the compact batching format.

The existing 17-bit residual is NOT a complete pseudorange.

Recover:

- Satellite and constellation IDs.
- Receiver time.
- GPS week and time-of-week.
- Satellite transmit time.
- Absolute pseudorange reconstruction.
- Code-phase ambiguity.
- Doppler.
- Broadcast ephemeris.
- Navigation message content.
- Satellite health.
- Measurement validity.
- Signal strength and uncertainty.

Trace the normal `MEIF_MEASUREMENT_MSG` producer and host decoder.

Distinguish measurements from host-generated aiding and host-generated positions.

Add exact field provenance, bounds checking and independent reference vectors.

Connect the verified decoder to the native solver adapter.

No guessed units, fake time fields or fabricated ephemeris.

## PHASE 6 — REAL SATELLITE ACQUISITION

Coordinate with the shared sensor owner before hardware testing.

Reuse the running MCU if healthy.

Confirm the scope of the previously authorized bounded acquisition trial and request any additional approval needed for the actual intended operation.

Maintain independent recovery, bounded deadlines and verified stop/cleanup.

Execute the recovered native standalone acquisition sequence through the shared owner.

Capture genuine receiver responses, satellite measurements and navigation data.

If clear sky is required, ask me to place the phone outdoors.

Validate captured packets against the offline decoder.

Feed genuine normalized observations into the native navigation engine.

Obtain the first actual satellite-derived geographic position.

An ACK, heartbeat, packet count or visible satellite is not a position fix.

If acquisition fails, determine the exact stage, fix it and retry within the authorized limits.

No speculative regulator cold-cycling, uncontrolled resets, partition writes or boot flashing.

## PHASE 7 — BUILD THE PRODUCTION GNSS SERVICE

Integrate the verified acquisition, decoder and native navigation engine into a permanent Nuxel service.

Implement:

- Shared MCU consumer leases.
- Demand-driven acquisition.
- Real receiver start/stop.
- Fresh fix publication.
- Satellite status.
- Fix age and accuracy.
- Cancellation.
- Firmware generation tracking.
- Bounded recovery.
- Automatic service restart.
- Suspend/resume.
- Clean shutdown.
- Least-privilege access.

Do not remove the existing experimental LHD refusal gate merely to make a service appear active.

Replace it with the verified production implementation only when ready.

A running daemon is not proof of working positioning.

## PHASE 8 — NATIVE LOCATION INTEGRATION

Integrate the genuine receiver provider with:

- Nuxel Bridge.
- GeoClue2.
- XDG Desktop Portal location support where applicable.
- Native GTK applications.
- Flatpak applications.
- Nuxel PWA geolocation.

Inspect the actual installed versions and supported interfaces.

If a local NMEA adapter is the appropriate supported route, emit only validated native satellite-derived fixes.

Prevent unauthorized producer injection.

Maintain genuine per-application location permission enforcement.

Invalidate stale fixes when:

- GNSS is disabled.
- Location permission is revoked.
- The receiver restarts.
- Firmware generation changes.
- The selected location source changes.

Never classify network-derived location as GNSS.

## PHASE 9 — COMPLETE LOCATION & GPS SETTINGS

Implement and verify independently configurable:

- Master Location Services.
- Satellite GNSS positioning.
- Internet positioning over Wi-Fi/mobile data.
- Assisted GNSS, when genuinely supported.

Investigate additional separate configurable options:

- Wi-Fi positioning.
- IP geolocation.
- Cellular tower positioning.
- GPS constellation.
- GLONASS.
- Galileo.
- BeiDou.
- Accuracy modes.
- Power-saving modes.
- Acquisition modes.

Only expose controls as functional when the backend genuinely implements and enforces them.

Mobile data connectivity is not the same as cellular tower positioning.

Preserve all source preferences atomically across reboot.

Master OFF overrides all sources without erasing individual preferences.

Internet positioning OFF must not disable:

- Normal internet access.
- Map tile downloading.
- Weather forecast requests.
- Other unrelated applications.

Verify actual provider reconfiguration and native-client revocation, not merely configuration-file readback.

## PHASE 10 — REAL GPS QUICK SETTINGS TOGGLE

The GPS Quick Settings tile must control the actual receiver acquisition lifecycle.

GPS ON:

- Enable GNSS preference.
- Enable master Location Services when necessary.
- Preserve internet positioning preferences.
- Enable genuine native satellite acquisition.
- Show Searching, Fixed, Unavailable or Error based on actual state.

GPS OFF:

- Stop real satellite acquisition.
- Cancel GNSS leases.
- Invalidate cached GNSS fixes.
- Stop satellite position publication.
- Preserve internet positioning.
- Preserve active SSP sensor leases.

Do not power off the entire shared MCU when accelerometer or gyroscope clients still require it.

Remove competing legacy raw GPS rail manipulation.

Synchronize the GPS tile and Location Settings bidirectionally.

Test rapid ON/OFF transitions, permission changes and simultaneous application requests.

## PHASE 11 — ACTUAL NUXEL MAPS TEST

Open Nuxel Maps on my handset in the foreground.

Disable internet positioning and assisted GNSS.

Enable GPS through Quick Settings.

Press Locate Me.

Verify:

- Genuine satellite coordinates.
- Correct map marker.
- Accuracy circle.
- Fresh fix timestamp.
- Actual physical movement.
- Continuous position updates.
- GPS OFF cancellation.
- GPS ON reacquisition.

Fix any issues and repeat.

Do not replace the real application with a diagnostic script.

## PHASE 12 — ACTUAL GNOME MAPS TEST

Install GNOME Maps through Nuxel Software, preferably the ARM64 `org.gnome.Maps` Flatpak if available.

Open the actual GNOME Maps application in the foreground.

Grant legitimate location permission.

Press its current-position button.

Verify GNOME Maps receives the same genuine position as Nuxel Maps through standard Linux location mechanisms.

Test:

- Physical movement.
- Concurrent Nuxel Maps and GNOME Maps.
- Location permission revocation.
- GPS OFF.
- GPS ON.
- Reacquisition.
- Reboot persistence.

If GNOME Maps integration fails, diagnose and repair it.

BOTH actual Maps applications are mandatory.

Also test Nuxel Weather with real GNSS location while internet-based positioning is disabled.

## PHASE 13 — COMPLETE STANDALONE OFFLINE NAVIGATION

Under clear outdoor sky:

- Disable internet positioning.
- Disable assisted GNSS.
- Invalidate cached fixes.
- Establish alternate recovery access before disabling ZeroTier connectivity.
- Verify a genuine satellite-derived position without internet connectivity.

Record actual:

- Cold-start time to first fix.
- Warm-start time to first fix.
- Outdoor position accuracy.
- Satellites visible.
- Satellites used.
- Physical movement.
- Reacquisition.

Historical acceptance targets:

- Cold fix within 300 seconds.
- Warm fix within 60 seconds.
- Outdoor accuracy within 50 metres.

Report actual measured results even when targets are missed.

Cached map tiles are acceptable.

Cached coordinates pretending to be fresh satellite fixes are not.

## PHASE 14 — PERSISTENT PACKAGING AND REBOOT ACCEPTANCE

Package everything into the actual Nuxel rootfs and update mechanism.

Include native solver dependencies, services, permissions, source policy, bridge integration and UI assets.

No temporary `/tmp` binaries or manual SSH intervention should be needed during normal operation.

Execute at least three controlled reboot scenarios:

1. GNSS ON, internet positioning OFF.
2. GNSS OFF, internet positioning ON.
3. Master Location Services OFF.

Verify persisted preferences, GPS tile state, receiver lifecycle, provider state and application permissions.

Verify both Maps applications after reboot.

Confirm automatic GNSS reacquisition where applicable.

Test provider restart, concurrent clients and suspend/resume.

If the known ABOX issue prevents actual deep suspend, document that separately.

Do not claim successful deep suspend from an aborted suspend attempt.

## PHASE 15 — REGRESSION AND STABILITY

Verify no regressions in:

- Accelerometer.
- Gyroscope.
- Auto rotation.
- Touch alignment.
- Telephony.
- SMS.
- Audio.
- Wi-Fi.
- Bluetooth.
- Mobile data.
- Graphics.
- Boot performance.
- Power consumption.

Specifically test satellite acquisition while the sensor MCU is streaming accelerometer and gyroscope samples.

Test repeated GPS OFF/ON transitions during Auto rotation.

Investigate transport FIFO overflow, queue saturation and recovery under concurrent traffic.

Fix actionable failures and rerun tests.

## PHASE 16 — FINALIZE THE FEATURE BRANCH

Run all relevant native C, Python, JavaScript, systemd and packaging checks.

Update all current-state, architecture, implementation and results documentation.

Record each milestone as:

- SOURCE_VERIFIED
- HOST_TESTED
- BUILT
- DEPLOYED
- LIVE_HARDWARE
- OWNER_VERIFIED
- BLOCKED
- NOT_TESTED

Keep private coordinates, personal tracks, credentials, PINs and vendor binaries out of Git.

Commit and push all relevant changes to `cs/pwn-gnss-final`.

Update PR #127 with exact evidence.

Coordinate shared MCU changes with sensor PR #128.

Do not merge to main, version-bump or release without explicit owner approval.

## ABSOLUTE DEFINITION OF DONE

- [ ] Native acquisition commands verified.
- [ ] Genuine satellite measurements captured.
- [ ] Native navigation engine tested against independent data.
- [ ] First genuine native satellite position.
- [ ] Persistent GNSS service.
- [ ] Nuxel Maps working.
- [ ] GNOME Maps working.
- [ ] Nuxel Weather integration.
- [ ] Independent Location Settings.
- [ ] Real GPS Quick Settings lifecycle.
- [ ] Standalone offline positioning.
- [ ] Reboot persistence.
- [ ] Stable shared sensor coexistence.
- [ ] ZERO ANDROID USERSPACE DEPENDENCIES.

Continue through every actionable blocker.

If physical owner interaction is required, explain precisely what I need to do in ordinary output.

Continue independent implementation wherever possible.

Do not spend the entire next session producing another command catalog.

Build the navigation engine now, finish the measurement adapter, obtain real satellite data, compute the position and deliver it to both Maps applications.

FIX. IMPLEMENT. BUILD. DEPLOY. TEST. REPEAT.

NO FAKE FIXES.

NO GUESSED PROTOCOLS.

NO DUPLICATE MCU OWNERS.

NO UNNECESSARY FLASHING.

**SATELLITE PENGUIN X — WHERE THE ABSOLUTE WoNQ ARE WE?!**

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
