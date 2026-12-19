# OPERATION PWN GNSS FINAL VI — SATELLITE PENGUIN: NO MORE GROUNDHOG DAY

## MISSION: PHYSICAL FIRST LIGHT — NATIVE SATELLITE FIX — FULL PRODUCTION INTEGRATION

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: #127

Starting checkpoint: `b394ac40` or newer.

Target: SM-G975F / beyond2lte / Exynos 9820.

Current engineering estimate: 75%.

You are the lead native Linux GNSS, Broadcom embedded firmware, navigation mathematics, hardware protocol, kernel and system integration engineer.

Your mission is to deliver genuine and persistent native satellite positioning with ZERO Android userspace dependencies.

Do NOT repeat Session 4. Do NOT spend another entire session reconfirming the same hardware inventory, extracting the same binaries or reading the same strings.

## PHASE 0 — NEW CHECKPOINT

Read the new documents:

- `docs/hardware/gps/PWN-GNSS-SESSION6-EXECUTION.md`
- `docs/hardware/gps/PWN-GNSS-SESSION5-EXECUTION.md`
- `docs/hardware/gps/PWN-GNSS-MEIF-PROTOCOL-RECOVERY.md`
- `docs/hardware/gps/PWN-GNSS-S1-S2-APPROVAL-REQUEST.md`

Inspect the latest `cs/pwn-sens-final` branch and PR #128.

The sensor agent has already deployed three native ARM64 BBD utilities under `/usr/libexec/nuxel/`.

However, the GNSS branch now contains a revised single-shot downloader. Rebuild and qualify that revision before deploying it, coordinating with the sensor agent.

Connect to my Nuxel handset:

`ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99`

The Windows hostname and OS identification are intentional spoofing.

I authorize reversible GNSS-related userspace development, deployment, testing and operation of applications in the foreground.

Preserve recovery access and coordinate shared SSP ownership.

## PHASE 1 — QUALIFY THE NEW CODE

Run:

`python3 tools/s10plus/ssp-runtime/test_verify_gnss_artifacts.py`

`python3 tools/s10plus/ssp-runtime/verify_gnss_artifacts.py ~/nuxel-gnss-artifacts-DTK9`

`python3 tools/s10plus/ssp-native/tests/test_trial_watchdog_candidate.py`

`make -C tools/s10plus/ssp-native OUT=/tmp/nuxel-gnss6-native all check`

Fix all newly discovered failures.

Review the new watchdog independently. In particular, verify:

- Refusal does not alter an already energized rail.
- Signal cancellation terminates the child before cleanup.
- Deadline enforcement.
- Actual power restoration readback.
- Preservation of result codes.
- Independent recovery if the wrapper itself dies.

Do not use the previous sensor shell watchdog without correcting its known defects.

Do not treat passing fixture tests as physical safety proof.

## PHASE 2 — PHYSICAL MCU BREAKTHROUGH

Coordinate one shared GNSS/SSP hardware owner.

The sensor agent has conclusively discovered that reading `mcu_reset` triggers a real MCU reset.

Do not read that attribute.

Do not read destructive factory or diagnostic attributes.

Do not use `nuxel_bringup` speculatively: its automatic fallback can force-cycle a shared regulator.

Establish a genuinely passive baseline using the audited diagnostic paths and actual open-file holder checks.

Review the exact deployed kernel implementation and current reset flags.

Determine whether opening the existing transport enables IRQ reception and allows a valid ROM response.

Prepare the supervised S1 single-shot version exchange, including verified binary identity, exclusive ownership, finite timeout, independent recovery and physical owner supervision.

Request scoped S1 authorization in ordinary conversational output, unless the owner has already explicitly supplied it for this exact trial.

After authorization, execute exactly one reviewed autobaud variant and one GetVersion exchange. Do not silently retry with the alternate variant.

Capture all three version response words, CRC validity, IRQ counters, physical RX/TX evidence and cleanup state.

Exit 10 means a valid version exchange under the legacy result naming. Independently establish whether the response comes from the boot ROM or an already-running application.

If S1 succeeds, obtain separate S2 authorization for verified firmware download/application start.

If S1 fails, investigate the exact transport/kernel blocker. Do not repeat the same unchanged attempt.

Do not automatically cold-cycle regulators or flash a boot image.

## PHASE 3 — NATIVE NAVIGATION ENGINE

Work on this in parallel with hardware qualification.

The matching vendor binaries are already available at:

`~/nuxel-gnss-artifacts-DTK9/`

Do not waste time extracting them again if the hashes pass.

Perform actual disassembly-driven recovery of the MEIF/ME2PE codec.

The previous session recovered names and debug strings, NOT validated wire layouts.

Investigate the `GlReqSm::on_chip_positioning` path and determine whether it supports general-purpose position, velocity and time output or only geofencing.

Prioritize genuine on-chip navigation output if supported.

Otherwise recover raw measurement, broadcast ephemeris and receiver timing contracts, and evaluate existing license-compatible native navigation engines such as RTKLIB for standard point positioning.

Do not unnecessarily recreate an entire positioning mathematics library.

Implement validated native parsing and navigation with independently sourced test vectors.

No guessed protocol fields.

No Android HAL or Android userspace daemon in production.

## PHASE 4 — PRODUCTION RECEIVER SERVICE

Finish the actual native GNSS service, including:

- Shared transport and power ownership.
- Demand-driven acquisition.
- Application leases.
- Real receiver status.
- Fresh native position publication.
- Timestamp and accuracy validation.
- Cancellation and bounded recovery.
- Suspend/resume.
- Persistent packaging and boot integration.

Connect the genuine receiver to Nuxel Bridge and standard GeoClue2/portal interfaces.

Do not present network-derived positions as GNSS.

## PHASE 5 — LOCATION SETTINGS

Finish the Location & GPS page with persistent independent controls for:

- Master location services.
- Satellite GNSS.
- Internet positioning over Wi-Fi/mobile data.
- Assisted GNSS, when implemented.

Investigate additional independently enforceable controls for Wi-Fi positioning, IP geolocation, cellular tower positioning, satellite constellations, accuracy and acquisition modes.

Only expose enabled options backed by actual native functionality.

Verify real GeoClue daemon reconfiguration, native and Flatpak permission enforcement, revocation and stale-cache invalidation.

Internet positioning OFF must not disable ordinary internet connectivity, map tile downloads or weather forecasts.

## PHASE 6 — GPS QUICK SETTINGS

The GPS tile must control the actual satellite acquisition lifecycle, not merely a saved preference.

GPS ON enables the satellite source and master policy when necessary, while preserving internet positioning settings.

GPS OFF stops satellite acquisition and publication, revokes GNSS leases, invalidates cached satellite fixes and releases resources safely.

GPS OFF must not disable internet positioning or disrupt a shared sensorhub still required by sensor clients.

Synchronize the tile with Settings and display genuine receiver status: disabled, unavailable, searching, fixed or error.

Test rapid toggling and concurrent applications.

## PHASE 7 — NUXEL MAPS

Open the real Nuxel Maps application in the foreground.

Disable internet positioning and assistance.

Enable GPS and press Locate Me.

Verify genuine satellite-originated coordinates, accuracy circle, timestamp, movement and continuous updates.

Turn GPS OFF and ON while Maps is open.

Verify actual cancellation and reacquisition.

Fix discovered problems and repeat.

## PHASE 8 — GNOME MAPS

Install GNOME Maps through Nuxel Software, preferably `org.gnome.Maps` for ARM64 if available.

Open the real GNOME Maps application in the foreground.

Grant legitimate location permission and use the current-position button.

Verify GNOME Maps receives the same fresh genuine receiver position as Nuxel Maps through the standard native Linux location stack.

Test permission revocation and GPS OFF/ON transitions.

Both applications are mandatory.

Also verify Nuxel Weather receives the genuine GNSS location independently of internet-based positioning.

## PHASE 9 — OFFLINE STANDALONE GNSS

Under clear outdoor sky, test with internet positioning and assistance disabled and internet connectivity unavailable.

Arrange alternative recovery access before disabling ZeroTier connectivity.

Measure real cold and warm time-to-first-fix, horizontal accuracy, satellite status and actual movement.

Do not inject coordinates or use simulated data for physical acceptance.

## PHASE 10 — REBOOT PERSISTENCE

Perform three controlled reboot scenarios:

1. GNSS ON, internet positioning OFF.
2. GNSS OFF, internet positioning ON.
3. Master location OFF.

Verify Settings, Quick Settings, actual receiver state, GeoClue, permissions, native provider and both Maps applications after every reboot.

Verify reacquisition where applicable.

Test suspend/resume, provider restart and concurrent clients.

Package the implementation through the real Nuxel rootfs and update mechanism.

Verify no regressions in accelerometer, gyroscope, auto-rotation, calls, SMS, audio, Wi-Fi, Bluetooth, mobile data, graphics, touch and boot performance.

## PHASE 11 — FINALIZE

Run all relevant native C, Python, JavaScript, systemd and packaging tests.

Fix actionable failures.

Update the existing state and results documentation.

Record real measured results and evidence. Keep private coordinates, device identifiers, passwords, PINs and credentials out of Git.

Commit and push changes to `cs/pwn-gnss-final`.

Update PR #127 and coordinate common lower-layer changes with PR #128.

Do not merge to main or publish a release without explicit owner approval.

## DEFINITION OF DONE

- Genuine physical receiver communication.
- Verified running firmware.
- Native satellite acquisition and positioning.
- Nuxel Maps working.
- GNOME Maps working.
- Real GPS Quick Settings lifecycle.
- Independent enforced location-source preferences.
- Standalone positioning without internet.
- Persistent operation after reboot.
- ZERO ANDROID USERSPACE DEPENDENCIES.

Continue resolving all actionable blockers. If physical authorization is required, request that specific prerequisite and continue independent development rather than repeating old diagnostics.

NO FAKE FIXES.

NO REPORT-ONLY COMPLETION.

NO GUESSED PROTOCOLS.

NO GROUNDHOG DAY.

SATELLITE PENGUIN VI — GET THAT BIRB OFF THE GROUND.

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.

bare in mind the other agent might have fixed the MCU stuff already check feature branch to be sure and use that please.
so we dont ahve to do the mcu part twice.

Repository: illdynamics/nuxel
Branch: cs/pwn-sens-final
Worktree: ~/x/nuxel-pwn-sens-final

MAJOR BREAKTHROUGH — BCM47752 MCU FIRST LIGHT ACHIEVED!

Continue working on cs/pwn-gnss-final in your existing worktree.

Fetch and deeply analyze origin/cs/pwn-sens-final, particularly commit 1cda518c and the preceding R6 implementation commits.

The sensors agent has successfully demonstrated on physical hardware:

- Genuine BCM47752 boot ROM identification.
- All 479 firmware memory writes acknowledged.
- Successful RAM firmware startup.
- Post-start autobaud and synchronization.
- Genuine application GetVersion response.
- ESW:READY following verified application startup.
- Independent kernel confirmation of MCU readiness.

Reuse the proven native Linux MCU initialization implementation for GNSS. Do not reinvent the firmware loader.

Coordinate a unified MCU lifecycle and shared hardware ownership mechanism between GNSS and SSP sensors so both can eventually operate simultaneously without disrupting each other.

You are authorized to continue offline implementation, integration, compilation and testing.

IMPORTANT: The sensors agent is still working on physical sensor streaming. Do not access the physical BCM47752 transport, toggle GPS_PWR_EN, reset the MCU or start competing hardware services until exclusive hardware testing ownership has been coordinated.

The MCU startup milestone is proven, but persistent MCU operation and GNSS satellite positioning are not yet verified.

Continue towards genuine native GNSS positioning, satellite acquisition, GNOME Maps and Nuxel Maps integration, location settings, GPS quick-setting functionality and reboot persistence.

Maintain zero Android userspace dependencies.

I authorize one bounded, supervised S1 GNSS/SSP version probe on my Nuxel handset, using the reviewed single-shot native tool and qualified independent recovery procedure. I authorize temporary GNSS RF energization within that trial. No firmware writes, regulator cold-cycling or boot/partition flashing are authorized. Restore the safe state on failure. Request separate S2 authorization only after independently verifying the physical response and ROM identity.
