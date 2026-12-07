# NUXEL PERF18U — THE ULTIMATE ZEROCOPY FINAL BOSS
## FULL PRODUCTION GRAPHICS ACCELERATION, PERMANENT BUTTERSMOOTH PERFORMANCE AND FINAL RELEASE QUALIFICATION

Repository: https://github.com/illdynamics/nuxel

Working branch: `cs/perf18u-final-boss-offline`

Parent implementation branch: `cs/perf18o-persistent-zerocopy`

Offline corrections: `e1a19d11ed93f936549f873b4302db51af0c0b3a`

Pull request: https://github.com/illdynamics/nuxel/pull/103

Target release: `v0.9.40-beta`, provided this version has not already been published with different contents.

Target device: Samsung Galaxy S10+ SM-G975F / beyond2lte

SoC: Exynos 9820

GPU: Mali-G76 MC12

Kernel: 4.14.253 — preserve the existing working kernel and recovery baseline.

# ABSOLUTE PRIMARY DIRECTIVE

FINISH NUXEL'S GRAPHICS IMPLEMENTATION COMPLETELY.

This is the final execution mission of PERF18.

We have already experienced genuinely smooth GPU-accelerated Nuxel operation. We have already established the native graphics architecture, native DECON backend, Mesa Kbase integration, DMA-BUF infrastructure and persistent graphics boot configuration.

We are now finishing the remaining production integration defects.

Do not restart the entire implementation.

Do not deliver another audit.

Do not deliver another plan instead of working software.

Do not spend the mission writing lengthy explanations about what another agent should do.

Implement, compile, deploy, execute, measure, correct, repeat and qualify.

Do not stop merely because compilation takes a long time, the context becomes large, or another technical complication is encountered.

Preserve durable execution checkpoints so work can resume without repeating completed compilation or losing evidence.

The objective is a completely functional, persistent, genuinely hardware-accelerated Nuxel installation that remains smooth during extended real-world use and after reboot.

Success means the actual physical phone works, not merely that the repository contains theoretically correct code.

# ACTION 00 — CONNECT, RECONCILE AND RESUME

Connect using the existing authorized device access:

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99
```

Use the known device host key. Investigate unexpected host-key changes rather than disabling verification.

USB is also physically connected.

Use existing USB SSH connectivity or the USB serial console if normal network SSH becomes unavailable.

Verify actual device identity before modifying anything.

Reconcile the current working branch with the newest implementation commits on `cs/perf18o-persistent-zerocopy`.

Preserve any legitimate changes made since the offline branch was created.

Do not force-push, discard local work, or overwrite a newer qualified implementation.

Read the following existing files and checkpoints as execution inputs:

- `perf18s.md`
- `status.md`
- `docs/perf18s/live-checkpoint.md`
- `/work/perf18s/MISSION_CHECKPOINT.md`
- `/work/perf18s/webkit-build.log`
- `/work/perf18s/webkit-source/`
- Existing PERF18 reports and runtime evidence.
- PR #103 and commit `e1a19d11`.

Immediately determine whether the existing WebKit build is still running, completed, failed or interrupted.

Resume from the actual current state.

Preserve the current recovery generation, user configuration, credentials, networking and application data.

# ACTION 01 — FINISH THE EXISTING NATIVE WEBKIT BUILD

The previous agent reported:

- JavaScriptCore linker failure caused by zero-byte UnifiedSource B3 object files.
- Corrupt object artifacts removed and backed up.
- WebCore PCH compilation OOM with higher concurrency.
- Build resumed using memory-safe `-j2`.
- Last historical checkpoint: 46/1264 WebCore compilation steps.

Do not assume that historical checkpoint is current.

Check:

```bash
systemctl status nuxel-perf18s-webkit-build.service
tail -n 30 /work/perf18s/webkit-build.log
free -m
```

Verify the actual Ninja process, active compilation processes, memory pressure, swap activity, available disk space and thermal state.

The authoritative build inputs are:

```text
tools/s10plus/a67/webkit/build-webkit-native.sh
tools/s10plus/a67/webkit/webkitgtk-2.54.1-kbase-dmabuf.patch
```

The existing native source/build directory is:

```text
/work/perf18s/webkit-source
```

Continue the existing incremental native ARM64 compilation.

Do not delete the build directory unnecessarily.

Do not restart a healthy build.

Do not launch another competing Ninja process against the same directory.

If compilation fails:

1. Identify the actual failed target.
2. Correct the underlying source, dependency or compilation defect.
3. Remove only invalid or stale artifacts where necessary.
4. Resume incremental compilation.
5. Verify the corrected target links successfully.
6. Continue until the entire build completes.

Keep the phone responsive during compilation.

Do not interpret build-induced CPU contention, memory pressure or thermal throttling as a production rendering defect.

Complete WebKitGTK and JavaScriptCore as one coherent generation.

Preserve the WebKit process model, sandbox and security features.

No sandbox-disabling workarounds.

No software-rendering workaround.

No stale library substitutions.

No installation of partially built libraries.

# ACTION 02 — FINISH THE FULL WEBKIT DMA-BUF IMPLEMENTATION

This is the principal remaining architectural deliverable.

The implementation must use the actual accelerated WebKitGTK rendering path that Nuxel Home consumes.

The required production rendering architecture is:

```text
WebKit WebProcess
    |
    | GPU rendering into shareable backing storage
    v
Mesa Panfrost / Kbase
    |
    | DMA-BUF export
    v
WebKit UIProcess / GTK consumer
    |
    | DMA-BUF-backed presentation where supported
    v
Wayland / Phoc / wlroots GLES2
    |
    | GPU composition into native output buffer
    v
Native DECON backend
    |
    | Hardware presentation
    v
Physical AMOLED display
```

Prove each transport boundary independently.

The existence of a DMA-BUF descriptor at one boundary does not prove that the entire pipeline avoids CPU pixel copies.

Distinguish:

- WebKit GPU rasterization.
- WebKit internal DMA-BUF transport.
- GTK-to-Wayland client buffer transport.
- Compositor texture import.
- GPU composition.
- Compositor output allocation.
- Native DECON scanout.
- Direct client scanout, where actually possible.

GPU composition is legitimate and may remain necessary. Do not falsely label GPU composition as direct client scanout.

Check actual producer and consumer FDs, backing allocations, format, modifier, stride, offsets, dimensions and synchronization.

Ensure buffers are genuinely shareable from initial allocation where required.

Fix any remaining fallback to CPU-rendered or CPU-copied presentation.

Validate:

- EGL initialization.
- GLES context creation.
- EGLImage creation.
- DMA-BUF export query.
- Actual DMA-BUF export.
- Cross-process import.
- Producer completion.
- Consumer release.
- Cache coherency.
- Buffer reuse.
- FD lifetime.
- Fence lifetime.
- Correct color ordering.
- Alpha handling.
- Correct scaling.
- Correct clipping.
- Correct full-resolution rendering.

A successful EGL extension query is not proof of working DMA-BUF transport.

A successful standalone test is not proof that Nuxel Home actually uses that transport.

Trace and qualify the real production launcher.

# ACTION 03 — COMPLETE THE NATIVE MESA COHERENCY GENERATION

Preserve the qualified Mesa coherency fixes committed by the previous agent.

Relevant implementation:

```text
tools/s10plus/a67/mesa-kbase-wayland-wsi.patch
release/s10plus/gpu/libgallium_dri.so
release/s10plus/gpu/gpu-manifest.json
release/s10plus/gpu/SHA256SUMS
```

The previous qualified Mesa binary was identified by SHA256 prefix `98b7bb62`.

Verify the complete hash rather than trusting its abbreviated prefix.

Preserve the corrected:

- `BASE_MEM_COHERENT_LOCAL` handling.
- `WB_MMAP` metadata.
- `panfrost_transfer_cache_sync` behavior.
- Kbase import/export ownership semantics.
- Shared BO allocation.
- Native DMA-BUF import.
- Correct producer/consumer synchronization.

Use the actual native two-process EGL DMA-BUF export/import probe.

Run repeated changing pixel-pattern verification.

Include production launcher-sized buffers.

Perform thousands of allocation, export, import and reuse operations with bounded resources.

Confirm no:

- Pixel corruption.
- Red/blue swaps.
- Black or white unexpected surfaces.
- Stale content.
- Missing texture updates.
- FD growth.
- Fence leaks.
- SMMU faults.
- EGL allocation failures.

Only rebuild Mesa if its current binary or source generation does not satisfy the final implementation.

Do not invalidate a qualified working component without a demonstrated reason.

# ACTION 04 — REBUILD AND DEPLOY THE FINAL WLROOTS / PHOC GENERATION

The previous agent reconciled conflicting native DECON changes but deferred the final rebuild.

Complete that rebuild.

Use the canonical build pins and existing native build scripts:

```text
tools/s10plus/a67/gpu-build-pins.env
tools/s10plus/a67/build-wlroots-kbase.sh
tools/s10plus/a67/build-wlroots-kbase-linear.sh
tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c
```

Inspect the actual canonical Phoc build entrypoint.

Preserve the merged DECON corrections:

- Correct single-transaction sysfs writes.
- Actual panel state tracking.
- `panel_attr_errno`.
- Wake generation fencing.
- `wake_pending`.
- Secure black-frame retirement.
- Authorized frame completion.
- Bounded unblank retry.
- Nonblocking fence handling.
- Correct frame scheduling.

Build all affected components natively on the physical phone.

Rebuild Phoc if required by the final wlroots ABI or native backend integration.

Qualify the actual deployed binary dependencies.

Verify that `/dev/dri/renderD128`, which was previously identified as VGEM, is not being falsely reported as the Mali GPU.

Use actual `/dev/mali0` ownership and Mesa renderer evidence.

Maintain exactly one physical display owner.

Do not introduce a second framebuffer writer.

The production target is native DECON, not a permanently active CPU framebuffer bridge.

# ACTION 05 — REPAIR ALL REMAINING NATIVE SCREEN-OFF LOCK DEFECTS

The offline corrections in PR #103 identified an actual production integration bug.

The previous watchdog called:

```python
self._lock_cb()
```

while the production callback required a `reason` parameter.

Additionally, the polling loop issued another lock after deadline completion.

The offline commit now uses a shared zero-argument production callback and a single polling implementation, validates provider confirmation and retries failed provider operations.

Deploy and test those corrections.

Relevant files:

```text
services/nuxel-bridge/src/display_lockd.py
services/nuxel-bridge/src/api.py
services/nuxel-bridge/src/security_provider.py
tests/perf18d/test_display_lockd.py
pwa/nuxel-home/js/app.js
tests/perf18d/test_display_off_race.js
```

The required functionality:

- Turn the display off.
- Wake before five seconds: preserve the unlocked session.
- Keep the display off for five seconds: securely lock the device.
- Wake after five seconds: display the lockscreen immediately.
- Authenticate normally with pattern or fallback PIN.
- Return to Home without flicker or another unsolicited screen-off.

The native watchdog must be the authoritative deadline owner in the production native-DECON configuration.

Implement explicit native watchdog readiness and ownership.

Once readiness is positively established, retire the competing JavaScript display-off lock timer for that configuration.

Do not simply disable the JavaScript timer without ensuring the native security deadline is operational.

Retain a safe, clearly defined failure policy for unavailable watchdog or non-native display configurations.

The display watcher in JavaScript should primarily reconcile presentation state, not compete for ownership of the security deadline.

The provider-authority reconciliation must not:

- Rewrite an already confirmed lock unnecessarily.
- Blank an already awakened screen.
- Start another screen-off cycle.
- Trigger repeated Home hiding.
- Recreate authentication overlays on every poll.
- Re-lock a freshly authenticated session from stale responses.

Ensure secure native lock gating is already committed before authorized content becomes visible after the deadline.

Correct the timing precision as necessary. The current native polling interval can delay recognition of the actual OFF edge.

Use a boot-scoped monotonic transition timestamp and generation/sequence information if required.

Do not mistake these states for a genuine user-requested display-off interval:

- Pending compositor wake.
- Temporary secure black retirement.
- Stale publish from an earlier compositor process.
- Boot initialization.
- Transport failures.
- Failed display-state reads.
- Invalid display-owner information.

Implement an explicit distinction between genuine panel-off state, wake-pending state, hardware failure and secure display readiness.

Do not allow uncertainty to bypass authentication.

Add and execute deterministic and production integration regression coverage.

Test at minimum:

- 0.1-second OFF.
- 1-second OFF.
- 4-second OFF.
- 4.9-second OFF.
- Deadline boundary.
- 5.1-second OFF.
- 10-second OFF.
- Rapid repeated power toggles.
- Screen-off during pending authentication.
- Screen-off during application rendering.
- Bridge restart.
- Launcher reload.
- Compositor restart.
- Stale display publication.
- Provider timeout and recovery.
- Wake after native lock.

No repeated relocking. No unsolicited blanking. No stale authorized pixels.

# ACTION 06 — PERMANENTLY FIX THE DISAPPEARING HOME ICONS

Current owner-observed defect:

Every few seconds the Home application icons disappear for several seconds, then return.

This is unacceptable.

The offline commit already corrects two concrete contributing defects:

1. Incomplete Flatpak registry responses can incorrectly remove dynamic applications.
2. Provider-authority reconciliation can issue another unwanted screen-off request.

It also corrects the dock icon signature to include actual artwork sources.

Do not assume that these fixes automatically resolve the entire visual defect.

Find and eliminate the remaining actual runtime trigger.

Correlate the icon disappearance timestamps with:

- Native display-state transitions.
- Security-provider state.
- `lockscreen-active`.
- `display-off`.
- `nuxel-boot-locked`.
- Application registry refreshes.
- Flatpak inventory availability.
- Home layout changes.
- Widget rerendering.
- Viewport recalculation.
- App-grid reconciliation.
- Service-worker controller changes.
- Image decode events.
- Texture upload.
- GPU synchronization.
- WebKit backing-store updates.
- Compositor damage tracking.
- Actual completed DECON presentations.

Use minimally invasive temporary diagnostic instrumentation.

Determine whether the icons disappear from:

A. The DOM itself.

B. CSS visibility or opacity.

C. Image resource/decode state.

D. WebKit compositor backing-store contents.

E. GPU texture contents.

F. Physical display output.

These are different failure classes. Fix the actual failing layer.

Maintain stable keyed Home icon nodes.

Do not destroy and recreate unchanged images.

Do not reset the entire Home layout during a registry refresh.

Do not unregister installed applications based on partial or failed discovery.

Preserve the last known successful installed inventory on transient provider errors.

A confirmed uninstall must still remove the application correctly.

Ensure externally sourced GTK and Flatpak icons cannot become permanently invisible due to incorrect image-state metadata or fallback handling.

Ensure service-worker updates do not repeatedly reload Home.

Ensure legitimate artwork updates remain visible.

Do not hide the issue with redundant repaint loops, CSS masking, arbitrary timers or forced DOM reconstruction.

Acceptance:

Leave Home visible for at least 30 minutes after all builds have finished.

There must be zero unexplained icon disappearances, flashes, blank rows or layout resets.

# ACTION 07 — ELIMINATE THE INITIAL ONE-SECOND DRAWER CHOPPINESS

Current owner-observed defect:

The application drawer can exhibit an initial approximately one-second sluggish or choppy period.

The existing drawer signature cache is not sufficient proof that opening the drawer is inexpensive.

Relevant code:

```text
pwa/nuxel-home/js/launcher.js
pwa/nuxel-home/js/apps.js
pwa/nuxel-home/js/app.js
pwa/nuxel-home/js/scroll-indicators.js
pwa/nuxel-home/css/launcher.css
pwa/nuxel-home/sw.js
```

Measure the actual input-to-visible-frame latency.

Do not confuse `_drawerLastRender.ms` with physical presentation latency.

That metric only measures JavaScript-side rendering work.

Instrument the complete sequence:

```text
Touch input
→ JavaScript event
→ Drawer visibility change
→ Layout/style processing
→ WebKit render/compositor work
→ DMA-BUF submission
→ Phoc composition
→ DECON presentation completion
```

Determine whether the first-open delay is caused by:

- DOM creation.
- Forced reflow.
- Registry updates.
- Lazy image decoding.
- Initial texture uploads.
- Service-worker network revalidation.
- Shader compilation.
- GPU frequency ramp-up.
- Texture eviction.
- WebKit backing-store allocation.
- DMA-BUF allocation/import.
- Fence waits.
- First-frame scheduling.
- Full-surface invalidation.
- Build-induced resource pressure.

Correct the actual bottleneck.

Ensure ordinary drawer reopening does not reconstruct the unchanged drawer.

Use stable identities and keyed reconciliation where appropriate.

Pre-decode a bounded number of immediately visible icons during genuine idle time if measurement proves it necessary.

Avoid warming every possible asset at startup.

Avoid unbounded memory caches.

Do not pin the GPU at maximum clocks permanently.

Do not disable thermal management.

Do not replace an animation with a fake transition to conceal a stall.

Run cold and warm drawer tests.

Repeatedly open, scroll and close the drawer.

Target:

- Responsive first visible frame, preferably within 100 ms of input.
- No approximately one-second stall.
- Smooth scrolling.
- Near-native 60 Hz presentation cadence during animations where workload permits.
- No recurring periodic frame stalls.
- No performance deterioration after repeated reopening.

Measure actual p50, p95 and p99 frame intervals and opening latency.

# ACTION 08 — CORRECT GRAPHICS PERFORMANCE THAT DECAYS OVER TIME

Previously, Nuxel was extremely smooth for several seconds and later became sluggish again.

This must be permanently eliminated.

Run the production launcher after all compilation workloads have stopped.

Correlate performance deterioration with:

- DMA-BUF pool growth.
- Outstanding frame releases.
- Kbase GPU allocations.
- EGLImage lifetime.
- Stale texture ownership.
- Pending fences.
- WebKit WebProcess memory growth.
- JavaScript garbage collection.
- Backing-store eviction.
- GTK main-loop blocking.
- Phoc frame scheduling.
- DECON retirement queue.
- CPU/GPU frequency.
- Temperature.
- Memory pressure.
- Swap activity.
- Background polling.
- Unexpected CPU presentation fallback.

Confirm that a smooth initial period is not followed by silent fallback to software rendering or a CPU-copy path.

Do not solve resource exhaustion with periodic compositor restarts.

Do not solve leaks by restarting WebKit periodically.

Fix ownership, allocation and synchronization properly.

Keep buffer pools bounded and reuse valid allocations.

Ensure the graphics stack remains efficient at idle.

Sustained smoothness is the requirement, not a short benchmark burst.

# ACTION 09 — BUILD AND DEPLOY ONE COHERENT PRODUCTION GENERATION

Use the repository's existing deployment infrastructure:

```text
scripts/nuxel-deploy-live.py
scripts/nuxel-live-install.py
tools/s10plus/a43/package-live.py
tools/s10plus/a43/verify-live.py
```

Inspect their actual command-line interfaces.

Do not invent deployment flags.

Extend the canonical packaging and allowlisted installation mappings wherever required to include the final WebKit, JavaScriptCore, native bridge and graphics components.

Include:

- Qualified Mesa binary generation.
- Final wlroots generation.
- Compatible Phoc binary.
- Native WebKitGTK.
- Matching JavaScriptCore.
- Required helper binaries and injected bundles.
- Native graphics wrapper.
- Native DECON configuration.
- Native watchdog.
- Corrected Home assets.
- Service-worker generation.
- Persistent systemd configuration.
- Diagnostics and manifests.

Stage all artifacts before installation.

Verify:

- Build completion.
- ELF architecture.
- ABI compatibility.
- SONAMEs.
- Dynamic library dependencies.
- Build IDs.
- Complete SHA256 checksums.
- Artifact/source provenance.
- Exact installation targets.
- Rollback availability.

Install through a controlled transaction.

Do not overwrite libraries in use piecemeal.

Stop and restart affected consumers in the correct order.

Preserve recovery access throughout the deployment.

Verify that newly started processes actually map the intended binaries.

The existence of a new file on disk does not prove the running process uses it.

Verify `/proc/PID/maps` and actual library build IDs.

Reconcile all release manifests, source patch hashes and asset hashes.

Ensure fresh rootfs builds and OTA/live deployments produce the same qualified architecture.

No undocumented device-only binaries.

No undocumented manual configuration.

# ACTION 10 — PROVE ACTUAL HARDWARE ACCELERATION AND ZEROCOPY

Execute the existing graphics-status tooling, including:

```text
tools/s10plus/a67/nuxel-gpu-status
```

Improve its evidence reporting where necessary.

Require truthful independent status reporting for:

- Mali-G76 GPU detection.
- Mesa Panfrost/Kbase renderer.
- Hardware-accelerated WebKit rasterization.
- WebKit internal DMA-BUF transport.
- Actual GTK/Wayland client presentation transport.
- Phoc GLES2 hardware composition.
- Native DECON output.
- Zero-CPU-copy output.
- Direct compositor output.
- Direct client scanout eligibility.
- Actual video decoding backend.
- Software fallback.

Do not conflate GPU acceleration with hardware video decoding.

Do not conflate native DECON output with direct scanout of every application buffer.

Do not promote a candidate state or old proof file into a verified state.

Require current boot identity, current process identity and fresh runtime evidence.

Prove the claimed zero-copy boundaries using actual DMA-BUF-backed storage and production transport evidence.

Use available kernel, process and compositor counters.

Ensure no competing physical framebuffer writers.

The final implementation must not silently use pixman or llvmpipe for the production launcher.

VGEM must never be reported as a hardware GPU.

# ACTION 11 — STREMIO REAL-WORLD MEDIA ACCEPTANCE

Launch the actual installed Stremio application using its normal production application entrypoint.

Preserve the owner's existing account, preferences, watch history and app data.

Resume or play an available, authorized episode of Parks and Recreation.

Target 1080p playback where the available stream and device capabilities permit.

Do not install unauthorized streaming sources or bypass authentication or content restrictions.

If the owner's authentication or content selection is required, request only that unavoidable interaction and continue other independent qualification work.

Do not treat reaching the Stremio splash screen as success.

Verify actual sustained playback.

Measure:

- Video frame cadence.
- Dropped frames.
- Rendering backend.
- Actual video decoding backend.
- Audio/video synchronization.
- Audio continuity.
- CPU utilization.
- GPU utilization.
- Thermal behavior.
- Memory consumption.
- Buffer lifetime.

Test for at least 20 minutes where playback is available.

Test:

- Pause and resume.
- Seeking.
- Fullscreen.
- Leaving fullscreen.
- Returning Home.
- Reopening Stremio.
- Display-off and wake.
- Lock and authenticated resume.

The production app must not require disabling its sandbox.

If hardware video decoding is not yet available, report that independently and correct any supported remaining decode integration issues.

Do not misrepresent software video decoding as hardware decoding merely because presentation uses the GPU.

# ACTION 12 — FULL SECURITY AND DISPLAY REGRESSION MATRIX

Execute all applicable existing regressions, including:

```bash
python3 tests/perf18d/test_display_lockd.py
node tests/perf18d/test_registry_noop.js
node tests/perf18d/test_display_off_race.js
node tests/perf18d/test_drawer_viewport_noop.js
node tests/perf18d/test_drawer_scroll_guard.js
```

Execute the complete Python PERF18 regression suite using its supported runner.

Compile and execute the native C tests using the repository's canonical build instructions.

Include:

- Native DECON tests.
- DMA-BUF low-FD tests.
- Presenter fence tests.
- Presenter ownership tests.
- Boot handoff tests.
- Bootstrap persistence tests.
- Packaging tests.
- Runtime evidence tests.

Fix every regression introduced by the final graphics implementation.

Test all previously functioning unlock modes.

Pattern and fallback PIN must continue to work correctly.

Never change or erase owner credentials.

Confirm:

- Correct credentials unlock.
- Incorrect credentials remain rejected.
- No authentication bypass.
- No stale pre-lock surface becomes visible.
- Correct lockscreen indicators.
- Correct Home restoration.
- Correct native navigation buttons.
- Correct brightness.
- Correct display sleep and wake.
- Correct orientation behavior where supported.

Perform at least 100 mixed display and authentication transitions.

Include rapid toggles, short sleeps, long sleeps, application foreground/background transitions and drawer interaction.

# ACTION 13 — PROTECT ALL EXISTING NUXEL FUNCTIONALITY

Do not break unrelated subsystems.

Preserve the existing functional baseline of:

- Mobile networking and modem initialization.
- Wi-Fi.
- USB networking.
- USB SSH.
- Bluetooth.
- DNS.
- Firewall.
- SSH management.
- Systemd service startup.
- Audio and ABOX.
- Media playback.
- Native applications.
- GTK applications.
- Flatpak applications.
- PWA applications.
- Touch input.
- Lock and authentication.
- Notification system.
- Navigation dock.
- Application lifecycle.
- Camera and sensor work already present in the repository.

Do not attempt unrelated architectural rewrites.

Preserve the existing zero-Android-userspace-dependencies objective.

Do not introduce Android SurfaceFlinger, Android HWComposer or Android userspace dependencies as a graphics workaround.

Preserve the current kernel unless a demonstrated indispensable kernel change is required.

Do not unnecessarily flash BOOT, DTB or DTBO.

Keep TWRP and existing recovery images intact.

If an indispensable kernel change requires recovery flashing, use the established recovery procedure and preserve rollback.

# ACTION 14 — SUSTAINED PERFORMANCE QUALIFICATION

After all native builds are complete and no compiler workload remains, execute a minimum one-hour mixed-use endurance test.

Include:

- Home idle.
- Repeated drawer opening.
- Drawer scrolling.
- Quick Settings.
- Application switching.
- Native GTK applications.
- PWAs.
- Flatpak applications.
- Browser navigation.
- Media playback.
- Lock and wake.
- Return to Home.

Compare against the previous qualified baseline.

Collect:

- Input-to-visible-frame latency.
- Frame interval p50/p95/p99.
- Missed frame deadlines.
- CPU utilization.
- GPU utilization.
- RSS and PSS.
- GPU buffer memory.
- DMA-BUF FD counts.
- Fence counts.
- Graphics error counts.
- Display presentation failures.
- Thermal behavior.

Require zero unexplained white screens, red flashes, icon disappearance events, repeated blanking or recurring severe stalls.

Require bounded resource usage.

If the performance gradually deteriorates, this action has failed.

Find and correct the cause, then repeat qualification.

# ACTION 15 — PERMANENT REBOOT PERSISTENCE

Reboot persistence is mandatory.

Do not claim success based exclusively on a compositor restart.

Complete:

- Three normal reboots.
- At least two full cold-boot cycles.
- Repeated screen-off and wake after every boot.
- Authentication after every boot.
- Drawer interaction after every boot.
- Native application launch after every boot.
- Stremio playback requalification.

Verify that each boot selects the correct hardware-accelerated stack automatically.

Ensure:

- No stale `graphics-safe` latch disables the qualified graphics stack.
- No obsolete boot script overwrites the current graphics libraries.
- No stale Mesa, WebKit or wlroots generation returns.
- No old PWA cache generation restores broken frontend code.
- No CPU framebuffer bridge starts as a competing writer.
- No software fallback is silently selected.
- No manual environment setup is needed.
- No manually restarted service is required.
- No temporary script is required.

Preserve a legitimate recovery fallback for genuine failures, with truthful diagnostics. A device running that fallback does not pass production graphics acceptance.

Preserve the established approximately 28-second boot-performance baseline wherever possible.

Measure and explain any material boot regression.

# ACTION 16 — FINAL DOCUMENTATION AND RELEASE

Update all canonical documentation and implementation status.

Document the actual final architecture.

Include precise verified versus unsupported capabilities.

Record:

- Build inputs.
- Source commits.
- Native binary build IDs.
- Complete SHA256 checksums.
- Deployment generation.
- Current kernel identity.
- Boot configuration.
- Runtime evidence.
- Performance comparison.
- Regression results.
- Reboot results.
- Stremio playback results.
- Known hardware limitations, if any.

Update:

- README.
- Changelog.
- Version files.
- Graphics architecture documentation.
- GPU manifests.
- SHA256SUMS.
- Release asset provenance.
- Relevant PERF18 final reports.
- Device Management graphics reporting, where affected.
- Performance Center graphics reporting, where affected.

Version-bump to `v0.9.40-beta` if that version remains unused.

Ensure the repository version and installed `/usr/share/nuxel/VERSION` agree.

Do not overwrite an existing published release tag.

Inspect `wf.md` if present and correct any still-relevant release workflow defects.

Validate the GitHub Actions workflow.

Commit and push all intentional changes.

Update PR #103 or the appropriate consolidated PERF18 pull request.

Integrate the final qualified changes into the persistent zero-copy implementation branch.

Do not merge into main or publish a successful release before mandatory acceptance gates pass.

When release authorization and all acceptance requirements are satisfied, complete the intended main integration and canonical tag/release workflow.

Verify the resulting GitHub release assets and workflow outcome.

# FINAL MANDATORY ACCEPTANCE GATES

The mission is complete only when the following conditions have been demonstrated:

- [ ] Native ARM64 WebKitGTK build completed.
- [ ] Matching JavaScriptCore built and deployed.
- [ ] Final Mesa generation qualified and deployed.
- [ ] Final wlroots and Phoc generation deployed.
- [ ] Mali-G76 hardware acceleration verified.
- [ ] Real production WebKit DMA-BUF transport verified.
- [ ] Real GTK/Wayland presentation transport verified.
- [ ] Native DECON production output verified.
- [ ] Zero-CPU-copy output verified.
- [ ] No unintended CPU presentation fallback.
- [ ] Correct graphics colors and alpha.
- [ ] Correct display brightness.
- [ ] No recurring white screens.
- [ ] No recurring red flashes.
- [ ] Home icons remain permanently stable.
- [ ] Initial drawer stall eliminated.
- [ ] Repeated drawer scrolling remains smooth.
- [ ] No performance deterioration over time.
- [ ] Native five-second screen-off lock works.
- [ ] No competing lock timer in the qualified production configuration.
- [ ] No repeated unsolicited screen-off.
- [ ] Pattern authentication works.
- [ ] Fallback PIN authentication works.
- [ ] No authentication bypass.
- [ ] No GPU memory leaks.
- [ ] No DMA-BUF FD leaks.
- [ ] No fence leaks.
- [ ] No competing framebuffer writers.
- [ ] Stremio playback qualified, or explicitly marked blocked by owner interaction or content availability.
- [ ] One-hour mixed-use endurance test passed.
- [ ] 100-transition display/authentication matrix passed.
- [ ] Three normal reboots passed.
- [ ] Two cold boots passed.
- [ ] Networking and audio baseline preserved.
- [ ] Complete packaging and fresh-build persistence verified.
- [ ] All relevant regressions passed.
- [ ] Repository and live device artifacts agree.
- [ ] Documentation completed.
- [ ] All changes committed and pushed.
- [ ] Release workflow qualified.

Do not mark unchecked or unverified requirements as successful.

Do not invent benchmark numbers.

Do not claim physical visual acceptance from SSH reachability, a screenshot or advancing presentation counters alone.

Where owner visual confirmation is indispensable, present the exact test and continue all independently executable work.

If a genuine external blocker prevents completion, preserve the working device, complete everything else and report that precise blocker rather than declaring success.

# FINAL EXECUTION ORDER

START NOW.

First reconcile PR #103 with the latest working implementation.

Check the running WebKit build.

Finish it.

Deploy the offline watchdog and Home fixes as part of the coherent production generation.

Build the remaining native graphics components.

Prove real DMA-BUF transport.

Eliminate the initial drawer choppiness.

Eliminate the disappearing icons.

Fix the five-second lock.

Qualify Stremio.

Qualify sustained performance.

Reboot repeatedly.

Correct every failure encountered.

Commit, push and finalize the qualified release.

No cosmetic success.

No permanent workarounds.

No premature completion report.

The target is permanent, secure, production-grade Nuxel hardware acceleration and zero-copy rendering.

BUTTERSMOOTH NUXEL.

FINISH THE BOSS.
