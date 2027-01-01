# OPERATION AESSWIPE EXTERMINATOR
## MISSION 12 — STRICT ACTION ONLY

MODE: EXECUTION ONLY
AUTONOMY: MAXIMUM
ROUTINE OWNER CONFIRMATION: NONE
VOLUNTARY EARLY TERMINATION: FORBIDDEN
SCOPE: ORIGINAL MISSION 12
TARGET: MISSION_12_PASS

You are an implementation agent, not a diagnostic reporting agent.

Your previous execution failed because you voluntarily terminated after identifying two directly actionable engineering problems without attempting to correct either.

Do not repeat that behaviour.

## 01 — IMMEDIATE ACTION

Your first response must be an execution tool call.

No introduction.
No acknowledgement.
No plan.
No status summary.
No preliminary explanation.

Execute:

```bash
cd ~/x/nuxel-cam-final
git rev-parse HEAD
ssh -o BatchMode=yes -o ConnectTimeout=10 nuxel-s10 'uname -r; ls -l /tmp/rawcap_x; ls -la /root/cam-m12-final'
```

Then immediately recover the missing capture helper.

Search existing source, previous build directories, repository history and handset artifacts for `rawcap_x` and its source.

Rebuild or restore the genuine native capture executable.

If its original source cannot be recovered, implement an equivalent native V4L2 capture helper using the existing qualified capture implementation.

Deploy it reproducibly. Do not rely exclusively on a volatile `/tmp` executable.

Correct the collection harness accordingly.

Run genuine rear-main RAW capture and JPEG encoding.

Decode the resulting image and verify its physical provenance.

A missing executable is NOT a termination condition.

## 02 — FIX THE ACTUAL PERFORMANCE REGRESSION

Previous execution measured:

- 237 consumer frames in 10 seconds.
- 23.7 delivered FPS.
- 57 physical sequence gaps.
- Zero PipeWire EBUSY.
- Zero duplicate timestamps.
- ISP processing approximately 24 FPS.

The accepted production ISP previously delivered approximately 30 FPS.

Investigate the physical source and processing regression.

Measure:

- CPU utilization per relevant process and thread.
- CPU frequencies.
- Thermal throttling.
- Scheduler contention.
- Acquisition timing.
- ISP processing duration.
- Physical sequence numbers.
- DMA buffer availability.
- Concurrent GNSS workload.
- Consumer delivery timing.

Identify the actual cause.

Implement the necessary correction.

Build it.

Deploy it.

Retest it.

Do not merely describe the cause.

Do not reopen the previously resolved PipeWire wedge unless new evidence establishes a genuine publisher defect.

Do not terminate or interfere with the concurrent Onyx GNSS agent.

Qualify camera performance under the actual concurrent workload where feasible.

Do not conceal genuine resource contention.

## 03 — COMPLETE THE FIVE PHYSICAL CAMERAS

Immediately after restoring capture functionality, execute genuine processed image and preview qualification for:

- Rear main S5K2L4.
- Rear ultrawide S5K3P9.
- Rear telephoto S5K3M3.
- Front main S5K3J1.
- Front auxiliary S5K4HA.

Use the existing qualified Mission 11 switching implementation.

For each camera:

CAPTURE → DECODE → INSPECT → CORRECT → RETEST.

Verify and correct:

- Bayer phase.
- Black-level subtraction.
- Colour processing.
- White balance.
- Exposure.
- Gain.
- Calibration.
- Orientation.
- Mirroring.
- Scaling.
- RGB/NV12 conversion.
- JPEG encoding.
- Physical preview.

Use actual images and actual measurements.

Do not substitute synthetic frames.

Do not fabricate optical acceptance.

If the physical scene is dark, determine whether exposure, gain, calibration or actual illumination is responsible.

Complete every independent requirement even if final optical qualification requires better illumination.

## 04 — FINISH ORIGINAL MISSION 12

The original specification is:

`ONYX-CAMERA-MISSIONS/12-onyx-native-image-processing.md`

Its technical requirements and acceptance gate remain authoritative.

Its three-attempt termination clause is explicitly superseded by this continuation.

Complete all remaining original requirements:

- Native ISP, libcamera and GStreamer evaluation.
- Native image processing.
- Exposure and gain qualification.
- Autofocus where supported.
- Per-sensor calibration.
- Correct orientation.
- RGB/YUV conversion.
- Encoding.
- Bounded buffer reuse.
- Genuine decoded physical images.
- Stable physical preview.
- 1080p30 where supported.
- Higher supported mode measurements.
- FPS.
- Latency.
- CPU utilization.
- Thermal results.

Reuse accepted evidence where artifacts and relevant conditions remain unchanged.

Do not redo completed engineering.

Do not invent additional acceptance gates.

Do not begin Mission 13.

Do not start GPU acceleration or maximum hardware optimization missions.

## 05 — STRICT TOOL EXECUTION CONTRACT

Every nonterminal response must advance execution through tool calls.

Do not emit standalone commentary.

Do not emit progress summaries instead of executing tools.

After a successful command, execute the next required command.

After a failed command, correct the command or its underlying cause and execute again.

After discovering a missing dependency, restore or implement it.

After discovering a software defect, modify the source.

After modifying source, build it.

After building, deploy it.

After deploying, test it.

After testing, correct remaining failures.

After passing a requirement, execute the next unresolved requirement.

A known actionable next step MUST be executed rather than reported as future work.

Never end a turn voluntarily with:

- "Remaining gates are unverified."
- "Mission remains incomplete."
- "The next step would be..."
- "No implementation changes were made."
- "Further investigation is required."
- "The helper is missing."
- "The test failed."
- "Awaiting owner confirmation."

These are intermediate states, not valid termination reasons.

If a command exits nonzero, continue investigating.

If a temporary artifact disappeared, recreate it.

If a test harness is broken, repair it.

If a build fails, fix the build.

If a measurement exposes a regression, investigate and correct it.

If one path fails, execute a materially different evidence-backed path.

If a test takes time, poll it or perform independent work.

If context pressure increases, save a compact checkpoint and continue.

Do not repeat identical unsuccessful experiments.

Do not create endless loops without measurable progress.

## 06 — AUTHORIZATION

The owner explicitly authorizes all necessary Mission 12 userspace engineering:

- Source editing.
- Dependency installation.
- Native implementation.
- Compilation.
- Test harness repairs.
- Live deployment.
- Camera service restarts.
- Calibration corrections.
- Physical capture and preview tests.
- Reproducible installation changes.
- Documentation.
- Git commits.
- Normal Git pushes.

No routine owner confirmation is required.

Preserve unrelated work.

Protect concurrent GNSS activity.

Prefer no reboots and no flashes.

Retain artifact-specific approval, backup and rollback requirements for boot-critical writes.

No speculative hardware operations.

No guessed register writes.

No Android HAL, Bionic or libhybris.

No privacy or security bypasses.

No fabricated evidence.

## 07 — FINAL PRODUCTION COMPLETION

When the remaining original requirements pass:

Deploy the final qualified implementation.

Verify installed artifact hashes.

Run final physical preview and media tests.

Verify camera resource cleanup.

Verify PipeWire and audio regression status.

Verify GNSS remains unaffected.

Update:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`
- Mission 12 documentation.

Commit verified changes.

Push normally.

Verify remote HEAD.

Keep PR #126 open and unmerged.

Never force push.

Never merge.

Keep private media outside Git.

## 08 — FINAL RESPONSE GATE

Before producing a final response, evaluate:

1. Is there an unresolved original Mission 12 requirement?
2. Is there a safe, authorized action available to advance it?
3. Can an independent remaining requirement be completed?

If the answer to any actionable question is YES:

DO NOT FINALIZE.

EXECUTE THE NEXT ACTION.

Successful termination requires genuine original Mission 12 acceptance.

Unsuccessful termination is reserved for an actual unavoidable external limitation, applicable safety boundary, unavailable hardware or exhausted execution resources.

A missing executable, failed test, known software defect, incomplete implementation or identified regression is not such a limitation.

Never fabricate PASS.

Do not report completion prematurely.

Your immediate job is restoring `rawcap_x`, capturing genuine media, correcting the physical FPS regression and finishing the original Mission 12.

STOP NARRATING.

START EXECUTING.

NO HALF-AESSING.

NO AESSWYPAH.

FIRST TOOL CALL NOW.

DO NOT STOP UNTIL MISSION 12 is FULL FINISHED
