# OPERATION PWN-SENS-FINAL R3 — WAKE THE MCU, ROTATE THE PENGUIN

## PRIMARY MISSION

You are the lead native Linux kernel, embedded firmware, hardware integration and mobile compositor engineer responsible for completing genuine accelerometer, gyroscope and automatic screen rotation support in Nuxel.

Repository: illdynamics/nuxel
Branch: cs/pwn-sens-final
Worktree: ~/x/nuxel-pwn-sens-final
PR: #128
Latest preparation commit: 7d42cd12ef1bdb5cc8bd3948d533d7afd795ad89
Hardware: Samsung Galaxy S10+ SM-G975F / beyond2lte

Estimated implementation maturity: 78%.

This is a continuation mission. Do not restart the entire investigation or spend another session repeating already completed offline research.

Our goal is REAL hardware sensor streaming, REAL automatic rotation and persistent operation after reboot, with ZERO Android userspace dependencies.

## PHASE 1 — READ, REBASELINE AND PREPARE

Read:

- pwn-sens-final-results.md
- pwn-sens-final-r3-handoff.md
- pwn-sens-final-next-run.md
- pwn-sens-final-implementation-plan.md
- reports/SSP-06_01-PHYSICAL-TRIAL-AUTHORIZATION.md
- reports/SSP-06_01-TIMING-EVIDENCE.md
- reports/SSP-06_01-RECOVERY-VALIDATION.md
- reports/SSP-06_01-FIRMWARE-COMPATIBILITY.md
- evidence/pwn-sens-final-20261215-r2/

Connect to Nuxel using the established authorized ZeroTier SSH connection:

ssh -i ~/.ssh/wicked_wqn_id_rsa -o BatchMode=yes root@10.11.12.99

Verify handset identity and running kernel. Record actual service, transport, firmware, power, sensor and orientation state.

Audit sysfs read callbacks before collecting diagnostics. Do not casually read reset, factory-test, flush or bring-up attributes that may have operational side effects.

Preserve all unrelated functionality and existing local work.

## PHASE 2 — CLOSE THE NATIVE TOOL DEPLOYMENT GAP

The previous agent successfully cross-compiled:

- nuxel_bbd_flash
- nuxel_bbd_download
- nuxel_bbd_host

These tools were not installed on the actual handset.

The latest commit integrates their compilation and installation into the ARM64 Fedora rootfs builder and strict rootfs verifier.

Validate the new packaging changes.

Rebuild the individual native tools where necessary, verify their architecture, source provenance, SHA-256 hashes, dynamic interpreter and compatibility with the actual handset.

Perform reversible selective userspace deployment into /usr/libexec/nuxel/.

Back up any existing files before replacement.

Do NOT replace the entire working rootfs just to deploy three binaries.

Do not execute the hardware trial during deployment.

Run all applicable offline verification, including the 96 orientation tests, native SSP protocol suite, packaging checks and relevant rotation contracts.

Locate the original vendor lhd artifact from authorized existing firmware resources if possible, verify its pinned SHA-256, and execute the remaining Unicorn replay tests. Do not fabricate the missing artifact.

Verify the two reported pre-existing rotation-contract failures against main before classifying them as unrelated.

## PHASE 3 — THE MCU FIRST-LIGHT MISSION

Previous live results:

- MCU Bin is crashed
- mcu_test=NG,NG,NG
- shutdown=1
- resetting=1
- enable=0
- accelerometer=0,0,0
- gyroscope=0,0,0
- Previous SPI TX advanced, RX remained zero
- No verified GetVersion response
- Native bridge masked
- GNSS service disabled

The deployed kernel's SSP initialization presumes running application firmware. It does not itself perform the required native firmware download.

The kernel's crash message establishes application unavailability, not the exact cause of the SPI/ROM failure. Keep transport, power, timing and readiness hypotheses open.

Requalify the S1 physical trial against the actual installed kernel and current device state.

Verify exclusive GNSS/SSP ownership, exact firmware identity, approved recovery path, watchdog cleanup and a hard operation deadline.

The watchdog must handle process death, terminal loss, timeout and child termination, and verify restoration of the authorized rail state.

Do not use the historical watchdog example unchanged without validating these properties.

Remember that ROM_IDENTIFIED is exit code 10. Exit code 0 from offline verification is NOT MCU first light.

Present the owner with the exact bounded S1 authorization request once prerequisites are satisfied.

After explicit owner authorization, perform the qualified S1 ROM-identity attempt.

Capture actual wire responses, CRC validity, complete response fields, request/response matching, transport counters, interrupts, timings and cleanup.

Do not blindly repeat failed hardware sequences.

If S1 succeeds, prepare the separately scoped S2 authorization request.

After S2 authorization, perform the verified native RAM firmware initialization using the matched firmware, requiring all transfer acknowledgements and genuine application confirmation.

No persistent firmware writes, speculative regulator cycling, synthetic ESW:READY, boot partition writes or fabricated responses.

Do not assume owner authorization for ordinary development also authorizes physical power, firmware or boot operations.

## PHASE 4 — NATIVE BRIDGE HANDOFF

Once MCU application first light is genuinely verified:

Establish one authoritative native SSP transport owner.

Resolve the firmware-loader to SSP-bridge handoff, including advisory locking, peer open ordering and shared GNSS ownership.

Audit the deployed kernel's bring-up path for any automatic rail-cycle fallback. Prevent unapproved fallback behavior.

Enable accelerometer and gyroscope through the verified production interface.

Implement and prove:

- Fresh accelerometer hardware events.
- Fresh gyroscope hardware events.
- Correct sample timestamps or device event counters.
- Correct independent sensor availability.
- Correct raw data and SI units.
- Stationary gyro zero handling.
- Stable sample delivery.
- Detection of stale cached samples.

A cached nonzero factory reading is NOT sufficient proof of sensor streaming.

Do not ask the owner to rotate the handset before hardware streaming has been established.

## PHASE 5 — INTERACTIVE OWNER CALIBRATION

The owner is physically available to move the handset.

Once genuine fresh sensor samples are available, print prominent instructions in the foreground.

First:

OWNER ACTION REQUIRED — HOLD PHONE UPRIGHT IN PORTRAIT, SCREEN FACING YOU.

Wait for acknowledgement and record 10 seconds of static samples.

Next:

OWNER ACTION REQUIRED — ROTATE PHONE SIDEWAYS, TOP EDGE POINTING LEFT. HOLD UPRIGHT, NOT FLAT.

Capture gyro motion and static gravity data.

Next:

OWNER ACTION REQUIRED — ROTATE TO THE OPPOSITE LANDSCAPE SIDE, TOP EDGE POINTING RIGHT.

Capture motion and static samples.

Next:

OWNER ACTION REQUIRED — RETURN PHONE TO UPRIGHT PORTRAIT.

Collect additional face-up, face-down and reverse portrait samples as needed.

Derive the physical mount matrix from genuine measured vectors.

Never hardcode a matrix just to force the expected screen orientation.

## PHASE 6 — THE ULTIMATE AUTO-ROTATION TEST

Print the following prominently:

========================================
HARDWARE SENSORS READY — ROTATE PHONE NOW
========================================

Place the phone sideways in landscape, upright on its long edge, screen facing you. Leave it in this position and acknowledge. Do not change any software orientation settings.

Wait for acknowledgement.

With the physical phone remaining sideways:

1. Set Nuxel orientation policy to locked portrait using the production interface.
2. Verify actual compositor portrait orientation.
3. Record the current live hardware gravity vector.
4. Switch ONLY the production orientation mode to Auto.
5. Observe the genuine sensor-driven orientation decision.
6. Verify Phoc applies the correct landscape transform.
7. Verify actual logical display geometry.
8. Capture a screenshot.
9. Ask the owner to visually confirm the rotation.
10. Verify touchscreen coordinate alignment.
11. Verify that landscape remains stable for at least 60 seconds.

Target automatic rotation within two seconds of stable gravity.

Do not manually request landscape.

Do not directly apply a landscape compositor transform.

Do not inject simulated sensor data.

Do not use application orientation scopes to fake Auto success.

If the test fails, fix the actual failing layer and repeat the genuine test.

## PHASE 7 — FULL PRODUCTION INTEGRATION

Ensure Auto works through Nuxel Quick Settings and the normal Settings application.

Test both landscape directions, portrait return, supported reverse portrait, flat desk behavior, lock/unlock, screen off/on, touch alignment and app-specific orientation scopes.

Preserve the previous user-selected mode when a forced-orientation application exits or crashes.

Preserve the working 60 Hz compositor and DMA-BUF zero-copy graphics pipeline.

Implement a robust native initialization lifecycle with truthful readiness, bounded startup, exclusive transport ownership, failure recovery and controlled retries.

Coordinate with GNSS PR #127.

GPS OFF must not indiscriminately disable a sensor hub still required by the accelerometer and gyroscope.

No permanently disabled GNSS workaround.

## PHASE 8 — PERSISTENCE

Make the finished implementation work automatically after reboot, without manual SSH commands.

Test:

- Three reboots.
- Five suspend/resume cycles.
- Twenty genuine orientation transitions.
- Ten minutes of sustained sensor streaming.
- Sixty minutes of Auto idle endurance where feasible.
- GNSS coexistence.
- Service restart recovery.
- Touch alignment and graphics regression.
- Boot performance regression.

If any test cannot be performed, record it as NOT_RUN, with the exact reason.

No one-time success accepted as persistent functionality.

Avoid TWRP flashing unless an actual demonstrated kernel defect requires it. Any proposed flash must have a qualified candidate, verified rollback and separate approval.

## PHASE 9 — COMPLETE THE BRANCH AND PR

Update:

- pwn-sens-final-results.md
- Sensor current-state documentation.
- Timestamped evidence directories.
- Rootfs build and installation integration.
- Native sensor implementation.
- Regression tests.
- PR #128.

Record exact source commits, built and installed hashes, actual hardware logs, firmware startup receipts, real sensor samples, calibration matrix, compositor transforms and timings.

Run git diff --check and all applicable regression suites.

Commit and push scoped fixes to cs/pwn-sens-final.

Do not merge to main, create a release or version-bump without separate instruction.

Continue until the physical acceptance gates pass or an irreducible external prerequisite genuinely prevents further safe progress. In that case identify the exact smallest action needed from the owner, complete remaining independent work and preserve the evidence.

No more repetitive offline-only status sessions when a qualified hardware trial is ready for owner approval.

REAL MCU FIRST LIGHT.
REAL HARDWARE SENSORS.
REAL PENGUIN PHYSICS.
REAL AUTOMATIC ROTATION.
ZERO ANDROID USERSPACE DEPENDENCIES.

OPERATION PWN-SENS-FINAL R3 — MAKE THAT PENGUIN ROTATE.

START NOW.

[Owner-only unlock credential removed; enter on the handset when needed.]
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
