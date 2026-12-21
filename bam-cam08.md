# ONYX MISSION 08 FINAL — OPERATION PENGUIN THIRD EYE

## PRIMARY DIRECTIVE

ACTION ONLY. Execute, implement, build, deploy, physically test, fix and qualify the Samsung S5K3M3 rear telephoto camera on Nuxel.

The objective is MISSION_08_PASS.

Mission 07 is now officially PASS. The previous Mission 08 prerequisite blocker has been resolved. Do not stop because historical ledger entries still describe Mission 07 as BLOCKED.

Resume existing implementations, hardware research and experimental artifacts. Do not restart camera bring-up from scratch.

Get Nuxel's third physical eye working while preserving its two already-qualified eyes.

## 1. Environment

- Repository: illdynamics/nuxel
- Worktree: ~/x/nuxel-cam-final
- Branch: cs/pwn-cam-final
- PR: #126, keep open and unmerged.
- Mission 07 completion commit: 67023927dba22dfd4f92908b19fab4c7d2a3784e
- Device: Samsung Galaxy S10+ beyond2lte SM-G975F rev26.
- Expected kernel: 4.14.253-g73727632c863-dirty #16.
- CONFIG_CMA_SIZE_MBYTES=256.
- Expected CmaTotal: 360448 kB.
- SSH: ssh nuxel-s10
- Alternative SSH: ssh -i ~wicked/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes root@10.11.12.99
- Firmware reference: ~/x/nuxel/packs
- Native kernel build tree: /root/usbc-kernel-candidate

Verify actual HEAD, running kernel, device health and runtime ownership before modifying anything.

## 2. Preserve existing physical achievements

Mission 06 PASS:

- S5K2L4 rear-main.
- Genuine silicon ID 0x20c4.
- 2016x1512 RAW10.
- 1800 consecutive frames previously qualified.
- Approximately 30 FPS.
- Zero unexplained sequence gaps.

Mission 07 PASS:

- S5K3P9 rear ultrawide.
- Genuine silicon ID 0x3109, revision 0xa101.
- Independent CSIS receiver 17040000.
- 2304x1728 RAW10 BA10.
- 3600 consecutive frames at 60.04 FPS.
- Zero sequence gaps.
- Zero DMA/receiver errors.
- Ten successful STREAMON/OFF cycles.
- Clean runtime PM and CMA cleanup.
- Guarded --rear-extra runtime support deployed.
- Rear-main regression passed at 30.08 FPS.
- Zero reboots and zero flashes.

Read docs/camera/mission07-s5k3p9-acceptance.md.

Preserve the qualified module artifacts, approval manifests, firmware and runtime configuration before making changes.

Do not regress either working sensor.

## 3. Recover previous Mission 08 research

Read the relevant sections of:

- pwn-cam-final-current-state.md
- pwn-cam-final-implementation-plan.md
- pwn-cam-final-run-ledger.md
- ONYX-CAMERA-MISSIONS/08-onyx-rear-telephoto-s5k3m3.md
- ONYX-CAMERA-MISSIONS/csft-08-onyx-rear-telephoto-s5k3m3-20261218-144102-run.log
- ONYX-CAMERA-MISSIONS/csft-08-onyx-rear-telephoto-s5k3m3-20261218-175956-run.log

Inspect /root/cam-m08/ and earlier camera bring-up artifacts where available.

Existing source-backed telephoto observations:

- Sensor: Samsung S5K3M3.
- Physical I2C client: 6-002d.
- DT node: hsi2c@108D0000/fimc-is-3m3@2D.
- Seven-bit I2C address: 0x2d.
- Shared CIS_CLK0: 157.
- Shared DFTMUX0: 151.
- Reset: gpg3/0, active low.
- Subcamera selector: gpg4/3.
- OIS reset: gpg0/6.
- MCLK pin: gpc1/4.
- Vendor power_seq_id=1.
- Existing native s5k3m3_model and mode tables.
- Existing samsung/s10/s5k3m3.s5k firmware.

Revalidate these against the actual rev26 board and pinned source.

Previous failures include:

- I2C timeout.
- SDA low.
- Pinctrl setting application failure.
- Probe error -EINVAL.
- Probe error -ENODEV.
- Deliberate rear_only model filtering.

Distinguish these failures. They are not necessarily manifestations of the same root cause.

Historical Mission 08 gate-stop commit 3176fa14 is superseded by Mission 07 PASS.

## 4. Resolve the telephoto electrical and ownership contract

This is the primary blocker.

Reconcile the exact stock S5K3M3 NORMAL ON/OFF power sequence against the current native implementation.

Inspect:

- fimc-is-device-module-3m3.c
- fimc-is-cis-3m3.c
- fimc-is-cis-3m3.h
- Applicable 3M3 setfile headers.
- Rev26 board DTS.
- drivers/s10-camera-v4l2/s5k-cis.c
- drivers/s10-camera-v4l2/exynos9820-csis.c
- kernel/s10plus/dts/nuxel-camera-v4l2.dtso
- Existing native DFTMUX and subcamera mux implementations.

Resolve:

- HSI2C adapter ownership.
- Default, init, active and idle pinctrl states.
- Physical SDA/SCL idle state.
- Shared CIS0 and DFTMUX0 ownership.
- Subcamera selector polarity and state.
- Exact regulator dependencies and enable ordering.
- Conditional front-sub and CAM I/O rails.
- Reset timing.
- AF/OIS dependencies required for sensor power-up.
- Clock rate and timing requirements.
- Correct reverse-order power-down.

Investigate the previously observed pinctrl error separately from the I2C timeout.

Instrument the relevant pinctrl and probe paths if necessary to identify the exact failing operation.

Do not treat deliberate -ENODEV filtering as proof of electrical failure.

Do not force a stuck I2C bus or repeatedly retry a failing bind.

Do not blindly toggle GPIOs, regulators, OIS or actuator controls.

If bus recovery is necessary, use only a source-backed, qualified adapter recovery mechanism after confirming exclusive ownership and safe electrical conditions.

## 5. Implement guarded telephoto activation

Extend the successful Mission 07 runtime architecture rather than replacing it.

Add an explicit, narrowly scoped telephoto activation policy if required.

Requirements:

- Default behavior remains safe.
- Existing --rear-extra behavior remains compatible.
- Only the exact qualified S5K3M3 endpoint may be activated.
- Unqualified front sensors remain excluded.
- Shared clock, mux, power and receiver ownership must be serialized.
- No concurrent incompatible ownership.
- No globally disabling model filters.
- No uncontrolled binding of every sensor.
- Correct rollback on every partial activation failure.

Independent sequential telephoto qualification is sufficient for Mission 08.

Do not require simultaneous three-camera streaming.

Do not expand scope into full application lens switching; that belongs to Mission 11.

## 6. Native build and deployment qualification

Reuse the Mission 07 dependency-export recovery and exact-tree incremental build path.

Require:

- Exact running-kernel vermagic.
- Zero undefined modpost symbols.
- Compatible symbol CRCs.
- Qualified module dependencies.
- Validated S5K3M3 firmware container.
- Exact artifact hashes.
- Existing guarded runtime approval workflow.
- Verified rollback artifacts.
- Offline tests for changed sensor, clock, mux and power paths.

Use the native Linux build environment for Linux-only compilation.

Avoid full kernel rebuilds unless demonstrated necessary.

Do not fabricate approval manifests or weaken deployment gates.

Deploy qualified artifacts through the existing guarded runtime mechanism.

## 7. Genuine telephoto silicon identification

Obtain a genuine S5K3M3 model-ID and revision read from physical hardware.

Determine the expected model ID and register widths from the pinned source and existing native model contract.

Do not invent an expected value.

Do not substitute:

- Device-tree compatible strings.
- Driver names.
- Firmware filenames.
- Successful module loading.
- Successful I2C client registration.

Only an actual matching physical register response establishes silicon identity.

Record the exact model ID, revision, I2C client, power state and clock state.

If the read fails, diagnose the first failing stage rather than proceeding to STREAMON.

## 8. Implement the native telephoto CSIS stream contract

Select one conservative, source-backed S5K3M3 RAW10 mode.

Derive from the exact applicable vendor setfile:

- Resolution.
- Bayer order.
- Lane count.
- Link frequency.
- Pixel rate.
- Line length.
- Frame length.
- Expected FPS.
- Virtual-channel layout.
- PDAF configuration where applicable.
- Stride and sizeimage.

Do not reuse the S5K2L4 or S5K3P9 stream contract blindly.

Resolve the physical CSIS receiver from the live media topology and source-backed routing.

Do not assume /dev/video2 or any other fixed node.

Extend the existing native CSIS contract validation with the smallest necessary sensor-specific changes.

Reuse qualified clock lifecycle, DMA rotation, interrupt handling, runtime PM and CMA allocation mechanisms.

Preserve the previously qualified 2L4 and 3P9 contracts.

## 9. OPERATION THIRD EYE — physical first light

Negotiate the complete media graph and capture format.

Obtain the first genuine physical S5K3M3 RAW frame.

Save a private RAW sample and converted viewable preview outside Git.

Verify:

- Exact payload size.
- Valid RAW10 sample range.
- Correct Bayer interpretation.
- Non-fabricated optical content.
- Temporal frame variation.
- Correct physical sensor identity.

If owner optical verification is required, ask the owner to point the phone at a recognizable scene and briefly cover the telephoto lens.

Do not claim optical verification merely because frame hashes differ.

Continue directly into sustained capture qualification.

## 10. Physical acceptance matrix

Reuse the lightweight native C rawcap/rawcap3 benchmark from Missions 06 and 07.

Do not perform full-frame Python copying, hashing, demosaicing or disk writes inside the primary timing loop.

Separate throughput measurement from optical-content verification.

Require:

- Single genuine RAW frame.
- Eight unique RAW frames.
- 30 consecutive frames.
- 120 consecutive frames.
- 300 consecutive frames.
- Ten successful STREAMON/OFF cycles.
- Sustained 60-second capture.

Measure:

- Actual FPS versus source-backed mode timing.
- DQBUF sequence numbers.
- Monotonic timestamps.
- Sequence gaps.
- Buffer starvation.
- DMA errors.
- Receiver errors.
- FIFO errors.
- SysMMU faults.
- CMA usage and cleanup.
- Runtime PM behavior.

Require zero unexplained steady-state sequence gaps and throughput consistent with the selected telephoto mode.

Do not assume the telephoto must achieve the ultrawide's 60 FPS.

If capture is unstable, isolate measurement overhead from hardware loss before changing the driver.

## 11. Triple-eye regression

After telephoto qualification, stop streaming and release all shared resources cleanly.

Restore/select each previously qualified sensor sequentially.

Test rear-main S5K2L4:

- Minimum 120 consecutive RAW frames.
- Approximately 30 FPS under equivalent conditions.
- Zero unexplained sequence gaps.
- Zero DMA/receiver errors.

Test rear ultrawide S5K3P9:

- Minimum 120 consecutive RAW frames.
- Approximately 60 FPS under equivalent conditions.
- Zero unexplained sequence gaps.
- Zero DMA/receiver errors.

Test telephoto S5K3M3 again after both regressions.

Require repeatable activation and safe resource handoff.

Verify:

- No leaked mux ownership.
- No leaked regulator or clock references.
- No stale DMA buffers.
- No stale capture marker.
- Runtime PM suspended after use.
- CMA returns to comparable baseline.
- No kernel panic.
- No new SysMMU faults.
- No failed camera units.
- SSH, Wi-Fi, modem and unrelated services remain functional.

Preserve First Sight camera provider, PipeWire, camera portal, bridge authentication and Software fixes.

Leave the handset in its qualified normal runtime configuration.

## 12. Authorization

Authorized to execute all necessary work within Mission 08:

- Repository source changes.
- Native incremental builds.
- Firmware container corrections from verified source.
- Qualified module deployment.
- Guarded runtime overlay activation.
- Source-backed sensor power sequencing.
- Necessary camera service restarts.
- Physical RAW capture.
- Sequential sensor regression tests.
- Documentation.
- Normal commits and pushes.

Not authorized without separate artifact-specific owner approval:

- BOOT, DTB or DTBO flashing.
- Boot-critical modifications.
- Disruptive reboot or recovery operations.
- Unqualified electrical experiments.

Prefer ZERO reboots and ZERO flashes.

No Android HAL, Bionic, libhybris, fake frames, unrestricted I2C scans, forced probes, overvoltage, vendor STREAMON or security bypasses.

Preserve other agents' work.

Do not expose private keys, credentials or private optical evidence.

After three distinct evidence-backed attempts at the same unresolved blocker, stop with an actionable escalation.

Do not repeat failed experiments.

## 13. Documentation and final completion

Update:

- pwn-cam-final-current-state.md
- pwn-cam-final-implementation-plan.md
- pwn-cam-final-run-ledger.md

Create:

docs/camera/mission08-s5k3m3-acceptance.md

Include exact source SHA, kernel, artifact hashes, root cause, implementation changes, commands, measurements, physical acceptance results and remaining limitations.

Commit verified changes and push normally to cs/pwn-cam-final.

Never force-push or merge PR #126.

Final report:

- Mission 08: PASS / BLOCKED / ALREADY_VERIFIED
- Previous I2C blocker root cause
- Genuine S5K3M3 chip ID
- Silicon revision
- Physical CSIS receiver
- Resolution and Bayer format
- Frames captured
- Unique frame samples
- Expected and measured FPS
- Sequence gaps
- DMA/receiver errors
- Ten-cycle result
- Sustained capture result
- Shared resource release result
- S5K2L4 regression result
- S5K3P9 regression result
- S5K3M3 repeatability result
- Reboots/flashes
- Commit SHA
- Remaining blockers
- BAM-O-METER
- MISSION_09_READY: YES / NO

Only emit MISSION_08_PASS when all required physical acceptance gates are supported by genuine evidence.

Do not start Mission 09.

BEGIN EXECUTION NOW.

OPERATION PENGUIN THIRD EYE.

MAKE ALL THREE REAR CAMERAS PHYSICALLY WORK.

NATIVE LINUX. NO ANDROID USERSPACE. NO FAKE BAM.

CAMAGEDDON CONTINUES.
