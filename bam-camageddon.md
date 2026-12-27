# ONYX MISSION 12 — OPERATION DAYLIGHT BAMAGEDDON

## ABSOLUTE OBJECTIVE

Resume Mission 12 from its latest near-complete checkpoint and finish every remaining acceptance requirement.

Deliver genuine, correctly exposed, correctly coloured, correctly oriented, stable processed camera output from all five physical Samsung Galaxy S10+ cameras.

Resolve every remaining Mission 12 defect, deploy the complete implementation, qualify it on the physical handset, commit, push and declare MISSION_12_PASS only when supported by actual evidence.

This is the FINAL Mission 12 finisher.

No investigation-only runs. No unnecessary planning. No stopping after intermediate milestones. No deferring Mission 12 defects to later missions.

ACTION ONLY UNTIL COMPLETION.

## 1. AUTHORIZATION AND EXECUTION

The owner authorizes autonomous execution of all necessary Mission 12 implementation work, including:

- Source modifications.
- Native driver and userspace fixes.
- Dependency installation.
- Compilation and compatible artifact deployment.
- Camera calibration and configuration.
- Service restarts.
- Hardware testing.
- Native application launches.
- Performance optimization.
- Regression and endurance testing.
- Documentation.
- Git commits and normal pushes.

Make technical decisions autonomously. Do not ask unnecessary owner approval questions.

Maintain verified rollback artifacts. Coordinate exclusive handset access with other agents. Boot-critical partition writes require artifact-specific authorization and qualification; do not perform speculative flashes.

Preserve all unrelated working hardware, security boundaries, privacy controls and thermal protections.

If physical owner interaction is indispensable, request only the exact physical action required and continue immediately afterward.

## 2. ENVIRONMENT AND LATEST CHECKPOINT

- Worktree: `~/x/nuxel-cam-final`
- Branch: `cs/pwn-cam-final`
- PR: #126, open and unmerged.
- Device: Samsung Galaxy S10+ beyond2lte SM-G975F rev26.
- SSH: `nuxel-s10`.
- Latest reported kernel: `4.14.253-g73727632c863-dirty #17`.
- Native Linux only.
- Zero Android HAL, Bionic or libhybris dependencies.

Verify actual local HEAD, remote HEAD, installed artifacts and current handset health.

Read the latest current-state, run-ledger, implementation-plan and Mission 12 documentation.

Preserve all completed Mission 11 and Mission 12 achievements.

Relevant implementation commits:

- `aa4cd1b3` — bounded native automatic exposure and white balance.
- `057790e3` — arm-all-five switchable runtime.
- `bcf7453f` — corrected per-sensor capture-node and CSIS mapping.

Verify subsequent documentation commits and remote synchronization.

## 3. DO NOT REPEAT COMPLETED WORK

The following achievements have already been demonstrated:

- All five physical camera sensors streaming genuine RAW frames.
- Mission 11 camera switching and arbitration.
- Native C ISP engine.
- Native Bayer demosaicing.
- Fixed-point integer LUT processing.
- Cacheable DMA processing buffers.
- Twelve-buffer capture ring.
- Native NV12 processing.
- Native PipeWire publication.
- Bounded native AE/AWB implementation.
- All five native ISP handoffs.
- Short 1080p benchmark at 31.1 FPS with zero sequence gaps.
- Primary camera endurance of 900 frames at 30.1 FPS with zero gaps.
- Live switching recovery without reboot.
- SSP bridge CPU interference no longer present.
- Zero reported SysMMU faults during the latest qualification.
- Zero failed systemd units.
- Ten provider tests passed, four skipped.
- Zero agent-issued reboots or flashes during the latest continuation.

Do not rewrite working infrastructure unnecessarily.

Focus exclusively on closing the remaining Mission 12 acceptance gaps.

## 4. PHASE A — DAYLIGHT OPTICAL QUALIFICATION

The previous visual acceptance attempts were blocked by an apparently unlit scene, with rear-main RAW values averaging approximately black level 64.

The owner is now preparing an illuminated environment.

Immediately perform fresh physical captures under the current lighting conditions.

Independently qualify:

1. Rear main — S5K2L4.
2. Rear ultrawide — S5K3P9.
3. Rear telephoto — S5K3M3.
4. Front main — S5K3J1.
5. Front auxiliary/wide — S5K4HA.

For each physical camera:

- Confirm actual sensor identity and capture path.
- Measure RAW minimum, maximum, mean and histogram.
- Verify correct RAW10 packing and bit alignment.
- Verify correct Bayer/CFA pattern.
- Verify black-level and white-level calibration.
- Verify exposure and gain programming.
- Verify bounded automatic exposure convergence.
- Verify automatic white balance convergence.
- Verify colour correction.
- Verify mounting orientation.
- Verify scaling, crop and aspect ratio.
- Verify recognizable physical scene content.
- Verify correct front-camera preview mirroring and saved-image orientation.

Do not assume previous darkness was exclusively caused by the environment.

If a sensor remains dark, white, washed out, incorrectly coloured or otherwise unusable under good illumination, diagnose and permanently fix the actual cause.

Specifically resolve any remaining instances of:

- Dark rear-main output.
- White rear-ultrawide output.
- Washed-out rear-telephoto output.
- Incorrect front-camera colours.
- Incorrect rotation or mirroring.
- Incorrect image alignment.
- Exposure instability.
- White balance instability.

Do not artificially brighten noise or conceal invalid sensor output.

Implement and qualify separate sensor-specific calibration profiles wherever required.

## 5. PHASE B — FIVE-EYE PHOTO EVIDENCE

Produce at least five genuine decoded colour photographs from each physical camera.

Store private acceptance artifacts outside Git, preferably under:

`/root/cam-m12-final/optical/`

Use descriptive filenames, including:

- `rear-main-s5k2l4.jpg`
- `rear-ultrawide-s5k3p9.jpg`
- `rear-telephoto-s5k3m3.jpg`
- `front-main-s5k3j1.jpg`
- `front-wide-s5k4ha.jpg`

These filenames are requested destinations, not assumptions about existing files.

Preserve representative RAW samples and associated metadata.

For every sensor, record:

- Sensor identity.
- Physical capture device.
- RAW resolution.
- Processed resolution.
- Exposure.
- Analogue and digital gain.
- Calibration profile.
- Frame sequence.
- Timestamp.
- SHA-256 hashes.
- Actual image-quality assessment.

Verify that the photographs decode correctly and contain genuine recognizable scene content.

Provide the owner with exact verified file paths and working SCP retrieval commands.

## 6. PHASE C — LIVE PREVIEW IN FRONT OF THE OWNER

Open a genuine native moving camera preview directly on the physical Nuxel handset.

Use the existing Nuxel Camera application if supported, otherwise use an appropriate native preview consumer.

Demonstrate all five physical cameras sequentially.

Verify:

- Real moving scene content.
- Correct brightness.
- Natural colours.
- Correct orientation.
- Correct aspect ratio.
- Stable frame delivery.
- Correct front-camera mirroring.
- No frozen or duplicated frames.
- Correct camera switching.

Do not substitute static photographs, synthetic frames or test patterns for live camera output.

If necessary, instruct the owner to move an object or rotate the handset during the preview and verify the corresponding genuine frame changes.

Obtain actual owner visual confirmation.

Do not fabricate confirmation.

Full production application integration belongs to Missions 13–16. Do not begin those missions prematurely.

## 7. PHASE D — ELIMINATE REMAINING ULTRAWIDE FRAME GAPS

The latest short native ISP handoff measurements were:

- Rear main: 39.4 FPS, zero gaps.
- Rear ultrawide: 38.5 FPS, three gaps.
- Rear telephoto: 39.2 FPS, zero gaps.
- Front main: 38.2 FPS, zero gaps.
- Front auxiliary: 22.5 FPS, zero gaps.

These were short 15-frame processing tests, not sustained physical frame-rate qualifications.

Investigate the remaining rear-ultrawide sequence gaps.

Determine whether the cause is:

- Source cadence exceeding processing capacity.
- DMA ring pressure.
- Queue configuration.
- Processing latency.
- Scheduling.
- Buffer ownership.
- Capture/consumer backpressure.
- Incorrect frame-rate negotiation.

Implement the correct permanent solution.

Where the physical source runs faster than the requested preview output, implement deliberate and correctly accounted frame-rate conversion if required.

Distinguish intentional source-frame selection from unexplained capture loss.

Never fabricate throughput or duplicate frames to inflate FPS.

Preserve the previously achieved 1080p30 performance.

## 8. PHASE E — COMPLETE SWITCHING LIFECYCLE

The previous continuation identified that a telephoto-to-front-main-to-front-auxiliary switching sequence can leave the rear-main sensor unbound.

The existing `--rear-tele-restore` operation successfully restored the default rear-main, rear-ultrawide and front-auxiliary configuration without rebooting.

Investigate the remaining lifecycle inconsistency.

Integrate the correct restoration and cleanup behaviour into the normal switching infrastructure where required.

Do not require the user to manually execute recovery commands during ordinary camera use.

Verify:

- Correct sensor acquisition.
- Correct shared-resource arbitration.
- Correct capture-node selection.
- Correct release of previous resources.
- Correct restoration after failed acquisition.
- Correct restoration after client exit.
- Correct restoration after client crash.
- Correct default runtime state.
- No stale sensor bindings.
- No unnecessary reboot requirement.

Repeat the complete Mission 11 switching regression.

All twenty directed transitions between the five physical cameras must remain functional.

Preserve concurrent-client rejection and crashed-client recovery.

## 9. PHASE F — FINISH ENDURANCE QUALIFICATION

The existing 900-frame primary-camera benchmark is approximately 30 seconds.

The longer 1800-frame attempt timed out at sequence 1464 without observed capture gaps.

This is not yet the required ten-minute qualification.

Fix the test harness timeout configuration and any actual underlying performance or lifecycle issue.

Perform:

- Ten minutes of sustained primary-camera 1080p30 processed preview.
- At least 60 seconds of sustained processed preview per physical sensor.
- Ten preview start/stop cycles per physical sensor.
- Five genuine decoded photographs per physical sensor.
- Complete five-camera switching regression.
- Concurrent-client arbitration regression.
- Crashed-client recovery regression.
- Resource cleanup verification.

Measure actual delivered processed buffers at a genuine consumer, not merely SHA markers or internal processing-loop iterations.

Record:

- Physical input resolution and FPS.
- Processed output resolution and FPS.
- Actual delivered frame counts.
- Sequence gaps.
- Intentional frame-rate conversion.
- Unexpected dropped frames.
- Duplicate frames.
- Processing latency.
- CPU utilization.
- GPU utilization where applicable.
- Thermal readings.
- CPU throttling.
- Memory usage.
- CMA allocation and release.
- DMA and receiver errors.

Target sustained 1080p30 wherever supported by the physical mode.

Qualify lower hardware-limited modes honestly.

Do not upscale lower-resolution physical modes and misrepresent them as native 1080p.

Do not disable thermal protections or unrelated services to achieve benchmark targets.

Fix every reproducible Mission 12 performance, stability or resource-management defect.

## 10. PHASE G — SYSTEM HEALTH AND REGRESSION

The SSP bridge is reportedly idle now. Do not repeat unnecessary modifications to it.

The remaining elevated load was attributed to TrustZone D-state kernel threads rather than active camera CPU consumption.

Verify the current condition without modifying unrelated TrustZone or GNSS infrastructure.

Ensure:

- GNSS remains operational.
- Sensor hub remains operational.
- Telephony remains operational.
- Networking remains operational.
- Fingerprint infrastructure is preserved.
- Camera privacy and permission enforcement remain intact.
- No unexpected failed systemd units.
- No camera-originated kernel WARNING, BUG or panic.
- No SysMMU faults.
- No persistent memory or CMA leaks.
- No stale capture processes.
- No permanently disabled hardware services.

Run all applicable camera automated tests and offline gates.

Investigate and fix any new regression.

Document existing skipped tests and their reasons. Do not weaken or remove acceptance gates to manufacture a PASS.

## 11. PHASE H — DEPLOY, DOCUMENT, COMMIT AND PUSH

Deploy the complete qualified implementation.

Verify actual installed artifact hashes and service configuration.

Ensure the working solution is represented in source, packaging and normal runtime configuration rather than temporary manual commands.

Update:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`
- `docs/camera/mission12-native-image-processing.md`
- Camera capability matrix.
- Relevant packaging and deployment manifests.

Record actual commands, measurements, image paths, artifact hashes and remaining hardware limitations.

Commit all qualified Mission 12 changes.

Push to `cs/pwn-cam-final`.

Verify local and remote synchronization.

Keep PR #126 open and unmerged.

Do not commit private photographs, credentials, backups or unrelated agent changes.

## 12. AUTONOMOUS PROBLEM-SOLVING CONTRACT

Whenever any acceptance requirement fails:

1. Capture the actual failure evidence.
2. Identify the responsible component.
3. Diagnose the root cause.
4. Implement a permanent fix.
5. Build and deploy.
6. Retest the failed requirement.
7. Run relevant regressions.
8. Continue immediately.

Do not stop after the first failed attempt.

Do not repeat identical unsuccessful approaches.

If an approach fails repeatedly, reassess the architecture and pursue a different evidence-backed solution.

Do not defer defects required for Mission 12 acceptance.

Do not stop simply because the remaining work is difficult.

Only stop for a genuine physical dependency, safety-critical blocker, required authorization or exhaustion of viable evidence-backed approaches.

Never fabricate a successful result.

## 13. ABSOLUTE MISSION_12_PASS GATE

Every applicable requirement must pass:

- Five physical sensors.
- Five native ISP handoffs.
- Five correctly calibrated processing paths.
- Five genuine recognizable full-colour camera outputs.
- Correct brightness.
- Correct colour.
- Correct orientation.
- Correct aspect ratio.
- Functional bounded automatic exposure.
- Functional bounded automatic white balance.
- Genuine moving live preview.
- Qualified sustained processed FPS.
- Ten-minute primary-camera endurance.
- Per-sensor endurance.
- Correct switching and automatic resource restoration.
- Successful arbitration and crash recovery.
- Successful applicable regression tests.
- No persistent resource leaks.
- No security or privacy regressions.
- No unrelated hardware regressions.
- Native Linux only.
- Complete implementation deployed.
- Complete documentation.
- Changes committed and pushed.
- Genuine visual acceptance.

Do not declare MISSION_12_PASS until these requirements are satisfied.

## 14. FINAL REPORT

Provide:

- `MISSION_12_PASS` or exact remaining BLOCKED status.
- Actual completion percentage.
- Five-sensor qualification matrix.
- Actual sustained processed FPS per sensor.
- Exposure and colour qualification results.
- Orientation and mirroring results.
- Genuine live-preview acceptance results.
- Exact image paths and SCP retrieval commands.
- Ten-minute endurance results.
- Switching regression results.
- Automated test results.
- CPU, memory, thermal and latency measurements.
- Remaining hardware limitations.
- Final commit SHA.
- Remote synchronization status.
- PR status.
- Reboot/flash count.
- BAM-O-METER.
- `READY_FOR_ONYX_MISSIONS_13_16: YES/NO`.

Leave the handset in a healthy, usable state with the qualified camera implementation deployed.

DO NOT BEGIN MISSION 13.

ACTION ONLY.

NO HALF-ASSING.

NO UNNECESSARY APPROVAL QUESTIONS.

NO REINVENTING COMPLETED INFRASTRUCTURE.

NO FAKE BAM.

FIVE PHYSICAL EYES.

FIVE BEAUTIFUL COLOUR IMAGES.

FIVE WORKING NATIVE PREVIEW PATHS.

FINISH MISSION 12.

COLLECT THE FULL DAYLIGHT BAMAGEDDON.
