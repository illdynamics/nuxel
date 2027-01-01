# PERF18W — OPERATION BUTTERSMOOTH: THE FINAL PENGUIN

## Autonomous build continuation, deployment, application qualification and final release mission

Repository: https://github.com/illdynamics/nuxel

Feature branch: `cs/perf18w-buttersmooth-final-qualification`

Existing PR: https://github.com/illdynamics/nuxel/pull/108

Target release: `v0.9.42-beta`

Physical target: Samsung Galaxy S10+ / beyond2lte / Exynos 9820 / Mali-G76

Local repository: `/Users/wicked/x/nuxel`

Live device: `root@10.11.12.99`

## 1. Mission directive

Resume and FINISH the existing PERF18W ButterSmooth Everywhere mission.

This is an execution and finalization mission, not another research, audit, planning or recommendation exercise.

The previous agent has already performed extensive engineering, diagnosed the Stremio black screen, fixed Flatpak sandbox compatibility, prepared the custom WebKitGTK 6.0 implementation, created deployment tooling and launched the native compilation on the physical Nuxel device.

The previous agent terminated its session, but the compilation was launched independently and should still be running.

Your first responsibility is to adopt that existing build without interrupting it.

Your ultimate responsibility is to deliver a persistent, production-quality, GPU-first Nuxel graphics stack supporting GTK3, GTK4, PWAs and compatible Flatpak applications with DMA-BUF and zero-copy wherever technically applicable.

Finish with actual live Stremio playback of an episode of Parks and Recreation in 1080p.

Do not stop simply because the compilation takes hours.

Time and token consumption are secondary to successful completion. You are authorized to perform the necessary repository changes, native builds, deployments, diagnostics, tests, commits and pushes within this mission.

Do not bypass security, sandbox isolation, authentication or existing hardware safety guards.

## 2. Adopt the existing WebKitGTK compilation immediately

Last known build state:

- WebKit source version: 2.54.1
- WebKitGTK API: 6.0
- Toolkit: GTK4
- Ninja PID: 389113
- Start time: December 7, 2026, 18:04:19 CET
- Last known progress: 69/1755
- Parallelism: `-j 3`
- Launcher: `nohup nice -n 10`
- Last known compilation errors: zero

Build directory:

`/work/perf18s/webkit-source/build-gtk4`

Build log:

`/work/perf18s/webkit-source/build-gtk4.log`

Build receipt:

`/work/perf18s/webkit-source/build-gtk4-receipt.txt`

Ninja history:

`/work/perf18s/webkit-source/build-gtk4/.ninja_log`

Immediately connect to the live phone using the existing working SSH configuration.

Determine:

- Whether PID 389113 still exists.
- Whether that PID still belongs to the expected Ninja process.
- Whether Ninja has a replacement PID.
- Whether compiler child processes remain active.
- Whether the compilation has advanced.
- Whether the compilation has completed.
- Whether a failure occurred.
- Whether the completion receipt belongs to the current build attempt.

Do not assume the previous agent's termination stopped the compilation.

The previous agent's bridge process PID 21519 was unrelated to the native Ninja process.

## 3. ABSOLUTE BUILD PRESERVATION RULE

DO NOT restart a healthy build.

DO NOT launch a second Ninja process against the same build directory.

DO NOT kill the existing Ninja process.

DO NOT delete the build directory.

DO NOT run `ninja clean`.

DO NOT invalidate existing compiled objects unnecessarily.

DO NOT reconfigure CMake unless an actual build failure requires it.

DO NOT rebuild the already-working WebKitGTK 4.1 implementation.

DO NOT reboot the phone while compilation is active.

DO NOT increase compilation parallelism while the current build is healthy.

Preserve every valid compiled artifact.

The original build encountered memory/PCH-related difficulties. The previous agent mitigated these and launched the current compilation.

Inspect the actual CMake configuration to establish whether PCH is enabled or disabled. Do not rely on contradictory historical transcript descriptions.

The existing 1,755-step compilation must be treated as the authoritative current build attempt.

## 4. Persistent build monitoring

Establish a non-invasive monitoring process that checks the existing compilation approximately every 5–15 minutes.

Monitor:

- Current Ninja step and total.
- Percentage by completed build edges.
- Elapsed time.
- Compiler process activity.
- Available memory.
- Swap and zram pressure.
- Free storage.
- CPU temperatures.
- Thermal throttling.
- OOM events.
- Compilation errors.
- Linker errors.
- Build completion receipt.
- Ninja process status.

Do not treat slow progress as failure.

Some JavaScriptCore, WebCore and linking operations can take several minutes without producing additional log lines.

Use process activity and actual compiler progress to distinguish a slow compilation from a genuinely stalled build.

Do not calculate ETA from historical `.ninja_log` entries belonging to unrelated build attempts.

Report realistic ETA ranges using current-attempt progress.

Create a durable, single-instance monitoring and continuation mechanism using the existing project tooling where possible.

Ensure that monitoring survives SSH disconnection.

If the agent session has an unavoidable execution limit, preserve the running build and establish a supported continuation mechanism with a durable checkpoint. Do not falsely claim that a detached shell process can autonomously invoke an unavailable agent.

## 5. Recover only if the build genuinely fails

If the compilation fails:

1. Identify the exact failed compilation or linking command.
2. Determine the actual root cause.
3. Preserve all valid compiled objects.
4. Implement the smallest correct fix.
5. Resume the incremental build.
6. Verify progress.
7. Continue monitoring.

For memory-related failures, investigate:

- Compiler memory consumption.
- Linker memory consumption.
- Concurrent compilation jobs.
- Available RAM.
- Existing zram/swap configuration.
- OOM killer evidence.
- PCH configuration.
- Thermal and storage constraints.

Prefer reducing parallelism or addressing the specific failed operation before changing global build configuration.

Never start another full WebKit compilation merely because an incremental recovery is inconvenient.

Do not compromise device stability or safety to accelerate compilation.

## 6. Recover all previous mission context

While the build runs, inspect the existing repository and checkpoint documentation.

Review:

- `docs/perf18w/RESUME-CHECKPOINT.md`
- `docs/perf18w/APPLICATION-GRAPHICS-MATRIX.md`
- `docs/perf18w/APPLICATION-GRAPHICS-MATRIX.json`
- `docs/perf18w/STREMIO-1080P-QUALIFICATION.md`
- `docs/perf18w/FINAL-QUALIFICATION.md`
- `docs/perf18w/BUTTERSMOOTH-ENDURANCE.md`
- `docs/perf18w/GRAPHICS-BENCHMARKS.json`
- `docs/perf18w/RELEASE-QUALIFICATION.md`
- Existing deployment scripts.
- Existing WebKitGTK patches.
- Flatpak graphics provider implementation.
- Existing PR #108.
- Commit `01529510` and all subsequent commits.

Preserve the previous agent's work.

Do not create duplicate deployment mechanisms, duplicate configurations or unnecessary documentation files.

Continue from the existing feature branch.

## 7. Validate the completed WebKitGTK 6.0 build

Once compilation completes successfully, immediately proceed with artifact qualification.

Do not stop at BUILD_COMPLETE.

Verify:

- Successful Ninja exit status.
- Successful final linking.
- Correct AArch64 architecture.
- Correct WebKitGTK 6.0 ABI.
- Correct JavaScriptCoreGTK 6.0 ABI.
- Required WebKit helper processes.
- Correct shared-library dependencies.
- Correct GTK4 integration.
- Correct runtime compatibility.
- Correct custom Kbase/EGL patch inclusion.
- Correct DMA-BUF integration.
- Correct build configuration.
- Correct artifact hashes.
- No unresolved shared-library dependencies.

Confirm that the compiled implementation is suitable for the actual GNOME Platform 50 runtime used by Stremio.

Do not substitute incompatible host libraries into the Flatpak sandbox.

## 8. Deploy the finished WebKitGTK implementation

Use the existing deployment tooling prepared by the previous agent.

Install the new implementation through the correct runtime-compatible mechanism.

Ensure:

- Atomic deployment.
- Verified checksums.
- Correct permissions.
- Correct runtime library resolution.
- Correct helper-process resolution.
- Persistent configuration.
- Safe rollback.
- Reproducible installation.
- No manual post-reboot intervention.

Preserve the existing working WebKitGTK 4.1 installation.

Both API generations must coexist correctly:

- WebKitGTK 4.1 for GTK3.
- WebKitGTK 6.0 for GTK4.

The objective is reusable infrastructure, not an isolated Stremio-specific hack.

## 9. Verify the complete graphics architecture

Confirm the actual live graphics pipeline:

- Native Mali-G76 MC12 GPU.
- Custom Mesa Panfrost/Kbase.
- EGL/GLES hardware rendering.
- WebKitGTK 4.1.
- WebKitGTK 6.0.
- GTK3 compatibility.
- GTK4 compatibility.
- Wayland DMA-BUF.
- GPU-accelerated Phoc/wlroots.
- Native DECON display output.
- Persistent Level 4 Home graphics path.

Use actual runtime evidence.

Do not infer acceleration solely from environment variables, installed packages or successful application launches.

Verify real GPU device access, renderer selection, buffer imports, successful presentation and frame completion.

Where zero-copy is claimed, demonstrate the actual buffer-sharing path and distinguish it from GPU rendering with CPU uploads.

Preserve legitimate software fallbacks for unsupported workloads.

## 10. Fix the Stremio black screen completely

Application:

`com.stremio.Stremio`

Expected runtime:

`org.gnome.Platform/aarch64/50`

Use the canonical Nuxel Stremio launcher.

The previous agent diagnosed two major issues:

1. Flatpak bwrap socket file-descriptor handling.
2. WebKitGTK 6.0 EGL initialization incompatibility.

The first issue has already been addressed.

The second issue is the reason for the current WebKitGTK compilation.

After deployment:

- Launch Stremio.
- Verify that the GTK4 shell appears.
- Verify that the WebKit WebProcess launches.
- Verify that the actual Stremio interface renders.
- Verify that the black screen is gone.
- Verify that login and browsing work.
- Verify that posters, text, menus and animations render correctly.
- Verify that scrolling is responsive.
- Verify that the application survives repeated launches.
- Verify that no EGL_BAD_PARAMETER error remains.
- Verify that no WebProcess crashes remain.
- Verify that no incompatible library injection is occurring.

Inspect the real process maps, GPU device file descriptors, EGL renderer and Wayland buffer evidence.

Fix any remaining problems encountered.

A visible GTK4 shell alone is NOT sufficient. The complete Stremio interface must render and function.

## 11. THE ULTIMATE PARKS AND RECREATION TEST

Once Stremio is operational, perform the final live multimedia acceptance test.

On the physical Nuxel phone:

1. Open Stremio.
2. Use the existing authorized account/session if available.
3. Navigate to Parks and Recreation.
4. Select an available episode from a legitimate, authorized source.
5. Select 1080p playback.
6. Start the episode.
7. Enter fullscreen.
8. Play for at least 30 minutes or the entire episode if shorter.
9. Verify smooth video playback.
10. Verify audio playback.
11. Verify audio/video synchronization.
12. Verify seeking.
13. Verify pause and resume.
14. Verify fullscreen transitions.
15. Verify subtitle rendering if available.
16. Verify application switching and return to playback.
17. Verify Home launcher responsiveness during playback where background playback is supported.
18. Verify playback remains stable after sustained use.

Do not substitute a synthetic benchmark for this final real-world test.

If credentials, subscription or authorized content access are genuinely required, request only the necessary owner interaction. Do not bypass authentication or content restrictions.

If the requested episode is unavailable, perform an authorized local 1080p test as additional evidence, but leave the Parks and Recreation acceptance gate explicitly pending.

## 12. Measure the actual Stremio playback performance

Collect:

- Actual video resolution.
- Actual source frame rate.
- Video codec.
- Decoder implementation.
- Video renderer.
- GPU renderer.
- GPU utilization where measurable.
- CPU utilization.
- Memory utilization.
- Dropped frames.
- Late frames.
- Presentation timing.
- Audio/video synchronization.
- DMA-BUF imports.
- Buffer allocation and reuse.
- CPU readbacks.
- CPU-to-GPU video uploads.
- GPU faults.
- Device temperatures.
- Thermal throttling.
- Memory and file-descriptor growth.
- Playback stability.

Separate network buffering from rendering or decoding problems.

A 24 FPS television episode does not need to be rendered at 60 FPS. It needs correct, consistent presentation of its source frames.

Target zero rendering/decoding-related dropped frames after startup, stable synchronization and no progressive degradation.

Document any limitations honestly.

## 13. Hardware video decoding policy

The Exynos MFC hardware decoder remains guarded.

Do not make completion of the current WebKitGTK mission unnecessarily dependent on solving MFC.

For the current mission:

- CPU video decoding is acceptable.
- Hardware GPU rendering is required for the accelerated Stremio path.
- DMA-BUF should be used wherever supported.
- Avoid unnecessary CPU readbacks and repeated pixel copies.
- Optimize the supported libmpv rendering path.

Do not claim hardware video decoding unless actual MFC utilization is proven.

Do not disable firmware guards or activate unsafe MFC paths merely to obtain a successful status.

Record the precise outstanding MFC blocker and prepare a clean handoff for the future PERF19 Penguin Cinema mission.

## 14. Finish system-wide application acceleration

Qualify all installed applications using the existing application graphics matrix.

Cover:

- Native GTK3 applications.
- Native GTK4 applications.
- WebKitGTK 4.1 applications.
- WebKitGTK 6.0 applications.
- Nuxel PWAs.
- Compatible Flatpak applications.
- Firefox.
- Chromium-based applications.
- Electron applications.
- Qt applications.
- Multimedia applications.

Use the correct graphics integration for each framework.

Do not assume WebKitGTK fixes automatically accelerate Firefox, Electron or Qt.

For each application record:

- Launch status.
- Toolkit.
- Rendering engine.
- Actual renderer.
- GPU utilization evidence.
- DMA-BUF availability.
- Actual buffer transport.
- Zero-copy qualification.
- Software fallback reason, if applicable.
- Stability.
- Remaining limitations.

Fix remaining integration issues wherever technically feasible within the current architecture.

The target is GPU-first by default wherever supported, not forcing GPU acceleration through incompatible or unsafe mechanisms.

## 15. Preserve and improve the Home launcher

The existing Home Level 4 graphics path is a major achievement and must not regress.

Verify:

- Persistent GPU acceleration.
- DMA-BUF buffer presentation.
- Zero Home SHM commits on the qualified path.
- Zero instrumented CPU readbacks.
- No progressive sluggishness.
- Stable app drawer animations.
- Responsive scrolling.
- Responsive application switching.
- Stable lockscreen transitions.
- Stable display wake.
- Stable GPU buffer reuse.
- No unbounded memory or file-descriptor growth.

Target sustained 60 Hz frame pacing where the display and workload support it.

Measure frame intervals and actual presentation timestamps.

Do not use cumulative DMA-BUF commit counts as an FPS measurement.

The Home launcher should remain responsive even while other applications are active.

## 16. Persistent ButterSmooth endurance qualification

Complete the outstanding PERF18W acceptance gates:

- Three successful warm reboots, including existing valid evidence where applicable.
- Two owner-assisted cold boots.
- 100 secure lock/unlock and display wake transitions.
- At least one hour of sustained interactive graphics testing.
- Repeated application launching and closing.
- Repeated app drawer interaction.
- Repeated application switching.
- Sustained multimedia playback.
- Memory and buffer lifecycle verification.
- GPU fault monitoring.
- Display recovery verification.

Preserve secure lockscreen authentication.

Do not automate authentication bypasses.

Request owner interaction only when physically necessary.

Verify that the system remains smooth after extended use, not merely during the first few seconds.

## 17. Regression protection

Ensure the graphics changes do not break:

- Boot.
- Existing Home launcher.
- Lockscreen.
- Touch input.
- Display brightness.
- Audio.
- Wi-Fi.
- Hotspot.
- Bluetooth.
- USB.
- SSH.
- Existing telephony functionality.
- Existing application functionality.
- Recovery and rollback mechanisms.

Preserve the established ButterSmooth boot baseline.

Run the existing relevant regression suites.

Investigate new failures caused by this mission and fix them.

Clearly distinguish pre-existing unrelated failures from new regressions.

## 18. Package everything for persistent reuse

This is critical.

We do not want to compile WebKitGTK from scratch again simply because the phone is rebooted, Stremio is reinstalled or another compatible GTK4 application is installed.

Ensure that all required compiled artifacts are properly packaged, versioned and included in the existing Nuxel release mechanism.

Include:

- Custom WebKitGTK 6.0 binaries.
- Required JavaScriptCore libraries.
- Required helper processes.
- Runtime-compatible graphics integration.
- Deployment manifests.
- Checksums.
- Required patches.
- Build provenance.
- Reproducible build instructions.
- Persistent provider configuration.
- Rollback support.

Verify installation from packaged artifacts without recompilation.

Maintain compatibility with existing WebKitGTK 4.1 artifacts.

Future compatible applications should reuse the shared implementation.

Future security updates or incompatible runtime upgrades may legitimately require new builds.

## 19. Update the existing documentation

Update the existing canonical documentation with the final actual results.

Include:

- Final architecture.
- WebKitGTK 4.1 and 6.0 coexistence.
- Stremio black-screen root cause and resolution.
- Build completion evidence.
- Deployment evidence.
- Application compatibility matrix.
- GPU acceleration evidence.
- DMA-BUF and zero-copy evidence.
- Stremio 1080p playback measurements.
- Endurance results.
- Known limitations.
- Remaining MFC work.
- Reproduction instructions.

Do not create redundant documentation files.

Do not leave stale statements that contradict the actual deployed implementation.

## 20. Final version, Git and release workflow

After all required qualification gates pass:

- Confirm version consistency across the repository.
- Finalize `v0.9.42-beta`.
- Verify the live device version.
- Update existing release documentation.
- Run the relevant tests.
- Validate artifact manifests and checksums.
- Review the complete Git diff.
- Ensure no credentials, private content or unnecessary build files are committed.
- Commit all intended changes.
- Push to `cs/perf18w-buttersmooth-final-qualification`.
- Update existing PR #108.
- Verify CI results.
- Remove draft status when qualified.
- Merge into main.
- Trigger the existing release workflow.
- Verify the resulting tag and release artifacts.

Do not create duplicate PRs.

Do not overwrite an existing published release or tag without explicit authorization.

If any mandatory acceptance gate remains genuinely blocked, preserve the completed work on the feature branch and report the exact outstanding gate rather than merging an unqualified implementation.

## 21. Final mission report

Provide one final consolidated report containing:

- WebKitGTK build result.
- Deployment result.
- Live Nuxel version.
- GTK3 compatibility.
- GTK4 compatibility.
- PWA acceleration.
- Flatpak acceleration.
- Application graphics matrix.
- Home graphics level.
- DMA-BUF evidence.
- Zero-copy evidence.
- Stremio interface result.
- Parks and Recreation playback result.
- Actual playback performance.
- CPU/GPU measurements.
- Endurance results.
- Reboot results.
- Regression results.
- Remaining MFC limitations.
- Git commit hashes.
- PR status.
- Release status.

Use PASS, FAIL, BLOCKED or NOT APPLICABLE for each acceptance criterion.

No invented results.

No premature declarations of success.

No unnecessary rebuilds.

No half-finished deployment.

No stopping at compilation completion.

## FINAL DIRECTIVE

Adopt the existing WebKitGTK compilation.

Protect it.

Monitor it.

Recover incrementally if necessary.

Finish it.

Deploy it.

Make the Stremio black screen disappear.

Make GTK3, GTK4, PWAs and compatible Flatpaks benefit from the reusable native graphics infrastructure.

Prove persistent hardware acceleration and zero-copy wherever applicable.

Play Parks and Recreation in 1080p on the physical Nuxel phone.

Verify that the penguin remains ButterSmooth.

Complete the qualification, documentation, Git and release process.

ACTION MISSION. CONTINUE UNTIL THE DEFINITION OF DONE IS SATISFIED.

LONG LIVE THE BUTTERSMOOTH PENGUIN.
