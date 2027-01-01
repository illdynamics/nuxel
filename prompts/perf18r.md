# NUXEL PERF18R — ZEROCOPY FOREVER: KILL THE FIVE-SECOND PERFORMANCE COLLAPSE

## FINAL IMPLEMENTATION AND LIVE EXECUTION MISSION

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/perf18o-persistent-zerocopy`

Target release: `v0.9.40-beta`

Device: Samsung Galaxy S10+ SM-G975F / beyond2lte

Hardware: Exynos 9820 / Mali-G76 MC12

**PRIMARY DIRECTIVE: MAKE THE ULTRASMOOTH PERFORMANCE PERMANENT.**

The previous PERF18Q mission successfully implemented asynchronous GPU producer synchronization, but the owner's actual experience remains unacceptable.

The phone is extremely smooth for the first few seconds, then becomes sluggish and choppy again.

This is the failure you must eliminate.

You are authorized to implement, compile, deploy and qualify the necessary graphics-related corrections on the actual device using the available native ARM64 toolchain and canonical deployment infrastructure.

Do not return another investigation-only report.

Do not return another proposed implementation plan.

Do not end the mission because additional engineering is difficult.

Execute the complete implementation cycle until all actionable remaining failures are resolved.

## ACTION 00 — INCORPORATE THE LATEST OFFLINE FIXES

Start from the latest feature branch, including commit:

`f17fe4c833ff848529225d62c4245878e689e8a3`

This commit corrects two important defects that the previous agent overlooked:

1. The native DECON pacing telemetry used a 256-entry timestamp ring. This cannot represent five seconds of 60 Hz presentation. It artificially limited the reported five-second FPS to approximately 51 FPS.

2. The existing virtual-pointer scrolling harness did not emit Wayland pointer-frame events, making its workload unsuitable as reliable input evidence.

The corrected implementation expands the ring to 512 entries, counts completed presentations rather than adjacent interval pairs, adds sustained 60 FPS regression coverage, and correctly frames virtual-pointer input.

Build, deploy and test these changes immediately.

Preserve the previous PERF18Q commits:

- `6f89bb4c` — asynchronous producer synchronization.
- `a4b1b1b8` — presentation-pacing telemetry.
- `35210727` — PERF18Q execution report.

Do not undo the existing successful native graphics architecture.

## ACTION 01 — REPRODUCE THE ACTUAL OWNER-REPORTED FAILURE

The previous agent spent over 33 million tokens but did not complete the most important user-visible acceptance criterion.

Do not repeat that mistake.

Before another large implementation effort, establish a reproducible workload that demonstrates the first few seconds being smooth and the subsequent performance degradation.

The repository ALREADY contains a virtual-pointer harness:

`tools/s10plus/a67/nuxel-scroll-workload.c`

And an existing protocol definition:

`evidence/pwnage-60000/bench/bench/wlr-virtual-pointer-unstable-v1.xml`

Use the newly corrected harness.

Compile it natively using wayland-scanner and the Wayland client libraries.

Use the actual logged-in Wayland session and the correct runtime directory and socket.

Reuse existing virtual-input, ydotool, remote-access or compositor input facilities where available.

Do not expose a new publicly accessible input-injection interface or weaken lockscreen security.

Automate:

- Opening the actual Nuxel application drawer.
- Continuous scrolling.
- Reversing scrolling direction.
- Closing and reopening the drawer.
- Repeated scrolling without restarting any service.
- Returning to Home and reopening the drawer.
- Launching and closing applications.
- Display-off and authorized wake tests.

The wheel workload is useful but does not reproduce touchscreen kinetic scrolling exactly. Implement a supplementary controlled touchscreen workload through the existing authorized device input-test facilities.

Ensure the workload genuinely scrolls visible content rather than repeatedly scrolling against the top or bottom boundary.

Do not claim success simply because input events were injected.

Verify actual changes in drawer scroll position and presentation.

## ACTION 02 — FIND AND REMOVE THE PERFORMANCE CLIFF

Capture synchronized measurements across these workload windows:

- 0–3 seconds.
- 3–5 seconds.
- 5–10 seconds.
- 10–20 seconds.
- 20–60 seconds.
- 1–10 minutes.

Use a shared monotonic timebase across all measurements.

Correlate the transition from smooth to sluggish with:

- Actual Wayland input arrival and dispatch.
- WebKit animation-frame cadence.
- WebKit main-thread execution delays.
- WebProcess and GPUProcess CPU usage.
- SHM buffer allocation and copying.
- Wayland surface commits and buffer releases.
- Phoc frame scheduling.
- GLES2 render-pass duration.
- GPU submission and completion.
- DECON ioctl submission duration.
- Producer, retire and release fences.
- Display completion cadence.
- GPU frequencies.
- CPU frequencies.
- Runtime power transitions.
- Thermal events.
- Memory bandwidth pressure.
- DMA-BUF allocation counts.
- Open file descriptors.
- Pending callbacks.
- GPU buffer reuse.
- Periodic background service activity.

Use lightweight bounded instrumentation. Do not introduce expensive continuous logging that itself creates the performance problem.

Do not use the cumulative completed-frame counter as proof of smoothness.

Determine precisely which pipeline stage slows down when the owner-visible degradation begins.

Then IMPLEMENT the correction.

The measurement stage is a tool for fixing the problem, not a standalone mission deliverable.

## ACTION 03 — COMPLETE D3: REAL WEBKIT DMA-BUF TRANSPORT

This is no longer an optional future task.

The current primary Nuxel launcher uses:

`WEBKIT_DMABUF_RENDERER_DISABLE_GBM=1`

`WEBKIT_WEBGL_DISABLE_GBM=1`

These settings are defined in:

`tools/s10plus/a45/nuxel-graphics-profile`

They permit working surfaceless Mali EGL rendering because stock WebKit's GBM discovery is incompatible with the current Kbase graphics environment.

However, the primary launcher remains SHM-presented.

The native compositor-to-panel path is zero-copy, but the complete application-to-panel path is not.

Finish this architectural gap properly.

Use the exact WebKitGTK version and source revision installed on the actual S10+.

Inspect the real implementation of its accelerated surface, DMA-BUF renderer, buffer allocation, WebProcess/GPUProcess IPC, UI-process import and Wayland presentation.

Implement a native Kbase-compatible DMA-BUF allocation and transport path using supported EGL, Mesa and kernel interfaces.

Reuse the existing qualified Kbase/Panfrost WSI and UDMABUF infrastructure wherever appropriate.

Possible implementation boundaries include:

- A Kbase-compatible exportable buffer allocator.
- A supported non-GBM EGL DMA-BUF transport implementation.
- A narrow WebKit platform backend.
- An appropriately implemented Mesa allocation interface.

Select the smallest correct, maintainable implementation supported by the actual source and hardware.

Do not invent a fake render node.

Do not pretend VGEM is the Mali GPU.

Do not remove the GBM-disable settings until the replacement implementation has actually passed the relevant capability tests.

Do not advertise unsupported DMA-BUF formats or modifiers.

The final implementation must support correct:

- Buffer allocation and size.
- Width, height, pitch and alignment.
- Format and modifier negotiation.
- DMA-BUF export and import.
- File descriptor ownership.
- Cross-process buffer lifetime.
- Producer synchronization.
- Consumer release.
- EGLImage lifetime.
- GPU cache coherency.
- Buffer-pool reuse.
- Full and partial damage.
- Alpha handling.
- Resize and orientation transitions.
- Surface destruction.
- Backgrounding and restoration.

Avoid per-frame GPU-to-CPU pixel readback.

Avoid per-frame CPU-to-GPU texture uploads where DMA-BUF import can replace them.

Avoid unbounded buffer allocation.

Prove the actual production launcher is using GPU-backed DMA-BUF exchange.

A successful EGL probe alone is insufficient.

A successfully advertised Wayland protocol alone is insufficient.

A GPU-rendered SHM surface is insufficient.

Instrument the actual production transport and verify that the WebKit producer and UI/compositor consumer exchange the intended GPU-backed buffers.

If the UI process performs an additional composition stage, ensure that stage does not reintroduce an avoidable CPU copy.

Integrate the final WebKit patches, source pins, build process and packaging into the canonical repository.

Do not leave a manually compiled, unreproducible WebKit installation on the phone.

## ACTION 04 — FINISH NATIVE DECON FRAME SCHEDULING

Inspect and correct the native backend:

`tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c`

The current implementation schedules subsequent frames after completion of retire and release fences, using a one-millisecond kick timer.

Establish whether the following contribute to missed refresh opportunities:

- Serial dependence on both retire and release fences.
- Late frame scheduling.
- Event-loop dispatch latency.
- Timer scheduling delays.
- Incorrect frame_pending transitions.
- Missed frame callbacks.
- Delayed buffer recycling.
- GPU idle bubbles between frames.
- Duplicate presentation scheduling.
- DECON internal queuing delays.
- Per-frame synchronous vendor ioctl behaviour.
- Incorrect assumptions about the physical display latch timing.

The previous async synchronization fix must remain intact.

If the hardware supports safe rendering ahead while an existing buffer is being scanned out, implement bounded pipelining with correct ownership and synchronization.

Do not simply allow more frames in flight indiscriminately.

Do not recycle front buffers before confirmed consumer release.

Do not remove fences to achieve higher FPS.

Do not replace proper synchronization with arbitrary sleeps.

Ensure that frame scheduling is refresh-aware, low latency and damage-driven.

Do not force 60 FPS rendering when the screen is static.

Verify that the completion timestamps used for pacing correspond to the actual hardware completion semantics. Where possible, measure physical latch/vblank events rather than merely the time userspace processed a fence.

Preserve exclusive display ownership and the secure black-before-wake implementation.

## ACTION 05 — ELIMINATE BUFFER AND RESOURCE DEGRADATION

The fact that performance is initially good and later deteriorates makes resource accumulation a priority.

Track resource behaviour from the first interaction until the slowdown occurs.

Find and fix any:

- Increasing GPU allocations.
- DMA-BUF lifetime leaks.
- EGLImage leaks.
- Unreleased SHM buffers.
- Swapchain starvation.
- Unbounded pending frame queues.
- Delayed Wayland buffer releases.
- File descriptor leaks.
- Native fence leaks.
- Repeated allocation of temporary buffers.
- Cache eviction loops.
- JavaScript timer accumulation.
- Event-listener duplication.
- WebKit layer-tree growth.
- Hidden surfaces continuing to render.

Ensure buffer reuse reaches a stable equilibrium.

Verify repeated drawer openings do not progressively increase the rendering cost.

Use explicit ownership and deterministic cleanup.

Do not compensate for leaks by periodically restarting WebKit, Phoc or the launcher.

## ACTION 06 — REMOVE REMAINING LAUNCHER HOT-PATH COSTS

Inspect the current production launcher, especially:

- `pwa/nuxel-home/js/app.js`
- `pwa/nuxel-home/js/apps.js`
- `pwa/nuxel-home/js/launcher.js`
- `pwa/nuxel-home/css/launcher.css`
- `pwa/nuxel-home/sw.js`

Preserve the existing PERF18P fixes.

Ensure the registry remains event-driven, single-flight and unchanged-data aware.

Ensure the application drawer does not rebuild itself during ordinary scrolling.

Check whether the following affect sustained smoothness:

- Foreground visibility watchdog.
- Lock reconciliation timers.
- Home widget refreshes.
- Status-bar polling.
- Metrics subscriptions.
- Clock and network updates.
- Background PWAs.
- Icon decoding and texture upload.
- CSS filters, backdrop effects and shadows.
- Forced layout.
- Layer invalidation.
- Scroll event handling.
- Background bridge requests.

The drawer being visible must not allow hidden Home surfaces to perform unnecessary rendering.

Move nonessential work outside the active interaction path.

Preserve all intended visual effects, animations, gestures, drag-and-drop, folders, context menus and application functionality.

Do not reduce animations or visual quality to hide an inefficient pipeline.

Correct the actual underlying workload.

Ensure the installed service worker and JavaScript assets are the newly built versions.

Verify served asset hashes and the loaded WebKit generation.

## ACTION 07 — FIX DYNAMIC GPU PERFORMANCE AND POWER MANAGEMENT

Determine whether the initial smooth period corresponds to a temporary CPU/GPU frequency boost that expires after several seconds.

Measure rather than assume.

If the Kbase GPU drops to an unsuitable frequency during continued rendering, fix the actual governor integration, workload detection or runtime PM behaviour.

If the CPU scheduler moves critical rendering threads onto unsuitable cores, correct the scheduling issue using supported production mechanisms.

Ensure the hardware can respond quickly to sustained interactive graphics workloads.

Requirements:

- Immediate interactive responsiveness.
- Stable performance during sustained scrolling.
- Correct GPU wake-up and resume.
- Appropriate idle power savings.
- No repeated unnecessary runtime suspend during active rendering.
- Normal thermal protection.
- No permanent maximum-clock setting.
- No artificial keepawake service that masks the root cause.

The final result must be both fast and power efficient.

## ACTION 08 — COMPLETE D2 POWER-TRANSITION RELIABILITY

Implement and qualify all remaining display lifecycle requirements.

Execute at least 100 power transitions covering:

- Idle Home.
- Active drawer scrolling.
- Native GTK applications.
- WebKit applications.
- Video playback.
- Lockscreen.
- Rapid repeated power-button operations.
- Extended screen-off.
- Authorized screen-on and unlock.

Fix any black screens, ghost frames, frozen frames, incorrect brightness, red flashes, wake failures or permanent software fallback.

Preserve pattern unlock and PIN fallback.

Never bypass authentication to simplify testing.

Where an owner interaction is required for secure authentication, group those acceptance steps into a concise physical test session rather than treating them as a reason to stop all other implementation.

## ACTION 09 — BUILD THE FINAL IMPLEMENTATION ON THE PHONE

The device already has a native ARM64 build chain.

Use it.

Use the existing canonical scripts, including:

`tools/s10plus/a67/build-mesa-kbase-wayland.sh`

`tools/s10plus/a67/build-wlroots-kbase-linear.sh`

`tools/s10plus/a67/build-phoc-native.sh`

Implement the necessary reproducible native WebKitGTK build integration.

Build every modified native component.

Synchronize the authoritative repository source and patches to the device first.

Verify the correct source revisions and patch application.

Do not accidentally build or deploy stale sources.

If WebKit requires substantial compilation resources, configure a resource-conscious native build, use incremental compilation and preserve useful build caches.

Do not compromise device stability to accelerate compilation.

Only rebuild or flash the kernel if the verified root cause requires a kernel change.

Preserve the existing recovery environment.

Resolve all compilation failures.

## ACTION 10 — DEPLOY EVERYTHING TO THE LIVE DEVICE

Use:

`./scripts/nuxel-deploy-live.py`

`./scripts/nuxel-live-install.py`

Use their supported transactional deployment mechanisms.

Deploy every affected binary, shared library, WebKit runtime component, configuration, service, launcher asset and manifest.

Regenerate the release GPU assets and provenance through the existing canonical tooling.

Verify the SHA256 hashes and build IDs.

Verify the actual running processes map the newly compiled libraries.

Ensure the latest graphics configuration is active.

Do not leave the old WebKit runtime loaded after installing a replacement on disk.

Ensure the boot bootstrap cannot restore outdated graphics components.

Preserve verified rollback artifacts.

Perform normal reboot qualification.

No manual reactivation of hardware acceleration may be required after boot.

## ACTION 11 — QUALIFY STREMIO AND VIDEO

The Stremio Flatpak already uses the `hardware-kbase` path.

Preserve it.

Use the existing authorized remote GUI, virtual input or application control facilities to navigate and resume Parks and Recreation at 1080p.

Do not stop at the statement that SSH cannot click a button.

Use the available graphical automation mechanisms.

Where an owner-controlled streaming session genuinely requires physical interaction, arrange that as the final isolated acceptance item.

Verify actual playback cadence, dropped frames, audio/video synchronization, seeking and responsiveness.

Distinguish GPU video presentation from hardware video decoding.

Implement supported hardware-decoding improvements where feasible, but do not claim hardware decoding without actual evidence.

## ACTION 12 — HARD PERFORMANCE GATES

The mission is not complete when telemetry reports `zero_cpu_copy=true`.

The mission is complete when the phone remains smooth.

For a workload that continuously changes visible content and is capable of driving the 60 Hz display, target:

- Sustained presented FPS: 57–60.
- P50 frame interval: approximately 16.7 ms.
- P95 frame interval: at most 20 ms.
- P99 frame interval: at most 33.4 ms.
- No unexplained active-animation frame gap above 100 ms.
- No more than 5% degradation between comparable early and late interaction windows.
- Zero unexpected fence timeouts.
- Zero failed display commits.
- Zero unexpected CPU presentation fallback.
- Zero recurring display corruption.

These are required engineering targets, not measurements already achieved.

Do not average away the slow part of the workload.

Do not count idle frames as dropped frames.

Separate presentation completion timing from actual physical panel timing where the hardware interfaces differ.

Measure:

- 60 seconds of actual drawer scrolling.
- 100 drawer open/close cycles.
- 10-minute sustained interactive test.
- 30-minute endurance test.
- 60-minute mixed-use endurance test.
- 100 display power transitions.
- Repeated application launching.
- Extended idle and subsequent immediate scrolling.
- 1080p playback.
- Three normal reboot cycles, including a cold boot.

Use additional reboot cycles where needed to reproduce intermittent issues.

When a gate fails, correct the relevant implementation and repeat the failing test.

Do not simply document the failure and move it into another future mission.

## ACTION 13 — PRESERVE THE MOBILE STACK

Do not break the rest of Nuxel.

Preserve all currently working functionality and existing hardware-development baselines:

- Shannon S5000AP mobile networking.
- LTE data.
- Native IMS registration.
- SMS over IMS.
- Native VoLTE functionality.
- Existing telephony audio paths.
- Wi-Fi and Bluetooth.
- USB networking.
- Wi-Fi hotspot and USB tethering.
- ABOX.
- USB-C and 3.5 mm audio.
- Lockscreen authentication.
- Notifications.
- Native GTK applications.
- Flatpak applications.
- Nuxel Amp.
- Existing required systemd services.

Preserve the approximately 28-second ButterSmooth boot baseline.

Do not introduce Android userspace dependencies.

Do not introduce unrelated camera, NFC, fingerprint or sensor changes.

## ACTION 14 — TEST, PACKAGE AND RELEASE

Run all relevant native, JavaScript, integration, graphics and release regression tests.

Include the new full-window pacing test introduced by `f17fe4c8`.

Add regression coverage for each newly corrected performance defect.

Verify the existing ARM64 wheelhouse and release-workflow corrections.

Resolve remaining release build failures.

Maintain version `v0.9.40-beta` unless it has already been published, in which case follow the existing release policy.

Update:

- README.
- CHANGELOG.
- `zc-report.md`.
- Graphics architecture documentation.
- Performance benchmark results.
- Release manifests.
- Build provenance.
- Known limitations.

Document the actual achieved performance with raw machine-readable measurements.

Commit the final implementation to `cs/perf18o-persistent-zerocopy` and push.

Update the existing PR targeting main.

Do not force-push or merge an unqualified implementation.

## FINAL SUCCESS CONTRACT

You may declare FULL_SUCCESS only after demonstrating:

1. The five-second smoothness collapse has been eliminated.
2. The actual Nuxel Home launcher remains consistently smooth.
3. D1 asynchronous synchronization remains operational.
4. D2 display transitions are reliable.
5. D3 primary WebKit DMA-BUF transport is implemented and qualified.
6. Native compositor-to-panel zero-copy remains operational.
7. Graphics resources remain bounded.
8. No recurring CPU rendering or framebuffer-copy fallback.
9. Sustained frame pacing meets the defined acceptance gates.
10. All relevant components are natively compiled and deployed.
11. Acceleration and smoothness persist across reboot.
12. The existing mobile stack and secure lockscreen are preserved.
13. Regression tests and release packaging pass.
14. Owner visual acceptance is obtained.

If a genuine hardware or access limitation prevents a remaining condition, provide exact reproducible evidence, preserve the best qualified implementation and identify the specific unresolved condition without falsely claiming success.

## EXECUTION ORDERS

Do not spend the entire mission producing audits.

Do not spend another mission proving that the GPU exists.

Do not repeat the already completed asynchronous synchronization implementation.

Do not stop at the discovery that WebKit requires deeper patching.

Patch it.

Build it.

Deploy it.

Test it.

Fix whatever fails.

Repeat.

Every completed stage must advance the actual physical device toward the final production state.

The owner has experienced the performance this hardware is capable of delivering.

Now make that performance permanent.

**NO TEMPORARY BOOST.**

**NO PERIODIC RESTARTS.**

**NO SOFTWARE FALLBACK AS A SOLUTION.**

**NO FIVE-SECOND PERFORMANCE CLIFF.**

**FULL NATIVE GPU ACCELERATION.**

**FULL END-TO-END ZERO-COPY.**

**PERSISTENT BUTTERSMOOTH PERFORMANCE.**

BEGIN IMPLEMENTATION IMMEDIATELY.
