# ONYX MISSION 07 FINAL — OPERATION PENGUIN SECOND EYE

## PRIMARY DIRECTIVE

ACTION ONLY. Execute, implement, build, deploy, physically test, fix and qualify the Samsung S5K3P9 rear ultrawide camera on Nuxel.

The objective is MISSION_07_PASS, not another inventory report.

Resume the existing implementation and experimental artifacts. Do not restart Mission 07 from scratch.

## 1. Environment

- Repository: illdynamics/nuxel
- Worktree: ~/x/nuxel-cam-final
- Branch: cs/pwn-cam-final
- PR: #126, keep open and unmerged.
- Device: Samsung Galaxy S10+ beyond2lte SM-G975F rev26.
- Expected kernel: 4.14.253-g73727632c863-dirty #16.
- Expected CMA configuration: CONFIG_CMA_SIZE_MBYTES=256.
- Expected CmaTotal: 360448 kB.
- SSH: ssh nuxel-s10
- Alternative SSH: ssh -i ~wicked/.ssh/wicked_wqn_id_rsa -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes root@10.11.12.99
- Firmware reference: ~/x/nuxel/packs
- Native kernel build tree: /root/usbc-kernel-candidate

Verify actual state before modifying anything.

## 2. Existing evidence — do not repeat unnecessarily

Mission 06 PASS is committed in ef8dbe55.

Rear-main S5K2L4 has already demonstrated 1800 consecutive RAW frames, zero sequence gaps, approximately 30 FPS, clean shutdown and reboot persistence.

Mission 07 previously established:

- S5K3P9 board mapping: hsi2c@10870000/fimc-is-3p9@2D.
- I2C device: 1-002d.
- CIS_CLK3: 160.
- DFTMUX3: 154.
- Active-low reset: gpg0/3.
- Supplies: pre=buck2, avdd=ldo15, dvdd=ldo4, iovdd=ldo8, vtio=ldo6.
- Four CSI lanes.
- Vendor mode rate: 2054 Mbps/lane.
- Link frequency: 1027 MHz.

Earlier native build failures involved mux_control_* and v4l2_fwnode_endpoint_* exports. Dependency-export recovery work is committed in 8aaeaa4c.

The Dec 18 19:41 Mission 07 run subsequently reached physical capture:

- /dev/video1 during that experiment.
- 2304x1728 RAW frames.
- 7962624-byte payload.
- 120 frames.
- 120 unique sampled hashes.
- 18.09 delivered FPS.
- 262 sequence gaps.
- STREAMON and STREAMOFF executed.

This is partial physical evidence, not final Mission 07 acceptance.

The Dec 19 10:15 log contains only startup lines. Do not assume it completed anything.

## 3. Reconcile and recover the experimental artifacts

Read:

- pwn-cam-final-current-state.md
- pwn-cam-final-implementation-plan.md
- pwn-cam-final-run-ledger.md
- ONYX-CAMERA-MISSIONS/csft-07-onyx-rear-ultrawide-s5k3p9-20261218-194117-run.log

Inspect the latest Git history and relevant source changes.

The First Sight intermission restored the qualified rear-main configuration. S5K3P9 may currently be unbound.

Recover the exact experimental source, module artifacts, build directories, firmware, overlay and negotiation commands from the successful ultrawide capture run.

Inspect existing backups including /root/cam-m07-pre-live/ and /root/cam-m07-pre/ where present.

Do not blindly overwrite the currently qualified rear-main runtime.

Establish exclusive camera maintenance ownership before modifying live resources. Preserve the existing First Sight camera provider, bridge, authentication, portal and application integration.

## 4. Finish native build qualification

Reconcile:

- drivers/s10-camera-v4l2/s5k-cis.c
- drivers/s10-camera-v4l2/exynos9820-csis.c
- S5K3P9 mode tables and firmware
- Sensor-specific runtime activation policy
- CIS3/DFTMUX3 routing
- Module dependency exports
- Module.symvers and CRC compatibility

A successful make exit is insufficient.

Require:

- No unresolved modpost symbols.
- Exact running-kernel vermagic.
- Compatible symbol CRCs.
- Qualified module dependencies.
- Correct sensor-specific power sequence.
- Exact artifact hashes.
- Existing runtime approval and rollback mechanisms.

Reuse the incremental native build environment. Avoid full kernel rebuilds unless evidence establishes they are necessary.

## 5. Activate and identify the second eye

Deploy the qualified candidate through the existing guarded camera runtime mechanism.

Verify genuine S5K3P9 silicon identity using the source-backed chip-ID register and expected value.

Do not substitute a DT compatible string, driver name or successful bind for a genuine chip-ID read.

Resolve the correct sensor, CSIS entity, media pads and video node dynamically. Do not permanently assume /dev/video1.

Verify the 2304x1728 mode and its exact Bayer order, lane configuration, link frequency, frame timing, stride and sizeimage against source and live negotiation.

Use the actual native sensor and CSIS media-bus format negotiation before STREAMON.

## 6. Eliminate the remaining capture stability blocker

FIRST establish whether the previously reported 262 sequence gaps are genuine hardware drops or measurement overhead.

Reuse or extend the lightweight native C rawcap benchmark that qualified Mission 06.

Do not use full-frame Python copying, hashing, demosaicing or disk writes inside the primary timing loop.

Separate:

A. Lightweight throughput and sequence measurement.

B. Independent optical-content and frame-integrity verification.

C. Processed preview measurement, if useful, without expanding Mission 07 scope.

Record:

- DQBUF sequence numbers.
- Monotonic timestamps.
- Actual negotiated frame interval.
- Measured FPS.
- Buffer count and queue starvation.
- CSIS IRQ/frame-end counters.
- DMA errors.
- Receiver errors.
- FIFO overflow.
- SysMMU faults.
- CMA allocation and cleanup.
- CPU and pre-existing SSP load.

If lightweight capture still shows genuine sequence loss, isolate the cause using evidence.

Investigate the sensor frame interval, buffer replacement ownership, DMA slot rotation, CSIS interrupt accounting, clocks, receiver errors and scheduling latency.

Do not rewrite the already-qualified rear-main path without demonstrating the specific defect.

Do not blindly increase clock rates, voltages or buffer counts.

Fix the actual blocker and repeat the same benchmark to demonstrate improvement.

## 7. Physical acceptance matrix

Require genuine S5K3P9 results for:

- Chip ID.
- Correct independent media graph.
- Single RAW frame.
- Eight unique RAW frames.
- 30 consecutive frames.
- 120 consecutive frames.
- 300 consecutive frames.
- Ten STREAMON/OFF cycles.
- Sustained 60-second capture.

Require zero unexplained sequence gaps during steady-state lightweight capture and throughput consistent with the verified sensor mode.

Verify frame sizes, Bayer content, timestamps and changing optical content.

Save private optical evidence and a viewable converted preview outside Git.

If owner optical verification is required, ask the owner to point the phone at a recognizable scene and briefly cover the ultrawide lens. Confirm the correct physical lens responds.

Do not fabricate images, frames, chip IDs or acceptance results.

## 8. Rear-main regression and cleanup

Stop S5K3P9 capture cleanly.

Verify:

- STREAMOFF completed.
- Sensor and CSIS runtime PM suspend correctly.
- DMA buffers released.
- CMA returns to baseline.
- No leaked module references.
- No stale capture marker.
- No kernel panic, SysMMU fault or receiver error.

Restore or select the qualified S5K2L4 configuration through the existing guarded mechanism.

Repeat a minimum 120-frame rear-main lightweight RAW capture with zero unexplained gaps.

Verify the existing native camera provider remains functional and the camera permission gates remain intact.

Do not break Nuxel Camera, PipeWire, GNOME Camera integration or the Software authentication fixes.

Do not leave unqualified camera hardware active at exit.

## 9. Authorization and safety

Authorized:

- Repository source changes.
- Native incremental builds.
- Qualified runtime module deployment.
- Guarded camera runtime activation.
- Physical capture and regression testing within owner consent.
- Necessary camera service restarts.
- Normal commits and pushes to cs/pwn-cam-final.

Not authorized without separate artifact-specific owner approval:

- BOOT, DTB or DTBO flashing.
- Boot-critical modifications.
- Disruptive reboot or recovery operations.

Prefer zero reboots and zero flashes.

No Android HAL, Bionic, libhybris, fake frames, unrestricted I2C scans, forced probes, unknown GPIO toggles, vendor STREAMON, fabricated approval manifests or security bypasses.

Preserve unrelated work and maintain SSH connectivity.

After three distinct evidence-backed attempts at the same unresolved blocker, stop with an actionable escalation. Do not repeat failed experiments.

## 10. Completion and handoff

Update:

- pwn-cam-final-current-state.md
- pwn-cam-final-implementation-plan.md
- pwn-cam-final-run-ledger.md

Add a reproducible Mission 07 acceptance report with exact source SHA, artifact hashes, commands, measurements, tests and remaining limitations.

Commit verified changes and push normally to cs/pwn-cam-final.

Never force-push or merge PR #126.

Final report:

- Mission 07: PASS / BLOCKED / ALREADY_VERIFIED
- Genuine S5K3P9 chip ID
- Physical resolution and Bayer format
- Frames captured
- Unique frame samples
- Measured FPS
- Sequence gaps
- DMA and receiver errors
- Clean shutdown result
- Rear-main regression result
- Reboots/flashes
- Commit SHA
- Remaining blockers
- BAM-O-METER
- MISSION_08_READY: YES / NO

Only emit MISSION_07_PASS when every required acceptance gate is supported by evidence.

Do not start Mission 08.

BEGIN EXECUTION NOW.

GET NUXEL'S SECOND EYE WORKING. 🐧
