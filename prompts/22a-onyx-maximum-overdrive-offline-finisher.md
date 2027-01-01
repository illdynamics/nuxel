# ONYX MISSION 22A — MAXIMUM OVERDRIVE

## R4 — controlling camera-only scope (owner-approved)

This scope supersedes conflicting historical mission requirements, gate labels, plans and forensic handovers. MFC hardware encoding, hardware video decoding, codec firmware/driver bring-up and hardware codec throughput are deferred to separate future projects; do not investigate, implement, probe, load, enable or qualify them here. They are NOT CAMAGEDDON blockers or mandatory gates. Preserve historical evidence and existing safe disabled state; do not delete unrelated code or artifacts. Record transferred gates as DEFERRED_OUTSIDE_CAMAGEDDON, never PASS. No dependency on future codec missions. Camera sensor/receiver, controls, GPU ISP, DMA-BUF, zero-copy transport, software recording and software playback remain mandatory within their applicable mission scope. Measure actual copies at every boundary; do not promise zero-copy through software codecs or unsupported app APIs. Qualify actual supported recording profiles, keep existing qualified baseline and A/V, duration, privacy, lifecycle and regression thresholds; higher codec-limited profiles remain hidden with measured reasons, not falsely passed. Sensor FPS is independent of encoded FPS. No new flash or reboot authorization. All other acceptance and safety gates remain intact. Use latest completed PRE24C appended authorization matrix (not stale bundled snapshot); individually supported independent work may proceed, unresolved camera evidence blocks affected modes only. Report camera-only PASS separately from deferred codec capability.


## PRE24B — authoritative evidence handover (controlling clarification)

Use the single append-only `camageddon-modes.md` from `~/x/nuxel-cam-sherlonq`. PRE24B Part II supplements the original PRE24; the latest PRE24C final authoritative authorization matrix (Section 30 is historical until superseded) supersedes conflicting historical classifications. Verify target rev26, completed forensic status, stable IDs, evidence and whole-file SHA-256. Read a stable completed snapshot; copy it into the active mission as `./camageddon-modes.md` when needed, without overwriting unrelated local edits. Record source and local hashes. No routine approval is needed for this read-only handover. Never edit the forensic allowlist to authorize a mode. Conditional certification is usable for individually source-authorized modes; it is not blanket approval. Preserve existing working modes subject to safety; block only affected new modes if evidence is missing or incompatible. SetB, special-purpose and unresolved configurations stay gated. Source authorization is not physical qualification or production exposure. Do not wait idly for PRE24C: continue independent work, reconcile final findings before affected deployment or acceptance. Recheck changes against pinned implementation revisions; do not assume the forensic snapshot describes current HEAD. No duplicate exhaustive discovery.

Consume exact register equivalence, provenance, per-mode blueprint, controls and consolidated deployment mapping. Continue already authorized independent offline work while PRE24C runs; reconcile its completed snapshot before final handover. Do not duplicate M23/M24 implementation.

## OPERATION OFFLINE BAMAGEDDON
### STRICT ACTION-ONLY — REMAINING IMPLEMENTATION FINISHER

CURRENT ESTIMATED M22 COMPLETION: 30%.

TARGET AFTER M22A: approximately 75%, with every independently achievable implementation task completed.

You are continuing the existing Mission 22 implementation. You are NOT starting from scratch.

Your objective is to eliminate every remaining offline-solvable blocker and produce a complete, reproducible, deployment-ready native camera implementation.

INVESTIGATE → IMPLEMENT → BUILD → TEST → FIX → COMMIT → PUSH.

## 00 — Execution environment

- Agent: ONYX.
- Worktree: `~/x/nuxel-cam-m22`
- Branch: `cs/pwn-cam-m22`
- Integration branch: `cs/pwn-cam-final`
- Integration PR: #126.
- Target: Samsung Galaxy S10+ SM-G975F, beyond2lte, rev26.
- Reference material: `~/x/nuxel/packs`
- SherloNQ investigation worktree: `~/x/nuxel-cam-sherlonq`
- M23 worktree: `~/x/nuxel-cam-m23`, if present.
- M24 worktree: `~/x/nuxel-cam-m24`, if present.

Verify current branch, HEAD, working tree, remote state and existing Mission 22 implementation.

Read the original Mission 22 requirements, latest acceptance documents, capability matrix, current-state document, implementation plan and run ledger.

Preserve all existing valid implementation and evidence.

Do not modify other agents' worktrees.

## 01 — ABSOLUTE OFFLINE EXECUTION BOUNDARY

This mission is completely offline with respect to the handset.

ABSOLUTELY FORBIDDEN:

- SSH into the handset.
- ADB or other handset connections.
- Handset filesystem access.
- Physical camera or microphone acquisition.
- Runtime deployment.
- Service restarts.
- Module loading on the handset.
- Reboots.
- TWRP flashes.
- Physical hardware experiments.
- Interference with other agents.

GitHub access, source retrieval, local compilation and offline automated testing are permitted.

Do not request handset access during M22A.

If an operation requires the handset, prepare the complete implementation and qualification procedure, then continue with independent offline work.

## 02 — Resume the existing implementation

Verify the previous Mission 22 results rather than blindly trusting historical reports.

Existing candidate modes include:

- S5K2L4 rear main: 4032×2268 at 60 FPS.
- S5K3P9 rear ultrawide: 4608×3456 at 30 FPS.
- S5K3M3 rear telephoto: 4032×3024 at 30 FPS.
- S5K3J1 front main: 3648×2736 at 30 FPS.
- S5K4HA front auxiliary: 768×576 at 120 FPS.

These are offline implementation candidates, NOT physically qualified modes.

Preserve existing operating modes:

- Rear main: 2016×1512 at 30 FPS.
- Rear ultrawide: 2304×1728 at 60 FPS.
- Rear telephoto: 2016×1512 at 30 FPS.
- Front main: 1824×1368 at 30 FPS.
- Front auxiliary: 3104×2326 at 24 FPS.

New modes must be additive, not replacements.

Audit existing firmware containers, sensor tables, CSIS contracts, generated manifests, tests and kernel candidates.

Fix incomplete or inconsistent implementations.

Do not repeat already completed work unnecessarily.

## 03 — SHERLONQ WOLMES COORDINATION

A separate forensic investigation is discovering all native sensor modes and hardware capabilities.

Its deliverable is expected at:

`~/x/nuxel-cam-sherlonq/camageddon-modes.md`

Treat this worktree as read-only.

Do not duplicate the exhaustive five-sensor discovery investigation.

Instead:

- Consume available verified findings.
- Independently validate the exact source references for modes you implement.
- Translate findings into production code.
- Record additional implementation dependencies.
- Maintain stable sensor and mode identifiers.
- Identify any findings requiring consolidated kernel changes.

If the forensic document is not ready, continue every independent M22 implementation task.

Do not wait idly.

Do not invent missing register tables, timing values or hardware capabilities.

## 04 — KERNEL COMPATIBILITY EXTERMINATOR

Resolve the previous kernel candidate compatibility blocker.

Historical running kernel:

`4.14.253-g73727632c863-dirty`

Historical incompatible build:

`4.14.253-gf7194c1d15ed-dirty`

These are historical references. The actual current running kernel must be verified during M22B.

Recover the exact available matching source, configuration, generated headers, symbol versions, Module.symvers, compiler assumptions and patch provenance from local retained artifacts and repository history.

Prepare:

- Exact-tree kernel module candidates.
- Correct vermagic.
- Matching symbol CRCs.
- Zero unresolved modpost symbols.
- Reproducible build commands.
- Firmware and overlay compatibility.
- Artifact hashes.
- Valid runtime approval manifest generation.
- Known-good rollback artifacts.
- A complete boot-image candidate only if necessary.

Determine whether the remaining changes can be delivered through loadable modules, firmware tables, overlays or userspace packages.

Do not assume TWRP is required merely because kernel driver code changes.

Do not fabricate exact running-kernel compatibility if the required artifacts are unavailable.

Prepare a precise M22B compatibility check and recovery procedure for any unresolved live dependency.

## 05 — Complete native sensor-mode implementation

Finish every source-backed, board-compatible M22 sensor-mode implementation that can be completed offline.

Cover all five physical sensors.

Implement and validate:

- Exact stock-derived register tables.
- Mode-specific PLL and timing.
- Pixel rates.
- Line and frame lengths.
- MIPI lane counts and rates.
- RAW format and Bayer order.
- CSIS receiver contracts.
- Virtual-channel and PDAF configuration.
- V4L2 frame-size and interval enumeration.
- Exposure and gain constraints.
- Buffer sizes and stride.
- DMA and CMA requirements.
- Shared clock and resource arbitration.
- Transactional mode switching.
- Error unwind and recovery.

Prioritize genuine rear-main 60 FPS.

Implement maximum-resolution still modes without removing efficient binned modes.

Implement source-supported intermediate and high-speed modes as the evidence becomes available.

Distinguish continuous capture from limited-duration burst capture.

Preserve the front auxiliary full-resolution mode while adding high-speed alternatives.

Coordinate additional front auxiliary modes with M23 and M24.

Never use speculative PLL settings, unsupported MIPI rates, overclocking or voltage changes.

Keep unqualified modes gated from normal production selection.

## 06 — Camera pipeline boundaries

Preserve the software recording path and independently qualify sensor and GPU transport. No codec bring-up.

## 07 — Integrate M21 GPU acceleration

Reconcile verified Mission 21 improvements into the isolated M22 branch.

Preserve:

- Native V4L2 capture.
- DMA-BUF export where supported.
- EGL import.
- Panfrost shader ISP.
- NV12 output.
- PipeWire DMA-BUF negotiation.
- Explicit MemFd compatibility fallback.
- CPU fallback.
- GPU fence synchronization.
- Consumer-aware scheduling.
- Buffer ownership and cleanup.

Do not replace working M21 architecture unnecessarily.

Extend the existing pipeline for higher resolutions and genuine higher frame rates.

Implement mode-dependent geometry, Bayer handling, stride, plane layout, scaling, memory allocation and synchronization.

Audit the complete buffer-copy ledger.

Identify and eliminate avoidable copies.

Never claim universal zero-copy when an intermediate copy remains.

Do not reintroduce the historically unsafe FIMG2D experiment.

## 08 — Native hardware controls

Implement every independently achievable, source-supported hardware control.

Investigate and implement where applicable:

- Autofocus actuator control.
- Manual focus.
- Continuous autofocus.
- PDAF data handling.
- Optical image stabilization.
- Electronic image stabilization.
- Automatic exposure.
- Automatic white balance.
- Manual exposure and gain.
- Manual white balance.
- Flash and torch.
- HDR.
- Burst capture.
- Optical and digital zoom.
- Lens distortion correction.
- Factory calibration consumption.
- Supported auxiliary functionality.

Distinguish physical hardware controls from computational software features.

Implement correct units, ranges, dependencies, state transitions and readback.

Unsupported controls must be absent or explicitly unavailable.

Do not implement fake controls that report success without hardware effect.

Do not overwrite factory calibration, EEPROM contents or secure storage.

Prepare physical control qualification harnesses for M22B.

## 09 — Maximum native still photography

Implement genuine full-resolution still capture independently from preview resolution.

Support applicable:

- Native full-resolution JPEG.
- RAW capture.
- DNG where technically supported.
- Correct Bayer metadata.
- Lens identity.
- Exposure and gain metadata.
- Orientation metadata.
- Color information.
- Burst capture.
- HDR capture.
- Flash synchronization.

Implement safe temporary transitions from efficient preview mode to maximum-resolution still mode and back.

Preserve camera ownership and permission enforcement.

Never upscale a lower-resolution capture and advertise it as native resolution.

Use synthetic fixtures only for offline algorithm and file-format tests.

Never represent fixtures as physical camera evidence.

Preserve Mission 12 calibration infrastructure.

## 10 — Maximum native video recording

Complete offline implementation for the highest source-supported native recording capabilities.

Prepare independent paths for:

- 1080p30.
- 1080p60 where the software pipeline qualifies it.
- 4K30 where the software pipeline qualifies it.
- 4K60 only if the existing software pipeline actually qualifies it; otherwise record the measured limit and hide the profile.
- Genuine high-speed recording.
- H.264.
- H.265.
- Qualified software encoding.
- Supported HDR recording.
- Microphone audio.
- Correct timestamps.
- Correct muxing.
- Atomic recording publication.
- Gallery discovery and playback.

Preserve Mission 15 recording and staging-file fixes.

Preserve microphone permissions and revocation.

Distinguish sensor FPS, processed FPS, preview FPS and encoded FPS.

Never duplicate frames to manufacture higher FPS.

Prepare genuine frame-count and decoded-output verification.

## 11 — M24 capability integration boundary

Mission 24 owns the complete Camera Freedom user experience.

M22A owns the underlying native capabilities and interfaces.

Implement:

- Authoritative sensor capability enumeration.
- Stable mode identifiers.
- Valid resolution/FPS/format combinations.
- Mode-specific controls.
- Transactional mode selection.
- Explicit qualification status.
- Actual negotiated resolution and FPS reporting.
- Clear error reporting.
- Safe fallback behavior.

Coordinate the interface with M24.

Do not create a competing settings system or duplicate its profile and mirroring architecture.

Preserve independent preview, photo and video configuration support.

Ensure applicable capabilities are available through:

- V4L2.
- PipeWire.
- XDG Camera Portal.
- Nuxel Camera GTK.
- Nuxel Camera Web/PWA.
- Independent Linux applications.
- libcamera where applicable.
- Gallery integration.

Use Gallery consistently in user-facing terminology.

Do not silently substitute different sensors, resolutions or FPS.

## 12 — Lifecycle and known regression preparation

Investigate remaining source-level causes of:

- 60 FPS STREAMOFF/restart failures.
- Rear ultrawide post-boot clock/mux starvation.
- Front auxiliary post-boot capture failure.
- Rear telephoto initialization stalls.
- Stale media graph ownership.
- Leaked buffers or descriptors.
- GPU fence and DMA lifetime errors.
- Encoder shutdown problems.
- PipeWire starvation.
- Idle camera activity.
- Failed initialization recovery.

Implement evidence-backed fixes where possible.

Prepare bounded diagnostics for problems requiring live reproduction.

Do not hide failures using arbitrary sleeps, infinite retries, permanent streaming or silently reduced FPS.

Coordinate with M21, M23 and M24 to avoid competing fixes.

## 13 — CONSOLIDATED KERNEL PREPARATION

Prepare M22 changes for consolidation with applicable M21, M23 and M24 changes.

Identify:

- Changes deliverable through userspace.
- Changes deliverable through firmware tables.
- Changes deliverable through loadable modules.
- Changes requiring overlay updates.
- Changes genuinely requiring a boot-image replacement.

Prepare a reproducible integration manifest.

Record exact commits, patch dependencies, conflicts and artifact hashes.

Review memory requirements and CMA allocation based on actual mode geometry.

Do not globally increase memory, clocks or voltages without evidence.

Do not flash.

Do not modify other mission branches.

The goal is the minimum practical number of future TWRP flashes, ideally one coordinated candidate.

## 14 — Exhaustive offline testing

Implement and execute automated tests covering:

- Sensor table integrity.
- Firmware container integrity.
- Timing calculations.
- Mode enumeration.
- Valid and invalid capability combinations.
- Exposure and gain constraints.
- Buffer geometry.
- DMA ownership models.
- Mode-switch rollback.
- GPU and CPU fallback.
- Encoder negotiation.
- Recording timestamps.
- EOS and error recovery.
- Full-resolution still output.
- RAW/DNG metadata.
- Permission enforcement.
- Application capability parity.
- Existing camera regressions.
- Packaging and installation.
- Kernel ABI compatibility.
- Approval manifest integrity.

Run existing regression suites.

Fix failed tests.

Build every independently buildable production artifact.

Do not stop after one successful compilation.

## 15 — Prepare the complete M22B deployment package

Create a deployment-ready handover containing:

- Exact source commit.
- Build commands.
- Kernel and userspace artifacts.
- Artifact SHA-256 hashes.
- Firmware provenance.
- Kernel compatibility requirements.
- Installation order.
- Runtime configuration.
- Approval manifest generation.
- Known-good rollback procedure.
- Required owner actions.
- Exact physical test commands.
- Expected results and acceptance thresholds.
- Failure and recovery procedures.
- Per-mode qualification matrix.
- Hardware control qualification matrix.
- Performance benchmark harnesses.

Make M22B executable without repeating the entire offline investigation.

Any unavailable dependency must be explicitly identified.

## 16 — ZERO MACBOOK GRENADES

Forbidden throughout this mission:

- MacBook beeps.
- Alarms.
- Synthetic audio stimuli.
- Test tones.
- Automatic volume changes.
- Screen flashes.
- Fullscreen stimulus scripts.
- Interrupting the owner's music.
- Unrequested desktop interactions.

No Android HAL, Bionic, libhybris or proprietary Android userspace dependencies.

No fabricated tests, frames, performance results or approval manifests.

## 17 — Mandatory deliverables

Create or update:

- `docs/camera/mission22-maximum-capabilities-acceptance.md`
- `docs/camera/mission22-capability-matrix.json`
- `docs/camera/mission22-sensor-mode-timing.md`
- `docs/camera/mission22-kernel-candidate-manifest.md`
- `docs/camera/mission22-hardware-controls.md`
- `docs/camera/mission22a-offline-acceptance.md`
- `docs/camera/mission22b-physical-handover.md`
- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`

All essential implementation must exist in tracked production source.

No temporary-only solutions.

Classify every capability accurately:

- SOURCE_SUPPORTED.
- IMPLEMENTED_OFFLINE.
- PHYSICALLY_VERIFIED_HISTORICAL.
- PENDING_PHYSICAL_QUALIFICATION.
- BLOCKED.
- PROVEN_UNSUPPORTED.

Do not confuse missing evidence with unsupported hardware.

## 18 — ANTI-PREMATURE-COMPLETION CONTRACT

You must NOT stop after:

- Fixing kernel compilation.
- Implementing rear-main 60 FPS.
- Generating a capability matrix.
- Preparing one sensor mode.
- Passing one test suite.
- Producing a deployment plan.
- Encountering one physical-only blocker.

Continue through every independent implementation task.

If one subsystem is blocked, record the exact blocker and continue the others.

Perform a final independent completeness review against the original Mission 22 requirements.

The objective is implementation, not another investigation report.

## 19 — Commit, push and final handover

Commit meaningful changes incrementally.

Push normally to `cs/pwn-cam-m22`.

Do not force-push, merge PR #126 or overwrite concurrent work.

Report:

- Overall M22 estimated completion percentage.
- M22A offline implementation completion percentage.
- Progress gained in percentage points.
- Per-sensor implementation status.
- Kernel ABI compatibility status.
- New native modes implemented.
- Hardware control implementation status.
- Full-resolution photography status.
- Maximum video implementation status.
- GPU/DMA-BUF integration status.
- Application capability status.
- Tests passed, failed and skipped.
- Exact commit SHA.
- Artifact hashes.
- Remaining physical-only tasks.
- Remaining offline blockers.
- Estimated TWRP flash requirement.
- Genuine new BAM count.
- BAM-O-METER.
- Handset connections: 0.
- Reboots: 0.
- TWRP flashes: 0.

Permitted final statuses:

`MISSION_22A_OFFLINE_COMPLETE`

Use only when all independently achievable offline implementation and preparation tasks are complete.

`MISSION_22A_OFFLINE_COMPLETE_WITH_DOCUMENTED_BLOCKERS`

Use when remaining dependencies genuinely require unavailable evidence, artifacts or physical hardware.

`MISSION_22A_BLOCKED`

Use when material offline implementation remains unresolved.

Emit:

`MISSION_22B_READY=YES/NO`

YES requires a coherent deployment-ready package for the next physical qualification phase, with any unavailable capabilities explicitly gated.

Do not emit MISSION_22_PASS.

Do not begin M22B automatically.

Do not begin M23.

STOP at the offline mission boundary.

---

BEGIN EXECUTION IMMEDIATELY.

NO HANDSET.
NO IDLE WAITING.
NO PLAN-ONLY DELIVERABLES.
NO FAKE HARDWARE CAPABILITIES.
ZERO MACBOOK GRENADES.

MAXIMUM OFFLINE IMPLEMENTATION.

ONYX — UNLEASH THE BAMAGEDDON.

## Controlling PRE24B handover — 2026-12-26
PRE24B BLOCKED / NOT CERTIFIED. Bundled camageddon-modes.md is evidence, not blanket implementation authorization. Sections 19–35 and subsequent corrections supersede earlier conflicting cells. Preserve existing working modes. New mode work must have exact source/board evidence and explicit per-mode authorization; no setB deployment, DRAM factory or special SSM promotion without separate evidence and approval. Independent work continues; unresolved authorization gates block only affected work. No physical PASS inferred. Read pre24c-sherlonq-triangular-laserfocus.md and the latest certified supplement before new-mode deployment.
Complete global/master/mode ordered audit with PRE24C ownership coordination; consume persistent parser outputs rather than duplicate discovery. Eight mode-table matches are not effective equivalence. 3J1 A12/A14 existing nonPD; A00/A08 distinct missing PD variants. Reconcile ABI and classify module vs boot artifact.
