# NUXEL — OPERATION BUTTERSMOOTH PENGUIN BOSSMAN

**MISSION A — RUN NOW. Graphics implementation and Ron Swanson acceptance only.**

Finish the current WebKitGTK 6.0 Mac build and every achievable GPU acceleration, DMA-BUF and zero-copy implementation. Do not stop at research or lengthy compilation. No official comparative benchmark suite, merge, version bump or release in this mission. Functional diagnostics and endurance are required, not the overnight score campaign.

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

The owner authorizes actions within the scope of this prompt only. The final release target is shared by both missions; only the second mission may merge and release.

Time and token consumption are not reasons to stop.


## 1. MANDATORY EXECUTION ORDER

Resume the existing Mac GTK4 build without restarting valid work. Qualify ABI, package, deploy, fix Stremio, finish all applicable app acceleration and strict buffer lifecycle, perform functional and persistence qualification, then execute the full Ron Swanson acceptance test. Preserve artifacts and commit/push the qualified checkpoint to the existing branch. Do not execute the official PenguBench campaign, merge, version-bump or trigger a release. Leave those to the second prompt. Record pending owner-only tests honestly; do not bypass authentication.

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

Prepare the LFS inventory now, but defer the final feature-branch commit and push until the graphics and Ron Swanson acceptance tests pass.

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

The full episode playback acceptance test comes at the end of this graphics mission, before the separate benchmark campaign.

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

As functional qualification, before the separate official benchmark campaign, complete persistent graphics and regression qualification.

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

## 12. THE ULTIMATE RON SWANSON ACCEPTANCE TEST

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

Do not declare the graphics mission successful while this mandatory application-specific acceptance test remains pending.

Ron Swanson must actually appear on the Samsung display.

Ron Swanson does not accept imaginary benchmarks.

## 13. COMPLETE SYSTEM TELEMETRY

Capture timestamped telemetry throughout graphics qualification and playback.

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

## 14. PRESERVE RAW EVIDENCE

Store raw evidence under the established graphics qualification evidence directory.

Include:

- Raw graphics qualification output.
- JSON results.
- Telemetry JSONL.
- Environment manifests.
- Diagnostic tool versions.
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

## 15. FINAL LIVE DEVICE REGRESSION CHECK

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

Repeat affected graphics qualification tests and the Ron Swanson acceptance test if graphics behavior has changed.

Do not leave the live phone in a benchmark-only configuration.

## 16. UPDATE THE PENGUIN FACTORY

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

## 17. GRAPHICS DOCUMENTATION AND HANDOFF

Update graphics architecture, all four levels, runtime versions, patch hashes, ABI receipts, LFS inventory, deployment and rollback, application matrix, buffer lifecycle, frame pacing, endurance, regression and Ron Swanson results. Preserve historical scores; do not launch the benchmark suite. Record exact candidate commit and deployed binary hashes, runtime pins, evidence paths, test outcomes and outstanding owner actions in a durable handoff document in the repository. Include a machine-readable PASS/FAIL/PENDING receipt for each mandatory gate. No credentials or copyrighted video.

Review diff and tests, stage only mission changes, run git diff --check and git lfs status, git lfs ls-files, git lfs fsck. Commit and push to the existing feature branch, upload LFS objects and verify independent checkout hydration. Update PR #108 without merging. Do not change canonical release version or trigger release workflows. If acceptance is blocked, preserve a clearly labeled incomplete checkpoint, not a qualified candidate.

## 18. FINAL DEFINITION OF DONE AND REPORT

Report actual Mac build duration, source version, peak memory, cache statistics, artifact hashes, ABI and deployment results; Level 1–4 evidence; per-app matrix; zero-copy boundaries; buffer lifecycle; frame pacing and persistence; regression outcomes; actual Ron Swanson episode, resolution, duration, decoder, renderer, DMA-BUF, dropped frames, A/V sync and thermal results; commit, PR and LFS hydration. List every unsupported path and pending owner action. Mandatory gates must pass before declaring graphics qualified.

IMPLEMENT → BUILD ON MAC → VERIFY → PACKAGE → DEPLOY → ACCELERATE → QUALIFY → RON SWANSON → COMMIT → PUSH → HANDOFF.

NO OFFICIAL BENCHMARK CAMPAIGN TONIGHT IN THIS PROMPT. NO MERGE OR RELEASE. GET RON SWANSON RENDERING ON THAT MALI-G76. EXECUTE NOW. 🐧🔥

