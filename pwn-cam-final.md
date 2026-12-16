# OPERATION PENGUIN VISION — FINAL BOSS FIRST LIGHT

## MISSION: CAMERA_FULLY_FUNCTIONAL

Repository: illdynamics/nuxel
Branch: cs/pwn-cam-final
Pull request: #126
Prepared commit: abdb93d61aa0fbd7f328414372ce3882ba740df2

Target: Samsung Galaxy S10+ beyond2lte, Exynos9820, revision 26.

Continue until the integrated physical cameras work end-to-end on native Nuxel, including genuine photographs, video recordings with synchronized microphone audio, standard Linux camera application interoperability and persistent functionality after reboot.

Zero Android userspace dependencies. No libhybris. No Android Camera HAL. No shortcuts. No fabricated evidence.

## PHASE 0 — CONTINUE, DO NOT RESTART

Read these documents completely:

- ./pwn-cam-final-current-state.md
- ./pwn-cam-final-implementation-plan.md
- ./pwn-cam-final-run-ledger.md

Inspect the latest commits:

- 5f85060f
- a8bfa8cb
- b333623a
- 52d06fcd
- abdb93d6

The camera-enabled kernel #7 has already been successfully flashed and booted.

The native camera modules have already loaded successfully.

Do not repeat the successful BOOT-only flashing operation.

Revalidate the live device, running kernel, installed modules, current branch and available disk space.

Connect using the existing configured Nuxel ZeroTier SSH connection and SSH identity.

Original firmware resources are available locally under ~/x/nuxel/packs.

Keep all credentials and private firmware out of Git.

## PHASE 1 — FINISH THE REMAINING HARDWARE CONTRACT

Build the new source changes against the exact currently running #7 kernel.

The latest commit implements:

- 2L4 retention regulator voltage of 1,025,000 uV.
- Failure handling when regulator voltage programming fails.
- CONFIG_MUX_GPIO provider selection.
- Updated additive kernel configuration verification.
- Regression tests for missing or downgraded mux support.

Verify the actual module ABI, Module.symvers, configuration and module dependencies.

Build and install mux-gpio.ko where required.

Resolve all remaining hardware resource contracts from the pinned Samsung revision-26 source and live read-only evidence:

- AF and OIS regulators.
- AK7374 actuator ownership.
- 2L4 power sequencing and delays.
- Conditional power rails.
- Shared regulator reference counting.
- Shared GPIO mux.
- Shared MCLK ownership.
- Adapter on_i2c/off_i2c states.
- Separate sensor MCLK pinctrl states.
- MIPI CSI-2 PHY, lanes and settle timings.
- CSIS DMA and interrupts.
- Vendor FIMC/native resource exclusivity.

Resolve the S5K3P9 link-frequency mismatch:

Driver mode: 1027000000 Hz.
Current DT endpoint: 676000000 and 596000000 Hz.

Determine the correct PLL, setfile, lane rate and DDR link-frequency semantics. Fix the actual root cause. Do not select an arbitrary frequency.

Prioritize rear-main S5K2L4 first light. Keep unqualified sensors inactive until their hardware contracts are complete.

Implement native 4HA support for its actual auxiliary/depth role.

## PHASE 2 — FINAL DTBO PREPARATION

The following boot-critical state has already been qualified:

- Camera-enabled kernel #7.
- Known-good base DTB.
- Known-good original DTBO.
- Working Nuxel boot and SSH.

Preserve it.

Construct the minimal native camera device-tree activation against the exact original DTBO entry 9 for beyond2lte revision 26.

Use the repository's existing overlay composition, DT graph validation, Samsung DT_TABLE rebuilding and release validation tools.

Preserve all unrelated entries and hardware resources.

Verify actual merged device-tree contents rather than only compiling an overlay.

Run:

- Camera I2C handoff tests.
- Camera offline regression tests.
- Kernel configuration delta gate.
- DT graph and semantic difference gates.
- Camera release and artifact trust gates.
- Existing camera bridge and permission tests.

Complete as much preparation as possible before requesting recovery mode.

Do not flash the historical broken merged base DTB or no-op DTBO.

Do not repeat a known-failing boot-chain configuration.

Prepare verified rollback artifacts, candidate hashes, exact partition mapping and owner-authorized signed manifests.

## PHASE 3 — TARGET: FINAL PLANNED TWRP SESSION

I want to avoid further recovery sessions wherever technically possible.

Only request TWRP after completing all necessary offline device-tree and kernel-module work and passing the relevant validation gates.

Preserve the working #7 BOOT image and existing base DTB unless a verified technical requirement demands a change.

Perform the minimum authorized device-tree activation.

Verify partition readback before rebooting.

After boot:

- Restore SSH connectivity.
- Confirm the actual active device tree.
- Verify native driver binding.
- Verify GPU, display, touch, networking, sensors, orientation, NFC, USB-C and audio.
- Confirm no panic, IOMMU faults or resource conflicts.

If boot fails, restore the verified known-good configuration and diagnose the actual failure.

Do not blindly repeat flashes.

Once the device boots successfully, prioritize all remaining fixes through SSH, loadable modules and userspace deployment.

## PHASE 4 — PENGUIN FIRST LIGHT

Obtain the first REAL physical camera frame from the native integrated S5K2L4 sensor.

Prove:

- Actual sensor chip identity.
- Successful sensor power-up and communication.
- Correct sensor mode.
- Native V4L2 media graph.
- Successful MIPI CSI-2 frame reception.
- DMA completion and IRQ activity.
- Successful physical frame dequeue.
- Valid RAW10 Bayer data.
- Real frame sequence numbers and timestamps.
- Visible optical changes when pointing the phone at different objects.

Do not accept all-zero buffers, synthetic frames, static dummy images or enumeration as first light.

If capture fails, identify the first failing layer and implement its solution.

Continue through sustained streaming and qualification of all integrated cameras.

## PHASE 5 — COMPLETE THE NATIVE LINUX ISP

Implement the compatible libcamera pipeline and software ISP.

Implement and qualify:

- RAW10 processing and Bayer demosaicing.
- Automatic exposure.
- Automatic white balance.
- Autofocus.
- Color correction.
- Camera-specific tuning.
- YUV/RGB output.
- Stable timestamps.
- Rotation and mirroring.
- Supported resolutions and frame rates.

Establish correct physical preview first.

Optimize using GPU acceleration and DMA-BUF after correctness is demonstrated.

Use supported native Linux interfaces throughout.

## PHASE 6 — STANDARD CAMERA APPLICATION COMPATIBILITY

Complete the production PipeWire camera provider and WirePlumber integration.

Do not globally enable unsafe scanning of private Samsung MFC/FIMC video devices.

Implement standards-compliant xdg-desktop-portal Camera integration and restricted PipeWire connections.

Enforce:

- Camera permissions.
- Separate microphone permissions.
- Global camera privacy toggle.
- Recording indicators.
- Permission revocation.
- Client cleanup.
- Lock/unlock and suspend/resume handling.

Never grant unrestricted PipeWire access or broad Flatpak device permissions merely to get a test working.

Verify that existing audio and telephony functionality is unaffected.

## PHASE 7 — NUXEL CAMERA FULLY FUNCTIONAL

Complete both existing Nuxel camera applications:

1. Native GTK4 Nuxel Camera.
2. Nuxel Camera Gallery PWA.

Implement genuine:

- Live camera preview.
- Photo shutter.
- Camera switching.
- Autofocus.
- Supported resolution selection.
- Video recording start/stop.
- Simultaneous microphone audio.
- Recording timer.
- Gallery integration.
- Video playback with audio.
- File persistence.
- Hardware-supported flash and torch controls.

Ensure recordings finalize properly and remain playable after reboot.

The UI must report actual camera capability and readiness.

Do not falsely mark the hardware functional because an application launches.

## PHASE 8 — INSTALL INDEPENDENT CAMERA APPLICATION VIA SOFTWARE

Open Nuxel Software in the actual graphical phone session.

Find and install GNOME Camera (Snapshot):

Application ID: org.gnome.Snapshot
Architecture: AArch64
Source: Flathub or the supported Fedora Software catalogue.

Launch it normally as an unprivileged graphical application.

Prove that it accesses the physical integrated cameras through the standard native Linux camera stack.

Take a genuine photograph and record an actual video.

Verify whether the installed version supports microphone audio during video recording.

If Snapshot does not support microphone audio, also install an independent GTK/Flatpak camera application that genuinely records camera video and microphone audio.

The alternative must also be installed through Software.

If the application catalogue or software installation fails, diagnose and repair the actual integration.

No modified independent applications to fake compatibility. No silent recordings accepted.

## PHASE 9 — INTERACTIVE OWNER ACCEPTANCE TEST

When real preview, shutter and video recording are ready, prepare the phone for testing with me.

Test the following applications:

- Nuxel Camera GTK.
- Nuxel Camera Gallery PWA.
- GNOME Camera or the independent audio-capable GTK/Flatpak camera application.

For each application:

1. Open a genuine live camera preview.
2. Take an actual photograph.
3. Record an actual 30–60 second video with simultaneous microphone audio.
4. Switch to the front camera and repeat.
5. Play the resulting video through the normal graphical interface.
6. Confirm the photograph and video persist after reboot.

Use a neutral moving test target and an owner-approved spoken phrase with a visible clap for A/V synchronization.

Validate every photograph with actual image decoding.

Validate every video with ffprobe and full ffmpeg decoding.

Confirm:

- Genuine physical video.
- Genuine microphone audio.
- Intelligible speech.
- No unexplained audio gaps or robotic audio.
- Correct frame timestamps.
- Correct resolution and duration.
- Nonblack, nonstatic scene.
- Correct A/V synchronization, target maximum 100 ms offset.
- Successful playback and file persistence.

Keep test photographs and recordings private.

## PHASE 10 — ENDURANCE AND PERSISTENCE

Execute the complete acceptance matrix in the implementation plan.

At minimum:

- 20 camera open/close cycles.
- 20 camera switches.
- Repeated photo captures.
- Five video recording start/stop cycles.
- Ten minutes of sustained preview.
- Five minutes of sustained video and audio recording.
- Privacy toggle while streaming.
- Lock/unlock.
- Suspend/resume.
- Application termination and restart.
- Three successful normal reboots.

Verify no kernel panic, IOMMU faults, stuck tasks, resource leaks, corrupted recordings or unrelated Nuxel regressions.

Repair every actionable failure and repeat its test.

## PHASE 11 — FINALIZE

Update the current-state document and run ledger with measured evidence.

Complete reproducible build and deployment integration.

Commit and push all camera changes to cs/pwn-cam-final.

Update PR #126 with exact results, acceptance evidence and any remaining failures.

Keep the PR unmerged for owner review.

Do not arbitrarily bump the version or create release tags.

## ABSOLUTE EXECUTION RULE

Do not stop at compilation.

Do not stop at module loading.

Do not stop at sensor binding.

Do not stop at first light.

Do not stop at preview.

Do not stop at a newly discovered engineering blocker.

Diagnose it, implement the solution, rebuild, test and continue.

If a necessary physical action requires me, complete all independent safe work first and request that specific action.

Never declare success without evidence.

The only successful final state is:

CAMERA_FULLY_FUNCTIONAL

Native Linux camera hardware.
All supported integrated cameras.
Nuxel Camera working.
Independent GTK/Flatpak camera working.
Real photographs.
Real video.
Real microphone audio.
Persistent after reboot.
Zero Android userspace dependencies.

PENGUIN VISION — MEGA BAM.

LET'S GOOOOOOOO.

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
find original firmware stuff in ~/x/nuxel/packs use anything if needed

its in TWRP now as it was bootlooping and you said here how to fix do this now please you are authorized:
### The correct next step (once device is recovered):

The vendor entry9 overlay uses **exclusively `target-path = "/"` fragments** (which the ledger confirmed). My camera overlay's auto-generated `&hsi2c_*` sensor fragments use `target = <&hsi2c_0>` style, which mixed with renumbering may be what S-Boot rejects. The fix is to convert ALL camera fragments to the `target-path = "/"` style the vendor uses, OR use the **base-DTB (sda12) merge** path (which the task warns against but may be the only S-Boot-compatible route).

---

**I need you to physically recover the phone** (enter TWRP/Download mode and reflash the vendor DTBO `de3bc025...`). Once it's back on #9 with the vendor DTBO, I can continue diagnosing the S-Boot DTBO structure mismatch without another blind flash — I'll test hypotheses structurally before flashing again.

The goal is genuinely blocked on this physical recovery action. All independent safe engineering work (the hard part — correct hardware contract, kernel, modules) is done and committed.
