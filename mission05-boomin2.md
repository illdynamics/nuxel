# OPERATION BAM-A-LAM
## ASTRA — MISSION 05 FINAL PHYSICAL FIRST LIGHT

Repository: illdynamics/nuxel
Worktree: ~/x/nuxel-cam-final
Branch: cs/pwn-cam-final
PR: #126
Checkpoint: 34935a48

Your predecessor DeepSeek V4 Pro Thinking successfully resolved the ISPPRE clock-tree blocker without flashing the kernel.

Your objective is to finish Mission 05 and obtain the first genuine physical S5K2L4 RAW10 frame.

Read the latest sections of:

- pwn-cam-final-current-state.md
- pwn-cam-final-run-ledger.md
- pwn-cam-final-implementation-plan.md
- docs/camera/mission05-clock-tree-analysis.md

Preserve all verified previous work.

### Current checkpoint

- Kernel #13 remains unchanged.
- CSIS module v9 bb829575.
- Runtime overlay v9 50427cb4.
- Physical S5K2L4 identification verified.
- RAW10 negotiation working.
- CMA allocation fixed.
- TOP DMA clock 385 implemented.
- All five ISPPRE clocks successfully corrected from 26 MHz to 400 MHz.
- ERR_OVER eliminated.
- Remaining error: ERR_LOST_FE_CH1, src1=0x200.
- Zero verified physical frames.
- Phone healthy after watchdog recovery, camera modules currently unloaded.

### Primary engineering objectives

1. Reconcile actual branch, device state, module hashes and rollback artifacts.
2. Audit DeepSeek's clock correction and integrate it into a safe, reproducible driver lifecycle with correct power-domain ownership, locking, sequencing, restoration and reboot persistence.
3. Investigate the exact stock S5K2L4 mode5 VC0/VC1 contract.
4. Compare stock CSIS virtual-channel routing, interleave semantics, PDAF dimensions, pixel mode, data types, DMA ownership and interrupt acknowledgement against our native implementation.
5. Determine whether VC1 can be safely filtered, must be consumed, or can be disabled through a documented sensor mode.
6. Implement the minimal source-backed correction.
7. Build and qualify compatible modules against the exact running #13 ABI.
8. Deploy through the existing guarded runtime workflow.
9. Perform bounded physical capture tests and obtain genuine DQBUF.

### Mandatory safety constraints

Do not repeat the unchanged pdaf_vc1=1 experiment. It previously caused an interrupt storm and watchdog panic.

Audit IRQ acknowledgement, masking and bounded error handling before enabling any new channel configuration.

Do not access the previously hazardous vclk/dvfs_domain debugfs node.

Do not blindly manipulate undocumented registers, arbitrary clock frequencies, regulator voltages or shared power domains.

Prefer SSH-only module and runtime overlay updates.

Controlled normal reboots and recovery reboots are authorized when necessary. Boot-critical partition writes require explicit artifact-specific owner approval.

Do not execute speculative TWRP flashes.

### Physical acceptance

Mission 05 passes only after:

- Genuine physical S5K2L4 RAW10 DQBUF.
- Correct negotiated dimensions, stride and payload.
- Valid buffer completion and timestamps.
- Changing optical content verified with owner participation.
- Clean STREAMOFF.
- Correct DMA and IOMMU cleanup.
- No new watchdog, panic or resource leak.
- Device remains healthy.

Do not fabricate frames or use Android HAL, libhybris, synthetic test patterns or virtual cameras as physical evidence.

### Finalization

Commit and push verified changes to cs/pwn-cam-final.

Update the state, ledger and implementation plan.

Keep PR #126 open and unmerged.

Do not start Mission 06.

Onyx will execute Missions 06–20 after genuine first light has been verified.

Only emit PENGUIN_FIRST_LIGHT_VERIFIED and MISSION_05_PASS when all physical acceptance criteria are met.

Otherwise document the exact remaining blocker and completed preparation.

BEGIN ACTUAL ENGINEERING.

LET THE PENGUIN SEE THE WORLD.

BAM-A-LAM.
