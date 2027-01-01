# PERF18W — OPERATION BUTTERSMOOTH EVERYWHERE
## Penguin Factory Edition — The Final Ron Swanson Acceptance Test

RESUME OPERATION BUTTERSMOOTH EVERYWHERE IMMEDIATELY.

Continue on branch `cs/perf18w-buttersmooth-final-qualification`, using existing PR #108 and target version v0.9.42-beta.

Repository:

https://github.com/illdynamics/nuxel

Local repository:

`/Users/wicked/x/nuxel`

Original mission baseline: `b25f541d`.

The subsequent Flite dependency and WTF Vector constructor fixes were committed in `527a7aef`. Start from the latest appropriate feature branch HEAD, preserving all subsequent fixes. Do not reset to an older commit.

Your previous execution made valuable progress, but the mission is NOT complete.

We now have two dedicated, operational WebKitGTK buildstreets on the MacBook Pro M1 Max. USE THEM.

The Samsung Galaxy S10+ is now primarily our deployment, integration and hardware qualification device.

The Mac is our compilation factory.

A multi-hour Mac WebKitGTK build is not a blocker. You are authorized to spend the necessary build time, tokens and computing resources. Do not stop merely because compilation takes several hours.

## 1. ABSOLUTE NON-INTERFERENCE GUARDRAILS

Before doing anything, inspect the current state of all relevant agents, worktrees and build processes.

- Do not interrupt an existing Samsung compilation.
- Do not kill another agent's processes.
- Do not delete existing compiled WebKitGTK objects or artifacts.
- Do not modify another agent's active build directory.
- Do not switch branches in another agent's active worktree.
- Do not launch competing builds in the same directory.
- Do not reboot the Samsung while another compilation or critical operation is running.
- Do not interrupt MEDIA PENGUIN or other independent Nuxel development missions.
- Coordinate shared deployment operations.
- Preserve all existing rollback mechanisms.

If the Samsung WebKitGTK compilation is still running, allow it to continue independently. Its output may serve as a fallback or reference artifact.

Do not start any additional full WebKitGTK compilations on the Samsung.

All new WebKitGTK compilation work for this mission must take place in the Mac buildstreets.

## 2. USE THE EXISTING PENGUIN FACTORY

The buildstreets are already provisioned and configured.

Location:

`/Users/wicked/x/nuxel/.buildstreets/`

Lima VM storage:

`/Users/wicked/x/nuxel-buildstreets/lima`

VM name:

`nuxel-buildstreet`

Existing infrastructure:

- MacBook Pro M1 Max.
- 32 GB unified memory.
- Native ARM64 Linux virtualization through Lima.
- Fedora Linux 43 AArch64 guest.
- 8 virtual CPU cores.
- Approximately 23 GiB guest RAM.
- Persistent compiler caching.
- Independent GTK3 and GTK4 build environments.
- Mandatory dependency and ABI preflight.
- Source and patch synchronization.
- Build locking.
- Incremental compilation and resume support.
- Artifact packaging and verification.
- Backup and export tooling.

Buildstreet 01:

- WebKitGTK API 4.1.
- GTK3.
- Fedora-native Nuxel ABI.
- Previously qualified preflight: 8,951 build steps.

Buildstreet 02:

- WebKitGTK API 6.0.
- GTK4.
- GNOME Platform 50 / matching SDK ABI.
- Previously qualified preflight: 8,915 build steps.

Read `.buildstreets/README.md` completely before starting.

Use the existing infrastructure. Do not unnecessarily recreate the VM, reinstall the build environments or discard compiler caches.

The buildstreet infrastructure must remain local and gitignored.

Only qualified runtime artifacts and appropriate Nuxel integration changes belong in the repository.

## 3. CHECK FACTORY READINESS

Execute:

```bash
cd /Users/wicked/x/nuxel/.buildstreets

./scripts/status.sh
./scripts/doctor.sh
```

Verify:

- Lima VM operational.
- Native AArch64 execution.
- Correct guest architecture.
- Correct compiler versions.
- Persistent compiler cache available.
- Both target environments present.
- No conflicting active builds.
- Correct source versions.
- Correct patch inventory.
- Sufficient physical Mac storage.
- Sufficient guest storage.
- Correct build locking behavior.

The Mac previously had approximately 70–75 GB of available physical storage.

Do not confuse virtual guest disk capacity with physical macOS free space.

Maintain at least 15–20 GB of physical macOS free space.

Adjust compiler cache capacity and build storage responsibly.

Do not automatically delete qualified artifacts or useful incremental compilation objects.

## 4. SYNCHRONIZE THE LATEST WEBKITGTK FIXES

Inspect the latest feature branch and all existing PERF18W documentation, receipts and patches.

Preserve the following fixes:

- Kbase surfaceless EGL integration.
- DMA-BUF import and export.
- GBM bypass where applicable.
- AcceleratedBackingStore integration.
- AcceleratedSurface integration.
- Correct GPUProcess behavior.
- Correct buffer ownership and lifecycle.
- Correct EGL image handling.
- Correct WTF Vector constructor usage.
- Flite dependency compatibility.
- Existing bwrap socket descriptor fix.

The corrected WTF Vector constructor must use the appropriate WebKit 2.54.1 form:

```cpp
Vector<int> fdsOut(FillWith { }, planeCount, -1);
Vector<int> stridesOut(FillWith { }, planeCount, 0);
Vector<int> offsetsOut(FillWith { }, planeCount, 0);
```

Verify the complete patch inventory against the latest intended build commit.

Use:

```bash
./scripts/sync-sources.sh --nuxel-ref <EXACT-BUILD-COMMIT>
```

Replace the placeholder with the actual immutable Git commit.

The buildstreets intentionally reject unqualified mid-flight patch revisions by default.

For this engineering qualification mission, an explicit, documented override is authorized if required to build the current candidate commit.

Do not silently bypass source integrity checks.

Record the exact source archive, Git commit, patch hashes, compiler configuration and target runtime identity.

## 5. GTK4 BUILD — IMMEDIATE PRIORITY

The immediate blocker is Stremio's WebKitGTK 6.0 runtime.

Prioritize the GTK4 buildstreet.

Do not unnecessarily rebuild GTK3 before resolving Stremio.

Verify the exact GNOME Platform 50 runtime revision installed on the Samsung.

The Mac's currently installed GNOME runtime may contain newer WebKitGTK and JavaScriptCore revisions than the Samsung.

A matching SONAME does not prove complete ABI compatibility.

Match the actual target runtime and SDK revision or establish compatibility through comprehensive verification.

Use the existing GTK4 buildstreet configuration.

Mandatory settings for the current Stremio-compatible profile:

```bash
-DUSE_GTK4=ON
-DUSE_FLITE=OFF
-DENABLE_SPEECH_SYNTHESIS=OFF
```

Verify these options are recognized and effective.

Do not introduce a dependency on `libflite.so.1`.

Do not accidentally link against Fedora-only libraries unavailable inside GNOME Platform 50.

Validate all direct and transitive runtime dependencies.

Perform dependency verification against the actual target runtime, not merely the combined SDK and runtime.

The SDK may contain libraries that are absent from the deployed Flatpak environment.

Execute:

```bash
cd /Users/wicked/x/nuxel/.buildstreets

./scripts/preflight.sh gtk4
./scripts/build-gtk4.sh
./scripts/package.sh gtk4
./scripts/verify.sh gtk4
```

Each stage must succeed before advancing to the next.

Use the existing memory-aware Ninja parallelism.

Start with the configured safe job count, normally `-j4`.

Increase parallelism only if measured memory consumption and host resource availability justify it.

Do not trigger unnecessary OOM failures.

Use persistent compiler caching and incremental compilation.

If interrupted, resume using the existing resume mechanism:

```bash
./scripts/resume.sh gtk4
```

Do not automatically clean or restart the complete build.

If a compilation error occurs:

1. Identify the exact failing source file.
2. Correct the actual root cause.
3. Update the canonical Nuxel patch.
4. Update patch hashes and provenance.
5. Synchronize the corrected source safely.
6. Reuse compatible existing compilation objects.
7. Resume compilation.
8. Continue until the complete build succeeds.

Do not stop after fixing a single compilation error.

Do not stop merely because the compilation is lengthy.

## 6. GTK3 BUILDSTREET QUALIFICATION

Preserve the existing working native GTK3 WebKitGTK 4.1 implementation.

After the GTK4 build completes, determine whether GTK3 requires rebuilding due to shared patch changes or artifact qualification requirements.

Do not rebuild the existing working GTK3 runtime merely for the sake of rebuilding it.

If a GTK3 rebuild is required, use the Mac buildstreet:

```bash
./scripts/preflight.sh gtk3
./scripts/build-gtk3.sh
./scripts/package.sh gtk3
./scripts/verify.sh gtk3
```

Use the correct Fedora-native ABI.

Preserve the existing GTK3 feature configuration, including Flite where required and supported by the native Fedora environment.

Do not apply the Stremio-specific GTK4 feature restrictions indiscriminately to GTK3.

Never run both heavyweight builds simultaneously unless resource qualification explicitly establishes that this is safe.

The default workflow is sequential compilation.

## 7. QUALIFY THE MAC-BUILT ARTIFACTS

A successful compilation is not sufficient.

Before deploying anything, verify:

- Linux AArch64 ELF architecture.
- Correct target CPU instruction compatibility.
- Correct SONAMEs.
- Correct GLIBC requirements.
- Correct GLIBCXX requirements.
- Correct GTK and GLib ABI.
- Correct JavaScriptCore ABI.
- Complete runtime dependency closure.
- Correct RPATH and RUNPATH.
- Correct helper executable dependencies.
- Correct injected bundle.
- Correct runtime resources.
- Correct symbolic links.
- Correct executable permissions.
- Presence of the Nuxel Kbase/DMA-BUF implementation.
- Absence of unintended Flite dependencies in the GTK4 profile.
- Absence of accidental build-host dependencies.
- Successful target-runtime loader tests.
- Successful packaging verification.
- Valid SHA-256 checksums.

Ensure that WebKitGTK, JavaScriptCore, helper processes and injected bundles belong to the same compatible build generation.

Do not mix incompatible versions.

The Apple Silicon GPU cannot qualify Samsung Mali-G76 hardware behavior.

Mac-side ABI qualification and Samsung-side hardware qualification are separate acceptance gates.

## 8. PRESERVE EVERYTHING THROUGH GIT LFS

Do not lose these expensive compilation results.

Preserve the complete qualified runtime artifacts for both GTK3 and GTK4.

Use the existing buildstreet export tooling:

```bash
./scripts/export-artifacts.sh
./scripts/backup.sh
```

Integrate the runtime artifacts into the existing Nuxel graphics release structure.

Inspect existing conventions under:

`release/s10plus/gpu/`

Use Git LFS for large binary runtime artifacts.

Include all necessary:

- WebKitGTK libraries.
- JavaScriptCore libraries.
- WebKit helper processes.
- GPUProcess where applicable.
- Injected bundles.
- Runtime resources.
- Required symbolic links.
- Licenses.
- Build receipts.
- Source and patch manifests.
- SHA-256 checksums.
- ABI qualification receipts.

Preserve existing qualified GTK3 artifacts if they remain compatible.

Do not publish the previously incompatible GTK4 Flite-enabled build as the final production artifact.

Do not commit VM images, compiler caches, temporary compilation objects or the local `.buildstreets` infrastructure.

Verify:

```bash
git lfs status
git lfs ls-files
git lfs fsck
```

Verify Git LFS storage availability.

Push the required LFS objects to the existing feature branch.

Perform an independent checkout and hydration test.

Confirm that a fresh checkout can retrieve and verify the actual runtime binaries, not merely their LFS pointer files.

Retain local copies until remote artifact preservation has been verified.

## 9. DEPLOY THE CORRECTED RUNTIME TO THE SAMSUNG

Only after Mac-side build and ABI verification succeed, deploy the corrected artifacts to the physical Samsung Galaxy S10+.

Use the existing Nuxel deployment infrastructure.

Inspect and use:

`tools/s10plus/a67/stage-webkitgtk6-gpu-flatpak.sh`

Also inspect:

- Existing native GTK3 deployment scripts.
- Graphics manifests.
- Flatpak launch policies.
- Stremio wrapper.
- Custom Mesa/Kbase staging.
- Existing rollback mechanisms.

Deployment must be:

- Atomic.
- Reproducible.
- Idempotent.
- Manifest-qualified.
- Reversible.
- Persistent across reboots.

Do not overwrite the entire GNOME Flatpak runtime.

Use the scoped Nuxel runtime integration.

Do not weaken Flatpak sandbox isolation.

Do not disable security mechanisms merely to make Stremio launch.

Preserve the existing bwrap socket descriptor fix.

Verify the actual loaded libraries using process maps and runtime diagnostics.

Do not assume the new libraries are being used merely because they exist on disk.

The Samsung must install the completed Mac-built artifacts, not compile them again.

## 10. COMPLETE THE ORIGINAL BUTTERSMOOTH MISSION

Your immediate priorities remain:

1. Preserve the existing Level 4 Home implementation with at least the previously demonstrated 8,237 DMA-BUF commits, zero SHM commits, zero instrumented CPU readbacks and zero import failures. Revalidate current live evidence.
2. Preserve the deployed bwrap socket descriptor fix and verify sandbox isolation remains intact.
3. Complete the existing `webkitgtk-2.54.1-kbase-dmabuf.patch` integration for the exact WebKitGTK 6.0 runtime used by Stremio's GNOME Platform 50.
4. Implement the necessary runtime-compatible Kbase surfaceless EGL and DMA-BUF integration.
5. Build WebKitGTK 6.0 using the Mac's native ARM64 Penguin Factory buildstreet.
6. Resolve all compilation and runtime compatibility failures.
7. Package, preserve through Git LFS and deploy the corrected WebKitGTK runtime without introducing incompatible host libraries or weakening application sandboxing.
8. Launch Stremio on the actual physical phone.
9. Eliminate the EGL_BAD_PARAMETER error and remaining black-screen defect.
10. Verify the actual WebKit WebView renders using the Mali-G76 GPU.
11. Qualify libmpv hardware rendering and DMA-BUF video presentation.
12. Play a legally accessible episode of Parks and Recreation at 1080p on the physical phone. Request owner authentication only if genuinely required.
13. Complete all remaining native GTK3, GTK4, PWA and Flatpak acceleration tasks from the original mission.
14. Complete the remaining buffer lifecycle and strict zero-copy instrumentation improvements.
15. Perform the actual one-hour endurance test and measure sustained frame pacing.
16. Complete every autonomous task before requesting unavoidable physical owner interactions.
17. Build and deploy every affected component to the live device, using the Mac buildstreets for WebKitGTK.
18. Update all documentation, manifests, checksums and regression tests.
19. Commit and push all changes to the existing feature branch.
20. Finalize PR #108 and release v0.9.42-beta only after the required acceptance gates pass.

## 11. THE RON SWANSON ACCEPTANCE TEST

This is mandatory.

Launch Stremio on the physical Samsung Galaxy S10+ running Nuxel.

Verify that:

- Stremio launches successfully.
- No black screen remains.
- No EGL_BAD_PARAMETER error occurs.
- The actual WebKit WebView renders.
- The Mali-G76 GPU is being used.
- The correct custom Mesa/Kbase implementation is loaded.
- The corrected WebKitGTK 6.0 runtime is loaded.
- DMA-BUF presentation works where applicable.
- libmpv renders through the intended GPU path.
- Audio playback works.
- Video playback works.
- The application remains responsive.

Open a legally accessible episode of Parks and Recreation at 1080p.

Play one complete episode and accumulate at least 30 minutes of playback qualification.

Test:

- Initial playback.
- Pause and resume.
- Seeking forward and backward.
- Fullscreen playback.
- Exiting fullscreen.
- Volume adjustment.
- Subtitle rendering.
- Switching between Stremio and Home.
- Returning to playback.
- Repeated playback startup.
- Application responsiveness during playback.

Measure and document:

- Actual video resolution.
- Video codec.
- Decoder implementation.
- Rendering implementation.
- GPU renderer.
- DMA-BUF import and presentation evidence.
- Dropped and late frames.
- Audio/video synchronization.
- CPU utilization.
- GPU utilization where measurable.
- Memory consumption.
- Thermal behavior.
- Buffer and file descriptor lifecycle.
- EGL errors.
- GPU faults.
- Application crashes.

Distinguish network buffering from rendering or decoding performance problems.

Do not mistake CPU video decoding plus GPU rendering for hardware video decoding.

Native MFC hardware video decoding remains a separate future mission, PERF19 — Operation Penguin Cinema.

Preserve the existing MFC firmware guard.

Do not block the current graphics mission merely because hardware video decoding is not yet available.

CPU decoding combined with smooth hardware-accelerated rendering and qualified DMA-BUF presentation is acceptable for this mission.

The acceptance test requires actual moving video and audible playback, not merely a successfully launched Stremio window.

Ron Swanson must actually appear on the Samsung's display.

## 12. COMPLETE ALL-APPLICATION GRAPHICS QUALIFICATION

Finish the remaining original application acceleration mission.

Cover:

- Native GTK3 applications.
- Native GTK4 applications.
- WebKitGTK 4.1 applications.
- WebKitGTK 6.0 applications.
- PWA applications.
- Flatpak applications.
- Stremio.
- Other installed application frameworks where applicable.

Enable GPU acceleration and DMA-BUF zero-copy wherever supported, appropriate and proven safe.

Do not force incompatible rendering paths.

Do not confuse compositor acceleration with application-level GPU rendering.

Do not claim ordinary GTK3 Cairo widgets are fully GPU-rendered merely because the compositor uses GLES2.

Do not classify legitimate software-rendered content as a regression unless it unnecessarily falls back from an available qualified accelerated path.

Maintain a per-application qualification matrix.

Record actual rendering, transport, presentation and fallback behavior.

Preserve safe fallbacks for genuinely incompatible applications.

## 13. PERSISTENT BUTTERSMOOTH QUALIFICATION

Verify that the graphics implementation remains stable over time.

Perform:

- Actual one-hour mixed-use endurance test.
- Sustained Home and app drawer interaction.
- Repeated application launches.
- Repeated application switching.
- Repeated Stremio playback.
- 100 secure lock/unlock transitions.
- Required warm reboot qualification.
- Required cold boot qualification with owner assistance where necessary.
- Frame pacing measurements.
- Buffer lifecycle measurements.
- File descriptor growth measurements.
- GPU memory growth measurements.
- Thermal stability measurements.

Measure actual presentation timing.

Do not use DMA-BUF commit counts as a substitute for FPS.

For 60 Hz presentation, target consistent frame delivery within the approximately 16.67 ms frame budget where workload and hardware permit.

Investigate and correct recurring stalls, excessive frame latency, memory growth, buffer leaks, CPU readbacks and unnecessary copies.

Verify:

- No persistent black screens.
- No GPU hangs.
- No unexplained compositor crashes.
- No unexpected fallback to software rendering.
- No competing framebuffer writers.
- No regression in secure lockscreen behavior.
- No regression in audio.
- No regression in networking.
- No regression in USB functionality.
- No regression in previously working native applications.

Reboots are authorized only after all conflicting active builds and critical operations have completed.

Do not interrupt independent development missions.

## 14. UPDATE THE PENGUIN FACTORY WITH REAL BUILD EXPERIENCE

The first actual Mac compilation is also the qualification of our future build infrastructure.

If the buildstreet itself has defects, fix them locally.

Preserve:

- Corrected build flags.
- Correct runtime pins.
- Correct SDK configuration.
- Correct dependency preflight rules.
- Correct source synchronization behavior.
- Correct compiler cache behavior.
- Correct incremental compilation behavior.
- Correct packaging.
- Correct ABI verification.
- Correct artifact export.

Record actual measured:

- GTK4 build duration.
- GTK3 build duration if rebuilt.
- Peak memory usage.
- Ninja parallelism.
- Physical Mac disk usage.
- Guest disk usage.
- Compiler cache statistics.
- Packaging duration.
- Deployment duration.
- Hardware qualification results.

Update the local buildstreet README with lessons learned.

Keep `.buildstreets/` gitignored.

Do not commit the local VM or factory infrastructure.

Back up the corrected factory configuration.

The next WebKitGTK build must benefit from everything learned during this mission.

## 15. FINALIZE DOCUMENTATION, VERSION AND RELEASE

Update all affected Nuxel documentation.

Include:

- Final graphics architecture.
- GTK3 and GTK4 runtime versions.
- Mac build provenance.
- Exact source and patch hashes.
- Runtime dependency qualification.
- Git LFS artifact inventory.
- Deployment and rollback procedures.
- Per-application graphics qualification matrix.
- Stremio 1080p qualification.
- Ron Swanson acceptance test results.
- Frame pacing and endurance results.
- Known remaining limitations.
- Explicit separation of hardware video decoding from GPU rendering.
- Future PERF19 scope.

Update all regression tests.

Resolve all relevant test failures.

Preserve unrelated work.

Version-bump consistently to v0.9.42-beta if this version has not already been released.

If it has already been released, do not overwrite or retag an immutable existing release. Report the version conflict and use the appropriate authorized release procedure.

Commit and push all completed changes to:

`cs/perf18w-buttersmooth-final-qualification`

Update existing PR #108.

Verify CI and release workflow status.

Merge PR #108 and create the intended release only after all required acceptance gates pass.

Do not merge an incomplete graphics implementation.

Do not fabricate test results.

Do not mark untested hardware behavior as qualified.

## 16. DEFINITION OF DONE

- [ ] Existing Samsung builds and independent agents preserved.
- [ ] Penguin Factory GTK4 buildstreet operational.
- [ ] Latest corrected WebKitGTK source and patches synchronized.
- [ ] WebKitGTK 6.0 successfully compiled on the Mac.
- [ ] GTK4 runtime dependency closure verified.
- [ ] No unintended Flite dependency.
- [ ] GTK3 implementation preserved or rebuilt on the Mac where necessary.
- [ ] Complete runtime artifacts packaged.
- [ ] Runtime artifacts preserved through Git LFS.
- [ ] Independent Git LFS hydration verified.
- [ ] Mac-built runtime successfully deployed to Samsung.
- [ ] Actual loaded runtime verified.
- [ ] Stremio black screen eliminated.
- [ ] EGL_BAD_PARAMETER eliminated.
- [ ] Actual WebKit WebView GPU rendering proven.
- [ ] libmpv GPU rendering qualified.
- [ ] DMA-BUF presentation qualified where applicable.
- [ ] Parks and Recreation played at 1080p.
- [ ] Ron Swanson acceptance test passed.
- [ ] Native GTK3 and GTK4 acceleration qualified where applicable.
- [ ] PWA acceleration qualified where applicable.
- [ ] Flatpak acceleration qualified where applicable.
- [ ] Strict zero-copy evidence and buffer lifecycle improvements completed.
- [ ] One-hour endurance test passed.
- [ ] Sustained frame pacing measured.
- [ ] Required lock/unlock and reboot qualification passed.
- [ ] No regressions in existing functionality.
- [ ] All relevant regression tests passed.
- [ ] Documentation and manifests updated.
- [ ] Penguin Factory updated with actual build experience.
- [ ] Local buildstreet infrastructure remains gitignored.
- [ ] All completed changes committed and pushed.
- [ ] PR #108 finalized after acceptance.
- [ ] Release completed after acceptance.

## FINAL DIRECTIVE

Do not produce another research-only report.

Do not stop after identifying the solution.

Do not classify lengthy compilation as an unavoidable blocker.

Do not start another unnecessary WebKitGTK compilation on the Samsung.

Do not merely configure hardware acceleration.

Prove actual GPU rendering and DMA-BUF presentation.

Use the Penguin Factory on the Mac.

Compile there.

Qualify there.

Package there.

Preserve everything through Git LFS.

Deploy the completed artifacts to the Samsung.

Test everything on the actual physical device.

Continue the original mission until every achievable engineering task is implemented, built, deployed and tested.

Complete every autonomous task before requesting unavoidable owner interaction.

IMPLEMENT → BUILD ON MAC → VERIFY → PACKAGE → PRESERVE → DEPLOY TO SAMSUNG → TEST → FIX → REPEAT.

One mission.

One persistent graphics implementation.

One properly qualified production release.

GET RON SWANSON RENDERING ON THAT MALI-G76.

EXECUTE.
