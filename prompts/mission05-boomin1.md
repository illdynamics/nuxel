# OPERATION PENGUIN FIRST LIGHT
## DEEPSEEK V4 PRO THINKING — MISSION 05 FINAL CLOCK-TREE INTERVENTION

Repository: illdynamics/nuxel  
Worktree: ~/x/nuxel-cam-final  
Branch: cs/pwn-cam-final  
PR: #126  
Target: Samsung Galaxy S10+ beyond2lte, Exynos9820, rev26

### PRIMARY OBJECTIVE

Finish ONYX MISSION 05 completely.

Obtain the first genuine physical rear-main S5K2L4 RAW10 frame through our native Linux V4L2 camera stack, with valid DQBUF, genuine optical scene evidence and clean STREAMOFF.

Do not execute Mission 06. Onyx will handle Missions 06–20 after Mission 05 is physically verified.

### 1. Resume from your own latest successful engineering checkpoint

Your previous intervention made substantial progress and pushed commit `a3cba2c5`.

Read the latest relevant sections of:

- pwn-cam-final-current-state.md
- pwn-cam-final-run-ledger.md
- pwn-cam-final-implementation-plan.md
- pwn-cam-final.md

Inspect the final sections of the previous Mission 05 run log as necessary. Do not ingest enormous historical logs unnecessarily.

Preserve all existing work and reconcile the actual current branch, installed modules and live device state.

Expected checkpoint:

- Kernel #13, exact downstream ABI.
- Mission 04 PASS.
- Physical S5K2L4 model 0x20c4, revision 0xa102.
- CSIS v8 module SHA prefix 25ebe652.
- Native media graph registered.
- RAW10 format negotiation working.
- Native STREAMON and bounded STREAMOFF working.
- SRAM split corrected to 0x280.
- Private SysMMU ownership and ISPPRE routing implemented.
- CMA scratch allocation made lazy.
- DMA ring armed.
- Zero completed physical frames.

Do not redo already verified engineering unless actual drift or contradictory evidence requires it.

### 2. Attack the remaining clock-tree blocker

Current strongest hypothesis:

UMUX_CLKCMU_ISPPRE_BUS, clock ID 380, references MUX_CLKCMU_ISPPRE_BUS_USER, which was not found defined in the downstream Exynos9820 clock driver.

Reported BUS, CSIS, DMA and MMU rates are all 26 MHz.

Requesting 400 MHz through clk_set_rate returns success, but clk_get_rate still reports 26 MHz.

The receiver produces ERR_OVER storms, zero receiver FRAMEEND events and zero completed DMA frames.

Investigate the exact running downstream kernel implementation, including:

- drivers/clk/samsung/clk-exynos9820.c
- Exynos9820 clock binding definitions.
- Samsung CAL and virtual clock implementation.
- CMUCAL clock and mux definitions.
- ISPPRE power-domain integration.
- Relevant ACPM/DVFS dependencies.
- Stock FIMC-IS clock enable, disable and rate-setting sequences.
- Stock CSIS, PDP, TOP DMA and SysMMU clock dependencies.

Determine whether the missing parent is genuinely absent, dynamically registered elsewhere, represented by CAL rather than CCF, or incorrectly represented in the common clock framework.

Do not assume that clk_get_rate necessarily measures the physical clock.

Establish the actual hardware clock configuration through supported, source-verified mechanisms.

### 3. Investigate missing TOP DMA clock dependency

Our overlay currently references clocks 381, 394, 386 and 380.

Investigate clock ID 385:

GATE_IS_ISPPRE_PDP_TOP_DMA

Determine from exact downstream source whether this gate is required for our CSIS-to-DMA routing, shared TOP DMA block, SRAM arbitration or associated data path.

Audit all required clock dependencies against the corresponding stock hardware path.

If a missing gate is confirmed, implement its proper acquisition, enable ordering, reference counting, error unwind and disable ordering.

Avoid unrelated clock changes.

### 4. Prefer a supported SSH-only solution

Before concluding that a kernel rebuild is mandatory, determine whether the existing downstream kernel exposes a legitimate mechanism to configure the required clock parent, domain and gates.

Investigate:

- Existing supported CCF parent selection.
- Existing CAL clock and rate interfaces.
- Correct power-domain sequencing.
- Missing clock consumers.
- Runtime overlay clock dependencies.
- Supported stock camera DVFS requests.
- Shared TOP DMA and ISPPRE gate ownership.

Use only source-verified, hardware-appropriate frequencies and existing supported interfaces.

Do not force arbitrary PLL rates, regulator voltages, unknown mux values or undocumented hardware register writes.

Do not fabricate clock providers, dummy clocks or successful rate measurements.

### 5. Explicitly exclude the known hazardous debugfs interface

The previous intervention caused a watchdog reboot while reading:

/sys/kernel/debug/vclk/dvfs_domain

Do not access this node again.

Avoid other vclk debugfs interfaces unless their exact implementation has been audited and their safety independently established.

Prefer narrowly scoped kernel instrumentation using supported clock-framework APIs.

Do not repeat previous experiments that already caused hangs, watchdog resets or SRAM overruns.

### 6. If a built-in clock-driver fix is genuinely required

Do not stop at the statement that a kernel change is needed.

Implement the minimal correct downstream clock-driver fix offline.

Use the exact running #13 source, configuration, compiler compatibility and build provenance.

Resolve the actual parent/mux/divider or CAL integration defect, preserving every unrelated clock and power domain.

Add reproducible patches and build integration to the repository. Do not leave the only implementation in an untracked on-device kernel tree.

Build and qualify the corrected kernel and all affected modules.

Verify:

- Exact source and configuration provenance.
- Minimal intentional configuration delta.
- Module ABI and Module.symvers compatibility.
- Correct BOOT image packaging.
- Known-good rollback image and hashes.
- Existing boot-critical partition hashes.
- No DTB or DTBO modifications unless independently proven necessary.
- Regression risks for GPU, display, modem, USB, charging, sensors, NFC, fingerprint and audio.

Prepare a minimal BOOT-only candidate if required.

Do not write boot-critical partitions without explicit artifact-specific owner authorization and all existing repository qualification gates.

If owner authorization is required, complete all possible offline implementation, builds, tests, rollback preparation and documentation first.

Then provide the exact artifact hash, reason for flashing, expected result and recovery procedure.

Request only the necessary owner action.

### 7. Perform targeted physical capture experiments

After each evidence-backed correction:

1. Verify device health and camera ownership.
2. Qualify and deploy compatible artifacts through the guarded workflow.
3. Reconcile approval manifests legitimately.
4. Verify sensor and media graph.
5. Verify clock and power-domain state.
6. Negotiate the known rear-main RAW10 mode.
7. Perform a bounded native STREAMON.
8. Collect concise CSI, DMA, frame-pointer and error-counter evidence.
9. Attempt genuine DQBUF.
10. Perform clean STREAMOFF and verify resource cleanup.

Expected baseline mode:

- S5K2L4 rear-main.
- 2016x1512.
- SGRBG10 / BA10.
- Stride 4032.
- Sizeimage 6096384.
- Four lanes.
- LINK_FREQ 676 MHz.
- D-PHY 1352 Mbps/lane.
- VC_ONLY.
- DUAL pixel mode.
- Stock mode5 contract.

Verify the current source rather than blindly assuming these values are correct.

Preserve the working SRAM and CMA fixes.

Audit the experimental private SysMMU mapping for correct DMA ownership, address width, mapping lifetime, coherency and cleanup before declaring the capture path reliable.

### 8. If clock correction does not eliminate ERR_OVER

Continue investigating the next evidence-backed cause.

Prioritize:

- TOP DMA clock and SRAM arbitration.
- CSIS receiver FIFO configuration.
- Actual DMA consumer readiness.
- Virtual-channel routing, including VC1 PDAF.
- DMA input selection.
- Frame-pointer sequencing.
- Pixel mode and RAW10 packing.
- D-PHY timing and receiver configuration.
- Sensor mode versus receiver mode consistency.
- Actual hardware frame-start and frame-end events.

Distinguish sensor transmission, receiver acceptance, DMA completion and userspace buffer delivery.

Do not treat DMA arming, sensor STREAMON, interrupts or a populated media graph as proof of physical frame capture.

After three distinct unsuccessful evidence-backed attempts at the same unresolved blocker, document and escalate it rather than repeating unsafe or speculative experiments.

Continue with other independent safe engineering work where possible.

### 9. Mandatory physical first-light acceptance

MISSION 05 passes only when all required physical evidence is obtained:

- Genuine native V4L2 DQBUF.
- Successful buffer completion without error flags.
- Valid RAW payload and expected buffer dimensions.
- Correct stride and bytesused.
- Credible timestamps and frame sequence.
- Evidence that payload originates from the physical S5K2L4 sensor.
- Changing optical content, using a neutral test chart or controlled lens covering/uncovering.
- Clean STREAMOFF.
- Correct DMA, IOMMU and buffer cleanup.
- No new kernel panic, watchdog reset or resource leak.
- Device remains healthy and accessible.

Request owner participation for the optical test when needed.

Do not use synthetic frames, test patterns, loopback devices, Android HAL, libhybris or vendor STREAMON replay as physical first-light evidence.

Keep captured media private and out of Git.

### 10. Finalization and handover

Commit all verified camera-specific changes and reproducible kernel patches.

Update:

- pwn-cam-final-current-state.md
- pwn-cam-final-run-ledger.md
- pwn-cam-final-implementation-plan.md

Correct stale historical descriptions where appropriate, including inaccurate agent attribution and unproven root-cause claims.

Record exact source hashes, artifact hashes, test results, clock measurements, capture results, remaining risks, rollback procedures and device health.

Push normally to cs/pwn-cam-final.

Keep PR #126 open and unmerged.

No force-push, release tag or version bump.

Do not commit private media, credentials, firmware backups or raw private logs.

### EXECUTION DIRECTIVE

You are continuing your own previous investigation, not starting a new mission.

The CMA blocker is fixed. Native streaming is operational. The remaining failure is receiver FIFO overflow with zero completed frames.

Focus your maximum reasoning effort on resolving the ISPPRE clock-tree and TOP DMA dependencies.

Do not terminate after analysis, source inspection or a proposed patch when safe implementation and testing remain possible.

Do not prematurely declare an external blocker before completing all safe offline engineering.

If a genuinely necessary owner action remains, provide a precise, fully prepared handoff.

Only emit the following markers when the physical acceptance criteria have actually passed:

PENGUIN_FIRST_LIGHT_VERIFIED

MISSION_05_PASS

Otherwise report MISSION_05_BLOCKED with the exact remaining dependency and completed preparation.

BEGIN ACTUAL IMPLEMENTATION NOW.

LET THE PENGUIN SEE THE WORLD.

## ADDITIONAL OWNER AUTHORIZATION — REBOOT AND RECOVERY

The phone is currently available for live Nuxel testing over SSH.

You are explicitly authorized to perform controlled normal reboots and reboot into TWRP recovery when genuinely necessary.

However:

- Exhaust safe SSH-only solutions first.
- Do not enter TWRP prematurely.
- If a built-in kernel clock-driver correction is required, complete the implementation, compilation, packaging, qualification and rollback preparation while Nuxel is still running.
- Verify battery level, USB/ADB connectivity, device identity and recovery availability before rebooting into TWRP.
- Reboot into TWRP autonomously once all preparations are complete and recovery is genuinely required.
- Present the exact qualified BOOT image SHA-256, configuration delta, rollback artifact and flash procedure for my explicit artifact-specific approval before writing any boot-critical partition.
- Preserve the existing DTB and DTBO unless independently proven necessary.
- After an authorized successful flash, reboot into Nuxel, re-establish SSH and immediately continue Mission 05 physical first-light testing.

Do not stop merely to ask me to enter TWRP manually when you can safely perform the recovery reboot yourself.

Recovery reboot authorization is granted. Boot-critical flash authorization remains artifact-specific.

Continue actual engineering now.
