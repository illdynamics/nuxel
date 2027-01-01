# ONYX MISSION 12 FINISHER — OPERATION PENGUIN PERFECT VISION

## OBJECTIVE

Resume Mission 12 from its current PARTIAL checkpoint and finish it completely.

Deliver genuine, correctly processed, recognizable, full-colour camera images and stable live previews from all five physical Samsung Galaxy S10+ camera sensors.

Achieve sustained 1080p30 processed preview wherever physically supported.

This is an implementation and live qualification mission, not another investigation-only or planning exercise.

## EXECUTION CONTRACT

- Worktree: `~/x/nuxel-cam-final`
- Branch: `cs/pwn-cam-final`
- PR #126: keep open and unmerged.
- Target: Samsung Galaxy S10+ beyond2lte SM-G975F rev26.
- SSH: `nuxel-s10`.
- Verify current HEAD, live kernel, installed artifacts and handset health.
- Read the latest current-state, implementation-plan, run-ledger and Mission 12 report.
- Resume existing implementation. Do not restart completed work.
- Native Linux only. Zero Android HAL, Bionic or libhybris dependencies.
- No fake frames, fabricated acceptance results, permission bypasses or temporary hacks presented as permanent fixes.
- Authorized to implement, build, install dependencies, deploy compatible userspace components, restart relevant camera services and perform live camera tests.
- Coordinate exclusive handset access with other agents.
- Preserve GNSS, fingerprint, telephony and all other working subsystems.
- Boot-critical modifications and partition flashes require explicit artifact-specific owner authorization.
- Do not begin Mission 13.

## CURRENT CHECKPOINT

Mission 11 PASS remains the accepted prerequisite.

Mission 12 PARTIAL has already delivered:

- Native calibrated software ISP.
- `libgstnuxelbayer.so`.
- `libgstnuxelnv12.so`.
- Native GRBG10 to NV12 and RGBA processing.
- Black-level correction and RGB calibration.
- Exposure/gain integration.
- Orientation and scaling infrastructure.
- `/etc/nuxel/camera/m12-calibration.json`.
- Active native camera provider.
- Published PipeWire camera node.
- Genuine decoded 1512 × 2016 JPEG photographs.
- Different hashes from consecutive physical captures.
- RAW capture at 30.05 FPS with zero sequence gaps.
- 53 pytest passes, 4 skipped, 52 offline gates passed and CSIS IRQ PASS.

Current blockers:

- Processed 1080p preview: approximately 12.95 FPS.
- 97 sequence gaps during the measured processing run.
- System load approximately 15.
- Existing `ssp-bridge` consuming approximately 98% CPU.
- Thermal readings reaching 75°C.
- All-sensor colour, brightness and orientation acceptance incomplete.
- Owner-visible live preview not yet qualified.

Verify these conditions against the latest live state rather than assuming they remain unchanged.

## PHASE 1 — ELIMINATE PERFORMANCE INTERFERENCE

Investigate the excessive system load and SSP bridge CPU consumption.

Measure:

- Per-process and per-thread CPU utilization.
- CPU frequencies and thermal throttling.
- Memory pressure.
- Camera processing thread utilization.
- GStreamer queue behaviour.
- Buffer allocation and copying overhead.
- RAW capture throughput versus processed output throughput.
- Time spent in demosaicing, calibration, scaling and colour conversion.

Determine whether the SSP bridge is contributing materially to the camera bottleneck.

Coordinate with the GNSS agent or owner before modifying shared services.

If authorized, perform a controlled comparison with and without the interfering workload, restoring the original service state immediately afterward.

Do not permanently disable GNSS, sensors or other hardware services to make camera benchmarks pass.

If an SSP bridge defect is identified, document the exact root cause and coordinate its proper resolution.

Repeat the camera benchmark under representative normal operating conditions.

## PHASE 2 — OPTIMIZE THE NATIVE IMAGE PIPELINE

Profile the existing `nuxelnv12` and `nuxelbayer2rgb` implementations.

Identify the actual processing bottlenecks before making architectural changes.

Optimize where supported:

- ARM64 NEON/SIMD processing.
- Efficient Bayer demosaicing.
- Direct Bayer-to-NV12 conversion.
- Fused calibration, scaling and colour conversion.
- Cache-friendly memory access.
- Reusable aligned buffers.
- Elimination of unnecessary intermediate RGB/RGBA buffers.
- Elimination of redundant full-frame copies.
- Efficient GStreamer buffer pools.
- Bounded queues and correct backpressure.
- Efficient worker scheduling.
- Hardware-supported GPU processing where genuinely beneficial.

Evaluate the native Exynos ISP and Mali GPU paths where available.

Use existing native infrastructure rather than introducing Android dependencies.

If limited GPU or DMA-BUF groundwork is necessary to meet Mission 12 acceptance, implement the required portion cleanly and document it for Mission 21.

Do not unnecessarily expand into the entire Mission 21 scope.

Do not sacrifice image quality, resolution, frame correctness or privacy enforcement merely to inflate FPS.

Target sustained 1080p30 processed output from sensors and modes capable of supporting it.

For sensors whose qualified physical modes cannot sustain 30 FPS, qualify their genuine supported frame rates and investigate source-backed alternative modes where appropriate.

Never manufacture frames or count duplicated frames as additional throughput.

## PHASE 3 — QUALIFY ALL FIVE PHYSICAL EYES

Independently qualify:

1. Rear main — S5K2L4.
2. Rear ultrawide — S5K3P9.
3. Rear telephoto — S5K3M3.
4. Front main — S5K3J1.
5. Front auxiliary/wide — S5K4HA.

For EACH sensor:

- Verify genuine physical sensor identity.
- Verify RAW10 packing, bit alignment, stride and active dimensions.
- Verify the actual Bayer/CFA pattern.
- Verify sensor-specific black and white levels.
- Verify exposure and analogue/digital gain controls.
- Verify supported white balance and colour correction.
- Verify correct mounting orientation.
- Verify scaling, aspect ratio and crop.
- Verify recognizable full-colour output.
- Verify changing physical scene content.
- Verify correct front-camera preview mirroring and saved-image orientation.
- Verify supported autofocus controls where genuinely implemented.
- Explicitly document unsupported hardware controls.

Maintain separate sensor-specific calibration profiles where required.

Do not blindly apply the rear-main calibration to every other sensor.

Specifically investigate the previously observed:

- Excessively dark rear-main images.
- Almost entirely white rear-ultrawide images.
- Washed-out grey rear-telephoto images.

Determine whether these are caused by sensor exposure, saturation, RAW interpretation, black-level handling, CFA mismatch, colour processing or another verified defect.

Fix the actual cause.

Do not merely brighten noise, suppress errors or apply arbitrary image transformations to conceal defects.

Use controlled light/dark scene comparisons and genuine physical image evidence.

## PHASE 4 — SHOW THE OWNER THE PENGUIN'S FIVE EYES

Produce a genuine processed preview and decoded JPEG from every physical camera.

Store the private test images in a clearly identified directory on the handset, outside Git.

Provide exact file paths and retrieval commands.

Open a genuine native live preview directly on the handset display.

Use the existing Nuxel Camera application if its current integration supports this, or an appropriate native GStreamer preview consumer.

Do not substitute a static photograph for a live preview.

Demonstrate that the preview responds to actual physical scene changes.

When physical interaction is required, tell the owner exactly what to do and monitor the corresponding operation.

Verify:

- Recognizable scene.
- Correct brightness.
- Natural colours.
- Correct orientation.
- Correct aspect ratio.
- Genuine motion.
- Stable preview.
- No frozen, repeated or synthetic frames.

Obtain actual owner confirmation where visual acceptance requires it.

Do not fabricate owner confirmation.

Full production application integration remains within Missions 13–16. Do not unnecessarily implement those missions here.

## PHASE 5 — PERFORMANCE AND ENDURANCE QUALIFICATION

For each sensor, measure the highest currently qualified practical preview mode.

Record:

- Input resolution and FPS.
- Output resolution and FPS.
- Actual delivered frame count.
- Dropped frames and sequence gaps.
- End-to-end processing latency.
- CPU utilization.
- GPU utilization where applicable.
- Thermal readings before, during and after capture.
- Memory and CMA utilization.
- Receiver and DMA errors.
- Processing backend used.

Perform at least:

- 60 seconds sustained processed preview per sensor.
- 10 minutes sustained preview on the primary supported 1080p30 path.
- 10 preview start/stop cycles per sensor.
- 5 genuine decoded photographs per sensor.
- A complete five-camera switching regression.
- Concurrent-client arbitration regression.
- Crashed-client recovery regression.
- Resource cleanup verification.

Preserve all Mission 11 acceptance guarantees.

Verify no new camera-originated kernel WARNING, BUG, panic, SysMMU fault or persistent resource leak.

Test under representative normal operating conditions, not only an artificially idle system.

## PHASE 6 — DEPLOYMENT AND FINAL REGRESSION

Deploy the qualified implementation to the live handset.

Verify:

- Correct installed artifact hashes.
- Correct service startup.
- Correct native camera provider operation.
- Correct PipeWire publication.
- Correct per-sensor calibration selection.
- Correct privacy and permission enforcement.
- Correct restoration of any temporarily paused services.
- Existing GNSS and other hardware services remain functional.
- All five physical cameras remain accessible.

Run all applicable camera automated tests and offline gates.

Investigate newly introduced failures and fix them properly.

Do not silently remove, weaken or skip acceptance tests to obtain a PASS.

## PHASE 7 — FINAL HANDOVER

Update:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`
- `docs/camera/mission12-native-image-processing.md`
- Camera capability matrix.
- Relevant packaging and deployment manifests.

Record exact source commits, installed artifact hashes, benchmark commands, measured results, remaining hardware limitations and reboot/flash counts.

Commit and push all qualified implementation changes to `cs/pwn-cam-final`.

Keep PR #126 open and unmerged.

Preserve private images, credentials, backups and unrelated agent changes.

## FINAL ACCEPTANCE GATE

Declare `MISSION_12_PASS` only when:

- All five physical cameras produce genuine recognizable processed colour images.
- Correct brightness, colour, orientation and aspect ratio are qualified.
- Genuine stable live preview is demonstrated.
- Sustained 1080p30 is achieved on applicable supported hardware paths.
- Lower hardware-limited modes are accurately qualified and documented.
- Processing latency, CPU usage and thermal behaviour are measured.
- Camera switching and resource arbitration remain functional.
- Automated regression tests pass.
- Privacy and security enforcement remain intact.
- No Android userspace dependencies are introduced.
- Qualified changes are deployed, committed and pushed.

Continue through implementation defects rather than stopping at the first failed test.

After three genuinely distinct evidence-backed attempts at an unresolved blocker, reassess the architecture and determine the next justified experiment. Do not repeat identical failed approaches.

Stop only for a genuine owner-dependent action, safety-critical blocker, required authorization or exhausted viable evidence-backed approaches.

If blocked, report the exact blocker and preserve all verified progress. Never falsely declare PASS.

## FINAL REPORT

Report:

- Mission 12 completion percentage.
- PASS or BLOCKED.
- Five-sensor acceptance matrix.
- Before/after performance comparison.
- Exact paths to all five processed preview images.
- Remaining limitations.
- Commit SHA.
- PR status.
- Reboot/flash count.
- BAM-O-METER.
- `READY_FOR_ONYX_MISSIONS_13_16: YES/NO`.

ACTION ONLY.

IMPLEMENT. PROFILE. OPTIMIZE. TEST. FIX. DEPLOY. QUALIFY. COMMIT. PUSH.

NO HALF-ASSING. NO FAKE BAM.

GIVE THE PENGUIN PERFECT VISION.

FINISH MISSION 12.
