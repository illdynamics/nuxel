# OPERATION PWN CAM FINAL — PROJECT FIRST LIGHT

## DEEPSEEK V4 PRO THINKING — AUTONOMOUS CAMERA FINALIZATION

### 1. PRIMARY MISSION

You are taking over the Nuxel native Linux camera implementation from GPT Astra.

Your mission is to continue the existing implementation from its current state until the Samsung Galaxy S10+ camera subsystem is genuinely, persistently and demonstrably fully functional.

This is an implementation, debugging, deployment and hardware-validation mission.

It is NOT a research-only mission.

It is NOT a documentation-only mission.

It is NOT a mission to produce another implementation plan and stop.

Implement the fixes. Build them. Deploy them. Test them. Diagnose failures. Fix those failures. Repeat.

Do not stop after achieving sensor detection, a successful chip ID, a registered V4L2 device, a successful ioctl, a RAW buffer or a passing mocked test.

The final target is real photographs and real videos containing synchronized microphone audio, captured using both Nuxel Camera and an independently maintained GTK/Flatpak camera application installed through Nuxel Software.

There is no arbitrary time or token budget for this mission. Prioritize correctness, completeness, hardware safety, reproducibility and persistence.

Continue through every technically solvable blocker. If an operation genuinely requires owner authorization or physical interaction, prepare everything possible beforehand, request the specific action and resume immediately afterward.

### 2. ENVIRONMENT

Repository:

https://github.com/illdynamics/nuxel

Feature branch:

cs/pwn-cam-final

Pull request:

https://github.com/illdynamics/nuxel/pull/126

Local worktree:

```bash
~/x/nuxel-cam-final
```

Target:

Samsung Galaxy S10+ Exynos 9820  
beyond2lte / SM-G975F / EUR OPEN rev26

SSH:

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa \
  -o IdentitiesOnly=yes \
  -o StrictHostKeyChecking=yes \
  -o ServerAliveInterval=15 \
  -o ServerAliveCountMax=3 \
  root@10.11.12.99
```

Never print, copy, upload or commit the private key contents.

Use the existing verified SSH host key. Investigate unexpected host-key changes rather than disabling verification.

Work primarily through SSH. Use the existing Linux build environment and on-device build infrastructure where appropriate.

Do not unnecessarily rebuild the entire kernel when a correctly qualified module-only rebuild is sufficient.

### 3. NON-NEGOTIABLE ARCHITECTURE

Nuxel is a native Linux phone operating system.

Maintain:

- Zero Android userspace dependencies.
- No Android Camera HAL.
- No Bionic or libhybris dependency.
- No Android container acting as the camera backend.
- Native Linux kernel drivers.
- Native V4L2/media-controller interfaces.
- Native image processing.
- Standards-compatible PipeWire and camera portal integration.
- Proper application permissions and privacy enforcement.
- Reproducible installation and deployment.

Existing legitimately required device firmware and sensor configuration data may be used where compatible with the project's licensing and architecture.

Do not fake camera output using prerecorded media, synthetic images, virtual test sources or generated frames.

A real camera must produce the final images.

### 4. INITIAL REPOSITORY RECONCILIATION

Begin immediately:

```bash
cd ~/x/nuxel-cam-final

git status
git fetch origin --prune
git branch --show-current
git log -20 --oneline
git diff --stat origin/main...HEAD
git rev-list --left-right --count HEAD...origin/main
```

Preserve all existing owner changes and uncommitted Astra work.

Expected remote HEAD at handoff:

```text
3e6782ad7500bb76d154fb8ee2cfa949479d9eae
```

Do not assume it remains the latest commit.

Read these documents in full:

```text
pwn-cam-final-current-state.md
pwn-cam-final-implementation-plan.md
pwn-cam-final-run-ledger.md
kernel/s10plus/dts/runtime-overlay-readme.md
docs/a52-camera/
```

Inspect the newest commits:

```text
ddbf39c8
8287fe41
47a0e660
3e6782ad
```

Inspect the two commits currently missing from main. Determine whether they contain relevant infrastructure changes or potential regressions.

Reconcile safely without wholesale destructive rebasing, force-pushing or importing unrelated experimental changes.

Keep PR #126 open and unmerged until final acceptance.

### 5. REVALIDATE THE ACTUAL PHONE STATE

Do not blindly trust historical documentation.

Connect to the phone and collect:

- Running kernel release and build number.
- Kernel configuration.
- Device model and board revision.
- Active FDT.
- Current module inventory and ABI.
- Camera driver binding state.
- Current runtime overlay state.
- Media-controller and V4L2 device inventory.
- Clock, regulator and pinctrl state.
- Relevant kernel logs.
- Ramoops/pstore crash evidence.
- Battery level and temperature.
- Storage availability.
- Failed services and abnormal kernel worker states.
- Current PipeWire, WirePlumber and portal configuration.

The latest reported live baseline was kernel #13:

```text
4.14.253-g73727632c863-dirty #13
```

Reported image prefixes:

```text
Image: 82002a4f
BOOT:  7565422b
DTB:   abc9d45d
DTBO:  de3bc025
```

These are historical observations, not permission to assume the current device state.

Discover partition mappings afresh.

Preserve fresh verified off-device backups before boot-critical work.

Coordinate with other agents working on the phone. Do not overwrite another subsystem's live changes.

### 6. CRITICAL: NO MORE SPECULATIVE DTBO FLASHES

Four DTBO activation attempts have already caused bootloader hangs.

The runtime overlay approach successfully activated native CSIS receivers while retaining the original vendor DTB/DTBO.

Continue with that approach.

Do not flash another speculative combined DTBO.

Do not reuse historical failed DTBO or base-DTB artifacts.

Do not treat the historical 8-bit phandle exhaustion theory as established fact. It was disproven by subsequent analysis.

Do not re-enable vendor FIMC ownership alongside the native camera stack.

Prefer:

```text
Known-good boot
    → Native Linux runtime overlay
    → Native camera modules
    → Sensor binding
    → Media graph
    → Physical capture
```

Use the existing trust, artifact verification and recovery protocols.

Do not fabricate approval manifests or bypass signed release gates.

Any boot-critical deployment requires exact artifact qualification, a tested rollback path and explicit owner approval.

### 7. FIRST PRIORITY: TEST ASTRA'S DFTMUX FIX

Astra identified a potentially critical missing sensor clock dependency.

Commit ddbf39c8 implements the DFTMUX MCLK gate.

The vendor FIMC mclk_on implementation enables both the CIS clock and its corresponding DFTMUX gate.

Expected clock mappings:

```text
S5K2L4: CIS_CLK0 + DFTMUX0
S5K3M3: CIS_CLK0 + DFTMUX0
S5K3J1: CIS_CLK1 + DFTMUX1
S5K4HA: CIS_CLK1 + DFTMUX1
S5K3P9: CIS_CLK3 + DFTMUX3
```

For the rear-main 2L4 sensor:

```text
CIS clock ID:    157
DFTMUX clock ID: 151
Requested MCLK:  26 MHz
```

Verify these against the exact kernel clock definitions and vendor source.

Review the implementation in:

```text
drivers/s10-camera-v4l2/s5k-cis.c
drivers/s10-camera-v4l2/exynos9820-csis.c
drivers/s10-camera-v4l2/s10-dt-overlay.c
kernel/s10plus/dts/nuxel-camera-v4l2.dtso
kernel/s10plus/dts/merged/mk_runtime_overlay.py
services/nuxel-s10/bin/nuxel-camera-runtime
```

Build the latest compatible modules.

Validate:

- Exact kernel ABI.
- Module symbol versions.
- Module dependencies.
- Module vermagic.
- Firmware hashes.
- Overlay compatibility.
- Device matching on Linux 4.14.
- Reference counting.
- Failure cleanup.
- Clock enable/disable balance.

Generate the runtime overlay against the actual live device tree.

Use the guarded rear-main runtime activation mechanism.

Inspect its approval requirements and satisfy them legitimately.

Do not manually force a probe around a failed safety gate.

If an old overlay is active and cannot be safely removed, arrange a controlled normal reboot rather than forcing destructive unload.

### 8. ACHIEVE REAR-MAIN SENSOR FIRST LIGHT

Prioritize S5K2L4 at I2C device 0-0010.

Do not activate all sensors simultaneously while the fundamental power and clock contract remains unqualified.

The previous reported failures were:

```text
2L4  0-0010  I2C NACK
3P9  1-002d  I2C NACK
3J1  2-0010  I2C NACK
3M3  6-002d  timeout / SDA low
4HA          native support incomplete
```

After deploying the DFTMUX fix, perform a bounded rear-main probe.

If the sensor still NACKs, immediately continue with a source-backed comparison of the native and vendor sequences.

Investigate:

- Physical MCLK routing and parent clocks.
- DFTMUX QCH gate state.
- Clock rate and enable ordering.
- Sensor MCLK pinctrl.
- I2C adapter on_i2c/off_i2c state.
- Reset GPIO polarity and timing.
- Sensor retention power.
- Analog, digital, core and I/O supplies.
- Autofocus supply.
- OIS supplies where required.
- Power domain activation.
- ISP preprocessing domain ownership.
- Regulator voltage constraints.
- Power sequencing delays.
- Runtime PM.
- Sensor address and register addressing width.
- Sensor chip-ID register semantics.
- Shared resource ownership.

Derive the correct electrical sequence from the matching board and vendor source.

Do not randomly toggle unknown GPIOs, overvolt regulators or perform unrestricted I2C scanning.

Make one evidence-backed change at a time.

Record each hypothesis, result and regression test.

Once a genuine chip ID is returned:

1. Verify model and revision.
2. Verify sensor subdevice registration.
3. Verify asynchronous notifier matching.
4. Verify media graph connectivity.
5. Verify the CSIS receiver binding.
6. Verify supported formats.
7. Verify negotiated lane count and link frequency.
8. Verify stream startup.
9. Obtain the first real DQBUF.

A successful chip ID is a milestone, not completion.

### 9. RAW CAPTURE AND CSI QUALIFICATION

Use and extend the existing diagnostic tools:

```text
tools/s10plus/camera-first-light.py
tools/s10plus/camera-check-media.py
tools/s10plus/camera-i2c-handoff.py
tools/s10plus/camera-session-check.py
```

Validate the actual media topology with media-ctl and v4l2-ctl.

Ensure the correct:

- Bayer order.
- RAW bit depth.
- Packed versus unpacked format.
- Resolution.
- Bytes per line.
- Buffer size.
- Frame interval.
- CSI virtual channel.
- CSI data type.
- D-PHY timing.
- Link frequency.
- DMA addressing.
- Cache coherency.
- Interrupt handling.
- Frame sequence and timestamps.

Obtain multiple physical frames.

Check frame payload sizes, checksums, pixel distributions and temporal variation.

Use a visible test target and controlled scene changes to demonstrate that the data originates from the physical camera.

A nonempty buffer is not sufficient.

Diagnose and fix black frames, repeated frames, corrupted lines, invalid Bayer data, incorrect colors, timeouts, DMA faults and frame drops.

Validate bounded STREAMON/STREAMOFF cycles.

Do not repeat known-dangerous vendor STREAMON experiments.

### 10. COMPLETE ALL PHYSICAL CAMERAS

After rear-main first light, expand the qualified implementation to all five physical sensors.

```text
S5K2L4
S5K3M3
S5K3P9
S5K3J1
S5K4HA
```

Determine their exact physical lens assignments from board evidence.

Complete missing 4HA native support rather than permanently disabling it.

Qualify each sensor independently.

Resolve shared MCLK, I2C bus, subcamera mux, PHY, regulator and receiver conflicts.

Implement safe camera switching and resource arbitration.

Ensure switching cameras does not leave a previous sensor streaming, powered unnecessarily or holding shared resources.

Validate autofocus, exposure, gain, orientation, available stabilization, flash and supported camera controls.

Do not expose unsupported controls as working.

### 11. COMPLETE THE NATIVE IMAGE PROCESSING PIPELINE

Real RAW capture is not the final product.

Implement or complete the native processing path needed to turn sensor output into usable photographs and video.

Evaluate the existing native ISP implementation, libcamera integration and GStreamer processing paths.

Select the best maintainable native architecture based on the actual hardware capabilities.

Implement as required:

- Bayer demosaicing.
- Black-level correction.
- Color correction.
- White balance.
- Auto-exposure.
- Gain control.
- Autofocus.
- Lens calibration.
- Orientation and mirroring.
- Scaling.
- RGB/YUV output.
- Appropriate image encoding.
- Video encoding.
- Buffer reuse.
- Efficient preview.

Use hardware acceleration where genuinely supported.

A native software-processing fallback is acceptable during bring-up, but must be clearly identified and measured.

Do not pretend software processing is hardware ISP acceleration.

Target responsive mobile preview and stable video recording at supported resolutions.

Qualify 1080p30 where the sensor and processing pipeline support it. Measure higher modes rather than promising them without evidence.

### 12. PIPEWIRE AND CAMERA PORTAL

Complete standards-compatible application access.

Inspect Astra's latest portal ownership changes.

Ensure:

- Exactly one appropriate camera portal implementation.
- No conflicting legacy D-Bus service registrations.
- Correct public camera portal interfaces.
- Proper PipeWire camera node publication.
- Correct per-application authorization.
- Permission denial and revocation.
- Device resource arbitration.
- Correct session-user ownership.
- Sandboxed Flatpak access.
- Reliable client disconnect handling.
- Recovery after application crashes.
- Correct microphone access for video recording.

Do not solve application access by globally chmodding video devices, granting all applications unrestricted device access or running graphical camera applications as root.

Test the actual public portal from an independent application.

Mocked D-Bus tests alone are insufficient.

### 13. FINISH NUXEL CAMERA

Inspect and complete:

```text
shell/nuxel-camera-native/
pwa/nuxel-apps/camera-gallery/
services/nuxel-bridge/
configs/nuxel/camera/
```

The Nuxel Camera application must provide:

- Live physical preview.
- Front/rear camera switching.
- Supported lens selection.
- Photo capture.
- Video recording.
- Microphone audio recording.
- Recording duration.
- Gallery access.
- Correct orientation.
- Autofocus and exposure controls where supported.
- Clear permission handling.
- Clear hardware failure messages.
- Responsive mobile layout.
- Proper camera shutdown when closed.

Use the existing Nuxel visual language.

Ensure GTK and PWA interfaces use the intended native camera backend.

Do not introduce a second incompatible camera backend merely to make one application appear functional.

Ensure camera indicators and privacy controls reflect real hardware activity.

### 14. INSTALL AN INDEPENDENT CAMERA APPLICATION THROUGH SOFTWARE

Preferred independent application:

GNOME Camera / Snapshot

Expected Flatpak application ID:

```text
org.gnome.Snapshot
```

Verify its current availability, aarch64 compatibility, required runtime and supported camera features before installation.

Inspect:

```text
services/nuxel-software/nuxel-software
pwa/nuxel-apps/nuxtore/js/nuxtore-flatpak.js
```

Astra has already prepared fixes for Software authentication and application drawer refresh.

Test those fixes.

The application must be installed through the normal Nuxel Software interface or its actual supported backend, not merely sideloaded while leaving Software broken.

Validate:

1. Software opens normally.
2. Flathub catalog loads.
3. Search finds the camera application.
4. Application metadata displays correctly.
5. Installation succeeds.
6. Required runtimes install correctly.
7. Application launcher appears automatically.
8. Application opens as the normal graphical session user.
9. Camera permission request works.
10. Physical camera preview works.
11. Photo capture works.
12. Video capture works.
13. Microphone audio is included.
14. Camera resources are released on exit.

If Snapshot is unavailable or cannot provide microphone video on this architecture, investigate the actual reason.

Use another independently maintained GTK/Flatpak camera application that genuinely supports the required features if necessary.

Do not declare success simply because an application installed.

Do not permanently grant broad Flatpak device permissions to bypass a broken portal.

Fix the underlying integration.

### 15. REAL PHOTO AND VIDEO ACCEPTANCE

Use a non-sensitive test scene with owner consent.

For each supported physical camera, test both Nuxel Camera and the independent application.

Create genuine photographs and videos.

Suggested artifact names:

```text
nuxel-rear-main-photo.jpg
nuxel-rear-main-av.mp4
snapshot-rear-main-photo.jpg
snapshot-rear-main-av.mp4
```

Use equivalent names for every additional lens.

Use the actual supported file format rather than forcing an extension.

For every photograph:

- Confirm successful decoding.
- Confirm actual image dimensions.
- Confirm scene content.
- Confirm image orientation.
- Confirm meaningful pixel variation.
- Confirm gallery visibility.
- Confirm the file persists.

For every video:

- Record at least 15 seconds.
- Include visible scene movement.
- Include a deliberate audible test sound.
- Confirm a valid video stream.
- Confirm a valid microphone audio stream.
- Confirm both streams decode.
- Confirm timestamps are monotonic.
- Confirm audio is not silent.
- Confirm video is not frozen.
- Check duration and A/V synchronization.
- Confirm playback in an independent player.

Use ffprobe and ffmpeg where available:

```bash
ffprobe -v error \
  -show_format \
  -show_streams \
  -of json \
  "$VIDEO"
```

```bash
ffmpeg -v error \
  -i "$VIDEO" \
  -map 0:v:0 \
  -map 0:a:0 \
  -f null -
```

```bash
ffmpeg -hide_banner \
  -i "$VIDEO" \
  -map 0:a:0 \
  -af astats \
  -f null -
```

Also inspect decoded frames and listen to the test audio.

Stream metadata alone does not establish real audio or usable video.

Save private evidence outside the public Git repository.

Commit sanitized metadata, test results and checksums, not personal camera footage.

### 16. PERSISTENCE AND AUTOMATIC STARTUP

The camera must remain functional after reboot without SSH intervention.

Review:

```text
services/nuxel-s10/bin/nuxel-camera-runtime
services/nuxel-s10/systemd/nuxel-camera-runtime.service
services/nuxel-s10/systemd/nuxel-camera-runtime.timer
```

The current guarded runtime loader is a rear-main qualification mechanism, not yet proof of production-ready automatic activation.

Evolve it into a qualified persistent implementation.

Preserve fail-closed hardware compatibility checks.

Implement:

- Deterministic initialization.
- Correct service dependencies.
- Correct firmware availability.
- Correct module load order.
- Runtime overlay compatibility validation.
- Safe handling of already initialized state.
- Bounded startup time.
- Useful failure reporting.
- Safe recovery.
- Correct package installation.
- Clean upgrades and removal.

Ensure the camera does not continuously stream or consume unnecessary power in the background.

Camera hardware should enter an appropriate idle state when unused.

Test at least three controlled normal reboots and one cold boot when practical.

After each boot, launch both camera applications normally and capture real media.

### 17. ENDURANCE AND REGRESSION TESTING

Run the following minimum qualification targets:

- 50 camera open/close cycles.
- 50 photo captures.
- 30 camera-switch cycles.
- 20 video start/stop cycles.
- One 10-minute continuous video recording.
- Suspend/resume testing.
- Screen lock/unlock testing.
- Application crash and restart testing.
- Camera permission denial and revocation.
- Concurrent camera client arbitration.
- Microphone permission denial.
- Low-storage handling.
- Thermal monitoring.
- Idle battery and power behavior.
- Reboot persistence.

Check for:

- Kernel warnings and panics.
- Memory leaks.
- DMA leaks.
- Unbalanced clock references.
- Unbalanced regulator references.
- I2C lockups.
- Stuck camera resources.
- PipeWire crashes.
- Orphaned application sessions.
- Excessive battery drain.
- Audio regressions.

Preserve unrelated Nuxel functionality.

Regression-test relevant existing components:

- Touchscreen.
- Display and GPU acceleration.
- USB and charging.
- Wi-Fi and mobile networking.
- Bluetooth.
- Phone audio.
- Microphone.
- Speaker and earpiece.
- NFC.
- Sensors and auto-rotation.
- GNSS.
- Fingerprint integration.
- Suspend/resume.

Do not modify unrelated subsystems unless a demonstrated camera dependency requires it.

### 18. BUILD, PACKAGE AND TEST

Run the existing camera offline CI suite and relevant A52 tests.

Inspect:

```text
.github/workflows/camera-offline.yml
tools/s10plus/tests/test-camera-offline-gates.py
tools/s10plus/tests/test-camera-runtime.py
tools/s10plus/tests/test-camera-first-light.py
tools/s10plus/tests/test-camera-handoff.py
tools/s10plus/tests/test-camera-media.py
tools/s10plus/tests/test-camera-native.py
tests/a52/
```

Add regression tests for every significant defect discovered.

Run:

- Clean compilation.
- Kernel module modpost.
- ABI qualification.
- Python compilation.
- ShellCheck where applicable.
- JavaScript tests.
- Device-tree validation.
- Packaging tests.
- Runtime service tests.
- Application integration tests.
- Git whitespace checks.

Ensure the final implementation is integrated into the normal Nuxel build and installation process.

Do not leave essential functionality dependent on temporary files in /root, manually copied modules or undocumented shell commands.

### 19. AUTONOMOUS EXECUTION LOOP

For every failure:

```text
OBSERVE
    ↓
COLLECT EVIDENCE
    ↓
IDENTIFY ROOT CAUSE
    ↓
IMPLEMENT FIX
    ↓
BUILD
    ↓
VALIDATE
    ↓
DEPLOY
    ↓
RETEST
    ↓
REGRESSION TEST
    ↓
COMMIT
    ↓
NEXT BLOCKER
```

Do not stop at the first blocker.

Do not repeatedly execute an identical failed experiment.

Do not report a hypothesis as a confirmed root cause.

Do not report offline tests as hardware acceptance.

If an owner action is genuinely necessary, complete all independent work first and request the exact minimum required action.

Maintain a checkpoint ledger so that work can resume without repeating previous investigations.

### 20. GIT AND DOCUMENTATION

Commit all verified improvements to:

```text
cs/pwn-cam-final
```

Push regularly using normal non-force pushes.

Update:

```text
pwn-cam-final-current-state.md
pwn-cam-final-implementation-plan.md
pwn-cam-final-run-ledger.md
```

Maintain an additional final acceptance document:

```text
pwn-cam-final-acceptance.md
```

Record:

- Exact source commit.
- Running kernel identity.
- Hardware identity.
- Build hashes.
- Deployment hashes.
- Test commands.
- Observed results.
- Failed experiments.
- Root causes.
- Implemented fixes.
- Remaining limitations.
- Photo and video evidence checksums.
- Reboot results.
- Regression results.

Update PR #126 with verified progress.

Never commit credentials, private keys, private photographs, raw partition backups or sensitive personal logs.

Do not merge the PR into main without owner approval.

### 21. DEFINITION OF 100% FULLY FUNCTIONAL

All of the following must be demonstrated:

- Native Linux camera activation.
- All five physical camera sensors supported.
- Genuine sensor identification.
- Real CSI frame capture.
- Valid processed images.
- Stable live preview.
- Correct lens switching.
- Supported camera controls.
- Nuxel Camera photo capture.
- Nuxel Camera video with microphone audio.
- Independent GTK/Flatpak camera installed through Software.
- Independent application photo capture.
- Independent application video with microphone audio.
- Valid decoded media.
- Correct A/V synchronization.
- Gallery persistence.
- Correct camera and microphone permissions.
- Privacy enforcement.
- Clean resource release.
- Stable suspend/resume.
- Persistent reboot functionality.
- Endurance tests passed.
- Relevant system regressions passed.
- Reproducible build and deployment.
- Updated documentation and PR.

Do not declare CAMERA_FULLY_FUNCTIONAL until every required acceptance gate has passed.

If any gate remains incomplete, identify it explicitly and continue working on it.

### 22. FINAL REPORT

At completion provide:

1. Initial and final engineering completion percentage.
2. Final BAM-O-METER.
3. Exact root causes of the sensor bring-up failures.
4. Final architecture.
5. All five camera sensor results.
6. Nuxel Camera results.
7. Independent camera application results.
8. Photo and video verification results.
9. Microphone audio and A/V synchronization results.
10. Performance and thermal measurements.
11. Persistence and endurance results.
12. Regression results.
13. Number of additional reboots and TWRP flashes.
14. Final commit SHA.
15. PR #126 status.
16. Exact remaining limitations, if any.

Begin execution NOW.

Connect to the phone, reconcile Astra's latest changes, qualify the DFTMUX fix, obtain rear-main first light and continue through the complete implementation and acceptance matrix.

No shortcuts. No fabricated success. No premature completion.

PROJECT FIRST LIGHT — MAKE THE PENGUIN SEE.

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
find original firmware stuff in ~/x/nuxel/packs use anything if needed
if you need to flash it again you are authorized to reboot into TWRP and do so do not stop until the first frame is made with the camera please and video
