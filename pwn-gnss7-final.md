# OPERATION PWN GNSS FINAL IX

## SATELLITE PENGUIN — FIND THE WoNQING SATELLITES

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: #127

Mandatory starting checkpoint: `7c6ad25f` or newer.

Parallel sensor branch: `cs/pwn-sens-final`

Sensor PR: #128

Sensor checkpoint: `280174d6` or newer.

Engineering progress estimate: 90%.

**MISSION: COMPLETE THE ENTIRE NATIVE GNSS IMPLEMENTATION AND VERIFY IT ON THE ACTUAL PHONE.**

Zero Android userspace dependencies.

Do not repeat the previous agent session. Do not start from `4746bbf2`. Do not stop after producing another protocol research document.

The required deliverable is genuine, persistent satellite positioning in BOTH Nuxel Maps and GNOME Maps.

## PHASE 0 — RECOVER THE LATEST IMPLEMENTATION

Fetch origin and verify that the current branch includes:

- `80c3795e` — recovered compact measurement decoder.
- `545da57a` — corrected measurement decoding.
- `7c6ad25f` — PositionBlob diagnostic decoder and independent test vectors.

Read:

- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- `docs/hardware/gps/PWN-GNSS-MEIF-CODEC-LISTENER-RESOLVED.md`
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`

Inspect the latest sensor branch and particularly:

`evidence/pwn-sens-final-20261215-r8/REPORT.md`

Connect to my Nuxel handset:

`ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99`

Verify the trusted SSH host identity. Windows hostname and OS identification are intentional spoofing.

I authorize reversible GNSS-related userspace development, installation, deployment and foreground application testing.

Preserve my working system, existing device functionality, recovery access and boot image.

## PHASE 1 — REUSE THE WORKING SENSOR INFRASTRUCTURE

The sensor mission has now achieved genuine physical sensor operation, four-pose calibration, Auto rotation, repeated transitions and reboot persistence.

This is working infrastructure that GNSS must reuse.

Do not regress it.

Use the existing shared MCU supervisor and native transport relay.

Inspect:

- `nuxel_mcu_owner.py`
- `nuxel_mcu_supervisor.py`
- `nuxel-ssp-bridge`
- `nuxel-ssp-bridge.service`

The hardware already supports:

- Boot ROM communication.
- 479 acknowledged RAM firmware writes.
- Verified application startup.
- Kernel sensor initialization.
- WHOAMI 0x55.
- Fresh accelerometer and gyroscope samples.
- Firmware reinitialization after reboot.

Do not repeat ROM first light solely to prove an already proven milestone.

Do not open a second competing `/dev/ttyBCM` transport.

A power ownership lease is not sufficient to guarantee exclusive transport ownership.

Implement one shared transport owner with correct GNSS and SSP routing, synchronized sequence state, bounded queues and coordinated recovery.

Investigate the previously observed SSI FIFO overflow and MCU_REQ_RESP timeout before introducing simultaneous GNSS and sensor traffic.

Do not read reset-on-read factory attributes during passive diagnostics.

## PHASE 2 — FINISH THE MINIMAL ACQUISITION COMMAND SEQUENCE

THIS IS THE FIRST PRIORITY.

Reuse the matched vendor artifacts:

`~/nuxel-gnss-artifacts-DTK9/`

Verify their hashes.

Trace the actual acquisition state machines:

- `GlReqSm`
- `GlMeSrdCtrlSm`
- `GlMeSrdAcqMgr`
- `GlMeMeifCodec`
- `GlLhdInterface`

Recover the exact minimal verified command sequence for:

1. GNSS application initialization.
2. Standalone acquisition configuration.
3. Starting satellite acquisition.
4. Subscribing to measurements or position reports.
5. Maintaining required heartbeat.
6. Processing ACK, NACK and error states.
7. Stopping acquisition cleanly.

Known framing evidence:

- `0x8183` — MicroNavConfig.
- `0x8185` — Heartbeat.
- `0x8002` — proprietary wrapper.
- `0x93a5` — frame-start marker.
- `0xa5` — byte-stuffing marker.

Recover exact byte order, escaping, checksum coverage, length semantics, sequence behavior and BBD/RPC encapsulation.

Implement the verified command encoder and acquisition state machine immediately as the individual operations become established.

Validate against independent vendor-derived reference vectors or isolated hardware-denied emulation.

No guessed commands sent to hardware.

## PHASE 3 — DETERMINE WHETHER DIRECT NATIVE PVT IS AVAILABLE

The latest commit includes a partial raw decoder for `BLOB_POSITION`, type 3.

Inspect:

- `GlPeBatchMgr::DecodePositionBlob` at `0x3cf0fc`.
- Coordinate conversion routine at `0x30be84`.
- Leading 16-bit field.
- Three 32-bit coordinate-related fields.
- Following 2-bit selector.
- Remaining branch-dependent payload.

Determine:

- Actual coordinate conversion.
- Position producer.
- Whether the firmware computes the position autonomously.
- Whether general navigation can request these reports.
- Whether the reports are limited to batching/geofencing.
- Whether host-generated or network-derived positions can appear.
- Validity, accuracy and timestamps.
- Actual satellite provenance.

The existence of a PositionBlob is NOT proof that the firmware provides general autonomous GNSS positioning.

If genuine autonomous positioning is available, implement the shortest verified native route.

If it is not available, stop spending time searching for a shortcut and implement the native host navigation engine.

## PHASE 4 — COMPLETE NORMAL MEASUREMENT DECODING

Do not restrict the implementation unnecessarily to compact batching.

Investigate normal continuous measurements, receiver time and navigation messages.

Complete:

- Measurement validity.
- Constellation and satellite identifiers.
- Receiver clock and epoch.
- Transmit time.
- Absolute pseudorange.
- Code-phase ambiguity.
- Doppler.
- Ephemeris and navigation messages.
- Satellite health.
- Signal strength and uncertainty.

The currently decoded 17-bit residual is NOT an absolute pseudorange.

Do not feed partial or guessed observations into a positioning engine.

Run:

`python3 tools/s10plus/ssp-runtime/test_meif_codec.py`

`make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check`

The latest assistant commits add raw residual preservation, corrected uncertainty mapping, required timing fields for zero-SV epochs, diagnostic position-prefix parsing and independent fixed-byte fixtures.

Validate these against the matched disassembly.

Synthetic byte fixtures are NOT physical receiver captures.

## PHASE 5 — IMPLEMENT THE NATIVE NAVIGATION ENGINE IF REQUIRED

Use RTKLIB or another appropriately licensed native positioning engine if the receiver requires host-side navigation.

Implement a verified adapter from actual Broadcom measurements into normalized GNSS observations and broadcast navigation data.

Validate the solver using independent known-answer datasets.

Begin with standalone GPS single-point positioning if necessary.

Implement and verify:

- Satellite orbital position.
- Receiver clock bias.
- Pseudorange corrections.
- Position solution.
- Fix validity.
- Estimated accuracy.
- Receiver time.
- Speed and heading when available.
- Visible and used satellites.

Do not use arbitrary timestamps, invented satellite counts or fabricated coordinates.

Do not include proprietary Android userspace binaries in production.

## PHASE 6 — EXECUTE REAL PHYSICAL ACQUISITION

Coordinate with the sensor agent and the existing shared MCU owner.

The previously authorized bounded S2/acquisition session was not executed. Confirm that its scope remains applicable to the intended operation before starting.

Reuse the currently running MCU when possible.

Establish an independent recovery path, bounded operation deadline and verified cleanup.

Execute the actual recovered native acquisition sequence.

Capture genuine firmware responses, measurements and navigation data through the single shared transport owner.

Validate captured packets against the offline implementation.

If clear sky is required, ask me to place the phone outdoors.

Do not stop after receiving a transport ACK, heartbeat or measurement packet.

The target is an actual valid geographic position.

If the acquisition fails, investigate the exact stage, fix the implementation and retest within the approved bounds.

No speculative regulator cold-cycling, uncontrolled resets, partition writes or boot flashing.

## PHASE 7 — BUILD THE PRODUCTION GNSS SERVICE

Integrate the verified acquisition and positioning implementation into the production native Linux stack.

Implement:

- Shared MCU consumer leases.
- Demand-driven acquisition.
- Start/stop.
- Real receiver status.
- Fix freshness.
- Cancellation.
- Bounded recovery.
- Firmware generation tracking.
- Permission enforcement.
- Suspend/resume handling.
- Clean shutdown.

Preserve the experimental LHD safety gate until a verified replacement is operational.

Never remove a refusal gate merely to make a service appear active.

GNSS OFF must stop satellite acquisition without disrupting active motion sensors.

## PHASE 8 — GEOCLUE, PORTALS AND NUXEL BRIDGE

Integrate the genuine native position provider with:

- Nuxel Bridge.
- GeoClue2.
- XDG Desktop Portal location support where applicable.
- Native GTK applications.
- Flatpak applications.
- Nuxel PWA geolocation.

Inspect the actual installed GeoClue version and supported provider interfaces.

Do not invent unsupported APIs.

If using a native local NMEA adapter, emit only validated satellite-derived positions.

Ensure protected producer access and proper application consent.

Prevent network-derived coordinates from being relabeled as GNSS.

Prove direct GeoClue clients cannot bypass the global source policy.

Invalidate old fixes on policy changes, acquisition stop, firmware recovery and permission revocation.

## PHASE 9 — COMPLETE LOCATION SETTINGS

Implement independently configurable:

- Master Location Services.
- Satellite positioning (GNSS).
- Internet positioning over Wi-Fi/mobile data.
- Assisted GNSS, if genuinely implemented.

Investigate finer backend controls for:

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

Expose additional settings only when supported and independently enforceable.

Do not confuse mobile data connectivity with cellular tower positioning.

Persist preferences atomically.

Master OFF overrides all sources without erasing individual preferences.

Disabling internet positioning must not disable internet connectivity, map tile downloading or weather forecast requests.

Verify actual provider reload and enforcement, not merely configuration-file readback.

## PHASE 10 — GPS QUICK SETTINGS

The GPS tile must directly control the native satellite acquisition lifecycle.

GPS ON:

- Enable GNSS preference.
- Enable master location services when necessary.
- Preserve internet positioning preferences.
- Enable genuine GNSS acquisition.
- Display real Searching, Fixed, Unavailable or Error status.

GPS OFF:

- Stop real acquisition.
- Revoke GNSS acquisition leases.
- Invalidate cached GNSS fixes.
- Stop satellite position publication to applications.
- Preserve internet positioning.
- Preserve active SSP motion sensor leases.

Do not power off the entire shared MCU when sensors still require it.

Remove competing legacy GPS rail control paths.

Synchronize Quick Settings and the Location Settings page bidirectionally.

Test rapid switching, concurrent clients and provider restart.

## PHASE 11 — TEST THE ACTUAL NUXEL MAPS APPLICATION

Open Nuxel Maps in the foreground on my phone.

Disable internet positioning and assisted GNSS.

Enable GPS through Quick Settings.

Press Locate Me.

Verify:

- Real satellite-derived position.
- Correct marker.
- Accuracy circle.
- Fresh timestamp.
- Physical movement.
- Continuous updates.
- GPS OFF cancellation.
- GPS ON reacquisition.

Fix any issues and repeat.

Do not substitute a diagnostic script for the real application.

## PHASE 12 — TEST THE ACTUAL GNOME MAPS APPLICATION

Install GNOME Maps through Nuxel Software, preferably `org.gnome.Maps` for ARM64.

Open GNOME Maps in the foreground.

Grant legitimate location permission.

Press its current-position button.

Verify the same genuine position as Nuxel Maps through standard Linux location mechanisms.

Test movement, concurrent use of both Maps applications, permission revocation, GPS OFF and ON, reacquisition and reboot persistence.

If GNOME Maps installation or location integration fails, diagnose and repair it.

Both actual Maps applications are mandatory.

Also test Nuxel Weather with genuine GNSS location while internet-based positioning is disabled.

## PHASE 13 — OFFLINE STANDALONE GNSS

Under clear sky, disable internet positioning and assisted GNSS.

Invalidate cached positions.

Verify alternate recovery access before disabling ZeroTier connectivity.

Prove satellite positioning works without internet connectivity.

Measure:

- Cold-start time to first fix.
- Warm-start time to first fix.
- Position accuracy.
- Satellites used.
- Physical movement.
- Reacquisition.

Historical performance targets:

- Cold start within 300 seconds.
- Warm start within 60 seconds.
- Outdoor accuracy within 50 metres.

Report actual measured results.

Cached map tiles are acceptable. Cached coordinates pretending to be fresh GNSS are not.

## PHASE 14 — PERSISTENCE AND PACKAGING

Package all GNSS services, dependencies, permissions and configuration into the real Nuxel rootfs and update mechanism.

No temporary `/tmp` binaries or manual SSH commands should be required for ordinary operation.

Execute at least three controlled reboot scenarios:

1. GNSS ON, internet positioning OFF.
2. GNSS OFF, internet positioning ON.
3. Master Location Services OFF.

Verify persisted preferences, GPS tile state, receiver lifecycle, provider state and application permissions.

Verify both Maps applications after reboot.

Test automatic GNSS reacquisition.

Test provider restart, concurrent applications and suspend/resume.

The existing ABOX suspend blocker observed by the sensor agent must be recorded separately if it prevents actual deep-suspend testing. Do not claim deep-suspend success from an aborted suspend attempt.

## PHASE 15 — REGRESSION TESTING

Preserve the sensor agent's genuine achievements.

Verify:

- Accelerometer.
- Gyroscope.
- Automatic rotation.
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

Specifically test GNSS acquisition while accelerometer and gyroscope streaming are active.

Test repeated GPS OFF/ON transitions during Auto rotation.

Fix actionable failures and rerun tests.

## PHASE 16 — FINISH THE BRANCH

Run all relevant C, Python, JavaScript, systemd and packaging checks.

Update current-state, implementation, results and architecture documentation.

Record each milestone as SOURCE_VERIFIED, HOST_TESTED, DEPLOYED, LIVE_HARDWARE, OWNER_VERIFIED, BLOCKED or NOT_TESTED.

Keep personal coordinates, credentials, private tracks, PINs and vendor binaries out of Git.

Commit and push all relevant changes to `cs/pwn-gnss-final`.

Update PR #127 with exact evidence.

Coordinate shared changes with sensor PR #128.

Do not merge to main, version-bump or release without explicit owner approval.

## ABSOLUTE DEFINITION OF DONE

- [ ] Genuine satellite acquisition.
- [ ] First genuine satellite position.
- [ ] Native GNSS positioning service.
- [ ] Nuxel Maps working.
- [ ] GNOME Maps working.
- [ ] Nuxel Weather integration.
- [ ] Independent location settings.
- [ ] Actual GPS Quick Settings lifecycle.
- [ ] Standalone satellite positioning without internet.
- [ ] Reboot persistence.
- [ ] Stable shared sensor coexistence.
- [ ] ZERO ANDROID USERSPACE DEPENDENCIES.

Continue through every actionable blocker.

If physical owner interaction is required, explain the exact action in ordinary output and continue independent development wherever possible.

Do not finish another session with only a protocol research report if actionable implementation remains.

FIX. IMPLEMENT. BUILD. DEPLOY. TEST. REPEAT.

NO FAKE FIXES.

NO GUESSED PROTOCOLS.

NO DUPLICATE MCU OWNERS.

NO UNNECESSARY FIRMWARE REINITIALIZATION.

**SATELLITE PENGUIN IX — ABSOLUTE FINAL BAMMIFICATION.**

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
