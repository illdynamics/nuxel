# NUXEL — PERF18W: OPERATION BUTTERSMOOTH PENGUIN — THE FINAL BOSS

## Penguin Factory × ButterSmooth Everywhere × PenguBench Full Monty × The Ultimate Ron Swanson Acceptance Test

**FINAL RELEASE TARGET: v0.9.44-beta**

RESUME THE MISSION IMMEDIATELY.

This is the ultimate combined implementation, compilation, deployment, graphics qualification, benchmarking and production release mission.

We are finishing the entire Operation ButterSmooth Penguin graphics implementation once and for all.

No more intermediate completion claims. No more research-only reports. No more partially deployed implementations. No more stopping after identifying a solution. No more release workflows left failing after the agent finishes.

Everything must be implemented, compiled, deployed, measured, qualified, documented, committed, pushed, merged and successfully released.

### Mission environment

- Repository: https://github.com/illdynamics/nuxel
- Local repository: `/Users/wicked/x/nuxel`
- Existing feature branch: `cs/perf18w-buttersmooth-final-qualification`
- Existing PR: #108 — verify its current status before proceeding.
- Final release: `v0.9.44-beta`
- Physical device: Samsung Galaxy S10+ SM-G975F, beyond2lte.
- SoC: Samsung Exynos 9820.
- GPU: ARM Mali-G76 MP12.
- Device SSH: `nuxel-s10`.
- Mac compilation infrastructure: `/Users/wicked/x/nuxel/.buildstreets/`
- Lima VM: `nuxel-buildstreet`.
- Lima storage: `/Users/wicked/x/nuxel-buildstreets/lima`
- Existing benchmark worktree: `/Users/wicked/x/nuxel-benchmarks`
- Existing device benchmark workspace: `/work/bench20261208/`
- Primary benchmark results document: `./scores.md`

Use the current feature branch and existing open PR. Do not create a separate PenguBench feature branch or a duplicate graphics PR.

If the branch or PR state has changed since this prompt was written, inspect the actual state and preserve all subsequent work. Do not reset to historical commits.

The owner authorizes all necessary implementation, compilation, testing, deployment, benchmark execution, compatibility fixes, Git operations, PR finalization, version updates, release creation and workflow repair within the safety boundaries of this mission.

Time and token consumption are not reasons to stop.

## 1. MANDATORY EXECUTION ORDER

Execute this mission in the following order:

1. Recover and finish the current WebKitGTK 6.0 compilation on the Mac.
2. Qualify the completed WebKitGTK runtime against the actual target ABI.
3. Package and preserve all required runtime artifacts.
4. Deploy the completed runtime to the Samsung.
5. Eliminate remaining Stremio launch and graphics integration defects.
6. Finish GPU acceleration and DMA-BUF zero-copy across all applicable applications.
7. Complete strict zero-copy instrumentation and buffer lifecycle improvements.
8. Complete persistent graphics qualification and regression testing.
9. Execute the entire PenguBench benchmark suite sequentially.
10. Finish all graphics testing with the ultimate Ron Swanson Stremio acceptance test.
11. Finalize all implementation and benchmark documentation.
12. Inspect and repair previous failed GitHub workflows before triggering the release workflow.
13. Git add, commit and push all qualified changes to the current feature branch.
14. Finalize and merge the existing graphics PR.
15. Version-bump the entire repository to v0.9.44-beta through the appropriate protected-branch release procedure.
16. Ensure the final release candidate is deployed and verified on the live Samsung.
17. Trigger the correct GitHub build and release workflow on main.
18. Monitor the workflow until it completes successfully.
19. Fix any workflow or build failures and rerun as necessary.
20. Verify the actual published v0.9.44-beta release and its artifacts.

No premature merging or release.

The Ron Swanson acceptance test is the final substantive graphics workload before Git finalization.

If any subsequent fix changes graphics behavior, rebuild, redeploy and repeat the affected qualification tests before releasing.

## 2. NON-INTERFERENCE AND RECOVERY GUARDRAILS

Before proceeding, inspect all active agents, worktrees, build processes and device operations.

Do not:

- Interrupt another agent's active compilation.
- Kill unrelated processes.
- Delete useful compiled objects or compiler caches.
- Modify another agent's active build directory.
- Switch branches in another agent's worktree.
- Launch competing builds in the same buildstreet.
- Run simultaneous official benchmarks on the Samsung.
- Reboot the phone during an active critical operation.
- Interrupt MEDIA PENGUIN, mobile networking, telephony, audio or other independent development missions.
- Overwrite concurrent changes.
- Disable thermal protection.
- Disable security mechanisms to make an application launch.
- Remove established rollback and recovery mechanisms.

Coordinate exclusive device access for deployment and official benchmark measurements.

Preserve the established TWRP and kernel rollback procedures.

Do not unnecessarily flash kernel images.

Do not introduce Android userspace dependencies.

Do not perform destructive cleanup of unrelated files.

## 3. RECOVER THE CURRENT PENGUIN FACTORY BUILD

The Penguin Factory already exists.

Use it.

The MacBook Pro M1 Max is the WebKitGTK compilation machine. The Samsung is the deployment and hardware qualification device.

Read:

`/Users/wicked/x/nuxel/.buildstreets/README.md`

Execute:

```bash
cd /Users/wicked/x/nuxel/.buildstreets

./scripts/status.sh
./scripts/doctor.sh
```

Inspect:

- Current GTK4 build process.
- Current Ninja progress.
- Current source version.
- Current source and patch hashes.
- Build identity.
- CMake cache.
- Compiler cache.
- Existing build receipts.
- Previous compilation logs.
- Current build locks.
- Physical Mac disk availability.
- Guest disk availability.
- VM memory consumption.
- Current SDK and target runtime revisions.

The original buildstreet used WebKitGTK 2.54.1. Subsequent investigation identified WebKitGTK 2.54.3 as the intended matching source version for the device's current GNOME Platform 50 runtime.

The expected target library revisions identified during the previous execution were:

```text
libwebkitgtk-6.0.so.4.19.6
libjavascriptcoregtk-6.0.so.1.8.10
```

Verify these against the actual live device and current build state.

Do not blindly revert the current 2.54.3 migration.

Do not assume matching filenames alone prove complete runtime compatibility.

If the current build is already compiling the correct version with the correct patches and configuration, allow it to finish.

Do not restart a valid active build.

If interrupted, resume incrementally.

```bash
./scripts/resume.sh gtk4
```

Only reconfigure or rebuild components when a demonstrated source, patch, ABI or configuration mismatch requires it.

Preserve useful compiler cache entries.

## 4. COMPLETE WEBKITGTK 6.0 ON THE MAC

The immediate priority is the GTK4/WebKitGTK API 6.0 buildstreet.

Use the native ARM64 Linux Lima environment and matching GNOME SDK 50 build environment.

Existing infrastructure:

- M1 Max host with 32 GB unified memory.
- Fedora Linux 43 AArch64 guest.
- Eight virtual CPU cores.
- Approximately 23 GiB guest RAM.
- Persistent compiler caching.
- Independent GTK3 and GTK4 buildstreets.
- Mandatory preflight.
- Build locking.
- Incremental compilation.
- Resume support.
- Packaging and verification.

Preserve independent version pins for GTK3 and GTK4 where their target environments differ.

Do not unnecessarily upgrade or rebuild the working GTK3 runtime merely because GTK4 requires WebKitGTK 2.54.3.

Verify the canonical source archive and its independently established checksum.

If using a Fedora source RPM as an archive provider, verify that its embedded upstream tarball matches the intended upstream release.

Do not accidentally inherit Fedora-specific build dependencies into the GNOME SDK build.

Preserve and correctly port all relevant Nuxel patches, including:

- Kbase surfaceless EGL integration.
- DMA-BUF allocation, import and export.
- GBM bypass where applicable.
- AcceleratedBackingStore integration.
- AcceleratedSurface integration.
- GPUProcess integration.
- Correct EGL image handling.
- Correct buffer ownership.
- Correct buffer release and synchronization.
- WTF Vector constructor fixes.
- Flite compatibility.
- Existing bwrap socket descriptor compatibility.

Validate effective build settings:

```text
USE_GTK4=ON
ENABLE_GPU_PROCESS=ON
USE_GBM=ON
USE_FLITE=OFF
ENABLE_SPEECH_SYNTHESIS=OFF
ENABLE_VIDEO=ON
ENABLE_WEB_AUDIO=ON
USE_GSTREAMER=ON
USE_VULKAN=OFF
```

Ensure these settings are recognized by the actual source version.

Do not use Apple-specific native CPU tuning.

The resulting binaries must run on the Samsung Exynos 9820.

If a fresh preflight is required:

```bash
cd /Users/wicked/x/nuxel/.buildstreets

./scripts/preflight.sh gtk4 &&
./scripts/build-gtk4.sh &&
./scripts/package.sh gtk4 &&
./scripts/verify.sh gtk4
```

If the source identity must change, use the existing synchronization tooling with the exact intended source and patch identity.

Do not use unverified moving source references.

Start with the configured safe compilation parallelism, normally `-j4`.

Monitor actual memory pressure before increasing parallelism.

Maintain sufficient physical Mac storage and a reasonable host safety reserve.

Do not confuse guest virtual disk availability with actual physical Mac storage.

Fix any remaining factory defects, including the previously observed `ELAPSED: unbound variable` interrupt-handling error.

If compilation fails:

1. Identify the actual failing source or build configuration.
2. Correct the root cause.
3. Update the canonical patch where applicable.
4. Update patch provenance.
5. Preserve compatible compiled objects.
6. Resume incrementally.
7. Continue until compilation and linking succeed.

Do not stop after fixing one compilation error.

Do not launch another full WebKitGTK build on the Samsung.

## 5. ABI AND RUNTIME QUALIFICATION

A successful Ninja build is not sufficient.

Verify every required runtime component:

- Linux AArch64 ELF architecture.
- Correct CPU instruction compatibility.
- Correct SONAMEs.
- GLIBC symbol version requirements.
- GLIBCXX symbol version requirements.
- GTK and GLib ABI.
- JavaScriptCore ABI.
- Complete direct and transitive dependency closure.
- RPATH and RUNPATH.
- WebKit helper executables.
- GPUProcess and WebProcess.
- Injected bundles.
- Runtime resources.
- Symbolic links.
- Executable permissions.
- Expected Nuxel patch integration.
- No unintended Flite dependency.
- No accidental Fedora-host-only dependencies.
- Successful target-runtime loader probes.

Verify dependency closure against the actual GNOME Platform runtime alone, plus explicitly packaged and approved Nuxel dependencies.

Do not treat libraries available only inside the SDK as available inside the production Flatpak runtime.

Ensure all WebKitGTK libraries, JavaScriptCore libraries, helpers and resources belong to the same compatible build generation.

Do not mix incompatible versions.

Mac-side ABI qualification is not Samsung-side hardware qualification.

## 6. PACKAGE AND PRESERVE ALL WEBKITGTK ARTIFACTS

Use the existing factory packaging and export tooling.

```bash
./scripts/package.sh gtk4
./scripts/verify.sh gtk4
./scripts/export-artifacts.sh
./scripts/backup.sh
```

Preserve the complete working GTK3 runtime and the newly compiled GTK4 runtime.

Rebuild GTK3 on the Mac only if shared patch changes or demonstrated qualification requirements make it necessary.

Integrate artifacts according to existing repository conventions under:

`release/s10plus/gpu/`

Prepare complete runtime archives containing:

- WebKitGTK libraries.
- JavaScriptCore libraries.
- Helper executables.
- GPUProcess where applicable.
- Injected bundles.
- Runtime resources.
- Symbolic links.
- Required licenses.
- Build receipts.
- Source manifests.
- Patch manifests.
- ABI qualification receipts.
- SHA-256 checksums.

Use Git LFS for appropriate large runtime artifacts.

Prepare the LFS inventory now, but defer the final feature-branch commit and push until the complete graphics and Ron Swanson acceptance tests pass.

Keep verified local backups until remote LFS hydration is proven.

Do not publish the previously incompatible Flite-enabled GTK4 build as the production runtime.

Do not commit:

- VM images.
- Compiler caches.
- Full build directories.
- Temporary objects.
- Local `.buildstreets/` infrastructure.
- Unnecessary generated files.

The factory must remain local and gitignored.

## 7. DEPLOY WEBKITGTK 6.0 TO THE LIVE SAMSUNG

Deploy the qualified Mac-built runtime using the existing Nuxel deployment infrastructure.

Inspect and use:

`tools/s10plus/a67/stage-webkitgtk6-gpu-flatpak.sh`

Also inspect:

- Native GTK3 deployment scripts.
- Graphics manifests.
- Flatpak launch policies.
- Stremio wrapper.
- Custom Mesa/Kbase staging.
- Existing rollback mechanisms.

Deployment must be:

- Atomic.
- Idempotent.
- Reproducible.
- Manifest-qualified.
- Reversible.
- Persistent across reboots.

Do not overwrite the entire GNOME Flatpak runtime.

Use scoped Nuxel runtime integration.

Preserve Flatpak sandbox isolation.

Preserve the bwrap socket descriptor fix.

Verify the actual loaded libraries using process maps and runtime diagnostics.

Do not assume a library is active merely because it exists on disk.

Launch Stremio as an initial integration smoke test.

Eliminate:

- Black screens.
- EGL_BAD_PARAMETER.
- Incorrect EGL vendor selection.
- Incorrect renderer selection.
- Missing runtime libraries.
- Helper process startup failures.
- GPUProcess initialization failures.
- DMA-BUF import failures.
- Incorrect buffer ownership.
- Synchronization defects.

Prove the actual Stremio WebKit WebView renders using the Mali-G76.

This initial smoke test is not the final Ron Swanson acceptance test.

The full episode playback acceptance test comes at the end of the benchmark campaign.

## 8. FINISH OPERATION BUTTERSMOOTH EVERYWHERE

Now finish the complete production graphics implementation.

Preserve the previously demonstrated Level 4 Home graphics path.

Historical evidence includes:

- Thousands of Home DMA-BUF commits.
- Zero SHM fallback commits on the qualified Home surface.
- Zero instrumented CPU readbacks.
- Zero observed import failures.
- Native Mali-G76 hardware rendering.
- Native Samsung DECON presentation.

Revalidate these claims against the actual current device.

Complete all remaining implementation work for:

### Level 1 — Native hardware rendering

- Actual Mali-G76 GPU rendering.
- Correct custom Mesa/Panfrost/Kbase integration.
- Correct EGL and OpenGL ES initialization.
- Stable rendering contexts.
- Correct hardware renderer selection.
- No unexpected llvmpipe or softpipe fallback.

### Level 2 — Accelerated compositor

- Phoc/wlroots GLES2 rendering.
- Hardware-accelerated Wayland composition.
- Correct surface composition.
- Stable buffer imports.
- Correct synchronization.
- Persistent compositor operation.
- No unexpected pixman fallback.

### Level 3 — Native DMA-BUF transport

- DMA-BUF allocation.
- DMA-BUF export.
- DMA-BUF import.
- Cross-process buffer sharing.
- Correct format and modifier negotiation.
- Correct file descriptor ownership.
- Correct buffer reuse.
- Correct release and fence handling.
- No unnecessary CPU pixel copies.

### Level 4 — Native display presentation and persistent zero-copy

- Qualified Samsung DECON presentation.
- Correct native presenter ownership.
- No competing framebuffer writers.
- No unnecessary CPU readback.
- No unnecessary SHM fallback.
- Persistent buffer lifecycle correctness.
- Stable long-running graphics operation.
- Correct direct scanout where actually supported and applicable.

Do not conflate GPU composition with direct scanout.

Do not claim zero-copy solely because DMA-BUF is present.

Prove the relevant rendering, transport, composition and presentation boundaries separately.

## 9. ENABLE ACCELERATION ACROSS ALL APPLICABLE APPLICATIONS

Inventory every installed and shipped Nuxel application.

Include:

- Native GTK3 applications.
- Native GTK4 applications.
- WebKitGTK 4.1 applications.
- WebKitGTK 6.0 applications.
- Nuxel Home.
- App drawer.
- Browser.
- PWA applications.
- Flatpak applications.
- Stremio.
- Media players.
- Other installed application frameworks.

Implement and deploy the correct graphics integration for every supported application category.

Prefer reusable framework-level integration over fragile individual application hacks.

Where applicable and available, enable:

- Native GPU rendering.
- GPU-backed application surfaces.
- Accelerated WebKit rendering.
- WebGL acceleration.
- DMA-BUF transport.
- Hardware-accelerated composition.
- Native DECON presentation.
- Zero-copy buffer sharing.
- Efficient buffer reuse.

Do not force incompatible rendering paths.

GTK3 Cairo widgets may legitimately use CPU rendering. A hardware-accelerated compositor does not automatically make every GTK3 widget GPU-rendered.

Likewise, an application that uses DMA-BUF does not automatically prove the absence of all intermediate copies.

For every application, document:

| Qualification field | Required evidence |
|---|---|
| Application and version | Actual installed application |
| Toolkit | GTK3, GTK4, WebKit, Flatpak or other |
| Rendering backend | Actual runtime backend |
| GPU renderer | Actual renderer identity |
| Application GPU rendering | Proven, unavailable or not applicable |
| Buffer transport | DMA-BUF, SHM or other |
| Compositor rendering | Actual active path |
| Display presentation | Actual active path |
| CPU readbacks | Measured or unavailable |
| Fallback behavior | Expected or unexpected |
| Stability | Actual test result |

Use explicit statuses:

- PASS — GPU accelerated.
- PASS — GPU accelerated with qualified DMA-BUF transport.
- PASS — qualified zero-copy path.
- PASS — legitimate software-rendered content with accelerated composition.
- NOT APPLICABLE.
- UNSUPPORTED — documented technical limitation.
- FAIL — implementation defect requiring correction.

Fix every achievable FAIL before proceeding.

Do not hide unsupported paths.

Do not disable legitimate safe fallbacks merely to improve a qualification counter.

The goal is maximum real hardware acceleration and zero-copy across the entire operating system wherever technically supported.

## 10. STRICT BUFFER LIFECYCLE AND ZERO-COPY INSTRUMENTATION

Complete the remaining instrumentation improvements.

Record actual:

- Buffer allocations.
- Buffer imports.
- Buffer exports.
- Buffer reuse.
- Buffer release.
- File descriptor ownership.
- Fence and synchronization behavior.
- DMA-BUF surface commits.
- SHM surface commits.
- Unknown buffer commits.
- CPU readbacks.
- GPU composition.
- Display presentation.
- Discarded frames.
- Import failures.
- Rendering failures.
- Presentation failures.

Track buffer lifecycle per surface and application where practical.

Ensure counters distinguish actual operations rather than inferred behavior.

Do not report unavailable metrics as zero.

Investigate:

- File descriptor leaks.
- Buffer leaks.
- GPU memory growth.
- Excessive allocations.
- Unnecessary CPU copies.
- Unnecessary readbacks.
- Incorrect synchronization.
- Recurring stalls.
- EGL failures.
- GPU faults.

Build and deploy every affected component.

Revalidate actual live behavior.

## 11. PERSISTENT BUTTERSMOOTH QUALIFICATION

Before the official benchmark campaign, complete persistent graphics and regression qualification.

Perform:

- One actual hour of mixed-use graphics endurance.
- Sustained Home and app drawer interaction.
- Repeated application launches.
- Repeated application switching.
- Browser interaction.
- At least 100 secure lock/unlock transitions.
- At least three warm reboot qualification cycles.
- Cold boot qualification with owner assistance where genuinely necessary.
- Frame pacing measurements.
- Buffer lifecycle measurements.
- File descriptor growth measurements.
- GPU memory growth measurements.
- Thermal stability measurements.

Measure actual presentation timing.

For a 60 Hz display, target the approximately 16.67 ms frame budget where workload and hardware permit.

Do not derive FPS from DMA-BUF commit counts.

Verify:

- No persistent black screens.
- No unexplained compositor crashes.
- No GPU hangs.
- No unexpected software fallback.
- No recurring sluggishness after initially smooth operation.
- No competing framebuffer writers.
- No secure lockscreen regression.
- No audio regression.
- No networking regression.
- No telephony regression.
- No USB regression.
- No regression in previously working native applications.

Preserve the previously achieved stable graphics baseline.

Fix defects, rebuild, deploy and repeat the affected tests.

## 12. PREPARE THE FULL PENGUBENCH CAMPAIGN

Once the graphics implementation is qualified, execute Operation PenguBench — The Full Monty.

Do not create a separate feature branch.

Integrate the benchmark tooling and results into the current graphics feature branch and existing PR.

Reuse:

`/Users/wicked/x/nuxel-benchmarks`

and:

`/work/bench20261208/`

where safe and appropriate.

Do not disturb another active worktree.

Inspect existing Project T-Rex implementation, results and PR status.

Integrate its completed changes without duplication or loss.

Preserve historical benchmark evidence.

Previously observed T-Rex sustained results:

| Run | FPS |
|---|---:|
| Sustained 01 | 57.189 |
| Sustained 02 | 58.110 |
| Sustained 03 | 58.568 |
| Sustained 04 | 59.063 |
| Sustained 05 | 59.884 |
| Sustained 06 | 58.818 |

Historical preliminary statistics:

- Mean: approximately 58.61 FPS.
- Median: approximately 58.69 FPS.
- Best sustained run: approximately 59.88 FPS.
- Successful sustained runs: 6/6.
- Preliminary peak: 61.04 FPS.

Preserve the historical native GLES2 result:

**218.8 FPS.**

Use final committed raw evidence as the authoritative baseline.

Do not overwrite historical scores.

Every new campaign must have a unique identity and complete provenance.

## 13. BENCHMARK LIVE DEVICE PREFLIGHT

Before official measurements, capture:

- Device model and SoC.
- Kernel version.
- Nuxel version.
- Git commit or exact candidate source identity.
- CPU topology.
- CPU frequencies.
- GPU model.
- GPU frequencies.
- GPU governor.
- GPU utilization.
- GPU temperature.
- RAM configuration.
- Memory/interconnect frequencies.
- Battery state.
- Display resolution.
- Display refresh rate.
- Active compositor.
- EGL vendor and version.
- OpenGL ES version.
- Actual renderer.
- Mesa commit.
- Kbase driver state.
- DMA-BUF support.
- Native DECON presentation.
- Graphics-safe latch state.
- Active WebKitGTK 4.1 and 6.0 versions.
- Hardware video decoding availability.

Expected hardware renderer:

`Mali-G76 MC12 (Panfrost)`

Reject official hardware benchmark results that accidentally use:

- llvmpipe.
- softpipe.
- Software rasterization.
- Unintended CPU fallback.
- Incorrect EGL libraries.
- Unintended remote rendering.
- Incorrect rendering devices.

Do not confuse VGEM with the physical GPU.

Capture the exact active graphics configuration before and after the benchmark campaign.

## 14. OFFICIAL BENCHMARK METHODOLOGY

Execute all official benchmarks sequentially.

For standardized GPU benchmark configurations:

- One warm-up run.
- Five official measured runs.
- Controlled starting temperature.
- Consistent display brightness.
- Consistent power conditions.
- Consistent graphics configuration.
- No competing workloads.
- Raw logs retained.

For browser and longer application benchmarks, use at least three measured runs where appropriate.

Record:

- Individual run results.
- Minimum.
- Maximum.
- Mean.
- Median.
- Standard deviation.
- Coefficient of variation.
- Thermal behavior.
- GPU utilization.
- CPU utilization.
- GPU frequencies.
- Memory usage.
- Errors.
- Failed runs.

Use median as the primary representative score.

Record best results separately.

Never cherry-pick the highest score.

Do not use refrigeration or artificial cooling for official scores.

Do not overclock.

Do not disable thermal protection.

Do not modify voltage tables or force unsafe frequencies.

Any separately authorized cooling experiment must be clearly labeled and excluded from the standard baseline.

Allow controlled cooldown intervals between independent official configurations.

Continuous endurance tests must remain uninterrupted.

## 15. EXECUTE ALL BENCHMARKS IN THIS EXACT ORDER

### PHASE 01 — GFXBench T-Rex 1080p Offscreen

Resolution: 1920 × 1080.

Historical stock Android reference: approximately 96 FPS, subject to independent verification.

Reuse the existing native GFXBench build and compatibility patches.

Expected test identifier:

`gl_trex_off`

Discover and verify the actual supported identifier.

Investigate the previous approximately 60 FPS clustering.

Determine whether it results from:

- Actual GPU throughput.
- Hidden frame pacing.
- EGL synchronization.
- Swap interval.
- CPU submission overhead.
- GPU frequency scaling.
- Memory bandwidth.
- Benchmark timing behavior.

Do not alter the standardized workload.

### PHASE 02 — GFXBench T-Rex Onscreen

Historical Android reference: approximately 58 FPS.

Verify actual display and rendering surface dimensions.

Verify physical presentation, GPU rendering, compositor integration and native DECON behavior.

Distinguish rendered frames from physically presented frames.

Document resolution and refresh-rate differences.

### PHASE 03 — GFXBench Manhattan 1080p Offscreen

Resolution: 1920 × 1080.

Historical Android reference: approximately 67 FPS.

Execute the complete standardized workload.

Verify shader compilation, required API support, rendering correctness, GPU utilization and GPU frequencies.

### PHASE 04 — GFXBench Manhattan Onscreen

Historical Android reference: approximately 53 FPS.

Execute at the actual active native display resolution.

Capture compositor and presentation evidence.

### PHASE 05 — GFXBench Manhattan ES 3.1 Offscreen

Resolution: 1920 × 1080.

Historical Android reference: approximately 67–68 FPS, subject to verification.

Verify actual required OpenGL ES 3.1 features.

Do not assume the reported OpenGL ES version guarantees correct implementation of every feature.

### PHASE 06 — GFXBench Manhattan ES 3.1 Onscreen

Historical Android reference: approximately 37 FPS.

Verify actual hardware rendering and presentation.

### PHASE 07 — GFXBench Car Chase Offscreen

Resolution: 1920 × 1080.

Historical Android reference: approximately 43 FPS.

Verify advanced OpenGL ES features, rendering correctness, performance and stability.

### PHASE 08 — GFXBench Car Chase Onscreen

Historical Android reference: approximately 23 FPS.

Execute at the actual active display resolution.

Record GPU rendering and physical presentation behavior.

### PHASE 09 — GFXBench Aztec Ruins

Execute all supported OpenGL ES variants:

- Normal Tier Offscreen.
- Normal Tier Onscreen.
- High Tier Offscreen.
- High Tier Onscreen.

Use standardized resolutions for each workload.

Historical candidate reference:

- High Tier 1440p Offscreen: approximately 17 FPS.

Verify exact workload version, graphics API and historical comparison configuration.

If Vulkan is already available and qualified, additional Vulkan variants may be measured separately.

Do not make Vulkan implementation a prerequisite for this mission.

Do not substitute Vulkan results for OpenGL ES results.

### GFXBench compatibility requirements

Discover actual supported benchmark identifiers.

Do not invent command-line identifiers.

Reuse existing legitimate benchmark assets, source trees, build artifacts and launchers.

Necessary compatibility fixes are authorized.

Do not:

- Simplify shaders.
- Remove geometry.
- Reduce texture quality.
- Change rendering workloads.
- Manipulate timing.
- Misrepresent unsupported workloads as successful.

If a workload remains genuinely unsupported after reasonable compatibility work, document the precise blocker and continue with the remaining benchmarks.

An unsupported benchmark is not permission to fabricate a result.

## 16. PHASE 10 — GLMARK2 ES2 WAYLAND

Official upstream:

https://github.com/glmark2/glmark2

Install or build a native ARM64 `glmark2-es2-wayland` executable.

Use the actual Nuxel Wayland session and native graphics libraries.

Verify the renderer before each configuration.

Execute the complete default benchmark suite.

### Test A — Standard baseline

800 × 600:

```bash
glmark2-es2-wayland --size 800x600
```

### Test B — Mobile Linux comparison

720 × 1440:

```bash
glmark2-es2-wayland --size 720x1440
```

Verify actual rendering dimensions and fullscreen requirements for external comparisons.

### Test C — Native fullscreen

```bash
glmark2-es2-wayland --fullscreen
```

Record actual display resolution.

### Test D — 1080p offscreen

If supported:

```bash
glmark2-es2-wayland --off-screen --size 1920x1080
```

### Test E — Sustained GLMark2 endurance

Execute repeated complete GLMark2 cycles for at least 15 uninterrupted minutes.

Record:

- Aggregate GLMark2 score.
- Individual scene FPS.
- Renderer.
- Resolution.
- Swap mode.
- GPU utilization.
- GPU frequency.
- Temperature.
- Compositor behavior.
- Performance retention.

Keep uncapped diagnostic configurations separate from standardized results.

Do not confuse aggregate GLMark2 scores with physical display FPS.

### Mobile Linux comparison

Find independently verifiable comparable results for:

- PinePhone.
- PinePhone Pro.
- Purism Librem 5.
- postmarketOS.
- Mobian.
- Ubuntu Touch.
- Sailfish OS.
- Droidian.
- PureOS.
- Other relevant ARM64 Linux devices.

Previously identified candidate results:

- PinePhone: approximately 73.
- Librem 5: approximately 178.
- Reported configuration: 720 × 1440 fullscreen.

Independently verify these before publication.

Do not claim operating system superiority when results primarily reflect different GPU hardware.

## 17. PHASE 11 — NATIVE NUXEL GLES2 BENCHMARK

Reproduce the previous 218.8 FPS native OpenGL ES 2.0 result.

Locate and reuse:

`tools/s10plus/a67/nuxel-gles-bench.c`

Inspect actual supported arguments.

Preserve the original benchmark workload.

Execute at:

- 256 × 256.
- 512 × 512.
- 1024 × 1024.
- 2048 × 2048.

For each resolution:

- One warm-up.
- Five measured runs.
- Identical benchmark duration.
- Identical shader workload.
- GPU telemetry.
- Rendering correctness checks.

Additionally execute a sustained run at the original 218.8 FPS configuration.

Record:

- FPS.
- Frame time.
- Renderer.
- OpenGL ES version.
- Resolution.
- Shader configuration.
- GL errors.
- GPU frequency.
- GPU utilization.
- Thermal behavior.

Compare against the historical result only when workload and configuration match.

Do not compare this synthetic benchmark directly with GFXBench T-Rex FPS.

## 18. PHASE 12 — WEBKITGTK BROWSER BENCHMARKS

The final browser benchmark campaign must use the newly qualified production graphics stack.

Do not benchmark an obsolete WebKitGTK runtime and label it as the new build.

Where practical, measure both native WebKitGTK 4.1 and WebKitGTK 6.0 configurations separately.

Record the actual loaded runtime and renderer.

### Test A — Speedometer 3

https://browserbench.org/Speedometer3.0/

Execute at least three measured runs.

Record exact benchmark version, overall score, CPU utilization, memory usage and thermal behavior.

### Test B — JetStream 2

https://browserbench.org/JetStream/

Measure JavaScript and WebAssembly performance.

Record exact version and individual results.

### Test C — MotionMark

https://browserbench.org/MotionMark/

Measure browser graphics and animation performance.

Prove actual hardware acceleration.

### Test D — WebGL Aquarium

Use a legitimate reproducible implementation.

Execute:

- 100 fish.
- 500 fish.
- 1,000 fish.
- 2,000 fish.
- 5,000 fish.
- 10,000 fish.
- 20,000 fish where supported.

Record:

- Average FPS.
- Frame pacing.
- GPU utilization.
- CPU utilization.
- GPU memory.
- Browser process memory.
- Rendering errors.
- DMA-BUF evidence.

Execute a sustained 15-minute Aquarium workload at an appropriate supported fish count.

Determine whether browser graphics performance deteriorates over time.

Investigate and correct any recurring smooth-then-sluggish behavior.

## 19. PHASE 13 — DMA-BUF AND ZERO-COPY STRESS QUALIFICATION

Reuse existing Nuxel DMA-BUF diagnostic tooling.

Locate:

- DMA-BUF import stress tests.
- DMA-BUF render stress tests.
- Wayland surface tracing.
- Phoc surface evidence instrumentation.
- Native DECON diagnostics.

Execute supported stress campaigns at:

- 3,000 operations.
- 10,000 operations.
- 50,000 operations.

Record:

- Successful allocations.
- Successful imports.
- Successful exports.
- Buffer reuse.
- Buffer releases.
- Import failures.
- Rendering failures.
- Presentation failures.
- File descriptor growth.
- Memory growth.
- GPU faults.
- Synchronization failures.

Verify sustained DMA-BUF transport on actual supported application surfaces.

Record SHM fallback commits separately.

Preserve the distinction between:

- GPU rendering.
- DMA-BUF transport.
- GPU composition.
- Native display presentation.
- Direct scanout.
- Hardware overlays.
- CPU readbacks.

Do not report unavailable instrumentation as successful zero-valued measurements.

## 20. PHASE 14 — REAL-WORLD UI PERFORMANCE

Measure actual Nuxel user experience.

Test:

- Home screen.
- App drawer.
- App drawer scrolling.
- Application launch.
- Application switching.
- Lock screen.
- Unlock animation.
- Notification panel.
- Settings scrolling.
- Browser scrolling.
- GTK application responsiveness.

Execute at least 100 repeated UI transitions where safely automatable.

Perform sustained UI testing for at least 30 minutes.

Capture actual presentation timestamps.

Calculate where supported:

- Average presented FPS.
- Median frame time.
- P95 frame time.
- P99 frame time.
- Missed frame deadlines.
- Jank frequency.
- Longest frame stall.
- Input-to-presentation latency.

Target physical display deadline:

16.67 milliseconds at 60 Hz.

Do not derive per-frame latency percentiles from aggregate one-second compositor counters.

Do not invent touch-to-photon measurements without appropriate instrumentation.

## 21. PHASE 15 — SUSTAINED GRAPHICS AND THERMAL ENDURANCE

Execute at least one uninterrupted 30-minute demanding native graphics workload.

Measure:

- Initial FPS.
- Five-minute FPS.
- Ten-minute FPS.
- Fifteen-minute FPS.
- Thirty-minute FPS.
- GPU temperature.
- GPU clock frequency.
- GPU utilization.
- CPU temperatures.
- CPU frequencies.
- Battery temperature.
- Battery current.
- Memory growth.
- GPU memory growth.
- Thermal throttling.
- Rendering stability.

Calculate sustained performance retention.

Keep all stock thermal protections active.

This test must establish actual continuous thermal endurance rather than performance with repeated cooling intervals.

## 22. PHASE 16 — THE ULTIMATE RON SWANSON ACCEPTANCE TEST

THIS IS THE FINAL GRAPHICS ACCEPTANCE GATE.

Everything preceding this test must be implemented, deployed and qualified.

Launch the actual Stremio Flatpak application on the physical Samsung Galaxy S10+ running Nuxel.

Not a desktop simulation.

Not a browser substitute.

Not a screenshot.

Not a local video player substitute.

The actual Stremio Flatpak application.

Verify:

- Stremio launches successfully.
- No black screen remains.
- No EGL_BAD_PARAMETER occurs.
- The actual WebKit WebView renders.
- The corrected Mac-built WebKitGTK 6.0 runtime is loaded.
- The actual Mali-G76 GPU is being used.
- The intended custom Mesa/Kbase implementation is loaded.
- DMA-BUF presentation works where applicable.
- libmpv uses the intended GPU rendering path.
- Audio playback works.
- Video playback works.
- The application remains responsive.

Open a legally accessible episode of:

**PARKS AND RECREATION — 1080p.**

Use the owner's legitimately accessible content.

Request owner authentication only when genuinely required.

Play one complete episode and accumulate at least 30 minutes of actual playback qualification.

If the episode is shorter than 30 minutes, continue playback or replay sufficient content to complete the required duration.

Test:

- Initial playback.
- Pause and resume.
- Seeking forward.
- Seeking backward.
- Fullscreen playback.
- Exiting fullscreen.
- Volume adjustment.
- Subtitle rendering where available.
- Switching between Stremio and Home.
- Returning to playback.
- Repeated playback startup.
- Application responsiveness during playback.

Capture:

- Actual video resolution.
- Video codec.
- Source frame rate.
- Actual decoded frame rate.
- Dropped frames.
- Late frames.
- Audio/video synchronization.
- Audio interruptions.
- Buffering events.
- CPU utilization.
- GPU utilization.
- GPU temperature.
- CPU temperatures.
- Decoder implementation.
- Video rendering implementation.
- Actual GPU renderer.
- DMA-BUF import evidence.
- DMA-BUF presentation evidence.
- WebKitGTK rendering path.
- Compositor presentation evidence.
- Native DECON presentation.
- Memory consumption.
- File descriptor lifecycle.
- EGL errors.
- GPU faults.
- Application crashes.

Distinguish network buffering from rendering and decoding problems.

Distinguish:

- Software video decoding.
- Hardware video decoding.
- Hybrid decoding.
- GPU-accelerated video rendering.
- Zero-copy presentation.

Native MFC hardware video decoding remains a separate future mission, PERF19 — Operation Penguin Cinema.

Preserve the existing MFC firmware guard.

Do not disable that guard merely to claim hardware video decoding.

Smooth CPU-decoded video with qualified GPU rendering and DMA-BUF presentation is acceptable for this graphics mission.

### Ron Swanson acceptance criteria

- Actual Stremio Flatpak playback.
- Actual 1080p Parks and Recreation content.
- Actual moving video.
- Audible playback.
- No persistent black screen.
- No crashes.
- No frozen display.
- No persistent audio interruptions.
- No severe audio/video desynchronization.
- No GPU resets.
- No uncontrolled memory growth.
- No unexpected compositor failure.
- Playback statistics recorded.
- Remaining choppiness quantified and corrected where achievable.
- At least 30 minutes of playback qualification.
- Actual qualified GPU rendering and applicable DMA-BUF evidence.

If Stremio or the requested content is temporarily unavailable, continue all other achievable work and use a legitimate local video only as a diagnostic fallback.

A local video test does not satisfy the final Ron Swanson acceptance gate.

Do not merge or declare the complete mission successful while this mandatory application-specific acceptance test remains pending.

Ron Swanson must actually appear on the Samsung display.

Ron Swanson does not accept imaginary benchmarks.

## 23. COMPLETE SYSTEM TELEMETRY

Capture timestamped telemetry throughout official measurements.

### GPU telemetry

- Actual frequency.
- Available frequencies.
- Utilization.
- Governor.
- Temperature.
- Runtime power state.
- GPU memory usage.
- Faults.
- Resets.

### CPU telemetry

- Individual core utilization.
- BIG cluster frequency.
- MID cluster frequency.
- LITTLE cluster frequency.
- Temperatures.
- Governors.
- Thermal restrictions.

### Memory telemetry

- Total RAM.
- Available RAM.
- Swap usage.
- Process RSS.
- Compositor memory.
- Browser memory.
- Memory/interconnect frequencies.
- File descriptor counts.

### Battery telemetry

- Battery percentage.
- Temperature.
- Charging state.
- Current.
- Voltage.
- Estimated power consumption only where measurement units are validated.

### Graphics telemetry

- DMA-BUF commits.
- SHM commits.
- Unknown buffer commits.
- Imports.
- Import failures.
- Draws.
- Presentation completions.
- Discarded frames.
- GPU synchronization errors.

Use existing Nuxel instrumentation wherever possible.

Avoid high-overhead polling that materially changes performance.

## 24. CREATE THE ULTIMATE PERFORMANCE LEADERBOARD

Update root `./scores.md`.

Preserve historical campaigns.

Add a new complete campaign for the final v0.9.44-beta graphics implementation.

### Standardized mobile GPU performance

Include:

| Benchmark | Nuxel median | Nuxel best | Historical Android reference |
|---|---|---|---|
| T-Rex 1080p Offscreen | Measured | Measured | 96 FPS |
| T-Rex Onscreen | Measured | Measured | 58 FPS |
| Manhattan 1080p Offscreen | Measured | Measured | 67 FPS |
| Manhattan Onscreen | Measured | Measured | 53 FPS |
| Manhattan ES 3.1 Offscreen | Measured | Measured | 67–68 FPS |
| Manhattan ES 3.1 Onscreen | Measured | Measured | 37 FPS |
| Car Chase Offscreen | Measured | Measured | 43 FPS |
| Car Chase Onscreen | Measured | Measured | 23 FPS |
| Aztec Ruins Normal Offscreen | Measured | Measured | Verify |
| Aztec Ruins Normal Onscreen | Measured | Measured | Verify |
| Aztec Ruins High Offscreen | Measured | Measured | Approximately 17 FPS |
| Aztec Ruins High Onscreen | Measured | Measured | Verify |

The historical reference values are candidates, not independently established facts.

Verify benchmark version, resolution, graphics API, device variant and source before publishing comparisons.

Only calculate relative performance percentages for sufficiently comparable configurations.

### Native Linux graphics performance

Include:

- GLMark2 ES2 Wayland 800 × 600.
- GLMark2 ES2 Wayland 720 × 1440.
- GLMark2 ES2 Wayland fullscreen.
- GLMark2 ES2 1080p offscreen.
- Native GLES2 256 × 256.
- Native GLES2 512 × 512.
- Native GLES2 1024 × 1024.
- Native GLES2 2048 × 2048.
- Sustained native GLES2 result.
- Sustained GLMark2 result.

### Browser performance

Include:

- Speedometer 3.
- JetStream 2.
- MotionMark.
- WebGL Aquarium at every tested fish count.
- Sustained Aquarium results.
- Separate GTK3 and GTK4 runtime results where measured.

### Real-world performance

Include:

- Home frame pacing.
- App drawer frame pacing.
- Application switching.
- Input responsiveness.
- DMA-BUF import stress.
- DMA-BUF rendering stress.
- Sustained GPU performance.
- Peak GPU temperature.
- Performance retention.
- Stremio 1080p playback.
- Dropped video frames.
- Audio/video synchronization.
- Hardware decoding status.
- Native DECON presentation.
- Ron Swanson acceptance status.

Use actual measured values.

Do not leave fabricated placeholder scores in the final report.

Explicitly identify unsupported configurations.

## 25. CREATE REUSABLE PENGUBENCH TOOLING

Extend existing tooling into a coherent reusable suite.

Suggested location:

`./tools/benchmarks/`

Include:

- Environment verification.
- Benchmark discovery.
- GFXBench runner.
- GLMark2 runner.
- Native GLES2 runner.
- Browser benchmark helpers.
- Telemetry collector.
- DMA-BUF stress runner.
- Statistical analysis.
- Results validation.
- Markdown report generation.
- Machine-readable export.
- Documentation.

Prefer a single orchestration entry point supporting:

- Individual benchmark execution.
- Complete campaign execution.
- Dry-run.
- Resume after interruption.
- Configuration selection.
- Results validation.
- Report generation.

Reuse and improve existing working tooling.

Do not unnecessarily replace it.

Make the generic benchmark tooling distribution-independent where practical.

Keep Nuxel-specific instrumentation as an optional extension.

## 26. PRESERVE RAW EVIDENCE

Store raw evidence under the established benchmark results directory.

Include:

- Raw benchmark output.
- JSON results.
- Telemetry JSONL.
- Environment manifests.
- Benchmark versions.
- Build provenance.
- SHA-256 checksums.
- Before and after device snapshots.
- Statistical summaries.
- Rendering errors.
- Unsupported workload explanations.
- Reproduction commands.
- Per-application graphics qualification matrix.
- Ron Swanson acceptance receipt.

Do not commit:

- Credentials.
- Authentication tokens.
- Personal data.
- Copyright-restricted video content.
- Restricted benchmark assets.
- Large generated build directories.
- Unnecessary compiled binaries.
- Temporary files.

Respect third-party licensing.

Do not include the actual Parks and Recreation episode in the repository or release artifacts.

## 27. FINAL LIVE DEVICE REGRESSION CHECK

After the Ron Swanson acceptance test, perform non-disruptive health and cleanup checks.

Verify:

- Home screen.
- App drawer.
- Touch input.
- Display brightness.
- Lock screen.
- Wi-Fi.
- Existing audio functionality.
- Existing mobile networking state.
- Existing telephony state.
- Hardware GPU acceleration.
- DMA-BUF transport.
- Native DECON presentation.
- Phoc stability.
- Browser functionality.
- No unexpected GPU faults.
- No persistent benchmark processes.
- No permanent benchmark-only settings.
- No unexpected memory growth.

Restore any temporary benchmark configuration.

Compare against the preflight baseline.

If production changes are necessary, rebuild and deploy them.

Repeat affected benchmarks and the Ron Swanson acceptance test if graphics behavior has changed.

Do not leave the live phone in a benchmark-only configuration.

## 28. UPDATE THE PENGUIN FACTORY

Record actual Mac build experience.

Include:

- WebKitGTK source version.
- GTK4 build duration.
- GTK3 build duration if rebuilt.
- Peak memory usage.
- Ninja parallelism.
- Physical Mac disk usage.
- Guest disk usage.
- Compiler cache statistics.
- Packaging duration.
- Deployment duration.
- ABI qualification results.
- Samsung hardware qualification results.

Preserve corrected:

- Build flags.
- Runtime pins.
- SDK configuration.
- Dependency preflight.
- Source synchronization.
- Compiler caching.
- Resume behavior.
- Packaging.
- Artifact verification.
- Export behavior.

Update the local factory README.

Back up the corrected factory configuration.

Keep `.buildstreets/` gitignored.

The next WebKitGTK build must benefit from everything learned during this mission.

## 29. INVESTIGATE AND FIX PREVIOUS GITHUB WORKFLOW FAILURES

THIS IS MANDATORY BEFORE TRIGGERING THE NEW RELEASE WORKFLOW.

Do not blindly trigger another workflow and hope it works.

Inspect:

- Recent failed GitHub Actions runs on main.
- Recent failed build workflows.
- Recent failed release workflows.
- Recent failed tag workflows.
- Failed jobs and individual step logs.
- Existing workflow YAML files.
- Relevant build and release scripts.
- `./wf.md` if present.
- Existing workflow failure documentation.

Use GitHub CLI or available GitHub tooling.

Example inspection commands:

```bash
gh run list --branch main --limit 30
gh workflow list
gh run view <FAILED-RUN-ID>
gh run view <FAILED-RUN-ID> --log-failed
```

Discover actual workflow names and identifiers.

For every relevant previous failure:

1. Identify the failed workflow.
2. Identify the failed job.
3. Identify the failed step.
4. Read the actual error.
5. Determine the root cause.
6. Implement the necessary correction.
7. Validate the correction locally where possible.
8. Add regression protection where appropriate.
9. Document the failure and its resolution.

Inspect specifically:

- Git LFS hydration.
- Large runtime artifact availability.
- Missing dependencies.
- Build script failures.
- Incorrect paths.
- Permissions.
- Shell errors.
- Incorrect workflow inputs.
- Runner architecture.
- Artifact upload paths.
- Artifact size limits.
- Release asset naming.
- Version extraction.
- Tag creation.
- Existing tag conflicts.
- Release creation.
- Workflow token permissions.
- Checkout configuration.
- Submodules where applicable.
- SHA-256 verification.
- Build and release job dependencies.

Do not hide failures using `continue-on-error`.

Do not remove meaningful tests merely to obtain a green workflow.

Do not replace real compilation with placeholder artifact generation.

Do not publish incomplete artifacts.

Validate that the workflow will build and package the latest qualified source revision and correct Git LFS runtime artifacts.

Integrate the workflow fixes into the current feature branch before finalizing the graphics PR wherever possible.

## 30. COMPLETE ALL REPOSITORY DOCUMENTATION

Update all affected documentation.

Include:

- Final graphics architecture.
- All four graphics qualification levels.
- Native Mesa/Panfrost/Kbase integration.
- GTK3 WebKitGTK runtime version.
- GTK4 WebKitGTK runtime version.
- Mac build provenance.
- Exact source and patch hashes.
- ABI verification.
- Git LFS artifact inventory.
- Deployment instructions.
- Rollback instructions.
- Application acceleration matrix.
- Strict zero-copy evidence.
- DMA-BUF lifecycle evidence.
- Frame pacing results.
- Endurance results.
- Benchmark methodology.
- Complete benchmark scorecard.
- Android reference comparisons.
- Mobile Linux comparisons.
- Stremio qualification.
- Ron Swanson acceptance results.
- Workflow failure corrections.
- Known remaining limitations.
- Future optimization opportunities.

Update:

- Root README where applicable.
- `./scores.md`.
- Graphics documentation.
- Performance documentation.
- Benchmark documentation.
- Relevant changelog.
- Release notes.
- Manifests.
- Checksums.
- Regression tests.

Preserve historical version references in historical evidence.

Do not rewrite historical results as if they were measured on the final version.

## 31. FINAL FEATURE BRANCH COMMIT AND PUSH

Only after the complete graphics implementation, benchmark campaign and mandatory Ron Swanson acceptance test pass, finalize the current feature branch.

Fetch the latest main.

Inspect concurrent changes.

Resolve conflicts carefully.

Do not overwrite unrelated development.

Review the complete diff.

Execute all relevant tests.

Use:

```bash
git status
git diff --stat
git diff --check
```

Verify Git LFS tracking.

```bash
git lfs status
git lfs ls-files
git lfs fsck
```

Stage all mission-related changes.

Use `git add -A` only if the worktree contains no unrelated changes. Otherwise stage the complete mission changes explicitly.

```bash
git add -A
git diff --cached --stat
git diff --cached --check
```

Commit the complete implementation, artifacts, benchmarks, documentation and workflow corrections.

Suggested commit message:

```bash
git commit -m "feat(graphics): complete ButterSmooth Penguin, PenguBench and Ron Swanson qualification"
```

Push to the existing feature branch:

```bash
git push -u origin cs/perf18w-buttersmooth-final-qualification
```

Ensure required Git LFS objects are uploaded.

Perform an independent checkout and hydration test.

Verify actual runtime binaries and checksums, not merely LFS pointer files.

Retain local backups until remote artifact preservation is proven.

## 32. FINALIZE AND MERGE THE EXISTING PR

Use the existing open graphics PR, expected PR #108.

Do not create a duplicate graphics PR.

Update its description with:

- Executive summary.
- Final implementation.
- WebKitGTK 6.0 Mac compilation.
- Runtime qualification.
- All-application graphics qualification.
- Complete benchmark scorecard.
- DMA-BUF and zero-copy evidence.
- Sustained performance.
- Thermal behavior.
- Ron Swanson acceptance results.
- Regression results.
- Git LFS inventory.
- Workflow corrections.
- Known limitations.
- Reproduction instructions.

Ensure all required CI and repository checks pass.

Resolve merge conflicts without overwriting concurrent Nuxel development.

The owner authorizes merging the existing PR once all required acceptance criteria are satisfied.

Merge the PR into main.

Verify:

- PR is merged.
- Final implementation is present on main.
- Runtime artifacts are present on main.
- Git LFS objects are available.
- Benchmark tooling is present.
- `scores.md` is present.
- Benchmark evidence is present.
- Documentation is present.
- Workflow corrections are present.

Do not merge incomplete graphics work.

## 33. VERSION-BUMP THE ENTIRE REPOSITORY TO v0.9.44-beta

The explicitly authorized final release target is:

**v0.9.44-beta**

Do not use the older v0.9.42-beta target from the original graphics mission.

Do not automatically increment to an unrelated version.

After merging the completed graphics PR, fetch the latest main and inspect the authoritative version state.

Update every canonical current-version location according to repository conventions.

Include:

- VERSION files.
- `/usr/share/nuxel/VERSION` deployment metadata.
- Release metadata.
- Build metadata.
- Package metadata.
- Installer metadata where applicable.
- Changelog.
- Release notes.
- Current-version documentation.
- Relevant workflow version inputs.
- Version-specific manifests and checksums.

Preserve historical version references.

Use the repository's authorized protected-branch release procedure.

If a separate release-only PR is required by branch protection, create and merge that minimal release PR.

Do not create another graphics implementation PR.

Do not bypass branch protection.

If an existing v0.9.44-beta tag or release already exists, inspect its state before proceeding.

Do not overwrite a published immutable release or move an existing published tag.

If main has advanced beyond v0.9.44-beta, do not downgrade it silently. Resolve the release conflict safely and report any genuine blocker.

Ensure the final v0.9.44-beta candidate is internally consistent.

## 34. DEPLOY AND VERIFY THE FINAL RELEASE CANDIDATE

The actual live Samsung must contain the final qualified implementation.

Deploy the final release metadata and any changed production components using established deployment procedures.

Verify:

```text
Live Nuxel version: v0.9.44-beta
```

Verify the exact deployed component identities and checksums against the final source and artifact manifests.

Do not merely update the displayed version string while leaving stale binaries installed.

If release finalization introduced only documentation and version metadata changes, perform appropriate identity and smoke checks.

If it introduced production code or runtime changes, build, deploy and repeat affected qualification tests.

If graphics behavior changed, repeat the final Ron Swanson acceptance test before release.

The live device and release artifacts must represent the same qualified implementation.

## 35. TRIGGER THE CORRECT MAIN BUILD AND RELEASE WORKFLOW

Before triggering the workflow, verify that all relevant previously identified workflow failures have been corrected.

Inspect the repository's actual workflow trigger design.

Determine whether the production release workflow is triggered by:

- Push to main.
- Tag push.
- Workflow dispatch.
- A release event.
- Another established repository mechanism.

Use the correct existing mechanism.

Do not trigger duplicate competing release workflows.

Ensure the workflow targets the actual final v0.9.44-beta source commit.

Verify:

- Correct branch.
- Correct commit.
- Correct version.
- Correct tag.
- Correct workflow inputs.
- Correct LFS artifacts.
- Correct build configuration.

Create the intended version tag only through the established release procedure.

Do not tag an obsolete source revision.

Do not publish a release built from stale artifacts.

## 36. MONITOR THE GITHUB WORKFLOW UNTIL IT SUCCEEDS

THIS IS NOT OPTIONAL.

Do not finish the mission merely because a workflow was triggered.

Do not return a workflow URL and leave the user to monitor it.

Monitor the actual workflow continuously through its terminal state.

Use appropriate GitHub tooling, for example:

```bash
gh run list --branch main --limit 10
gh run watch <RUN-ID> --exit-status
```

Track:

- Workflow run ID.
- Workflow name.
- Source commit.
- Trigger event.
- Job status.
- Step status.
- Artifact generation.
- Release publication.

If the workflow fails:

```bash
gh run view <RUN-ID> --log-failed
```

Read the actual failure.

Then:

1. Diagnose the root cause.
2. Implement the correction.
3. Validate it locally where possible.
4. Add regression protection where appropriate.
5. Commit and push through the authorized repository procedure.
6. Trigger the appropriate corrected workflow.
7. Monitor the new run until it finishes.
8. Repeat until the required build and release jobs succeed.

Do not repeatedly rerun an unchanged deterministic failure.

For transient infrastructure failures, a justified rerun is acceptable.

For source or configuration failures, fix the actual defect before rerunning.

A successful workflow must build the correct latest qualified revision, not merely rerun an obsolete commit.

If a correction changes production graphics behavior, repeat the necessary live-device qualification before publishing.

If a failed attempt has already created a tag or draft release, handle it according to the established release process without silently moving published tags or replacing immutable releases.

Do not stop after the first failed workflow.

Do not stop after the second failed workflow.

Continue the repair-and-validation cycle until the workflow is genuinely successful or an unavoidable external blocker requires owner action.

Do not classify lengthy build time as a blocker.

## 37. VERIFY THE ACTUAL PUBLISHED RELEASE

A green workflow alone is not sufficient.

Verify the published release:

**Nuxel v0.9.44-beta**

Confirm:

- Correct release tag.
- Correct release commit.
- Correct target branch.
- Correct release notes.
- Correct version metadata.
- Correct release asset names.
- Expected release assets present.
- Nonempty and valid release artifacts.
- Correct SHA-256 checksums.
- Correct Git LFS runtime artifacts.
- Complete required WebKitGTK runtime.
- No accidental placeholder binaries.
- No stale runtime libraries.
- No unexpected draft or prerelease classification inconsistent with repository conventions.

Inspect the actual generated artifacts.

Where practical, download and independently verify the published release assets.

Confirm that a clean checkout can retrieve all required LFS artifacts and reproduce the intended deployment.

Record the final successful workflow URL and release URL.

## 38. FINAL DEFINITION OF DONE

### Penguin Factory

- [ ] Existing agents and independent builds preserved.
- [ ] Correct WebKitGTK source version verified.
- [ ] GTK4 WebKitGTK 6.0 compilation completed on the Mac.
- [ ] Complete target runtime dependency closure verified.
- [ ] No unintended Flite dependency.
- [ ] GTK3 runtime preserved or rebuilt where necessary.
- [ ] Complete runtime artifacts packaged.
- [ ] Factory improvements preserved.
- [ ] Factory infrastructure remains gitignored.

### Graphics implementation

- [ ] Correct WebKitGTK runtime deployed to Samsung.
- [ ] Actual loaded runtime verified.
- [ ] Stremio black screen eliminated.
- [ ] EGL_BAD_PARAMETER eliminated.
- [ ] Actual Mali-G76 rendering proven.
- [ ] Accelerated compositor qualified.
- [ ] DMA-BUF transport qualified.
- [ ] Native DECON presentation qualified.
- [ ] Strict zero-copy boundaries verified.
- [ ] Buffer lifecycle instrumentation completed.
- [ ] All applicable native GTK3 applications qualified.
- [ ] All applicable native GTK4 applications qualified.
- [ ] All applicable PWA applications qualified.
- [ ] All applicable Flatpak applications qualified.
- [ ] Per-application qualification matrix completed.
- [ ] Legitimate unsupported paths documented.

### Persistent qualification

- [ ] One-hour mixed-use endurance passed.
- [ ] Required lock/unlock testing passed.
- [ ] Warm reboot qualification passed.
- [ ] Cold boot qualification passed.
- [ ] Frame pacing measured.
- [ ] No uncontrolled buffer or memory growth.
- [ ] No unexpected GPU faults.
- [ ] No regressions in existing functionality.

### PenguBench

- [ ] T-Rex Offscreen.
- [ ] T-Rex Onscreen.
- [ ] Manhattan Offscreen.
- [ ] Manhattan Onscreen.
- [ ] Manhattan ES 3.1 Offscreen.
- [ ] Manhattan ES 3.1 Onscreen.
- [ ] Car Chase Offscreen.
- [ ] Car Chase Onscreen.
- [ ] Supported Aztec Ruins variants.
- [ ] GLMark2 ES2 Wayland configurations.
- [ ] GLMark2 sustained endurance.
- [ ] Native GLES2 benchmark configurations.
- [ ] Historical 218.8 FPS configuration retested.
- [ ] Speedometer 3.
- [ ] JetStream 2.
- [ ] MotionMark.
- [ ] WebGL Aquarium configurations.
- [ ] Sustained Aquarium workload.
- [ ] DMA-BUF 3,000-operation stress.
- [ ] DMA-BUF 10,000-operation stress.
- [ ] DMA-BUF 50,000-operation stress.
- [ ] Real-world UI performance.
- [ ] Sustained 30-minute thermal endurance.
- [ ] Complete raw evidence.
- [ ] Complete `scores.md`.
- [ ] Unsupported benchmarks explicitly documented.

### Ron Swanson

- [ ] Actual Stremio Flatpak application launched.
- [ ] Correct WebKitGTK 6.0 runtime loaded.
- [ ] Actual WebView GPU rendering proven.
- [ ] libmpv GPU rendering qualified.
- [ ] Applicable DMA-BUF presentation qualified.
- [ ] Actual 1080p Parks and Recreation playback.
- [ ] Complete episode played.
- [ ] At least 30 minutes of playback qualification.
- [ ] Playback statistics captured.
- [ ] Audio/video synchronization qualified.
- [ ] No persistent playback failures.
- [ ] Ron Swanson acceptance test PASSED.

### Git and release

- [ ] All relevant previous workflow failures investigated.
- [ ] Workflow root causes corrected.
- [ ] Regression protection added where appropriate.
- [ ] All relevant tests passed.
- [ ] All documentation updated.
- [ ] All runtime artifacts preserved through Git LFS.
- [ ] Independent LFS hydration verified.
- [ ] All completed changes committed.
- [ ] Current feature branch pushed.
- [ ] Existing graphics PR finalized.
- [ ] Existing graphics PR merged.
- [ ] Entire repository version-bumped to v0.9.44-beta.
- [ ] Final release candidate deployed to Samsung.
- [ ] Live device version and component identities verified.
- [ ] Correct main build workflow triggered.
- [ ] Workflow monitored through completion.
- [ ] Any workflow failures fixed and corrected runs executed.
- [ ] Final build workflow SUCCESS.
- [ ] Final release workflow SUCCESS.
- [ ] Actual v0.9.44-beta release published.
- [ ] Published release artifacts verified.

## 39. FINAL MISSION REPORT

Only return the final completion report after executing the mission.

Include:

### Penguin Factory results

- Actual WebKitGTK version.
- Actual build duration.
- Peak memory usage.
- Compiler parallelism.
- Compiler cache statistics.
- Artifact sizes.
- Runtime ABI results.
- Deployment results.

### Graphics results

- Level 1 qualification.
- Level 2 qualification.
- Level 3 qualification.
- Level 4 qualification.
- Application coverage.
- GPU rendering evidence.
- DMA-BUF evidence.
- Zero-copy evidence.
- Buffer lifecycle evidence.
- Frame pacing.
- Endurance.
- Remaining technical limitations.

### Complete benchmark leaderboard

For every benchmark:

- Median.
- Best.
- Successful runs.
- Failed runs.
- Renderer.
- Resolution.
- Benchmark version.
- Status.

Include verified comparisons against historical stock Android and comparable mobile Linux results.

### Engineering conclusions

Identify measured bottlenecks and future optimization opportunities for:

- Operation Unleashed Penguin.
- Operation Penguin Cinema / ButterSmooth Cinema.
- NEXUS — Nuxel EXtensible Unified Surface system.
- NEO — Nuxel Engine for Overlays.

Separate measured findings from hypotheses.

### Ron Swanson results

- Episode tested.
- Actual resolution.
- Actual playback duration.
- Decoder implementation.
- GPU rendering implementation.
- DMA-BUF evidence.
- Dropped frames.
- Audio/video synchronization.
- CPU utilization.
- GPU utilization.
- Thermal behavior.
- Final acceptance status.

### Git and release results

- Previous version.
- Final version.
- Feature branch.
- Feature commit SHA.
- Existing PR URL.
- PR merge status.
- Final main commit.
- Release tag.
- Release commit.
- Final live device version.
- Final successful workflow run ID.
- Final successful workflow URL.
- Final release URL.
- Published artifact inventory.
- Artifact verification status.

### Workflow repair report

For every relevant failure encountered:

- Original error.
- Root cause.
- Implemented fix.
- Validation.
- Corrected workflow run.
- Final result.

### Remaining limitations

Explicitly distinguish:

- Completed and proven.
- Technically unsupported.
- Not applicable.
- Unavoidable external blockers.
- Pending owner actions.

Do not claim full success if mandatory acceptance gates remain pending.

# FINAL DIRECTIVE

This is an action mission.

Do not produce another research-only report.

Do not stop after identifying the solution.

Do not stop because compilation takes several hours.

Do not start another unnecessary WebKitGTK compilation on the Samsung.

Use the Penguin Factory.

Finish WebKitGTK 6.0.

Compile on the Mac.

Qualify the runtime.

Package it.

Deploy it.

Finish hardware acceleration everywhere applicable.

Finish DMA-BUF everywhere applicable.

Finish zero-copy everywhere applicable.

Prove persistent ButterSmooth operation.

Execute every supported benchmark in the specified order.

Preserve all raw evidence.

Make Ron Swanson render smoothly at 1080p in the actual Stremio Flatpak application.

Only then finalize Git.

Commit everything.

Push everything.

Merge the existing graphics PR.

Version-bump the entire repository to v0.9.44-beta.

Update all documentation.

Fix the previous GitHub workflow failures before triggering the new release.

Trigger the correct main workflow.

Monitor it.

If it fails, fix it.

Rerun it.

Monitor it again.

Continue until the actual latest build and release succeed.

Verify the published artifacts.

No half-assing.

No fabricated scores.

No imaginary hardware acceleration.

No software rendering disguised as GPU rendering.

No imaginary zero-copy.

No benchmark manipulation.

No unnecessary production regressions.

No premature completion claims.

No abandoned red GitHub workflows.

IMPLEMENT → BUILD ON MAC → VERIFY → PACKAGE → DEPLOY → ACCELERATE → QUALIFY → BENCHMARK → RON SWANSON → COMMIT → PUSH → MERGE → VERSION-BUMP → BUILD RELEASE → MONITOR → FIX → VERIFY SUCCESS.

ONE MISSION.

ONE COMPLETE GRAPHICS IMPLEMENTATION.

ONE COMPREHENSIVE PERFORMANCE BASELINE.

ONE SUCCESSFUL PRODUCTION RELEASE.

NUXEL v0.9.44-beta.

OPERATION BUTTERSMOOTH PENGUIN — THE FINAL BOSS.

OPERATION PENGUBENCH — THE FULL MONTY.

LET THE MALI ROAR.

GET RON SWANSON RENDERING ON THAT MALI-G76.

EXECUTE NOW.

🐧🔥
