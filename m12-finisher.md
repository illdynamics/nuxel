# MISSION 12 — FINAL OPTICAL FINISHER
## REMAINING WORK ONLY — ACTION ONLY

Repository: illdynamics/nuxel
Worktree: ~/x/nuxel-cam-final
Branch: cs/pwn-cam-final
PR: #126
Device: beyond2lte SM-G975F
SSH: nuxel-s10

Complete ONLY outstanding Mission 12 acceptance gates.

Do not restart Mission 12 from scratch.

### 01 — RECONCILE LATEST STATE

Inspect latest Git HEAD, uncommitted changes, deployed binaries, calibration profiles and previous run evidence.

Preserve all newer Mission 14–16 improvements.

Recover and reuse valid evidence from the previous Mission 12 run, including:

- Five-sensor hardware bring-up.
- Existing endurance qualification.
- Existing lifecycle and switching qualification.
- 80 physical RAW orientation test frames.
- Orientation analysis results.
- Implemented per-sensor rotation corrections.
- Live sensor-specific exposure and gain resolution.
- Native ISP and camera provider improvements.

Verify evidence and artifact compatibility before reuse.

Obtain exclusive camera ownership.

### 02 — DAYLIGHT CAPTURE FIRST

Confirm that sufficient natural daylight is actually available.

Immediately collect genuine daylight reference frames from all five physical sensors:

- Rear main S5K2L4.
- Rear ultrawide S5K3P9.
- Rear telephoto S5K3M3.
- Front main S5K3J1.
- Front auxiliary S5K4HA.

Capture neutral references, colored objects, asymmetric orientation references, highlights and shadows.

Collect sufficient RAW evidence for offline optical analysis.

Transfer evidence to the host immediately.

Prioritize daylight-dependent measurements before lengthy builds, endurance tests or unrelated regressions.

If daylight disappears, preserve the evidence and continue independent engineering. Never classify nighttime captures as daylight.

### 03 — FINISH OPTICAL CALIBRATION

Complete only unresolved per-sensor optical corrections:

- Exposure and gain.
- AE convergence.
- AWB convergence.
- Black and white levels.
- Color reproduction.
- Brightness and gamma.
- Aspect ratio and scaling.
- Preview and still-image consistency.

Investigate the previous maximum-exposure and maximum-gain observations using actual daylight measurements.

Do not compensate for darkness using arbitrary brightness multipliers.

Mark calibrated:true only after genuine physical qualification.

### 04 — FINISH ORIENTATION

Reuse existing orientation measurements and implemented transforms wherever valid.

Resolve remaining ambiguous sensor orientations using recognizable asymmetric physical references.

Verify all five sensors:

- Correct upright preview.
- Correct portrait and landscape behavior.
- Correct front-camera preview mirroring.
- Correct saved photograph orientation.
- No double rotation.
- No stretching or incorrect aspect ratio.

Verify actual graphical output in GTK Camera, Camera Web and existing independent camera applications.

Do not rewrite already working application functionality.

### 05 — COMPLETE MISSING PHYSICAL EVIDENCE

Produce the remaining required daylight RAW/JPEG capture pairs, reaching the original 25-photo acceptance requirement with valid evidence.

Independently decode and inspect the resulting photographs.

Record sensor identity, orientation, exposure, gain, profile, timestamps and hashes.

Keep private photographs outside Git.

Provide SCP commands for the owner to inspect final photographs.

### 06 — FIX REMAINING REGRESSIONS

Investigate the previous failed lifecycle cycles and inactive PipeWire publishing.

Specifically distinguish:

- Successful sensor capture.
- Active PipeWire consumer.
- Actual ISP frame conversion.
- Successful buffer publication.
- Genuine application frame delivery.

Do not interpret raw sensor frame counts alone as successful application streaming.

Fix confirmed defects.

Repeat failed or invalidated acceptance tests only.

Reuse previously passed endurance, switching and lifecycle evidence where the final implementation remains compatible.

Run affected regressions after final optical changes.

Do not blindly repeat the entire 50-minute endurance matrix unless required by changed artifacts or invalidated evidence.

### 07 — FINALIZE

Persist all verified calibration and orientation corrections in canonical source and packaging.

Build and deploy affected artifacts.

Verify source-to-device hashes, camera privacy, resource cleanup and device health.

Preserve Mission 13 and all newer Mission 14–16 functionality.

No speculative kernel changes, reboot or TWRP flash.

Update the Mission 12 capability matrix, daylight report, current-state and run ledger.

Commit and push normally to cs/pwn-cam-final.

Keep PR #126 open and unmerged.

Declare MISSION_12_PASS only when every original mandatory acceptance gate is satisfied by valid existing or new evidence.

Do not start another mission.

ACTION ONLY.

FINISH THE REMAINING OPTICAL WORK. PRESERVE EVERY PREVIOUS BAM. NO UNNECESSARY REPETITION.
