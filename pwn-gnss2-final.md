# OPERATION PWN GNSS FINAL — SATELLITE PENGUIN ENDGAME

## FULL NATIVE GNSS — FIRST LIGHT — APPLICATION VERIFICATION — REBOOT PERSISTENCE

You are the lead embedded Linux, GNSS, Broadcom firmware protocol, kernel driver and native application integration engineer for Nuxel.

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

Pull request: https://github.com/illdynamics/nuxel/pull/127

Target: Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos 9820.

Starting checkpoint: `4f82a406` or newer.

Current estimated implementation progress: 65%.

Your mission is to bring this to 100% genuine, physically verified, persistent native Linux GNSS functionality.

## PHASE 0 — RECOVER THE CURRENT STATE

Read all of these documents completely:

- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`

Inspect the latest commit and all changes introduced since `e9070eb2`.

Do not discard previous validated implementations. Do not start the project over.

Connect to the actual Nuxel handset over ZeroTier SSH:

`ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99`

Verify host identity and the exact installed kernel. The Windows hostname and OS identification are intentional spoofing.

Preserve the current working boot image, recovery access, existing hardware functionality and rollback options.

You are authorized to build, test and deploy reversible GNSS-related userspace improvements to my handset and operate the relevant applications in the foreground. Coordinate with other active hardware development agents before touching shared SSP resources.

Obtain scoped owner approval for physical S1/S2 receiver initialization trials, risky hardware resets or boot flashing.

## PHASE 1 — DESTROY THE REMAINING BROADCOM BLOCKER

Current evidence:

- Native BBD transport infrastructure exists.
- Matching embedded firmware has been identified.
- Firmware download and version RPC semantics have been partially recovered.
- Offline protocol tests pass.
- The physical MCU remains uninitialized.
- No genuine receiver-originated satellite position has been obtained.

Deep-analyze the exact deployed kernel, Broadcom BBD driver, SSP implementation, firmware metadata, initialization sequence and matched vendor artifacts.

Coordinate with `cs/pwn-sens-final` and inspect its latest progress. Recover any relevant verified shared infrastructure without wholesale merging unrelated work.

Recover the remaining GNSS acquisition, receiver start/stop, satellite status and position-solution RPC semantics from matching vendor artifacts, including owner-local gpsd/libwrappergps/lhd binaries where available.

Use offline disassembly, isolated emulation, protocol replay and source-backed analysis.

Implement the remaining native functionality.

Prepare and execute the separately approved bounded S1 ROM identity and S2 firmware initialization trials.

Prove genuine firmware execution using validated application-level responses. Do not infer firmware execution from transport ACKs, firmware file presence or synthetic READY messages.

Implement a robust native daemon that:

- Owns the GNSS transport and power lifecycle safely.
- Supports start, stop, cancellation and demand-based acquisition.
- Handles disconnects, timeouts and bounded recovery.
- Decodes real receiver-originated coordinates.
- Exposes valid fix timestamps, accuracy and provenance.
- Exposes satellite count, constellation information and signal quality only when actually supported by verified receiver data.
- Supports stable operation without Android userspace.

Do not attach generic gpsd directly to the proprietary binary `/dev/ttyBCM` stream.

Do not bypass the existing safety gates or fabricate ESW:READY.

Do not perform a TWRP flash unless a concrete kernel-level blocker establishes that it is necessary and the owner explicitly approves it.

## PHASE 2 — COMPLETE SYSTEM-WIDE GNSS INTEGRATION

Implement a genuine native GNSS provider and integrate it with:

- Nuxel Bridge.
- GeoClue2.
- Standard Linux location APIs.
- XDG Desktop Portal location access where supported.
- Nuxel application permissions.
- GTK and Flatpak applications.

Ensure Nuxel Maps and GNOME Maps obtain positions originating from the same real hardware receiver.

No fake GeoClue provider, hardcoded coordinates or relabelled network positions.

Fix the existing GeoClue source-policy helper integration.

The unprivileged bridge cannot gain root simply by executing a root-owned shell script. Implement a narrowly scoped, properly packaged privileged reconciliation mechanism using the existing system architecture.

Ensure configuration changes affect running GeoClue clients, not just the configuration file on disk.

Verify boot ordering, runtime policy enforcement, daemon lifecycle, configuration precedence, permissions and native application revocation.

Do not broaden sudo permissions or make system configuration directories generally writable.

## PHASE 3 — GPS QUICK SETTINGS

Finish the GPS Quick Settings tile implementation introduced in `4f82a406`.

The tile MUST control the actual GNSS source preference and native receiver lifecycle.

GPS ON:

- Enable the master location policy if necessary.
- Enable the GNSS source.
- Make the native receiver available for authorized acquisition.
- Display the actual hardware/provider status.
- Preserve the existing internet positioning preference.

GPS OFF:

- Disable GNSS acquisition.
- Cancel relevant acquisition leases.
- Invalidate satellite fixes and prevent stale fixes from being reused.
- Release GNSS resources and power safely when no shared hardware dependency requires them.
- Preserve internet positioning preferences.

Never allow the GPS tile to directly bypass the native daemon and force the hardware rail ON.

Verify that the tile is synchronized with Settings, backend policy and actual provider status.

Distinguish enabled, searching, genuine fix, unavailable and error states.

Test repeatedly while both map applications are running.

## PHASE 4 — LOCATION SETTINGS

Complete Settings > Location & GPS.

Provide these independently configurable, persistent controls:

1. Master location services.
2. GPS/GNSS satellite positioning.
3. Internet/network positioning.
4. Assisted GNSS, when implemented.

Investigate independent Wi-Fi positioning, mobile/cellular positioning and IP-based positioning. Implement separate controls where the real underlying provider supports them.

Investigate supported satellite constellations, accuracy settings and acquisition modes. Only expose genuine configurable capabilities. Do not add nonfunctional placeholders.

Make settings changes atomic. Preserve unrelated preferences when updating one source.

Prevent periodic UI status polling from overwriting unsaved user selections.

Clearly display the difference between user intent, effective policy, provider availability, active acquisition and a genuine fix.

The required source-policy matrix is:

- Master OFF: no location delivery.
- GNSS ON, internet OFF, assistance OFF: genuine standalone satellite positioning only.
- GNSS OFF, internet ON: approximate network positioning only.
- GNSS ON, internet ON: genuine GNSS preferred, with explicitly identified network fallback.
- Both sources OFF: no position.
- Assistance OFF: no assistance downloads or assistance-provider traffic.

Map tile downloads and weather forecast requests remain separate from internet-based positioning.

Ensure no stale cache, in-flight request or third-party application bypasses these settings.

## PHASE 5 — REAL APPLICATION TESTING

Run both map applications in the foreground on the physical handset. I want to be able to see the actual applications working.

### TEST A — NUXEL MAPS

Open Nuxel Maps.

Enable GPS. Disable internet positioning and assisted GNSS.

Press the real Locate Me/current-location control.

Obtain a genuine satellite fix.

Verify the current-position marker, accuracy circle, source provenance and timestamps.

Confirm position updates when the device physically moves.

Toggle GPS OFF while Nuxel Maps is active. Verify satellite acquisition stops and stale coordinates cannot be treated as fresh.

Toggle GPS ON again and reacquire a genuine satellite fix.

### TEST B — GNOME MAPS

Install GNOME Maps through Nuxel Software, using `org.gnome.Maps` if available for the installed ARM64 Flatpak remote.

Open GNOME Maps in the foreground.

Grant normal location permissions through the supported native mechanism.

Press the real current-position control.

Verify that GNOME Maps receives an actual hardware-originated satellite position through the standard Linux location stack.

Compare its position and timestamp with the native receiver and Nuxel Maps.

Test permission revocation and GPS OFF/ON transitions.

Do not substitute a different application and claim that GNOME Maps passed.

### TEST C — NUXEL WEATHER

Verify that Nuxel Weather can consume the same native satellite position while internet positioning is disabled.

Forecast HTTP traffic is permitted when the user has network connectivity. It must not be used as an alternative positioning source in GNSS-only mode.

### TEST D — TRUE OFFLINE SATELLITE POSITIONING

Under clear outdoor sky, disable internet positioning and assisted GNSS.

Perform a genuine satellite acquisition without internet connectivity, using a recovery-safe, owner-approved procedure.

Verify that the resulting coordinates originate exclusively from the physical GNSS receiver.

Use cached map tiles where available.

Never lose the only working remote recovery connection without arranging an alternative.

## PHASE 6 — REBOOT PERSISTENCE

THIS IS MANDATORY.

No temporary SSH-only setup. No manually started production daemons. No fragile files that disappear after reboot.

Package and integrate all necessary components into the actual Nuxel installation and future image build paths.

Ensure:

- Source preferences persist.
- GNSS lifecycle is restored correctly.
- GPS Quick Settings reflect the persisted policy.
- GeoClue correctly consumes native GNSS.
- Location permissions persist.
- Disabling GPS remains effective after reboot.
- The receiver can reacquire a genuine position after reboot.
- Runtime state is recreated safely without preserving experimental authorization bypasses.

Perform at least three reboot cycles, covering both enabled and disabled GNSS preferences.

After reboot, retest Nuxel Maps and GNOME Maps.

Test suspend/resume, repeated acquisition, concurrent clients, provider restart and safe recovery after errors.

Check for regressions in sensors, telephony, Wi-Fi, Bluetooth, mobile data, graphics and boot stability.

## PHASE 7 — TEST EVERYTHING AND FINALIZE

Run all existing relevant Python, C, JavaScript, systemd, packaging and integration tests.

Run the new regression tests added by the latest commits.

Fix failures and retry.

Do not disable tests merely to obtain a passing result.

Update:

- `pwn-gnss-final-current-state.md`
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`
- Relevant hardware documentation and installation manifests.

Maintain an explicit acceptance matrix distinguishing offline simulation, source verification, live deployment, physical receiver verification and owner verification.

Record genuine TTFF, accuracy, repeatability, satellite information when supported, source policy enforcement and reboot results.

Keep private coordinates, proprietary binaries, authentication secrets and personal information out of Git.

Commit and push all relevant completed changes to `cs/pwn-gnss-final`.

Update PR #127 with the actual results.

Do not merge into main or publish a version without explicit authorization.

## DEFINITION OF DONE

The mission is complete only when:

- The physical Broadcom receiver initializes successfully.
- Genuine satellite coordinates are received and decoded.
- Native GNSS works without Android userspace.
- Nuxel Maps shows the real position.
- GNOME Maps shows the real position.
- GPS Quick Settings control the GNSS lifecycle.
- Independent location source controls are actually enforced.
- Standalone positioning works without internet.
- All functionality survives reboot.
- Relevant regression tests pass.

Continue through every actionable blocker. If a hardware prerequisite requires my physical involvement or approval, provide the exact action required and complete all other independent work.

NO HALF-ASSING.

NO FAKE FIXES.

NO NETWORK LOCATION PRETENDING TO BE GPS.

NO TEMPORARY SOLUTION THAT BREAKS AFTER REBOOT.

OPERATION SATELLITE PENGUIN — GET THAT REAL FIX!

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
