# OPERATION PWN GNSS FINAL XII

## SATELLITE PENGUIN — THE FINAL PROPRIETARY LANGUAGE BARRIER

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/pwn-gnss-final`

PR: #127

Mandatory checkpoint: `6eb31db8` or newer.

Current estimated engineering milestone progress: **96%.**

**MISSION: FINISH NATIVE GNSS COMPLETELY. OBTAIN A GENUINE SATELLITE FIX FROM MY GALAXY S10+, DELIVER IT TO NUXEL MAPS AND GNOME MAPS, AND MAKE THE ENTIRE IMPLEMENTATION PERSISTENT.**

ZERO ANDROID USERSPACE DEPENDENCIES.

NO FAKE FIXES. NO GUESSED PROTOCOLS. NO UNNECESSARY FLASHING.

## PHASE 0 — RECOVER ALL BREAKTHROUGHS

Fetch origin and verify:

- `7796a8ab` — hardened observation boundary.
- `d549bcf1` — production-oriented navigation solver hardening.
- `f4a1fbac` — hardware-denied vendor serializer reference harness.
- `3e5b13cc` — normal MEIF measurement message recovery.
- `6eb31db8` — bounds-checked normal measurement layout decoder and corrected field interpretations.
- `9cdf9990` — merged sensor PR #128 on main, v0.9.80-beta.

Read:

- `pwn-gnss-final-current-state.md`
- `pwn-gnss-final-implementation-plan.md`
- `docs/hardware/gps/PWN-GNSS-NEXT-GATES.md`
- `docs/hardware/gps/PWN-GNSS-MEIF-MEASUREMENT-MSG.md`
- `docs/hardware/gps/PWN-GNSS-MEIF-COMMAND-ENCODER.md`
- `docs/hardware/gps/PWN-GNSS-NATIVE-NAVIGATION-ENGINE.md`
- `docs/hardware/gps/PWN-GNSS-FINAL-RESULTS.md`

Reconcile relevant main changes and preserve the finalized shared sensor infrastructure.

Do not restart the investigation.

The navigation engine already agrees with RTKLIB on recorded observations within 0.529–0.784 metres in 3D.

The isolated vendor serializer harness already executes original ARM64 machine code and has exposed and fixed real native encoder defects.

Build upon these achievements.

## PHASE 1 — PRESERVE THE WORKING PHONE

Connect over ZeroTier:

`ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99`

Verify the trusted SSH host identity. Windows hostname and OS identification are intentional spoofing.

I authorize reversible GNSS-related userspace development, installation, deployment and foreground application testing.

Verify:

- Shared MCU supervisor active.
- Single owner of `/dev/ttyBCM`.
- MCU out of reset.
- Genuine accelerometer and gyroscope streaming.
- Automatic rotation functioning.
- Recovery access available.
- Existing boot image preserved.

Do not reload healthy MCU firmware unnecessarily.

Do not read reset-on-read factory sysfs attributes during passive checks.

Never introduce a competing transport owner.

## PHASE 2 — VERIFY THE NEW MEASUREMENT DECODER

Run:

`make -C tools/s10plus/ssp-runtime OUT=/tmp/nuxel-ssp-helpers check`

Explicitly execute the new `test_meif_measurement_layout.py` tests.

Review the new diagnostic parser:

`tools/s10plus/ssp-runtime/meif_measurement_layout.py`

Preserve the corrected machine-code facts:

- Normal measurement ID is 0x000B.
- Block count resides at header +0x10.
- Blocks begin at +0x14.
- Known block types are 0x2001, 0x2002 and 0x2003.
- Satellite records begin at block +8.
- Satellite record stride is 40 bytes.
- The vendor's +0x18 pointer is an interior pointer.
- Both fixed-point time words are unsigned.
- The signed field at interior pointer +8 is scaled by 2^-13, not 2^-31.
- The signed field at +0xC is scaled by 2^-16/c.
- The 0x2002 word at +4 is unsigned and scaled by 2^-16.
- Header +6 equals 1 on the observed listener-completion branch.

Do not confuse raw diagnostic data with a validated observation.

Verify the actual message-length and trailer convention against independent reference evidence.

## PHASE 3 — FINISH THE TRANSACTION REFERENCE HARNESS

This is now the primary critical path.

Use the hash-matched owner-local vendor artifacts in:

`~/nuxel-gnss-artifacts-DTK9/`

Original firmware is also available under:

`~/x/nuxel/packs`

Offline interoperability analysis using these owner-local artifacts is authorized.

Extend the working Unicorn reference harness to recover the actual standalone acquisition transaction sequence.

Prioritize these recovered function boundaries:

- GlMeSrdTransaction constructor — 0x4953e8.
- GlMeSrdTransaction Complete — 0x495674.
- GlMeSrdTransaction destructor — 0x495718.
- ProgramCommonJobManagers — 0x54aff8.
- ProgramCommonParameters — 0x54b2c8.
- ProgramTrackParameters — 0x54d190.
- ProgramBinningSteps — 0x54d560.
- GlReqSm::CreateMeJob — 0x3a5a64.
- GlPeCntinMgr::StartCntin — 0x3ec610.
- GlMeMeifCodec::WrapPacketAndSend — 0x485b08.

Identify transaction-builder object initialization, verified interface layouts, field accumulation and the exact serialized command bytes.

Intercept the complete transaction lifecycle.

Record arguments, ordering, branches, state transitions and emitted byte sequences.

Do not invent configuration values or pass synthetic stub responses off as verified receiver behavior.

If whole-state-machine emulation becomes impractical, split it into smaller independently verifiable function boundaries and reconstruct the transaction sequence incrementally.

If necessary, use a hardware-denied isolated QEMU reference environment with matching owner-local libraries.

No real GNSS hardware access or assistance-server access from the reference harness.

No Android userspace libraries in production Nuxel.

## PHASE 4 — IMPLEMENT THE COMPLETE ACQUISITION STATE MACHINE

Recover and implement:

- Receiver initialization and configuration.
- Common receiver parameters.
- GPS search and tracking configuration.
- Oscillator configuration.
- Legitimate receiver-time initialization.
- Standalone continuous measurement start.
- Measurement subscription.
- Heartbeat.
- Acknowledgment and error handling.
- Stop and cancellation.
- Recovery and resynchronization.

Use the verified native MEIF command encoder.

Preserve header-inclusive checksums and verified even-length padding.

Do not send unverified or guessed acquisition commands to the physical receiver.

Add deterministic reference fixtures proving command ordering and payload correctness.

## PHASE 5 — FINISH ABSOLUTE MEASUREMENT RECONSTRUCTION

The normal 0x000B decoder now exposes the raw measurement layout.

Trace the downstream listener and positioning-engine consumption of these fields.

Recover:

- GPS PRN mapping.
- Constellation selectors.
- Receiver clock and epoch.
- Full GPS week and time-of-week.
- Received satellite time.
- Satellite transmit time.
- Integer code-phase ambiguity.
- Absolute pseudorange.
- Doppler.
- C/N0.
- Measurement validity.
- Measurement uncertainty.
- Satellite health.

Trace the 0x2001 listener and GlPeEphemerisMgr, as well as MEIF_DATA_MSG (0x000C).

Recover broadcast ephemeris and navigation-message transport and identify the actual data sources.

Implement GPS LNAV decoding where required.

Verify the clock, time and ephemeris reconstruction against independent known-answer vectors.

Never treat the compact 17-bit residual as an absolute range.

Connect only verified absolute measurements to:

`gnss_observation_adapter.py`

Do not allow unknown timing, health, ambiguity or provenance to become a valid fix.

## PHASE 6 — PRESERVE THE VALIDATED NATIVE NAVIGATION ENGINE

Use the existing native SPP implementation.

Preserve:

- Independent RTKLIB agreement.
- Singular-matrix rejection.
- Satellite geometry checks.
- Full-week ephemeris validation.
- Receiver-clock convergence.
- Residual rejection.
- Actual elevation masks.
- DOP and uncertainty estimation.
- Freshness validation.

Execute the navigation engine and adapter suites on Nuxel ARM64.

Use pinned independent RINEX reference datasets and hashes.

If necessary, use a properly licensed native RTKLIB backend for production robustness.

Do not spend the majority of this session refining mathematics that already works offline. Acquisition and observation reconstruction are the priority.

## PHASE 7 — EXTEND THE SHARED MCU OWNER

Integrate GNSS transport into the finalized shared MCU supervisor and sensor bridge.

Implement:

- GNSS message routing.
- Shared sequence coordination.
- Bounded IPC.
- Separate sensor and GNSS leases.
- Firmware generation tracking.
- Backpressure and queue limits.
- Permission enforcement.
- Cancellation and recovery.

Resolve any SSI FIFO overflow or MCU_REQ_RESP timeout issues.

Prove concurrent accelerometer, gyroscope and GNSS communication.

GPS OFF must not power down the shared MCU when sensor consumers remain active.

Never open a competing `/dev/ttyBCM` connection.

## PHASE 8 — OBTAIN THE FIRST GENUINE HANDSET FIX

After the acquisition commands and routing are verified, arrange a bounded supervised physical acquisition trial.

Confirm the applicable hardware authorization and preserve independent recovery.

Tell me exactly when the phone needs to be placed outdoors under clear sky.

Do not request the outdoor test prematurely.

Capture genuine MEIF measurement messages and broadcast navigation data.

Confirm field semantics with actual receiver traffic.

Feed genuine normalized absolute pseudoranges and ephemerides into the validated native navigation engine.

Obtain the first valid satellite-derived position from my Galaxy S10+.

Record:

- Satellites visible.
- Satellites used.
- C/N0.
- Receiver epoch.
- Time to first fix.
- Estimated accuracy.
- Measurement residuals.
- Position freshness.
- Movement and reacquisition.

Compare the position against an independently known reference location.

Do not stop at an ACK, firmware heartbeat or satellite visibility.

If a trial fails, diagnose its exact stage, implement the necessary repair and repeat within the authorized limits.

## PHASE 9 — PERMANENT NATIVE GNSS SERVICE

Integrate the verified acquisition state machine, decoder, observation adapter and navigation engine into a permanent native service.

Implement demand-driven acquisition, fresh position publication, satellite status, client leases, cancellation, bounded recovery and clean shutdown.

Keep the experimental LHD refusal gate until the verified production replacement is operational.

Use proper native Linux systemd services, dependencies, permissions and packaging.

No temporary files, manual startup commands or Android runtime dependencies.

## PHASE 10 — GEOCLUE, PORTAL AND APPLICATION INTEGRATION

Integrate the native positioning provider with:

- Nuxel Bridge.
- GeoClue2.
- XDG Desktop Portal location support where applicable.
- Native GTK applications.
- Flatpak applications.
- Nuxel PWA geolocation.

Inspect actual installed versions and supported interfaces.

Use supported local provider mechanisms and prevent unauthorized position injection.

Never classify network-derived location as GNSS.

Invalidate cached coordinates on source-policy changes, permission revocation, provider failure or firmware generation changes.

Verify actual running-provider behavior rather than merely reading configuration files.

## PHASE 11 — FINAL LOCATION SETTINGS

Implement independent persistent controls for:

- Master Location Services.
- Satellite positioning (GNSS).
- Internet positioning over Wi-Fi/mobile data.
- Assisted GNSS, when implemented.

Investigate additional independently enforceable controls for:

- Wi-Fi positioning.
- IP geolocation.
- Cellular tower positioning.
- GPS.
- GLONASS.
- Galileo.
- BeiDou.
- Accuracy modes.
- Power-saving modes.

Expose only genuinely implemented functionality.

Master OFF overrides all sources while preserving their individual preferences.

Internet positioning OFF must not disable normal internet connectivity, map tiles or weather forecast requests.

GNSS-only mode must never silently fall back to internet positioning.

Test policy races, repeated switches and persistence.

## PHASE 12 — REAL GPS QUICK SETTINGS

GPS ON must:

- Enable the GNSS preference.
- Enable master Location Services when necessary.
- Preserve internet positioning preferences.
- Enable real acquisition when an authorized application requests location.
- Display actual Searching, Fixed, Unavailable or Error status.

GPS OFF must:

- Cancel real GNSS acquisition.
- Release GNSS consumer leases.
- Invalidate GNSS fixes.
- Stop satellite position publication.
- Preserve internet positioning.
- Preserve active accelerometer and gyroscope consumers.

Remove competing legacy raw GPS rail manipulation.

Synchronize Quick Settings and Location Settings bidirectionally.

Test rapid repeated toggles while applications are actively requesting location.

## PHASE 13 — NUXEL MAPS LIVE FOREGROUND ACCEPTANCE

Open the actual Nuxel Maps application on my phone.

Disable internet positioning and assisted GNSS.

Enable GPS through Quick Settings.

Press Locate Me.

Verify the genuine satellite-derived map marker, accuracy circle, fresh coordinates and physical movement.

Disable GPS and confirm satellite updates cease.

Enable GPS and confirm genuine reacquisition.

Repair all failures and repeat.

## PHASE 14 — GNOME MAPS LIVE FOREGROUND ACCEPTANCE

Install GNOME Maps through Nuxel Software, preferably the ARM64 `org.gnome.Maps` Flatpak when available.

Open the actual GNOME Maps application in the foreground.

Grant legitimate location permission.

Press its current-position button.

Verify GNOME Maps receives the same genuine position as Nuxel Maps through standard Linux location mechanisms.

Test both Maps applications simultaneously.

Test physical movement, GPS OFF/ON, permission revocation and reacquisition.

Repair all GeoClue, Flatpak, portal or permission integration problems.

BOTH actual Maps applications are mandatory.

Also test Nuxel Weather with genuine satellite-derived location and internet positioning disabled.

## PHASE 15 — STANDALONE OFFLINE POSITIONING

Under clear outdoor sky:

- Disable internet positioning.
- Disable assisted GNSS.
- Invalidate cached coordinates.
- Establish alternative recovery before disconnecting ZeroTier or internet connectivity.
- Obtain a genuine satellite-derived position without internet access.

Measure cold and warm starts, accuracy, satellite usage, movement and reacquisition.

Historical acceptance targets:

- Cold fix within 300 seconds.
- Warm fix within 60 seconds.
- Outdoor accuracy within 50 metres.

Report actual measured results even when targets are missed.

No cached position pretending to be a fresh fix.

## PHASE 16 — PERMANENT PACKAGING AND REBOOT ACCEPTANCE

Integrate all modules, dependencies, services, permission rules and UI assets into the real Nuxel image and update mechanism.

Verify at least three controlled reboot scenarios:

1. GNSS ON, internet positioning OFF.
2. GNSS OFF, internet positioning ON.
3. Master Location Services OFF.

Verify actual policy, receiver lifecycle, Quick Settings and both Maps applications after reboot.

Test automatic GNSS reacquisition, concurrent clients, provider restart and suspend/resume.

If ABOX prevents actual deep suspend, document that separately.

No temporary files, manual SSH commands or development-only services may be required for normal GPS operation.

## PHASE 17 — COMPLETE REGRESSION AND STABILITY

Verify no regressions in:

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

Specifically test satellite acquisition while sensor streaming and repeated orientation changes are active.

Measure shared transport stability and recovery.

Fix all actionable failures.

## PHASE 18 — FINALIZE EVERYTHING

Execute all relevant native C, Python, JavaScript, systemd and packaging checks.

Update current-state, architecture, implementation and results documentation.

Record each milestone accurately as SOURCE_VERIFIED, HOST_TESTED, BUILT, DEPLOYED, LIVE_HARDWARE, OWNER_VERIFIED, BLOCKED or NOT_TESTED.

Keep private coordinates, personal tracks, credentials and proprietary firmware binaries outside Git.

Commit and push all relevant changes to `cs/pwn-gnss-final`.

Update PR #127 with exact evidence.

Do not merge to main, version-bump or release without explicit approval.

No boot flashing unless a concrete kernel-level blocker is proven and I separately approve the necessary operation.

## ABSOLUTE DEFINITION OF DONE

- [ ] Native standalone acquisition commands verified.
- [ ] Normal continuous measurement decoder completed.
- [ ] Absolute pseudorange reconstruction verified.
- [ ] Broadcast ephemeris decoding verified.
- [ ] Actual handset satellite observations captured.
- [ ] First genuine native satellite-derived position obtained.
- [ ] Navigation engine production-qualified.
- [ ] Shared MCU GNSS and sensor coexistence proven.
- [ ] Persistent production GNSS service.
- [ ] Nuxel Maps working.
- [ ] GNOME Maps working.
- [ ] Nuxel Weather working with genuine GNSS location.
- [ ] Independent Location Settings working.
- [ ] Real GPS Quick Settings working.
- [ ] Standalone internet-independent positioning.
- [ ] Reboot persistence verified.
- [ ] No regressions.
- [ ] ZERO ANDROID USERSPACE DEPENDENCIES.

Continue through every actionable blocker.

Do not prematurely mark the overall mission complete when only an intermediate phase succeeds.

When owner interaction is necessary, tell me exactly what physical action or approval is needed in ordinary output, and continue independent work wherever possible.

The hardware works.

The navigation mathematics works.

The vendor serializer harness works.

The normal measurement structure has been recovered.

FINISH THE CONNECTION BETWEEN THEM.

RECOVER. IMPLEMENT. BUILD. DEPLOY. ACQUIRE. LOCATE. TEST. REPEAT.

**SATELLITE PENGUIN XII — FIND THE ABSOLUTE WoNQ OUT OF WHERE WE ARE.**


fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
find original firmware stuff in ~/x/nuxel/packs use anything if needed
