# NUXEL PERF18D — ZEROCOPY BIZZNIZZ: FINISH HIM

## ACTION ONLY — ONE MISSION — FULL LEVEL 4

Resume the existing engineering session immediately.

This is an implementation, debugging, deployment and physical hardware qualification mission.

**The sole objective is fully functioning, production-enabled, persistent Level 4 native ZeroCopy hardware graphics acceleration on the Nuxel Samsung Galaxy S10+.**

We want to physically experience the targeted +60–100% improvement in active presentation throughput and substantially smoother Home, app drawer, scrolling, animations and general GUI responsiveness.

No more intermediate checkpoint deliveries. No more standalone demonstrations presented as completion. No permanent software fallback. No substituting Level 3 for Level 4.

Continue executing, debugging, correcting, building, deploying and testing until the objective is achieved, provided safe recovery and execution capability remain available.

Do not request repeated authorization for operations explicitly authorized below.

---

# 00 — EXISTING ENVIRONMENT

Repository:

https://github.com/illdynamics/nuxel

Continue the existing branch:

`cs/perf18d-zerocopy-break-the-wall`

Latest independently audited commit:

`b68f70ea1c5e4d001d7a91bd65f8fe05bc7afdfa`

Existing pull request:

https://github.com/illdynamics/nuxel/pull/99

Local repository:

`/Users/wicked/x/nuxel`

Physical device:

- Samsung Galaxy S10+ beyond2lte
- Exynos 9820
- Mali-G76 MC12
- Samsung DECON/DPU20/DPP
- Native ARM64 Linux Nuxel
- Zero Android userspace dependencies

SSH:

`root@10.11.12.99`

SSH key:

`~/.ssh/wicked_wqn_id_rsa`

Verify the existing trusted SSH host key.

The latest successfully booted graphics kernel candidate was:

`4.14.253-gf7194c1d15ed-dirty #2`

This candidate reportedly includes patches 0030 and 0031.

The previous known-good kernel #5 remains backed up.

Verify which kernel is ACTUALLY running now rather than assuming either candidate is active.

The phone is currently booted into Nuxel, NOT TWRP.

The current graphics configuration is reportedly the recovered Pixman/headless software fallback with `nuxel-wl-fb` owning the display.

Preserve unrelated owner notes, untracked Markdown files and existing engineering work.

Do not create another branch or restart the mission from scratch.

---

# 01 — EXPLICIT EXECUTION AUTHORIZATION

The owner explicitly authorizes all necessary in-scope actions to complete this graphics mission:

- Live SSH diagnostics.
- USB ADB diagnostics and recovery.
- Kernel graphics/display modifications.
- Mesa/Panfrost/kbase modifications.
- wlroots modifications.
- Phoc modifications.
- WebKitGTK modifications.
- DMA-BUF allocator modifications.
- Native DECON modifications.
- Systemd and session integration.
- Native and cross-platform builds.
- Installation of corrected graphics components.
- Controlled live service transitions.
- Graphics-safe latch removal during guarded testing.
- Controlled normal reboots.
- TWRP recovery operations.
- BOOT image rebuilding, repacking and reflashing where technically necessary.
- Repeated evidence-driven recovery and qualification attempts.
- Git commits and pushes.
- Updating the existing PR #99.

Proceed with execution now.

Do not stop merely to request permission for an already authorized action.

This does not authorize wiping the phone, changing partition layout, modifying EFS, RADIO, bootloader or recovery partitions, or making unnecessary DTB/DTBO modifications.

Do not disable watchdog protections, panic reporting, security mechanisms or lockscreen authentication to achieve apparent success.

---

# 02 — ABSOLUTE WHITE-SCREEN AND TWRP AGREEMENT

The owner has repeatedly observed this exact failure pattern:

1. Nuxel boots but displays a WHITE SCREEN.
2. Sometimes only the three navigation buttons at the bottom remain visible.
3. When rebooting from that defective state, the spinning Nuxel penguin becomes approximately 50% dimmer than normal.
4. The phone subsequently enters a bootloop.
5. The owner recovers the phone into TWRP.

Treat this as a mandatory hardware diagnostic and recovery agreement.

The white screen and dimmed penguin are important symptoms. Determine their actual relationship to the underlying failure instead of assuming they are the root cause.

## MANDATORY PRE-REBOOT CHECK

Before EVERY planned normal reboot following graphics changes, verify:

- The physical screen is NOT white.
- The physical screen is NOT unexpectedly dimmed.
- The actual lockscreen or Home content is correctly visible.
- Navigation buttons are not the only visible content.
- Touch and navigation work.
- An animated application produces continuously changing visible content.
- Presentation completions continue increasing.
- Backlight brightness and actual brightness are appropriate.
- Panel power and framebuffer blanking states are correct.
- The expected GPU renderer is active.
- The expected presentation backend is active.
- No unexpected GPU or display failure is accumulating.
- No competing framebuffer writers exist.
- The recovery mechanism remains armed and usable.

Do not mistake these for proof of correct physical output:

- SSH connectivity.
- Zero failed systemd units.
- A successful ioctl.
- A signalled retire fence.
- A screenshot file merely existing.
- A nonzero backlight value.
- A running Phoc process.

Inspect actual screenshot pixels and compare them with expected content. Use direct physical observation or owner confirmation where necessary.

**IF THE SCREEN IS WHITE, FROZEN, CORRUPT OR UNEXPECTEDLY DIM: DO NOT REBOOT THE BROKEN LIVE CANDIDATE.**

Investigate and correct the problem while live SSH and diagnostic access are available.

Only proceed to a planned normal reboot once the current live candidate displays healthy content.

## TWRP RECOVERY AGREEMENT

We are NOT starting in TWRP.

If a planned normal reboot fails and the owner returns the device to TWRP, or the device unexpectedly returns to TWRP, that means:

**THE CANDIDATE FAILED.**

When this happens:

1. Detect the recovery environment through USB ADB.
2. Collect available last_kmsg, pstore/ramoops and recovery evidence.
3. Preserve the failed candidate's build identity and deployment information.
4. Identify the first actual exception or failure.
5. Determine whether the root cause is kernel, graphics userspace, service ordering, memory mapping or panel initialization.
6. Implement the necessary correction.
7. Rebuild the corrected components.
8. Repack and reflash the corrected BOOT image when required.
9. Repair or restore the corresponding userspace components.
10. Verify the written artifacts and partition identity.
11. Request another normal Nuxel boot.
12. Verify actual physical boot and GUI behavior.

If we return to TWRP again, the corrected candidate has failed again.

Investigate again. Fix again. Rebuild again. Reflash where necessary. Test again.

Repeat until the phone boots normally into Nuxel with a functioning accelerated graphics configuration.

Do not blindly reflash an identical failed candidate.

Every new attempt must incorporate an evidence-backed correction.

If recovery integrity becomes uncertain, restore the verified known-good generation before continuing.

A successful recovery to Pixman is not successful completion of this mission.

A normal Nuxel boot with a white screen is also NOT successful completion.

---

# 03 — DO NOT REPEAT COMPLETED ENGINEERING WORK

The previous sessions already demonstrated:

- Mali-G76 hardware rendering through Mesa Panfrost/kbase.
- OpenGL ES 3.2.
- Working `/dev/mali0`.
- DMA-BUF allocation and import.
- Real GPU rendering and texture sampling.
- Successful pixel verification.
- Persistent three-buffer GPU rendering pool.
- 100/100 persistent rendering cycles.
- 100/100 fresh-import rendering cycles.
- 97 persistent buffer reuses.
- Earlier external ZeroCopy presentation at approximately 37 FPS.
- Earlier reported short peak of approximately 62 FPS.
- DPP hardware scaling.
- External DMA-BUF presenter implementation.
- Native DECON wlroots backend implementation.
- Corrected optional release-fence semantics.
- Initial native Phoc generation propagation.
- Native DECON activation on physical hardware.
- Native compositor buffer reuse.
- Successful kernel candidate compilation and normal boot.
- Kernel patches 0030 and 0031.
- Existing PR #99.

The latest experimental native backend reported:

- `backend=native-decon`
- `submitted>0`
- `completed>0`
- `display_owned=1`
- `secure_authorized=true`
- `lock_generation=1`
- `fence_timeouts=0`
- `failed_commits=0`
- `fatal=false`

However, the physical output was WHITE and presentation stopped after approximately eight frames.

This is the actual problem to solve.

Do not spend another session proving that the Mali GPU exists or that DMA-BUF imports are possible.

Verify deployed artifact identities, then immediately attack the unresolved integration defects.

---

# 04 — PRIMARY OBJECTIVE: ISOLATE AND FIX THE WHITE SCREEN

Do not immediately blame WebKit.

Do not immediately rebuild the entire graphics stack.

Do not immediately flash another speculative kernel.

First isolate the precise failing layer through controlled experiments.

The latest independent audit identified several credible failure mechanisms:

1. Incorrect non-ION DMA-BUF IOVA coverage.
2. Incorrect DMA-BUF mapping or cache coherency.
3. Pixel format, pitch, offset or channel-order mismatch.
4. Incorrect GPU producer completion.
5. Native backend frame scheduling.
6. Premature synchronous presentation completion.
7. WebKit/VGEM device-selection incompatibility.
8. Missing or stalled Home surface commits.
9. Incorrect native output configuration.
10. Incorrect display ownership or power transitions.

Resolve these systematically.

## TEST A — KNOWN GPU COLOR PATTERN THROUGH NATIVE DECON

Use the real wlroots allocator and actual persistent compositor-output DMA-BUF buffers.

Render a deterministic test pattern containing:

- Red.
- Green.
- Blue.
- White.
- Black.
- Colored gradients.
- Checkerboard regions.
- Distinct corner markers.
- Continuously changing frame numbers.

Verify GPU-generated pixels before DECON submission.

Submit the same DMA-BUF directly through the native DECON backend.

Verify the actual physical AMOLED output.

Compare expected versus actual:

- Color.
- Position.
- Orientation.
- Pitch.
- Scaling.
- Frame progression.
- Full framebuffer coverage.

Interpret the result:

- Correct buffer contents but incorrect panel output indicates a downstream mapping, layout, coherency or DECON problem.
- Incorrect buffer contents indicates a GPU rendering or compositor-output problem.
- Correct static output but failed animated output indicates scheduling, synchronization, buffer lifetime or retirement issues.

Diagnostic readback is authorized for pixel verification, but must not become part of the production presentation path.

Do not proceed until this test produces correct physical visible output.

## TEST B — NATIVE GTK / WAYLAND ANIMATION

Run a minimal continuously animated native GTK or Wayland client without depending on Home/WebKit.

Use the real hardware-accelerated Phoc native DECON session.

Verify:

- Correct visible client content.
- Continuing surface commits.
- Frame callbacks.
- Compositor damage.
- GPU rendering.
- Native output commits.
- DECON retirement.
- Persistent swapchain reuse.
- Continuous animation for at least 60 seconds.

If this test freezes, the root cause cannot be attributed exclusively to Nuxel Home or WebKit.

Fix the compositor/backend pipeline first.

## TEST C — MINIMAL WEBKIT APPLICATION

Render a local minimal WebKitGTK application with:

- Colored regions.
- Text.
- CSS animations.
- Canvas animation.
- Continuously changing frame counters.

Compare the exact same test under:

1. Pixman/headless with CPU bridge.
2. GLES2/headless with CPU bridge.
3. GLES2/headless with external DMA-BUF presenter.
4. GLES2/native DECON.

Use equivalent application environments.

Determine precisely where output becomes white or stops updating.

Trace actual WebKit surface commits, rendering device selection, DMA-BUF transport, SHM transport, EGL/GBM initialization and presentation callbacks.

Do not treat a running WebKit process or high CPU utilization as proof of hardware rendering.

## TEST D — FULL NUXEL HOME

After Tests A–C succeed, restore the actual:

- Home.
- App drawer.
- Lockscreen.
- Navigation buttons.
- Status UI.
- Notifications.
- Application transitions.

Verify the complete real GUI.

Fix any remaining Nuxel-specific rendering or initialization problem.

Do not accept a correctly rendered test application as final acceptance if Home still displays white.

---

# 05 — CRITICAL KERNEL AUDIT: PATCH 0031

Inspect:

`kernel/s10plus/patches/0031-nuxel-decon-udmabuf-iovmm-map-fix.patch`

The latest patch avoids the ION-specific BUG_ON by using:

```c
dma->dma_addr = sg_dma_address(dma->sg_table->sgl);
```

for non-ION buffers.

Avoiding a kernel panic is necessary but does not prove that the entire framebuffer is mapped correctly.

The first scatter-gather DMA address is only sufficient if the complete framebuffer has the required contiguous device-visible IOVA coverage.

You MUST verify:

- Actual udmabuf exporter behavior.
- Actual attachment device.
- Mapping domain.
- Scatter-gather entry count.
- Original versus mapped entry count.
- Every mapped DMA address and DMA length.
- Full framebuffer IOVA coverage.
- Whether successive segments are contiguous.
- Required DPP alignment.
- Buffer size and crop coverage.
- Mapping direction.
- Cache coherency.
- Synchronization requirements.
- Import lifetime.
- Unmap symmetry.
- Attachment cleanup.
- Error-path cleanup.

Inspect the actual implementation of:

- `dma_buf_map_attachment()`
- The Nuxel udmabuf exporter.
- `decon_map_ion_handle()`
- `ion_iovmm_map()`
- `decon_free_dma_buf()`
- Relevant Samsung IOVMM mapping and unmapping functions.

Determine whether the non-ION cleanup path incorrectly invokes ION-specific unmapping operations.

If the current implementation does not guarantee a sufficiently large contiguous device-visible mapping, implement a correct non-ION mapping path using the appropriate Samsung IOVMM or DMA API.

Do not merely bypass the assertion.

Do not assume physically contiguous memory is mandatory when valid contiguous IOVA mapping can provide the necessary device-visible range.

Do not use arbitrary physical addresses as DMA addresses.

Do not silently truncate the framebuffer to the first SG segment.

Validate actual visible pixel correctness after the fix.

This is a high-priority candidate root cause for the white display.

If an additional kernel patch is required, implement it canonically, build it, qualify it and flash it using the authorized recovery procedure.

---

# 06 — VERIFY PATCH 0030 AND FRAMEBUFFER HANDOVER

Inspect:

`kernel/s10plus/patches/0030-nuxel-decon-persistent-fbdev-backing.patch`

Previous captured panic:

```text
ion_mmap
 -> dma_buf_mmap
 -> decon_mmap
 -> fb_mmap
 -> mmap_region
Kernel panic - not syncing: Fatal exception
```

Verify the persistent framebuffer backing remains valid throughout:

- Native DECON initialization.
- DMA-BUF window replacement.
- Repeated front-buffer retirement.
- Native backend termination.
- Fallback to the framebuffer bridge.
- Framebuffer mmap.
- FBIOPAN_DISPLAY.
- Re-entry into native DECON.
- Screen-off and wake.
- Shutdown and reboot.

Do not assume patch 0030 is fully qualified because the candidate booted normally.

Prove repeated successful transitions using the corrected kernel.

Maintain the known-good BOOT backup.

---

# 07 — FIX THE EIGHT-FRAME STALL

Inspect:

`tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c`

and the actual pinned wlroots and Phoc implementation.

The native backend currently calls `check_fences()` synchronously during submission to handle immediately signalled retire fences.

This solved one initial deadline failure, but may introduce a new ordering issue.

Investigate whether the backend emits presentation completion before wlroots has completed updating its commit state.

Trace:

- `wlr_output_commit_state()`
- `output_commit()`
- `submit()`
- `check_fences()`
- `wlr_output_send_present()`
- `wlr_output_send_frame()`
- `wlr_output_schedule_frame()`
- Output commit sequence.
- Pending frame state.
- Frame callback delivery.
- Swapchain acquisition.
- Buffer locks.
- Front/pending buffer ownership.
- GPU completion.
- Retire completion.
- Event-loop timers.
- Damage scheduling.

The current backend also relies on completed commits to trigger subsequent frame requests.

Verify that no callback or scheduling transition is lost when:

- A fence is already signalled.
- A frame completes synchronously.
- A frame has no damage.
- A new client surface appears.
- A client animates.
- A previous commit is still active.
- A new frame request arrives during completion.

If necessary, record immediate fence readiness but defer completion notification into the event loop until the enclosing wlroots commit transaction has completed.

Use the actual pinned wlroots contract rather than inventing timing assumptions.

Do not add arbitrary sleeps to hide the race.

Instrument per-frame sequence numbers and timestamps.

Establish precisely why the pipeline stops after approximately eight frames.

Fix it.

Verify thousands of continuously completed frames with bounded allocations and correct visible animation.

---

# 08 — PIXEL FORMAT, STRIDE AND GPU COMPLETION

Verify the actual format selected by the native wlroots swapchain.

Do not confuse:

- DRM_FORMAT_XRGB8888.
- DRM_FORMAT_ARGB8888.
- DRM_FORMAT_XBGR8888.
- DRM_FORMAT_ABGR8888.
- Samsung DECON-specific format enums.
- Little-endian byte layout.
- Logical width.
- Padded pitch.
- Plane offset.
- Modifier.
- Physical panel dimensions.

Verify the mapping against the actual successful prototype and kernel DPP implementation.

A simple red/blue swap should normally produce swapped colors, not an entirely white image. Investigate the complete framebuffer contents and mapping before attributing the white screen to channel order.

Verify:

- GPU rendering is complete before DECON consumes the buffer.
- Required producer synchronization is correct.
- The DMA-BUF coherency contract is satisfied.
- The active front buffer is not reused prematurely.
- The previous front buffer is released only after safe replacement.
- Optional release fences are correctly handled.
- Retire fences represent the actual required completion condition.
- The full logical frame is correctly scaled by DPP.

Do not substitute CPU copying, CPU scaling or CPU format conversion as the production fix.

---

# 09 — FINISH WEBKIT HARDWARE GRAPHICS INTEGRATION

The previous investigation established that VGEM can interfere with hardware device discovery.

VGEM is NOT the Mali GPU.

The real rendering hardware is accessed through:

`/dev/mali0`

The virtual DRM node:

`/dev/dri/renderD128`

must not be treated as a real GPU rendering device when it belongs to VGEM.

Inspect actual WebKitGTK 2.54.x device selection, including:

- `drmMainDevice()`
- GBM device creation.
- EGL platform selection.
- AcceleratedSurface.
- Accelerated compositing.
- Wayland surface commits.
- DMA-BUF format negotiation.
- Buffer release callbacks.
- Software/SHM fallback selection.
- Mesa kbase Wayland WSI.
- WebKit GPU and WebProcess identities.
- PWA host GTK renderer.

The latest report showed WebKitWebProcess consuming approximately 56% CPU while the compositor displayed white.

Determine exactly what that CPU time represents.

Use bounded profiling and targeted tracing.

Do not assume WebKit is hardware accelerated merely because Phoc uses Mali.

Do not blindly force accelerated compositing against VGEM.

Do not permanently disable WebKit acceleration to hide the issue.

Implement a compatible hardware rendering and application buffer transport solution.

Verify actual Home and app drawer rendering, animation and scrolling.

Where application DMA-BUF transport remains unavailable, distinguish it truthfully from native compositor ZeroCopy. Do not silently label SHM application transport as full application-level ZeroCopy.

The target is the maximum correctly functioning hardware acceleration and zero-copy transport supported by this architecture.

---

# 10 — FIX REMAINING CANONICAL PACKAGING DEFECTS

The latest independent audit found that the source and packaged wrappers are inconsistent.

Canonical source:

`tools/s10plus/a67/nuxel-wayland-gpu-wrapper.sh`

selects:

```sh
WLR_BACKENDS=nuxel-decon,libinput
```

Packaged release copy:

`release/s10plus/gpu/nuxel-wayland-gpu-wrapper.sh`

still selects:

```sh
WLR_BACKENDS=headless,libinput
```

The rootfs builder can overwrite the correct source wrapper with the stale packaged version.

Correct this permanently.

Additionally, ensure the actual patched Phoc implementation is reproducibly built and packaged.

Inspect:

`tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-output.c-native-decon.diff`

A committed patch file alone is insufficient if the production rootfs still installs an unpatched distribution Phoc package.

Implement canonical:

- Pinned Phoc source.
- Patch application.
- Phoc build.
- wlroots build.
- Native backend build.
- Release artifact generation.
- Artifact installation.
- Runtime verification.
- Manifest and checksum generation.

Ensure no important changes exist only on the physical phone.

Reconcile:

- Rootfs builder.
- Live packaging.
- Live installer.
- Live deployment scripts.
- Source wrapper.
- Packaged wrapper.
- Session script.
- GPU manifest.
- SHA256SUMS.
- Graphics profile.
- GPU diagnostics.
- Performance Center reporting.
- Systemd service graph.

Add tests that fail whenever source and release artifacts drift.

Verify actual binary hashes.

---

# 11 — COMPLETE DISPLAY OWNERSHIP CORRECTLY

The latest ownership implementation mixes flock with legacy plain PID-file ownership.

Inspect:

`tools/s10plus/common/nuxel-display-owner.h`

`tools/s10plus/a34/nuxel-wl-fb.c`

`tools/s10plus/a67/nuxel-wl-fb.c`

The legacy implementation can unlink the lock file.

This can undermine flock-based ownership by allowing separate lock inodes.

Unify the actual display writers around a consistent lifetime-held ownership mechanism.

The PID record may remain diagnostic metadata, but must not create a separate race-prone ownership authority.

Ensure:

- No lock inode unlinking while active.
- Atomic acquisition.
- Lifetime-held ownership.
- Safe handling of stale PIDs.
- Safe process-exit behavior.
- Correct fallback handover.
- Correct boot splash handover.
- No competing framebuffer writers.
- No unsafe service restart race.

Coordinate:

- Native Phoc.
- External DMA-BUF presenter.
- CPU bridge.
- Boot animation.
- Emergency display services.
- Button manager.
- Lock/wake handling.

When native DECON is active, Phoc must be the exclusive physical presentation owner.

Do not run an external presenter unnecessarily alongside the native compositor.

---

# 12 — FINISH SECURE LOCKSCREEN GENERATION INTEGRATION

The latest Phoc patch propagates initial generation and display power transitions.

However, the independent audit found no explicit lock/unlock generation handling in that patch.

Inspect the real Nuxel lockscreen architecture and compositor security authority.

Implement or verify proper generation transitions for:

- Initial locked boot.
- Lock request.
- Unlock request.
- Successful authentication.
- Failed authentication.
- Screen-off.
- Screen-on.
- Wake.
- Compositor restart.
- Application transitions during locking.

Ensure no previous unlocked content can appear after locking.

Ensure stale pending GPU or display buffers cannot bypass the current security state.

Do not rely solely on:

`secure_authorized=true`

or:

`lock_generation=1`

as evidence of real security.

Verify the actual visible frame contents and transition behavior.

Preserve all existing unlock methods, especially pattern unlock with PIN fallback.

Never bypass authentication to make the graphics path work.

---

# 13 — RESTORE PRODUCTION HARDWARE GRAPHICS LIVE

After fixing the identified defects and preparing verified rollback:

1. Verify the current running kernel.
2. Verify the deployed graphics artifacts.
3. Preserve the known-good recovery generation.
4. Clear relevant graphics-safe and fallback markers within the guarded candidate transition.
5. Stop competing display writers in the correct order.
6. Start the corrected native Phoc graphics session.
7. Verify Mali-G76 hardware rendering.
8. Verify actual native DECON output.
9. Verify the physical panel is displaying correct content.
10. Verify continuous animated rendering.
11. Verify Home and app drawer responsiveness.
12. Verify lockscreen and wake.
13. Verify exclusive display ownership.

Do not reboot to test an otherwise avoidable userspace change.

Complete live testing first.

The successful runtime configuration must be:

```text
WLR_BACKENDS=nuxel-decon,libinput
WLR_RENDERER=gles2
MESA_KBASE_NODE=/dev/mali0
backend=native-decon
```

Verify these are actual runtime properties rather than merely configured environment variables.

No Pixman.

No llvmpipe.

No softpipe.

No external screencopy in the final compositor-to-panel path.

No CPU pixel-copy presentation bridge.

---

# 14 — KERNEL REBUILD AND REFLASH IF NECESSARY

If the isolated diagnostics establish that another kernel correction is required, execute it immediately within the authorized scope.

Do not stop at a proposed patch.

Preserve:

- Exact working kernel configuration.
- CP/modem functionality.
- LTE.
- SMS.
- Calls.
- Existing IMS/VoLTE functionality.
- Wi-Fi.
- USB networking.
- Bluetooth.
- ABOX.
- USB-C audio.
- 3.5 mm audio.
- Touchscreen.
- Existing hardware support.

Verify the canonical patch series.

Build the corrected kernel using the established working build environment.

Verify the image format, boot metadata, ramdisk and required DTB preservation.

Verify the known-good backup and physical BOOT partition identity.

Flash only the necessary BOOT image.

Verify readback.

Apply the mandatory pre-reboot white-screen rule when rebooting from live Nuxel.

When recovering through TWRP, verify recovery artifacts and request normal boot.

If the candidate returns to TWRP, apply the recovery agreement and continue correcting the candidate.

---

# 15 — ACHIEVE THE REAL PERFORMANCE IMPROVEMENT

The target is not a higher configured FPS value.

The target is real measured improvement and visibly smoother interaction.

Use equivalent workloads against the previous stable GPU-rendered CPU-bridge configuration.

Do not use the degraded Pixman recovery mode as a misleadingly slow comparison baseline.

Measure:

- Actual completed active presentation FPS.
- Frame-time p50/p95/p99.
- Missed frames.
- Frame stalls.
- App drawer opening time.
- App drawer scrolling.
- Home animation smoothness.
- Touch-to-visible-response latency.
- Application switching.
- CPU presentation utilization.
- Total active CPU utilization.
- GPU utilization where measurable.
- Persistent buffer allocations.
- Buffer reuse.
- GPU memory behavior.
- FD counts.
- RSS/PSS.
- Thermals.
- Power consumption where valid.

Target approximately +60–100% or greater active presentation throughput where the comparable baseline and workload support it.

For a verified 20 FPS baseline:

- 32 FPS represents +60%.
- 40 FPS represents +100%.
- 60 FPS represents +200%.

Target stable 45–60 FPS where technically supported.

A successful 60-second continuously animated test should produce approximately:

- 2,400 completed frames at 40 FPS.
- 2,700 completed frames at 45 FPS.
- 3,600 completed frames at 60 FPS.

Do not count idle frames as an active benchmark.

Do not count queued submissions as completed presentations.

Do not claim hardware display refresh from synthetic timestamps alone.

Do not attribute unrelated SysMMU counters to Mali memory consumption.

If performance falls short, identify and optimize the actual bottleneck within the graphics mission.

---

# 16 — ENDURANCE AND STABILITY QUALIFICATION

The final native backend must pass:

1. 60 seconds of continuously changing active content.
2. 10 minutes of sustained active rendering.
3. 30 minutes of mixed GUI and application interaction.
4. 60 minutes of combined active, idle, lock, wake and application rendering.

Require:

- Correct visible output throughout.
- No white screen.
- No unexplained dimming.
- No eight-frame stall.
- No unexpected freeze.
- No EGL_BAD_ALLOC.
- No Wayland EPIPE.
- No unresolved fence errors.
- No accumulating failed imports.
- No accumulating failed display commits.
- No uncontrolled allocation growth.
- No memory leak.
- No FD leak.
- No kernel panic.
- No unexpected reboot.
- No software fallback.
- No unauthorized lockscreen content.

At fixed geometry, the output swapchain must remain bounded.

Every new allocation generation must have a justified reason.

When a test fails, preserve the evidence, fix the root cause and repeat the failed gate.

Do not stop after another partial success.

---

# 17 — PRODUCTION REGRESSION VERIFICATION

Preserve all previously functioning Nuxel capabilities.

Verify:

## GUI

- Boot animation.
- Normal penguin brightness.
- Home.
- App drawer.
- Scrolling.
- Three navigation buttons.
- Touchscreen.
- Notifications.
- Quick settings.
- Keyboard.
- Native GTK applications.
- Flatpak applications.
- PWA applications.
- Application switching.
- Fullscreen rendering.

## Security

- Pattern unlock.
- PIN fallback.
- Other existing supported unlock methods.
- Wrong-credential rejection.
- Lock/unlock transitions.
- Screen-off.
- Wake.
- Repeated secure transitions.
- No exposure of stale unlocked content.

## Networking

- Wi-Fi.
- LTE/mobile internet.
- SMS.
- Incoming and outgoing calls.
- Existing IMS/VoLTE.
- Mobile data reconnection.
- USB networking.
- SSH.
- Bluetooth.
- Existing tethering functionality where supported.

## Audio and media

- Internal speaker.
- Internal microphone.
- Telephony audio.
- USB-C audio.
- 3.5 mm audio.
- Nuxel Amp.
- Video playback.
- Audio/video synchronization.

## System

- Expected systemd services start normally.
- No unexpected failed units.
- Healthy boot performance.
- Functional shutdown.
- Functional reboot.
- Functional recovery.
- Zero Android userspace dependencies.

Preserve the previously achieved approximately 28-second boot performance wherever possible.

Do not break unrelated features to gain graphics performance.

---

# 18 — THREE CONSECUTIVE SUCCESSFUL NATIVE LEVEL 4 BOOTS

Enable the completed native hardware graphics pipeline as the persistent production default.

The owner must not need to activate graphics manually after reboot.

The recovery latch must remain available, but must not be armed during successful production acceptance.

Perform three consecutive normal Nuxel boots.

Before EVERY planned reboot, satisfy the mandatory pre-reboot physical display checks.

For each boot, verify:

- New boot ID.
- Expected kernel identity.
- Correct normal penguin brightness.
- Correct lockscreen.
- Functional Home.
- Correct physical panel content.
- Mali-G76 hardware rendering.
- Native DECON backend active.
- Exclusive Phoc display ownership.
- Fresh active frame completions.
- No unexpected dimming.
- No white screen.
- No software fallback.
- No unexpected failed units.
- Functional networking.
- Functional touch and navigation.

If the device returns to TWRP, the candidate failed.

Apply the recovery agreement.

Correct the actual failure.

Repeat until qualified.

Restart the consecutive successful boot count after changes that invalidate previous qualification.

---

# 19 — FINAL STREMIO DEMONSTRATION

Once production qualification and all three reboots succeed:

Unlock through a legitimate owner-authorized session.

Launch Stremio.

Resume the owner's existing Parks and Recreation episode using the existing authorized application history.

Verify:

- Actual visible video content.
- Continuous playback.
- Responsive GUI.
- Correct fullscreen rendering.
- No white screen.
- No corrupted frames.
- No unexpected dimming.
- No graphics crash.
- Native DECON remains active.
- Mali hardware rendering remains active.
- No fallback occurs.

Test 1080p playback where the existing stream and device configuration support it.

Distinguish graphics acceleration from hardware video decoding and network performance.

Do not claim hardware MFC decoding unless independently implemented and verified.

Leave the episode playing on the physical phone.

Do not reboot or stop playback after the successful final demonstration.

---

# 20 — FINAL GIT DELIVERY

Continue on:

`cs/perf18d-zerocopy-break-the-wall`

Commit and push all necessary implementation changes.

Update the existing PR:

https://github.com/illdynamics/nuxel/pull/99

Ensure the PR contains the actual completed code, reproducible build integration, release assets, tests and measured performance evidence.

Do not commit credentials, private application data, SSH keys, device backups or unrelated owner notes.

Do not merge or publish a release without separate authorization.

---

# 21 — STRICT FULL_SUCCESS DEFINITION

FULL_SUCCESS requires ALL of the following:

- [ ] Correct physical native DECON RGB test output.
- [ ] Correct continuously animated native GTK output.
- [ ] Correct continuously animated WebKit output.
- [ ] Fully functioning Nuxel Home.
- [ ] Fully functioning app drawer.
- [ ] White-screen root cause identified and fixed.
- [ ] Eight-frame stall identified and fixed.
- [ ] Non-ION DMA-BUF mapping correctly qualified.
- [ ] Framebuffer backing lifetime correctly qualified.
- [ ] Mali-G76 hardware rendering active.
- [ ] Phoc hardware compositor active.
- [ ] Native DECON backend active.
- [ ] No CPU pixel copying in final presentation.
- [ ] No external screencopy blit in native output path.
- [ ] Persistent reusable compositor DMA-BUF swapchain.
- [ ] Correct GPU and display synchronization.
- [ ] Correct hardware scaling.
- [ ] Correct security generation integration.
- [ ] Exclusive display ownership.
- [ ] Measured active presentation improvement.
- [ ] Sustained performance qualification.
- [ ] Full endurance gates passed.
- [ ] No uncontrolled memory or FD growth.
- [ ] No kernel panic.
- [ ] No software fallback.
- [ ] No white screen.
- [ ] No unexpectedly dimmed penguin.
- [ ] Previously functioning hardware and software preserved.
- [ ] Canonical source and release packaging synchronized.
- [ ] Production native graphics enabled by default.
- [ ] Three consecutive successful normal Nuxel reboots.
- [ ] Final Stremio demonstration running.
- [ ] All necessary changes pushed.
- [ ] PR #99 updated.

Do not redefine success.

Do not report FULL_SUCCESS if only the hardware transport works but the screen is white.

Do not report FULL_SUCCESS if only standalone diagnostics pass.

Do not report FULL_SUCCESS if the final device is still running Pixman.

Do not report FULL_SUCCESS if the external Level 3 presenter is active instead of native Level 4.

If a genuine external constraint makes further execution impossible, preserve the device, record the exact blocker and explicitly report that the mission remains incomplete.

Otherwise, continue executing.

---

# 22 — FINAL REPORT

After successful completion, provide:

| Metric | Previous stable baseline | Final native Level 4 | Improvement |
|---|---|---|---|
| Active FPS | | | |
| Frame-time p95 | | | |
| App drawer opening time | | | |
| Scrolling performance | | | |
| Touch latency | | | |
| Presentation CPU consumption | | | |
| Total active CPU consumption | | | |
| GPU memory | | | |
| Persistent allocations | | | |
| Buffer reuse | | | |
| Failed commits | | | |
| Fence errors | | | |
| Boot time | | | |

Include:

- Actual white-screen root cause.
- Actual eight-frame stall root cause.
- Corrected DMA-BUF mapping behavior.
- Kernel patch changes.
- Kernel build identity.
- BOOT flash history.
- TWRP recovery history.
- Native backend changes.
- WebKit/Phoc/Mesa changes.
- Before/after graphics architecture.
- Measured performance results.
- Endurance results.
- Security regression results.
- Three successful boot IDs.
- Final physical GUI state.
- Final Stremio playback state.
- Final commit SHA.
- Updated PR URL.

Distinguish real measurements from estimates.

---

# EXECUTE NOW

Do not respond with another preliminary plan.

Do not negotiate already authorized operations.

Immediately verify the current runtime and rollback generation.

Then execute the deterministic RGB-pattern test using the actual native compositor DMA-BUF allocator.

Isolate and fix the white screen.

Qualify the non-ION IOVA mapping.

Fix the eight-frame scheduling stall.

Restore WebKit and Home.

Complete native DECON production integration.

Make the physical phone visibly faster.

Stabilize it.

Verify it.

Reboot it successfully three times.

Leave Stremio playing.

Commit it.

Push it.

Update PR #99.

**ONE MISSION. ONE OBJECTIVE. FULL LEVEL 4.**

**ZEROCOPY BIZZNIZZ — FINISH HIM.**

MAKE THE PENGUIN FLY.


and build stuff on the device itself when possible there should be a full build dtoolchain available as well as deploy scripts in ./scripts
