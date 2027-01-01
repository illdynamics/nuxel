# PERF18O — ZEROCOPY ULTRASMOOTH FOREVER
## OPERATION: PERMANENT PRODUCTION GRAPHICS FINALIZATION
### NUXEL v0.9.40-beta

Repository: https://github.com/illdynamics/nuxel

Working branch: `cs/perf18o-persistent-zerocopy`

Parent feature branch: `cs/perf18d-zerocopy-break-the-wall`

Offline preparation PR: https://github.com/illdynamics/nuxel/pull/101

Parent integration PR: https://github.com/illdynamics/nuxel/pull/100

Prepared commit: `42bd38b9eb09b1f8dca799d60f53b6ae69429109`

Target device: Samsung Galaxy S10+ SM-G975F, beyond2lte, Exynos9820, Mali-G76.

Target release: `v0.9.40-beta`

Final report: `./zc-report.md`

Previous workflow failure: `./wf.md`

---

# 00 — MISSION ORDER: ACTION AND RESULTS

WE HAD IT WORKING.

The owner physically experienced the Nuxel desktop running extremely smoothly with native GPU acceleration and zero-copy presentation.

After several additional reboots, that smoothness disappeared.

The previous implementation therefore cannot be considered production-qualified.

Your mission is to permanently restore that ultrasmooth experience, finish the outstanding graphics implementation, eliminate reboot-dependent behaviour and deliver a reproducible, production-grade accelerated Nuxel release.

This is an implementation and execution mission.

NOT an audit.

NOT another feasibility study.

NOT another research mission.

NOT another report explaining what a future agent should implement.

NOT another temporary demonstration.

Do not spend the mission producing plans instead of implementing changes.

Perform only the targeted diagnostics necessary to identify and immediately correct actual defects.

For every discovered defect, execute:

REPRODUCE → FIX SOURCE → BUILD NATIVELY → DEPLOY → TEST → REBOOT → VERIFY.

Continue the implementation and repair cycle until all acceptance gates pass or a genuine hardware, access or authorization blocker prevents further execution.

Do not stop at PARTIAL_SUCCESS simply because the remaining implementation is difficult.

Do not substitute workarounds for production fixes.

Do not claim success based solely on a successful EGL probe, a systemd active state, a telemetry boolean, or a single smooth desktop session.

The owner must experience the same smoothness automatically after every normal boot, screen wake and lock/unlock cycle.

---

# 01 — WHAT HAS ALREADY BEEN ACHIEVED

Do not restart the entire graphics implementation.

Preserve and complete the existing architecture:

- Mali-G76 hardware rendering through Panfrost on kbase.
- Native Phoc GLES2 rendering.
- Exportable UDMABUF-backed GPU buffers.
- Native Wayland DMA-BUF support.
- Persistent compositor DMA-BUF swapchain.
- Native Samsung DECON/DPP presentation.
- Compositor-to-panel zero-copy.
- Exclusive physical framebuffer ownership.
- Correct producer and consumer synchronization.
- Secure black-before-authorized-wake handling.
- Corrected boot-animation handoff.
- Native on-device compilation infrastructure.

Previously qualified runtime telemetry included:

```json
{
  "backend": "native-decon",
  "buffers_seen": 2,
  "reuse": 751,
  "submitted": 753,
  "completed": 753,
  "display_owned": 1,
  "fence_timeouts": 0,
  "failed_commits": 0,
  "display_on": true,
  "secure_authorized": true,
  "wake_pending": false,
  "fatal": false
}
```

The owner confirmed that the desktop was extremely smooth.

This is the experience to restore permanently.

Historical successful telemetry is not proof of the current device state.

---

# 02 — INTEGRATE THE PREPARED OFFLINE FIXES

Work from `cs/perf18o-persistent-zerocopy`.

The prepared PR contains corrections to:

```text
services/nuxel-s10/bin/nuxel-apply-pwnage36000.sh
services/nuxel-s10/bin/nuxel-egl-guard.sh
scripts/nuxel-deploy-live.py
tools/s10plus/a43/package-live.py
tools/s10plus/a43/verify-live.py
tools/s10plus/a67/nuxel-gpu-image-verify.sh
tests/perf18d/test_bootstrap_persistence.py
tests/perf18d/test_packaging.py
tests/pwnage60000/test_egl_guard.py
tests/pwnage62000/test_preload_readiness.py
.github/workflows/release.yml
```

These changes are committed but require qualification.

The boot bootstrap previously used filesystem modification timestamps to decide whether to overwrite deployed session files.

This is unsafe because stale staged copies can acquire newer timestamps after extraction, copying, recovery or rootfs restoration.

The prepared correction makes graphics-related bootstrap files restore-only.

Actual updates must come through deliberate deployment, never an unsolicited boot-time downgrade.

The EGL guardian previously accepted an absent or invalid manifest hash despite its fail-closed contract. This is corrected.

The live deployment path now includes the previously omitted boot bootstrap, EGL guardian, relevant systemd units and native graphics drop-ins.

Review these changes for integration correctness, run their tests, correct any defects immediately and deploy them.

DO NOT merely deploy the GPU binaries while leaving the old boot bootstrap executing.

---

# 03 — CONNECT TO THE PHYSICAL DEVICE IMMEDIATELY

Use the existing Nuxel SSH infrastructure and deployment scripts in `./scripts`.

Use USB networking as the preferred stable connection, with Wi-Fi or the existing serial recovery channel as alternatives.

Use the existing authenticated device access configuration.

Do not disable SSH host-key verification.

Verify device identity before installing anything.

The phone already contains a native aarch64 build toolchain.

Use it.

Before modifying the device, preserve:

- Existing installed BOOT image.
- Known-good accelerated binaries.
- Current userspace configuration.
- Existing GPU manifests.
- Relevant systemd units and drop-ins.
- Existing staged bootstrap assets.
- Working recovery artifacts.

Capture the current failing boot's evidence before restarting anything.

Do not accidentally destroy evidence of the current slowdown by immediately rebooting or blindly deleting fallback markers.

---

# 04 — RESTORE THE REAL ACCELERATED PATH FIRST

Immediately establish which graphics path the current slow desktop is actually using.

Check the live Phoc process, not merely the environment declared in a repository service file.

Verify:

```text
WLR_BACKENDS=nuxel-decon,libinput
WLR_RENDERER=gles2
MESA_KBASE_NODE=/dev/mali0
MESA_LOADER_DRIVER_OVERRIDE=panfrost
```

The actual renderer must be Mali-G76 Panfrost.

Not llvmpipe.

Not Pixman.

Not a VGEM dummy renderer.

Not the legacy CPU framebuffer bridge.

Determine whether the slowdown is caused by:

1. Native DECON no longer being selected.
2. A persistent graphics-safe latch.
3. A temporary GPU fallback marker.
4. An early boot EGL probe failure.
5. The wrong graphics profile.
6. Stale deployed libraries.
7. Boot-time file replacement.
8. A competing framebuffer writer.
9. Client applications falling back to software rendering.
10. Producer-fence or frame-pacing stalls.
11. Incorrect GPU runtime power management.
12. A compositor or application restart loading a different environment.

Correct every actual defect encountered.

Do not assume that native DECON being active automatically means the entire desktop is accelerated.

Do not assume that a slow desktop automatically means native DECON is inactive.

Restore the real ultrasmooth desktop, then make the restoration persistent in committed production code.

---

# 05 — ELIMINATE BOOT-TIME DOWNGRADES PERMANENTLY

Complete the prepared PWN36000 correction.

The actual boot entrypoint is:

```text
/usr/lib/nuxel/stage36000/apply-pwnage36000.sh
```

The canonical repository source is:

```text
services/nuxel-s10/bin/nuxel-apply-pwnage36000.sh
```

The early permissions wrapper executes this staged script.

Deploying a differently named copy elsewhere is insufficient.

Verify that the corrected script is the one actually executed at boot.

Ensure boot-time scripts cannot overwrite qualified versions of:

- Session launcher.
- GPU wrapper.
- Graphics profile.
- EGL vendor configuration.
- Phoc configuration.
- GPU libraries.
- Native presentation policy.
- Preload controller.
- Preload service.
- Home application assets.
- Service-worker cache version.
- Graphics-related systemd units.
- GPU manifest.

Do not use timestamps as software version authority.

Use explicit installation transactions, content hashes, committed versions and validated artifact identities.

Keep the staged recovery assets synchronized with the currently qualified release where appropriate.

If a fresh rootfs build or recovery operation restores these files, it must restore the correct qualified generation.

Do not globally rewrite unrelated networking, audio or device bootstrap logic.

---

# 06 — PERMANENT GPU-FIRST STARTUP POLICY

Complete the production startup path in:

```text
tools/s10plus/a67/nuxel-wayland-gpu-wrapper.sh
tools/s10plus/a45/nuxel-graphics-profile
configs/nuxel/graphics/graphics-profile.json
services/nuxel-session/systemd/nuxel-wayland.service
services/nuxel-session/systemd/nuxel-wayland.service.d/50-kbase-egl.conf
services/nuxel-s10/bin/nuxel-egl-guard.sh
services/nuxel-s10/systemd/nuxel-egl-guard.service
```

The current wrapper can fall back to Pixman after an unsuccessful early EGL probe or a compositor failure.

That is a potential explanation for intermittent slow boots.

Correct the actual failure path.

Implement deterministic readiness for:

- `/dev/mali0`
- `/dev/udmabuf`
- `/dev/fb0`
- Required kernel device initialization.
- Correct GPU device permissions.
- EGL vendor configuration.
- GPU library availability.
- Runtime GPU manifest.
- Display ownership.
- Required compositor initialization.

Use event-driven readiness and bounded retries where appropriate.

Do not introduce arbitrary long sleeps.

Do not introduce unbounded busy polling.

Do not allow a transient readiness race to permanently downgrade a healthy boot.

Distinguish between:

- Transient startup readiness failure.
- Genuine GPU initialization failure.
- Compositor crash.
- Invalid or mismatched installation.
- Deliberately requested recovery mode.

Do not silently treat all of these conditions as equivalent.

Record precise failure reasons.

Ensure safe automatic accelerated recovery where it is technically appropriate and secure.

Preserve deliberate recovery requests.

Never create an endless GPU restart loop.

Never disable the graphics-safe recovery mechanism simply to force acceleration.

A recovery fallback is permitted to protect usability after a genuine failure, but it does not satisfy this mission's acceptance contract.

Once qualified, every ordinary healthy boot must select native acceleration without manual intervention.

---

# 07 — EXACT GRAPHICS ARTIFACT PROVENANCE

The following components have previously diverged between repository, build tree, release assets and installed device:

```text
libEGL_mesa.so.0.0.0
libgallium_dri.so
libwlroots-0.19.so
phoc
nuxel-graphics-profile
nuxel-gpu-status
nuxel-wayland-gpu-wrapper.sh
nuxel-session.sh
graphics-profile.json
gpu-manifest.json
SHA256SUMS
```

Eliminate this divergence.

Historical smooth-build hash prefixes include:

```text
libwlroots-0.19.so: 8e77e2bd
libgallium_dri.so: 2fc4bcf5
libEGL_mesa.so.0.0.0: 51911a45
phoc: dede2878
```

These are historical reference hashes, not mandatory final hashes.

Any changed build must receive correctly regenerated manifests.

Verify actual loaded libraries using process maps and BuildIDs.

Checking a file on disk is insufficient if Phoc or WebKit is still using an older mapped inode.

Ensure:

- Source revisions match build inputs.
- Build outputs match release assets.
- Release assets match manifests.
- Installed files match release assets.
- Running processes map the installed qualified binaries.
- The EGL guardian reads the corresponding manifest.
- No stock Mesa installation silently replaces the custom GPU stack.

Repair valid symlink drift only after validating the pinned artifact.

Never link an unverified EGL library.

Do not edit hashes merely to legitimize incorrect binaries.

---

# 08 — EXCLUSIVE PHYSICAL PANEL OWNERSHIP

Permanently preserve the PERF18M ghost-frame correction.

The proven previous root cause was:

The surviving initramfs `nuxel-anim-player` was issuing FBIOPAN_DISPLAY approximately 24 times per second while native Phoc simultaneously submitted DECON WIN_CONFIG transactions.

Native DECON must:

- Acquire the exclusive display-owner lock.
- Request both boot-animation stop markers.
- Wait for actual painter termination.
- Confirm framebuffer quiescence.
- Open the framebuffer only after ownership is safe.
- Maintain exclusive ownership for the entire presentation lifecycle.

Verify:

```text
/var/lib/nuxel/anim-stop
/var/lib/nuxel/fb-hold-stop
/var/lib/nuxel/fb-owner.lock
```

Treat the lifetime-held flock as authoritative.

Do not trust stale PID metadata.

Do not unlink an active ownership-lock inode.

Do not indiscriminately kill processes.

Verify actual framebuffer ownership and ioctl activity.

During normal accelerated operation:

- Phoc is the sole physical panel presenter.
- No initramfs animation writer survives.
- No first-light hold painter survives.
- No legacy nuxel-wl-fb presentation occurs.
- No old presenter reclaims the panel.
- No restart storm occurs.

The existing legacy bridge clean-skip drop-in must be correctly installed.

Check recovery-to-native transitions as well.

The legacy fallback must release physical ownership correctly before native presentation resumes.

Do not hide competing writers with overlays.

---

# 09 — FINISH D1: REAL 60 HZ FRAME PACING

Restore the smooth experience first, then finish the actual presentation performance implementation.

The target panel configuration is 60 Hz.

The corresponding frame budget is approximately 16.67 milliseconds.

The previous synthetic measurement of approximately 18–20 FPS was obtained before full production qualification and must not be accepted as the final result.

Benchmark the corrected single-writer configuration.

Test sustained real desktop activity:

- Home animations.
- App drawer scrolling.
- Application transitions.
- Browser scrolling.
- Settings scrolling.
- Multiple application windows.
- GPU-rendered animations.
- Representative GTK and WebKit workloads.

Measure actual completed presentation cadence.

Collect:

- Sustained completed FPS.
- Frame-time p50, p95 and p99.
- Maximum frame gap.
- Producer-fence wait.
- GPU execution time.
- DECON submission time.
- Retire/release fence duration.
- Event-loop responsiveness.
- CPU/GPU utilization.
- Thermal behaviour.

Inspect and finish:

```text
tools/s10plus/a67/wlroots-kbase-linear-dmabuf.patch
```

The existing synchronous producer wait occurs inside:

```text
render/gles2/pass.c
render_pass_submit()
eglClientWaitSync()
```

Previous evidence associates this blocking path with frame-pacing limitations and rapid power-transition stalls.

If the problem remains in the current corrected configuration, implement the proper asynchronous producer-completion or explicit acquire-fence architecture supported by the actual kernel and driver.

Do not remove synchronization simply to make the benchmark faster.

Preserve:

- Producer completion.
- EGL context ownership.
- GPU allocation lifetime.
- DMA-BUF lifetime.
- Buffer locks.
- Front-buffer preservation.
- DECON consumer synchronization.
- Correct frame callbacks.
- Correct buffer release and reuse.
- Secure display transitions.

Never submit unfinished GPU buffers for display.

Never reuse buffers still consumed by the display controller.

Never introduce a production CPU pixel copy.

Never implement busy polling.

The final target is near-60 Hz sustained presentation on representative lightweight UI workloads, with consistently low frame-time variance.

Use engineering acceptance targets of:

- Sustained 55–60 FPS for the qualified lightweight animation workload.
- p95 frame time at or below approximately 25 ms.
- p99 frame time at or below approximately 34 ms.
- No unexplained presentation gaps above 100 ms during active workloads.
- Zero failed commits.
- Zero fence timeouts.
- No persistent event-loop stalls.

These are target gates, not previously achieved measurements.

Do not falsify counters, exclude inconvenient stalls or substitute submission FPS for completed presentation FPS.

---

# 10 — FINISH D2: POWER, WAKE AND LOCKSCREEN RELIABILITY

Complete the rapid power-transition implementation.

The owner must not lose acceleration after locking, unlocking, sleeping or waking the phone.

Execute at least 100 power transitions covering:

- Normal physical power-button usage.
- Idle screen-off.
- Screen-off during animations.
- Screen-off during a pending GPU submission.
- Screen-off during DECON retirement.
- Immediate screen wake.
- Rapid repeated off/on.
- Extended screen-off duration.
- Screen timeout.
- Brightness restoration.
- Wake into lockscreen.
- Pattern unlock.
- PIN fallback.
- Repeated locking and unlocking.

Fix every actual failure.

The following must never happen during qualification:

- GPU event-loop deadlock.
- Permanent black screen.
- Stuck display state.
- Brightness remaining near zero after wake.
- Ghost frames.
- Incorrect framebuffer ownership.
- Silent fallback to the legacy renderer.
- Unbounded descriptor growth.
- Stale unlocked desktop content on wake.
- Authentication bypass.

Retain secure black-before-authorized-wake handling.

Physically verify that no private desktop content appears before successful authentication.

Do not weaken the lockscreen to improve graphics performance.

---

# 11 — FINISH D3: REAL END-TO-END CLIENT DMA-BUF

Compositor-to-panel zero-copy alone is insufficient to declare the complete Level-4 implementation finished.

Complete the qualified client transport architecture:

```text
Application
  → Mali-G76 GPU rendering
  → exportable DMA-BUF allocation
  → Wayland DMA-BUF transport
  → Phoc/wlroots GLES2 import
  → GPU composition
  → persistent compositor DMA-BUF swapchain
  → Samsung DECON/DPP
  → physical AMOLED
```

Use the existing patches:

```text
tools/s10plus/a67/mesa-kbase-wayland-wsi.patch
tools/s10plus/a67/wlroots-kbase-linear-dmabuf.patch
tools/s10plus/a67/wlroots-kbase-fd-hoist.patch
tools/s10plus/a67/wlroots-kbase-egl-fd-hoist.patch
```

The running kernel exposes VGEM.

VGEM is NOT the Mali GPU.

Never impersonate a hardware GPU with the VGEM device.

Use the actual `/dev/mali0` kbase rendering path.

Resolve WebKit's actual GPU transport selection.

Correct outdated assumptions about the absence of `/dev/dri`.

Preserve the necessary kbase Wayland WSI integration.

Implement whatever properly supported allocation, export, import and synchronization corrections are necessary.

If additional GTK, WebKit or Mesa integration changes are needed, commit proper pinned source patches and native build recipes.

Do not leave developer-only experiments inside `/work`.

Correct the minimal Wayland EGL probe so it has a valid configured xdg_toplevel surface and performs normal presentation.

Qualify:

- GTK3 GLArea.
- GTK4 GSK GL.
- Native Wayland EGL.
- WebKitGTK accelerated compositing.
- WebGL.
- Nuxel Home.
- Nuxel app drawer.
- Settings.
- Native browser.
- Representative first-party applications.
- Supported Flatpak applications.
- Stremio 1080p playback.

Prove actual buffer transport using correlated allocation identities, protocol transactions, descriptor transfer, compositor imports and successful presentation.

Counting file descriptors alone is insufficient.

Distinguish GPU rendering, client DMA-BUF transport, compositor-to-panel zero-copy, direct scanout and hardware video decoding.

Do not falsely advertise unsupported hardware decoding.

Applications intentionally using software buffers may remain supported without being misrepresented as fully accelerated.

---

# 12 — PROMOTE THE CORRECT PRODUCTION GRAPHICS PROFILE

The repository still contains obsolete presentation policy:

```json
{
  "mode": "current-wl-fb",
  "target_fps": 20,
  "allow_dma_path": false,
  "zero_copy_scanout": false,
  "backend": "nuxel-wl-fb"
}
```

Reconcile the canonical profile, installed profile and actual runtime architecture.

After qualification, ensure the normal production configuration selects the appropriate accelerated profile automatically.

Complete promotion of:

```text
gpu-rendered-dmabuf-presented
fully-accelerated
```

Only mark these available when their respective measured capabilities have passed.

Ensure:

- Hardware acceleration is the normal production default.
- Native DECON is correctly represented.
- Compositor-to-panel zero-copy is separately represented.
- Client DMA-BUF transport is accurately represented.
- Native refresh configuration is accurately represented.
- Runtime status detects actual fallback.
- Settings and Performance Center report real capabilities.
- No stale static software-safe configuration overrides the qualified release.

Do not merely modify JSON booleans to pass tests.

Correct tests that intentionally encode the old architectural limitation only when the new architecture genuinely supersedes that limitation.

---

# 13 — OPTIMIZE WITHOUT DESTROYING POWER EFFICIENCY

Inspect the actual running graphics workload for unnecessary:

- Full-frame CPU copies.
- GPU readbacks.
- Duplicate frame submissions.
- Excessive redraws.
- Unbounded allocation.
- Repeated shader recompilation.
- Busy polling.
- Expensive production tracing.
- Redundant screenshot capture.
- Incorrect GPU DVFS behaviour.
- Avoidable event-loop stalls.

Implement actual source corrections.

Do not force maximum GPU and CPU frequencies permanently merely to achieve a smooth benchmark.

Preserve normal thermal throttling and safe hardware operating limits.

Use normal dynamic frequency management and efficient buffer reuse.

The phone should be ultrasmooth during interaction and power-efficient while idle.

---

# 14 — BUILD EVERYTHING NATIVELY ON THE PHONE

MANDATORY.

Use the actual aarch64 build toolchain installed on the physical Galaxy S10+.

Use the canonical pinned build infrastructure:

```text
tools/s10plus/a67/build-mesa-kbase-wayland.sh
tools/s10plus/a67/build-wlroots-kbase-linear.sh
tools/s10plus/a67/build-phoc-native.sh
tools/s10plus/a67/gpu-build-pins.env
tools/s10plus/a67/gen-gpu-manifest.py
tools/s10plus/a67/sync-gpu-release-assets.sh
tools/s10plus/a67/nuxel-gpu-image-verify.sh
```

Build the complete affected graphics stack from the final committed source revisions.

Build every additional affected native component.

Verify that pinned patches were actually applied.

Do not reuse stale unverified `/work` source trees.

Do not claim compilation when merely copying existing binaries.

Record:

- Source revision.
- Patch hashes.
- Build commands.
- Toolchain identity.
- Compilation result.
- Artifact hashes.
- ELF BuildIDs.
- Target architecture.

Regenerate:

```text
release/s10plus/gpu/gpu-manifest.json
release/s10plus/gpu/SHA256SUMS
```

Synchronize every canonical helper, policy and wrapper with the release assets.

Cross-compilation on the Mac must not substitute for the requested native phone builds of target graphics components.

---

# 15 — DEPLOY EVERY SINGLE PRODUCTION CHANGE LIVE

Use:

```text
scripts/nuxel-deploy-live.py
scripts/nuxel-live-install.py
scripts/rollback-restore-nuxel.sh
scripts/s10plus-debug-pack/nuxel-live-deploy.sh
```

Use their actual supported arguments.

For scoped deployments, the existing `--only-source` interface requires `--no-restart`; activate the qualified graphics transaction separately.

Do not restart an incomplete mixed-generation stack.

Stage, validate and deploy the complete coherent graphics generation.

Include:

- Native GPU binaries.
- Native Phoc.
- Native wlroots.
- Mesa/EGL/gallium.
- GPU wrapper.
- Graphics policy.
- Session launcher.
- GPU status helper.
- EGL guardian.
- Correct runtime manifest.
- SHA256SUMS.
- Correct staged boot bootstrap.
- Relevant systemd units.
- Relevant systemd drop-ins.
- Preload controller.
- Correct Home assets.
- Native presenter changes.
- Every newly introduced production dependency.

Verify the actual deployment mapping for every file.

Update package-live.py, verify-live.py, rootfs construction and the safe installation mapping wherever needed.

Preserve transactional backups.

Reload systemd appropriately.

Activate the coherent deployment.

Verify actual running binaries and environment.

Do not finish with a repository-only implementation.

The physical phone must be running every required change.

---

# 16 — THE NEW REBOOT PERSISTENCE ACCEPTANCE GATE

Three warm boots are no longer sufficient.

The previous mission passed three consecutive boots and the owner subsequently experienced another slowdown.

Implement and execute a stronger reboot qualification.

Require at least:

- 15 consecutive warm reboots.
- 3 fully powered-off cold boots.
- Reboots while locked.
- Reboots after heavy GPU activity.
- Reboots after extended idle.
- Reboots after sustained video playback.
- Reboots following ordinary session restarts.

Cold boots require actual physical shutdown and restart, not another systemctl reboot falsely labelled as cold.

Request only the necessary physical button interaction from the owner.

For EVERY boot:

1. Record the new boot ID.
2. Confirm correct kernel and version.
3. Confirm expected installed graphics hashes.
4. Confirm actual loaded BuildIDs.
5. Confirm Mali-G76 GLES2 rendering.
6. Confirm native DECON backend.
7. Confirm no unintended fallback latch.
8. Confirm sole framebuffer ownership.
9. Confirm boot-animation termination.
10. Confirm correct graphics profile.
11. Unlock normally.
12. Execute representative UI workloads.
13. Measure actual presentation cadence.
14. Confirm responsive input.
15. Confirm no unexpected failed systemd units.
16. Confirm networking and audio remain operational.

Sample the real desktop immediately after startup, after approximately one minute and again after the boot has fully settled.

Repeat after ordinary screen lock/wake.

Do not merely record that Phoc has started.

Do not manually restart Phoc between boot qualification and the performance test.

Do not manually delete marker files to make a boot pass.

If ANY boot fails any required acceptance gate:

- Preserve that boot's evidence.
- Identify the actual cause.
- Correct the source.
- Rebuild.
- Redeploy.
- Restart the consecutive qualification sequence.

A slow boot resets the acceptance sequence.

A boot requiring manual repair resets the acceptance sequence.

TWRP is a failed normal boot.

The final qualified source generation must pass the complete sequence without intervening source changes.

---

# 17 — ENDURANCE QUALIFICATION

Execute sustained real workloads for:

- 60 seconds.
- 10 minutes.
- 30 minutes.
- 60 minutes.

Measure:

- Completed presentation cadence.
- Frame-time distribution.
- GPU memory growth.
- Process memory growth.
- File-descriptor growth.
- Swapchain reuse.
- CPU/GPU utilization.
- Thermals.
- Fence failures.
- Commit failures.
- Responsiveness.
- Power transitions.

Ensure the desktop remains smooth after the endurance workload, not just during its first few seconds.

Verify that subsequent screen wake and reboot retain the same performance.

Disable expensive diagnostic instrumentation in the production configuration.

Do not leave continuous tracing or readback enabled.

---

# 18 — EXECUTE ALL RELEVANT REGRESSION TESTS

Run the complete appropriate Linux regression suites, including:

```text
tests/perf18d/
tests/pwnage31000/test_preload_cinema.py
tests/pwnage50000/test_graphics_profile.py
tests/pwnage52000/test_graphics_status.py
tests/pwnage53000/test_graphics_linear_dmabuf.py
tests/pwnage60000/test_graphics_profile_60000.py
tests/pwnage60000/test_gpu_manifest.py
tests/pwnage60000/test_egl_guard.py
tests/pwnage62000/test_preload_readiness.py
```

Compile and execute the native C tests for:

- DECON presentation.
- Fence handling.
- Presentation state.
- DMA-BUF lifetime.
- Low-numbered file descriptors.
- Boot ownership handoff.

Add functional regression coverage for:

- Newer timestamps on obsolete staged assets.
- Missing and invalid GPU manifests.
- Transient EGL readiness failure.
- Correct recovery behaviour.
- Stale runtime graphics status.
- Compositor restart.
- Cold-boot graphics selection.
- Mixed-generation deployment rejection.
- Native presentation after repeated lock/wake.
- No unexpected fallback across consecutive boots.

Run the full relevant preload cinema suite on Linux.

Do not dismiss genuine failures because a subset of tests passed.

Do not weaken tests just to obtain a green result.

---

# 19 — NON-REGRESSION CONTRACT

DO NOT BREAK ANY OTHER EXISTING NUXEL FUNCTIONALITY.

Preserve and verify:

- Mobile networking.
- Existing S5000AP modem initialization.
- Existing supported LTE/SMS/voice capabilities.
- Wi-Fi.
- Bluetooth.
- USB networking.
- SSH.
- USB serial.
- ABOX.
- Calliope firmware handling.
- Existing audio routes.
- Microphone.
- Telephony audio.
- PenGuru.
- NuXtore.
- Existing application framework.
- Existing Flatpak functionality.
- Touch and navigation.
- Lockscreen.
- Pattern unlock.
- PIN fallback.
- Existing supported unlock methods.
- Boot animation and branding.
- Systemd startup.
- Recovery mechanisms.

Preserve the approximately 28-second ButterSmooth boot baseline where possible.

Measure the final real boot duration.

Do not introduce Android userspace dependencies.

Do not claim unrelated unsupported hardware components have been completed.

---

# 20 — TWRP RECOVERY AGREEMENT

If the phone appears in TWRP after an attempted normal boot, treat that as a FAILED NUXEL BOOT.

The owner may have entered TWRP manually after observing a bootloop.

Retrieve the actual failure evidence.

Preserve:

- Existing TWRP.
- Known-good BOOT images.
- Accelerated userspace rollback.
- Existing root filesystem data.
- Existing DTB/DTBO where possible.

Restore the verified known-good state when necessary.

Correct the actual defect before attempting another deployment or flash.

Do not repeatedly flash an unchanged failing artifact.

Do not overwrite EFS, RADIO, TWRP or unrelated partitions.

Do not change DTB/DTBO without a demonstrated requirement.

Do not flash a kernel merely because a userspace graphics configuration is wrong.

Use userspace-only deployment whenever sufficient.

Legacy software rendering is an emergency recovery option, not successful mission completion.

---

# 21 — PHYSICAL OWNER ACCEPTANCE

The owner already knows how the ultrasmooth version felt.

Use that experience as an additional acceptance criterion.

After objective measurements pass, obtain physical confirmation of:

- Ultrasmooth app drawer.
- Ultrasmooth scrolling.
- Ultrasmooth transitions.
- Responsive touch.
- Correct colors.
- Correct brightness.
- No flicker.
- No tearing.
- No ghost frames.
- No surviving boot-animation overlay.
- Reliable lockscreen.
- Pattern unlock.
- PIN fallback.
- Reliable power-button operation.
- Identical smoothness after warm and cold boots.
- Identical smoothness after prolonged operation.

Do not ask for vague confirmation of whether something looks better.

Request specific physical interaction when required and continue implementation afterward.

A smoothness failure reported by the owner overrides an otherwise optimistic automated status report and must be investigated.

---

# 22 — FINISH THE RELEASE WORKFLOW

Read:

```text
./wf.md
.github/workflows/release.yml
images/s10plus/build-phone-rootfs-fedora.sh
images/s10plus/build-phone-rootfs-inside-fedora.sh
tests/ci/test_rootfs_pip_network.py
```

The prepared PR already provisions pytest before its first use in the prepare job.

Qualify that correction.

Finish the remaining Fedora chroot DNS and Python dependency installation defects.

The previous log included:

```text
Temporary failure in name resolution
ERROR: Could not find a version that satisfies the requirement onnxruntime==1.32.0
```

Do not confuse DNS failure with confirmed package unavailability.

Determine the actual Fedora ARM64 Python ABI.

Verify compatible dependency wheels.

Implement a reproducible verified wheelhouse and offline target installation where appropriate.

Preserve all required PenGuru dependencies.

Do not silently downgrade dependencies.

Do not disable TLS verification.

Do not expose package-index credentials.

Do not remove release verification gates.

Also resolve the previously reported invalid temporary submodule reference:

```text
.tmp-emu/wenv
```

Remove it only if verified to be an unintended tracked gitlink.

Preserve legitimate submodules.

Ensure the complete release workflow passes, not just its prepare step.

---

# 23 — VERSION BUMP TO v0.9.40-beta

Only after functional qualification, perform the complete version-lockstep update.

Required canonical version:

```text
v0.9.40-beta
```

Update every active version-bearing production surface.

Include:

- VERSION.
- README.
- CHANGELOG.
- PWA manifests.
- Bridge versions.
- Systemd version environment.
- Service-worker cache versions.
- Native application version declarations.
- Settings/About.
- Browser user agent.
- AppStream metadata.
- OTA defaults.
- Rootfs-installed VERSION.
- Release notes.

Use:

```text
tests/pwnage90000/test_release_assets.py
```

Run the complete version-lockstep gate.

Do not alter historical version references unnecessarily.

Do not change separately versioned Nuxel Amp.

Deploy the complete version-bumped generation to the phone.

Verify:

```bash
cat /usr/share/nuxel/VERSION
```

Expected:

```text
v0.9.40-beta
```

Repeat the final reboot and performance qualification against the actual release candidate.

---

# 24 — CAPTURE THE REAL QUALIFIED RELEASE ARTIFACTS

Use:

```text
tools/release/capture-installed-image.sh
tools/release/update-installed-manifest.py
tools/release/verify-installed-image.py
tools/s10plus/a43/package-live.py
tools/s10plus/a43/verify-live.py
```

Refresh:

```text
release/s10plus/nuxel-installed-s10plus-boot.img.gz
release/s10plus/nuxel-installed-s10plus-userspace-files.txt.gz
release/s10plus/INSTALLED-IMAGES.json
```

Capture actual accepted device artifacts.

Do not relabel an obsolete installed image.

Verify the actual:

- Device identity.
- Kernel identity.
- BOOT partition contents.
- Boot image structure.
- Installed version.
- Userspace inventory.
- Graphics artifact hashes.
- Source provenance.

Do not include personal data, private keys or credentials.

Ensure fresh rootfs construction produces the same qualified accelerated architecture.

The downloadable release must not install a different or slower graphics implementation.

---

# 25 — UPDATE ALL DOCUMENTATION

Update:

```text
README.md
CHANGELOG.md
zc-report.md
docs/architecture.md
docs/build-guide.md
docs/driver-status.md
docs/roadmap.md
docs/milestones.md
docs/interface-state.md
docs/verification-report.md
docs/service-graph.md
docs/s10plus-bringup.md
docs/s10plus-daily-driver-checkpoint.md
docs/perf18d/
docs/performance/
```

Document the actual corrected production architecture.

Include:

- Why smoothness previously disappeared.
- Proven cause of each reboot-dependent regression.
- Permanent boot bootstrap correction.
- Deterministic accelerated startup.
- Actual producer synchronization.
- Native DECON ownership.
- Client DMA-BUF support.
- Power-transition reliability.
- Native compilation procedure.
- Live deployment procedure.
- Release provenance.
- Recovery procedure.
- Actual measured performance.

Do not document aspirations as delivered capabilities.

Keep previous failed implementation evidence intact.

---

# 26 — FINAL REPORT

Complete `./zc-report.md`.

Record:

- Initial failing device state.
- Actual root causes of the recurring slowdown.
- Source corrections.
- Native build receipts.
- Deployed hashes and BuildIDs.
- Correct runtime graphics profile.
- Completed presentation FPS.
- Frame-time distributions.
- GPU/CPU/RAM measurements.
- Endurance results.
- All successful reboot IDs.
- Any failed reboot IDs and their corrections.
- Cold-boot confirmations.
- Physical owner acceptance.
- Lock/wake regression results.
- Networking/audio/modem regression results.
- Final release workflow result.
- Release artifact provenance.

Use PASS, FAIL or BLOCKED accurately.

Do not mark FULL_SUCCESS until every mandatory graphics acceptance gate passes.

A successful GPU probe is not FULL_SUCCESS.

A successful live deployment is not FULL_SUCCESS.

A single successful reboot is not FULL_SUCCESS.

A smooth desktop that becomes slow after another reboot is not FULL_SUCCESS.

---

# 27 — GIT, PR, MERGE AND RELEASE

Complete all implementation work on:

```text
cs/perf18o-persistent-zerocopy
```

Review the actual staging set.

Run:

```bash
git diff --check
git status --short
```

Stage and commit all intended source changes, tests, production artifacts and documentation.

Do not commit credentials, private keys, local mission prompts or unintended build caches.

Push the completed branch:

```bash
git push origin cs/perf18o-persistent-zerocopy
```

Update PR #101 with the actual implementation and qualification evidence.

Once fully qualified, integrate PR #101 into:

```text
cs/perf18d-zerocopy-break-the-wall
```

Safely reconcile the parent branch with current main.

Do not force-push.

Resolve all conflicts surgically.

Verify that integration did not change the qualified production result.

Run the complete nonpublishing feature-branch release workflow.

After checking the actual workflow interface, use the equivalent of:

```bash
gh workflow run release.yml \
  --ref cs/perf18d-zerocopy-break-the-wall \
  -f devices=s10plus \
  -f publish=false
```

Resolve all CI failures.

Update PR #100.

Only after all mandatory acceptance gates and required CI checks pass, merge the qualified parent feature branch into main through the normal protected-branch process.

Do not bypass required review or branch protection.

The main release workflow must create the annotated version tag and publish the official release after successful verification.

Do not prematurely create the tag on the feature branch.

Do not force-move existing published tags.

Monitor the actual workflow through completion.

If it fails, correct the source and trigger the appropriate corrected workflow.

Verify:

```bash
gh release view v0.9.40-beta \
  --json tagName,name,isDraft,isPrerelease,url,assets,publishedAt
```

The final expected release URL is:

https://github.com/illdynamics/nuxel/releases/tag/v0.9.40-beta

Only report publication when GitHub confirms it.

---

# 28 — FINAL ACCEPTANCE CONTRACT

The mission is complete ONLY when:

- Mali-G76 hardware acceleration is operational.
- Native GLES2 composition is operational.
- Native DECON is the normal presentation backend.
- Compositor-to-panel zero-copy is permanently operational.
- Qualified accelerated client DMA-BUF transport is operational.
- Frame pacing is smooth and measured.
- Producer and consumer synchronization are correct.
- Ghost frames are permanently eliminated.
- Boot-time software downgrades are eliminated.
- No stale graphics configuration overrides production policy.
- The actual desktop is ultrasmooth.
- The app drawer is ultrasmooth.
- Browser scrolling is smooth.
- Locking and unlocking preserve acceleration.
- All 100 power transitions pass.
- All 15 consecutive warm boots pass.
- All 3 cold boots pass.
- Endurance qualification passes.
- No normal boot requires manual repair.
- No existing supported subsystem regresses.
- All affected graphics components are built natively on-device.
- Every production change is deployed live.
- The phone runs v0.9.40-beta.
- Documentation is complete.
- Release artifacts are verified.
- PR #101 is integrated.
- PR #100 is qualified and merged.
- The official main release workflow succeeds.
- The annotated v0.9.40-beta tag exists.
- The GitHub release is successfully published.

If any mandatory gate fails, return to implementation and repair it.

If a genuine blocker makes further execution impossible, preserve recovery, state the exact blocker and do not publish an unqualified release.

---

# FINAL EXECUTION ORDER

CONNECT
→ RESTORE ULTRASMOOTH GRAPHICS
→ FIX PERSISTENCE
→ FINISH D1
→ FINISH D2
→ FINISH D3
→ BUILD NATIVELY
→ DEPLOY LIVE
→ TEST
→ FIX
→ REBOOT
→ VERIFY
→ ENDURANCE
→ VERSION BUMP
→ QUALIFY FINAL GENERATION
→ DOCUMENT
→ COMMIT
→ PUSH
→ CI
→ MERGE
→ TAG
→ RELEASE

We already broke the wall.

Now make sure that wall can never come back during normal operation.

NUXEL LEVEL 4.

ZEROCOPY ULTRASMOOTH FOREVER.

EXECUTE NOW.
