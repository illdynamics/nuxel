# OPERATION CMA BAM-A-LAM
## DEEPSEEK V4 PRO THINKING — MISSION 06 FINAL BREAKTHROUGH

### PRIMARY OBJECTIVE

Resolve the remaining Mission 06 CMA/DMA memory allocation and RAW capture stability blockers permanently.

Deliver repeatable, stable, genuine physical rear-main RAW10 capture with correct buffer ownership, meaningful temporal variation, clean resource release and no kernel or system regressions.

Do not stop at another diagnosis or implementation plan. Implement, compile, qualify, deploy and physically test the necessary corrections.

Mission 05 is complete. Do not repeat first-light bring-up.

### ENVIRONMENT

- Repository: github.com/illdynamics/nuxel
- Branch: cs/pwn-cam-final
- Worktree: ~/x/nuxel-cam-final
- PR: #126 — keep open and unmerged.
- Device: Samsung Galaxy S10+ SM-G975F beyond2lte rev26.
- SoC: Exynos 9820.
- RAM: 8 GB.
- Running kernel at last verified checkpoint: 4.14.253-g73727632c863-dirty #13.
- SSH: root@10.11.12.99
- SSH private key: ~/.ssh/wicked_wqn_id_rsa
- Firmware reference: ~/x/nuxel/packs
- Native Linux only. Zero Android userspace dependencies.

Verify current HEAD, device identity, running kernel and live artifact state before modifying anything.

Preserve unrelated dirty work and all verified improvements from previous agents.

### PHASE 0 — RECONCILE THE EXACT CURRENT STATE

Read:

- pwn-cam-final-current-state.md
- pwn-cam-final-implementation-plan.md
- pwn-cam-final-run-ledger.md
- docs/camera/mission05-clock-tree-analysis.md
- ONYX-CAMERA-MISSIONS/06-onyx-raw-capture-stability.md
- Latest Mission 06, 07 and 08 Flash Thinking run logs.

Use the latest available files if names differ.

Important known checkpoints:

- 4c1462e8: Mission 05 physical first-light breakthrough.
- 41a9723c: Mission 06 stability diagnostics and three-slot ownership fix, blocked on CMA.
- b3f5dd0c: Mission 07 prerequisite gate blocked.

Reconcile any newer commits from the interrupted mission loop.

Mission 05 evidence:

- Genuine physical S5K2L4 RAW10 capture.
- Owner visually confirmed recognizable optical content.
- Eight consecutive physical frames.
- 2016x1512 BA10.
- Stride 4032 bytes.
- Payload 6096384 bytes per frame.
- Approximately 30 FPS.
- All five ISPPRE clocks at 400 MHz.
- Successful DQBUF and clean STREAMOFF.
- Zero additional TWRP flashes.

Mission 06 improvements:

- CSIS v12 deployed.
- Hardware DMA slot ownership changed from two slots to three.
- Stronger RAW capture diagnostics.
- Per-frame SHA256.
- Sequence and timestamp validation.
- Bayer and pixel distribution validation.
- CMA preflight.
- 29 host tests passed.
- CSIS fault-injection harness passed.
- Physical stability qualification remains BLOCKED.

Latest known v12 module SHA256:

c1a50173a9861fca23f5f1124a49420aa5bc00a522e46419d4222b0ffc9c3cca

Rollback:

/root/cam-m06-pre/

Preserve the known working v11 first-light baseline and all previous rollback artifacts.

### PHASE 1 — ROOT-CAUSE THE CMA ALLOCATION FAILURE

Observed evidence:

- CmaTotal: 163840 kB
- CmaFree: 0 kB
- cma-reserved used: 11631 / 16384 pages
- maxchunk: 4704 pages
- cma_alloc: alloc failed, req-size: 1489 pages, ret: -12
- dma_alloc_coherent of size 6098944 failed

Pre-fix physical capture:

- sequence=6
- done=2
- dropped=4
- dma_errors=0
- receiver_errors=0
- rx_ends=6

The previous agent stopped Wayland/PWA processes and performed one controlled reboot without resolving the allocation failure.

Do not blindly repeat these experiments.

Determine precisely:

1. Which CMA regions exist and their physical ranges, sizes, allocation bitmaps and device associations.
2. Which CMA region the CSIS/VB2 DMA allocation actually uses.
3. Whether global CmaFree accurately describes availability in that specific region.
4. Why allocation fails despite the reported maxchunk of 4704 pages.
5. Whether alignment, fragmentation, pinned or unmovable pages, migration failures, DMA masks, address restrictions or allocation flags explain the discrepancy.
6. Whether camera, GPU, display, video codec or another subsystem owns the relevant allocations.
7. Whether the third buffer introduces a genuine memory capacity requirement or exposes a pre-existing allocation/lifecycle defect.
8. Whether previous capture attempts leak DMA allocations, mappings or references.
9. Whether the private SysMMU implementation affects allocation constraints or DMA address translation.
10. Whether the native driver is using the correct struct device for DMA allocations and the correct reserved-memory association.

Use safe, bounded diagnostics and exact downstream kernel source.

Distinguish bitmap availability from actual migratable physical memory.

Do not treat aggregate free RAM as equivalent to DMA-capable contiguous memory.

Do not read previously identified hazardous vclk debugfs nodes.

Produce an evidence-backed allocation ownership and failure analysis before selecting the permanent correction.

### PHASE 2 — EXHAUST SAFE SSH-ONLY SOLUTIONS

Prefer a compatible loadable-module or guarded runtime configuration solution.

Investigate and qualify, where applicable:

- Correct DMA device and CMA pool selection.
- Correct reserved-memory association.
- Proper DMA masks and allocation constraints.
- Buffer lifetime and reference ownership.
- Safe release of genuinely unused allocations.
- Correct VB2 allocator integration.
- DMA-BUF import/export compatibility.
- IOMMU-backed contiguous IOVA with noncontiguous physical backing, only if supported by the exact hardware and kernel DMA architecture.
- Scatter-gather allocation only where hardware and SysMMU support are demonstrated.
- Correct buffer queue depth and hardware slot rotation.
- Safe allocation reuse across repeated captures.
- Elimination of unnecessary scratch or duplicate allocations.
- Correct cache coherency and DMA synchronization.

Do not introduce a fake success by silently reducing capture quality, bypassing DMA mapping, disabling required buffers or weakening acceptance criteria.

A two-buffer experiment may be used for bounded diagnosis, but must not be presented as the final solution unless its ownership model, sustained throughput and starvation behavior are genuinely qualified.

Do not use arbitrary physical addresses, unsafe register writes, fabricated DMA mappings or unsupported memory migration hacks.

Do not permanently disable GPU acceleration, display functionality, hardware video decoding or other Nuxel capabilities to free camera memory.

### PHASE 3 — AUDIT FUTURE CAMERA MEMORY REQUIREMENTS

Before selecting any permanent memory architecture, read Missions 07–20 and assess the complete camera stack requirements.

Account for:

- All five physical camera sensors.
- Full-resolution still photography.
- Sustained preview.
- Higher-resolution RAW modes.
- Camera switching.
- Native ISP processing.
- RGB/YUV output buffers.
- PipeWire and DMA-BUF sharing.
- Hardware video encoding.
- Concurrent display/GPU/video allocations.
- Memory pressure and thermal constraints.
- Repeated start/stop and application lifecycle.
- Suspend/resume and reboot persistence.

Calculate realistic buffer sizes, alignment overhead, queue depths and peak simultaneous allocations.

For reference, the current 2016x1512 RAW10 mode uses approximately 5.82 MiB per buffer, or 17.45 MiB for three buffers before allocator overhead.

Do not assume that this is sufficient for full-resolution sensors or the future ISP pipeline.

Aim for a production memory architecture that avoids requiring another kernel flash for each subsequent camera mission.

Do not execute the later missions during this audit.

### PHASE 4 — BOOT-CRITICAL FALLBACK ONLY IF NECESSARY

If evidence demonstrates that a built-in kernel or boot-time CMA configuration change is genuinely necessary, implement and qualify the smallest appropriate correction.

Investigate:

- Kernel CMA configuration.
- Device-tree reserved-memory definitions.
- Kernel command-line CMA configuration.
- Exynos-specific DMA/CMA integration.
- Device-specific versus global CMA pools.
- IOMMU-backed DMA allocation support.
- Compatibility with existing GPU/display/video memory reservations.

Select the memory configuration from measured requirements and source-backed constraints.

Do not arbitrarily choose 256 MB, 512 MB or another reservation without justification.

If a new BOOT image is necessary, aim to make it the final camera-related boot-critical flash for Missions 06–20.

Consolidate only independently justified and qualified kernel requirements. Do not introduce speculative changes.

Before entering recovery:

- Finish the implementation and candidate build.
- Verify exact kernel source/configuration compatibility.
- Verify module ABI and required symbols.
- Validate the candidate BOOT image structure.
- Verify device identity and partition mapping.
- Create and verify complete rollback artifacts.
- Record SHA256 hashes of candidate and rollback images.
- Verify battery, USB and recovery accessibility.
- Document exact changes and expected impact.
- Prepare the recovery and rollback procedure.

Owner authorization is granted for controlled normal reboots and rebooting into TWRP when genuinely necessary.

Boot-critical partition writes still require explicit artifact-specific owner approval.

Do not flash automatically merely because recovery reboot authorization has been granted.

Present the exact qualified artifact, SHA256, target partition, rollback and justification for approval.

Prefer BOOT-only changes. Do not modify DTB/DTBO or unrelated partitions unless independently proven necessary and explicitly authorized.

Zero additional flashes remains the preferred outcome.

### PHASE 5 — QUALIFY THE DMA SLOT OWNERSHIP FIX

Audit the v12 three-slot implementation thoroughly.

Verify:

- Hardware slot count and frame-pointer semantics.
- Correct correspondence between hardware slots and VB2 buffers.
- DMA completion ordering.
- Buffer replacement timing.
- IRQ acknowledgement and masking.
- Starvation behavior.
- Sequence numbering.
- Timestamp semantics.
- Cache coherency.
- STREAMOFF synchronization.
- DMA abort and error recovery.
- Runtime PM ownership.
- SysMMU mapping lifecycle.
- Clock restoration.
- Partial allocation failure unwind.

Preserve the verified 400 MHz ISPPRE clock correction and four-channel CSI routing.

Audit the CAL clock lifecycle for safe ownership and restoration without regressing first light.

Do not repeat the previously hazardous PDAF VC1 experiment.

Add regression tests for every demonstrated defect.

### PHASE 6 — PHYSICAL RAW CAPTURE ACCEPTANCE

After implementing and deploying the qualified correction, execute bounded physical capture tests.

Use the known rear-main S5K2L4 mode as the initial baseline:

- 2016x1512.
- BA10.
- 4032-byte stride.
- 6096384-byte payload.
- Approximately 30 FPS.

Perform progressively:

1. Single physical frame.
2. Eight consecutive frames.
3. Thirty consecutive frames.
4. One hundred twenty consecutive frames.
5. Ten repeated bounded STREAMON/DQBUF/STREAMOFF cycles.
6. Sustained capture of at least 60 seconds, using bounded memory and storage.

Do not retain every full RAW frame unnecessarily. Stream statistics and retain only selected private evidence frames.

For each test record:

- Requested and completed frames.
- Unique frame hashes.
- Sequence gaps.
- Monotonic timestamps.
- Actual frame interval and FPS.
- Payload size and stride.
- Bayer order and bit depth.
- Pixel distribution and saturation.
- DMA and receiver errors.
- Dropped frames.
- CMA and DMA allocation state before and after.
- Runtime PM state.
- Kernel warnings and system health.

Use a controlled non-sensitive optical scene and verify meaningful scene variation. Request owner cover/uncover participation if necessary.

Different checksums alone are insufficient to establish meaningful optical variation.

The owner already confirmed genuine optical content during Mission 05. Do not repeat that entire bring-up.

A dark but genuine RAW frame is acceptable for this mission provided the payload is valid and meaningful optical content is present. Full image processing belongs to Mission 12.

Verify that repeated capture does not cause progressive memory loss, stuck DMA buffers, mapping leaks, clock leaks, watchdogs or kernel panics.

If safe and necessary, perform a controlled normal reboot and repeat representative capture tests to verify that the fix is not dependent on temporary diagnostic state.

### PHASE 7 — SYSTEM REGRESSION CHECK

Verify that the camera correction does not break:

- Display and touchscreen.
- GPU acceleration.
- USB and charging.
- Wi-Fi and SSH.
- Modem connectivity.
- Audio services.
- Existing camera runtime activation.
- Idle runtime PM.
- Previously working system services.

Do not interfere with unrelated feature branches or concurrent hardware investigations.

No Android HAL, Bionic, libhybris, vendor STREAMON replay, synthetic frames or permission bypasses.

### PHASE 8 — FINALIZE AND HAND BACK TO FLASH THINKING

Update:

- pwn-cam-final-current-state.md
- pwn-cam-final-implementation-plan.md
- pwn-cam-final-run-ledger.md

Create a detailed CMA root-cause and permanent resolution document under docs/camera/.

Record:

- Exact root cause.
- Why previous allocations failed.
- Selected memory architecture.
- Source changes.
- Kernel and module ABI.
- Artifact SHA256 hashes.
- Rollback paths.
- Before/after CMA measurements.
- Physical capture results.
- Frame rates.
- Error counters.
- Regression tests.
- Reboot count.
- TWRP flash count.
- Remaining limitations.
- Readiness for Mission 07.

Run relevant host, native, fault-injection and integration tests.

Run git diff --check.

Commit verified changes and push normally to cs/pwn-cam-final.

Keep PR #126 open and unmerged.

Never force push.

Keep private photographs, RAW captures, credentials and rollback images out of Git.

### MANDATORY ACCEPTANCE GATE

Mission 06 may only PASS when:

- Genuine physical RAW capture is repeatable.
- Buffer ownership is correct.
- Sustained capture has no unexplained sequence gaps or dropped frames.
- Payloads and timestamps are valid.
- Meaningful temporal optical variation is verified.
- CMA allocation succeeds reliably.
- No progressive DMA/CMA memory leaks occur.
- STREAMOFF releases resources cleanly.
- No camera-induced watchdog, panic or system regression occurs.
- The correction is reproducible and not dependent on undocumented temporary state.

Only then emit:

CMA_BREAKTHROUGH_VERIFIED

MISSION_06_PASS

READY_FOR_MISSION_07

If a genuine blocker remains after three distinct evidence-backed attempts, document the exact blocker, source locations, commands, measurements and proposed next intervention.

Do not repeat identical unsuccessful experiments.

Do not fabricate PASS markers.

Do not start Mission 07.

Flash Thinking will resume Missions 07–20 from your verified checkpoint.

### FINAL REPORT

Report:

- Mission 06: PASS or BLOCKED.
- Actual physical capture evidence.
- Root cause and permanent correction.
- Sustained FPS.
- Frames captured and dropped.
- CMA before/after.
- Resource cleanup results.
- Reboots and flashes.
- Commit SHA.
- Whether owner intervention remains necessary.
- Subjective BAM-O-METER separately from actual results.

The penguin already has eyes.

Now give it enough memory to see continuously.

OPERATION CMA BAM-A-LAM — BEGIN EXECUTION NOW.
