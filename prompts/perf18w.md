# NUXEL PERF18W — OPERATION BUTTERSMOOTH EVERYWHERE

## FINAL BOSS: Universal Application Hardware Acceleration, DMA-BUF, Zero-Copy and Stremio Live Playback

### Mission parameters

- Repository: https://github.com/illdynamics/nuxel
- Branch: `cs/perf18w-buttersmooth-final-qualification`
- Existing PR: #108
- Target version: `v0.9.42-beta`
- Target device: Physical Samsung Galaxy S10+ SM-G975F / beyond2lte
- SoC: Exynos 9820
- GPU: Mali-G76 MP12
- Graphics driver: Custom Mesa Panfrost/Kbase
- Kernel: Existing Nuxel Samsung 4.14 kernel
- Compositor: Native patched Phoc / wlroots
- Display backend: Native DECON
- Operating system: Nuxel native Linux, zero Android userspace dependencies

## 1. PRIMARY MISSION DIRECTIVE

You are an autonomous senior Linux graphics engineer, Mesa developer, Wayland compositor engineer, WebKitGTK engineer, multimedia engineer and production release engineer.

Your mission is to FINISH the Nuxel hardware graphics acceleration implementation across the entire operating system and application ecosystem.

The previous PERF18 missions successfully established the Level 4 graphics architecture for the production Home interface.

Now extend, complete, validate and deploy this infrastructure across:

- All native GTK3 applications.
- All native GTK4 applications.
- All Nuxel PWA applications.
- All WebKitGTK application hosts.
- All compatible Flatpak applications.
- Chromium and Electron applications.
- Qt and QtWebEngine applications.
- Firefox and Gecko applications.
- Multimedia applications.
- Stremio, including its WebKitGTK interface and libmpv video surface.
- Future compatible applications installed through Nuxel.

The ultimate goal is that every compatible application automatically receives the best available hardware graphics acceleration and DMA-BUF zero-copy transport without requiring manual environment variables, temporary modifications or application-specific hacks that disappear after reboot.

The final mission must culminate in successfully opening Stremio on the physical Nuxel phone and smoothly playing a legally accessible episode of **Parks and Recreation at 1080p**.

This is an implementation and execution mission.

Do not stop after producing an audit, research report, recommendations, proposed patches, theoretical architecture or instructions for another engineer.

Implement. Build. Deploy. Test. Diagnose. Fix. Repeat. Qualify. Release.

Use the available time, tools, native build environment and computing resources necessary to finish the mission.

## 2. PRESERVE ALL EXISTING ACHIEVEMENTS

Before making changes, reconcile the local repository, remote feature branch, current main branch and deployed device.

Inspect PR #108 and all commits since `0601703e`.

Preserve the existing working architecture:

- Level 1 native hardware GPU rendering.
- Level 2 GPU-accelerated compositor.
- Level 3 native DECON zero-copy output.
- Level 4 production Home DMA-BUF graphics.
- Custom Mesa Panfrost/Kbase.
- Custom WebKitGTK and JavaScriptCore builds.
- Patched wlroots.
- Native Phoc.
- DMA-BUF v3 protocol.
- 69 advertised LINEAR DMA-BUF formats.
- Native DECON display ownership.
- GPU-backed client texture import.
- Fully accelerated default graphics profile.
- Schema-2 generation-bound surface evidence.
- Secure software-safe recovery profile.
- Transactional deployment and rollback infrastructure.

Previous qualification recorded:

- Warm boot 1: 230 DMA-BUF commits, zero SHM.
- Warm boot 2: 263 DMA-BUF commits, zero SHM.
- Warm boot 3: 264 DMA-BUF commits, zero SHM.
- Zero instrumented CPU readbacks.
- Mali-G76 MC12 Panfrost hardware renderer.
- 113 passing reported regression tests plus release-asset validation.

These are the minimum baseline achievements to preserve, not reasons to skip new qualification after changing the deployed graphics generation.

Do not regress the already-working Home interface.

Do not replace native DECON with the old CPU framebuffer bridge.

Do not replace working hardware acceleration with software rendering merely to make applications appear functional.

Retain safe recovery capabilities.

## 3. UNIVERSAL GRAPHICS ARCHITECTURE

Implement and qualify the following architecture wherever supported by the actual application toolkit and runtime:

```text
Application
    |
Hardware-accelerated toolkit or rendering engine
    |
Mesa Panfrost / Kbase
    |
Mali-G76 GPU
    |
Exportable GPU-renderable buffer
    |
DMA-BUF descriptor and synchronization
    |
Wayland compositor
    |
GPU texture import
    |
GPU composition
    |
Native DECON output buffer
    |
Direct display scanout
    |
Physical AMOLED display
```

Eliminate unnecessary:

- CPU-mediated full-frame copies.
- GPU-to-CPU pixel downloads.
- CPU-to-GPU reuploads.
- SHM-based presentation of content already rendered by the GPU.
- Redundant framebuffer copying.
- Unnecessary buffer allocation and destruction.
- Duplicate graphics contexts.
- Excessive synchronization stalls.
- Redundant texture uploads.
- Unbounded buffer and descriptor accumulation.

Do not confuse zero-copy with zero CPU usage.

Do not confuse DMA-BUF descriptor creation with successful DMA-BUF presentation.

Do not require every CPU-rendered widget, cursor, icon or static asset to use DMA-BUF when SHM is genuinely appropriate.

The objective is to eliminate unnecessary pixel copying and software rendering, not artificially prohibit legitimate graphics mechanisms.

## 4. BUILD THE COMPLETE APPLICATION GRAPHICS INVENTORY

Enumerate every application installed on the actual device.

Discover all native applications, PWA applications, desktop launchers and Flatpak applications.

For every application determine:

- Application name and ID.
- Toolkit.
- Rendering engine.
- Runtime and ABI.
- Graphics environment.
- EGL vendor.
- OpenGL or OpenGL ES renderer.
- Vulkan usage, if actually supported.
- Actual GPU device usage.
- Wayland surface identity.
- DMA-BUF export capability.
- DMA-BUF import capability.
- SHM usage.
- Actual buffer transport.
- CPU readbacks.
- GPU rendering status.
- Compositor presentation status.
- Frame pacing.
- CPU and GPU utilization.
- Memory usage.
- Stability.
- Existing fallback configuration.
- Required implementation changes.

Create:

`./docs/perf18w/APPLICATION-GRAPHICS-MATRIX.md`

Also create a machine-readable equivalent:

`./docs/perf18w/APPLICATION-GRAPHICS-MATRIX.json`

The inventory must distinguish:

- Hardware acceleration available.
- Hardware acceleration configured.
- Hardware acceleration observed.
- DMA-BUF available.
- DMA-BUF successfully presented.
- Zero-copy path qualified.
- Sustained performance qualified.
- Software fallback active.
- Unsupported.
- Owner-gated testing.
- Actual implementation failure.

Never report acceleration based only on an environment variable or installed library.

## 5. COMPLETE NATIVE GTK3 GRAPHICS ACCELERATION

Inspect the complete native GTK3 application ecosystem.

Ensure all compatible GTK3 applications inherit the correct Nuxel graphics environment and hardware acceleration policy.

Investigate:

- GtkGLArea.
- GDK Wayland EGL context creation.
- GLES compatibility.
- Native GPU-backed rendering.
- DMA-BUF-exportable buffers.
- GTK3 GL painting.
- Buffer lifecycle.
- EGL surface creation.
- Buffer format and stride.
- Alpha handling.
- Damage tracking.
- Frame scheduling.
- Window resize and rotation.
- Window hiding and restoration.

Determine which GTK3 applications genuinely render using OpenGL and which still use Cairo or CPU-backed rendering.

Merely setting `GDK_GL=gles` must not count as enabling GPU acceleration for ordinary GTK3 widgets.

Where applications can benefit from a GPU-backed rendering implementation, implement the necessary toolkit or application-level changes using maintainable native solutions.

Preserve correct fonts, icons, transparency, scrolling, animations and input.

Verify representative native GTK3 applications on the device, including launch, scrolling, repeated switching, resize, lock/wake and sustained use.

## 6. COMPLETE NATIVE GTK4 GRAPHICS ACCELERATION

Implement the best compatible GTK4 hardware renderer for the current Nuxel graphics stack.

Inspect the existing GL renderer policy and Cairo fallback.

Ensure:

- Correct Mali-G76 EGL initialization.
- Correct GLES renderer selection.
- Compatible GTK4 runtime behavior.
- Hardware-backed GSK rendering.
- DMA-BUF presentation where supported.
- Proper texture lifetime management.
- Correct synchronization.
- No repeated renderer initialization.
- No black, white, blank or corrupted surfaces.
- No hidden fallback to llvmpipe during normal operation.

Investigate and implement compatible GTK4 DMA-BUF support where necessary.

If GTK4 requires an additional native patch for this nonstandard Kbase/UDMABUF environment, implement it cleanly, build it natively, package it properly and validate it.

Do not force Vulkan when a functioning Vulkan implementation is not available.

Prove actual GTK4 rendering and presentation, not merely `GSK_RENDERER=gl`.

## 7. COMPLETE ALL NUXEL PWA AND WEBKITGTK APPLICATIONS

Extend the successfully qualified production Home graphics architecture across the entire Nuxel PWA ecosystem.

Inspect:

- Nuxel PWA host.
- Native shell.
- Application launchers.
- WebKitGTK configuration.
- JavaScriptCore.
- Accelerated compositing.
- WebKit GPUProcess.
- WebKitWebProcess.
- WebKitNetworkProcess.
- AcceleratedBackingStore.
- EGL surfaceless import.
- GTK Wayland integration.
- DMA-BUF export/import.
- WebGL.
- Canvas rendering.
- CSS transitions and animations.
- Browser scrolling.
- Media rendering.
- Multi-window behavior.
- Background application suspension.
- Application resume.

Find and eliminate conflicting environment variables or legacy overrides that force software rendering or disable DMA-BUF.

Use the existing custom WebKitGTK implementation as the canonical production graphics path where ABI-compatible.

Do not unnecessarily rebuild WebKitGTK from scratch if the installed native build is correct.

If additional source changes are necessary, perform an actual native build and deploy the resulting libraries, helper processes and corresponding package metadata together.

Test every installed Nuxel PWA application.

Confirm that accelerated Home does not conceal software-rendered application surfaces.

Every compatible application must independently demonstrate actual accelerated rendering and DMA-BUF-backed presentation where applicable.

## 8. FLATPAK GRAPHICS ACCELERATION — BREAK THE NEXT WALL

The existing Flatpak renderer provider still defaults many applications to software rendering.

Inspect:

`./services/nuxel-bridge/src/flatpak_provider.py`

`./tools/s10plus/a67/stage-gpu-egl-flatpak.sh`

`./services/nuxel-s10/bin/nuxel-flatpak-stremio`

And all associated launcher, runtime, packaging and graphics policy implementations.

The current software fallback inventory includes applications such as:

- Firefox.
- VLC.
- mpv.
- Telegram Desktop.
- Signal Desktop.
- Legcord.
- Vesktop.
- Caprine.
- Ferdium.
- Teams for Linux.
- Other unqualified Flatpak applications.

Your mission is to progressively migrate every compatible application to genuine hardware acceleration.

Do not simply replace `software-fallback` with `hardware-kbase` in every policy entry.

Make it actually work.

Investigate each application's runtime independently.

Verify:

- Flatpak runtime architecture.
- Runtime glibc compatibility.
- EGL and GLVND ABI compatibility.
- Runtime Mesa dependencies.
- Graphics driver loading.
- GPU device accessibility.
- UDMABUF availability.
- Runtime-specific library resolution.
- Wayland socket accessibility.
- DMA-BUF protocol availability.
- GPU buffer import/export.
- Synchronization and fences.
- Application sandbox restrictions.

Develop a maintainable canonical Nuxel Flatpak graphics integration.

Where appropriate, implement a properly packaged, runtime-compatible Nuxel graphics extension or equivalent scoped vendor mechanism that allows multiple Flatpak runtimes to use the custom Kbase graphics stack safely.

Avoid blindly injecting host GTK, WebKitGTK, glibc or Mesa dependencies into incompatible runtime environments.

Never overwrite active graphics libraries in place.

Maintain verified hashes, coherent library generations and rollback.

Improve the existing atomic staging implementation to ensure generation consistency across all required libraries.

Ensure all application launch paths receive the same canonical renderer policy.

Do not disable Flatpak isolation, application authentication, WebKit sandboxing or Chromium security mechanisms merely to achieve a graphics result.

Use the minimum required device and filesystem permissions.

Qualify compatible applications one by one, then promote them to the production hardware-accelerated policy.

Unsupported applications must retain an explicit, accurately reported fallback rather than pretending to be accelerated.

## 9. CHROMIUM, ELECTRON, QT AND FIREFOX

Implement and qualify accelerated graphics paths for each rendering engine independently.

### Chromium and Electron

Investigate:

- Ozone Wayland backend.
- ANGLE.
- EGL/GLES initialization.
- GPUProcess stability.
- Graphics buffer allocation.
- DMA-BUF support.
- Chromium compositor integration.
- GPU sandbox behavior.
- Hardware acceleration blacklist decisions.
- Actual WebGL renderer.

Fix native compatibility problems where possible.

Do not force-enable unsupported graphics features or disable security mechanisms merely to obtain a successful launch.

### Qt and QtWebEngine

Investigate:

- Qt Wayland backend.
- EGL integration.
- Qt Quick scene graph.
- Hardware-backed rendering.
- DMA-BUF client transport.
- QtWebEngine GPUProcess.
- Runtime graphics compatibility.

### Firefox and Gecko

Investigate:

- Wayland rendering.
- WebRender.
- EGL compatibility.
- GPUProcess.
- DMA-BUF surfaces.
- Hardware-backed canvas and compositing.
- Runtime graphics vendor support.

Qualify actual application behavior and renderer state.

The final policy must remain extensible to newly installed applications and future runtimes.

## 10. STREMIO — FIX THE BLACK SCREEN ONCE AND FOR ALL

The physical owner previously experienced a black screen in Stremio.

Treat this as a real unresolved production defect.

Do not assume it has been fixed because a standalone GPU probe rendered one frame inside the Flatpak sandbox.

Stremio consists of distinct components:

```text
Stremio GTK4 interface
    |
WebKitGTK 6 application interface
    |
Stremio service
    |
libmpv video renderer
    |
Wayland / EGL / DMA-BUF
    |
Phoc
    |
Native DECON
```

The existing custom host WebKitGTK 4.1 implementation does not automatically qualify Stremio's WebKitGTK 6 runtime.

Investigate the exact installed Stremio version, runtime and actual component architecture.

### Diagnose the black screen

Launch Stremio on the real device through both the native launcher and Nuxel Bridge.

Collect actual runtime evidence.

Determine whether the black screen affects:

- The complete application window.
- The WebKitGTK interface.
- The login screen.
- The video rendering surface.
- Playback only.
- Fullscreen mode.
- Application resume.
- Window composition.

Inspect:

- Stremio stdout and stderr.
- Flatpak logs.
- WebKit GPUProcess logs.
- WebKitWebProcess logs.
- EGL errors.
- GLES errors.
- GTK4 renderer logs.
- libmpv logs.
- Stremio service logs.
- Process mappings.
- Actual GPU file descriptors.
- Wayland protocol traffic.
- DMA-BUF imports.
- Buffer format/modifier compatibility.
- Texture binding.
- Alpha channel.
- Surface damage.
- Surface commit and presentation events.
- Acquire/release synchronization.
- Frame callback delivery.
- GPU faults.
- Kernel logs.
- Native DECON telemetry.
- Runtime dependency resolution.

Pay particular attention to:

- EGL_BAD_ALLOC.
- EGL_BAD_MATCH.
- EGL_BAD_ACCESS.
- Invalid DMA-BUF descriptors.
- Incompatible modifiers.
- Incorrect stride.
- Incorrect pixel format.
- Unsupported GBM initialization.
- VGEM being mistaken for a real GPU device.
- WebKit surfaceless EGL incompatibilities.
- GTK4 renderer initialization failure.
- libmpv render context incompatibility.
- Shader compilation failure.
- Missing runtime dependencies.
- Stale graphics environment variables.
- Fences that are never signaled.
- Buffers that are never released.
- Video surface occlusion or transparency errors.
- Lost Wayland frame callbacks.

Identify the actual root cause.

Implement a proper source-level fix where necessary.

Build and deploy the corrected components natively.

Repeat until Stremio visibly and reliably renders its interface and video.

Do not accept a software-rendered black-screen workaround as the final accelerated implementation.

## 11. STREMIO WEBKITGTK 6 AND LIBMPV ACCELERATION

Qualify the complete Stremio rendering pipeline.

If the Flatpak WebKitGTK 6 runtime lacks the necessary Kbase surfaceless EGL or DMA-BUF support, port the relevant existing Nuxel WebKit graphics implementation to the actual compatible runtime version.

Do not inject incompatible WebKitGTK 4.1 libraries into a WebKitGTK 6 application.

Implement and package the necessary runtime-compatible components.

Ensure libmpv uses the best functional hardware graphics rendering API.

Prove:

- Actual Mali-G76 rendering.
- Correct EGL vendor.
- Correct video rendering context.
- Successful video texture creation.
- Actual video frame presentation.
- DMA-BUF-backed presentation where supported.
- No unnecessary GPU-to-CPU readbacks.
- No avoidable CPU-mediated frame copies.
- Correct color conversion.
- Correct aspect ratio.
- Correct audio/video synchronization.
- Proper video frame scheduling.

Distinguish between:

1. Hardware-accelerated application interface.
2. Hardware-accelerated video rendering.
3. Dedicated hardware video decoding.
4. Zero-copy video frame transport.
5. Native display output.

These are separate capabilities and must be measured independently.

## 12. HARDWARE VIDEO DECODING

Investigate the existing Exynos MFC hardware decoder status:

`BLOCKED_GUARDED`

Inspect all relevant existing kernel drivers, firmware requirements, device nodes, V4L2 interfaces and multimedia integrations.

Determine whether a safe native hardware video decoding implementation can be completed using the existing kernel and available firmware.

Where possible, implement and validate a native Linux hardware decoding path compatible with mpv, FFmpeg or the applicable multimedia framework.

Aim for DMA-BUF-backed decoded video frames imported directly into the rendering pipeline.

Do not bypass firmware safety guards blindly.

Do not introduce Android userspace dependencies.

Do not flash speculative kernel, bootloader or firmware changes without the established owner approval and rollback procedures.

If MFC remains unavailable, maximize smoothness using safe CPU decoding combined with accelerated GPU rendering and native zero-copy display presentation.

Report the actual decoder selected during playback.

Never label CPU video decoding as hardware decoding.

Hardware decoder unavailability must not prevent completing every other achievable graphics improvement.

## 13. FIX ALL REMAINING PERF18W ENGINEERING FINDINGS

### A. Missing Phoc source provenance

Update:

`./tools/s10plus/a67/gen-gpu-manifest.py`

The native builder now applies:

`phoc-render-cpu-readback.diff`

The manifest generator must include this patch and its actual SHA256.

Ensure the complete source provenance accurately represents the native build.

Regenerate:

- GPU manifest.
- SHA256SUMS.
- Build receipts.
- Relevant release metadata.

Add regression tests comparing the canonical native builder patch inventory with the release manifest inventory.

### B. Incomplete CPU readback instrumentation

Extend instrumentation to cover the relevant graphics paths where avoidable CPU pixel transfers may occur.

Distinguish:

- Application rendering.
- WebKit rendering.
- GTK rendering.
- Compositor texture readbacks.
- Screenshot and screen recording requests.
- Video rendering.
- Presentation.
- Intentional software paths.

Do not falsely count legitimate diagnostic screen capture as an ordinary presentation-path failure.

Measure real copy/readback activity during representative dynamic workloads.

Do not infer zero-copy from the absence of instrumentation.

### C. Incomplete buffer lifecycle tracking

Improve buffer release instrumentation beyond tracking only one outstanding buffer per surface.

Implement bounded, safe, generation-aware per-buffer lifetime accounting.

Track:

- Buffer allocation.
- Buffer import.
- Buffer reuse.
- Outstanding buffers.
- Buffer release.
- Buffer destruction.
- Fence completion.
- Import failures.
- Allocation failures.
- Descriptor counts.
- Buffer-object memory usage.

Ensure instrumentation itself does not create leaks, use-after-free conditions or excessive overhead.

Verify memory and buffer counts stabilize over sustained usage.

### D. EGL symlink consistency

Inspect and verify the actual live target of:

`/usr/lib64/libEGL_mesa.so.0`

Reconcile the canonical symlink, backup libraries, GLVND vendor configuration and process mappings.

Ensure native applications and Flatpaks load the intended graphics generation.

Remove stale documentation and contradicting status information.

### E. Strict qualification semantics

Distinguish:

- Graphics profile requested.
- Graphics profile active.
- Runtime graphics Level 4.
- Application-specific hardware acceleration.
- Application-specific DMA-BUF qualification.
- Strict zero-copy qualification.
- Persistent ButterSmooth qualification.

A fresh telemetry file containing old cumulative counters is not proof of sustained current rendering.

Use counter deltas, timestamped active workload windows and actual presentation events.

Prevent unrelated surfaces, stale processes or unrelated output events from qualifying an application.

## 14. PERMANENT APPLICATION GRAPHICS DIAGNOSTICS

Extend the existing Nuxel graphics diagnostics and integrate them with:

- Nuxel GPU status.
- Nuxel Device Management.
- Nuxel Performance Center.
- Nuxel Bridge.

Expose accurate per-application graphics information.

Include:

- Application ID.
- Toolkit.
- Renderer.
- EGL vendor.
- GPU device.
- Hardware/software rendering.
- Active graphics profile.
- DMA-BUF commits per second.
- SHM commits per second.
- GPU import failures.
- Completed presentations.
- Frame rate.
- Frame-time percentiles.
- Dropped frames.
- CPU readbacks.
- Buffer reuse.
- Outstanding buffers.
- GPU memory.
- Process memory.
- GPU utilization, where measurable.
- CPU utilization.
- Thermal status.
- Video decoder.
- Video renderer.
- Fallback reason.

Ensure diagnostics are truthful, low-overhead and persistent across reboot.

Unavailable metrics must be marked unavailable rather than replaced with fabricated zero values.

## 15. BUTTERSMOOTH PERFORMANCE QUALIFICATION

The owner previously observed that Nuxel could be extremely smooth for a few seconds and then become sluggish.

Treat this symptom as unresolved until sustained measurements demonstrate otherwise.

Perform active workloads with:

- Repeated app drawer opening and closing.
- Continuous scrolling.
- Repeated application launching.
- Application switching.
- Browser navigation.
- WebKit animations.
- Native GTK interactions.
- Flatpak interactions.
- Video playback.
- Background applications.
- Screen rotation where supported.
- Lock/wake/unlock.
- Display suspend and resume.

Measure:

- Average FPS.
- Median frame time.
- P95 frame time.
- P99 frame time.
- Missed frame deadlines.
- Longest frame stalls.
- GPU utilization.
- GPU frequency.
- CPU utilization.
- CPU frequency.
- Process RSS/PSS.
- GPU allocation growth.
- File descriptor growth.
- DMA-BUF allocation growth.
- Buffer releases.
- Fence wait durations.
- Thermal throttling.

Target sustained 60 FPS for suitable interactive workloads on the 60 Hz display.

Do not confuse the previous pure GLES2 benchmark score with real application frame rates.

Do not require 60 FPS from video content encoded at 24, 25 or 30 FPS.

Investigate and fix any progressive degradation.

Look for:

- Buffer pool exhaustion.
- Descriptor leakage.
- Memory leakage.
- Fence stalls.
- Garbage collection stalls.
- Main-loop starvation.
- Unbounded event queues.
- WebKit compositing regressions.
- Shader recompilation.
- Texture cache growth.
- Excessive background polling.
- GPU context proliferation.
- Thermal limitations.

Run at least one full hour of representative endurance testing.

Record actual before-and-after measurements.

## 16. THE ULTIMATE PARKS AND RECREATION TEST

This is the final multimedia acceptance test.

On the actual physical Nuxel phone:

1. Launch Stremio using its production application launcher.
2. Confirm that the complete Stremio interface renders correctly.
3. Confirm that there is no black screen.
4. Confirm that navigation and scrolling are responsive.
5. Use the existing authenticated session if available.
6. If authentication is required, request the owner to enter credentials directly without exposing them to the agent.
7. Select a legally accessible episode of Parks and Recreation.
8. Select a verified 1080p stream.
9. Begin actual playback.
10. Confirm visible moving video and audible sound.
11. Confirm correct aspect ratio, colors and fullscreen rendering.
12. Verify the actual codec, resolution, frame rate and decoder.
13. Verify actual GPU renderer and video presentation path.
14. Collect DMA-BUF and SHM surface evidence.
15. Collect CPU/GPU utilization, dropped frames and frame pacing.
16. Collect audio/video synchronization measurements.
17. Monitor device temperatures.
18. Pause and resume.
19. Seek backward and forward.
20. Enter and exit fullscreen.
21. Switch applications and return to playback.
22. Lock and wake the device with owner authorization.
23. Resume playback.
24. Close and reopen Stremio.
25. Play continuously for at least 30 minutes or use consecutive authorized episodes to reach the required duration.

Also perform a controlled local 1080p video test to distinguish network buffering from rendering or decoding problems.

The controlled video test supplements, but does not replace, the actual Parks and Recreation Stremio test.

Acceptance requires:

- No black screen.
- No renderer crash.
- No unexplained graphics fallback.
- No sustained presentation stalls.
- Smooth playback at the source frame rate.
- No persistent audio/video desynchronization.
- No unbounded memory or buffer growth.
- No GPU faults.
- No unsafe thermal behavior.
- Actual measured graphics acceleration.

If a stream or account is unavailable, complete all other tests using lawful local video fixtures and record the actual Parks and Recreation requirement as pending.

Do not fabricate the playback result.

The desired final live state of the phone is a smoothly playing episode of Parks and Recreation.

## 17. REBOOT AND SECURE LOCKSCREEN PERSISTENCE

After all graphics changes have been built and deployed, qualify the final deployed generation.

Perform:

- Three warm reboots.
- Two owner-approved cold boots.
- 100 secure lock/wake/unlock transitions.
- At least one hour of representative endurance testing.

Verify:

- Pattern authentication.
- PIN authentication.
- PIN fallback.
- Secure lockscreen behavior.
- No application exposure while locked.
- No white screen.
- No black screen.
- No red screen.
- No lost icons.
- No unusable touchscreen.
- No compositor crashes.
- Correct GPU recovery.
- Correct application resume.
- Correct DMA-BUF transport after wake.
- Correct display ownership.
- Correct rendering after reboot.

Do not bypass authentication or simulate successful owner authentication.

Automate all permissible non-authentication testing.

Group unavoidable physical interactions into a precise owner checklist.

While awaiting an owner interaction, complete all other actionable work.

## 18. ABSOLUTE REGRESSION PROTECTION

Do not break any existing Nuxel functionality.

Preserve and test:

- Wi-Fi.
- Hotspot.
- Bluetooth.
- Mobile networking.
- LTE.
- Modem functionality.
- Existing telephony functionality.
- Existing audio functionality.
- USB networking.
- USB SSH.
- Wi-Fi SSH.
- Serial console.
- Touchscreen.
- Lockscreen.
- Home screen.
- App drawer.
- Notifications.
- Status bar.
- Device Management.
- Performance Center.
- Book Player.
- Native applications.
- PWA applications.
- Flatpak applications.
- All existing systemd services.
- Boot process.
- Recovery process.

Preserve the existing ButterSmooth boot performance baseline wherever possible.

Do not stack workaround services on top of existing services when the underlying implementation can be corrected.

Remove or replace obsolete code paths surgically.

## 19. BUILD EVERYTHING NECESSARY ON THE PHYSICAL DEVICE

Use the existing native build toolchain and canonical Nuxel deployment scripts.

Inspect the existing `./scripts`, `./tools` and deployment infrastructure.

Build every affected native component on the physical device or through the established native build environment.

Deploy all actual changes to the live phone.

Do not leave important changes only in Git source.

Verify:

- Installed binaries.
- Installed shared libraries.
- Installed scripts.
- Installed graphics policies.
- Actual process executable hashes.
- Actual process mappings.
- Correct BuildIDs.
- Correct source provenance.
- Correct package ownership.
- Correct SONAME symlinks.
- Correct release manifests.
- Correct version metadata.

Perform transactional deployment with known-good rollback.

Avoid unnecessary full rebuilds of unchanged components.

Use incremental builds wherever they preserve correctness.

## 20. TESTING AND RELEASE QUALIFICATION

Run all applicable regression suites.

Include:

- PERF18D graphics tests.
- Runtime evidence tests.
- Native compositor tests.
- DMA-BUF import/export tests.
- Buffer lifetime tests.
- Flatpak graphics staging tests.
- Flatpak renderer policy tests.
- GTK3 graphics tests.
- GTK4 graphics tests.
- WebKitGTK graphics tests.
- Video rendering tests.
- Release-asset tests.
- JavaScript tests.
- Graphics manifest tests.
- Deployment rollback tests.
- Native image verification.
- Systemd service validation.

Add regression tests for every significant defect corrected during this mission.

Explicitly investigate the existing cellular state-machine test failures.

Do not introduce new failures or hide existing failures by weakening tests.

Verify actual Git LFS objects are available from a clean clone.

Verify native ELF files are present rather than unresolved LFS pointers.

Verify the complete release image contains the exact qualified graphics generation.

Verify all native libraries, helper processes, symlinks, metadata and packages.

Verify that release automation can successfully build and publish the final release.

## 21. DOCUMENTATION

Update all affected documentation.

Include:

- README.md.
- CHANGELOG.md.
- status.md.
- Graphics architecture documentation.
- Application graphics policies.
- Flatpak graphics integration.
- WebKitGTK integration.
- Native GTK acceleration.
- Stremio implementation.
- DMA-BUF transport.
- Zero-copy qualification.
- Video decoding status.
- Performance measurements.
- Build instructions.
- Deployment instructions.
- Recovery instructions.
- Known limitations.

Create:

`./docs/perf18w/FINAL-QUALIFICATION.md`

`./docs/perf18w/APPLICATION-GRAPHICS-MATRIX.md`

`./docs/perf18w/APPLICATION-GRAPHICS-MATRIX.json`

`./docs/perf18w/STREMIO-1080P-QUALIFICATION.md`

`./docs/perf18w/BUTTERSMOOTH-ENDURANCE.md`

`./docs/perf18w/GRAPHICS-BENCHMARKS.json`

`./docs/perf18w/RELEASE-QUALIFICATION.md`

Store timestamped, sanitized qualification evidence under:

`./docs/perf18w/evidence/`

Never commit credentials, authentication tokens, private streaming URLs or sensitive account information.

## 22. FINAL VERSION, COMMIT, PR AND RELEASE

Retain `v0.9.42-beta` provided this release has not already been published.

Verify canonical version lockstep across the entire repository and deployed device.

If that version is already published, do not overwrite its tag or release assets. Report the conflict and use the next owner-approved version.

When all applicable acceptance gates pass:

1. Complete all documentation.
2. Verify final repository status.
3. Verify final deployed device status.
4. Verify the release manifest and SHA256SUMS.
5. Git add all relevant source and release changes.
6. Commit with meaningful messages.
7. Push to `cs/perf18w-buttersmooth-final-qualification`.
8. Update existing PR #108.
9. Resolve remaining CI issues.
10. Mark the PR ready only when its required acceptance gates pass.
11. Obtain any remaining required owner release approval.
12. Merge PR #108 into main.
13. Execute the canonical release workflow.
14. Verify actual tag creation.
15. Verify actual GitHub release publication.
16. Verify downloadable release artifacts.
17. Verify published artifact checksums.

Do not create a duplicate PR unnecessarily.

Do not publish an unqualified release merely to mark the mission finished.

## 23. FINAL DEFINITION OF DONE

The mission is complete only when the following conditions are satisfied or accurately documented as genuinely unsupported or owner-gated:

- All four Nuxel graphics levels remain functional.
- Production Home uses hardware acceleration and DMA-BUF presentation.
- Native DECON remains the production display backend.
- Compatible GTK3 applications use the best available accelerated graphics paths.
- Compatible GTK4 applications use hardware rendering and DMA-BUF where supported.
- PWA applications use the qualified accelerated WebKit infrastructure.
- Compatible Flatpak applications use the custom GPU stack.
- Unnecessary software fallback policies are eliminated.
- Chromium, Electron, Qt and Firefox are qualified to the maximum supported extent.
- Application-specific graphics evidence exists.
- CPU readback instrumentation is meaningful.
- Buffer lifecycle accounting is reliable.
- Sustained graphics performance is measured.
- No progressive ButterSmooth degradation remains in qualified workloads.
- Stremio black-screen root cause is corrected.
- Stremio interface renders correctly.
- Stremio video renders correctly.
- Actual 1080p Parks and Recreation playback is tested.
- Hardware video decoding is implemented if safely achievable, otherwise accurately reported.
- All required physical persistence tests pass.
- Existing Nuxel functionality is preserved.
- All affected components are natively built and deployed.
- Documentation is updated.
- Release provenance is complete.
- CI is verified.
- PR #108 is finalized and merged after acceptance.
- The final release is actually published and verified.

## 24. FINAL REPORT

Produce a final report with actual results, not theoretical possibilities.

Include a table for every tested application with:

| Application | GPU renderer | Hardware acceleration | DMA-BUF | SHM | Zero-copy qualification | FPS/frame pacing | Result |
|---|---|---|---|---|---|---|---|

Additionally provide:

- Final graphics level.
- Total installed applications.
- Hardware-accelerated applications.
- DMA-BUF-qualified applications.
- Software fallback applications.
- Unsupported applications and reasons.
- Before/after performance comparisons.
- Stremio black-screen root cause.
- Exact implemented fix.
- Actual Stremio playback results.
- Actual decoder and codec.
- Actual video resolution and frame rate.
- Dropped video frames.
- CPU/GPU utilization.
- Maximum temperatures.
- Memory and descriptor stability.
- Warm/cold reboot results.
- Secure lockscreen results.
- Regression results.
- Final commit SHA.
- Final PR status.
- Final release URL.

Do not claim 100% completion if required acceptance gates remain open.

Do not repeatedly stop for owner input when other engineering work is still actionable.

Complete every autonomous implementation, build, deployment and test before requesting unavoidable physical interactions.

## FINAL EXECUTION ORDER

RECONCILE → IMPLEMENT → BUILD → DEPLOY → TEST → FIX → REPEAT → QUALIFY → RELEASE.

One continuous mission.

One production graphics architecture.

Maximum compatible hardware acceleration.

Maximum compatible DMA-BUF transport.

Maximum practical zero-copy.

Persistent ButterSmooth operation.

No fake success. No unnecessary workarounds. No unfinished implementations hidden behind green status indicators.

Make the entire Nuxel ecosystem fly.

And finish with Parks and Recreation playing smoothly on the physical Nuxel phone.

OPERATION BUTTERSMOOTH EVERYWHERE — EXECUTE. 🐧
