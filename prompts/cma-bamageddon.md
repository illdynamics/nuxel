# OPERATION CMA256 — FINAL BAMAGEDDON
## DEEPSEEK V4 PRO THINKING — MISSION 06 FINAL EXECUTION

### PRIMARY OBJECTIVE

Replace the previously prepared 128 MiB default CMA kernel candidate with a properly qualified 256 MiB candidate.

Deploy the corrected kernel, permanently resolve the CMA allocation blocker, complete physical RAW capture stability qualification and bring Mission 06 to 100% PASS.

The objective is to make this the final camera-related boot-critical flash required for Missions 06–20.

Do not repeat Mission 05 or the already completed CMA root-cause investigation.

### 1. Environment and checkpoint

- Repository: github.com/illdynamics/nuxel
- Branch: cs/pwn-cam-final
- Worktree: ~/x/nuxel-cam-final
- PR: #126 — keep open and unmerged.
- Latest known checkpoint: 3259048d.
- CMA implementation commit: 4663e148.
- Device: Samsung Galaxy S10+ SM-G975F beyond2lte rev26.
- SoC: Exynos 9820.
- RAM: 8 GB.
- Current kernel: 4.14.253-g73727632c863-dirty #13.
- SSH: root@10.11.12.99
- SSH private key: ~/.ssh/wicked_wqn_id_rsa
- Firmware reference: ~/x/nuxel/packs

Read the latest sections of:

- pwn-cam-final-current-state.md
- pwn-cam-final-implementation-plan.md
- pwn-cam-final-run-ledger.md
- docs/camera/mission06-cma-root-cause.md
- docs/camera/mission05-clock-tree-analysis.md
- ONYX-CAMERA-MISSIONS/06-onyx-raw-capture-stability.md
- Latest Mission 06 DeepSeek run logs.

Verify actual HEAD and live device state. Preserve unrelated work.

### 2. Owner decision — increase default CMA to 256 MiB

The owner explicitly requests 256 MiB instead of the previously selected 128 MiB.

The existing 128 MiB candidate has not been flashed.

Do not flash the 128 MiB candidate as an intermediate step.

Required configuration:

CONFIG_CMA_SIZE_MBYTES=256

Previous configuration:

CONFIG_CMA_SIZE_MBYTES=64

Previously prepared but superseded candidate:

CONFIG_CMA_SIZE_MBYTES=128

Update all relevant persistent kernel configuration fragments, including:

- nuxel-drm-kbase.fragment
- nuxel-all.fragment
- live-required.config

Check for other configuration sources or build overrides that could silently restore the old reservation.

Ensure the effective final kernel configuration contains exactly the intended CMA change.

### 3. Validate the complete camera memory architecture

Before building, verify that the 256 MiB default CMA reservation is compatible with:

- Exynos 9820 physical memory layout.
- DMA address masks and SysMMU constraints.
- Existing reserved-memory regions.
- Samsung secure-world memory reservations.
- GPU and display DMA allocations.
- Hardware video decoding and encoding.
- All five physical camera sensors.
- Full-resolution RAW capture.
- Native hardware ISP intermediates.
- RGB/YUV output buffers.
- PipeWire and DMA-BUF sharing.
- Concurrent graphical desktop operation.
- Future camera application requirements.

Read Missions 07–20 to assess realistic peak memory requirements.

The 256 MiB configuration is the owner's requested target, not permission to override a demonstrated hardware safety constraint.

If a concrete memory-layout conflict exists, report it before deployment.

Do not modify unrelated reserved-memory regions, secure memory, DTB or DTBO merely to accommodate the larger CMA pool.

Expected memory layout, assuming other reservations remain unchanged:

- Default CMA: 256 MiB.
- Other CMA pools: 96 MiB.
- Aggregate CMA: approximately 352 MiB.
- Default CMA pages: 65536 at 4 KiB per page.
- Expected aggregate CmaTotal: approximately 360448 kB.

Verify individual CMA regions independently. Do not confuse default CMA capacity with aggregate CMA capacity.

### 4. Build the final 256 MiB kernel

Reuse the exact verified native kernel build tree that produced the current working kernel #13 and the previous 128 MiB candidate.

Known build tree:

/root/usbc-kernel-candidate/

Use the existing reproducible build and BOOT packaging procedure.

Prefer an incremental rebuild where technically valid. Do not perform an unnecessary full clean rebuild.

Requirements:

- Preserve the existing kernel release string where compatible.
- Preserve all verified Nuxel functionality.
- Preserve module ABI and symbol CRC compatibility.
- Preserve GPU acceleration.
- Preserve all previous camera clock, CSI routing and DMA fixes.
- Preserve all existing security and hardware configuration.
- No speculative kernel modifications.

Audit Missions 07–20 for any independently proven mandatory built-in kernel requirements.

Consolidate only necessary, independently qualified changes. Do not introduce speculative changes merely to avoid hypothetical future flashes.

Build and qualify the new kernel Image and BOOT artifact.

Stage under:

/root/cam-m06-cma256/

Suggested artifact names:

- boot-cma256.img
- boot-rollback.img
- SHA256SUMS
- build-manifest.txt
- config-delta.txt

Preserve the previous 128 MiB candidate and all existing rollback artifacts.

### 5. Final pre-flash qualification

While Nuxel is still running:

1. Verify device identity and current kernel.
2. Verify battery, USB connectivity, SSH and system health.
3. Verify current BOOT partition identity and hash.
4. Verify the known-good rollback image matches the current working BOOT.
5. Verify the new candidate BOOT structure and exact size.
6. Verify candidate and rollback SHA256 hashes.
7. Verify effective kernel configuration.
8. Verify module ABI, vermagic and symbol CRC compatibility.
9. Copy both candidate and rollback images to the Mac.
10. Independently verify their hashes on the Mac.
11. Ensure rollback remains accessible even if Nuxel fails to boot.
12. Verify the recovery procedure and exact target partition.

Expected BOOT partition:

sda14

Expected partition size:

57,671,680 bytes.

Reconfirm these values against the actual device.

### 6. OWNER AUTHORIZATION — RECOVERY REBOOT

The owner explicitly authorizes:

- Controlled normal reboots.
- Automatically rebooting the phone into TWRP recovery when necessary.
- Preparing and transferring the qualified 256 MiB BOOT candidate.
- Recovery connectivity and partition verification.
- Post-deployment normal reboots and qualification.

Do not ask the owner to manually enter TWRP if the recovery reboot can safely be performed automatically.

However, the newly generated 256 MiB BOOT artifact does not yet have an approved SHA256.

Before any boot-critical partition write, present:

- Exact candidate filename.
- Full candidate SHA256.
- Exact candidate size.
- Configuration delta.
- Verified target partition.
- Full rollback SHA256.
- Rollback procedure.
- Confirmation that all qualification gates passed.

Request explicit artifact-specific owner approval for the new candidate.

Once approved, continue directly with the authorized flash and subsequent physical qualification.

The previous authorization for the 128 MiB candidate does not transfer to the new 256 MiB candidate.

### 7. Execute the final BOOT-only deployment

After artifact-specific approval:

- Automatically reboot into TWRP.
- Verify ADB recovery connectivity.
- Verify physical device identity.
- Reconfirm BOOT partition mapping.
- Transfer and verify the exact approved candidate.
- Flash BOOT only.
- Perform complete readback verification.
- Reboot into Nuxel.
- Re-establish SSH.
- Verify successful startup and system health.

Do not modify DTB, DTBO, recovery, EFS, vbmeta, userdata or unrelated partitions.

If the candidate fails to boot or causes a serious regression, follow the verified rollback procedure using the approved known-good BOOT image.

Do not blindly repeat failed flashes.

### 8. Verify the CMA256 breakthrough

Confirm the running kernel contains:

CONFIG_CMA_SIZE_MBYTES=256

Measure:

- Actual default CMA reservation.
- Aggregate CMA reservation.
- CMA free pages.
- Default CMA allocation bitmap.
- Maximum available contiguous allocation.
- GPU/display CMA usage.
- Camera DMA allocation device association.
- Camera buffer allocation before and after STREAMON.
- Memory reclamation after STREAMOFF.

The normal graphical session must remain operational.

Do not stop or permanently disable Wayland, GPU acceleration, video decoding or unrelated system services to make camera allocation succeed.

Prove that the three approximately 6 MiB rear-main RAW buffers can be allocated reliably.

### 9. Complete Mission 06 physical qualification

Preserve the verified CSIS v12 implementation and all Mission 05 breakthroughs.

Latest known CSIS v12 SHA256:

c1a50173a9861fca23f5f1124a49420aa5bc00a522e46419d4222b0ffc9c3cca

Known physical capture baseline:

- Sensor: S5K2L4 rear-main.
- Resolution: 2016x1512.
- Format: BA10.
- Stride: 4032 bytes.
- Payload: 6096384 bytes.
- Target frame rate: approximately 30 FPS.
- Three correctly owned DMA slots.
- All five ISPPRE clocks at 400 MHz during capture.

Use the latest qualified capture utility.

Execute the physical acceptance ladder:

1. One physical frame.
2. Eight consecutive frames.
3. Thirty consecutive frames.
4. One hundred twenty consecutive frames.
5. Ten repeated STREAMON/DQBUF/STREAMOFF cycles.
6. At least sixty seconds of sustained RAW capture.

Use bounded storage and memory. Retain only selected private evidence frames and aggregate statistics.

Measure:

- Requested and completed frames.
- Actual FPS.
- Sequence continuity.
- Monotonic timestamps.
- Unique frame hashes.
- Valid RAW10 Bayer distribution.
- Correct stride and payload.
- Dropped frames.
- DMA errors.
- Receiver errors.
- Buffer ownership.
- CMA allocation and release.
- SysMMU mapping lifecycle.
- Clock restoration.
- Runtime PM suspension.
- Kernel warnings and system health.

Verify meaningful physical optical variation.

When owner participation is required, tell the owner exactly when to cover/uncover the rear camera or move the phone.

Do not claim optical verification solely from changing hashes.

If the CMA correction exposes a remaining DMA slot rotation, frame pointer, IRQ or buffer ownership defect, fix it and continue qualification.

Do not stop at successful memory allocation.

The dark first-light image is not itself a Mission 06 failure. Full exposure, white balance and image processing belong to Mission 12.

### 10. Persistence and regression qualification

Perform a controlled normal reboot when necessary.

Verify:

- Persistent 256 MiB default CMA reservation.
- Automatic camera runtime activation.
- Correct module hashes and approval manifest.
- Successful physical capture after reboot.
- Display and touchscreen.
- GPU acceleration.
- Hardware video decoding where available.
- USB and charging.
- Wi-Fi and SSH.
- Modem connectivity.
- Audio services.
- Idle runtime PM.
- No new camera-induced watchdogs or kernel panics.
- No progressive CMA, DMA, clock or mapping leaks.

Do not interfere with concurrent subsystem work.

Do not access previously identified hazardous vclk debugfs nodes.

No Android HAL, Bionic, libhybris, vendor STREAMON replay, synthetic frames, fabricated mappings or weakened acceptance gates.

### 11. Finalize and hand back to Flash Thinking

Update:

- pwn-cam-final-current-state.md
- pwn-cam-final-implementation-plan.md
- pwn-cam-final-run-ledger.md
- docs/camera/mission06-cma-root-cause.md

Document:

- Why 256 MiB was selected instead of 128 MiB.
- Actual default and aggregate CMA before/after.
- Exact deployed BOOT SHA256.
- Kernel identity and configuration.
- Module ABI qualification.
- Physical capture results.
- Sustained FPS.
- Frame counts and dropped frames.
- DMA and CMA cleanup.
- Optical variation evidence.
- Regression results.
- Reboot and flash counts.
- Rollback paths.
- Remaining limitations.
- Readiness for Missions 07–20.

Run relevant host, native and fault-injection tests.

Run git diff --check.

Commit verified changes and push normally to cs/pwn-cam-final.

Keep PR #126 open and unmerged.

Never force push.

Keep private photographs, RAW captures, credentials and rollback images out of Git.

### 12. Mandatory acceptance gate

Only emit these markers when all physical acceptance requirements are genuinely satisfied:

CMA256_BREAKTHROUGH_VERIFIED

CMA_BREAKTHROUGH_VERIFIED

MISSION_06_PASS

READY_FOR_MISSION_07

If a genuine blocker remains after three distinct evidence-backed attempts, document the precise blocker and next intervention.

Do not fabricate PASS markers.

Do not start Mission 07.

DeepSeek V4 Flash Thinking will resume Missions 07–20 from your verified checkpoint.

Report the final engineering results and subjective BAM-O-METER separately.

ONE QUALIFIED FLASH.

256 MiB DEFAULT CMA.

STABLE PHYSICAL RAW CAPTURE.

ZERO REGRESSIONS.

THE PENGUIN SHALL SEE CONTINUOUSLY.

OPERATION CMA256 FINAL BAMAGEDDON — BEGIN EXECUTION NOW.
