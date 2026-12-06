# NUXEL PERF18D — ZEROCOPY BIZZNIZZ: FULL SEND

## ONE MISSION. ONE OBJECTIVE. FULL PRODUCTION SUCCESS.

Resume the existing PERF18D ZeroCopy Bizznizz mission immediately.

This is an ACTION-ONLY implementation mission. It is not another research mission, planning exercise, feasibility investigation or intermediate checkpoint.

Your sole objective is to finish, deploy, activate and physically verify **Level 4 native hardware-accelerated ZeroCopy graphics on the Samsung Galaxy S10+ running Nuxel**.

We want the full practical performance improvement, targeting approximately 60–100% higher active presentation throughput compared with the previous CPU-mediated presentation path, wherever supported by equivalent measurements, and a substantially smoother physical phone experience.

Do not confuse a target with an achieved measurement.

Do not finish with a working GPU probe, a successful compilation, a short diagnostic, a disabled production service, a software fallback or another recommendation for future work.

The actual physical phone must be running the completed accelerated graphics architecture as its persistent production default.

---

## 00 — EXISTING ENVIRONMENT

Repository:

https://github.com/illdynamics/nuxel

Continue the existing branch:

`cs/perf18d-zerocopy-break-the-wall`

Latest independently audited remote commit:

`c4340473b998dfee5d7445ae0d5fd674b4bc29d6`

Local repository:

`/Users/wicked/x/nuxel`

Device:

- Samsung Galaxy S10+ beyond2lte
- Exynos 9820
- Mali-G76 MC12
- Samsung DECON/DPU20/DPP
- Current reported kernel: `4.14.253-g73727632c863-dirty #5`
- Native Fedora ARM64 Nuxel environment
- Zero Android userspace dependencies

SSH:

`root@10.11.12.99`

SSH key:

`~/.ssh/wicked_wqn_id_rsa`

Verify the existing trusted SSH host key.

The phone is currently booted into Nuxel, NOT TWRP.

The current reported recovery graphics configuration is Pixman/headless Phoc with nuxel-wl-fb as display owner.

Do not assume the previous session's runtime state still exists. Obtain fresh evidence.

Preserve all existing user notes, unrelated untracked Markdown files, status files, local changes and previous engineering evidence.

Do not reset, clean or recreate the repository or start another feature branch.

---

## 01 — EXPLICIT OWNER AUTHORIZATION

The owner authorizes you to carry out all necessary engineering actions within this graphics mission, including:

- Live SSH diagnostics.
- Source modifications.
- Mesa/Panfrost/kbase userspace changes.
- wlroots modifications.
- Phoc modifications.
- WebKitGTK graphics compatibility modifications.
- Native DECON backend integration.
- DMA-BUF allocator improvements.
- Kernel graphics/display driver modifications where demonstrated necessary.
- Native ARM64 compilation.
- Rebuilding necessary graphics libraries.
- Systemd service modifications.
- Controlled live service restarts.
- Production graphics backend activation.
- Removing the graphics-safe latch during guarded candidate testing.
- Controlled reboot operations.
- Recovery through TWRP.
- Rebuilding and reflashing the BOOT image when required.
- Restoring verified backups and deploying corrected candidates.
- Repeated evidence-driven recovery and qualification attempts.
- Git commits and pushes to the existing branch.
- Creation or updating of the final PR.

Do not repeatedly request authorization for these already authorized operations.

You are authorized to proceed now.

This authorization does not extend to destructive storage operations, device wiping, unrelated firmware, bootloader modifications, EFS, RADIO, partition table changes, recovery partition replacement or unnecessary DTB/DTBO modifications.

Do not weaken security, disable watchdogs, disable panic reporting or bypass the lockscreen to make a broken graphics candidate appear functional.

---

## 02 — MANDATORY WHITE-SCREEN AND TWRP AGREEMENT

The owner has identified a recurring physical failure signature:

**Previous failed candidates produced a white screen after boot, sometimes with the three bottom navigation buttons still visible. When rebooting from these defective states, the spinning Nuxel penguin became approximately 50% dimmer than normal, followed by a bootloop.**

Treat this observation as a critical diagnostic clue.

Do not dismiss it as cosmetic.

Investigate the relationship between:

- Compositor surface content.
- White Home/WebKit surfaces.
- Boot splash ownership.
- Framebuffer ownership.
- DECON window commits.
- Display controller initialization.
- Backlight brightness.
- Actual brightness.
- Maximum brightness.
- Panel power state.
- Framebuffer blanking.
- Display handover.
- Lock/wake generations.
- Presenter initialization.
- Modem initialization concurrency.
- Watchdog and kernel panic evidence.

Do not assume the brightness reduction itself causes the bootloop. Establish the causal sequence.

### ABSOLUTE PRE-REBOOT RULE

Before every planned normal reboot following graphics modifications:

1. Verify the currently running graphics backend.
2. Verify that the Home screen or legitimate lockscreen renders correctly.
3. Verify that the physical panel is NOT white.
4. Verify that the panel is NOT unexpectedly dimmed.
5. Verify the correct brightness and panel power state.
6. Verify that the three navigation buttons are not the only rendered content.
7. Verify visible application content.
8. Verify touch responsiveness and navigation.
9. Verify the compositor is not silently using Pixman.
10. Verify the active presenter is the intended candidate.
11. Verify that fresh presentation completions are occurring during active rendering.
12. Verify that no fatal GPU or display errors are accumulating.
13. Verify exclusive ownership of the display.
14. Verify that no unexpected restart or panic condition is present.
15. Confirm that the independent rollback mechanism is armed and usable.

A valid screenshot file, successful SSH connection, backlight value or healthy systemd status alone is not sufficient proof that the physical panel displays correctly.

Inspect actual screenshot content and use physical owner confirmation where necessary to distinguish a compositor screenshot from the real panel.

If the screen is white, unexpectedly dim, frozen, corrupt or missing Home/lockscreen content:

**DO NOT REBOOT THE BROKEN LIVE CANDIDATE.**

Investigate and fix it while SSH access and live diagnostic evidence remain available.

Restore the display to a verified healthy state first.

### TWRP RECOVERY AGREEMENT

We are NOT starting in TWRP.

However, if you initiate a normal reboot and the owner subsequently restores the device into TWRP, or the device unexpectedly returns to TWRP, this means:

**THE CANDIDATE FAILED.**

A normal Nuxel boot followed by a white screen, broken lockscreen or unusable GUI also constitutes failure.

If the device returns to TWRP:

1. Detect it through USB ADB.
2. Do not interpret recovery availability as normal boot success.
3. Collect available last_kmsg, pstore/ramoops and recovery evidence before overwriting it.
4. Identify the first actual exception or failure.
5. Compare against the known-good BOOT and userspace generation.
6. Determine whether the failure is kernel-side, userspace-side or a service-ordering issue.
7. Repair the actual root cause.
8. Rebuild the corrected components.
9. Repack and reflash the corrected BOOT image when the fix requires it.
10. Restore or repair the appropriate userspace artifacts through the established recovery procedure.
11. Verify every written artifact against its intended checksum.
12. Request another normal Nuxel boot.
13. Monitor boot progress and the physical display again.

If we return to TWRP again, the new candidate has failed again.

Repeat the investigation, correction, build, deployment and recovery cycle until normal Nuxel boot succeeds with the accelerated graphics stack.

Do not blindly reflash an identical failed candidate. Every new attempt must incorporate a justified correction based on evidence.

If recovery integrity becomes uncertain, restore the verified known-good image before further experimentation.

Use a deliberate, evidence-driven recovery loop, not an uncontrolled automatic flashing loop.

A successful recovery to the old CPU/Pixman baseline is necessary when a candidate fails, but is NOT completion of this mission.

Continue fixing the candidate.

---

## 03 — DO NOT REDO COMPLETED WORK

The previous sessions already demonstrated:

- Mali-G76 hardware acceleration through Mesa Panfrost/kbase.
- OpenGL ES 3.2.
- Working `/dev/mali0`.
- Corrected wlroots selection of Mali instead of VGEM.
- DMA-BUF imports.
- DECON DMA-BUF submission.
- DPP hardware scaling.
- 225 completed prototype presentations at approximately 37 FPS.
- A previously reported short peak of approximately 62 FPS.
- Persistent three-buffer allocation.
- Actual GPU drawing and texture sampling.
- Successful pixel verification.
- Persistent GPU render cycles: 100/100.
- Fresh-import GPU render cycles: 100/100.
- Three persistent allocations and 97 reuses.
- Latest additional GPU cycle test: 50/50.
- Native canonical presenter compilation with `-Werror`.
- Canonical GPU build patch reconciliation.
- Latest reported graphics regression suite: 39/39.
- Atomic display ownership infrastructure.
- Damage-aware capture implementation.
- Bounded Wayland event processing.
- Shared DECON UAPI and layout definitions.
- Native DECON backend source implementation.

Verify deployed versions where necessary, but do not spend another session repeating already established standalone feasibility work.

The hardware can perform the required operations.

The remaining mission is to make the integrated production path correct, secure, stable, fast and persistent.

---

## 04 — FIX THE NEW INDEPENDENTLY IDENTIFIED DEFECTS FIRST

The latest GitHub source audit discovered that the previous agent's claim that all defects are resolved and only activation remains is incomplete.

These findings are mandatory action items.

### DEFECT M — NATIVE DECON STILL HAS THE OLD FENCE BUG

Inspect:

`tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c`

The native backend still rejects submissions using:

```c
if (rc < 0 || b->retire < 0 ||
    wd.extra.remained_frames < 1 ||
    (buffer && b->release < 0)) {
```

This contradicts the actual Samsung DECON behavior established during live testing and corrected in commit:

`e68cb762b7fa5160ee9a57426727df82d5585cd3`

The physical command-mode panel can return:

```text
rel_fence = -1
remained_frames = 0
```

on otherwise successful submissions.

Correct the native backend's submission and ownership criteria using the actual installed kernel's DECON UAPI and driver implementation.

Share the validated semantics between the external and native presenters rather than maintaining conflicting implementations.

Do not require an optional release fence when the driver legitimately does not provide one.

Do not equate queue-depth telemetry with failed submission.

Do not release or reuse a buffer prematurely.

Verify exactly which completion condition permits releasing the previous front buffer.

Update:

`tests/perf18d/test-native-decon.c`

The current mock supplies a release fence and remained_frames=1. It therefore fails to reproduce the actual problematic Samsung panel behavior.

Add tests for:

- Successful retire-only completion.
- Optional release fence absent.
- remained_frames=0.
- Real ioctl failure.
- Unsignalled fences.
- Fence errors.
- Fence timeout.
- Duplicate or stale completion.
- Black-frame commits.
- Failed replacement preserving the previous front buffer.
- Repeated framebuffer ownership transitions.

Execute the tests, then verify the same behavior on physical hardware.

### DEFECT N — NATIVE BACKEND IS NOT ACTIVATED

Inspect:

`tools/s10plus/a67/nuxel-wayland-gpu-wrapper.sh`

The production wrapper still contains:

```sh
export WLR_BACKENDS=headless,libinput
```

Simply removing the graphics-safe latch and enabling nuxel-zc-present produces the external screencopy architecture, not full native Level 4.

Finish production integration of the committed `nuxel-decon` backend.

Use the proper wlroots backend selection and integrate it with Phoc's actual output discovery, initialization, input handling, mode configuration, rendering, session lifecycle and secure presentation.

The native backend must become the real hardware output backend.

Phoc should ultimately own the DECON output directly.

The final path must not depend on the external screencopy presenter to obtain each display frame.

Preserve CPU and external DMA-BUF presentation as explicit diagnostic/recovery alternatives, not the successful production endpoint.

### DEFECT O — KERNEL FRAMEBUFFER BACKING LIFETIME

Inspect:

`kernel/s10plus/patches/0030-nuxel-decon-persistent-fbdev-backing.patch`

and:

`docs/performance/18d-zerocopy-break-the-wall/04-DECON-FBDEV-LIFETIME.md`

The committed report identifies an actual kernel exception:

```text
ion_mmap
 -> dma_buf_mmap
 -> decon_mmap
 -> fb_mmap
 -> mmap_region
Kernel panic - not syncing: Fatal exception
```

Replacing the original framebuffer backing with a DMA-BUF scanout window can invalidate the memory later used by fbdev mmap/pan during recovery.

Patch 0030 attempts to maintain persistent ownership of the original framebuffer allocation and IOVMM mapping.

The current reported running kernel is still #5.

Determine whether the actual running kernel contains this fix.

Do not assume a committed patch is installed.

Review patch 0030 for correct:

- Allocation lifetime.
- Attachment lifetime.
- IOVMM mapping lifetime.
- Borrowed ownership.
- Reference counting.
- Retirement behavior.
- Error-path cleanup.
- Framebuffer mmap.
- Pan display.
- Teardown.
- Suspend/resume.

If the fix is not installed and is required for safe production handover, build, package and flash the corrected kernel.

Preserve the exact known-good configuration and unrelated hardware functionality.

Validate repeated native DECON → fbdev → native DECON transitions on the corrected kernel.

Do not intentionally reproduce the known kernel panic on an unprotected production device.

### DEFECT P — NATIVE COMPOSITOR AUTHORIZATION

The native backend exposes generation and authorization functions, including:

- `wlr_nuxel_decon_set_generation`
- `wlr_nuxel_decon_authorize`
- `wlr_nuxel_decon_set_power`

Verify actual Phoc call sites and live invocation.

Backend-local mocked tests are not sufficient.

Implement the required real compositor integration so that:

- Legitimate initial output commits are accepted.
- First authorized frames are generated.
- Lock generation changes invalidate stale frames.
- Previous unlocked content cannot become visible after locking.
- Wake requires a fresh authorized frame.
- Pending GPU/display buffers cannot reveal stale content.
- Failed initialization cannot permanently leave the display black.

The external presenter previously worked around a missing secure-generation producer by trusting the compositor as content authority.

Prove that this trust model is valid before retaining it. Verify actual secure surface composition and the race conditions during lock/unlock.

Do not hardcode secure_authorized=true as a substitute for real security guarantees.

The lockscreen must remain fully secure and functional.

### DEFECT Q — WHITE HOME SCREEN / WEBKIT

Investigate the actual white-screen content problem separately from successful GPU initialization.

Capture real compositor content.

Determine whether:

- The Home process failed.
- WebKit failed to render.
- A Wayland surface did not commit.
- EGL/GBM selected VGEM incorrectly.
- Texture import failed.
- GPU rendering produced white content.
- Presentation uses an invalid stride or pixel format.
- The compositor rendered correctly but DECON displayed incorrectly.

VGEM must not be used as if it were Mali GPU hardware.

Correct WebKit's actual device and transport selection.

Retain `/dev/mali0` as the real GPU rendering device.

Do not blindly force accelerated WebKit compositing against VGEM.

Do not merely disable WebKit acceleration to hide the failure.

Establish and verify hardware rendering and compatible buffer transport for Home, the app drawer and the PWA host.

Where necessary, modify the pinned Mesa Wayland WSI or WebKitGTK integration to support the actual kbase-backed rendering architecture.

Do not spoof a hardware-rendering capability using a virtual DRM node.

### DEFECT R — RECOVERY AND SERVICE OWNERSHIP

Inspect the complete production service graph.

Make sure exactly one component owns `/dev/fb0` and the physical presentation pipeline at any moment.

Coordinate:

- Native Phoc DECON backend.
- nuxel-present.service.
- nuxel-wl-fb.service.
- nuxel-present-fallback.service.
- nuxel-fallback.service.
- Boot splash.
- Emergency display writers.
- Button manager.
- Lock/wake controls.

The existing selector starts an external presenter and falls back to the CPU bridge.

The native architecture must not accidentally start these competing display writers while Phoc owns DECON.

Implement a deliberate and atomic ownership transition.

Verify fallback handles initialization errors, runtime failures, clean shutdown, kernel/display errors and service restart limits correctly.

A running systemd service without visible content is not a healthy graphics service.

Do not create a repeated restart storm.

---

## 05 — ESTABLISH A VERIFIED RECOVERY BASELINE

Before dangerous changes:

- Verify current physical Home/lockscreen condition.
- Record kernel version and boot ID.
- Record active and failed systemd units.
- Record GPU and display process identities.
- Record current ownership and fallback state.
- Verify the existing BOOT backup.
- Verify the corresponding known-good userspace backup.
- Verify partition identity using device metadata.
- Preserve the exact working kernel configuration.
- Preserve DTB, DTBO and all unrelated partitions.
- Confirm recovery ADB remains available when needed.
- Ensure an independent rollback mechanism survives service failure.
- Keep a working host-side copy of the necessary recovery artifacts.

Test the rollback mechanism in a safe bounded manner.

Do not overwrite the last known-good backup with an unqualified candidate.

Keep build backups, private data and raw sensitive logs outside Git.

---

## 06 — RESTORE FULL HARDWARE COMPOSITOR RENDERING LIVE

Do not reboot merely to remove the graphics-safe latch.

First prepare and install the corrected compatible graphics artifacts.

Then perform a controlled, reversible live transition.

Inspect:

`/var/lib/nuxel/graphics-safe`

`/run/nuxel-gpu-fallback`

`/run/nuxel-present-fallback`

Determine why each marker exists.

Preserve the known-good recovery generation.

Clear the relevant markers only within the guarded hardware candidate activation.

Restart the graphics session with the corrected build.

Verify:

```text
GL_RENDERER=Mali-G76 MC12 (Panfrost)
OpenGL ES 3.2
```

Verify actual `/dev/mali0` descriptors, hardware rendering workload and GPU activity.

Confirm no llvmpipe, softpipe or Pixman is rendering the successful candidate.

Confirm the required Wayland globals and supported DMA-BUF layouts are genuinely available.

Inspect actual screenshots and physical panel content.

Exercise Home and native GTK applications.

Fix every white-screen, missing-surface or EGL problem before proceeding.

Do not accept a standalone EGL probe as evidence of a complete hardware-accelerated session.

---

## 07 — COMPLETE LEVEL 3 AS AN INTERMEDIATE GATE

Use the canonical external presenter:

`nuxel-zc-present-prod2.c`

Canonical executable:

`/usr/lib/nuxel/nuxel-zc-present`

Prove the working intermediate architecture:

```text
Mali GPU
 -> Phoc hardware composition
 -> Persistent DMA-BUF screencopy buffers
 -> DECON
 -> DPP hardware scaling
 -> AMOLED
```

Requirements:

- No CPU framebuffer readback.
- No CPU pixel copying.
- No CPU pixel-format conversion.
- No CPU framebuffer scaling.
- Constant persistent allocation count at fixed geometry.
- Valid buffer reuse.
- Correct producer completion.
- Correct display retirement.
- Valid layout and pitch.
- Exclusive ownership.
- Working lockscreen.
- Working Home and app drawer.
- No physical white screen.
- No unexpected dimming.
- No fallback.

Use a real continuously animated workload for at least 60 seconds.

An idle test with four frames presented in 60 seconds does not satisfy this gate.

At 40 FPS, expect approximately 2,400 completed active frames over 60 seconds.

At 60 FPS, expect approximately 3,600.

Use actual completion and presentation evidence, not configured target FPS.

Do not stop after this stage.

Level 3 is the intermediate engineering gate, not the final mission objective.

---

## 08 — COMPLETE THE NATIVE LEVEL 4 BACKEND

Finish and activate this architecture:

```text
GTK / WebKit / native applications
       |
       v
Mali-G76 hardware rendering
       |
       v
Phoc / wlroots hardware composition
       |
       v
Persistent DMA-BUF output swapchain
       |
       v
Native nuxel-decon wlroots backend
       |
       v
Samsung DECON / DPU20
       |
       v
DPP hardware scaling
       |
       v
AMOLED
```

The compositor's completed output buffer must be passed directly to the hardware display backend without an external screencopy blit or CPU-mediated presentation step.

Reuse persistent output buffers.

Use compatible linear layouts and the actual Samsung display format requirements.

Correctly synchronize rendering completion with hardware scanout.

Preserve the currently displayed buffer until its safe replacement.

Use hardware scaling from the logical rendering resolution to the physical panel.

Eliminate unnecessary per-frame memory allocation.

Use direct application buffer scanout where safe and supported, while allowing normal GPU composition when required.

Do not confuse unavoidable GPU composition with a redundant output-buffer copy.

Finish all necessary Phoc integration, native output lifecycle, secure-frame admission, DPMS behavior, damage handling and frame scheduling.

Verify the runtime backend identifies itself as:

`native-decon`

Verify the actual active code path and display ownership match this identification.

A renamed external presenter does not count.

A screencopy backend with zero CPU pixel copying is Level 3, not completion of native Level 4.

---

## 09 — SOLVE THE ACTUAL BOOTLOOP ROOT CAUSE

Review all existing bootloop and panic evidence.

The previous session identified early panel power-down during `darken()` as another suspected or contributing failure mechanism.

Commit:

`6acba8243505da687b13f75e262067d00ccdfd34`

changed early darkening to backlight-only and reserved panel power-down for explicit screen-off.

Verify the fix across BOTH external and native presentation architectures.

Do not assume this explains every historical reboot.

The separately captured ion_mmap kernel panic requires its own correction and verification.

Investigate:

- Display power transitions.
- Boot splash handover.
- DECON initialization.
- Persistent framebuffer mapping.
- Front-buffer retirement.
- Explicit screen-off.
- Systemd startup sequencing.
- Concurrent CP/modem initialization.
- GPU allocation failures.
- Wayland global initialization races.
- Missing secure-generation initialization.
- Backlight restoration.
- Watchdog reporting.

Fix the first actual failing component rather than suppressing downstream symptoms.

Keep watchdog protections and panic diagnostics operational.

Do not introduce arbitrary long boot delays to hide a race. Use proper readiness and dependency relationships.

Preserve the approximately 28-second healthy Nuxel boot performance wherever possible.

---

## 10 — KERNEL BUILD AND FLASH IF REQUIRED

If patch 0030 or another evidence-backed graphics correction requires a kernel update, execute it as part of this mission.

Do not stop at a compiled candidate and ask the owner to authorize another already authorized graphics BOOT flash.

Use the existing canonical kernel source tree and patch series.

Preserve all previously functioning hardware configuration, including:

- Mobile networking.
- Samsung CP/modem.
- SIPC5/SHMEM.
- USB networking.
- Wi-Fi.
- Bluetooth.
- USB-C audio.
- 3.5 mm audio.
- ABOX.
- Touchscreen.
- Display.
- Existing GPU support.
- udmabuf.
- Necessary DRM/VGEM infrastructure.

Compare the candidate configuration against the actual running kernel configuration.

Build the kernel.

Validate the image format.

Preserve the required ramdisk and boot metadata.

Verify the exact BOOT partition identity.

Verify the known-good backup and host copy.

Flash only the necessary verified BOOT candidate using the established device-specific method.

Verify readback.

Before requesting normal reboot from a live Nuxel session, satisfy the mandatory pre-reboot white-screen and panel-health rule.

If flashing from TWRP, validate the installed recovery artifacts, expected boot target and recovery readiness; the live Nuxel panel test cannot be performed from TWRP itself.

Then request normal Nuxel boot and apply the mandatory recovery agreement.

No blind flashing. No unrelated partition changes.

---

## 11 — REAL SUSTAINED PERFORMANCE TESTING

Run equivalent workloads on the old stable presentation path and the completed native graphics path.

Use the current comparable GPU-rendered CPU-bridge baseline where possible, not an unrelated historical benchmark or the degraded Pixman recovery mode.

Keep the following comparable:

- Rendering resolution.
- Application workload.
- Display brightness.
- Device thermal state.
- Refresh configuration.
- Application content.
- Network conditions.
- Measurement duration.

Measure:

- Actual completed presentation FPS.
- Frame-time p50.
- Frame-time p95.
- Frame-time p99.
- Missed frames.
- Presentation stalls.
- Input-to-visible-response latency.
- App drawer opening time.
- App drawer scrolling.
- Home animation smoothness.
- App switching.
- CPU consumption.
- GPU utilization where measurable.
- DMA-BUF allocations and reuse.
- GPU memory behavior.
- Process RSS/PSS.
- File descriptor count.
- Display errors.
- EGL errors.
- Thermal behavior.
- Power consumption where the measurement is valid.

Do not use configured 60 FPS as measured 60 FPS.

Do not count idle frames as an active workload.

Do not interpret Broadcom Wi-Fi SysMMU allocation statistics as Mali GPU memory statistics.

Use correctly attributed driver counters.

If reliable hardware presentation timestamps are unavailable, distinguish confirmed DECON completions from independently observed physical refresh.

### Performance target

Target approximately 60–100% or greater active presentation throughput improvement compared with the equivalent previous CPU-mediated path.

For example, against a verified 20 FPS baseline:

- 32 FPS = 60% higher throughput.
- 40 FPS = 100% higher throughput.
- 60 FPS = 200% higher throughput.

Target stable 45–60 FPS where the workload and hardware support it.

The objective is a visibly smoother phone, not merely an increased benchmark number.

If performance falls short, profile the actual bottleneck and fix it within the graphics mission.

Do not manufacture improvements by lowering rendering quality or comparing against a deliberately degraded baseline.

---

## 12 — ENDURANCE GATES

The final native backend must pass:

1. 60 seconds of continuously changing active content.
2. 10 minutes of sustained active rendering.
3. 30 minutes of mixed GUI/application interaction.
4. 60 minutes of mixed active, idle, lock, wake and application rendering.

During the tests, verify:

- No uncontrolled allocation growth.
- No GPU memory leaks.
- No FD leaks.
- No accumulating failed imports.
- No accumulating failed commits.
- No unresolved fence errors.
- No EGL_BAD_ALLOC.
- No Wayland EPIPE disconnects.
- No unexpected process exits.
- No white screen.
- No dimmed-penguin failure pattern.
- No kernel panic.
- No unexpected reboot.
- No silent CPU/Pixman fallback.
- No stale or unauthorized lockscreen content.

At fixed geometry, the persistent swapchain must remain bounded.

Any new buffer generation must have a legitimate documented reason.

Idle behavior must reduce unnecessary work without breaking the next touch, animation or wake.

On failure, collect evidence, correct the root cause and repeat the failed gate.

Do not promote a candidate merely because it survived an idle test.

---

## 13 — FULL NUXEL REGRESSION TESTING

Nothing unrelated to the graphics acceleration mission may be broken.

Verify:

### GUI

- Boot animation.
- Correct penguin brightness.
- Home screen.
- App drawer.
- Scrolling.
- All three navigation buttons.
- Touch input.
- Notifications.
- Quick settings.
- Keyboard.
- Native GTK applications.
- Flatpak applications.
- PWA applications.
- Application switching.
- Fullscreen rendering.
- Screenshots.

### Security

- Pattern unlock.
- PIN fallback.
- Other existing supported unlock methods.
- Lock/unlock transitions.
- Incorrect credential rejection.
- No lockscreen bypass.
- No exposure of previous unlocked frames.
- Screen-off and wake.
- Repeated lock/wake cycles.

### Connectivity

- Wi-Fi.
- LTE/mobile internet.
- SMS.
- Incoming and outgoing calls.
- Existing IMS/VoLTE functionality.
- Mobile data reconnection.
- USB networking.
- SSH.
- Bluetooth and existing tethering functionality where supported.

### Audio and media

- Internal speaker.
- Internal microphone.
- Telephony audio.
- Existing USB-C audio.
- Existing 3.5 mm audio.
- Nuxel Amp.
- Video playback.
- Audio/video synchronization.

### System

- All expected systemd services start.
- No unexpected failed units.
- Boot performance remains healthy.
- Shutdown and reboot work.
- No new restart loops.
- No regression in recovery availability.
- Zero Android userspace dependencies remain intact.

Do not disturb existing unsupported hardware components or claim they are newly implemented.

The mission must preserve previously working functionality.

---

## 14 — CANONICAL PRODUCTION INTEGRATION

Ensure every deployment route produces the same functioning implementation.

Reconcile:

- Rootfs builder.
- Native build scripts.
- Live packaging.
- Live deployment.
- Installation scripts.
- Canonical wlroots patch.
- Native DECON backend source.
- Phoc integration patches.
- Necessary kernel patches.
- GPU release binaries.
- GPU manifest.
- SHA256SUMS.
- Graphics profiles.
- GPU wrapper.
- Session launcher.
- Systemd service configuration.
- GPU status diagnostics.
- Performance Center reporting where applicable.
- Recovery/fallback configuration.

The packaged system must reproduce the successful live configuration.

Do not leave essential changes only on the physical phone, in `/tmp`, in an uncommitted source tree or in manually installed libraries.

Verify actual deployed binary hashes against intended artifacts.

Remove obsolete experimental paths from the production selection logic where appropriate.

Keep only justified diagnostic and recovery alternatives.

Do not layer contradictory services on top of one another to make obsolete behavior disappear.

All diagnostics must report actual runtime facts.

They must distinguish:

- Hardware rendering.
- CPU-mediated presentation.
- External DMA-BUF presentation.
- Native DECON presentation.
- Application DMA-BUF transport.
- Direct scanout eligibility.
- Software fallback.

Do not advertise full ZeroCopy when the actual active backend is software or external screencopy.

---

## 15 — ENABLE FULL LEVEL 4 AS THE DEFAULT

After passing all live gates:

- Activate the native DECON compositor backend.
- Disable conflicting normal CPU/external presentation writers.
- Preserve explicit recovery alternatives.
- Remove temporary test-only activation requirements.
- Remove the graphics-safe latch from the healthy production configuration.
- Ensure the final graphics session uses Mali hardware acceleration.
- Ensure secure startup and display ownership.
- Ensure actual Home and application surfaces render correctly.

The owner must not need to run an opt-in command, launch a diagnostic or manually change a profile after every reboot.

The production default must be the completed accelerated native backend.

The safety mechanisms must remain available, but must not be continuously triggered by the supposedly successful configuration.

---

## 16 — THREE CONSECUTIVE SUCCESSFUL REBOOTS

Perform three separately verified normal boot cycles using the final production configuration.

Before EVERY planned reboot, follow the mandatory physical white-screen and panel-health rule.

For each reboot, record:

- Previous boot ID.
- New boot ID.
- Kernel version.
- Kernel build identity.
- Boot timing.
- Active renderer.
- Active presentation backend.
- Display owner.
- GPU hardware identity.
- Physical panel condition.
- Actual brightness.
- Lock state.
- Touch/navigation functionality.
- Fresh presentation completions.
- Network health.
- Failed systemd units.
- Graphics fallback markers.

Every reboot must result in:

- Successful normal Nuxel boot.
- Normal spinning penguin brightness.
- Functional lockscreen.
- Functional Home.
- Mali hardware rendering.
- Native DECON presentation.
- No unexpected white screen.
- No unexpected dimming.
- No recovery boot.
- No GPU software fallback.
- No manual graphics activation.

If any reboot fails and returns to TWRP, apply the recovery agreement.

Fix and qualify the next candidate.

Restart the consecutive successful reboot count when a candidate changes in a way that invalidates previous qualification.

---

## 17 — FINAL STREMIO PHYSICAL ACCEPTANCE TEST

After all three successful boots and regression gates:

Unlock the phone through a legitimate owner-authorized session.

Launch Stremio.

Resume the owner's existing Parks and Recreation episode using the existing application history and authorized account.

Do not change account settings or bypass content access restrictions.

Verify:

- Actual video content is visible.
- Video continues playing.
- The GUI remains responsive.
- Fullscreen rendering is functional.
- No corrupted frames.
- No white screen.
- No unexpected dimming.
- No EGL errors.
- Native DECON remains the active backend.
- Hardware-accelerated graphics remain enabled.
- No fallback occurs.

Test 1080p playback if the existing stream and device configuration support it.

Distinguish graphics presentation performance from hardware video decoding and network performance.

Do not claim to have implemented MFC hardware decoding if it was not part of the actual work.

Leave the episode playing on the physical phone at the end of the successful mission.

Do not reboot or stop playback after the final demonstration.

---

## 18 — GIT DELIVERY

Continue on:

`cs/perf18d-zerocopy-break-the-wall`

Commit all necessary implementation, build, packaging, testing and documentation changes.

Do not commit:

- Credentials.
- SSH keys.
- Private application data.
- Raw sensitive crash logs.
- Device backups.
- Unrelated owner notes.
- Temporary build output.

Push the completed branch.

Create an actual GitHub pull request targeting main, or update the existing applicable PR.

Do not merely provide a URL that would allow the owner to create a PR manually.

Do not merge or publish a release without separate authorization.

Include final measured results and recovery history in the PR.

---

## 19 — STRICT FULL_SUCCESS ACCEPTANCE CRITERIA

You may report FULL_SUCCESS only when all of the following are true:

- [ ] Mali-G76 hardware rendering active.
- [ ] Phoc hardware compositor active.
- [ ] Native DECON backend integrated and active.
- [ ] No CPU pixel copying in final presentation.
- [ ] No external screencopy blit in native output path.
- [ ] Persistent reusable DMA-BUF output buffers.
- [ ] Correct GPU/display synchronization.
- [ ] Hardware display scaling.
- [ ] Correct framebuffer backing lifetime.
- [ ] Correct native DECON fence semantics.
- [ ] Secure compositor generation integration.
- [ ] No physical white screen.
- [ ] No unexpected dimming.
- [ ] Home and app drawer fully functional.
- [ ] Application graphics acceleration verified.
- [ ] Measured active presentation performance improvement.
- [ ] Sustained workload gates passed.
- [ ] No uncontrolled memory or FD growth.
- [ ] No kernel panic.
- [ ] No EGL_BAD_ALLOC.
- [ ] All previously working system functionality preserved.
- [ ] Canonical source and release artifacts synchronized.
- [ ] Production backend enabled by default.
- [ ] Three consecutive successful normal Nuxel boots.
- [ ] No software fallback during successful acceptance.
- [ ] Final Stremio demonstration running.
- [ ] All changes committed and pushed.
- [ ] Actual PR created or updated.

Do not replace an unmet requirement with a weaker definition of success.

If a genuine engineering blocker remains, continue investigating and implementing fixes while safe, authorized recovery paths and execution capability remain available.

Do not declare success based on an intermediate checkpoint.

Do not present a rollback as the completed objective.

Do not conceal failures.

If a genuine external constraint makes further execution impossible, preserve the device, document the exact unresolved blocker and evidence, and explicitly report that FULL_SUCCESS has NOT been achieved.

---

## 20 — FINAL REPORT

Produce the final report only after completing the mission, or if an actual execution constraint prevents any further safe progress.

Include:

| Metric | Old baseline | Level 3 intermediate | Final Level 4 | Improvement |
|---|---|---|---|---|
| Active FPS | | | | |
| Frame-time p95 | | | | |
| App drawer opening | | | | |
| Scrolling performance | | | | |
| Touch latency | | | | |
| Presentation CPU consumption | | | | |
| Total active CPU consumption | | | | |
| GPU memory | | | | |
| Buffer allocations | | | | |
| Buffer reuse | | | | |
| Failed commits | | | | |
| Fence errors | | | | |
| Boot time | | | | |
| Reboot persistence | | | | |

Explicitly identify measured versus estimated values.

Provide:

- Root causes fixed.
- Files changed.
- Kernel modifications.
- Kernel build identity.
- BOOT flash history.
- TWRP recovery attempts.
- Before/after display architecture.
- Test results.
- Three successful boot IDs.
- Runtime GPU/presenter evidence.
- Final physical GUI state.
- Final Stremio state.
- Commit SHA.
- Actual PR URL.
- Recovery procedure.

## START EXECUTING NOW

No preliminary plan-only response.

No repeated authorization negotiations.

No stopping at another standalone GPU diagnostic.

No substituting Level 3 for Level 4.

No permanent Pixman workaround.

No hiding a white screen behind successful SSH or systemd output.

Fix the native backend fence defect immediately. Integrate the actual Phoc native DECON output. Qualify the framebuffer lifetime kernel fix. Resolve WebKit/Home rendering. Activate the completed native graphics pipeline. Measure it, stabilize it, reboot it, verify it, commit it and deliver it.

One mission:

**FULL PRODUCTION NATIVE ZERO-COPY HARDWARE GRAPHICS ACCELERATION ON NUXEL.**

Make the penguin fly.

ZEROCOPY BIZZNIZZ — FULL SEND.

and build stuff on the device itself when possible there should be a full build dtoolchain available as well as deploy scripts in ./scripts
