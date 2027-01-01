# PERF18P — KILL THE FRAME STUTTER
## OPERATION: NUXEL ZEROCOPY — PERMANENT ULTRASMOOTHNESS
### FINAL PRODUCTION IMPLEMENTATION — v0.9.40-beta

Repository: https://github.com/illdynamics/nuxel

Working branch: `cs/perf18o-persistent-zerocopy`

Prepared HEAD: `ed8df0bea3f00c5f90615ef022fefcc3403cf3f4`

Working PR: https://github.com/illdynamics/nuxel/pull/101

Parent integration PR: https://github.com/illdynamics/nuxel/pull/100

Device: Samsung Galaxy S10+ SM-G975F, beyond2lte, Exynos9820, Mali-G76.

Target OS: `v0.9.40-beta`

Final report: `./zc-report.md`

Release workflow failure evidence: `./wf.md`

---

# 00 — MISSION ORDER

THIS IS THE FINAL IMPLEMENTATION MISSION.

The owner has physically experienced the Nuxel desktop running ultrasmoothly. However, the smoothness lasts only temporarily. After several seconds of app-drawer scrolling, subsequent interactions, reopening the drawer or locking and unlocking the phone, rendering becomes noticeably sluggish and choppy again.

The attached owner recording documents this regression within the same running session.

The previous agent corrected graphics status reporting, promoted the native presentation profile and verified that the GPU was operational.

THAT WAS NOT THE PERFORMANCE FIX.

The underlying sustained frame-pacing implementation was never finished.

The previous execution report explicitly states:

- D1 sustained frame pacing was not re-benchmarked.
- Asynchronous producer synchronization was not implemented.
- D2 rapid power-transition qualification was not completed.
- D3 actual WebKit client DMA-BUF transport remains partially qualified.
- Physical owner acceptance remains outstanding.

You must now finish the implementation itself.

NOT another audit.

NOT another research mission.

NOT another feasibility study.

NOT another report describing possible solutions.

NOT another status-label correction presented as a performance improvement.

NOT another temporary workaround.

Use targeted diagnostics only to identify actual runtime defects and immediately implement their corrections.

For every defect:

REPRODUCE → FIX → NATIVE BUILD → LIVE DEPLOY → TEST → VERIFY.

Continue until the physical device consistently delivers the intended experience and all mandatory acceptance gates pass, or a genuine unavoidable technical or authorization blocker prevents further execution.

---

# 01 — INTEGRATE THE LATEST OFFLINE IMPLEMENTATION

Fetch the working branch and verify the current HEAD.

The following commits have already been prepared:

`a5c41516cd60643a843528c2f758a03a77c90496`

`263682c62531ca3770e4eb4f3340eac3477b2e9a`

`ed8df0bea3f00c5f90615ef022fefcc3403cf3f4`

They implement:

- Removal of the permanently cancelable document-level touchmove handler.
- A bounded 250 ms drawer-opening gesture guard.
- Passive ordinary drawer scrolling.
- Immediate release of the opening guard for a fresh touch sequence.
- Incremental idle-only icon prewarming.
- Removal of forced synchronous hidden-drawer layout.
- Removal of bulk image decoding during active interaction.
- Stable drawer rendering signatures.
- Correct inclusion of effective icon metadata.
- No change notification for unchanged registry responses.
- One active registry refresh at a time.
- Removal of duplicate registry notifications.
- Immediate programmatic scroll resets.
- Correct service-worker cache migration.
- Offline hash-locked ARM64 Python dependency installation.
- Removal of invalid local checkout gitlinks.
- Updated regression tests.

These corrections are committed but have not yet been deployed to the physical phone.

Deploy them as part of the coherent final implementation.

Do not overwrite these corrections with older working-directory copies.

---

# 02 — IMMEDIATELY CONNECT TO THE PHYSICAL PHONE

Use the existing authenticated SSH infrastructure, preferably USB networking.

Use the actual native build chain available on the Galaxy S10+.

Use the existing deployment infrastructure in `./scripts`.

Verify physical device identity.

Preserve a recoverable snapshot of:

- Currently installed GPU binaries.
- Current userspace.
- BOOT image.
- Graphics configuration.
- Systemd configuration.
- GPU manifest.
- Known-good accelerated rollback.

Do not reboot away the current failing state before capturing the relevant live evidence.

Do not disable SSH host-key verification.

Do not overwrite owner data or unrelated partitions.

---

# 03 — REPRODUCE THE EXACT OWNER-REPORTED FAILURE

This is now the primary performance acceptance workload.

Perform:

1. Boot normally.
2. Unlock normally.
3. Open Applications.
4. Scroll rapidly up and down for 60 seconds.
5. Close Applications.
6. Reopen Applications.
7. Repeat scrolling.
8. Return Home.
9. Lock the phone.
10. Power the screen off.
11. Wake and unlock.
12. Reopen Applications.
13. Repeat scrolling.
14. Continue repeating these actions.

The owner reports that the first few seconds can be ultrasmooth before the slowdown appears.

Do not benchmark only those first few seconds.

Measure separately:

- First 5 seconds.
- Seconds 5–15.
- Seconds 15–30.
- Seconds 30–60.
- Subsequent drawer openings.
- After prolonged idle.
- After screen wake.
- After sustained GPU activity.

Reproduce the brief missing/blank drawer content visible in the initial scrolling sequence of the owner recording where possible.

Distinguish actual missing content or stale frames from camera capture artifacts.

The final implementation must not produce:

- Choppy scrolling.
- Missing drawer contents.
- Blank intermediate frames.
- Duplicated or overlapping icons.
- Stale regions.
- Delayed touch response.
- Periodic animation freezes.
- First-open smoothness followed by subsequent degradation.

Do not consider the issue resolved until repeated physical interactions remain consistently smooth.

---

# 04 — IDENTIFY THE FAILING PIPELINE STAGE AND FIX IT

The normal graphics pipeline is:

Touch input
→ WebKit/GTK application processing
→ GPU rendering
→ Client buffer presentation
→ Phoc/wlroots GLES2 composition
→ GPU producer completion
→ Persistent DMA-BUF output swapchain
→ DECON/DPP submission
→ Physical AMOLED scanout.

Establish precisely where the delay develops.

Correlate the following on a common monotonic clock:

- Input event delivery.
- JavaScript main-thread execution.
- requestAnimationFrame cadence.
- WebKit rendering and compositing.
- Wayland surface commits.
- Wayland frame callbacks.
- GPU job submission.
- GPU producer-fence readiness.
- Native DECON submission.
- Retire/release fence completion.
- Actual presentation events.
- Panel TE timing where supported.

Also correlate:

- CPU frequency and utilization.
- GPU frequency and utilization.
- GPU runtime power state.
- Thermal throttling.
- Memory allocation growth.
- DMA-BUF reuse.
- File-descriptor growth.
- JavaScript garbage collection.
- Registry refresh activity.
- Background services and periodic work.

Use bounded temporary instrumentation.

Do not introduce continuous high-cost tracing into the production configuration.

The primary requirement is implementation and correction, not generating a large diagnostic report.

---

# 05 — FINISH D1: REAL ASYNCHRONOUS GPU PRODUCER SYNCHRONIZATION

This is the most important unfinished native graphics task.

Inspect:

`tools/s10plus/a67/wlroots-kbase-linear-dmabuf.patch`

The current production patch still performs:

```c
EGLint status = eglClientWaitSync(
    renderer->egl->display,
    sync,
    EGL_SYNC_FLUSH_COMMANDS_BIT,
    200000000
);
```

This occurs in:

`render/gles2/pass.c`

`render_pass_submit()`

The synchronous wait can block the compositor event loop for up to 200 ms.

Previous live evidence associated this path with:

- Approximately 18–20 FPS synthetic rendering.
- Approximately 50 ms producer waits.
- Rapid power-transition stalls.
- Delayed event-loop progress.

The previous agent never implemented the actual asynchronous correction.

Reproduce and measure this against the current single-writer configuration.

If the producer wait remains a material bottleneck, implement the proper native producer-completion architecture.

Use a supported explicit acquire-fence mechanism or asynchronous completion mechanism compatible with the real kbase driver, Mesa implementation and DECON kernel UAPI.

Use correct event-loop integration.

Keep EGL context ownership correct.

If a synchronization worker is necessary, implement its lifetime, cancellation, ownership and event-loop notification properly.

Do not blindly transfer EGL context operations to another thread.

Do not use a worker that merely creates an unbounded queue of blocked jobs.

Do not remove the wait without replacing its correctness guarantees.

The final implementation must preserve:

- GPU producer completion.
- Correct GPU memory visibility.
- Correct DMA-BUF ownership.
- Valid descriptor lifetime.
- Buffer locks until completion.
- Front-buffer preservation.
- DECON consumer synchronization.
- Accurate frame callback ordering.
- Correct presentation timestamps.
- Correct buffer retirement and reuse.
- Secure lockscreen generations.
- Power-transition cancellation.
- Bounded failure recovery.

Never display an unfinished buffer.

Never reuse a buffer that is still in use by the GPU or display controller.

Never substitute glFinish, busy polling or a CPU framebuffer copy as the production solution.

Preserve the necessary WSI synchronization contract for client-produced buffers.

Correctness AND speed are mandatory.

---

# 06 — FINISH NATIVE DECON FRAME PACING

Inspect and complete:

`tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c`

`tools/s10plus/a69-nuxel-zc-present/present-fence.h`

`tools/s10plus/a69-nuxel-zc-present/present-state.h`

`tools/s10plus/a69-nuxel-zc-present/phoc-integration/`

The current native backend schedules subsequent frames around completion of DECON retire/release fences.

Ensure the resulting scheduling does not unnecessarily serialize GPU rendering and panel presentation.

Establish the actual semantics of each vendor fence.

Do not assume retire fences and release fences have identical lifetime semantics.

Do not unlock buffers prematurely.

Correctly pipeline rendering and presentation wherever supported.

The intended architecture should allow producer work and display consumption to overlap safely rather than unnecessarily waiting for both stages to finish before beginning every next frame.

Use the appropriate bounded persistent swapchain depth for the actual pipeline.

Avoid allocating new buffers per frame.

Avoid unbounded queues.

Avoid excessive buffering that increases input latency.

Maintain correct damage tracking and buffer-age semantics.

Verify full-scene and partial-damage correctness.

Ensure alternating numbered frames, asymmetrical test patterns, RGB colors and transparent surfaces are presented correctly.

Do not allow a partial redraw to expose stale or uninitialized regions.

Preserve real idle behaviour. Do not constantly redraw a stationary desktop merely to increase the FPS counter.

---

# 07 — MEASURE ACTUAL FRAME PACING, NOT JUST COUNTERS

The following are insufficient:

- `backend=native-decon`
- `GL_RENDERER=Mali-G76`
- `zero_cpu_copy=true`
- `target_fps=60`
- `submitted == completed`
- `failed_commits=0`

These establish aspects of functionality, not sustained smoothness.

A compositor can complete every frame successfully while delivering only 15 or 20 FPS.

Implement a lightweight rolling presentation measurement mechanism.

Record actual completed presentations during active workloads.

Capture:

- Rolling 1-second FPS.
- Rolling 5-second FPS.
- Rolling 10-second FPS.
- Sustained 60-second FPS.
- Frame-time p50.
- Frame-time p95.
- Frame-time p99.
- Maximum unexplained frame gap.
- Missed presentation opportunities.
- Producer-fence duration.
- Consumer-fence duration.
- Event-loop delay.

Distinguish idle from active rendering.

Do not count idle periods as failures or generate fake frames to avoid them.

Do not equate compositor submission FPS with actual presentation FPS.

Target the native panel's configured 60 Hz refresh rate.

Engineering acceptance targets for a representative continuously animated lightweight UI workload:

- Sustained 55–60 completed FPS.
- Frame-time p95 at or below approximately 25 ms.
- Frame-time p99 at or below approximately 34 ms.
- No unexplained gaps exceeding 100 ms during active animation.
- No failed display commits.
- No producer or consumer fence timeouts.
- No recurring slowdown after the initial seconds.
- No sustained deterioration after reopening the drawer.

These targets are acceptance criteria, not already achieved results.

Measure real application workloads independently.

If hardware limitations prevent a particular target, state the actual measured limitation and do not claim that target passed.

---

# 08 — FINISH THE APPLICATIONS DRAWER IMPLEMENTATION

The native graphics pipeline and the application rendering pipeline must both be efficient.

Inspect and complete:

`pwa/nuxel-home/js/launcher.js`

`pwa/nuxel-home/js/apps.js`

`pwa/nuxel-home/js/app.js`

`pwa/nuxel-home/js/scroll-indicators.js`

`pwa/nuxel-home/js/widgets.js`

`pwa/nuxel-home/js/gestures.js`

`pwa/nuxel-home/css/launcher.css`

The offline corrections already remove several unnecessary costs.

Qualify them on WebKitGTK.

Finish any remaining defects causing:

- Main-thread-blocking touch handlers.
- Forced layout during scrolling.
- Repeated full-document DOM sweeps.
- Repeated image decoding.
- Registry-driven redraws.
- Hidden widget rebuilding.
- Duplicate event handlers.
- Overlapping asynchronous requests.
- Periodic background polling.
- Expensive style recalculation.
- Unnecessary image texture uploads.
- Service-worker cache inconsistencies.
- Unnecessary compositing layers.

Specifically inspect `_settleIcons()` and its immediate, animation-frame, 250 ms and 1200 ms sweeps.

If these callbacks contribute to jank, replace redundant whole-document work with scoped, coalesced or event-driven icon lifecycle handling.

Preserve the previous double-icon correction.

Keep one stable drawer DOM.

Reconcile changed app entries without destroying all existing decoded icon nodes unnecessarily.

Ensure ordinary scrolling stays in the native scrolling path.

Preserve:

- Native kinetic scrolling.
- App opening.
- Long-press context menus.
- Dragging apps onto Home.
- Home editing.
- Navigation.
- Swipe gestures.
- Edge panels.
- Quick Settings.
- Touch cancellation.
- Tap-versus-scroll discrimination.
- Icon appearance.
- User-selected motion settings.

Do not disable the animations or remove visual functionality simply to make the phone appear faster.

Do not hide rendering defects with overlays.

Do not remove legitimate applications or icons.

---

# 09 — ENSURE THE NEW JAVASCRIPT ACTUALLY RUNS

The launcher uses a cache-first service-worker architecture.

The new cache namespace is:

`v0940-perf18o-pacing1`

Verify that:

- The new service worker is installed.
- The intended cache namespace is active.
- The running launcher uses the current JavaScript bundle.
- The manifest cache version matches the service-worker version.
- Previous cached scripts do not override the new implementation.
- Boot-stage restoration cannot reinstall old launcher files.
- Unlocking and reopening Home do not load a stale bundle.

Use the existing cache migration mechanism.

Do not erase the owner's app layout, application settings, authentication configuration or user data.

Advance the cache namespace again if any additional launcher asset changes require it.

---

# 10 — FINISH D3: REAL CLIENT-TO-COMPOSITOR DMA-BUF

Compositor-to-panel zero-copy is already proven.

The remaining architecture is:

GPU-rendered GTK/WebKit/native application
→ Exportable DMA-BUF
→ Wayland DMA-BUF transport
→ Compositor import
→ GPU composition
→ Persistent DMA-BUF swapchain
→ Native DECON.

Do not misrepresent hardware WebGL as proof of hardware buffer transport.

Do not misrepresent a Mali device descriptor as proof of zero-copy presentation.

The latest Stremio changes establish evidence of hardware kbase rendering but do not yet qualify every application or its video presentation transport.

Inspect:

`tools/s10plus/a67/mesa-kbase-wayland-wsi.patch`

`tools/s10plus/a67/wlroots-kbase-linear-dmabuf.patch`

`tools/s10plus/a67/wlroots-kbase-fd-hoist.patch`

`tools/s10plus/a67/wlroots-kbase-egl-fd-hoist.patch`

Complete the actual client transport implementation.

Use the real Mali-G76 through `/dev/mali0`.

VGEM is not a hardware rendering device.

Do not impersonate a DRM hardware GPU using VGEM.

Correct the actual WebKit transport negotiation using a properly supported kbase/surfaceless export path.

Patch and build GTK, Mesa, WebKit or other necessary components if required.

Make every additional component reproducible from committed pinned sources.

Correct the Wayland EGL probe so it creates a valid configured xdg_toplevel surface and performs ordinary presentation.

Qualify:

- Nuxel Home.
- Applications drawer.
- Settings.
- GTK3 GLArea.
- GTK4 GSK GL.
- Native Wayland EGL clients.
- WebKitGTK accelerated compositing.
- WebGL.
- Native browser scrolling.
- Supported Flatpak applications.
- Stremio.

Prove actual cross-process DMA-BUF transport through correlated allocation, export, descriptor transfer, compositor import, buffer release and completed presentation.

Hardware video decoding is a separate capability.

Test Stremio with the owner's representative 1080p playback workload.

Do not claim hardware video decoding unless it is independently established.

---

# 11 — FIX ALL THERMAL, DVFS AND IDLE-RESUME PERFORMANCE REGRESSIONS

The first-seconds-fast-then-slow symptom requires checking runtime performance transitions.

Correlate the onset of the slowdown with:

- Mali GPU clock changes.
- GPU runtime suspend/resume.
- CPU frequency transitions.
- GPU power-domain transitions.
- Thermal policy.
- Scheduler behaviour.
- GPU memory pressure.
- Buffer allocation and import latency.
- Shader-cache misses.
- Periodic services.
- WebKit garbage collection.

Correct actual defects where demonstrated.

Do not pin every CPU/GPU frequency permanently to maximum.

Do not disable thermal protection.

Do not introduce unsafe voltage or frequency changes.

The production phone must remain smooth under normal dynamic power management.

Idle must remain power-efficient.

The device must recover full interaction performance promptly when the owner resumes activity.

---

# 12 — FINISH D2: SECURE POWER TRANSITIONS

Perform and qualify at least 100 power transitions covering:

- Idle screen-off.
- Screen-off during active animation.
- Screen-off during a pending GPU submission.
- Screen-off during pending DECON retirement.
- Rapid off/on.
- Extended screen-off.
- Normal screen timeout.
- Brightness restoration.
- Wake into lockscreen.
- Pattern unlock.
- PIN fallback.
- Repeated application scrolling after wake.

Fix every actual failure.

Retain secure black-before-authorized-wake behaviour.

No previous unlocked desktop contents may appear before successful authentication.

No permanent black screen.

No brightness stuck near zero.

No stale generation.

No event-loop deadlock.

No unexpected graphics fallback.

No descriptor leaks.

No slowdown after wake.

Do not weaken the authentication system or lockscreen lifecycle.

---

# 13 — PERMANENT BOOT AND SESSION PERSISTENCE

Preserve the already corrected boot bootstrap.

The actual staged script is:

`/usr/lib/nuxel/stage36000/apply-pwnage36000.sh`

Its canonical source is:

`services/nuxel-s10/bin/nuxel-apply-pwnage36000.sh`

Boot-time restoration must never overwrite a qualified installed graphics generation based on timestamps.

Preserve:

- Native GPU-first startup.
- Correct EGL vendor configuration.
- Correct graphics manifest.
- Correct GPU library hashes.
- Correct loaded ELF BuildIDs.
- Native DECON.
- Exclusive framebuffer ownership.
- Boot-animation termination.
- Correct systemd ordering.
- Deliberate safe recovery.

Ensure transient initialization races do not unnecessarily downgrade a healthy boot.

Preserve bounded legitimate recovery.

Do not remove recovery protections to obtain a false PASS.

No manual marker deletion, shell commands or compositor restart may be required after normal boot.

---

# 14 — KEEP THE GHOST FRAME DEAD

The original ghost-frame cause was a surviving initramfs animation writer issuing FBIOPAN_DISPLAY while native DECON was submitting WIN_CONFIG.

Preserve the completed correction.

Verify:

- Both stop-marker protocols.
- Actual early painter termination.
- First-light painter termination.
- Exclusive framebuffer ownership.
- Lifetime-held display-owner flock.
- No competing legacy presentation.
- No fallback restart storms.
- Correct handoff on every boot.

Do not reintroduce a competing framebuffer owner.

Do not trust stale PID metadata.

Do not unlink an active ownership-lock inode.

Preserve the original Nuxel startup animation and branding.

---

# 15 — BUILD ALL AFFECTED TARGET COMPONENTS NATIVELY ON THE DEVICE

MANDATORY.

Use the physical Galaxy S10+'s native aarch64 build chain.

Use:

```text
tools/s10plus/a67/build-mesa-kbase-wayland.sh
tools/s10plus/a67/build-wlroots-kbase-linear.sh
tools/s10plus/a67/build-phoc-native.sh
tools/s10plus/a67/gpu-build-pins.env
tools/s10plus/a67/gen-gpu-manifest.py
tools/s10plus/a67/sync-gpu-release-assets.sh
tools/s10plus/a67/nuxel-gpu-image-verify.sh
```

Build the affected graphics components from the actual final sources.

Verify all required patches apply.

Rebuild the native graphics stack coherently.

Build any newly affected GTK/WebKit/native dependencies on-device where required.

Do not substitute copying previous binaries for compilation.

Do not reuse unverified stale `/work` source trees.

Do not leave essential code changes outside the repository.

Record actual:

- Source revisions.
- Applied patch hashes.
- Build commands.
- Toolchain identity.
- Artifact hashes.
- BuildIDs.

Regenerate:

`release/s10plus/gpu/gpu-manifest.json`

`release/s10plus/gpu/SHA256SUMS`

Ensure all canonical helper and policy copies are synchronized.

---

# 16 — DEPLOY EVERY SINGLE CHANGE TO THE LIVE PHONE

Use the existing infrastructure:

```text
scripts/nuxel-deploy-live.py
scripts/nuxel-live-install.py
scripts/rollback-restore-nuxel.sh
scripts/s10plus-debug-pack/nuxel-live-deploy.sh
```

Use the actual supported arguments.

Deploy all changed:

- Native GPU components.
- Graphics configuration.
- Graphics wrappers.
- Systemd units.
- Boot bootstrap.
- EGL guardian.
- Native presenter code.
- Launcher JavaScript.
- CSS.
- Service worker.
- Manifest.
- Registry handling.
- Any additional production dependency.

Verify package-live.py and verify-live.py carry every necessary file.

Verify exact live deployment mappings.

Keep fresh image construction aligned with the live implementation.

Deploy the complete coherent generation, never a partial mixed-generation graphics stack.

Verify actual installed hashes and actual loaded process mappings.

The phone must be running the final implementation, not merely have source changes present in a checkout.

---

# 17 — COMPLETE ALL OUTSTANDING REGRESSION TESTS

Execute the full appropriate Linux suites.

Include:

```text
tests/perf18d/
tests/perf08/test_touch_hotpath.js
tests/perf09/test_js_gtk_hotpath.js
tests/perf10/test_redundant_polling.js
tests/pwnage31000/test_preload_cinema.py
tests/pwnage50000/test_drawer_gesture_guard.py
tests/pwnage50000/test_graphics_profile.py
tests/pwnage52000/test_graphics_status.py
tests/pwnage53000/test_graphics_linear_dmabuf.py
tests/pwnage60000/test_graphics_profile_60000.py
tests/pwnage60000/test_gpu_manifest.py
tests/pwnage60000/test_egl_guard.py
tests/pwnage62000/test_preload_readiness.py
tests/pwnage62000/test_drawer_gesture.js
tests/pwnage90000/test_release_assets.py
tests/ci/test_rootfs_pip_network.py
```

Execute the new JavaScript tests using the proper Node runtime:

```bash
node tests/perf18d/test_drawer_scroll_guard.js
node tests/perf18d/test_registry_noop.js
```

Compile and execute all relevant native C tests.

Add functional tests for any newly implemented producer synchronization and presentation scheduling.

Cover failure paths, cancellation, ownership, stale generations, partial damage and power transitions.

Do not weaken tests just to obtain a green result.

Correct outdated expectations only when the production architecture has genuinely changed.

---

# 18 — THE FINAL SMOOTHNESS ACCEPTANCE MATRIX

The previous short tests were insufficient.

Execute the complete final-generation matrix:

## Drawer endurance

- 100 consecutive drawer openings and closings.
- 100 repeated scrolling sequences.
- Continuous drawer scrolling for 60 seconds.
- Sustained UI interaction for 10 minutes.
- Sustained mixed workloads for 30 minutes.
- Sustained mixed workloads for 60 minutes.

## Reboot persistence

- 15 consecutive warm reboots.
- 3 fully powered-off cold boots.
- Reboot after extended idle.
- Reboot after sustained GPU workloads.
- Reboot while locked.
- Reboot after video playback.

## Power persistence

- 100 power transitions.
- Immediate wake interaction.
- Extended screen-off recovery.
- Repeated pattern unlock.
- PIN fallback.

For every test, verify actual smoothness rather than only graphics status.

Repeat the initial-versus-late frame-pacing measurement.

The final implementation must not become slower after several seconds, several reopenings, several power cycles or several reboots.

If a mandatory test fails:

1. Preserve the evidence.
2. Correct the actual defect.
3. Rebuild natively.
4. Redeploy.
5. Restart the affected consecutive qualification sequence.

A manually repaired boot does not count.

A temporarily smooth session does not count.

An active GPU with a sluggish desktop does not count.

---

# 19 — NON-REGRESSION CONTRACT

Preserve all existing supported functionality:

- Mobile networking.
- S5000AP modem initialization.
- Existing LTE/SMS/voice capabilities.
- Wi-Fi.
- Bluetooth.
- USB networking.
- SSH.
- USB serial.
- ABOX.
- Calliope firmware.
- Audio routes.
- Microphone.
- Telephony audio.
- PenGuru.
- NuXtore.
- Existing GTK applications.
- Existing Flatpak applications.
- Touch.
- Navigation.
- Lockscreen.
- Pattern unlock.
- PIN fallback.
- Boot animation.
- Systemd startup.
- Recovery.

Preserve the approximately 28-second ButterSmooth boot baseline where possible.

Do not add Android userspace dependencies.

Do not introduce unrelated subsystem changes.

Do not claim unrelated unsupported hardware capabilities have been finished.

---

# 20 — TWRP RECOVERY AGREEMENT

TWRP following an attempted normal boot means FAILED NORMAL BOOT.

The owner may have entered recovery manually after observing a bootloop.

Retrieve the actual failure evidence.

Preserve known-good BOOT images and accelerated userspace rollback.

Restore the verified known-good state when necessary.

Do not repeatedly flash an unchanged failing artifact.

Do not overwrite RADIO, EFS, TWRP or unrelated partitions.

Do not modify DTB/DTBO without a demonstrated requirement.

Do not flash the kernel for a userspace-only graphics problem.

Keep the emergency software path available for genuine recovery.

Recovery is not mission completion.

---

# 21 — COMPLETE THE REMAINING RELEASE WORKFLOW FIXES

The offline implementation has now corrected:

- Missing pytest provisioning in the prepare job.
- Python dependency downloading from inside the target chroot.
- Missing explicit outer-container release-policy propagation.
- Invalid temporary Git submodule references.

The new wheelhouse implementation is located in:

`tools/s10plus/lock-penguru-wheelhouse.py`

`images/s10plus/build-phone-rootfs-inside-fedora.sh`

`images/s10plus/build-phone-rootfs-fedora.sh`

`tests/ci/test_rootfs_pip_network.py`

Qualify the complete ARM64 Fedora build.

Verify the actual target Python ABI.

Verify compatible wheels exist for the required pins.

Verify dependency completeness.

Verify offline installation.

Verify installed inference dependencies can actually be imported and exercised.

Keep the exact resolved wheel hashes for release provenance.

Preserve PenGuru functionality.

Do not silently remove or downgrade dependencies.

Do not disable TLS verification.

Do not expose index credentials.

Do not bypass release gates.

Fix every actual CI failure encountered.

---

# 22 — KEEP THE VERSION AT v0.9.40-beta

The previous agent already performed the version bump.

Do not blindly bump again.

Verify the complete version-lockstep state.

Deploy the final qualified implementation as:

`v0.9.40-beta`

Verify:

```bash
cat /usr/share/nuxel/VERSION
```

Ensure Settings/About, bridge runtime, PWA manifests, service-worker cache, native applications and release metadata all agree.

Preserve separately versioned Nuxel Amp.

---

# 23 — REGENERATE ACTUAL INSTALLED RELEASE ARTIFACTS

Use:

```text
tools/release/capture-installed-image.sh
tools/release/update-installed-manifest.py
tools/release/verify-installed-image.py
tools/s10plus/a43/package-live.py
tools/s10plus/a43/verify-live.py
```

Refresh the actual qualified:

```text
release/s10plus/nuxel-installed-s10plus-boot.img.gz
release/s10plus/nuxel-installed-s10plus-userspace-files.txt.gz
release/s10plus/INSTALLED-IMAGES.json
```

Capture actual accepted device artifacts.

Do not relabel old captures.

Do not publish private device data, credentials or signing keys.

Verify the live payload and fresh rootfs match the actual qualified device architecture.

The published release must reproduce the same ultrasmooth experience on installation.

---

# 24 — UPDATE DOCUMENTATION AND REPORT

Complete `./zc-report.md`.

Document:

- The actual cause of the same-session slowdown.
- Before/after first-versus-late performance measurements.
- The corrected producer synchronization architecture.
- Correct native presentation scheduling.
- Completed client transport implementation.
- Drawer rendering corrections.
- Power-transition qualification.
- Endurance results.
- Reboot IDs.
- Cold-boot confirmation.
- Native build receipts.
- Deployed hashes.
- Owner physical acceptance.
- Regression results.
- Release workflow corrections.
- Release artifact provenance.

Update all relevant current documentation, README, CHANGELOG, architecture, build instructions, graphics status, recovery and release documentation.

Preserve historical evidence.

Do not describe intended improvements as delivered functionality.

---

# 25 — PHYSICAL OWNER ACCEPTANCE

The owner already knows exactly how the ultrasmooth version felt.

Ask for specific necessary physical interaction.

Verify:

- Smooth scrolling immediately.
- Smooth scrolling after 5 seconds.
- Smooth scrolling after 30 seconds.
- Smooth scrolling after repeated drawer reopening.
- Smooth scrolling after locking and unlocking.
- Smooth scrolling after extended operation.
- Smooth scrolling after multiple reboots.
- Correct physical colors.
- No blank drawer frames.
- No ghost frames.
- No overlapping icons.
- No flicker.
- No tearing.
- Responsive touch.

Owner-reported sluggishness remains a FAIL even when the graphics status reports acceleration active.

Continue implementing the actual correction.

---

# 26 — COMMIT, PUSH, INTEGRATE AND RELEASE

Complete implementation on:

`cs/perf18o-persistent-zerocopy`

Review:

```bash
git diff --check
git status --short
```

Stage all intended source changes, tests, production artifacts and documentation.

Commit and push.

Update PR #101 with actual qualification results.

After all acceptance gates pass, integrate PR #101 into:

`cs/perf18d-zerocopy-break-the-wall`

Safely reconcile the parent branch with current main.

Do not force-push.

Run the complete nonpublishing feature-branch release workflow.

Resolve every actual failure.

Update PR #100.

Once the complete qualified implementation has passed device acceptance and required CI checks, integrate PR #100 through the normal protected-branch process.

Do not bypass branch protection.

The official main workflow must build the qualified commit, create the annotated v0.9.40-beta tag and publish the verified release.

Do not create a premature tag.

Do not overwrite an existing published tag.

Verify the actual release at:

https://github.com/illdynamics/nuxel/releases/tag/v0.9.40-beta

Only report publication after GitHub confirms it.

---

# FINAL NON-NEGOTIABLE ACCEPTANCE CONTRACT

FULL_SUCCESS requires:

- Real Mali-G76 hardware acceleration.
- Native Phoc GLES2 rendering.
- Native DECON.
- Persistent compositor DMA-BUF presentation.
- Qualified accelerated client DMA-BUF transport.
- Correct nonblocking producer synchronization.
- Correct frame scheduling.
- Correct buffer ownership.
- Correct damage tracking.
- Sustained near-native-refresh lightweight UI performance.
- Smooth scrolling after the first few seconds.
- Smooth scrolling after repeated drawer reopening.
- No intermittent sluggishness.
- No missing, blank or stale drawer frames.
- No regressions after lock/wake.
- No regressions after extended operation.
- No regressions after warm or cold boot.
- No manual post-boot fixes.
- All affected target components compiled natively.
- Every production change deployed live.
- Existing supported Nuxel functionality intact.
- Physical owner acceptance.
- Complete documentation.
- Verified release artifacts.
- Successful qualified release.

The existence of a functioning GPU is not the final goal.

The existence of working zero-copy is not the final goal.

The final goal is a phone that genuinely feels ultrasmooth, consistently, throughout normal operation.

DO NOT STOP AT ANOTHER PARTIAL IMPLEMENTATION.

DO NOT STOP AFTER CORRECTING STATUS REPORTING.

DO NOT STOP AFTER THE FIRST SMOOTH FIVE SECONDS.

IMPLEMENT → BUILD NATIVELY → DEPLOY LIVE → TEST SUSTAINED PERFORMANCE → FIX → REPEAT → QUALIFY → RELEASE.

NUXEL LEVEL 4.

KILL THE FRAME STUTTER.

FINISH THE ACTUAL IMPLEMENTATION.

EXECUTE NOW.
