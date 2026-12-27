# OPERATION PWN GNSS FINAL IV — SATELLITE PENGUIN BREAKTHROUGH

## NATIVE GNSS — PHYSICAL FIRST LIGHT — REAL SATELLITE FIX — PRODUCTION PERSISTENCE

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: https://github.com/illdynamics/nuxel/pull/127

Starting checkpoint: `dfcbf77a` or newer.

Target: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820.

Estimated implementation progress: 72%.

You are the lead native Linux GNSS, embedded firmware, Broadcom protocol, positioning engine, kernel and system integration engineer.

Your mission is to achieve 100% genuine, physically verified, persistent native Linux GNSS functionality with ZERO Android userspace dependencies.

Do not spend another entire session reconfirming already established infrastructure. Focus on resolving the remaining actual blockers.

## PHASE 0 — RECOVER CURRENT STATE

Read:

- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- `docs/hardware/gps/PWN-GNSS-SSP-COORDINATED-FINISH.md`

Inspect the latest GNSS branch and the concurrent `cs/pwn-sens-final` branch, PR #128.

Connect to my handset:

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99
```

The Windows hostname and OS identification are intentional spoofing.

I authorize reversible GNSS-related userspace development, deployment, testing and operation of applications in the foreground on my handset.

Preserve the current boot image and recovery access. Coordinate shared SSP ownership with other agents.

The previous session established:

- 97 passing Python tests.
- Passing JavaScript geolocation and Maps checks.
- ARM64 native BBD utilities successfully built.
- Native binaries transferred to `/tmp` on the handset.
- Successful execution of the downloader usage path.
- No physical S1 or S2 trial.
- No genuine satellite fix.

Verify the new regression tests from `dfcbf77a`.

Rebuild the ARM64 utilities when necessary. Do not assume `/tmp` artifacts survive reboot.

Use the updated passive GNSS diagnostic.

Do not use the historical power-toggling diagnostic or blindly read factory/reset sysfs attributes without auditing their handlers.

## PHASE 1 — DESTROY THE PHYSICAL MCU BLOCKER

Current evidence:

- BCM47752KUB1G identified.
- Matching embedded firmware verified.
- MCU shutdown/resetting.
- Factory test returns NG.
- Kernel reports MCU Bin is crashed.
- No validated ROM response.
- No verified firmware execution.

Determine the exact initialization dependency on the installed kernel.

Inspect the verified kernel source, `bcm477x_hello()`, SSI transport, reset handling, IRQ state, power sequencing and BBD ownership.

Coordinate this with the sensor agent. Both missions share this critical dependency.

Prepare the bounded, supervised S1 ROM identity trial.

Obtain explicit scoped owner approval through ordinary conversation before executing it. Do NOT call the unavailable `request_user_input` function. The previous session stopped because of this tool error.

If authorization is unavailable, state the precise required approval in normal output and continue independent positioning protocol work.

For an approved S1 trial:

- Verify rollback and supervision.
- Verify transport ownership.
- Verify the reviewed binary and artifact hashes.
- Establish the correct expected ROM identity.
- Use the existing bounded watchdog and recovery procedures.
- Capture attributable physical response evidence.
- Restore safe state on failure.
- Do not repeatedly retry an unchanged failing sequence.

If S1 succeeds, prepare the separately authorized S2 firmware download/application start trial.

Verify actual firmware acceptance and application execution with the matching post-download identity and independent hardware observables.

Never synthesize ESW:READY.

Never bypass reset gating blindly.

Never use speculative regulator cold-cycling.

If the kernel makes the current ROM trial impossible, establish why, implement the smallest evidence-supported correction offline and provide rollback instructions. Obtain explicit owner authorization before flashing any boot image.

## PHASE 2 — RECOVER THE ACTUAL POSITIONING ENGINE

This is a parallel primary objective, not an optional follow-up.

Locate or re-extract the previously recovered matching vendor artifacts from the owner's Android 10 G975FXXS9DTK9 firmware:

- `lhd`
- Samsung `gpsd`
- `libwrappergps.so`

The previous agent failed to locate these artifacts in its temporary workspace.

Recover the exact previous extraction path or repeat the extraction from the owner-local firmware.

Record complete SHA-256 hashes and artifact provenance in a durable owner-local manifest outside Git.

Deep-analyze the ME2PE measurement stream and GlPe positioning engine.

Establish:

- Acquisition start and stop contract.
- Firmware-to-host measurement messages.
- Whether firmware supplies complete navigation solutions.
- Whether host-side positioning calculations are required.
- Actual position, accuracy, timestamp and validity formats.
- Satellite status and constellation support.
- Assistance dependencies.
- Standalone acquisition requirements.

Use reproducible offline analysis, isolated emulation and validated reference vectors.

Implement a native Linux decoder and, if necessary, a native positioning engine.

Do not invent RPC IDs, structures, satellite counts or position values.

Do not introduce a proprietary Android userspace runtime as a production dependency.

Do not attach ordinary gpsd directly to the binary BBD `/dev/ttyBCM` interface as if it were NMEA.

Add positive and negative regression tests for malformed messages, fix validity, coordinates, timestamps, stale data, cancellation, timeout, reconnect and stream resynchronization.

## PHASE 3 — FINISH THE PRODUCTION GNSS SERVICE

Implement a single-owner native receiver lifecycle.

Required:

- Demand-driven acquisition.
- Correct shared SSP resource ownership.
- Native position publication.
- Real accuracy and timestamp information.
- Searching, fixed, unavailable and error states.
- Safe cancellation and bounded recovery.
- No stale position publication.
- Multiple application acquisition leases.
- Suspend/resume support.
- Automatic recovery from service failures.
- Persistent installation through actual rootfs and update packaging.

Connect the genuine receiver provider to Nuxel Bridge and the supported standard GeoClue2/portal interfaces.

Nuxel Maps and GNOME Maps must consume the same genuine positioning source.

Do not replace GeoClue with a fake service.

## PHASE 4 — LOCATION SETTINGS AND PRIVACY

Finish Settings > Location & GPS.

Provide independent persistent controls for:

1. Master location services.
2. Satellite GNSS positioning.
3. Internet positioning over Wi-Fi/mobile data.
4. Assisted GNSS, when implemented.

Investigate independently configurable:

- Wi-Fi positioning.
- Cellular tower positioning.
- IP geolocation.
- GPS, Galileo, GLONASS and BeiDou constellation preferences.
- Accuracy modes.
- Acquisition modes.

Only expose additional enabled controls when the actual backend supports and enforces them.

Mobile data connectivity alone is not cell-tower positioning.

Maintain existing source preference migration.

Verify actual GeoClue reload completion, not just configuration readback or a queued systemd restart.

Restrictive policy changes must revoke affected clients and invalidate cached and in-flight positions.

Test native GTK and Flatpak clients independently.

Prevent Settings polling from overwriting pending edits or concurrent Quick Settings changes.

Never use internet positioning as a fallback in strict satellite-only mode.

## PHASE 5 — GPS QUICK SETTINGS

The GPS tile must control the actual satellite acquisition lifecycle.

GPS ON:

- Enable the master location policy if necessary.
- Enable the GNSS source.
- Make the native receiver available for authorized acquisition.
- Preserve network and assistance preferences.
- Display truthful receiver state.

GPS OFF:

- Disable satellite acquisition.
- Revoke GNSS leases.
- Invalidate satellite fixes.
- Stop new satellite position publication.
- Release receiver resources safely.
- Preserve internet positioning preferences.

Do not power down a shared sensorhub when a verified sensor client still requires it.

Remove competing legacy raw GPS rail manipulation paths once the production receiver lifecycle owns those resources.

Verify rapid ON/OFF toggling, simultaneous application requests and Settings synchronization.

No synthetic hardware availability.

## PHASE 6 — NUXEL MAPS LIVE TEST

Open the actual Nuxel Maps application in the foreground.

I want to see it working.

Disable internet positioning and assistance. Enable standalone GPS.

Use the actual current-location button.

Obtain a genuine satellite-originated position.

Verify:

- Position marker.
- Accuracy circle.
- Provider timestamp and age.
- GNSS source indication.
- Actual physical movement.
- Continuous position updates.
- GPS OFF while Maps is open.
- GPS ON and successful reacquisition.

Fix any discovered bugs, deploy the fixes and repeat the tests.

## PHASE 7 — GNOME MAPS LIVE TEST

Install GNOME Maps through Nuxel Software, preferably `org.gnome.Maps` for ARM64 if available.

Open the real application in the foreground.

Grant legitimate location permission.

Use its current-location button.

Verify the application receives the genuine receiver position through the standard native Linux location stack.

Compare it with Nuxel Maps and the native GNSS provider.

Test GPS OFF/ON transitions, permission revocation and reacquisition.

Both applications are mandatory.

Do not substitute network location, a different application or a mock provider.

Also verify that Nuxel Weather consumes the same genuine position when internet positioning is disabled.

Map tiles and weather forecast connectivity are separate from network-based positioning.

## PHASE 8 — STANDALONE OFFLINE GPS

Under clear outdoor sky, test GNSS with:

- Internet positioning disabled.
- Assisted GNSS disabled.
- Internet connectivity unavailable.

Arrange alternative recovery access before disabling connectivity required for ZeroTier SSH.

Record actual cold and warm time-to-first-fix, horizontal accuracy, satellite status where supported and repeatability.

Perform physical movement tests.

Distinguish no-sky searching from actual errors.

Do not inject coordinates or use fixtures for physical acceptance.

## PHASE 9 — MANDATORY REBOOT PERSISTENCE

Perform three controlled reboot scenarios:

1. GNSS ON, internet positioning OFF.
2. GNSS OFF, internet positioning ON.
3. All location services OFF.

After each reboot verify:

- Persisted user preferences.
- Effective provider configuration.
- GPS Quick Settings state.
- Actual native receiver lifecycle.
- No stale coordinates.
- Correct application permissions.
- Nuxel Maps.
- GNOME Maps.
- Successful satellite reacquisition where applicable.

Test suspend/resume and application restart.

Ensure the complete implementation is installed through the real Nuxel packaging and update paths.

No manual SSH-only production setup.

No silently recreated experimental authorization marker.

Verify no regressions in:

- Accelerometer, gyroscope and auto-rotation.
- Telephony and SMS.
- Audio.
- Wi-Fi and mobile data.
- Bluetooth.
- Graphics and touch.
- Boot stability.

## PHASE 10 — FINALIZE

Run all relevant native C, Python, JavaScript, systemd, packaging and integration regression tests.

Fix every actionable failure and repeat.

Update:

- `pwn-gnss-final-current-state.md`
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`

Maintain a truthful acceptance matrix distinguishing SOURCE_VERIFIED, HOST_TESTED, BUILT, DEPLOYED, LIVE_HARDWARE, OWNER_VERIFIED, BLOCKED and NOT_TESTED.

Preserve full protocol evidence locally and redact private coordinates.

Commit and push all relevant changes to `cs/pwn-gnss-final`.

Update PR #127.

Do not merge to main or publish a release without explicit owner approval.

## DEFINITION OF 100%

The physical receiver initializes.

The firmware actually executes.

Genuine satellite positions are decoded or calculated natively.

Nuxel Maps works.

GNOME Maps works.

GPS Quick Settings controls the real GNSS lifecycle.

Independent location services are configurable and enforced.

Standalone positioning works without internet.

Everything survives reboot.

ZERO ANDROID USERSPACE DEPENDENCIES.

Continue resolving all actionable blockers. If explicit hardware authorization or physical owner participation is required, request that specific prerequisite in normal output and complete independent work in the meantime.

NO FAKE FIXES.

NO MOCK PROVIDERS CLAIMED AS REAL.

NO REPORT-ONLY COMPLETION.

NO TEMPORARY PRODUCTION IMPLEMENTATION.

OPERATION SATELLITE PENGUIN BREAKTHROUGH — GET THAT BROADCOM BIRB TALKING TO SATELLITES.

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
