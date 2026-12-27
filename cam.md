# OPERATION PENGUIN VISION — ULTRA BAM FIRST LIGHT

## MISSION: CAMERA_FULLY_FUNCTIONAL

Repository: illdynamics/nuxel  
Branch: cs/pwn-cam-final  
Worktree: ~/x/nuxel-cam-final  
Pull request: #126  
Target: Samsung Galaxy S10+ SM-G975F beyond2lte Exynos9820 rev26.

Your mission is to finish the complete native Nuxel camera implementation. Continue through every engineering blocker until physical cameras, photographs, video recording with synchronized microphone audio, standard Linux camera application compatibility and persistent operation after reboot are genuinely verified.

Zero Android userspace dependencies. No Android Camera HAL. No libhybris. No fake frames. No fabricated test results.

Do not stop merely because you discover another difficult engineering blocker. Diagnose, implement, build, deploy, test and continue.

## PHASE 0 — RECONCILE THE NEW BASELINE

Read completely:

- ./pwn-cam-final-current-state.md
- ./pwn-cam-final-implementation-plan.md
- ./pwn-cam-final-run-ledger.md
- ./pwn-cam-final.md

The new runtime-overlay addendum takes precedence over obsolete instructions involving kernel #9 and modified Samsung DTBO deployment.

Inspect commits a9042d1b and 57321e41, plus all newer commits.

Fetch main and the feature branch. Inspect camera-specific differences and reconcile any newer relevant implementations. Preserve concurrent Nuxel subsystem development.

Latest reported physical state:

- Kernel 4.14.253-g73727632c863-dirty #13.
- Image hash prefix 82002a4f.
- BOOT hash prefix 7565422b.
- Original Samsung base DTB abc9d45d.
- Original Samsung DTBO de3bc025.
- CONFIG_OF_OVERLAY=y.
- CONFIG_VIDEO_EXYNOS_FIMC_IS2=n.
- Runtime camera overlay successfully applied.
- Three native CSIS receivers bound.
- Native I2C transactions initiated.
- Sensor chip-ID reads fail.
- No physical camera frames verified.

Revalidate these observations live.

Use the existing configured SSH connection to root@10.11.12.99.

Coordinate with other active Nuxel development sessions before modifying shared kernel or hardware resources.

## PHASE 1 — NO MORE UNNECESSARY TWRP FLASHES

The runtime overlay architecture is now our primary strategy.

Do not repeat the historical Samsung DTBO experiments. Preserve the original Samsung DTB and DTBO.

Audit:

- s10-dt-overlay.c
- mk_runtime_overlay.py
- nuxel-camera-v4l2.dtso
- exynos9820-csis.c
- s5k-cis.c
- ak7374.c
- s10-isppre-hold.c
- camera_class_stub.c

Verify exact board and baseline FDT identity, phandle resolution, overlay lifecycle, resource ownership, module ABI, error handling and rollback.

The shared PHY MMIO mapping must not permit conflicting register writes or unsafe resource ownership.

Prefer compatible loadable module and runtime overlay updates through SSH.

Do not remove an active overlay while consumers remain bound.

Only request another TWRP session if a proven built-in kernel requirement makes it unavoidable. Prepare exact qualified artifacts, verified backups and an owner-approved recovery plan first.

## PHASE 2 — MAKE THE REAR-MAIN SENSOR RESPOND

This is the immediate critical path.

Current failures:

- S5K2L4 at 0-0010: NO ACK.
- S5K3P9 at 1-002d: NO ACK.
- S5K3J1 at 2-0010: NO ACK.
- S5K3M3 at 6-002d: TX timeout.

The previous session already corrected adapter on_i2c pinctrl selection. Adding a 26 MHz MCLK rate request and the rear-main AF rail did not resolve the failures.

Prioritize S5K2L4.

Reconstruct the exact Samsung vendor sensor power-on sequence from the pinned kernel source.

Compare every step with the native implementation:

- CCF/CAL VCLK parent and enable state.
- CIS_CLK0 and its parent mux.
- Physical sensor MCLK pin configuration.
- Actual 26 MHz clock delivery.
- Required regulator voltages and ordering.
- Sensor core and retention supplies.
- AF and OIS supplies.
- VDD_VM_2.8V_OIS.
- VDDD_1.8V_OIS.
- Reset GPIO polarity and timing.
- Sensor MCLK pinctrl.
- Adapter I2C pinctrl.
- Required stabilization delays.
- Runtime PM dependencies.
- Shared resource ownership.

Do not assume successful clk_set_rate means the physical sensor receives a clock.

Instrument the clock and power sequence with useful bounded diagnostics.

Do not blindly toggle GPIOs, guess voltages, write arbitrary registers or scan private devices.

Implement evidence-based fixes, compile matching modules, deploy safely and repeat until the actual sensor model and revision are read successfully.

Then resolve the remaining sensors, including the 3M3 subcamera mux and native 4HA support.

## PHASE 3 — PENGUIN FIRST LIGHT

Once the first sensor responds:

1. Verify native V4L2 subdevice registration.
2. Verify media graph topology.
3. Verify sensor-to-CSIS endpoint negotiation.
4. Configure a supported low-resolution RAW10 mode.
5. Obtain genuine physical DMA frame completion.
6. Verify DQBUF, bytesused, stride, packing and timestamps.
7. Decode the actual Bayer image.
8. Test dark, bright and moving physical targets.
9. Capture at least 300 consecutive frames.
10. Verify sustained streaming without kernel faults.

Resolve every IRQ, DMA, SysMMU, format or streaming failure at its actual root cause.

Repeat for all physical sensors.

Implement supported autofocus, exposure, gain, white balance, OIS, flash, orientation and camera switching.

Do not falsely advertise unsupported sensor capabilities.

## PHASE 4 — NATIVE LIBCAMERA AND SOFTWARE ISP

Complete a production native camera pipeline.

Implement or integrate the required libcamera pipeline handler and software ISP for the actual Exynos9820 media graph.

Verify:

- RAW10 unpacking.
- Bayer demosaicing.
- Black-level correction.
- Color correction.
- Automatic exposure.
- Automatic white balance.
- Autofocus.
- Sensor-specific tuning.
- Rotation and mirroring.
- RGB/NV12/I420 conversion.
- Accurate frame timestamps.
- Bounded buffering.
- Sustainable CPU, memory and thermal behavior.

Prioritize correct physical images before GPU or zero-copy optimization.

Expose genuine camera sources through PipeWire and standard camera portal interfaces.

Enforce separate camera and microphone permissions, privacy indicators, revocation and cleanup.

Do not expose private vendor MFC/FIMC nodes as cameras.

## PHASE 5 — FIX SOFTWARE / FLATHUB HTTP 401

Perform this work in parallel with hardware bring-up wherever possible.

The owner attempted to install GNOME Camera through Software and received HTTP 401.

Investigate the actual cause.

Capture:

- GNOME Software logs.
- Flatpak logs.
- Exact failing endpoint.
- System and user remote configuration.
- AppStream and OSTree access.
- Proxy and authenticator configuration.
- Clock and TLS state.
- Relevant desktop-session permissions.

Redact credentials and tokens.

Determine whether the problem originates from the remote, authentication, proxy, Software integration or persistent Nuxel provisioning.

Repair the actual root cause.

Do not disable TLS verification, GPG verification or security controls.

Verify Flatpak access from the actual desktop user account and through the Software application.

Install GNOME Snapshot, org.gnome.Snapshot, through the Software UI. Verify the available AArch64 application reference and dependencies.

A CLI installation alone is not sufficient evidence that Software works.

Confirm:

- Successful installation through Software.
- Correct desktop launcher.
- Correct application icon.
- Visibility in the Nuxel application drawer.
- Successful launch by tapping its icon.
- Persistent availability after reboot.

Add any required persistent provisioning, launcher integration and regression tests to the feature branch.

## PHASE 6 — REMOVE STALE GNOME CALLS ICONS

Inspect the actual application drawer registry, desktop files, package ownership, Flatpak exports and launcher caches.

Remove obsolete GNOME Calls launcher entries.

Prevent them from reappearing after reboot, image rebuild or application registry refresh.

Do not remove or damage:

- Nuxel Phone.
- nuxel-radiod.
- Native modem functionality.
- Required oFono compatibility components.
- Shared audio services.

Verify that Nuxel Phone remains visible and functional.

## PHASE 7 — COMPLETE NUXEL CAMERA

Prepare the existing Nuxel Camera application for the real physical camera provider.

Implement and verify:

- Live preview.
- Front/rear camera switching.
- Supported lens selection.
- Photo capture.
- Video recording.
- Microphone recording.
- Recording duration indicator.
- Focus and exposure controls where supported.
- Orientation handling.
- Correct permission prompts.
- Privacy indicators.
- Gallery integration.
- Media persistence.
- Graceful errors.
- Clean camera release when closed.

Use the real native camera pipeline.

Never substitute synthetic frames, static images or a webcam for the integrated cameras.

## PHASE 8 — REAL DUAL-APPLICATION ACCEPTANCE

Once the native pipeline is ready, notify the owner:

OWNER_ACTION_REQUIRED: PENGUIN_CAMERA_PHYSICAL_TEST_READY

Coordinate physical testing with the owner using a neutral chart and non-private audio.

Test Nuxel Camera and GNOME Snapshot independently.

For each application:

- Open from the application drawer.
- Verify live physical preview.
- Verify front and rear camera selection.
- Capture actual photographs.
- Record at least 30 seconds of video.
- Include moving physical targets.
- Include an audible test signal with microphone permission.
- Stop and save recording.
- Open the saved photograph.
- Play the saved video.

Inspect resulting files using ffprobe and actual decoding.

Verify real changing video frames, correct duration, non-silent audio, audio/video synchronization, resolution, orientation and media persistence.

If the installed Snapshot version lacks microphone recording support, verify that limitation and additionally install and qualify an independent GTK Flatpak camera application that supports audio recording.

Do not claim silent video is a successful audio/video recording.

Test camera and microphone permission denial and revocation.

Do not publish private test photographs or recordings.

## PHASE 9 — MAKE EVERYTHING PERSISTENT

Implement production-safe runtime overlay and camera module startup.

Requirements:

- Exact supported board and kernel identity.
- Correct firmware and module dependencies.
- Idempotent overlay application.
- Correct service ordering.
- Safe failure behavior.
- No boot dependency on successful camera initialization.
- No duplicate camera nodes.
- No stale readiness status.
- No unauthorized camera activation.
- Clean suspend/resume.
- Clean shutdown.
- Recovery and rollback.

Ensure the Software repair, GNOME Snapshot installation, application icons and stale Calls cleanup also persist.

Perform controlled reboot testing with owner coordination.

After reboot, launch both camera applications normally and repeat actual photo and video capture.

## PHASE 10 — FULL NUXEL REGRESSION QUALIFICATION

Preserve and verify:

- GPU acceleration and zero-copy rendering.
- Accelerometer and gyroscope.
- Automatic rotation.
- NFC.
- GNSS.
- Fingerprint integration.
- USB-C.
- Bluetooth.
- Wi-Fi and mobile networking.
- Telephony.
- Speaker, microphone and existing audio paths.
- Charging.
- Boot performance.
- Lockscreen and privacy behavior.

Do not regress unrelated subsystems.

Perform repeated camera launches, lens switches, recording sessions, suspend/resume and sustained capture tests.

Monitor memory, file descriptors, temperature, CPU usage, kernel warnings and service failures.

## PHASE 11 — FINALIZE PR #126

Commit all verified implementations, fixes, tests and persistent integrations to cs/pwn-cam-final.

Update:

- pwn-cam-final-current-state.md
- pwn-cam-final-implementation-plan.md
- pwn-cam-final-run-ledger.md

Record exact source commits, build provenance, module ABI, deployment results, failed attempts, corrected root causes and physical acceptance evidence.

Push all changes to the existing PR.

Do not merge the PR, create a release tag or bump the Nuxel version without separate authorization.

## FINAL EXECUTION CONTRACT

Continue through engineering blockers.

Do not stop after compilation.

Do not stop after sensor enumeration.

Do not stop after chip-ID recognition.

Do not stop after first light.

Do not stop after one photograph.

Do not stop after silent video.

Do not stop after installing GNOME Snapshot.

Do not stop before reboot persistence.

Request owner intervention only when genuinely necessary, with precise instructions. Complete all independent engineering work while awaiting physical action.

Only declare CAMERA_FULLY_FUNCTIONAL when all required physical, application, privacy, persistence and regression acceptance gates pass.

GO GO GO.

OPERATION PENGUIN VISION — ULTRA BAM FIRST LIGHT.

MAKE THE PENGUIN SEE.
fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
find original firmware stuff in ~/x/nuxel/packs use anything if needed
if you need to flash it again you are authorized to reboot into TWRP and do so do not stop until the first frame is made with the camera please and video
