# NUXEL — PERF18W FINAL ENDGAME
## OPERATION BUTTERSMOOTH PENGUIN BOSSMAN: RON SWANSON STRIKES BACK

**ACTION MISSION. IMPLEMENTATION, BUILD, LIVE DEPLOYMENT, QUALIFICATION, VERSION BUMP, PUSH AND MERGE.**

The previous mission achieved a major breakthrough: the owner personally observed actual smooth 1080p Stremio playback on the physical Samsung Galaxy S10+ running Nuxel.

However, this successful launch used a portrait-oriented, light-themed GTK application configuration. Clicking the actual Stremio application icon from Nuxel Home launches the intended forced-landscape application but still produces a black screen.

This is unacceptable for production.

The working accelerated graphics implementation must become the standard application launch path throughout Nuxel.

The owner must be able to click Stremio or any other supported application icon and automatically receive the correct GPU-accelerated graphics implementation, DMA-BUF transport and qualified zero-copy presentation wherever technically supported.

No manual SSH launch commands. No diagnostic-only launchers. No temporary environment hacks. No alternative Stremio application as a substitute for the actual installed application.

Finish this implementation completely.

---

## 1. MISSION ENVIRONMENT

- Repository: https://github.com/illdynamics/nuxel
- Local repository: `/Users/wicked/x/nuxel`
- Feature branch: `cs/perf18w-buttersmooth-final-qualification`
- Existing pull request: https://github.com/illdynamics/nuxel/pull/108
- Target branch: `main`
- Mandatory final version: **v0.9.48-beta**
- Device: Samsung Galaxy S10+ SM-G975F, beyond2lte
- SoC: Exynos 9820
- GPU: ARM Mali-G76 MP12
- Device SSH: `nuxel-s10`
- Mac build infrastructure: `/Users/wicked/x/nuxel/.buildstreets/`
- Lima VM: `nuxel-buildstreet`
- Build host: MacBook Pro M1 Max, 32 GB RAM

This prompt supersedes previous mission instructions prohibiting version bumps and merging.

The owner authorizes all necessary in-scope implementation, compilation, deployment, testing, Git LFS uploads, commits, pushes and merging of PR #108 after successful qualification.

Do not create a duplicate graphics feature branch or pull request.

Time and token consumption are not reasons to abandon the implementation. Preserve durable checkpoints so that an interrupted agent session can resume without repeating completed work.

---

## 2. PRESERVE THE BREAKTHROUGH FIRST

Before modifying anything:

1. Inspect the current local Git status, worktree state, uncommitted changes and recent commits.
2. Inspect current remote feature branch and main.
3. Identify all artifacts generated during the previous execution.
4. Identify the exact WebKitGTK, JavaScriptCore, Mesa, Phoc and wlroots binaries currently deployed.
5. Identify the successful portrait Stremio launch command and environment from previous logs, shell history, systemd units and execution receipts.
6. Preserve the working runtime libraries, wrappers, configuration and deployment manifests.
7. Record SHA-256 hashes of the working artifacts.
8. Create a recoverable checkpoint of the working implementation.
9. Preserve the owner's existing Stremio account, application data and settings.
10. Coordinate with other active agents and worktrees.

Do not discard the successful local changes.

Do not use destructive Git resets.

Do not unnecessarily rebuild WebKitGTK.

Do not delete useful compiler caches.

Do not interfere with concurrent mobile networking, telephony, audio, boot optimization or media development.

The owner-observed smooth 1080p playback is a known functional baseline. Its exact technical rendering and decoding path still requires qualification.

---

## 3. FIX THE ACTUAL ROOT CAUSES FROM THE PREVIOUS EXECUTION

The previous execution ended with these relevant errors:

```text
Failed to set property sub-ass-force-margins: Unsupported
Failed to set property force-media-title: Unsupported

TU: error: ../src/freedreno/vulkan/tu_knl.cc:395:
failed to open device /dev/dri/renderD128
(VK_ERROR_INCOMPATIBLE_DRIVER)

MESA: error: Opening /dev/dri/card0 failed:
Permission denied

MESA: error: Opening /dev/dri/renderD128 failed:
Permission denied

error: Unable to allocate instance id
```

Earlier WebView IPC errors included:

```text
Failed to send message:
TypeError: undefined is not a function
```

The previous agent attempted manual launches, incomplete session environments, direct Flatpak launches and screenshot/OCR inspection.

Stop guessing based on screenshot colors.

Determine and fix the actual launch, rendering, application initialization and lifecycle defects.

Treat the following as separate hypotheses until proven:

- Incorrect production launcher arguments.
- Different application executable or application package.
- Different WebKitGTK runtime generation.
- Missing session environment.
- Incorrect EGL vendor selection.
- Incorrect Vulkan driver probing.
- Missing or incorrect sandbox GPU device exposure.
- Flatpak instance allocation failure.
- Incorrect application lifecycle handling.
- WebView-to-shell IPC initialization failure.
- Forced-landscape surface configuration failure.
- DMA-BUF resize or buffer lifecycle failure.

Do not assume that fixing one automatically fixes all others.

---

## 4. COMPARE WORKING PORTRAIT AND BROKEN LANDSCAPE LAUNCHES

This is the highest-priority implementation task.

Identify precisely what the successful portrait application was.

Determine whether it was:

- The same Stremio Flatpak application.
- A different installed Stremio package.
- A native GTK application.
- A diagnostic WebKitGTK shell.
- The same executable launched with different arguments.
- A different WebKitGTK or Mesa runtime configuration.

Capture the working launch and the actual Home-icon launch side by side.

Compare:

- Desktop entry and application ID.
- Executable path.
- Complete argument vector.
- Effective user and group.
- Supplementary groups.
- Systemd unit and cgroup.
- Process lifetime.
- Flatpak installation and runtime.
- Flatpak permissions and overrides.
- Runtime directory ownership.
- Wayland socket.
- Session D-Bus socket.
- PulseAudio and PipeWire sockets.
- GTK theme and settings.
- GDK backend.
- WebKitGTK library mappings.
- JavaScriptCore library mappings.
- WebProcess and GPUProcess executable paths.
- Mesa library mappings.
- EGL vendor.
- OpenGL ES renderer.
- Vulkan ICD selection.
- GPU device access.
- DMA-BUF allocator.
- Buffer transport.
- Surface dimensions.
- Output transform.
- Orientation policy.
- Fullscreen configuration.
- libmpv rendering backend.
- Application IPC initialization.
- Exit status and termination reason.

Capture sensitive environment values only when necessary and redact credentials and tokens from stored evidence.

Identify the minimum proven differences responsible for the broken production launch.

Implement the working graphics configuration in the canonical launcher.

Do not simply replace the intended landscape application with the portrait application.

---

## 5. FIX THE CANONICAL NUXEL APPLICATION LAUNCH ARCHITECTURE

Trace the complete application activation path:

```text
Nuxel Home application icon
    → Application activation request
    → Nuxel Bridge
    → Application provider
    → Graphics runtime policy
    → Session environment
    → Application process / Flatpak sandbox
    → WebKitGTK / GTK / EGL
    → Mali-G76
    → Wayland DMA-BUF where supported
    → Phoc / wlroots
    → Samsung DECON
```

Inspect the actual repository and deployed implementations.

Relevant known components include:

```text
/usr/lib/nuxel/nuxel-bridge/
flatpak_provider.py
/usr/libexec/nuxel/nuxel-phone-launch.sh
tools/s10plus/a67/stage-webkitgtk6-gpu-flatpak.sh
```

The phone launcher provides evidence of the intended session environment but is not automatically the correct implementation for every application.

Find the actual Home application activation code.

Implement a shared, framework-aware application launch policy rather than duplicating inconsistent environment variables across multiple scripts.

The policy must support:

- Native GTK3 applications.
- Native GTK4 applications.
- WebKitGTK 4.1 applications.
- WebKitGTK 6.0 applications.
- PWA applications.
- Flatpak applications.
- Stremio.
- Other supported application frameworks.

Every application must automatically receive the appropriate graphics runtime for its toolkit, ABI, sandbox and supported rendering path.

Do not inject GTK4 WebKit libraries into GTK3 applications.

Do not inject WebKit libraries into applications that do not use WebKit.

Do not globally override library paths in a way that breaks unrelated applications.

Preserve legitimate software-rendered widgets where GPU rendering is not supported.

Make acceleration the production default wherever technically supported.

---

## 6. FIX SESSION ENVIRONMENT AND APPLICATION IDENTITY

Establish one authoritative source of session configuration.

Verify the actual live session values before applying them.

Previously observed session configuration includes:

```text
XDG_RUNTIME_DIR=/run/nuxel-wayland
WAYLAND_DISPLAY=wayland-0
XDG_SESSION_TYPE=wayland
XDG_CURRENT_DESKTOP=Nuxel
GDK_BACKEND=wayland
GTK_THEME=Adwaita:dark
GSETTINGS_BACKEND=dconf
DBUS_SESSION_BUS_ADDRESS=unix:path=/run/nuxel-wayland/bus
PULSE_SERVER=unix:/run/nuxel-wayland/pulse/native
PIPEWIRE_RUNTIME_DIR=/run/nuxel-wayland
HOME=/home/nuxel
XDG_DATA_HOME=/home/nuxel/.local/share
```

Validate these values against the actual session user and current device architecture.

Do not blindly hardcode the same values into every sandbox.

Verify:

- Runtime directory ownership and permissions.
- Correct effective UID/GID.
- Correct session D-Bus connectivity.
- Correct Wayland connectivity.
- Correct audio socket connectivity.
- Portal functionality.
- Flatpak helper functionality.
- Application activation and focus.
- Application exit and restart.
- MPRIS integration where applicable.
- Environment propagation into child processes.
- Correct user application data location.

Ensure Home launches applications through the same validated production environment after every reboot.

No root-launched graphical applications as a production workaround.

---

## 7. FIX FLATPAK INSTANCE ALLOCATION AND LIFECYCLE

Permanently resolve:

```text
error: Unable to allocate instance id
```

Do not assume a stale instance collision without evidence.

Inspect:

- `flatpak ps`
- Actual running Flatpak instances.
- Bubblewrap processes.
- Flatpak session helpers.
- Runtime directory structure.
- Instance directory ownership.
- Directory permissions.
- Lock files and open descriptors.
- Process cgroups.
- Instance metadata.
- Available disk space and inodes.
- Runtime directory initialization.
- Flatpak and helper logs.
- Actual failing filesystem operations.

Use narrowly scoped tracing when necessary to identify the failing allocation operation and errno.

Implement correct lifecycle handling for:

- First launch.
- Repeated icon taps.
- Existing-instance activation.
- Closing applications.
- Relaunching applications.
- Application crashes.
- Session restart.
- Warm reboot.
- Cold boot.

Do not use broad `pkill` commands as normal application lifecycle management.

Do not recursively delete active Flatpak runtime directories.

Do not terminate unrelated Flatpak applications.

Do not remove application data.

Do not disable Flatpak isolation.

Any cleanup of orphaned instance metadata must first establish that the instance is genuinely inactive and that cleanup is safe.

Add regression tests for stale-instance recovery and repeated application activation.

---

## 8. FIX GPU DEVICE AND DRIVER SELECTION

The Samsung uses Mali-G76, not Qualcomm Adreno.

Freedreno/Turnip Vulkan probing is not the intended graphics implementation.

Inspect the actual runtime's:

- EGL vendor configuration.
- Vulkan ICD manifests.
- Mesa driver selection.
- OpenGL ES library resolution.
- GBM integration.
- Kbase integration.
- GPU device nodes.
- Device permissions.
- Flatpak sandbox device exposure.
- Application-specific graphics configuration.

Preserve the established Nuxel Mesa/Panfrost/Kbase graphics implementation.

Verify the actual use of `/dev/mali0` and any other required allocator or presentation nodes.

Determine whether `/dev/dri/card0` and `/dev/dri/renderD128` are genuinely required by the intended path or are merely being probed by an inappropriate backend.

Do not grant unrestricted device access merely to suppress errors.

Do not use `chmod 777`.

Do not globally expose every GPU or display device.

Do not disable the sandbox.

Do not introduce a fake renderer identity.

Use narrowly scoped device permissions and application/runtime policies.

Select the proven EGL/OpenGL ES path for Stremio and other applicable applications.

Do not force Vulkan on this hardware configuration.

Eliminate incorrect driver selection where it affects functionality. Document harmless optional probing separately if it cannot reasonably be eliminated.

Verify actual renderer identity from inside the application sandbox, not merely from a host EGL probe.

---

## 9. FIX FORCED LANDSCAPE AND DARK THEME

The production Stremio application must open in the intended forced-landscape orientation when clicked from Nuxel Home.

Preserve the intended Nuxel dark appearance.

The previous successful portrait/light-theme launch is a diagnostic baseline, not the desired final user experience.

Inspect:

- Application orientation metadata.
- Nuxel Home orientation policy.
- Bridge activation sequence.
- Phoc output transform.
- wlroots output state.
- XDG toplevel configure/acknowledge lifecycle.
- Surface buffer dimensions.
- Buffer transforms.
- Viewport dimensions.
- GTK allocation and resize behavior.
- WebKit accelerated backing store resize behavior.
- EGL surface recreation.
- DMA-BUF allocation and import after resize.
- libmpv video surface dimensions.
- Fullscreen transitions.
- Touch coordinate transformation.
- DECON presentation dimensions and stride.

Determine whether the black screen occurs:

1. Before application initialization.
2. During orientation changes.
3. During initial surface configuration.
4. During WebKit backing-store allocation.
5. During DMA-BUF import.
6. During GPU composition.
7. During native display presentation.
8. During mpv video initialization.

Implement the correct event-driven configuration and synchronization sequence.

Do not solve the issue with arbitrary fixed sleep delays.

Do not disable landscape orientation to make the test pass.

Do not force CPU rendering to avoid the black screen.

Do not disable DMA-BUF globally.

Verify:

- Stremio launches directly into landscape.
- Actual interactive Stremio UI appears.
- Touch input corresponds to the displayed controls.
- Dark theme is applied where supported.
- Video playback remains smooth.
- Fullscreen entry and exit work.
- Returning Home restores the intended Home orientation.
- Reopening Stremio restores the intended landscape orientation.
- No black screens occur during repeated transitions.

---

## 10. FINISH WEBKITGTK RUNTIME INTEGRATION

Preserve the previously compiled and working WebKitGTK runtimes.

The previous mission targeted WebKitGTK 2.54.3 for GTK4/API 6.0 compatibility with GNOME Platform 50.

Verify the actual deployed source and binary versions.

Do not assume the previous intended version was successfully deployed.

Qualify:

- WebKitGTK 4.1 runtime.
- WebKitGTK 6.0 runtime.
- Matching JavaScriptCore libraries.
- WebProcess.
- GPUProcess.
- NetworkProcess.
- Injected bundles.
- Runtime resources.
- SONAMEs.
- ABI compatibility.
- Dependency closure.
- ELF architecture.
- GLIBC and GLIBCXX requirements.
- Correct runtime library selection.
- Correct sandbox integration.
- Correct GPUProcess initialization.
- Correct WebView-to-shell IPC.

Verify actual loaded binaries through process mappings.

Resolve the earlier JavaScript IPC failure if it remains reproducible.

Do not treat D-Bus as the proven cause without checking the actual IPC implementation.

Use the existing Penguin Factory on the Mac for any necessary WebKitGTK rebuild.

Reuse compiled objects and caches.

Only rebuild affected components.

Do not launch another unnecessary full WebKitGTK build on the Samsung.

Use atomic, reproducible, idempotent and reversible deployment.

Preserve the existing bwrap compatibility fix and sandbox security.

---

## 11. FINISH ALL-APPLICATION GRAPHICS ACCELERATION

This is not a Stremio-only fix.

Inventory every installed and shipped application.

Ensure each application launched from its actual Home icon receives the correct production graphics policy.

Qualify:

- Nuxel Home.
- App drawer.
- Browser.
- Native GTK3 applications.
- Native GTK4 applications.
- PWA applications.
- WebKitGTK applications.
- Flatpak applications.
- Stremio.
- Media players.
- Other supported frameworks.

Preserve and qualify all four graphics levels.

### Level 1 — Native GPU rendering

Prove actual Mali-G76 hardware rendering for applicable application content.

### Level 2 — Accelerated compositor

Prove Phoc/wlroots GLES2 hardware composition without unexpected pixman fallback.

### Level 3 — Native DMA-BUF transport

Prove actual allocation, export, import, sharing, synchronization, release and reuse.

### Level 4 — Native display presentation and qualified zero-copy

Prove the relevant application-to-compositor and compositor-to-display boundaries.

Preserve native DECON presentation.

Distinguish GPU composition from direct scanout.

Do not claim universal zero-copy merely because DMA-BUF exists.

Do not claim GTK3 Cairo widgets are GPU-rendered when they are not.

Do not force incompatible application rendering paths.

For every application, record:

- Application ID.
- Application version.
- Framework.
- Actual launch provider.
- Runtime library generation.
- Actual renderer.
- Application rendering backend.
- Buffer transport.
- Compositor backend.
- Display presentation backend.
- CPU readbacks where measurable.
- Buffer lifecycle.
- Expected or unexpected fallback.
- Actual launch and interaction result.

Use explicit PASS, FAIL, UNSUPPORTED, NOT APPLICABLE and PENDING statuses.

Fix every achievable implementation failure.

Document genuine technical limitations without hiding them.

---

## 12. FINISH LIBMPV PLAYBACK INTEGRATION

Inspect the actual Stremio libmpv integration.

Resolve rendering and playback defects.

Verify:

- Actual video output backend.
- Actual graphics API.
- Actual GPU renderer.
- Video decoding backend.
- Video texture upload behavior.
- GPU video rendering.
- Audio output.
- Audio/video synchronization.
- Subtitle rendering.
- Seeking.
- Pause and resume.
- Fullscreen behavior.
- Application responsiveness.

Investigate the unsupported mpv properties:

```text
sub-ass-force-margins
force-media-title
```

Determine whether they are harmless compatibility warnings or indicate an actual integration defect.

Correct unsupported property handling where appropriate.

Do not patch mpv merely to hide harmless warnings.

Do not confuse GPU video rendering with hardware video decoding.

Native MFC hardware decoding remains PERF19 — Operation Penguin Cinema.

Preserve the existing MFC firmware guard.

Smooth software-decoded 1080p playback with GPU rendering and qualified DMA-BUF presentation is acceptable for this mission.

Do not expand the mission into an unsafe MFC firmware experiment.

---

## 13. BUILD AND DEPLOY EVERY CHANGE TO THE LIVE DEVICE

All implementation changes must be compiled, packaged and deployed to the physical Samsung Galaxy S10+.

Use the existing repository build and deployment infrastructure.

Use the Mac Penguin Factory for heavy WebKitGTK compilation.

Use the existing native device build toolkit for appropriate smaller components.

Build every affected component, including where applicable:

- Nuxel Bridge.
- Application providers.
- Application launcher.
- Graphics policy.
- Runtime staging scripts.
- Native GTK applications.
- WebKitGTK.
- Mesa.
- Phoc.
- wlroots.
- Native presentation components.
- Graphics instrumentation.

Do not leave source-only fixes undeployed.

Do not claim a change works merely because a build succeeds.

Verify:

- Source revision.
- Build provenance.
- Artifact hashes.
- Deployment manifest.
- Actual installed files.
- Actual running process binaries.
- Actual loaded libraries.
- Runtime configuration.
- Service restart behavior.
- Reboot persistence.

Preserve transactional deployment and rollback.

Do not unnecessarily flash the kernel.

Do not introduce Android userspace dependencies.

---

## 14. THE ACTUAL APPLICATION ICON ACCEPTANCE TEST

This is the first mandatory production acceptance gate.

Start from the normal Nuxel Home screen.

Using the physical device or the established safe input automation:

1. Open the application drawer.
2. Click the actual installed Stremio application icon.
3. Verify that Stremio launches.
4. Verify the intended landscape orientation.
5. Verify the intended dark appearance where supported.
6. Verify that the actual interactive library appears.
7. Verify that navigation and touch input work.
8. Verify actual GPU acceleration.
9. Verify actual DMA-BUF transport where applicable.
10. Return Home.
11. Verify Home orientation and responsiveness.
12. Reopen Stremio through the same icon.
13. Close Stremio normally.
14. Reopen it again.

Repeat at least 20 launch, close and reopen cycles.

Test repeated icon taps while the application is already running.

There must be:

- No persistent black screen.
- No stuck splash screen.
- No instance allocation failure.
- No application lifecycle corruption.
- No unexpected GPU fallback.
- No unintended orientation regression.
- No broken touch coordinates.
- No unexplained application crash.

A successful SSH-launched application does not satisfy this gate.

The actual Home icon must work.

---

## 15. THE ULTIMATE RON SWANSON ACCEPTANCE TEST — FINAL EDITION

Launch Stremio exclusively through the actual production Home application icon.

The application must open in its intended landscape configuration.

Use the owner's legitimately accessible content.

Play an actual episode of:

**PARKS AND RECREATION — 1080p.**

Ron Swanson must actually appear on the Samsung display.

The owner previously observed smooth playback in the portrait application. Reproduce that experience through the actual production landscape application.

Play one complete episode and accumulate at least 30 minutes of actual playback.

If necessary, continue into another episode or replay sufficient content.

Test:

- Initial playback.
- Pause and resume.
- Seeking forward.
- Seeking backward.
- Fullscreen entry and exit.
- Volume adjustment.
- Subtitle rendering.
- Returning Home during playback.
- Returning to Stremio.
- Repeated playback startup.
- Touch responsiveness.

Capture:

- Actual episode and resolution.
- Source codec.
- Source frame rate.
- Decoded frame rate.
- Dropped and late frames.
- Audio/video synchronization.
- Buffering events.
- Audio interruptions.
- Decoder implementation.
- Actual video renderer.
- Actual WebKit renderer.
- GPU utilization.
- CPU utilization.
- CPU and GPU temperatures.
- Memory consumption.
- File descriptor lifecycle.
- DMA-BUF allocation/import evidence.
- Presentation evidence.
- CPU readback evidence where measurable.
- EGL errors.
- GPU faults and resets.
- Application crashes.

Distinguish network buffering from rendering and decoding problems.

Do not use screenshots or OCR as sole evidence of successful playback.

Do not declare success based on non-black pixels.

Do not substitute a local video player for Stremio.

Do not bypass authentication.

Request owner interaction only where genuinely necessary.

Do not commit copyrighted video content or credentials.

The final acceptance gate requires actual smooth, usable landscape Stremio playback through the normal application icon.

---

## 16. PERSISTENT BUTTERSMOOTH QUALIFICATION

Preserve valid previous qualification evidence where the relevant implementation and artifact identity have not changed.

Repeat affected tests after production changes.

Complete:

- One actual hour of mixed-use graphics endurance.
- At least 100 secure lock/unlock transitions.
- At least three warm reboots.
- Cold boot qualification with owner assistance where required.
- Repeated Home and app drawer interactions.
- Repeated application launches.
- Application switching.
- Browser interaction.
- Landscape and portrait transitions.
- Frame pacing measurements.
- Buffer lifecycle measurements.
- Memory growth measurements.
- File descriptor growth measurements.
- Thermal measurements.

After every reboot:

1. Verify the graphics renderer.
2. Verify Phoc GLES2 operation.
3. Verify Home DMA-BUF presentation.
4. Launch Stremio through the actual icon.
5. Verify landscape orientation.
6. Verify interactive UI.
7. Verify playback.
8. Verify no Flatpak instance allocation failure.
9. Verify no unexpected software fallback.

Target consistent frame pacing within the approximately 16.67 ms frame budget of the 60 Hz display where workload and hardware permit.

Do not derive FPS from DMA-BUF commit counts.

Preserve thermal protection.

Do not leave the phone in a benchmark-only configuration.

---

## 17. STRICT GRAPHICS EVIDENCE AND REGRESSION CHECKS

Complete the outstanding PR #108 qualification requirements.

Verify that the current evidence implementation rejects:

- Stale evidence.
- Future-dated evidence.
- Incorrect process identities.
- Reused PIDs.
- Incorrect boot identity.
- Invalid counters.
- Unrelated application surfaces.
- Unsupported zero-copy claims.

Capture actual:

- Buffer allocations.
- Buffer imports and exports.
- Buffer reuse and release.
- File descriptor ownership.
- Fence synchronization.
- DMA-BUF commits.
- SHM commits.
- Unknown buffer commits.
- CPU readbacks.
- GPU draws.
- Presentation completions.
- Discarded frames.
- Import failures.
- Rendering failures.
- GPU faults.

Do not report unavailable metrics as zero.

Verify no regressions in:

- Home.
- App drawer.
- Touch input.
- Display brightness.
- Secure lockscreen.
- Wi-Fi.
- Existing mobile networking functionality.
- Existing telephony functionality.
- Existing microphone and speaker functionality.
- USB.
- Browser.
- Native applications.
- Book Player.
- Boot performance.
- Power management.

Do not attempt to solve unrelated pre-existing subsystem defects as part of this mission.

Preserve the existing working baseline of those subsystems.

---

## 18. SYNCHRONIZE WITH CURRENT MAIN

The repository has concurrent development missions.

Before final qualification and merge:

```bash
git fetch origin
git status
git branch --show-current
git log -10 --oneline
```

Verify the current PR head and base.

Safely integrate the latest `origin/main` into:

```text
cs/perf18w-buttersmooth-final-qualification
```

Preserve all newer main changes.

Resolve merge conflicts semantically.

Do not blindly select ours or theirs.

Do not revert newer mobile networking, audio, boot optimization, application or other subsystem improvements.

Do not force-push over concurrent changes.

The remote PR was previously reported as draft, open and not mergeable. Determine its actual current status and resolve the blockers.

After integrating main, rebuild and redeploy affected components and repeat affected qualification tests.

The final qualified candidate must include the integrated main state.

---

## 19. VERSION-BUMP THE ENTIRE REPOSITORY TO v0.9.48-beta

The mandatory target version is:

**v0.9.48-beta**

This supersedes historical targets v0.9.42-beta and v0.9.44-beta for this mission.

Inspect the canonical versioning architecture.

Update all relevant current Nuxel release version references, including where applicable:

- Root VERSION file.
- `/usr/share/nuxel/VERSION` deployment source.
- Package metadata.
- Meson project versions.
- Application metadata.
- AppStream metadata.
- Release manifests.
- Image manifests.
- Deployment manifests.
- Build metadata.
- Release tooling.
- Version lockstep tests.
- README.
- Changelog.
- Release documentation.

Do not replace independent upstream dependency versions.

Do not rewrite historical changelog entries or historical benchmark results.

Verify that v0.9.48-beta is not already assigned to an incompatible release or existing tag.

Never overwrite an existing release tag.

Run the repository's actual version consistency checks.

The previous PR recorded four version lockstep failures in the main release workflow. Ensure the final integrated candidate resolves them.

Deploy the final versioned build to the physical device.

Verify:

```bash
cat /usr/share/nuxel/VERSION
```

Expected:

```text
v0.9.48-beta
```

Also verify that the displayed version corresponds to the actual deployed binaries and manifests.

A version string alone is not deployment proof.

---

## 20. UPDATE ALL DOCUMENTATION

Update the repository's established documentation structure.

Include:

- Graphics architecture.
- All four graphics acceleration levels.
- Canonical application launch architecture.
- Shared graphics runtime policy.
- Session environment.
- Flatpak lifecycle.
- GPU device permissions.
- EGL and driver selection.
- Forced-landscape handling.
- GTK theme integration.
- WebKitGTK runtime versions.
- ABI qualification.
- Build provenance.
- Penguin Factory configuration.
- Deployment and rollback.
- Per-application graphics qualification matrix.
- DMA-BUF lifecycle.
- Zero-copy boundaries.
- Frame pacing.
- Reboot persistence.
- Endurance results.
- Regression results.
- Ron Swanson acceptance results.
- Known technical limitations.
- Remaining PERF19 hardware video decoding scope.
- v0.9.48-beta changelog.

Update the existing handoff document:

```text
docs/perf18s/perf18w-final-qualification.md
```

Preserve raw evidence in the established qualification evidence directory.

Include machine-readable acceptance receipts.

Document the exact root causes of the portrait-versus-landscape discrepancy and Flatpak instance allocation failure.

Do not claim unverified results.

Do not include credentials, personal application data or copyrighted video.

---

## 21. PACKAGE AND VERIFY GIT LFS ARTIFACTS

Preserve the complete qualified runtime artifacts under the repository's established release layout.

Include all necessary:

- WebKitGTK libraries.
- JavaScriptCore libraries.
- Runtime helpers.
- GPUProcess.
- Resources.
- Mesa components.
- Native graphics components.
- Build receipts.
- Source manifests.
- Patch manifests.
- ABI receipts.
- SHA-256 checksums.
- Required licenses.

Use Git LFS for appropriate large binary artifacts.

Run:

```bash
git diff --check
git lfs status
git lfs ls-files
git lfs fsck
```

Verify all required LFS objects are uploaded.

Verify independent checkout hydration.

Verify artifact hashes after hydration.

Do not commit VM images, compiler caches, build directories, credentials or temporary objects.

Keep `.buildstreets/` local and gitignored.

Preserve verified local backups.

---

## 22. COMMIT, PUSH AND FINALIZE PR #108

Only after implementation, build, deployment and mandatory qualification:

1. Review the complete diff.
2. Stage all relevant mission changes.
3. Preserve unrelated local changes.
4. Run all relevant repository tests.
5. Verify version lockstep.
6. Verify deployment receipts.
7. Verify Git LFS integrity.
8. Commit the final candidate.
9. Push to the existing feature branch.
10. Verify the remote branch contains the intended commit.
11. Verify PR #108 references that exact candidate.

Suggested commit message:

```text
PERF18W: finalize production GPU application launches,
landscape Stremio playback and persistent ButterSmooth
qualification for v0.9.48-beta
```

Push to:

```bash
git push origin cs/perf18w-buttersmooth-final-qualification
```

Update the existing PR title to:

```text
PERF18W — Persistent ButterSmooth, all-app GPU
acceleration and Ron Swanson qualification —
v0.9.48-beta
```

Update the PR description with actual implementation details, qualification evidence, deployment hashes, known limitations and test results.

Mark the PR ready for review after mandatory gates pass.

Resolve applicable review comments and CI failures.

Do not bypass required branch protection.

Do not create a duplicate PR.

---

## 23. MERGE PR #108 INTO MAIN

The owner explicitly authorizes merging the qualified PR.

Verify:

- Correct feature branch.
- Correct target branch.
- Latest main integrated.
- No unresolved merge conflicts.
- Mandatory acceptance gates passed.
- Required CI checks passed.
- Correct version v0.9.48-beta.
- Correct Git LFS objects.
- Actual live deployment completed.
- Correct PR head commit.

Merge PR #108 into main using the repository's supported merge method.

Verify GitHub reports the PR as merged.

Fetch the resulting main commit.

Verify main contains the complete qualified implementation.

Verify the final main tree matches the qualified candidate, accounting for the merge method.

If integration introduced relevant differences, rebuild, redeploy and repeat affected tests.

Do not create or publish a release tag unless separately authorized or required by an already authorized release procedure.

This mission explicitly requires the version bump, live deployment, push and merge.

---

## 24. FINAL DEFINITION OF DONE

Do not declare success until all mandatory conditions are satisfied.

- Actual Stremio application icon works.
- Actual Stremio opens in intended landscape orientation.
- Intended dark appearance works where supported.
- No persistent black screen.
- No stuck splash screen.
- No Flatpak instance allocation failure.
- Correct production session environment.
- Correct GPU runtime selection.
- Actual Mali-G76 hardware rendering.
- Correct WebKitGTK runtime integration.
- Maximum achievable GPU acceleration across all supported application frameworks.
- Qualified DMA-BUF transport wherever applicable.
- Qualified zero-copy boundaries wherever applicable.
- Stable native DECON presentation.
- Actual 1080p Parks and Recreation playback through the production icon.
- At least 30 minutes of playback qualification.
- Persistent ButterSmooth operation.
- Mandatory endurance and reboot qualification.
- No unexpected graphics regressions.
- No regressions in previously working independent subsystems.
- All changes built.
- All changes deployed live.
- Repository version-bumped to v0.9.48-beta.
- Live device version verified.
- Documentation updated.
- Git LFS artifacts verified.
- All mission changes committed and pushed.
- PR #108 merged into main.

If a mandatory gate genuinely cannot pass, preserve a durable checkpoint and report the exact blocker. Do not mark an incomplete implementation as qualified or merge it prematurely.

---

## 25. FINAL REPORT

Produce a concise but technically complete final report containing:

1. Exact root cause of the working portrait versus broken landscape launch.
2. Exact root cause of Flatpak instance allocation failure.
3. Canonical application launch changes.
4. GPU driver and runtime selection changes.
5. WebKitGTK runtime qualification.
6. Orientation and theme fixes.
7. Per-application acceleration matrix.
8. Level 1–4 graphics evidence.
9. Actual zero-copy boundaries.
10. Ron Swanson playback statistics.
11. CPU/GPU utilization and thermal results.
12. Frame pacing and endurance results.
13. Reboot persistence results.
14. Regression results.
15. Build and deployment hashes.
16. Live device version.
17. Final feature branch commit.
18. Git LFS verification.
19. PR #108 merge result.
20. Final main commit.
21. Any genuine remaining technical limitations.

Use actual measured results.

No fabricated metrics.

No imaginary benchmarks.

No imaginary zero-copy.

No imaginary Ron Swanson.

**PRESERVE → FIX → BUILD → DEPLOY → CLICK → LANDSCAPE → ACCELERATE → RON SWANSON → QUALIFY → VERSION-BUMP → COMMIT → PUSH → MERGE.**

THE WORKING PORTRAIT IMPLEMENTATION PROVES THAT A FUNCTIONAL PLAYBACK PATH EXISTS.

NOW MAKE IT THE REAL PRODUCTION EXPERIENCE.

**NUXEL v0.9.48-beta.**

**OPERATION BUTTERSMOOTH PENGUIN BOSSMAN — FINISH IT.**

EXECUTE NOW. 🐧🔥
