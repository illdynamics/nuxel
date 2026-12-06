# NUXEL PERF18D — ZEROCOPY BIZZNIZZ: FINISH THE DAMN JOB

## ONE GOAL: COMPLETE PRODUCTION LEVEL 4 GRAPHICS ACCELERATION

You are continuing the existing PERF18D graphics engineering mission.

The owner requires a fully functional, persistent, production-default, hardware-accelerated graphics stack with zero CPU-mediated final framebuffer copying, hardware scaling, stable buffer management, correct synchronization and substantially improved everyday responsiveness.

The desired performance improvement is approximately 60–100% in perceived graphics smoothness, with adaptive 40–60 FPS as the preferred presentation target.

This is an ACTION-ONLY implementation mission.

The owner has already invested over 90 million tokens into this graphics mission.

Enough repeated investigation.

An independent source-level audit has now identified multiple concrete defects that contradict the previous implementation reports.

Fix those defects.

Build the corrected software.

Deploy it.

Make it work.

Test it.

Optimize it.

Reboot it.

Finish it.

Do not stop after another report, proof of concept, kernel flash, renderer initialization test or temporary opt-in demonstration.

The objective is production Level 4 graphics acceleration.

---

# 1. RESUME THE EXISTING BRANCH

Repository:

https://github.com/illdynamics/nuxel

Local repository:

`/Users/wicked/x/nuxel`

Existing feature branch:

`cs/perf18d-zerocopy-break-the-wall`

Latest independently audited remote commit:

`69dcd7aec9e0169dabe009e0868142fb4279dedd`

Important commits:

- `e983dc7a` — wlroots kbase device-selection fix.
- `69dcd7ae` — WebKit forced-compositing crash-loop fix.
- `441b9599` — kernel #5 instrumentation checkpoint.
- `cc8b0a2b` — kbase import instrumentation.
- `3262a32b` — previous PERF18C presenter implementation.
- `09244702` — successful PERF18B DMA-BUF presentation demonstration.

Fetch the latest branch.

Preserve all newer work.

Inspect any local uncommitted implementation before modifying it.

Do not reset the branch.

Do not create another branch.

Do not repeat previous missions.

The previous work must be carried forward and completed.

---

# 2. TARGET ENVIRONMENT AND AUTHORIZATION

Physical device:

- Samsung Galaxy S10+.
- SM-G975F.
- beyond2lte.
- Exynos 9820.
- Mali-G76.
- Existing Linux 4.14.x kernel family.
- Modified kernel #5 with kbase import instrumentation.
- Samsung native DECON/DPU20/DPP display infrastructure.
- Mesa Panfrost with vendor kbase integration.
- wlroots 0.19.3.
- Phoc.
- Native Nuxel Linux userspace.

Connection:

- SSH: `root@10.11.12.99`
- SSH key: `~/.ssh/wicked_wqn_id_rsa`

Use the established verified SSH host key.

Start with normal Nuxel running.

TWRP is NOT required for the initial implementation work.

The owner explicitly authorizes relevant:

- Graphics source changes.
- Mesa changes.
- wlroots changes.
- Phoc changes.
- Native presenter changes.
- WebKit graphics integration changes.
- Build infrastructure repair.
- ARM64 compilation.
- Native compilation on the phone.
- Live software deployment.
- Systemd changes.
- Graphics service restarts.
- Normal phone reboots.
- Controlled stress testing.
- Rollback and recovery.
- Git commits and pushes.
- Pull request creation.

Previously authorized kernel-level graphics fixes remain in scope if a demonstrated kernel defect genuinely requires them.

Do not reflash unnecessarily.

Preserve unrelated system functionality.

---

# 3. ESTABLISHED FACTS — DO NOT REDISCOVER THEM

Previous work already established:

- Mali-G76 hardware rendering works.
- Existing vendor kbase supports DMA-BUF import.
- Samsung DECON accepts userspace DMA-BUFs.
- DPP hardware scaling works.
- The panel can receive GPU-composed DMA-BUF frames without CPU copying.
- A short 225-frame test achieved approximately 37 FPS.
- A later short demonstration reported approximately 62 FPS.
- These short demonstrations did not establish production stability.
- The supposed 42 MB GPU memory ceiling was disproven.
- The 64 MB memory-pool value is a free-page cache limit, not a hard physical GPU memory ceiling.
- CONFIG_DRM is enabled.
- VGEM now exposes DRM device nodes.
- VGEM is not a GPU rendering driver.
- Kernel #5 contains distinct diagnostic markers for kbase import failures.
- The previous VGEM-shadowing issue has a source-level wlroots fix.
- WebKit's forced accelerated-compositing crash loop has a reported live fix.

Do not spend substantial additional resources rediscovering these findings.

Verify the current installed state and proceed with the actual outstanding implementation.

---

# 4. INDEPENDENT AUDIT FINDINGS — MANDATORY FIXES

The independent repository audit discovered that the current implementation does NOT match several claims made in previous reports.

The following defects are mandatory implementation targets.

## DEFECT A — The persistent DMA-BUF pool does not exist

File:

`tools/s10plus/a69-nuxel-zc-present/nuxel-zc-present-prod2.c`

The comments claim:

- A bounded double/triple-buffer pool.
- Allocation once.
- Persistent DMA-BUF reuse.
- Retire-fence-based reuse.

However, `capture_frame()` still calls:

`alloc_udmabuf(sc_w, sc_h, &stride, &len)`

For every captured frame.

It then creates a fresh Wayland buffer and later closes the DMA-BUF.

`NUXEL_POOL_SIZE` is parsed, but no actual persistent swapchain is implemented.

This is still per-frame allocation churn.

FIX IT.

## DEFECT B — Damage-aware capture is not actually used

The code claims to use damage-aware screencopy.

However, it invokes:

`zwlr_screencopy_frame_v1_copy(frame, wb)`

Instead of the documented damage-aware request.

The current idle logic also updates `last_change_ms` after ordinary successful captures, which does not establish that actual content changed.

FIX IT.

## DEFECT C — Fence completion is not checked

The current code calls:

`poll(&rp, 1, RETIRE_FENCE_TIMEOUT_MS)`

Then closes the fence regardless of:

- Poll return value.
- Timeout.
- POLLERR.
- POLLHUP.
- POLLNVAL.
- Interrupted syscall.
- Actual fence status.

This is not sufficient synchronization for safe persistent buffer reuse.

FIX IT.

## DEFECT D — Potential stride mismatch

DMA-BUF allocation aligns every row to 4096 bytes.

At 720 pixels and four bytes per pixel, the tightly packed stride is 2880 bytes.

The actual allocated pitch is 4096 bytes, equivalent to 1024 pixels.

However, DECON is configured with source full width equal to 720.

Investigate the actual DPU20 UAPI and driver pitch semantics.

If DECON derives pitch from source full width, this is an incorrect buffer layout description.

Establish the correct relationship between logical width, padded width, pitch, source crop and allocation size.

FIX ANY CONFIRMED MISMATCH.

## DEFECT E — Display ownership is not atomic

The current implementation checks a PID file and subsequently writes its own PID.

This is susceptible to check-then-act races.

Implement genuine mutually exclusive display ownership.

FIX IT.

## DEFECT F — Wake confirmation uses stale historical state

The `wake_pending` logic can use `presented > 0`, which may represent an old frame presented before the current wake request.

Wake must be tied to a new, successfully completed, authorized frame generation.

FIX IT.

## DEFECT G — Lockscreen security is asserted but not proven

The presenter does not maintain an explicit secure-frame generation or acknowledgment proving that queued frames belong to the current lock state.

Repaint requests alone do not prove that stale unlocked content cannot be displayed.

FIX IT.

## DEFECT H — Blocking Wayland dispatch

Capture loops use blocking `wl_display_dispatch()` without a reliable capture deadline or simultaneous control-event processing.

This can delay:

- Shutdown.
- Screen blanking.
- Power-button handling.
- Lock transitions.
- Recovery.

FIX IT.

## DEFECT I — The GPU stress probe does not actually draw

File:

`tools/s10plus/a69-nuxel-zc-present/diag/nuxel-dmabuf-render-stress.c`

The existing test imports an EGLImage, binds it to a texture and calls `glFinish()`.

It does not actually execute a draw operation sampling or rendering into the imported buffer.

It also queries GL_RENDERER before making the EGL context current.

The reported 50/50 result is useful import evidence but not a full GPU rendering-and-presentation proof.

FIX THE TEST.

## DEFECT J — Latest wlroots fix is not in the canonical build patch

The latest device-selection fix modified:

`tools/s10plus/a67/wlroots-kbase-surfaceless.patch`

But the canonical pinned wlroots builder uses:

`tools/s10plus/a67/wlroots-kbase-linear-dmabuf.patch`

The latter still contains the old renderer-device selection behavior.

A canonical rebuild can reintroduce the VGEM-shadowing defect.

FIX IT.

## DEFECT K — The wrong presenter is built and packaged

The root filesystem builder compiles:

`nuxel-zc-present-prod.c`

The newer implementation is:

`nuxel-zc-present-prod2.c`

The live deployment script builds a differently named executable, while the backend selector executes:

`/usr/lib/nuxel/nuxel-zc-present`

There is no reliable single canonical production implementation.

FIX IT.

## DEFECT L — Release assets and manifests are inconsistent

The latest graphics helper has changed.

The GPU manifest and SHA256SUMS have not been updated correspondingly.

The shipped wlroots library has not been updated in the branch.

The source and release graphics-profile.json files disagree about whether DMA-BUF presentation is available.

Existing tests still expect removed WebKit environment variables.

FIX IT.

All these items are now explicit engineering tasks.

Do not merely write documentation describing them.

---

# 5. STAGE 00 — VERIFY CURRENT LIVE STATE AND RECOVERY

Connect to Nuxel.

Capture:

- Running kernel identity.
- Boot ID.
- Current installed graphics binaries and checksums.
- Actual active graphics backend.
- Phoc process file descriptors.
- EGL renderer.
- WebKit process stability.
- Current graphics profile.
- GPU memory accounting.
- Existing GPU/display kernel warnings.
- Current systemd failed units.
- Boot measurements.

Verify that Phoc really uses Mali-G76 GLES2.

Verify that it has not silently returned to Pixman or llvmpipe.

Verify that WebKit is stable following the latest crash fix.

Determine whether WebKit is actually hardware-rendering its normal content rather than merely having a GPU-capable EGL environment.

Verify the existing independent rollback mechanism.

Back up the currently working compatible graphics generation.

Keep recovery available independently of Phoc.

Do not commit private recovery images or sensitive logs.

Preserve SSH.

Proceed directly to implementation.

---

# 6. STAGE 01 — REPAIR CANONICAL WLROOTS BUILD

Modify the actual cumulative pinned patch:

`tools/s10plus/a67/wlroots-kbase-linear-dmabuf.patch`

Incorporate the successfully demonstrated kbase device-selection fix from:

`tools/s10plus/a67/wlroots-kbase-surfaceless.patch`

Preserve:

- LINEAR-only DMA-BUF advertisement.
- Existing kbase surfaceless EGL support.
- Existing linux-dmabuf protocol support.
- Correct ordinary DRM behavior outside the Nuxel kbase path.

Ensure MESA_KBASE_NODE causes the intended surfaceless renderer path to be selected, rather than generic discovery of VGEM.

Never issue kbase ioctls against VGEM.

Do not blindly pass the non-DRM `/dev/mali0` fd into APIs requiring a DRM fd.

Ensure the correct patch applies to a pristine pinned wlroots source checkout.

Rebuild the library using the canonical build infrastructure.

If the Podman libkrun environment remains unavailable:

- Attempt a bounded non-destructive repair.
- Use a separate AppleHV Podman machine if supported.
- Or compile natively on the physical ARM64 phone.
- Or use another authorized compatible ARM64 build environment.

The build infrastructure is part of the task.

Do not terminate solely because the previous build VM is unavailable when viable alternatives exist.

Use the correct pinned source revisions and compatible Fedora/aarch64 ABI.

Build and deploy the corrected wlroots library.

Verify actual Mali GLES2 initialization.

Do not stop after completing this gate.

---

# 7. STAGE 02 — IMPLEMENT A REAL PERSISTENT DMA-BUF SWAPCHAIN

Replace the existing fake pool implementation with a genuine bounded swapchain.

Implement a persistent buffer-slot structure containing at minimum:

- DMA-BUF file descriptor.
- Stable buffer identity.
- Width.
- Height.
- Pitch.
- Allocation size.
- Pixel format.
- Modifier.
- Wayland buffer object or compositor render-target object.
- Producer completion state.
- Display ownership state.
- Release and retire fence state.
- Frame generation.
- Lock-state generation.

Use a small bounded pool.

Start with two or three buffers according to the proven synchronization model.

Allocate only when:

- The graphics backend starts.
- The display format changes.
- The logical mode changes.
- A verified buffer-generation replacement is required.

Do not allocate a new DMA-BUF for every frame.

Create compatible GPU imports once where supported.

Reuse compatible Wayland buffer objects and renderer resources.

Implement explicit slot transitions such as:

FREE → GPU_WRITING → READY → DISPLAY_OWNED → FREE.

Add additional states where required by actual driver semantics.

Never reuse a buffer that is still owned by the GPU or display controller.

Never treat a fence timeout as successful release.

Never overwrite a currently displayed buffer unless the driver explicitly guarantees safe operation.

Track counters for:

- Allocation count.
- Import count.
- Reuse count.
- Buffers currently owned by GPU.
- Buffers currently owned by display.
- Fence timeouts.
- Failed imports.
- Failed presentation commits.
- Buffer-generation changes.

After warm-up, allocation counts should remain constant during steady-state presentation.

Prove this through live telemetry and automated tests.

---

# 8. STAGE 03 — FIX ACTUAL DECON BUFFER LAYOUT AND UAPI

Inspect the exact Samsung kernel implementation used by this phone.

Do not assume generic DRM/KMS pitch semantics apply to the Samsung vendor framebuffer ioctl.

Validate:

- `S3CFB_WIN_CONFIG`.
- Exact structure sizes.
- Field offsets.
- Alignment.
- Pixel-format enumeration.
- Number of window configurations.
- Plane descriptors.
- Source dimensions.
- Full source dimensions.
- Source crop.
- Destination dimensions.
- Actual pitch derivation.
- Modifier and compression flags.
- DPP scaling requirements.

Prefer a shared authoritative UAPI header from the actual compatible kernel source.

Avoid duplicated guessed structure layouts.

Add compile-time checks for critical ABI sizes and offsets.

Test known visual patterns:

- Alternating rows.
- Vertical stripes.
- Horizontal stripes.
- Corner markers.
- Color gradients.
- RGB channel verification.
- Full logical resolution.
- Native panel resolution.
- Hardware 2× scaling.

Verify that the GPU and DECON interpret exactly the same memory layout.

Verify the currently suspicious 4096-byte stride versus 720-pixel full source width.

Correct the actual mismatch if confirmed.

Do not merely adjust dimensions until an image appears.

Use source-level proof and visible pixel correctness.

---

# 9. STAGE 04 — IMPLEMENT CORRECT SYNCHRONIZATION

Read the actual vendor DECON fence implementation.

Determine precisely:

- When the acquire fence is consumed.
- When a release fence is signaled.
- When the retire fence is signaled.
- Whether retire applies to the submitted frame or previous display state.
- When the previous display buffer is no longer accessed.
- When a buffer becomes safe to overwrite.
- Which returned descriptors belong to userspace.
- How failed submissions affect ownership.

Implement real synchronization.

Check all poll results and fence status.

Handle:

- EINTR.
- Timeout.
- Invalid descriptors.
- Fence error.
- Missing fence.
- Failed ioctl.
- Display shutdown.
- GPU reset.
- Compositor disconnect.
- Backend restart.

Do not equate an ioctl returning zero with safe buffer reuse.

Use actual producer completion.

Verify whether the Wayland screencopy ready event provides sufficient producer synchronization for this renderer and buffer type.

If additional synchronization is required, implement it.

Close every returned FD exactly once.

Check Wayland client FD ownership semantics.

Do not leak duplicated DMA-BUF descriptors.

Add unit tests for the buffer state machine and fence error paths.

---

# 10. STAGE 05 — REPLACE THE BLOCKING EVENT LOOP

Implement a reliable event-driven presentation loop.

Use proper Wayland event handling, including supported prepare-read, flush, polling, read-events, cancel-read and dispatch-pending behavior where appropriate.

Integrate:

- Wayland connection.
- Control FIFO.
- GPU/display fences.
- Shutdown events.
- Capture deadlines.
- Display-power events.
- Lock-state transitions.
- Presentation scheduling.

Ensure all waits are bounded where required.

Do not block power-button or secure lock requests behind a capture waiting indefinitely for damage.

Implement cancellation and cleanup for abandoned captures.

Prevent busy-waiting.

Prevent unbounded request queues.

Prevent repeated presentation failures from becoming uncontrolled restart storms.

---

# 11. STAGE 06 — DAMAGE TRACKING AND REAL IDLE BEHAVIOR

Implement genuine damage-aware rendering and presentation.

Use `copy_with_damage` where the actual compositor protocol and buffer lifecycle support it.

Alternatively, integrate directly with native compositor output damage when implementing the DECON backend.

Determine actual content changes from the compositor, rather than treating every successful capture as user activity.

Ensure:

- Static screen does not generate continuous unnecessary frames.
- Input immediately schedules a fresh frame.
- Animations remain smooth.
- Scrolling remains responsive.
- Video uses a sustainable presentation cadence.
- Screen-off rendering stops.
- Screen wake forces a fresh authorized frame.
- Damage handling does not cause stale regions.

Handle full versus partial buffer contents correctly when rotating through a swapchain.

Do not assume every reused buffer contains the previous frame.

Implement buffer-age or full-refresh handling where required.

Target adaptive 40–60 FPS during interaction and minimal rendering during idle.

---

# 12. STAGE 07 — ATOMIC DISPLAY OWNERSHIP AND SECURE PRESENTATION

Replace PID-file-only ownership with a genuine lifetime-held atomic lock.

Coordinate all potential physical display owners.

Ensure the CPU fallback, hardware presenter, compositor backend and emergency framebuffer UI cannot concurrently own the display.

Preserve existing boot and fallback behavior.

Implement secure display generations.

When the phone locks:

- Stop admitting old unlocked frames.
- Cancel or drain outstanding unauthorized captures.
- Prevent stale queued frames from reaching DECON.
- Obtain a compositor-confirmed secure frame.
- Present that secure frame before unblanking where necessary.
- Fail closed if secure presentation cannot be guaranteed.

When the phone wakes:

- Start a new wake generation.
- Require a newly completed authorized frame.
- Do not use a historical presentation counter.
- Restore brightness only after current-generation presentation is confirmed.

Verify:

- Pattern lock.
- PIN fallback.
- Wrong credential rejection.
- Correct credential acceptance.
- Existing supported unlock methods.
- Notification privacy.
- Screen wake while locked.
- Backend restart while locked.
- Reboot into locked state.
- Locking during video playback.

Do not weaken security to improve performance.

Do not log credentials.

---

# 13. STAGE 08 — BUILD A REAL GPU RENDERING STRESS TEST

Correct:

`tools/s10plus/a69-nuxel-zc-present/diag/nuxel-dmabuf-render-stress.c`

The improved test must:

- Validate EGL display creation.
- Validate EGL initialization.
- Validate EGL context creation.
- Validate eglMakeCurrent.
- Query GL_RENDERER only after making the context current.
- Verify that Mali hardware rendering is active.
- Compile and link actual shaders.
- Import the real DMA-BUF.
- Validate texture import.
- Validate framebuffer completeness for supported render-target formats.
- Execute actual GPU draw operations.
- Exercise both sampling and render-target usage where supported.
- Synchronize producer completion.
- Verify expected pixel results.
- Exercise repeated persistent-buffer reuse.
- Exercise controlled fresh-buffer imports.
- Monitor file descriptors and GPU memory.

For diagnostic-only pixel verification, CPU readback is permitted.

It is not permitted in the normal production final presentation path.

Extend the test to exercise DECON consumption and actual release synchronization under exclusive display ownership.

Do not call glFinish without drawing and describe that as a full rendering test.

---

# 14. STAGE 09 — REPRODUCE AND FIX EGL_BAD_ALLOC

After the source-level lifecycle defects have been corrected, test the actual normal compositor workload.

Keep:

- Phoc GLES2 hardware rendering active.
- Normal Home PWA active.
- Real WebKit workload active.
- Normal application functionality.
- Existing logical resolution.

Use kernel #5's existing `PERF18D-IMPORT` instrumentation.

If EGL_BAD_ALLOC occurs, establish the exact failure path:

- DMA-BUF lookup.
- Attachment.
- Scatter/gather mapping.
- SAME_VA allocation.
- Cookie exhaustion.
- GPU virtual-address allocation.
- Region flags.
- Mesa-side allocation.
- EGLImage creation.
- Unsupported modifier.
- Incorrect render-target usage.
- Resource lifetime defect.

Correct the responsible implementation.

Do not merely add more logging.

Do not assume the previous memory-pressure hypothesis is already proven.

Do not assume all failures come from the same layer.

Do not remove the Home PWA or disable GPU rendering to obtain a successful test.

If the corrected persistent-buffer implementation eliminates the original failure, establish that through sustained repeatable testing.

---

# 15. STAGE 10 — RESOLVE THE PANIC AND UNEXPECTED REBOOT

Review existing last_kmsg, ramoops and journal evidence.

Distinguish:

- An orderly userspace reboot.
- Kernel panic.
- Watchdog expiration.
- Watchdog panic notifier.
- GPU job hang.
- Display-controller hang.
- Fence deadlock.
- Runtime PM issue.
- Other kernel exception.

A watchdog panic-handler message alone is not proof of the original panic cause.

Determine the earliest actual failure.

Do not assume the active process caused the panic solely because its name appears in the panic output.

Use controlled bounded tests with independent recovery available.

Fix any reproduced underlying defect.

Do not disable the watchdog.

Do not disable panic handling.

Do not extend timeouts indefinitely.

Do not hide deadlocks.

If the corrected userspace implementation no longer reproduces the failure, document the evidence and perform repeated sustained workload tests.

Do not claim that a kernel root cause was identified if it was not.

---

# 16. STAGE 11 — IMPLEMENT NATIVE DECON COMPOSITOR OUTPUT

The preferred final architecture remains:

Native applications
→ Mali hardware rendering
→ Phoc/wlroots GPU composition
→ Persistent display-compatible DMA-BUF swapchain
→ DECON/DPP hardware presentation
→ AMOLED panel.

The existing external screencopy architecture introduces unnecessary complexity and an additional GPU copy.

Implement a native DECON output backend or equivalent direct compositor-output integration where technically practical.

Use the actual pinned wlroots 0.19.3 source interfaces.

Integrate:

- Output creation.
- Render targets.
- Allocator.
- Swapchain.
- Output commit.
- Buffer locking and unlocking.
- Frame events.
- Presentation feedback.
- Damage tracking.
- Display mode.
- Output enable/disable.
- Brightness and power management.
- Suspend/resume.

Render the compositor output directly into buffers that DECON can consume.

Prefer this over continuously exporting and reimporting compositor content.

The production target is no CPU-mediated final framebuffer copying or scaling.

The stronger target is direct presentation of the compositor's output buffer without an extra GPU screencopy blit.

Ordinary GPU composition is not a violation of the zero CPU-copy objective.

A remaining GPU blit must be documented accurately and eliminated if technically practical.

Do not describe a CPU framebuffer bridge as Level 4.

Do not claim direct scanout merely because the final transfer uses DMA-BUF.

---

# 17. STAGE 12 — FINISH APPLICATION GRAPHICS ACCELERATION

Distinguish three separate capabilities:

1. Application hardware GPU rendering.
2. Application-to-compositor DMA-BUF transport.
3. Compositor-to-display zero CPU-copy presentation.

Verify each independently.

Preserve working GTK3 and GTK4 hardware rendering.

Verify WebKit GPU job submission under the normal Home PWA workload after the recent forced-compositing fix.

The current stable WebKit SHM transport is not equivalent to full DMA-BUF application transport.

Investigate WebKitGTK 2.54.1's actual graphics transport implementation.

VGEM satisfying drmMainDevice() is not sufficient to make it a compatible Mali GPU renderer.

Implement a legitimate kbase-compatible allocation/export mechanism if required.

Do not spoof rendering-device identity.

Do not force WebKit into an unsupported GBM path.

Do not reactivate the previously fixed AcceleratedSurface crash loop.

For full application-side acceleration, demonstrate that supported WebKit/GTK applications can actually transfer hardware-rendered buffers through DMA-BUF.

If WebKit requires a larger independent compatibility implementation, continue that engineering work where practical.

Report application transport separately from final display presentation.

Do not claim that all applications are end-to-end zero-copy merely because the final DECON presentation is zero CPU-copy.

---

# 18. STAGE 13 — KERNEL CHANGES ONLY IF EVIDENCE REQUIRES THEM

Kernel #5 already provides:

- Existing kbase GPU support.
- VGEM device nodes.
- DECON display support.
- DMA-BUF support.
- Import instrumentation.

Use it first.

Do not begin with another speculative kernel rebuild.

If the corrected graphics implementation reveals an actual kernel-level defect, implement the narrowly scoped required fix.

Retain Linux 4.14.x.

Preserve the existing Samsung panel/display driver.

Do not enable competing Exynos DRM display ownership blindly.

Do not migrate the entire phone to Linux 6.x.

Preserve modem, audio, USB, charging, storage and touchscreen functionality.

If another BOOT flash is genuinely required:

- Verify current known-good recovery image.
- Verify host-side backup.
- Verify exact target partition.
- Verify candidate image and checksum.
- Verify matching modules.
- Verify ADB/TWRP recovery readiness.
- Preserve DTB and DTBO unless separately authorized.

Mandatory TWRP agreement:

A planned recovery entry is intentional.

A normal boot into Nuxel means the candidate passed the initial boot gate.

An unexpected return to TWRP after requesting normal boot means the candidate FAILED.

Restore known-good state, diagnose the actual failure, make a materially corrected candidate and continue.

Do not modify RADIO, EFS, bootloader, recovery or partition layout.

---

# 19. STAGE 14 — UNIFY THE PRODUCTION IMPLEMENTATION

There must be one canonical production presenter implementation.

Remove or clearly retire obsolete duplicate production candidates.

Historical diagnostic prototypes may remain if clearly identified.

The active runtime binary, native build script, rootfs build script, deployment script and service must all refer to the same canonical source.

Correct:

- `images/s10plus/build-phone-rootfs-inside-fedora.sh`
- `services/nuxel-present/bin/deploy-perf18c.sh`
- `services/nuxel-present/bin/nuxel-present-select.sh`
- `services/nuxel-present/systemd/nuxel-present.service`
- `services/nuxel-present/systemd/nuxel-present-fallback.service`
- `tools/s10plus/a43/package-live.py`
- `scripts/nuxel-deploy-live.py`
- Relevant session scripts.
- Relevant build pins.

Make all required files available through the normal build and deployment mechanism.

No manually copied hidden dependencies.

No undocumented runtime override.

No `/tmp` executable as a production dependency.

Ensure a fresh installation receives the actual tested implementation.

---

# 20. STAGE 15 — FIX GRAPHICS POLICY, DIAGNOSTICS AND RELEASE ASSETS

Synchronize:

- Source graphics-profile.json.
- Release graphics-profile.json.
- Source graphics profile helper.
- Release graphics profile helper.
- Updated wlroots library.
- Updated Mesa libraries if required.
- GPU manifest.
- SHA256SUMS.
- Build IDs.
- Patch hashes.
- Build pins.
- Runtime installed files.

The canonical wlroots library must contain the actual latest fixes.

The GPU manifest must reflect the complete applied patch set.

Do not simply change checksum expectations to hide an incompatible binary.

Rebuild and verify the corresponding artifacts.

Update nuxel-gpu-status so it dynamically identifies:

- Hardware or software renderer.
- Actual active presenter.
- CPU fallback state.
- Actual DMA-BUF presentation.
- Application transport.
- Completed presentation counts.
- Current graphics level.

Do not hardcode zero-copy as unavailable after it is actually working.

Do not declare zero-copy active simply because the JSON profile says it is available.

Update Performance Center diagnostics.

Capability reports must reflect actual runtime evidence.

Fix existing regression tests that still expect removed WebKit environment variables.

Add actual regression coverage for all newly implemented graphics features.

---

# 21. STAGE 16 — AUTOMATED ACCEPTANCE TESTS

Add automated tests covering:

- Persistent buffer allocation count.
- Buffer state transitions.
- GPU and display ownership.
- Fence completion.
- Fence timeout.
- Fence error.
- FD cleanup.
- Failed import.
- Failed DECON submission.
- Capture cancellation.
- Damage-aware scheduling.
- Atomic display ownership.
- Lock-generation invalidation.
- Wake-generation correctness.
- CPU fallback behavior.
- Canonical build source selection.
- Graphics-profile consistency.
- GPU manifest integrity.
- Correct wlroots patch selection.
- WebKit environment configuration.
- Systemd service ordering.

Run existing graphics tests.

Run the new tests.

Run relevant systemd and packaging verification.

Fix failures.

Do not weaken tests to make broken behavior pass.

Do not accept source-level assertions alone where behavioral tests can be implemented.

---

# 22. STAGE 17 — SUSTAINED PHYSICAL HARDWARE TESTS

The existing short demonstrations were insufficient.

The new graphics implementation must pass progressively longer live tests:

1. Correct GPU-rendered first frame.
2. Repeated persistent-buffer cycling.
3. 60 seconds continuous presentation.
4. 10 minutes continuous rendering.
5. 30 minutes mixed GUI interaction.
6. 60 minutes realistic GUI and media workload.
7. Multiple normal applications running.
8. WebKit/Home active.
9. Repeated opening and closing of applications.
10. Repeated screen blank/wake.
11. Repeated lock/unlock.
12. Suspend/resume where supported.
13. Compositor restart.
14. Presentation restart recovery.

Monitor:

- EGL errors.
- kbase import failure markers.
- Actual GPU renderer.
- DMA-BUF allocation count.
- Buffer reuse count.
- GPU memory.
- Process PSS and USS.
- FD counts.
- Fence completion.
- Kernel faults.
- Frame completion.
- Thermal behavior.
- Unexpected reboot.
- Compositor termination.
- Unexpected fallback.

Required:

- No reproducible EGL_BAD_ALLOC.
- No compositor crashes.
- No unexpected reboots.
- No unexplained kernel faults.
- No buffer reuse before release.
- No unbounded allocations.
- No progressive FD leakage.
- No steady-state per-frame buffer allocation.
- No active CPU framebuffer fallback.

If a test fails:

Diagnose → implement fix → build → deploy → repeat.

Do not stop at another short demonstration.

---

# 23. STAGE 18 — ACTUAL PERFORMANCE OPTIMIZATION

The historical CPU bridge target is 20 FPS.

The target for the new implementation is adaptive 40–60 FPS under interactive workloads.

Prioritize:

- Frame completion.
- Smooth frame pacing.
- Low presentation latency.
- Responsive touch handling.
- Smooth scrolling.
- Smooth animations.
- Responsive app switching.
- Minimal idle rendering.
- Correct power management.

Measure equivalent before/after workloads.

Required measurements:

- Actual completed presentation FPS.
- Median frame interval.
- P95/P99 frame intervals.
- Dropped or missed frames.
- Touch-to-visible-response latency where measurable.
- Home navigation responsiveness.
- App drawer responsiveness.
- Scrolling.
- Application launch and switching.
- Presenter CPU.
- Phoc CPU.
- Active GUI CPU.
- Screen-on idle CPU.
- Screen-off idle CPU.
- GPU utilization.
- Memory usage.
- Buffer allocation rate.
- Background wakeups.
- Thermal behavior.
- Battery drain where reliably measurable.

A historical 20 FPS target corresponds to a 50 ms frame interval.

40 FPS corresponds to 25 ms.

60 FPS corresponds to approximately 16.7 ms.

The owner wants approximately 60–100% improved perceived graphics smoothness.

Use actual measurements and owner acceptance.

Do not fabricate results.

Do not present duplicate frames to inflate benchmarks.

Do not permanently maximize GPU clocks.

Do not reduce display quality or disable ordinary animations to manufacture performance improvements.

---

# 24. STAGE 19 — PROTECT ALL EXISTING NUXEL FUNCTIONALITY

Preserve the working phone.

Verify:

- CP initialization.
- SIPC5/RFS.
- SIM recognition.
- LTE.
- Native mobile data.
- IMS.
- VoLTE.
- SMS.
- Wi-Fi.
- Bluetooth.
- SSH.
- USB.
- Charging.
- Touchscreen.
- Brightness.
- Existing hardware support.
- Existing systemd services.

Preserve the glitch-free audio subsystem:

- ABOX.
- Calliope.
- Internal speaker.
- Internal microphone.
- USB-C headset audio.
- USB-C microphone.
- 3.5 mm headphone output.
- Existing two-way telephony speech.

Do not modify unrelated subsystems.

Preserve all secure lockscreen behavior.

Obtain indispensable physical owner confirmations without capturing credentials.

Do not mark untested functionality as passed.

---

# 25. STAGE 20 — PROMOTE LEVEL 4 TO THE ACTUAL PRODUCTION DEFAULT

After sustained stability and security tests succeed:

Deploy the canonical production graphics implementation.

Make it the default active backend.

The old `nuxel-wl-fb` CPU bridge must not run during successful normal operation.

Retain it only as a verified emergency recovery mechanism.

Exactly one physical display owner.

No opt-in marker required during successful normal startup.

No experimental mode.

No manual startup.

No silent CPU fallback.

No disabled normal applications.

No misleading diagnostic labels.

Verify through actual process identity, renderer identity, DMA-BUF telemetry, display-owner state and source-level inspection that the production system no longer performs CPU-mediated full-frame presentation copying or scaling.

This is the required production Level 4 promotion gate.

Report pure direct compositor-output scanout and application DMA-BUF transport separately, and complete both where supported.

---

# 26. STAGE 21 — REBOOT AND PROVE PERSISTENCE

Perform at least three successful normal reboots after final production deployment.

For every reboot verify:

- New boot ID.
- Expected kernel identity.
- Correct installed graphics generation.
- Hardware Mali-G76 renderer.
- Production DMA-BUF presentation automatically active.
- Old CPU presenter inactive.
- No unexpected fallback.
- Working physical display.
- Secure lockscreen.
- Working pattern and PIN fallback.
- Touchscreen.
- Normal applications.
- LTE.
- IMS.
- Audio.
- No unexpected failed systemd units.
- No critical GPU/display errors.

Preserve the ButterSmooth boot baseline of approximately 27.8–29 seconds.

Investigate meaningful repeatable regressions.

Do not conceal startup costs outside systemd timing.

The production Level 4 implementation must survive reboot without any manual command.

---

# 27. STAGE 22 — FINAL GIT DELIVERY

Continue on:

`cs/perf18d-zerocopy-break-the-wall`

Push sanitized focused implementation checkpoints.

Do not lose work during another session termination.

Do not commit sensitive raw device logs, private recovery images or personal data.

Create or update the final engineering report under:

`docs/performance/18d-zerocopy-break-the-wall/`

Include:

- Actual implementation changes.
- Audit defects corrected.
- Exact graphics architecture.
- Actual active backend.
- Four graphics-level status.
- Zero CPU-copy proof.
- Direct scanout status.
- Application DMA-BUF transport status.
- Buffer allocation/reuse evidence.
- Synchronization evidence.
- Performance comparison.
- Sustained stability evidence.
- Reboot persistence.
- Regression results.
- Exact installed kernel and userspace generation.
- Remaining limitations, if any.

Run the relevant tests.

Review the complete diff.

Verify all release manifests.

Commit and push.

Create an actual pull request against main.

Verify the PR number and URL.

Do not merge or trigger a release without separate authorization.

Reports are evidence of engineering, not substitutes for engineering.

---

# 28. STAGE 23 — FINAL PARKS AND RECREATION DEMONSTRATION

Once production Level 4 graphics are active and persistent:

Open Stremio on the physical Nuxel phone.

Use the owner's existing authorized session.

Navigate to the existing Continue Watching entry for Parks and Recreation.

Resume the existing episode from its saved playback position.

Verify sustained video playback.

Verify:

- Actual Mali hardware rendering.
- Actual production DMA-BUF presentation.
- No CPU framebuffer fallback.
- No EGL_BAD_ALLOC.
- No compositor termination.
- No watchdog panic.
- No unexpected reboot.
- Correct audio and video playback.

Obtain physical owner confirmation where necessary.

Leave the episode playing.

Do not reboot, restart the compositor, close Stremio or interrupt playback afterward.

---

# 29. SINGLE SUCCESS DEFINITION

FULL_SUCCESS requires:

- Actual hardware GPU rendering.
- Correct production compositor.
- Genuine persistent DMA-BUF swapchain.
- Correct pitch and buffer layout.
- Correct acquire/release synchronization.
- No CPU-mediated full-frame presentation copy.
- No CPU-mediated presentation scaling.
- Stable hardware DECON presentation.
- Normal application compatibility.
- Correct display power behavior.
- Secure lockscreen behavior.
- Substantial measured graphics responsiveness improvement.
- Sustained realistic workload stability.
- No unresolved critical crashes.
- Canonical production installation.
- Consistent build and release assets.
- Passing relevant automated tests.
- Preserved networking and audio.
- Successful normal reboot persistence.
- Actual Git delivery.
- Successful final Stremio demonstration.

Complete native direct compositor-output presentation and hardware application-buffer transport wherever technically achievable, and report their exact verification status.

The following are NOT successful outcomes:

- Another root-cause report.
- Another fake buffer-pool implementation.
- Another patch that is not used by the canonical builder.
- Another working single frame.
- Another short FPS demonstration.
- Another opt-in mode.
- Another unchanged CPU bridge.
- Another diagnostic-only kernel.
- Another list of recommendations.
- Another handoff to a future agent.
- Another false claim that a feature is complete because a comment says it is.

---

# 30. EXECUTION CONTRACT

Do not repeatedly reconsider whether to terminate while concrete safe implementation work remains.

Maintain a concise engineering task list.

For each failure:

1. Capture the precise evidence.
2. Identify the responsible component.
3. Implement the corrective change.
4. Compile it.
5. Deploy it.
6. Repeat the failed test.
7. Advance to the next unresolved acceptance gate.

Do not repeat equivalent failed experiments.

Do not spend millions of additional tokens debating the same conclusions.

If a build route fails, use another authorized viable build route.

If userspace is defective, fix userspace.

If synchronization is defective, fix synchronization.

If the allocator is defective, fix the allocator.

If the compositor backend is defective, implement the correct backend.

If a demonstrated kernel defect remains, fix the responsible kernel code with recovery ready.

Never sacrifice recoverability, security or the existing working phone.

Only an indispensable external prerequisite, a required owner-only interaction, inability to safely recover the device or evidence-backed exhaustion of viable engineering routes may prevent further execution.

If genuinely blocked, preserve the known-good state and report the exact unresolved condition.

Never fabricate completion.

---

# 31. START NOW

The immediate programming defects are already identified.

FIX THE REAL BUFFER POOL.

FIX THE BUFFER STRIDE.

FIX THE FENCES.

FIX THE DISPLAY OWNERSHIP.

FIX THE EVENT LOOP.

FIX SECURE LOCK AND WAKE.

FIX THE CANONICAL WLROOTS PATCH.

FIX THE REAL GPU RENDERING TEST.

BUILD EVERYTHING.

DEPLOY EVERYTHING.

FIX ANY REMAINING EGL FAILURE.

RESOLVE ANY REMAINING PANIC.

FINISH THE NATIVE DECON BACKEND.

ELIMINATE THE CPU FRAMEBUFFER BOTTLENECK.

FINISH APPLICATION HARDWARE TRANSPORT WHERE SUPPORTED.

MAKE LEVEL 4 THE PRODUCTION DEFAULT.

MAKE THE PHONE NOTICEABLY FASTER.

TEST IT.

REBOOT IT.

PROVE PERSISTENCE.

FINISH THE PR.

RESUME PARKS AND RECREATION.

ONE MISSION.

ONE OBJECTIVE.

LEVEL 4.

ZEROCOPY BIZZNIZZ.

THE PENGUIN SHALL FLY.

check the latest status you gave me at ./status.md
every time it crashes last times and bootlooping it was a white screen when booted and when rebooting the penguin spinning turns 50% more dim and it bootlops.
we are NOT in TWRP now but when you do another reboot and we end up in TWRP again investigate and fix and reflash and when rebooting if we get back into TWRP it means it failed and you reinvestigate fix and reflash again until it boots successfully into nuxel then it is successful.
make sure next time before you reboot after such changes you FIRST check if we have a white screen or not and make sure that is not the case.
