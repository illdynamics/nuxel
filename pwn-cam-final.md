# OPERATION PENGUIN VISION — FINAL BOSS ULTRA BAM

## MISSION: CAMERA_FULLY_FUNCTIONAL

Repository: `illdynamics/nuxel`

Branch: `cs/pwn-cam-final`

Worktree: `~/x/nuxel-cam-final`

Pull request: #126

Starting commit: `7dda5644bb2b12840624d8937e963d5d9a9aa17e`

Target: Samsung Galaxy S10+ SM-G975F, beyond2lte, Exynos9820, hardware revision 26.

Your mission is to finish the entire native Nuxel camera implementation, from the current kernel and device-tree preparation state to genuinely functional physical cameras, photographs, video recording with synchronized microphone audio, standard Linux camera application compatibility and persistent functionality after reboot.

Zero Android userspace dependencies. No libhybris. No Android Camera HAL. No fake frames. No half-finished implementation.

**Do not end this session merely because you discover another engineering blocker. Diagnose, implement, build, deploy, test and continue.**

## PHASE 0 — CONTINUE FROM THE ACTUAL CURRENT STATE

Read completely:

- `./pwn-cam-final-current-state.md`
- `./pwn-cam-final-implementation-plan.md`
- `./pwn-cam-final-run-ledger.md`
- Relevant camera architecture, recovery and implementation documentation.

Inspect these latest commits:

- `abdb93d6`
- `9330228e`
- `f6dc4feb`
- `7dda5644`

Fetch the current branch and inspect its state without discarding local work.

The latest measured state is:

- Running kernel: `4.14.253-gf7194c1d15ed-dirty #5`.
- Running kernel lacks CONFIG_MEDIA_CONTROLLER.
- Camera-enabled kernel #7 previously booted successfully but is no longer running.
- Camera-enabled kernel #9 has been compiled but not flashed.
- Kernel #9 Image SHA256: `14092ead87fc8fcfd89845611187582495c58d79f767b4acfed4f913ef4f0644`.
- Camera build tree: `/root/usbc-kernel-candidate`.
- Native camera modules compiled successfully.
- Updated S5K sensor and AK7374 pinctrl changes compiled against #9.
- 54 offline camera tests passed in the previous session.
- Native sensor binding and physical frame capture have not yet been achieved.

Revalidate every relevant live assumption before proceeding.

Use the existing configured ZeroTier SSH connection to Nuxel at `root@10.11.12.99` and the existing SSH identity.

Original Samsung firmware resources are available under `~/x/nuxel/packs`.

The Windows-looking hostname is intentional spoofing.

Coordinate with other active Nuxel development sessions. Establish exclusive ownership of boot-critical deployment during this operation.

Do not overwrite another session's kernel improvements.

## PHASE 1 — FINISH THE EXYNOS9820 CLOCK ARCHITECTURE

This is the immediate critical-path engineering blocker.

Inspect:

- `drivers/s10-camera-v4l2/exynos9820-csis.c`
- `drivers/s10-camera-v4l2/s5k-cis.c`
- `drivers/s10-camera-v4l2/ak7374.c`
- `drivers/s10-camera-v4l2/s10-isppre-hold.c`
- `kernel/s10plus/dts/nuxel-camera-v4l2.dtso`

The staged DT currently references an unimplemented clock provider:

`samsung,exynos9820-isppre-clock-test`

It also references `exynos_dm` as a clock provider, which is incorrect.

Resolve this properly using the exact downstream Samsung Exynos9820 clock controller implementation.

The previous session identified:

- CIS_CLK0–4: IDs 157–161.
- MUX_CIS_CLK0–4: IDs 151–155.
- GATE_IS_ISPPRE_CSIS0–3: IDs 381–384.
- UMUX_CLKCMU_ISPPRE_BUS: ID 380.

These are source-derived candidates, not permission to assume the complete mapping.

Verify actual clock IDs, provider support, parent relationships, frequency capabilities and enable sequencing against the pinned kernel source.

Implement genuine clock integration for:

- Sensor MCLK.
- CSIS functional clocks.
- DMA clocks.
- MMU clocks.
- Bus clocks.
- ISPPRE power-domain dependencies.

Inspect the CSIS driver's existing `clk_set_rate()` behavior and old-rate restoration. Ensure the real provider supports the requested operation and that shared clocks cannot be incorrectly changed while another consumer is active.

If the downstream CMU does not expose a required clock, implement the missing native kernel integration correctly rather than introducing a dummy clock.

Remove all nonfunctional placeholder clock references.

Add regression tests that reject unresolved clock providers and invalid clock specifiers.

## PHASE 2 — COMPLETE THE PHYSICAL HARDWARE CONTRACT

Cross-check every native camera resource against the exact beyond2lte rev26 board, live flattened device tree and original Samsung kernel source.

Validate:

- CSIS register windows.
- DMA register windows.
- DMA-top resources.
- Interrupt numbers and trigger types.
- MIPI PHY register ranges.
- PHY reset bits.
- PMU offsets.
- CSI lane configuration.
- PHY settle timing.
- DMA addressing and SysMMU ownership.
- Power domains.
- Runtime PM sequencing.
- Shared resource lifetime.

The current CSIS mapping originated partly from a beyond1lte reference. Do not assume it is correct for beyond2lte.

The verified standard Linux I2C clients are:

| Sensor | Role | Live I2C client |
|---|---|---|
| S5K2L4 | Rear main | 0-0010 |
| S5K3M3 | Rear telephoto | 6-002d |
| S5K3P9 | Rear ultrawide | 1-002d |
| S5K3J1 | Front main | 2-0010 |
| S5K4HA | Front auxiliary/depth | 6-0010 |

Do not revisit the disproven proprietary FIMC-exclusive I2C hypothesis.

Preserve the correct 7-bit addresses and exact existing device-tree child names.

Complete:

- Active-low reset handling.
- Sensor-specific regulator sequencing.
- 2L4 retention voltage of 1,025,000 uV.
- Conditional regulators.
- AF and OIS power supplies.
- AK7374 integration.
- Shared regulator reference counting.
- Shared MCLK arbitration.
- Subcamera GPIO mux ownership.
- Correct sensor MCLK pinctrl states.
- Correct adapter I2C on/off pinctrl states.
- Error unwinding and safe power-off.

The previous pinctrl patch compiled successfully, but compilation does not prove that both independent pinctrl responsibilities are handled correctly.

Audit and repair `camera-i2c-handoff.py`: its parent-adapter pinctrl validation must match the actual verified hardware and driver contract. Do not simply weaken the validation to produce a PASS.

The 3P9 link frequency is now corrected to 1,027,000,000 Hz, corresponding to 2054 Mbps per lane.

Resolve the remaining mode-specific PLL and MIPI timing questions for all sensors, including the 2L4 discrepancy between the native table and vendor full-resolution mode.

Implement native 4HA support from the exact sensor specification and pinned vendor source. Establish its actual auxiliary imaging and depth capabilities without falsely advertising IR or fabricated depth data.

## PHASE 3 — BUILD THE UNIFIED FINAL CAMERA KERNEL

Do not blindly flash the existing #9 Image.

Use it as a proven build baseline, reconcile it with the latest working Nuxel kernel improvements and include all new camera changes.

Preserve:

- GPU acceleration and zero-copy presentation.
- SSP accelerometer and gyroscope.
- Automatic screen rotation.
- USB-C functionality.
- NFC.
- Telephony and modem.
- All existing audio paths.
- GNSS.
- Fingerprint integration and existing security services.
- Boot performance optimizations.

Verify actual kernel provenance rather than assuming these features are present because a version string matches.

Ensure the required effective configuration includes:

- CONFIG_MEDIA_CONTROLLER
- CONFIG_VIDEO_V4L2_SUBDEV_API
- CONFIG_V4L2_FWNODE
- CONFIG_VIDEOBUF2_DMA_CONTIG
- CONFIG_VIDEO_S10_CAMERA
- CONFIG_MULTIPLEXER
- CONFIG_MUX_GPIO

Retain existing built-in dependencies where appropriate.

Build the complete Image and matching modules from the same source/configuration.

Run full modpost, verify dependency metadata, Module.symvers, symbol CRCs and module ABI. Matching vermagic alone is insufficient.

Package the exact sensor firmware tables and all camera dependencies.

Create a uniquely identifiable kernel build so that future development sessions cannot confuse #5, #7 and #9.

Keep verified rollback copies of all current known-good artifacts.

## PHASE 4 — ELIMINATE DEVICE-TREE AND BOOTLOADER BLOCKERS

The previous session established that the camera overlay requires the merged vendor board tree. Applying it directly to the base DTB fails because board-specific regulator symbols are missing.

The original bootloader DTBO entry 9 itself contains root-target fragments. Therefore, the presence of `target-path = "/"` is not sufficient to explain the historical boot failure.

Determine the real composition problem.

Validate:

- Exact active rev26 entry[9].
- Boot-appended DTB.
- Original base DTB.
- Original DT_TABLE metadata.
- All phandle references.
- All local and external fixups.
- Regulator and clock providers.
- Endpoint reciprocity.
- Vendor/native driver exclusivity.
- Preservation of unrelated DTBO entries.

Critically, do not assume that successfully reapplying the vendor overlay to a camera-modified tree preserves the camera configuration.

Inspect the final effective tree AFTER all overlays have been applied.

Verify that:

- Native CIS compatibles remain active.
- Native sensor nodes remain enabled where qualified.
- Conflicting FIMC nodes remain disabled.
- No vendor overlay restores conflicting ownership.
- No duplicate I2C clients exist.
- No unrelated subsystem is modified.
- All required supplies, clocks and pinctrl states resolve.

Prioritize rear-main 2L4 first light.

Prepare the complete camera topology wherever safe, but keep unqualified resources inactive until their hardware contract is proven.

Investigate supported reversible runtime activation or deferred driver binding so that further sensor qualification can be performed without repeated recovery sessions. Do not improvise unsafe live device-tree mutations.

Run all applicable existing DT, semantic-difference, release, artifact-trust and negative regression gates.

A passing dtc/fdtoverlay operation is not sufficient proof of Samsung S-Boot compatibility.

## PHASE 5 — FINAL PLANNED TWRP SESSION

I want this to be the final planned recovery session.

Do not ask me to enter TWRP prematurely.

Before requesting it, complete all independent source, kernel, module, device-tree, packaging and userspace preparation.

Prepare:

1. Final qualified camera-enabled BOOT candidate.
2. Minimal compatible camera DT activation.
3. Exact artifact hashes and manifests.
4. Verified current partition mapping.
5. Owner-authorized signed release artifacts.
6. Off-device verified rollback backups.
7. Recovery and failure-diagnostic procedure.
8. Complete matching module deployment.
9. Camera firmware and userspace dependencies.
10. Preflash gate report.

Prefer the minimum boot-critical changes.

Keep the known-good base DTB unchanged.

Never flash the historical broken merged base DTB or no-op DTBO.

Evaluate whether a single BOOT artifact with a correctly composed appended DTB is sufficient, or whether independently qualified DTBO changes are required.

Choose the safest validated approach, not simply the approach that writes the fewest partitions.

If separate BOOT and DT qualification stages are necessary, do not combine unqualified changes merely to satisfy the one-session target.

Only when all applicable gates pass, explicitly request:

**OWNER_ACTION_REQUIRED: ENTER_TWRP_FOR_FINAL_PLANNED_CAMERA_DEPLOYMENT**

Perform only the owner-authorized deployment using the existing recovery procedure.

Verify actual partition readback, not an empty-input hash.

Reboot into Nuxel.

Verify:

- Exact new kernel identity.
- SSH connectivity.
- Effective active device tree.
- Correct module ABI.
- Native camera driver binding.
- No vendor/native ownership conflicts.
- No kernel panic, IOMMU faults or unexpected failed services.
- Existing Nuxel functionality.

If boot fails, restore the verified known-good state and investigate the root cause before another attempt.

After successful activation, prioritize all remaining fixes through SSH, loadable modules and userspace deployment.

## PHASE 6 — PENGUIN FIRST LIGHT

Obtain the first genuine physical frame from the rear-main S5K2L4 camera.

Verify the chain in this order:

1. Sensor regulator activation.
2. Correct MCLK.
3. Successful sensor reset sequence.
4. Valid physical chip ID.
5. Native I2C communication.
6. Sensor firmware and mode programming.
7. Correct V4L2 media graph.
8. Native CSIS streaming.
9. MIPI frame reception.
10. DMA and IRQ completion.
11. Successful physical DQBUF.
12. Valid RAW10 Bayer data.
13. Changing optical scene.

Start with a supported low-resolution mode and bounded capture.

Do not replay the historical vendor FIMC STREAMON sequence that caused a watchdog panic.

Capture dark, bright and moving test scenes with owner consent.

Prove that frame content changes according to the actual physical scene.

Record frame sequence numbers, bytes used, timestamps, dimensions and DMA statistics.

A loaded driver, registered video node or all-zero buffer is NOT first light.

When first light is achieved, record:

**PENGUIN_FIRST_LIGHT_VERIFIED**

Then immediately continue.

## PHASE 7 — QUALIFY EVERY INTEGRATED CAMERA

Independently bring up:

- S5K2L4 rear main.
- S5K3M3 rear telephoto.
- S5K3P9 rear ultrawide.
- S5K3J1 front main.
- S5K4HA front auxiliary/depth.

Complete physical frame capture, mode negotiation and supported camera controls.

Implement and verify safe lens switching, autofocus, exposure, gain, flash, torch, OIS and dual aperture where physically supported.

Implement appropriate auxiliary camera integration according to its actual hardware role.

No simultaneous operation of resources that cannot safely be shared.

No advertising unverified camera capabilities.

## PHASE 8 — COMPLETE THE NATIVE LINUX ISP

Install or build a compatible native libcamera stack.

Implement or adapt the required Exynos9820 pipeline handler and software ISP.

Complete:

- RAW10 unpacking.
- Bayer demosaicing.
- Black-level correction.
- Camera calibration.
- Automatic exposure.
- Automatic white balance.
- Autofocus.
- Color correction.
- Orientation and mirroring.
- NV12, RGB or other supported application formats.
- Reliable timestamps.
- Stable resolution and frame-rate negotiation.

Obtain usable, correctly colored physical camera preview.

Prioritize correctness before optimizing.

After correctness, optimize with GPU processing and DMA-BUF where supported.

Avoid unnecessary CPU copies and excessive thermal load.

Verify sustained 720p and 1080p operation where the hardware and selected modes genuinely support it.

Do not claim unsupported performance.

## PHASE 9 — COMPLETE PIPEWIRE AND CAMERA PORTAL INTEGRATION

Implement a production native camera provider using the qualified V4L2/libcamera graph.

Publish proper PipeWire Video/Source nodes with stable per-camera identifiers.

Do not globally re-enable unsafe enumeration of Samsung private MFC/FIMC video nodes.

Keep existing audio policy working.

Implement standards-compliant XDG camera portal access using the actual installed portal API.

Complete:

- Per-application camera authorization.
- Separate microphone authorization.
- Global camera privacy toggle.
- Permission revocation during capture.
- Recording indicators.
- Restricted PipeWire connections.
- Client cleanup.
- Lock/unlock behavior.
- Suspend/resume behavior.
- Service restart recovery.

Never grant broad device access merely to make a Flatpak application work.

Never mark camera capture as verified simply because a service is running.

Actual physical camera readiness must drive the status and application UI.

## PHASE 10 — FINISH NUXEL CAMERA

Complete both existing applications:

1. Native GTK4 Nuxel Camera.
2. Nuxel Camera Gallery PWA.

Both must support genuine:

- Live camera preview.
- Taking photographs.
- Rear/front camera switching.
- Supported lens selection.
- Autofocus.
- Resolution selection.
- Video recording.
- Simultaneous microphone audio.
- Recording timer.
- Gallery thumbnails.
- Video playback with sound.
- Photo and video persistence.
- Supported flash and torch controls.
- Proper error reporting.

Use the existing Nuxel media-storage architecture.

Implement reliable recording finalization, bounded memory consumption, free-space handling and atomic file persistence.

Ensure no stale camera privacy or permission state survives application restart.

Integrate the camera functionality with Nuxel Settings and Hardware Inspector.

Do not create a second incompatible camera backend merely to work around an application issue.

## PHASE 11 — INSTALL A STANDARD INDEPENDENT CAMERA APP

Open Nuxel Software in the real graphical phone session.

Find and install GNOME Camera / Snapshot:

Application ID: `org.gnome.Snapshot`

Architecture: AArch64.

Install through the actual Software application using the supported Fedora or Flathub catalogue.

Launch it normally as an unprivileged graphical application.

Prove that it accesses the physical integrated cameras through the standard native Linux camera stack.

Take an actual photograph and record an actual video.

Verify whether the installed version supports microphone audio during video recording.

If Snapshot does not support microphone audio, additionally install an independent standard GTK or Flatpak camera application that does.

The audio-capable application must also be installed through Software.

If the catalogue or installation fails, fix the legitimate Software/Flatpak integration rather than skipping this acceptance requirement.

Do not modify the independent application merely to fake interoperability.

## PHASE 12 — OWNER INTERACTIVE TEST ROUND

When the camera implementation is genuinely ready, prepare the phone for my physical acceptance tests.

Request:

**OWNER_ACTION_REQUIRED: CAMERA_PHOTO_VIDEO_AUDIO_ACCEPTANCE**

Walk me through testing:

- Nuxel Camera GTK.
- Nuxel Camera Gallery PWA.
- GNOME Camera / independent audio-capable GTK or Flatpak application.

For each required application:

1. Open a real rear-camera preview.
2. Take a photograph.
3. Record a 30–60 second video with microphone audio.
4. Switch to the front camera.
5. Take another photograph.
6. Record another video with microphone audio.
7. Open the saved photographs.
8. Play the recorded videos with audio.

Additionally test all supported rear lenses and the auxiliary camera's appropriate functionality.

Use an owner-approved neutral spoken phrase and visible clap to verify synchronization.

Validate photos using actual image decoding.

Validate videos using ffprobe and full ffmpeg decoding.

Prove:

- Genuine physical video.
- Genuine simultaneous microphone audio.
- Intelligible speech.
- No unexpected robotic audio or gaps.
- Correct dimensions and frame timestamps.
- Correct video orientation.
- Nonblack, nonstatic scene.
- Correct A/V synchronization, target maximum 100 ms offset.
- Successful ordinary graphical playback.
- Persistence after reboot.

Keep all private test media off GitHub.

## PHASE 13 — ENDURANCE, PERSISTENCE AND REGRESSION TESTING

Execute:

- 20 camera open/close cycles.
- 20 camera switches.
- Repeated photo captures.
- Five video recording start/stop cycles.
- Ten minutes of sustained preview.
- Five minutes of sustained video and audio recording.
- Camera privacy toggle while streaming.
- Permission revocation.
- Competing camera clients.
- Lock/unlock.
- Suspend/resume.
- Application termination and restart.
- Three successful normal reboots.

Verify no:

- Kernel panic.
- IOMMU faults.
- Stuck tasks.
- DMA leaks.
- File descriptor leaks.
- Clock or regulator leaks.
- Corrupted recordings.
- Stale PipeWire nodes.
- Unrelated Nuxel regressions.

Verify the existing GPU, display, touch, networking, sensors, orientation, NFC, fingerprint, USB-C and audio functionality remains healthy.

Repair failures and repeat the relevant tests.

Do not stop after documenting a reproducible engineering problem.

## PHASE 14 — FINALIZE THE IMPLEMENTATION

Make every successful change reproducible from clean source.

Integrate the drivers, kernel configuration, device tree, camera firmware generation, package dependencies, application improvements, services and privacy policy into the normal Nuxel deployment process.

Do not rely on temporary SSH patches or manually copied files as the final implementation.

Update:

- `pwn-cam-final-current-state.md`
- `pwn-cam-final-run-ledger.md`
- `pwn-cam-final-implementation-plan.md`
- Relevant camera documentation and hardware status pages.
- Build and deployment instructions.
- Recovery instructions.

Record an exact physical acceptance matrix.

Commit all camera-specific changes and push to `cs/pwn-cam-final`.

Update PR #126 with measured results.

Leave the PR unmerged for owner review.

Do not arbitrarily bump the version or create release tags.

## ABSOLUTE EXECUTION RULES

Do not stop at:

- Source implementation.
- Compilation.
- Successful flashing.
- Successful boot.
- Module loading.
- Native sensor binding.
- First light.
- Live preview.
- One functioning camera.
- One successful photo.
- Silent video.
- A newly discovered actionable engineering blocker.

Continue through every layer.

If a physical action or explicit boot-critical authorization is required from me, finish all independent safe work first, then request the precise necessary action.

If a genuinely external blocker makes further safe progress impossible, report the exact evidence and remaining dependency. Never fabricate a PASS or bypass safety and security requirements.

The only successful final state is:

# CAMERA_FULLY_FUNCTIONAL

Native Linux camera hardware.

All integrated cameras qualified.

Real Nuxel Camera preview.

Real photographs.

Real videos.

Real synchronized microphone audio.

Independent GTK/Flatpak camera compatibility.

Working camera permissions and privacy.

Persistent functionality after reboot.

Zero Android userspace dependencies.

**PENGUIN VISION — ULTRA MEGA BAM.**

**LET'S GOOOOOOOOOOOO.**

fallback pin to get lockscreen unlocked is 3838
please connect to nuxel over SSH over zerotier via ssh root@10.11.12.99 using key ~wicked/.ssh/wicked_wqn_id_rsa
ignore the fact the host might look like windows thats spoofing.
find original firmware stuff in ~/x/nuxel/packs use anything if needed
if you need to flash it again you are authorized to reboot into TWRP and do so do not stop until the first frame is made with the camera please and video

we are in TWRP right now so first fix that flash that is needed where we are left off from previous run

if we are in TWRP again after reboot that means it did NOT work the flash and it bootloops/crashes, so you reinvestigate what happened and then you will fix it and reflash and reboot again until we are into nuxel again
