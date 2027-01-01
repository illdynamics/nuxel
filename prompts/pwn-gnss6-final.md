# OPERATION PWN GNSS FINAL VII

## SATELLITE PENGUIN — THE NAVIGATION ENGINE FINAL BOSS

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: #127

Starting checkpoint: `4746bbf2` or newer.

Current estimated engineering progress: 88%.

Target: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820.

Mission: deliver genuine, persistent, production-ready native Linux GNSS positioning with ZERO Android userspace dependencies.

Do not restart the investigation. Do not spend another session repeating already verified hardware milestones.

## PHASE 0 — RECOVER THE NEW CHECKPOINT

Read:

- `docs/hardware/gps/PWN-GNSS-MEIF-CODEC-RECOVERY-VALIDATED.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`

Inspect commits:

- `9dbb7d21`
- `91592fc0`
- `93abc3b8`
- `4746bbf2`

Fetch and inspect the latest `origin/cs/pwn-sens-final` and PR #128.

Connect to my Nuxel handset:

`ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99`

The Windows hostname and OS identification are intentional spoofing.

I authorize reversible GNSS-related userspace development, deployment, testing and operation of applications in the foreground.

Coordinate physical hardware ownership with the sensor agent.

Preserve recovery access, the working boot image and existing device functionality.

## PHASE 1 — USE THE ALREADY PROVEN MCU IMPLEMENTATION

The sensor agent has already achieved genuine physical first light.

Verified milestones:

- Boot ROM version response.
- BCM47752 ASIC identity.
- All 479 firmware memory writes acknowledged.
- Successful application startup.
- Post-start synchronization.
- Distinct application version response.
- Genuine kernel sensor readiness notification.

DO NOT reinvent the firmware loader.

DO NOT repeat S1 solely to prove an already established result.

The previous trial restored GPS_PWR_EN to zero, meaning the RAM-loaded firmware is no longer guaranteed to be running.

Implement the continuous shared MCU lifecycle that safely spans initialization, SSP routing, GNSS acquisition and application use.

Coordinate a single transport and power owner with PR #128.

Do not use separate competing GNSS and SSP daemons that independently control the same hardware.

Do not use the bounded trial watchdog as a permanent production service.

Obtain scoped authorization for the next physical S2 and acquisition session, unless already explicitly granted for that session.

## PHASE 2 — CRACK THE ACTUAL GNSS CODEC

The matched vendor artifacts are available at:

`~/nuxel-gnss-artifacts-DTK9/`

Verify their hashes. Do not extract them again unnecessarily.

The new symbol-extraction tool has been repaired. Run:

`python3 tools/s10plus/ssp-runtime/test_extract_gnss_symbols.py`

`python3 tools/s10plus/ssp-runtime/extract_gnss_symbols.py ~/nuxel-gnss-artifacts-DTK9/gpsd --pattern MeifCodec --sanity`

Recover the complete symbol inventories for both gpsd and lhd.

Use an isolated analysis environment with pyelftools, Capstone, suitable AArch64 disassembly tools and demangling support.

Known evidence:

- MEIF proprietary compact measurement message: `0x8001`.
- Compact measurement handler: `0x486ca4`.
- MEIF dispatch: `0x486584`.
- GlBitBuffer constructor: `0x34ac70`.
- GlBitBuffer::GetU: `0x34af48`.
- Declared payload length at envelope offset 6.
- Payload begins at offset 8.
- 116 bytes is the destination capacity, NOT a proven fixed payload length.
- Initial bit reads have widths 4, 16 and 3.
- The concrete downstream listener is invoked indirectly through vtable slot `+0x18`.

Your immediate mission is to resolve that listener.

Trace constructor call sites, vtables, object types, ELF relocations and downstream consumers.

Recover:

- Actual message lengths.
- Bit ordering.
- Field widths and semantics.
- Satellite and constellation identifiers.
- Measurement epochs and timestamps.
- Pseudorange observations.
- Doppler measurements.
- Signal strength and uncertainty.
- Receiver clock information.
- Broadcast ephemeris and navigation messages.
- Acquisition start/stop commands.
- Validity and error states.

Trace the actual code and validate fields against independent vectors.

Do not derive wire structures merely from printf strings or symbol names.

Do not mistake bit-buffer primitives for the complete measurement decoder.

Implement a bounds-checked native decoder and regression tests covering genuine reference vectors, truncated packets, malformed fields, impossible lengths and invalid epochs.

Synthetic fixtures are acceptable for offline testing only.

## PHASE 3 — BUILD THE NATIVE NAVIGATION ENGINE

The recovered symbols establish substantial host-side navigation processing in GlPe.

Evaluate RTKLIB or another appropriately licensed native positioning engine.

Prefer reusing established navigation mathematics instead of unnecessarily recreating the entire Broadcom proprietary position engine.

Implement the measurement-to-navigation adapter, including:

- Normalized GNSS observations.
- Broadcast ephemeris.
- Receiver time and clock bias.
- Satellite orbital calculations.
- Single-point positioning.
- Fix validity.
- Estimated accuracy.
- Satellite status.
- Position, velocity and time output.

Verify with independently sourced known-answer GNSS datasets before physical acceptance.

Start with a genuine GPS-only solution if necessary, then extend to additional supported constellations.

Do not fabricate satellite counts, coordinates, accuracy or fix timestamps.

Never publish network-derived location as satellite GNSS.

## PHASE 4 — FIRST REAL SATELLITE FIX

Coordinate a powered hardware session with the sensor agent.

Reuse the proven native loader and verified recovery infrastructure.

Keep the firmware running through acquisition and actual measurement capture.

Capture genuine MEIF packets and validate them against the offline decoder.

Use real receiver measurements and broadcast navigation data to compute a genuine position.

Arrange clear outdoor sky access if required.

Measure:

- Satellite visibility.
- Satellites used.
- Time to first fix.
- Position accuracy.
- Fix validity.
- Movement.
- Reacquisition.

Do not stop after confirming firmware startup or measurement traffic.

The milestone is an actual, valid, receiver-derived geographic position.

## PHASE 5 — PRODUCTION NATIVE GNSS SERVICE

Complete the production receiver service.

The existing Python LHD implementation still refuses startup and lacks a complete receiver loop.

Do not simply remove its safety gate.

Integrate the proven shared native firmware initialization and actual navigation functionality.

Implement:

- Single shared hardware ownership.
- GNSS and SSP client leases.
- Demand-driven acquisition.
- Cancellation.
- Bounded recovery.
- Real receiver status.
- Fresh position publication.
- Suspend/resume.
- Automatic service recovery.
- Persistent packaging.
- Clean shutdown.

GNSS OFF must stop satellite acquisition without breaking accelerometer or gyroscope operation.

Integrate the genuine native provider with Nuxel Bridge, GeoClue2 and supported XDG Desktop Portal location interfaces.

Enforce application permissions and invalidate stale fixes.

## PHASE 6 — LOCATION SETTINGS

Complete the Location & GPS settings page.

Required independently configurable settings:

- Master location services.
- Satellite GNSS.
- Internet positioning over Wi-Fi/mobile data.
- Assisted GNSS, once supported.

Investigate and implement additional independently enforceable settings for:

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

Only enable options that actually work at the backend.

Clearly distinguish mobile data as an internet connection from cellular tower positioning.

Disabling internet positioning must not disable internet connectivity, map tile downloads or weather forecasts.

Persist all preferences atomically.

Verify actual provider reconfiguration and permission revocation, not merely configuration-file readback.

## PHASE 7 — GPS QUICK SETTINGS

The GPS tile must control the actual hardware-backed satellite acquisition lifecycle.

GPS ON:

- Enable satellite positioning.
- Enable master location services when necessary.
- Preserve the internet-positioning preference.
- Request native GNSS acquisition.
- Display the genuine receiver status.

GPS OFF:

- Stop GNSS acquisition and publication.
- Cancel satellite acquisition leases.
- Invalidate cached GNSS fixes.
- Release resources safely.
- Preserve internet positioning.
- Preserve active SSP sensor leases.

Synchronize Quick Settings with the Settings page.

Display genuine Disabled, Searching, Fixed, Unavailable or Error states.

Test rapid toggling and concurrent clients.

## PHASE 8 — NUXEL MAPS

Open the actual Nuxel Maps application in the foreground.

Disable internet positioning and assisted GNSS.

Enable GPS and press Locate Me.

Verify:

- Real satellite-derived location.
- Correct map marker.
- Accuracy circle.
- Fresh timestamp.
- Actual physical movement.
- Continuous position updates.
- GPS OFF cancellation.
- GPS ON reacquisition.

Fix any issues and repeat until successful.

## PHASE 9 — GNOME MAPS

Install GNOME Maps through Nuxel Software, preferably `org.gnome.Maps` for ARM64 if available.

Open the real application in the foreground.

Grant legitimate location permission.

Use the current-position button.

Verify GNOME Maps receives the same genuine position as Nuxel Maps through standard native Linux location interfaces.

Test permission revocation, GPS OFF/ON transitions, movement and reacquisition.

Do not replace GNOME Maps with a diagnostic script.

BOTH actual Maps applications are mandatory.

Also verify Nuxel Weather receives genuine GNSS location independently of internet-based positioning.

## PHASE 10 — OFFLINE SATELLITE NAVIGATION

Test standalone positioning under clear outdoor sky.

Disable internet positioning and assistance.

Arrange alternate recovery access before disabling ZeroTier connectivity.

Prove GNSS positioning works without internet connectivity.

Cached map tiles are acceptable.

Measure cold and warm time to first fix, position accuracy and actual movement.

Verify no network-derived fallback occurs.

## PHASE 11 — REBOOT PERSISTENCE

Perform three controlled reboot scenarios:

1. GNSS ON, internet positioning OFF.
2. GNSS OFF, internet positioning ON.
3. Master location services OFF.

Verify persisted preferences, GPS tile state, actual receiver lifecycle, GeoClue and application permissions.

Test both Maps applications after reboot.

Verify automatic GNSS reacquisition where applicable.

Test suspend/resume, provider restart, concurrent applications and rapid GPS toggling.

Package everything into the actual Nuxel rootfs and update mechanism.

No temporary `/tmp` binaries or manual SSH commands should be required for ordinary operation after reboot.

## PHASE 12 — REGRESSION AND FINALIZATION

Coordinate with PR #128.

Verify there are no regressions in:

- Accelerometer.
- Gyroscope.
- Auto-rotation.
- Calls and SMS.
- Audio.
- Wi-Fi.
- Bluetooth.
- Mobile data.
- Graphics.
- Touch.
- Boot performance.

Run all relevant C, Python, JavaScript, systemd and packaging tests.

Fix actionable failures.

Update the existing state and results documentation.

Record genuine measured results, source/build hashes and a complete acceptance matrix.

Keep private coordinates, credentials, device identifiers, PINs and vendor binaries out of Git.

Commit and push all relevant changes to `cs/pwn-gnss-final`.

Update PR #127.

Do not merge to main or publish a release without explicit owner approval.

Do not flash a boot image unless a concrete kernel-level blocker establishes that it is necessary and the owner explicitly approves it.

## DEFINITION OF DONE

- Genuine physical receiver communication.
- Persistent native firmware initialization.
- Real GNSS measurement decoding.
- Genuine native satellite positioning.
- Nuxel Maps working.
- GNOME Maps working.
- Nuxel Weather integration.
- Independent location-source preferences.
- Actual GPS Quick Settings lifecycle.
- Standalone positioning without internet.
- Persistent operation after reboot.
- Stable coexistence with SSP sensors.
- ZERO ANDROID USERSPACE DEPENDENCIES.

Continue through all actionable blockers. If physical authorization or sensor-agent coordination temporarily prevents a hardware operation, continue the independent navigation and protocol implementation work.

NO FAKE FIXES.

NO GUESSED PROTOCOLS.

NO REPEATING FIRST LIGHT FOR THE SAKE OF FIRST LIGHT.

SATELLITE PENGUIN VII — FIND OUT WHERE THE WoNQ WE ARE.

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.

I explicitly authorize one bounded, supervised S2 BCM47752 RAM firmware initialization and GNSS acquisition trial using the proven native loader.

Coordinate exclusive hardware ownership with the sensor agent first. Keep the receiver powered within the approved supervised session for genuine measurement acquisition and satellite positioning tests.

Maintain independent recovery, verified cleanup and manual power-off authority.

No speculative regulator cold-cycling, uncontrolled retries, boot flashing or partition writes are authorized.
