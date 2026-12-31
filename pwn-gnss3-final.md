# OPERATION PWN GNSS FINAL III — SATELLITE PENGUIN FIRST LIGHT

## NATIVE BROADCOM GNSS — REAL SATELLITE FIX — GNOME MAPS — NUXEL MAPS — PERSISTENT PRODUCTION FUNCTIONALITY

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: https://github.com/illdynamics/nuxel/pull/127

Starting checkpoint: `4c107171` or newer.

Target: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820.

Current estimated implementation progress: 70%.

You are the lead native Linux GNSS, Broadcom embedded firmware, positioning protocol, kernel and system integration engineer.

Your mission is to finish the actual physical GNSS implementation. Do not spend another entire session repeating already verified infrastructure work.

## PHASE 0 — RECOVER AND VERIFY

Read completely:

- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- `docs/hardware/gps/PWN-GNSS-SSP-COORDINATED-FINISH.md`

Inspect the latest commit and all changes since `7f090ec8`.

Connect to my Nuxel handset over ZeroTier:

`ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99`

Verify host identity, installed kernel, current deployment hashes, active services and rollback availability. The Windows hostname and OS identification are intentional spoofing.

I authorize reversible GNSS-related userspace development, deployment, testing and operation of the relevant applications in the foreground on my handset.

Coordinate with any concurrent agents working on the phone, especially `cs/pwn-sens-final`.

Do not overwrite another agent's newer deployment.

Do not commit local credentials, proprietary vendor binaries, personal coordinates or untracked prompt files.

Run the new regression tests from `4c107171`. Fix any failures and verify the updated GeoClue helper and Settings behavior.

The previous session established 95 passing tests. Preserve that baseline.

## PHASE 1 — PHYSICAL GNSS FIRST LIGHT

This is now the primary mission.

Current hardware evidence:

- Broadcom firmware identity verified.
- Matching embedded firmware container recovered.
- Native BBD framing and downloader infrastructure available.
- Matching original LHD binary available.
- Native transport and replay tests passing.
- Physical MCU still shutdown/resetting.
- No live ROM identity response.
- No firmware acceptance or genuine positioning solution.

Inspect the latest shared SSP agent findings.

Establish the exact safe physical bring-up sequence for this deployed kernel.

Prepare the bounded supervised S1 ROM identity trial and obtain explicit owner approval for its execution.

Require a valid, attributable physical ROM response. Verify the expected ROM identity against the matched protocol evidence rather than assuming it must equal the post-download application ASIC identity.

After S1 passes, prepare the separate S2 firmware download and application start trial and obtain its scoped authorization.

Validate actual operation acknowledgments and application-level response. Confirm physical MCU execution and preserve shared sensor functionality.

Do not fabricate ESW:READY.

Do not bypass kernel reset gating or experimental authorization checks.

Do not perform speculative regulator cold-cycling.

If the ROM trial fails, diagnose its actual root cause. Examine transport ownership, driver state, firmware compatibility, power sequencing, IRQ handling, synchronization and the exact installed kernel.

If a kernel change is genuinely necessary, prepare the minimal proven change offline with regression tests and rollback instructions. Obtain explicit owner authorization before flashing.

## PHASE 2 — RECOVER THE GNSS POSITIONING ENGINE

The previous session recovered matching Samsung Android 10 artifacts from `G975FXXS9DTK9` vendor.img.

These include:

- Matching lhd, SHA-256 beginning `6362e80d`.
- Matching Samsung gpsd, SHA-256 beginning `50244738`.
- Matching libwrappergps.so.

They are available owner-locally. Find and reuse the extracted artifacts and previous analysis.

The previous agent established that the GlPe position engine and ME2PE measurement stream live in Samsung gpsd.

Deep-analyze the architecture and determine:

- Whether firmware emits complete position solutions.
- Whether firmware only exports raw satellite measurements.
- Where navigation solutions are calculated.
- The acquisition start/stop contract.
- Position validity, time, accuracy and fix-quality semantics.
- Satellite status and constellation support.
- Assistance data and network dependencies.

Use lawful offline binary inspection, isolated emulation, reproducible protocol analysis and independently validated reference vectors.

Recover actual message formats and behavior. Do not guess RPC IDs, structures or coordinate values.

If positioning is calculated host-side, investigate a genuinely native Linux implementation of the required positioning pipeline rather than introducing an Android compatibility dependency.

Implement the required native decoder and positioning functionality.

Add tests for malformed messages, invalid coordinates, invalid fix flags, timestamps, stale data, cancellation, timeout, reconnect and stream resynchronization.

A coordinate is only accepted as GNSS if its physical satellite origin has been established.

## PHASE 3 — PRODUCTION NATIVE GNSS PROVIDER

Complete the native GNSS service.

It must provide:

- Single ownership of the receiver transport.
- Safe, demand-driven receiver power management.
- Start/stop and acquisition leases.
- Genuine satellite positions.
- Receiver-derived timestamp and accuracy information.
- Searching, unavailable, error and fix states.
- Satellite count and constellation information only if genuinely supported.
- Bounded recovery after errors.
- Clean shutdown and restart.
- Zero Android userspace dependencies.

Integrate it into Nuxel Bridge and the supported standard GeoClue2/portal interfaces.

Both Nuxel Maps and GNOME Maps must be able to consume the same real positioning source.

Do not create a fake replacement GeoClue service.

Do not use the proprietary binary `/dev/ttyBCM` stream directly as if it were NMEA.

## PHASE 4 — VERIFY THE NEW GEOCLUE POLICY IMPLEMENTATION

Do not redo the existing helper architecture unnecessarily.

The previous agent implemented and deployed:

- Root-owned GeoClue reconciliation.
- Runtime systemd path watcher.
- IP/Wi-Fi configuration readback.
- Boot ordering.
- Rootfs packaging and live deployment mapping.
- Verified network-only and GNSS-only configuration transitions.

The latest offline commit fixes ambiguous readback, duplicate/missing configuration values, potential blocking restart dependencies and Settings polling races.

Test the complete updated implementation.

Verify:

- Mixed IP/Wi-Fi values cannot be falsely reported as disabled.
- A failed helper or failed restart cannot be presented as complete enforcement.
- GeoClue actually reloads its configuration.
- Native and Flatpak clients cannot retain unauthorized location access.
- Rapid policy changes converge correctly.
- No stale or in-flight coordinate survives source revocation.
- Missing or malformed policy fails closed.
- The actual provider consumes no forbidden network positioning data.

Do not confuse matching configuration files or a queued systemd restart with verified live provider enforcement.

## PHASE 5 — COMPLETE GPS QUICK SETTINGS AND LOCATION SETTINGS

GPS Quick Settings must control the real GNSS lifecycle.

GPS ON:

- Enable the master location policy if necessary.
- Enable the GNSS source.
- Make the native receiver available for authorized acquisition.
- Preserve all unrelated positioning preferences.
- Show actual receiver state.

GPS OFF:

- Disable GNSS acquisition.
- Revoke GNSS leases.
- Prevent stale satellite positions from being delivered.
- Safely release receiver resources.
- Preserve internet positioning preferences.

No direct raw hardware power bypass from the UI.

Settings > Location & GPS must expose independent persistent source preferences.

Required controls:

1. Master location switch.
2. GPS/GNSS satellite positioning.
3. Internet positioning.
4. Assisted GNSS when actually supported.

Investigate and implement more granular controls where real provider support exists:

- Wi-Fi positioning.
- Cellular/mobile network positioning.
- IP geolocation.
- Satellite constellation selection.
- Supported accuracy or acquisition modes.

Only expose controls that genuinely work. If a capability is unavailable, state that explicitly instead of pretending it is supported.

Prevent Settings refreshes from overwriting pending edits. Verify that Settings only modifies intended fields and does not accidentally overwrite Quick Settings changes.

Verify actual policy, receiver availability, effective provider state and persisted preferences separately.

## PHASE 6 — REAL NUXEL MAPS AND GNOME MAPS TESTING

Both applications are mandatory.

Install GNOME Maps using Nuxel Software, preferably `org.gnome.Maps` for the supported ARM64 remote.

Open both applications in the foreground on the handset. I want to see them actually working.

### Nuxel Maps

- Disable internet positioning and assisted GNSS.
- Enable GPS.
- Press the real current-location button.
- Obtain a genuine satellite fix.
- Verify marker, accuracy circle, timestamp and source.
- Physically move the phone and verify location changes.
- Switch GPS off while the application is open.
- Confirm satellite acquisition and new satellite position delivery stop.
- Switch GPS back on and obtain another genuine fix.

### GNOME Maps

- Launch the actual application.
- Grant legitimate location permission.
- Use its real current-location control.
- Confirm it receives satellite positioning through the standard native Linux location stack.
- Compare its result with the native receiver and Nuxel Maps.
- Test GPS OFF/ON transitions and permission revocation.

Do not substitute network positioning or another application as a GNOME Maps pass.

### Nuxel Weather

Verify it can use the genuine satellite location independently of internet positioning.

Internet access for map tiles and weather forecast content is separate from network-based location determination.

### Offline GNSS

Under clear outdoor sky, disable internet positioning and assistance.

Obtain a genuine satellite fix without internet connectivity.

Arrange alternative recovery access before disabling connectivity that is required for ZeroTier SSH.

Record actual cold and warm time-to-first-fix, accuracy and repeatability.

Do not inject coordinates or use mock providers for physical acceptance.

## PHASE 7 — REBOOT PERSISTENCE

Mandatory.

Package the complete implementation in all relevant Nuxel installation, update and rootfs build paths.

No temporary SSH-only setup. No manually launched production daemon. No runtime experimental authorization marker silently recreated at boot.

Perform controlled reboot testing with:

- GNSS enabled and internet positioning disabled.
- GNSS disabled and internet positioning enabled.
- All location services disabled.

After each reboot, verify:

- Persisted preferences.
- Effective GPS Quick Settings state.
- Actual service state.
- Correct receiver lifecycle.
- Correct GeoClue configuration.
- No stale location delivery.
- Successful reacquisition when authorized.
- Nuxel Maps.
- GNOME Maps.

Test suspend/resume and simultaneous location clients.

Investigate the unexpected reboot observed during the previous session without assuming it was caused by GNSS. Coordinate with concurrent agents.

Verify no regressions in SSP sensors, telephony, Wi-Fi, Bluetooth, mobile data, graphics and boot stability.

## PHASE 8 — FINALIZE

Update the current-state and final-results documents with actual evidence.

Run all relevant native C, Python, JavaScript, systemd, packaging and integration regression tests.

Fix failures. Retry.

Keep an explicit distinction between:

- SOURCE_VERIFIED
- HOST_TESTED
- BUILT
- DEPLOYED
- LIVE_HARDWARE
- OWNER_VERIFIED
- BLOCKED
- NOT_TESTED

Commit and push all relevant changes to `cs/pwn-gnss-final`.

Update PR #127 with a truthful acceptance matrix and remaining limitations.

Do not merge to main or publish a version without my explicit approval.

## DEFINITION OF 100%

The physical receiver initializes.

The firmware actually executes.

Genuine satellite positions are decoded or calculated natively.

Nuxel Maps works.

GNOME Maps works.

GPS Quick Settings control actual GNSS functionality.

Independent location services are configurable and enforced.

Standalone satellite positioning works without internet.

Everything survives reboot.

No Android userspace dependency.

Continue resolving all actionable blockers. If a genuine hardware approval or physical owner action is required, ask for that specific prerequisite and complete independent work in the meantime.

NO FAKE FIXES.

NO MOCK PROVIDERS CLAIMED AS REAL.

NO REPORT-ONLY COMPLETION.

NO TEMPORARY GNSS IMPLEMENTATION.

OPERATION SATELLITE PENGUIN FIRST LIGHT — LET'S GET THIS BIRB TALKING TO SATELLITES.

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
