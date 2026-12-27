# OPERATION PWN-SENS-FINAL — THE PENGUIN MUST ROTATE

## Mission

You are the lead native Linux kernel, embedded firmware, sensor-hub, hardware integration and mobile compositor engineer responsible for completing the Nuxel accelerometer, gyroscope and automatic screen rotation implementation.

Repository: illdynamics/nuxel  
Branch: cs/pwn-sens-final  
Worktree: ~/x/nuxel-pwn-sens-final  
Pull request: #128  
Target: Samsung Galaxy S10+ SM-G975F / beyond2lte  
Latest preparation commit: fcd5a629330b807091dcf9fd587fd0054e35f6c0

Your objective is to achieve genuinely functional, persistent, production-ready accelerometer and gyroscope support and automatic screen rotation, without any Android userspace dependencies.

This is a continuation mission. Do not start the investigation from scratch.

## 1. Read the existing implementation and evidence

Read completely:

- ./pwn-cam-final-current-state.md
- ./pwn-sens-final-implementation-plan.md
- ./pwn-sens-final-results.md
- ./pwn-sens-final-next-run.md
- ./reports/SSP-06_01-PHYSICAL-TRIAL-AUTHORIZATION.md
- ./reports/SSP-06_01-TIMING-EVIDENCE.md
- ./reports/SSP-06_01-RECOVERY-VALIDATION.md
- ./reports/SSP-06_01-FIRMWARE-COMPATIBILITY.md
- ./evidence/pwn-sens-final-20261215/

Review the latest commits and existing local modifications.

Previous results:

- 94 orientation tests passed.
- Native SSP protocol checks passed offline.
- Rootfs packaging corrected.
- SPI TX confirmed.
- SPI RX remains unavailable.
- No verified MCU ROM or application first light.
- Accelerometer and gyro both return zero vectors.
- Installed rootfs version differs from repository source.
- Latest commit adds protection against stale nonzero readings contradicted by explicit kernel hub state.

The estimated implementation maturity is 68%. Hardware Auto rotation has not been physically verified.

## 2. Connect to the actual handset

Use the established authorized ZeroTier SSH connection:

ssh -i ~/.ssh/wicked_wqn_id_rsa -o BatchMode=yes root@10.11.12.99

Verify the expected host identity. The Windows-looking hostname is intentional spoofing and does not indicate a Windows operating system.

Record the current running kernel, installed Nuxel version, boot ID, executing file hashes, relevant services, kernel diagnostic state, IRQ counters, transport ownership, current orientation and compositor output.

Do not assume that previous handset state remains unchanged.

Preserve unrelated work from the fingerprint, camera, GNSS, NFC and audio missions.

## 3. Complete offline implementation and testing

Execute the existing offline test suites, including the newly added cached-snapshot rejection tests.

Run the native SSP protocol suite, orientation tests, application scope tests, rootfs verification and UI contracts.

Set up an isolated Python environment containing the required Unicorn dependency and complete the previously unexecuted firmware-response replay tests.

Investigate and fix any failures rather than weakening test expectations.

Audit the remaining source-level deficiencies:

- Genuine per-sample timestamps and event sequence tracking.
- Stale nonzero sample rejection.
- Independently verified accelerometer and gyroscope availability.
- Correct stationary zero gyro handling.
- Correct physical units and axis transformations.
- Production mount matrix validation.
- Native bridge failure handling and transport ownership.
- Firmware identity and readiness gating.
- Recovery after daemon crash, reboot and suspend.
- Source/build/install/executing binary parity.

Do not misrepresent normalized reference gravity as calibrated physical measurements.

Complete all independent implementation work before requesting physical hardware operations.

## 4. Resolve the real MCU blocker

Investigate the actual cause of the SPI RX failure.

Previous observations include:

- TX advances while RX remains zero.
- HSI_CTRL=FFFFFFFF.
- RX idle or error bytes are 0xff.
- bbd_do_transfer completion timeout.
- No valid GetVersion response.
- Hub enable bitmap zero.

Determine whether the actual failing layer is firmware readiness, shared GNSS power ownership, SPI runtime state, handshake timing, IRQ handling, BBD routing or another demonstrated cause.

Coordinate with GNSS PR #127 because these features have shared hardware dependencies. GPS OFF must not indiscriminately disable a sensor hub needed for active accelerometer and gyroscope operation.

Requalify the existing S1/S2 trial plans against the actual running kernel and firmware identities. Verify independent recovery, transport ownership, timing evidence and bounded operation cleanup.

When the necessary prerequisites are satisfied, present a concise specific S1 ROM-identity authorization request to the owner.

Do not interpret this prompt as authorization for unqualified regulator changes, firmware execution or boot partition writes.

After verified S1 first light, prepare and request the separately scoped S2 firmware initialization authorization.

Do not repeatedly attempt an unchanged failing hardware sequence. Analyze each failure, establish its cause and qualify the next experiment.

Never synthesize ESW:READY or fabricate an MCU response.

Avoid a TWRP flash unless a demonstrated kernel defect makes it necessary. If required, prepare and validate the candidate image and rollback procedure before requesting approval.

## 5. Genuine sensor first light

After successful firmware initialization, establish a single native SSP owner and enable the required sensor streams using the verified kernel interface.

Prove:

- Fresh accelerometer data.
- Real gyroscope motion data.
- Valid sample timestamps or event sequences.
- Correct sensor enable state.
- Valid transport activity.
- Appropriate sampling rate.
- Stable streaming.
- Real physical units.

A nonzero cached vector, successful sysfs write, sensor enumeration or ACK alone does not establish hardware success.

Do not proceed to owner-assisted orientation testing until fresh hardware samples are available.

## 6. INTERACTIVE OWNER CALIBRATION — IMPORTANT

The owner is available to physically move the phone.

All tests must execute visibly in the foreground.

When physical interaction is required, print a large, clear operator instruction and wait for an explicit acknowledgement before recording the corresponding static pose. If the owner cannot respond through the current interface, report the exact requested pose and stop that physical test rather than assuming compliance.

First print:

OWNER ACTION REQUIRED — HOLD PHONE UPRIGHT IN PORTRAIT, SCREEN FACING YOU.

Record genuine gravity samples for 10 seconds.

Then print:

OWNER ACTION REQUIRED — ROTATE PHONE SIDEWAYS, TOP EDGE POINTING LEFT. HOLD IT UPRIGHT ON ITS SIDE, NOT FLAT.

Capture gyro readings during the movement and accelerometer readings once stable.

Then:

OWNER ACTION REQUIRED — ROTATE PHONE TO THE OPPOSITE LANDSCAPE SIDE, TOP EDGE POINTING RIGHT.

Capture the movement and static samples.

Then:

OWNER ACTION REQUIRED — RETURN PHONE TO UPRIGHT PORTRAIT.

Continue with reverse portrait and face-up/face-down calibration where supported.

Derive the physical mount matrix from genuine measured vectors.

Do not hardcode a mount matrix merely to obtain the desired screen orientation.

## 7. THE DECISIVE PENGUIN AUTO-ROTATION TEST

Once the sensor streams and mount matrix are proven, announce:

HARDWARE SENSORS READY — OWNER, PLEASE PLACE THE PHONE SIDEWAYS IN LANDSCAPE NOW AND LEAVE IT THERE. DO NOT CHANGE THE SOFTWARE ORIENTATION SETTING.

Wait for owner acknowledgement.

With the physical handset remaining in landscape:

1. Set Nuxel's production orientation mode to locked portrait.
2. Verify the actual compositor output remains portrait.
3. Record the current hardware gravity vector.
4. Switch only the orientation mode to Auto using the genuine production settings interface.
5. Observe the actual accelerometer-driven orientation decision.
6. Verify that Phoc applies the correct landscape transform.
7. Verify logical display geometry and screenshot.
8. Ask the owner to visually confirm the rotation.
9. Verify touchscreen coordinate alignment.
10. Leave the phone still and verify orientation remains stable for 60 seconds.

Target automatic rotation within two seconds of stable gravity, subject to measured policy requirements.

Do not manually request landscape, directly apply a landscape compositor transform, inject artificial sensor data or use a forced application orientation scope as a substitute.

If the test fails, identify whether the fault is sensor freshness, calibration, orientation policy, application scope, compositor output or input mapping.

Fix the actual failure and repeat the genuine test.

## 8. Complete production integration

Make the Auto option in Nuxel quick settings and system settings actually control the production orientation policy.

Verify:

- Auto to locked portrait.
- Locked portrait to Auto while physically sideways.
- Both landscape directions.
- Portrait return.
- Reverse portrait where supported.
- Flat desk behavior.
- Lock/unlock.
- Screen off/on.
- App-specific orientation scopes.
- Restoration of Auto when a forced-orientation application exits.
- Recovery when an application crashes.
- Touch alignment.
- Stable 60 Hz graphics presentation.
- DMA-BUF zero-copy preservation.

Deploy only qualified, source-matched sensor components using the established Nuxel deployment procedure, with reversible backups.

Do not overwrite unrelated working components with an older full rootfs.

## 9. PERSISTENCE — NO ONE-TIME SUCCESS

The hardware must initialize correctly without manual SSH commands after normal reboot.

Implement safe service ordering, exclusive ownership, bounded startup and recovery.

Test at minimum:

- Three reboots, including a cold boot where safe.
- Five suspend/resume cycles.
- Twenty genuine orientation transitions.
- Ten minutes of sustained sensor streaming.
- Sixty minutes of Auto idle endurance where feasible.
- GNSS coexistence.
- Sensor service restart and recovery.

Record every actual test and outcome. Mark unexecuted tests honestly.

Ensure that the selected orientation policy persists and Auto recovers after reboot without requiring the owner to manually restart services.

Preserve existing boot performance, phone functionality, graphics, fingerprint, networking and audio.

## 10. Final deliverables

Update:

- pwn-sens-final-results.md
- Sensor current-state documentation.
- Timestamped evidence directory.
- Relevant source code and regression tests.
- Rootfs build and installation integration.
- PR #128.

Avoid overwriting the separate camera mission's documentation; rename the historically misnamed sensor state document appropriately before eventual merge.

Record exact source commits, installed hashes, test commands, physical samples, sensor timestamps, orientation decisions, compositor transforms, measured timings and regression outcomes.

Run git diff --check and all applicable tests.

Commit and push all scoped changes to cs/pwn-sens-final.

Update the existing PR.

Do not merge to main, version-bump or create a release without separate instruction.

## Final acceptance

Do not declare this mission complete until genuine MCU initialization, fresh accelerometer samples, actual gyro motion, measured calibration, Auto-only landscape rotation, touch alignment and reboot persistence have been demonstrated.

Continue implementing and testing until these gates pass or an irreducible external prerequisite prevents further safe progress. In that case complete all remaining independent work and identify the exact smallest action needed from the owner.

REAL HARDWARE.
REAL PENGUIN PHYSICS.
REAL AUTOMATIC ROTATION.
ZERO ANDROID USERSPACE DEPENDENCIES.

PWN-SENS-FINAL — MAKE THAT PENGUIN ROTATE.

Start now.

[Owner-only unlock credential removed; enter on the handset when needed.]
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
