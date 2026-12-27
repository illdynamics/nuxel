# ONYX MISSION 22B — MAXIMUM OVERDRIVE

## R4 — controlling camera-only scope (owner-approved)

This scope supersedes conflicting historical mission requirements, gate labels, plans and forensic handovers. MFC hardware encoding, hardware video decoding, codec firmware/driver bring-up and hardware codec throughput are deferred to separate future projects; do not investigate, implement, probe, load, enable or qualify them here. They are NOT CAMAGEDDON blockers or mandatory gates. Preserve historical evidence and existing safe disabled state; do not delete unrelated code or artifacts. Record transferred gates as DEFERRED_OUTSIDE_CAMAGEDDON, never PASS. No dependency on future codec missions. Camera sensor/receiver, controls, GPU ISP, DMA-BUF, zero-copy transport, software recording and software playback remain mandatory within their applicable mission scope. Measure actual copies at every boundary; do not promise zero-copy through software codecs or unsupported app APIs. Qualify actual supported recording profiles, keep existing qualified baseline and A/V, duration, privacy, lifecycle and regression thresholds; higher codec-limited profiles remain hidden with measured reasons, not falsely passed. Sensor FPS is independent of encoded FPS. No new flash or reboot authorization. All other acceptance and safety gates remain intact. Use latest completed PRE24C appended authorization matrix (not stale bundled snapshot); individually supported independent work may proceed, unresolved camera evidence blocks affected modes only. Report camera-only PASS separately from deferred codec capability.


## PRE24B — authoritative evidence handover (controlling clarification)

Use the single append-only `camageddon-modes.md` from `~/x/nuxel-cam-sherlonq`. PRE24B Part II supplements the original PRE24; the latest PRE24C final authoritative authorization matrix (Section 30 is historical until superseded) supersedes conflicting historical classifications. Verify target rev26, completed forensic status, stable IDs, evidence and whole-file SHA-256. Read a stable completed snapshot; copy it into the active mission as `./camageddon-modes.md` when needed, without overwriting unrelated local edits. Record source and local hashes. No routine approval is needed for this read-only handover. Never edit the forensic allowlist to authorize a mode. Conditional certification is usable for individually source-authorized modes; it is not blanket approval. Preserve existing working modes subject to safety; block only affected new modes if evidence is missing or incompatible. SetB, special-purpose and unresolved configurations stay gated. Source authorization is not physical qualification or production exposure. Do not wait idly for PRE24C: continue independent work, reconcile final findings before affected deployment or acceptance. Recheck changes against pinned implementation revisions; do not assume the forensic snapshot describes current HEAD. No duplicate exhaustive discovery.

Before affected deployment reconcile M21, M22A and completed PRE24B findings, including exact mode mapping and applicable M23/M24 kernel dependencies. Missing evidence blocks only affected operations; retain all boot-critical authorization and rollback gates.

## OPERATION PHYSICAL BAMAGEDDON
### STRICT ACTION-ONLY — FINAL HARDWARE QUALIFICATION

TARGET ENTRY COMPLETION: approximately 75%.

TARGET EXIT COMPLETION: 100% OF MISSION 22.

You are continuing the completed offline Mission 22A implementation.

Your objective is to deploy, physically qualify, optimize and finish the maximum safe native hardware capabilities of all five Samsung Galaxy S10+ cameras.

Do not restart the entire investigation.

DEPLOY → MEASURE → FIX → QUALIFY → COMMIT → PUSH.

## 00 — Execution environment

- Agent: ONYX.
- Worktree: `~/x/nuxel-cam-m22`
- Branch: `cs/pwn-cam-m22`
- Integration branch: `cs/pwn-cam-final`
- Integration PR: #126.
- Target: Samsung Galaxy S10+ SM-G975F, beyond2lte, rev26.
- Handset: `ssh nuxel-s10`
- Reference material: `~/x/nuxel/packs`

Read:

- Original Mission 22 requirements.
- M22A offline acceptance.
- M22B physical handover.
- Current capability matrix.
- Kernel candidate manifest.
- Hardware controls report.
- Latest current-state document and run ledger.
- SherloNQ's completed `camageddon-modes.md`.
- Applicable M21, M23 and M24 integration findings.

Verify exact branch, HEAD and artifacts.

Preserve all valid prior work.

## 01 — Exclusive physical handset ownership

The owner launching this online mission authorizes normal camera maintenance only after exclusive handset handover has been confirmed.

Verify that no other agent owns the camera, microphone or conflicting maintenance operations.

Once exclusive ownership is established, you are authorized to perform:

- SSH diagnostics.
- Native builds.
- Guarded runtime deployments.
- Qualified module installation.
- Targeted service restarts.
- Camera and microphone capture.
- Mode switching.
- Physical qualification.
- Evidence-backed implementation fixes.
- Performance optimization.

Do not request repetitive approval for routine authorized operations.

Boot-critical writes, TWRP flashes and disruptive reboots require explicit approval tied to the exact candidate.

Flash and torch activation require appropriate owner consent.

Do not interrupt another agent's active handset mission.

## 02 — Establish the live baseline

Before modifying anything, record:

- Exact device identity and revision.
- Running kernel release and build.
- Boot ID and uptime.
- Loaded modules.
- Installed artifact hashes.
- Device-tree and overlay state.
- Runtime approval manifest.
- Camera ownership.
- Media graph.
- Existing sensor modes.
- GPU and PipeWire state.
- CMA and memory state.
- Temperature.
- Failed services.
- Relevant kernel errors.
- Networking and SSH health.

Verify the current kernel against the M22A build manifest.

Do not assume the historical kernel is still running.

Create a complete rollback snapshot of affected artifacts.

Establish genuine working baseline captures from all five existing modes.

Investigate any baseline failure before introducing unrelated new changes.

## 03 — Consolidated deployment gate

Reconcile verified M21, M22A and applicable M23/M24 kernel dependencies.

Consume SherloNQ's final source-backed mode findings.

Determine whether each change requires:

- Userspace deployment.
- Firmware table replacement.
- Loadable kernel modules.
- Device-tree overlay changes.
- Boot-image replacement.

Prefer qualified runtime deployment when safe.

Verify exact vermagic, symbol CRCs, firmware hashes and approval manifest integrity.

Never load mismatched modules.

If a boot-image replacement is genuinely required:

1. Build the consolidated candidate.
2. Verify exact target compatibility.
3. Record source commits and configuration.
4. Verify artifact SHA-256.
5. Prepare a known-good rollback image.
6. Prepare the recovery procedure.
7. Obtain explicit owner approval.
8. Coordinate the TWRP flash.
9. Verify the resulting boot and system health.

Avoid separate flashes for compatible M22, M23 and M24 changes.

Do not combine unreviewed experiments into the production kernel.

After any failed boot or unexpected reboot, investigate recovery evidence before attempting another deployment.

## 04 — REAR MAIN 60 FPS BAMAGEDDON

Highest-priority new sensor-mode qualification:

S5K2L4 rear main, 4032×2268 at genuine 60 FPS, subject to verified source and board compatibility.

Qualify:

- Correct physical sensor identity.
- Correct sensor mode.
- Exact negotiated RAW dimensions.
- Actual frame interval.
- Unique frame delivery.
- Monotonic timestamps.
- Sequence continuity.
- CSI and DMA counters.
- Correct image content.
- Exposure and gain limits.
- Clean STREAMON and STREAMOFF.
- Safe restart.
- Shared resource release.

Test:

- 1 frame.
- 8 frames.
- 30 frames.
- 120 frames.
- 300 frames.
- At least 60 seconds sustained capture.

Use lightweight native capture instrumentation.

Avoid full-frame hashing or synchronous disk writes inside timing-critical loops.

Measure actual sensor cadence.

Do not confuse 60 FPS sensor output with 60 FPS processed or encoded output.

Preserve the existing rear-main 30 FPS mode.

## 05 — UNLOCK ALL FIVE EYES

Physically qualify every applicable new M22 mode.

### Rear main — S5K2L4

- Existing 30 FPS baseline.
- Genuine 60 FPS candidate.
- Maximum native still resolution.
- Additional supported modes from verified source findings.

### Rear ultrawide — S5K3P9

- Preserve 2304×1728 at 60 FPS.
- Qualify 4608×3456 at 30 FPS.
- Qualify additional implemented source-backed modes.
- Resolve any remaining 60 FPS clock or lifecycle regression.

### Rear telephoto — S5K3M3

- Preserve 2016×1512 at 30 FPS.
- Qualify 4032×3024 at 30 FPS.
- Qualify additional implemented modes.
- Resolve initialization and shared-resource regressions.

### Front main — S5K3J1

- Preserve 1824×1368 at 30 FPS.
- Qualify 3648×2736 at 30 FPS.
- Qualify additional implemented modes.
- Preserve correct physical identity and orientation.

### Front auxiliary — S5K4HA

- Preserve 3104×2326 at 24 FPS.
- Qualify 768×576 at 120 FPS.
- Qualify additional implemented source-backed modes.
- Resolve remaining capture initialization defects.
- Prepare the verified capability foundation for M23.

Do not perform M23-specific optical ultrawide selfie acceptance here.

For every applicable continuous mode, perform the 1/8/30/120/300-frame sequence, ten start/stop cycles and at least 60 seconds sustained capture.

For genuine burst modes, qualify supported duration, unique frames, repeatability and recovery.

Require zero unexplained steady-state frame gaps for qualification.

## 06 — 60 FPS LIFECYCLE EXTERMINATOR

For every affected 60 FPS mode, physically execute:

- 20 consecutive start/stop cycles.
- 10 immediate restart cycles.
- 10 application close/reopen cycles.
- 10 recording start/stop cycles where supported.
- Representative 30↔60 FPS transitions.
- Representative physical lens transitions.
- At least 60 seconds sustained genuine cadence.
- One representative 600-second high-load run.

Verify:

- No hangs.
- No stale ownership.
- No leaked descriptors.
- No leaked DMA buffers.
- No orphan encoders.
- No invalid GPU fences.
- No unexpected camera activity.
- No kernel faults.
- Correct sensor and receiver shutdown.
- Correct idle behavior.
- Correct recovery after failed initialization.

Investigate and fix any failures.

Do not conceal problems with arbitrary sleeps, endless retries, permanent streaming or reduced FPS.

## 07 — Software recording baseline

Verify existing software encoder selection, valid decoded output, EOS, drain, shutdown, restart, failure recovery and CPU/thermal behavior. No hardware codec probe.

## 08 — MAXIMUM NATIVE VIDEO RECORDING

Independently qualify:

- 1080p30.
- 1080p60 where the software pipeline qualifies it.
- 4K30 where the software pipeline qualifies it.
- 4K60 only if the existing software pipeline actually qualifies it; otherwise record the measured limit and hide the profile.
- Genuine high-speed recording.
- Qualified software encoding.
- Supported codec profiles and bitrates.
- Microphone audio.
- Correct muxing.
- Atomic recording publication.
- Gallery discovery and playback.

Measure separately:

- Sensor RAW resolution and FPS.
- ISP/GPU output resolution and FPS.
- PipeWire publication resolution and FPS.
- Application-consumed resolution and FPS.
- Encoded resolution and FPS.
- Actual decoded unique frames.

Do not upscale and advertise the result as native resolution.

Do not duplicate frames or manufacture timestamps.

Do not advertise 4K60 unless the complete recording pipeline genuinely achieves it.

Perform representative 60-second and 600-second recording tests where safe.

Verify valid files after normal stop and controlled recovery.

Preserve all Mission 15 publication and microphone permission fixes.

Precise correlated A/V synchronization acceptance remains assigned to M17, but gross audio loss, broken timestamps or newly introduced synchronization defects must be addressed here.

## 09 — MAXIMUM NATIVE STILL PHOTOGRAPHY

Physically qualify full-resolution still capture on all five sensors.

Verify applicable:

- Actual native JPEG dimensions.
- Genuine RAW data.
- DNG validity where supported.
- Correct physical lens identity.
- Correct exposure metadata.
- Correct gain metadata.
- Correct Bayer metadata.
- Orientation metadata.
- Supported burst capture.
- Supported HDR capture.
- Safe flash synchronization.

Test temporary full-resolution still-mode switching and restoration of the previous preview mode.

Perform at least ten representative still-mode transition cycles per applicable sensor.

Verify that preview restoration does not require rebooting or restarting the entire camera stack.

Never represent upscaled images as native full-resolution photographs.

Preserve existing optical calibration infrastructure.

Final daylight optical calibration remains assigned to M12.

## 10 — HARDWARE CONTROL PHYSICAL QUALIFICATION

Physically verify every applicable implemented hardware control.

Cover:

- Autofocus.
- Manual focus.
- Continuous autofocus.
- PDAF.
- OIS.
- EIS.
- Exposure.
- Gain.
- White balance.
- Flash and torch.
- HDR.
- Burst capture.
- Zoom.
- Supported lens correction.
- Factory calibration consumption.

Use appropriate near/far subjects, ordinary scenes and owner-consented physical conditions.

Verify actual hardware effects rather than only successful API responses.

Test control ranges, invalid inputs, mode-dependent constraints and readback.

Verify safe restoration of defaults.

Do not overwrite calibration data, EEPROM contents or secure storage.

Do not activate flash or torch without appropriate owner consent.

Unsupported hardware controls must remain unavailable.

## 11 — GPU AND DMA-BUF MAXIMUM PERFORMANCE

Preserve the verified M21 accelerated architecture.

For representative high-resolution and high-FPS modes, measure:

- RAW sensor cadence.
- GPU/ISP processed cadence.
- PipeWire publication cadence.
- Application-consumed cadence.
- Displayed cadence where measurable.
- Encoded cadence.
- Frame drops.
- Median and p95 latency.
- CPU utilization.
- GPU utilization where measurable.
- Memory usage.
- Buffer copies.
- Temperature.
- Thermal throttling.
- Encoder throughput.

Compare matched CPU and GPU configurations.

Identify the actual limiting stage.

Fix avoidable bottlenecks.

Verify DMA-BUF ownership, synchronization, plane layout and fallback negotiation.

Do not claim universal zero-copy unless every relevant stage supports the claim.

Do not repeat unsafe FIMG2D experiments.

## 12 — Maximum sustainable performance

Qualify the highest safe continuous modes.

Run representative:

- 60-second sustained captures.
- 600-second previews.
- 600-second recordings.
- Repeated mode transitions.
- Repeated lens transitions.
- Thermal steady-state tests where safe.

Monitor CPU, GPU, memory, CMA, DMA, receiver errors, temperature and throttling.

Stop unsafe tests immediately.

Never disable thermal protection.

Distinguish peak throughput from sustainable performance.

Document genuine low-light exposure versus FPS tradeoffs.

If a mode cannot sustain its nominal rate, investigate and fix avoidable bottlenecks.

Do not silently reduce the advertised FPS.

## 13 — Application-level integration

Physically verify applicable capability negotiation through:

- V4L2.
- PipeWire.
- XDG Camera Portal.
- Nuxel Camera GTK.
- Nuxel Camera Web/PWA.
- GNOME Snapshot or another qualified independent Linux camera application.
- libcamera where applicable.
- Gallery.

Verify:

- Correct physical lens.
- Correct negotiated mode.
- Correct reported resolution and FPS.
- Real moving preview.
- Full-resolution still capture.
- Recording and microphone audio.
- Valid saved files.
- Gallery discovery.
- Permission enforcement.
- Denial and revocation.
- Global camera and microphone privacy.
- Correct idle shutdown.
- Crash recovery.
- CPU fallback.

Coordinate complete Camera Freedom profiles, preferences and mirroring UX with M24.

Do not duplicate M24 implementation.

Do not expose unsupported combinations or silently substitute another mode.

Document genuine third-party application limitations.

## 14 — Regression extermination

Retest all five previously qualified camera modes.

Specifically investigate and resolve applicable remaining defects involving:

- Rear ultrawide post-boot 60 FPS starvation.
- Front auxiliary post-boot capture failure.
- Rear telephoto initialization stalls.
- Shared clock and mux ownership.
- CSIS media graph lifetime.
- STREAMON/STREAMOFF failures.
- Camera provider restart.
- PipeWire negotiation.
- GPU fallback.
- Recording finalization.
- Stale camera ownership.
- Idle camera activity.

Do not introduce regressions in:

- Networking and SSH.
- GNSS.
- Telephony.
- Bluetooth.
- Audio.
- Microphone.
- Display and compositor.
- Fingerprint.
- System suspend behavior.
- Existing privacy enforcement.

Do not interfere with unrelated active services unnecessarily.

Newly introduced functional regressions must be fixed before acceptance.

## 15 — ZERO MACBOOK GRENADES

ABSOLUTELY FORBIDDEN:

- MacBook beeps.
- Alarms.
- Synthetic audio stimuli.
- Test tones.
- Automatic volume changes.
- MacBook screen flashes.
- Fullscreen stimulus scripts.
- Interrupting the owner's music.
- Unrequested desktop interactions.

Use consented ordinary scenes and existing environmental audio.

No unrestricted I2C scans.

No unknown GPIO toggles.

No speculative hardware probes.

No unsupported clocks or voltages.

No thermal bypasses.

No security bypasses.

No fabricated approval manifests.

No Android HAL, Bionic, libhybris or proprietary Android userspace dependencies.

No fake physical evidence.

## 16 — Failure recovery and anti-premature-completion

Do not stop after the first successful high-resolution frame.

Do not stop after rear-main 60 FPS works.

Do not stop after the first valid encoded video.

Do not stop after a successful kernel flash.

Continue through all independent remaining M22 objectives.

When a blocker occurs:

1. Capture exact evidence.
2. Identify the failing subsystem.
3. Implement an evidence-backed correction.
4. Run a bounded retest.
5. Verify regressions.
6. Continue independent tasks.

After three distinct evidence-backed unsuccessful approaches to the same blocker, record actionable escalation.

Do not endlessly repeat unchanged failing experiments.

If an owner action is genuinely required, request that exact action while continuing independent safe work.

Do not declare unsupported hardware merely because the current implementation fails.

## 17 — Mission boundaries

Complete M22 functional objectives.

The following remain assigned to later missions:

- M23: front auxiliary ultrawide selfie repurposing and optical acceptance.
- M24: complete Camera Freedom profiles, mode-selection UX and independent mirroring preferences.
- M12: final optical daylight calibration.
- M14–16: remaining application-specific finishers.
- M17: complete physical media matrix and precise A/V synchronization.
- M18: final production persistence qualification.
- M19: exhaustive endurance and system regressions.
- M20: final release packaging and documentation.

These boundaries do NOT permit deferral of unresolved M22 functional defects, unsafe behavior or newly introduced regressions.

Explicitly document every authorized deferred qualification.

## 18 — Production integration and deliverables

Every essential fix must exist in tracked production source and package infrastructure.

No temporary-only implementation.

Update:

- `docs/camera/mission22-maximum-capabilities-acceptance.md`
- `docs/camera/mission22-capability-matrix.json`
- `docs/camera/mission22-sensor-mode-timing.md`
- `docs/camera/mission22-kernel-candidate-manifest.md`
- `docs/camera/mission22-performance-benchmarks.md`
- `docs/camera/mission22-hardware-controls.md`
- `docs/camera/mission22b-physical-acceptance.md`
- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`

Record exact source and deployed artifact parity.

Preserve private optical evidence outside Git.

Provide SCP commands for retrieving representative maximum-resolution photographs and videos.

Classify every capability:

- PHYSICALLY_VERIFIED.
- IMPLEMENTED_OFFLINE.
- BLOCKED.
- PROVEN_UNSUPPORTED.
- AUTHORIZED_DEFERRED_QUALIFICATION.

Never inflate acceptance counts.

## 19 — Commit, push and integration

Commit meaningful fixes incrementally.

Push normally to `cs/pwn-cam-m22`.

Coordinate reconciliation into `cs/pwn-cam-final` without overwriting concurrent work.

Update PR #126 with verified implementation and qualification evidence.

Do not force-push.

Do not merge PR #126.

Verify source-to-device artifact parity.

Restore the handset to a healthy idle state.

Release camera and microphone ownership.

Preserve SSH connectivity.

## 20 — FINAL M22 BAM REPORT

Report:

- Overall Mission 22 completion percentage.
- Physical qualification percentage.
- Progress gained since M22A.
- Per-sensor maximum native RAW resolution and FPS.
- Per-sensor maximum processed resolution and FPS.
- Per-sensor maximum preview resolution and FPS.
- Per-sensor maximum recording resolution and FPS.
- Genuine rear-main 60 FPS status.
- 1080p60 recording status.
- 4K30 recording status.
- 4K60 recording status.
- Genuine high-speed recording status.
- Full-resolution photography status.
- Autofocus and PDAF status.
- OIS/EIS status.
- Flash/torch status.
- HDR status.
- GPU and DMA-BUF status.
- 60 FPS lifecycle acceptance.
- Before/after performance benchmarks.
- Passed, failed and skipped tests.
- Proven unsupported capabilities.
- Remaining functional blockers.
- Authorized deferred qualification.
- Exact commit SHA.
- Exact deployed artifact hashes.
- Intentional reboot count.
- Unexpected reboot count.
- TWRP flash count.
- Genuine new BAM count.
- BAM-O-METER.
- `MISSION_23_READY=YES/NO`
- `HANDSET_RELEASED=YES/NO`

Permitted final statuses:

`MISSION_22_PASS`

Use only when every required M22 acceptance gate has been satisfied with genuine physical evidence.

`MISSION_22_IMPLEMENTATION_COMPLETE_PENDING_FINAL_QUALIFICATION`

Use only when functional objectives have been demonstrated and remaining qualification is explicitly assigned to later missions.

`MISSION_22_BLOCKED`

Use when required functionality, safety, integration or lifecycle objectives remain unresolved.

Emit:

`CAMERA_MAXIMUM_CAPABILITIES_QUALIFIED`

ONLY on evidenced MISSION_22_PASS.

Do not declare 100% solely because all available code has compiled.

Do not automatically begin M23.

STOP at the M22 mission boundary.

---

BEGIN EXECUTION IMMEDIATELY AFTER EXCLUSIVE HANDSET HANDOVER.

FIVE PHYSICAL EYES.
MAXIMUM NATIVE RESOLUTION.
MAXIMUM GENUINE FPS.
MAXIMUM SUSTAINABLE PERFORMANCE.
MAXIMUM SAFE HARDWARE CAPABILITIES.

NO FAKE FPS.
NO FAKE HARDWARE ENCODING.
NO SPECULATIVE FLASHES.
ZERO MACBOOK GRENADES.

ONYX — FINISH THE MAXIMUM OVERDRIVE.

CAMAGEDDON BAMAGEDDON.

## Controlling PRE24B handover — 2026-12-26
PRE24B BLOCKED / NOT CERTIFIED. Bundled camageddon-modes.md is evidence, not blanket implementation authorization. Sections 19–35 and subsequent corrections supersede earlier conflicting cells. Preserve existing working modes. New mode work must have exact source/board evidence and explicit per-mode authorization; no setB deployment, DRAM factory or special SSM promotion without separate evidence and approval. Independent work continues; unresolved authorization gates block only affected work. No physical PASS inferred. Read pre24c-sherlonq-triangular-laserfocus.md and the latest certified supplement before new-mode deployment.
Consolidate boot changes only if required; explicit owner approval and rollback.
