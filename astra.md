# ASTRA MISSION 05 — OPERATION PENGUIN FIRST LIGHT

## SPECIALIST INTERVENTION — FIRST LIGHT AND STABLE RAW CAPTURE

### Objective

Continue directly from Onyx's extensive Mission 05 investigation, resolve the remaining native Exynos9820 CSI receiver and DMA blockers, obtain the first genuine physical rear-main RAW10 camera frames and establish stable, repeatable native Linux camera capture.

Complete Mission 05 and subsequently Mission 06 before handing the implementation back to Onyx for Missions 07–20.

**PENGUIN_FIRST_LIGHT_VERIFIED is the immediate objective. Stable physical RAW capture is the final acceptance gate of this intervention.**

## 1. Execution environment

- Repository: `illdynamics/nuxel`
- Worktree: `~/x/nuxel-cam-final`
- Branch: `cs/pwn-cam-final`
- Pull request: #126 — keep open and unmerged.
- Target: Samsung Galaxy S10+ SM-G975F, beyond2lte, hardware revision 26.
- SoC: Samsung Exynos9820.
- Firmware reference: `~/x/nuxel/packs`.
- Model: Astra, extra-high reasoning effort.

Use the existing verified SSH connection:

```bash
ssh nuxel-s10
```

Alternatively:

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa \
  -o IdentitiesOnly=yes \
  -o StrictHostKeyChecking=yes \
  root@10.11.12.99
```

Never expose credentials or private keys.

Establish exclusive ownership of camera hardware experiments and live kernel module deployment. Ensure the previous Onyx process is no longer modifying the phone or worktree.

## 2. Execution contract

This mission is a targeted specialist intervention, not a restart of the entire camera implementation.

Onyx successfully completed Missions 01–04 and subsequently spent nearly seven hours investigating Mission 05, producing seven revisions of the native Exynos9820 CSIS driver.

Preserve all existing Onyx work, including uncommitted changes, experimental driver revisions, diagnostic evidence, build artifacts and local documentation.

Do not reset, clean or overwrite the worktree.

Do not repeat completed inventory or Missions 01–04 unless actual live drift invalidates their evidence.

Native Linux only:

- No Android Camera HAL.
- No Android userspace dependencies.
- No Bionic.
- No libhybris.
- No synthetic or fabricated camera frames.
- No permission bypasses.
- No fabricated hardware acceptance results.

Hardware safety requirements:

- No unrestricted I2C scans.
- No forced probes.
- No unknown GPIO toggles.
- No overvoltage.
- No vendor FIMC STREAMON experiments.
- No unrestricted register experimentation.
- No speculative DTB, DTBO or BOOT flashing.
- No fabricated approval manifests.
- No weakening privacy or security gates.

Prefer compatible loadable kernel modules, guarded runtime overlays and SSH-only deployment.

Boot-critical changes require exact artifact qualification, verified off-device backups, a tested rollback procedure and explicit artifact-specific owner authorization.

Request owner intervention only when genuinely necessary.

## 3. Mandatory reading and prerequisite verification

Read the complete previous Onyx Mission 05 execution log:

`ONYX-CAMERA-MISSIONS/onyx768-05-onyx-csi-media-graph-and-first-raw-frame-20261218-021719-run.log`

If the exact filename has changed, locate the corresponding Mission 05 log by timestamp and content.

Read the latest relevant checkpoints in:

- `pwn-cam-final-run-ledger.md`
- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- Original Mission 05 specification, if retained.
- `ONYX-CAMERA-MISSIONS/06-onyx-raw-capture-stability.md`

Review relevant native camera driver source and the exact downstream Samsung Exynos9820 FIMC-IS v7 implementation.

Mission 04 must have a valid PASS or ALREADY_VERIFIED result supported by physical sensor evidence.

Reconcile the current Git HEAD, local changes, running kernel, installed modules, loaded modules and active runtime overlay.

Historical documentation and artifact hashes are not substitutes for current live verification.

## 4. Critical starting state

The following represents the last observed state from the previous Onyx run. Revalidate it before relying on it.

- Camera-enabled kernel #13 previously verified.
- Guarded runtime camera device-tree overlay previously verified.
- Native S5K2L4 physical sensor chip ID `0x20c4` verified.
- Physical sensor revision `0xa102` verified.
- Native V4L2 media graph registered.
- Sensor communication and power sequencing functional.
- DFTMUX sensor clock integration implemented.
- No successful physical DQBUF recorded.
- Previous streaming experiments caused kernel hangs.
- Onyx produced seven experimental CSIS driver revisions.
- v6 produced 100001 receiver errors, 91 DMA errors and zero frames.
- v7 introduces additional ISPPRE hardware routing investigation.
- v7 compiled successfully and was copied to the phone.
- Whether v7 is actually loaded or functional remains unknown.

Last reported v7 module SHA256:

```text
d12d3f2cc677c8c47ca96dd5282bd671d06585534a5d2721d6c11d0eebfb2bfc
```

Do not confuse an installed module with the module currently executing in the kernel.

Do not assume the previous v7 hypothesis is correct simply because the module compiled.

## 5. PHASE A — Reconcile and preserve Onyx's investigation

Inspect the complete v1–v7 experimental history.

Identify:

- What each revision attempted to fix.
- Which hypotheses were supported or disproven.
- Which experiments caused kernel hangs.
- Which register changes affected receiver errors.
- Which changes affected DMA errors.
- Which changes affected buffer allocation.
- Which changes are necessary versus experimental.
- Which changes may introduce regressions.

Preserve the current v7 source and binaries before making further changes.

Establish exact source-to-binary provenance.

Verify:

- Running kernel identity.
- Effective kernel configuration.
- Module.symvers and symbol compatibility.
- Module vermagic and dependency metadata.
- Installed module hashes.
- Loaded driver provenance.
- Active runtime overlay.
- Existing media graph.
- Current camera hardware ownership.
- Available memory and CMA state.
- Battery, temperature and storage.
- SSH connectivity and system health.
- Previous crash evidence and pstore.

Do not perform unnecessary live hardware experiments during reconciliation.

## 6. PHASE B — Resolve the ISPPRE routing hypothesis

The latest Onyx investigation identified additional Samsung hardware routing configuration associated with:

```text
SYSREG_ISPPRE_BASE_ADDR = 0x17020000
```

Relevant register candidates include:

- `ISPPRE_USER_CON`
- `ISPPRE_SC_CON2`
- `ISPPRE_PDP_IN_EN`

Investigate these against the exact downstream Samsung Exynos9820 FIMC-IS v7 implementation and verified board resources.

These are investigation candidates, not authorization to blindly write registers.

Determine:

- Whether the native direct CSI-to-DMA capture path requires these registers.
- Whether the vendor configuration assumes a different PDP or ISP pipeline.
- Correct register ownership.
- Correct register offsets and bitfield definitions.
- Required routing for the selected CSI instance.
- Virtual-channel routing.
- DMA channel routing.
- PDP dependencies.
- Clock and power-domain requirements.
- Reset and initialization ordering.
- Shared resource lifetime.
- Safe restoration on stream shutdown.

Review v7 critically before activation.

Correct any assumptions that do not match the physical Exynos9820 hardware or the intended native capture path.

Do not blindly reproduce the complete vendor FIMC initialization sequence.

## 7. PHASE C — Audit the entire physical frame-delivery chain

Investigate the complete path:

S5K2L4 sensor → MIPI D-PHY → CSI receiver → virtual-channel routing → DMA engine → kernel video buffer → V4L2 DQBUF.

Use the existing diagnostics:

- `camera-first-light.py`
- `camera-check-media.py`
- `camera-i2c-handoff.py`
- `camera-session-check.py`

Locate their actual repository paths and use their supported interfaces.

Extend these diagnostics where necessary without weakening existing acceptance gates.

### Sensor and media graph

Verify:

- Correct physical sensor binding.
- Async notifier completion.
- Reciprocal media endpoints.
- Enabled media links.
- Active sensor mode.
- Negotiated media-bus format.
- RAW10 Bayer format.
- Resolution.
- Frame timing.
- Sensor PLL configuration.
- MCLK and link frequency.
- Actual sensor stream-enable sequencing.

### CSI receiver and D-PHY

Verify:

- Physical CSI instance mapping.
- Register windows.
- IRQ mapping and trigger configuration.
- D-PHY power and reset sequencing.
- Data lane count and mapping.
- Lane polarity.
- Link frequency and DDR interpretation.
- Settle timing.
- Virtual channel.
- CSI-2 data type.
- Receiver enable sequencing.
- Packet reception.
- Frame-start and frame-end interrupts.
- CRC, ECC, synchronization and FIFO errors.

### DMA engine

Verify:

- DMA channel ownership.
- DMA register layout.
- SRAM partitioning.
- Pixel packing.
- Stride and alignment.
- Buffer size.
- DMA address width.
- DMA mask.
- DMA coherency.
- SysMMU/IOMMU configuration.
- Buffer queue programming.
- DMA completion interrupts.
- Frame completion ordering.
- Error handling and buffer recycling.

Determine the earliest failing stage in the physical pipeline.

Do not modify unrelated layers when the failure has already been isolated to an earlier stage.

## 8. PHASE D — Fix buffer allocation and ownership correctly

Review the previous CMA memory exhaustion investigation and slot-zero fallback implementation.

Determine whether the fallback violates any V4L2 or videobuf2 buffer ownership requirements.

Audit:

- Buffer allocation and release.
- DMA address uniqueness.
- Queue depth.
- Buffer lifetime.
- Active versus completed buffers.
- Interrupt-driven buffer completion.
- Requeue behavior.
- Error-path cleanup.
- STREAMOFF synchronization.
- DMA access after buffer release.
- Memory coherency and synchronization.
- CMA fragmentation and exhaustion.

Never return the same DMA buffer as multiple independently completed buffers.

Never mark a buffer complete before actual physical DMA completion.

Never manufacture successful DQBUF results.

If a lower buffer count is necessary for initial diagnostics, negotiate it legitimately through the supported V4L2 interfaces.

Implement a correct production-compatible solution rather than retaining an unsafe first-light workaround.

## 9. PHASE E — Implement, compile and deploy corrections

Implement the evidence-backed native driver changes required to resolve the identified blockers.

Prefer narrowly scoped, independently testable changes.

For every revision:

1. Record the hypothesis and supporting evidence.
2. Identify exact source locations.
3. Implement the correction.
4. Run relevant offline regression tests.
5. Compile against the exact running kernel build environment.
6. Verify module ABI, symbol versions, dependencies and hashes.
7. Preserve the previous working module set.
8. Deploy through the existing guarded runtime workflow.
9. Verify actual loaded module provenance.
10. Execute a bounded diagnostic experiment.
11. Record the result before continuing.

Use the native Linux build environment and the established compatible module build procedure.

Do not rebuild or flash the entire kernel unless genuinely necessary.

Do not unload an active overlay or driver when the existing implementation cannot safely support removal.

If a normal controlled reboot is required to establish clean module state, follow the existing recovery and owner-authorization procedure.

### Experiment safety

Previous experiments produced interrupt storms and kernel hangs.

Therefore:

- Use bounded capture attempts.
- Maintain bounded diagnostic output.
- Establish interrupt storm protection.
- Capture useful hardware status before masking failing interrupts.
- Ensure interrupt protection cannot falsely report successful streaming.
- Preserve persistent diagnostic evidence.
- Collect pstore and kernel logs after unexpected reboots.
- Stop unsafe experiments immediately.
- Restore a known-good state before continuing.

Do not repeatedly reproduce a known kernel hang.

Do not suppress errors merely to manufacture successful buffers.

## 10. PHASE F — Achieve genuine Penguin First Light

Start with the rear-main S5K2L4 sensor only.

Select a supported, verified, conservative RAW10 sensor mode.

Use the existing native V4L2 capture interfaces.

Perform bounded:

```text
STREAMON → DQBUF → STREAMOFF
```

Verify the complete physical chain:

1. Sensor powered correctly.
2. Valid physical chip identification.
3. Sensor mode successfully programmed.
4. Sensor streaming enabled.
5. MIPI packets received.
6. Frame-start and frame-end events observed.
7. DMA completion observed.
8. Successful physical DQBUF.
9. Correct payload length.
10. Valid RAW10 Bayer image data.
11. Changing physical optical content.
12. Clean stream shutdown.

Capture multiple frames.

With owner consent, compare neutral dark, bright and changing optical scenes.

If an owner action is required to verify optical changes, complete all independent preparation first and request:

**OWNER_ACTION_REQUIRED: FIRST_LIGHT_OPTICAL_VERIFICATION**

Do not capture private scenes unnecessarily.

Validate:

- Frame dimensions.
- Bayer order.
- RAW10 packing.
- Bytes used.
- Frame sequence numbers.
- Frame timestamps.
- Payload variation.
- Pixel statistics.
- DMA completion counts.
- Receiver error counts.
- Clean buffer ownership.
- Clean STREAMOFF.

Decode representative RAW10 frames using a legitimate offline decoder to demonstrate that the payload contains recognizable physical image information.

Do not require a complete production ISP for Mission 05 acceptance.

A registered video node, successful STREAMON, all-zero buffer, static fabricated payload or synthetic image is not first light.

Only after genuine physical image data and clean shutdown are proven, record:

**PENGUIN_FIRST_LIGHT_VERIFIED**

**MISSION_05_PASS**

Record the exact successful source revision, module hashes, kernel identity, mode, commands, frame evidence and test results.

Keep private captured media outside Git.

## 11. PHASE G — Complete Mission 06: RAW capture stability

Immediately after Mission 05 passes, execute the complete existing specification:

`ONYX-CAMERA-MISSIONS/06-onyx-raw-capture-stability.md`

This is explicitly authorized as part of the Astra intervention.

Do not stop after the first successful frame.

Establish a stable capture baseline that Onyx can safely reuse for the remaining camera missions.

Verify:

- Sustained physical RAW frame delivery.
- Correct frame sequence progression.
- Correct timestamps.
- Consistent payload dimensions.
- Valid changing optical content.
- Correct DMA buffer recycling.
- Repeated STREAMON and STREAMOFF.
- Repeated camera open and close.
- Clean resource release.
- Stable receiver and DMA error counters.
- No kernel hangs.
- No interrupt storms.
- No IOMMU faults.
- No DMA memory corruption.
- No CMA or buffer leaks.
- No clock or regulator leaks.
- Reliable recovery after ordinary application termination.

Follow all quantitative stability requirements defined in the original Mission 06 specification.

If that specification does not define quantitative minimums, additionally perform:

- At least 100 consecutive genuine frames.
- At least 60 seconds of sustained capture.
- At least 10 successful start/stop cycles.
- Repeated capture after closing and reopening the video device.

Record actual measured frame rates, errors, dropped frames and capture duration.

Fix any discovered instability and repeat the relevant tests.

Do not claim zero dropped frames or zero errors unless the measurements establish it.

Only when all applicable stability gates pass, record:

**MISSION_06_PASS**

## 12. Specialist escalation policy

The original three-attempt escalation rule remains an important checkpoint, but this Astra intervention supersedes its automatic mission-termination behavior.

After three distinct evidence-backed attempts at one unresolved blocker:

1. Stop the current experimental approach.
2. Summarize the exact evidence.
3. Reassess the hardware architecture.
4. Identify a genuinely different supported hypothesis.
5. Continue only if the next experiment is justified and safe.

Do not repeat identical failures.

Do not spend hours changing arbitrary register values.

Do not terminate merely because an actionable engineering problem remains.

Continue through independently supported approaches while meaningful, safe progress remains possible.

If further progress genuinely requires unavailable hardware information, owner interaction, a boot-critical change or another external dependency, stop the affected experiment and report the exact blocker.

Include:

- Relevant source locations.
- Exact commands.
- Observed errors.
- Previous attempted solutions.
- Supporting hardware evidence.
- Remaining unknowns.
- Proposed next experiment.
- Required owner action, if any.

Never bypass hardware safety or fabricate acceptance to satisfy the mission objective.

## 13. TWRP policy

The expected path is SSH-only development using kernel #13 or its verified current replacement, compatible modules and the existing guarded runtime overlay.

**The target is zero additional TWRP flashes.**

Do not request TWRP simply because a driver revision needs updating.

If an unavoidable built-in kernel capability is missing, establish the exact technical reason.

Complete all independent offline work before requesting recovery access.

Prepare:

- Exact qualified boot artifact.
- Source and configuration provenance.
- Verified hashes.
- Correct partition mapping.
- Off-device rollback backups.
- Recovery procedure.
- Regression assessment.

Request explicit artifact-specific owner authorization before any boot-critical deployment.

Never treat the mission objective as blanket permission to flash.

## 14. Documentation and Git handover

At the end of the intervention, update:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-implementation-plan.md`
- `pwn-cam-final-run-ledger.md`

Document:

- Starting Git SHA.
- Final Git SHA.
- Running kernel identity.
- Active runtime overlay.
- Module provenance and hashes.
- Root cause of the original Mission 05 failure, if established.
- Relevant v1–v7 findings.
- Final driver corrections.
- Offline regression results.
- Physical first-light evidence.
- RAW stability measurements.
- Remaining limitations.
- Reboot count.
- TWRP flash count.
- Any unresolved blocker.
- Next mission and exact handover instructions.

Commit verified camera-specific changes and push normally to `cs/pwn-cam-final`.

Preserve unrelated local modifications.

Never force push.

Never merge PR #126.

Never create release tags or arbitrarily bump the Nuxel version.

Keep private media, credentials, firmware backups and sensitive diagnostic material out of Git.

Prepare a concise Onyx handover explaining:

- Which modules and overlay are currently active.
- Which source revision produced them.
- How to reproduce the successful capture.
- Which hardware initialization requirements must be preserved.
- Which previous experiments must not be repeated.
- Which shared-resource limitations remain.
- How to extend the proven capture path to the remaining sensors.

If Mission 06 has passed, instruct Onyx to verify its recorded evidence and mark it ALREADY_VERIFIED before proceeding to Mission 07.

## 15. Final acceptance and reporting

Report Mission 05 and Mission 06 independently as:

- PASS
- BLOCKED
- ALREADY_VERIFIED

Do not conflate source implementation, successful compilation or module deployment with physical camera functionality.

Report actual measured results separately from subjective engineering estimates.

Include:

- Overall estimated implementation percentage.
- First-light status.
- RAW stability status.
- BAM-O-METER.
- Number of driver revisions.
- Number of physical capture experiments.
- Successful physical frame count.
- Sustained capture duration.
- Measured frame rate.
- Receiver and DMA errors.
- Reboot count.
- TWRP flash count.
- Final Git commit.
- Remaining blockers.
- Readiness for Onyx Missions 07–20.

## 16. Mission boundary

This specialist intervention explicitly authorizes Mission 05 and Mission 06 only.

It supersedes the original Mission 05 instruction not to start the next mission.

Do not execute Missions 07–20.

Once both missions pass, finalize the implementation and hand control back to Onyx.

The required successful final markers are:

**PENGUIN_FIRST_LIGHT_VERIFIED**

**MISSION_05_PASS**

**MISSION_06_PASS**

**ONYX_HANDOVER_READY**

Emit these markers only when their corresponding acceptance requirements have genuinely been satisfied.

Begin execution now.

Do not restart the entire camera project.

Continue from Onyx's latest investigation.

Resolve the actual hardware blocker.

Get real pixels flowing.

Make the capture stable.

Hand the remaining missions back to Onyx.

# LET THE PENGUIN FINALLY OPEN ITS EYES.

# ASTRA BREAKS THROUGH. ONYX FINISHES THE JOB.

# ULTRA MEGA BAM.
