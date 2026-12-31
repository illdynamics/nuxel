# OPERATION CMA256 — THE FINAL BAM-A-LAM

Resume Mission 06 from verified checkpoint f6e041bb on cs/pwn-cam-final, worktree ~/x/nuxel-cam-final, PR #126.

The owner explicitly approves the following qualified BOOT candidate for deployment:

Candidate: boot-cma256.img

SHA256:
7d25e1ff6efae58a29f6b3249259225eaf1e11e304d1ae6fcc8693f45070ba96

Size: 57,671,680 bytes.

Configuration delta: CONFIG_CMA_SIZE_MBYTES=64 → 256.

Authorized target: verified BOOT partition sda14 only.

Approved known-good rollback SHA256:
7565422bf0a454f2385a04d0cdaeac7020e8fd472bdc19afdd1050d0df9f7c20

Artifacts are staged at:

Device: /root/cam-m06-cma256/

Mac: /tmp/cma256-staging/

The owner authorizes:

- Controlled reboot into TWRP recovery.
- Flashing the exact approved CMA256 BOOT artifact.
- Complete readback verification.
- Reboot into Nuxel.
- Controlled normal reboots for qualification.
- Restoration of the exact approved rollback if necessary.

Revalidate artifact hashes, device identity, partition mapping, host-side rollback availability and all pre-flash safety gates.

Do not rebuild the already-qualified candidate unnecessarily.

If any hash or compatibility check differs, stop before writing.

Automatically enter recovery using a verified supported reboot mechanism if available. If automatic recovery entry is unavailable, tell me to enter TWRP manually and wait for recovery ADB connectivity.

Flash BOOT only. Do not touch DTB, DTBO, recovery, EFS, vbmeta or userdata.

After flashing and readback verification, reboot into Nuxel and continue immediately.

Verify:

- CONFIG_CMA_SIZE_MBYTES=256.
- Actual default CMA reservation of 256 MiB.
- Expected aggregate CMA of approximately 352 MiB.
- Existing camera module ABI and runtime activation.
- Normal graphical session and GPU functionality.
- Successful three-buffer camera DMA allocation.

Complete ALL remaining Mission 06 physical acceptance requirements from the previous CMA256 prompt:

- Single physical RAW frame.
- Eight consecutive frames.
- Thirty consecutive frames.
- 120 consecutive frames.
- Ten repeated STREAMON/STREAMOFF cycles.
- At least 60 seconds of sustained physical RAW capture at approximately 30 FPS.
- Correct sequence numbers, timestamps, Bayer data and payload sizes.
- Meaningful optical variation.
- Zero unexplained dropped frames.
- Zero DMA/receiver errors.
- Clean buffer, CMA, SysMMU, clock and runtime PM cleanup.
- Reboot persistence.
- System regression qualification.

Fix any remaining CSIS DMA slot ownership or capture stability defects encountered during qualification.

Do not stop merely because the new kernel boots or CMA allocation succeeds.

When physical owner participation is required, tell me exactly what to do.

Update all current-state, implementation-plan, CMA analysis and run-ledger documents. Run relevant regression tests, commit and push to cs/pwn-cam-final. Keep PR #126 open and unmerged.

Only after genuine physical acceptance emit:

CMA256_BREAKTHROUGH_VERIFIED

CMA_BREAKTHROUGH_VERIFIED

MISSION_06_PASS

READY_FOR_MISSION_07

Do not start Mission 07. Flash Thinking will handle Missions 07–20 afterward.

Report actual engineering results, FPS, frames captured, dropped frames, CMA usage, reboot count, flash count and final BAM-O-METER.

ONE FLASH. FOUR TIMES THE CMA. UNINTERRUPTED PENGUIN VISION.

OPERATION CMA256 FINAL BAMAGEDDON — FLASH AUTHORIZED, BEGIN EXECUTION NOW.
