# NUXEL PERF18T — ZEROCOPY BOSSMAN: THE ULTIMATE ENDGAME

## FULL PRODUCTION GRAPHICS ACCELERATION, PERSISTENT WEBKIT DMA-BUF, INSTANT BUTTERSMOOTH PERFORMANCE

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/perf18o-persistent-zerocopy`

Required starting commit: `41cc6c0646ba8c54df991960dd5c55be66b74538` or a verified newer descendant.

Pull request: https://github.com/illdynamics/nuxel/pull/101

Target release: `v0.9.40-beta`

Device: Samsung Galaxy S10+ SM-G975F / beyond2lte

Hardware: Exynos 9820 / Mali-G76 MC12

Kernel: existing 4.14.253 baseline

WebKitGTK: 2.54.1

## PRIMARY DIRECTIVE — FINISH IT

This is the ultimate implementation and deployment mission.

We are no longer investigating whether native hardware graphics acceleration is possible. We have already demonstrated it.

We are no longer investigating whether native DECON zero-copy is possible. We have already implemented it.

We are no longer investigating whether asynchronous GPU synchronization is possible. We have already implemented it.

The remaining mission is to finish the complete production implementation, eliminate every outstanding graphics and launcher defect, and make the result permanent.

You must deliver:

- Full native WebKitGTK DMA-BUF transport.
- Full application-to-compositor-to-panel GPU-backed presentation.
- Persistent hardware graphics acceleration.
- Persistent native zero-copy scanout.
- Instant smoothness on every application drawer opening.
- Sustained smoothness throughout normal phone operation.
- Completely glitch-free Home rendering.
- Elimination of periodically disappearing application icons.
- Correct five-second screen-off locking.
- Reliable screen-off, wake, pattern unlock and PIN fallback.
- Working Stremio playback.
- Reproducible native builds.
- Complete live deployment.
- Reboot persistence.
- Production-quality regression coverage.

Do not return another report that merely describes remaining work.

Do the remaining work.

Do not optimize for token consumption or mission duration at the expense of completion.

Do not voluntarily stop because implementation, compilation or qualification becomes lengthy.

Use durable checkpoints and incremental builds. If an actual execution-environment limit interrupts the mission, preserve progress and the exact continuation state rather than abandoning or restarting completed work.

## ACTION 00 — CONNECT TO THE DEVICE AND PRESERVE ALL PROGRESS

The device is reachable over SSH:

`root@10.11.12.99`

Private key:

`~wicked/.ssh/wicked_wqn_id_rsa`

Connect using:

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99
```

The phone is also physically connected over USB.

Use existing USB SSH as an alternative management path if Wi-Fi SSH becomes unavailable.

Use the existing USB serial console as a recovery path if necessary.

Verify the device identity using hardware and kernel information. Do not rely on its hostname.

Do not expose or commit private keys, credentials, authentication tokens or device-private information.

Preserve the current recovery environment, rollback binaries and existing native build directories.

Before replacing anything, identify the currently installed and running graphics generation.

## ACTION 01 — RESUME AND COMPLETE THE EXISTING WEBKIT BUILD

The previous agent already started native WebKitGTK compilation.

Existing reported build directory:

`/work/perf18s/`

Existing build log:

`/work/perf18s/webkit-build.log`

Existing build service:

`nuxel-perf18s-webkit-build.service`

Immediately inspect:

```bash
systemctl status nuxel-perf18s-webkit-build.service
systemctl cat nuxel-perf18s-webkit-build.service
journalctl -u nuxel-perf18s-webkit-build.service -n 100 --no-pager
tail -n 100 /work/perf18s/webkit-build.log
```

Determine the actual current compilation state.

Do NOT restart the build from scratch.

Do NOT delete the build directory.

Do NOT discard completed compilation units.

Do NOT launch a duplicate Ninja compilation.

The previous report indicated approximately 30% completion across roughly 8951 compilation units. That is historical information, not the current build state.

Preserve and reuse all valid incremental build artifacts.

IMPORTANT: The previously inspected remote GitHub branch did not contain the reported `webkitgtk-2.54.1-kbase-dmabuf.patch` and corresponding native WebKit build script.

Locate the actual authoritative patch, source tree, build configuration and build service on the phone and development workstation.

Reconcile these with the latest feature branch.

Commit the actual implementation into the repository.

Do not overwrite a working on-device source tree with an incomplete repository version.

Preserve exact source revisions, Fedora downstream patches, compiler options and build provenance.

Fix all compilation and linking failures.

Complete the native ARM64 WebKitGTK build.

Ensure the WebKit library, JavaScriptCore, WebProcess, GPUProcess and associated runtime components form a coherent compatible generation.

## ACTION 02 — INCORPORATE THE NEW OFFLINE IMPLEMENTATION

Two additional commits are now present on the feature branch.

### Commit d1a6c1e

Home stability and drawer lifecycle corrections:

- Stale display-off configuration replies cannot re-arm cancelled lock timers.
- Display-state requests are serialized.
- Invalid status replies are not interpreted as valid display transitions.
- Old replies are rejected across authentication epochs.
- Display observation continues while locked.
- The lock timer rechecks display state before expiring.
- Identical viewport notifications no longer force unnecessary drawer reconstruction.
- Genuine viewport changes preserve cached drawer nodes.
- Unnecessary forced drawer layout is removed.
- Home service-worker cache generation is updated.

New regression tests:

`tests/perf18d/test_display_off_race.js`

`tests/perf18d/test_drawer_viewport_noop.js`

### Commit 41cc6c0

Native DECON power-state corrections:

- Keep the physical controller/panel state valid until the required black frame retires.
- Do not prematurely clear panel_on.
- Preserve failed unblank requests.
- Implement bounded controller-unblank retry.
- Preserve actual hardware error information.
- Prevent black-only retirement from completing secure wake.
- Preserve wake retry backoff.
- Resume normal frame scheduling after successful wake recovery.

New actual-backend mocked ioctl regression cases cover these transitions.

Build and test these changes.

Do not deploy the old wlroots library or stale launcher assets over these corrections.

The offline changes have not yet been compiled or qualified on the physical phone. That is part of this mission.

## ACTION 03 — COMPLETE REAL WEBKIT DMA-BUF

This is the remaining architectural final boss.

The previous execution report showed:

`transport=dmabuf-candidate gpu=True level=4`

This does NOT establish completed end-to-end DMA-BUF.

DMA-BUF candidate status and open DMA-BUF file descriptors are not proof that the actual production WebKit surface uses DMA-BUF.

The current graphics-level indicator also treats native compositor-to-panel zero-copy as Level 4 independently of WebKit client transport.

Do not confuse that indicator with complete end-to-end acceleration.

Finish the actual non-GBM WebKitGTK transport implementation.

Use the real pinned WebKitGTK source and its actual accelerated backing-store and accelerated-surface code.

Complete the Kbase-compatible paths in the relevant components, including the reported:

- `DRMMainDevice.cpp`
- `AcceleratedBackingStore.cpp`
- `AcceleratedSurface.cpp`

Preserve the corrected EGL export query and export function signatures.

Use real shareable GPU-backed allocation and the existing qualified UDMABUF infrastructure.

Verify that the production WebKit producer allocates buffers with genuinely exportable backing storage.

Verify that the UIProcess imports the same backing storage.

Verify GTK/GDK presentation and actual Wayland DMA-BUF buffer delivery to Phoc.

Do not introduce a GPU-to-CPU readback followed by a CPU-to-GPU texture upload and label it zero-copy.

GPU composition is allowed. Unnecessary CPU pixel copying is not.

Ensure correct:

- Buffer allocation.
- FourCC and modifiers.
- Plane metadata.
- Pitch and alignment.
- Buffer-pool reuse.
- File descriptor ownership.
- Cross-process EGLImage lifetime.
- Producer completion.
- Consumer release.
- Cache coherency.
- Partial damage.
- Alpha handling.
- Surface resizing.
- WebKit process termination.
- Backgrounding and restoration.

The previous WebKit patch reportedly uses glFinish for producer completion.

Do not leave an unnecessary permanent per-frame GPU synchronization stall in the production hot path.

Where supported, implement the proper asynchronous producer-fence contract and consumer synchronization.

A synchronous completion path may be retained as a bounded correctness fallback where the platform genuinely lacks the required asynchronous mechanism, but it must not conceal unsafe buffer exchange or prevent the performance targets from being met.

Never remove synchronization merely to improve FPS.

Never reuse buffers before the consumer has released them.

Never disable the WebKit sandbox.

Never fake a DRM render node.

Never pretend VGEM is the Mali GPU.

## ACTION 04 — QUALIFY THE MESA COHERENCY IMPLEMENTATION

The previous agent deployed:

`libgallium_dri.so = 98b7bb627798404b90a3e73031cf03a5b8da44cf2f68b7b7b5546ccde2b81578`

Reported changes include:

- BASE_MEM_COHERENT_LOCAL.
- WB_MMAP on the import path.
- panfrost_transfer_cache_sync.
- Conditional shareable render-target allocation.
- Conditional DRM_PRIME_CAP_EXPORT.

Preserve the qualified implementation.

Ensure the authoritative seven-file Mesa diff exists in canonical source control.

Verify that the live library was actually compiled from those authoritative sources.

Do not restore the previous unconditional DMA-BUF export capability regression.

Correct any remaining issues with:

- Kbase import cache policy.
- GPU cache maintenance.
- CPU mapping synchronization.
- Render-target exportability.
- Cross-process buffer reuse.
- EGLImage export and import.
- Format and stride handling.

Run genuine cross-process export/import tests using changing known pixel patterns.

Test full-size launcher surfaces, not just small EGL test textures.

Run thousands of buffer reuse cycles.

Check for corruption, descriptor leaks and allocation growth.

Do not accept an EGL extension string or successful query as actual DMA-BUF qualification.

## ACTION 05 — ELIMINATE ALL HOME GRAPHICS GLITCHES

The owner previously observed:

- Horizontal white blocks.
- Fragmented textures.
- Corrupted application icons.
- Intermittent flashes.
- Rendering corruption limited primarily to Nuxel Home.
- Actual applications rendering correctly.

Determine whether the remaining corruption originates inside the WebKit producer, WebKit UIProcess, GTK presentation, Phoc composition or physical panel scanout.

Compare compositor-side captures with physical visual evidence.

Preserve existing native DECON ownership.

Do not introduce another framebuffer writer.

Correct any remaining buffer-integrity or synchronization defects.

Prioritize:

- Premature buffer reuse.
- Missing release notification.
- Missing GPU producer synchronization.
- Incorrect partial damage.
- Stale buffer age.
- Cache-coherency defects.
- Incorrect modifier handling.
- Invalid texture lifetime.
- Incorrect render-target reuse.

Do not hide corruption by disabling acceleration.

Do not force full-screen repainting on every frame as a permanent substitute for correct damage tracking.

The final Home launcher must remain pixel-perfect under sustained interaction.

## ACTION 06 — FIX PERIODICALLY DISAPPEARING HOME ICONS

NEW CRITICAL OWNER-REPORTED FAILURE:

Every few seconds the application icons on the Home layout disappear for several seconds and subsequently return.

The owner suspects a relationship with the broken five-second screen-off locking functionality.

Treat this as a mandatory production blocker.

The latest offline implementation already addresses identifiable races in display-state observation and delayed lock scheduling.

Continue from those changes.

Inspect the actual production code paths in:

`pwa/nuxel-home/js/app.js`

`pwa/nuxel-home/js/launcher.js`

`pwa/nuxel-home/js/apps.js`

`pwa/nuxel-home/css/style.css`

`pwa/nuxel-home/css/launcher.css`

`pwa/nuxel-home/css/lockscreen.css`

`pwa/nuxel-home/js/lockscreen.js`

The current CSS hides the Home grid when body.display-off is active.

Determine whether the disappearing icons correspond to:

- Stale body.display-off transitions.
- Incorrect lockscreen-active transitions.
- Incorrect nuxel-boot-locked transitions.
- Security-provider reconciliation.
- Periodic display-state publication.
- Stale or overlapping host RPC responses.
- Application registry refreshes.
- Layout reconstruction.
- Visibility toggling.
- WebKit layer invalidation.
- GPU buffer corruption.
- Incorrect partial damage.

Use a lightweight, bounded event timeline that records the relevant state transitions without logging credentials or private content.

When icons disappear, establish whether their DOM elements still exist, whether CSS has hidden them, or whether the underlying pixels are corrupted.

These three cases require different corrections.

Fix the actual responsible component.

Do not remove the security-sensitive CSS rules simply to keep icons visible.

Do not force Home visible while the phone is genuinely locked.

The final behaviour must be:

- Home icons remain continuously visible while the authenticated Home desktop is visible.
- No periodic disappearing/reappearing icons.
- No unexplained Home redraws.
- No accidental lockscreen activation.
- No stale desktop content exposed during genuine locking.
- No recurring visibility-state oscillation.

## ACTION 07 — COMPLETE THE FIVE-SECOND SCREEN-OFF LOCK POLICY

The owner's requirement is:

Turning the screen off does not immediately require authentication.

If the screen remains off for five seconds, the phone locks.

If it wakes before five seconds have elapsed, the delayed lock is cancelled.

After five seconds of actual screen-off time, waking requires the configured pattern authentication or PIN fallback.

Implement this as an authoritative native security policy.

Do not rely exclusively on a WebKit JavaScript timer. Browser timers may be delayed or suspended while the display is off, and the launcher may be covered by another application.

Integrate the policy into the appropriate existing native display/session/security authority.

Use the canonical configuration:

`configs/nuxel/display/screen-timeout.json`

Respect `lock_after_off_ms`.

Use a monotonic clock and explicit display-transition generations.

Start the delay from the confirmed screen-off transition.

Cancel it only when the corresponding genuine wake occurs before expiry.

Persist the authoritative locked state through the existing security provider.

The native security provider remains the authority.

The Home launcher is the presentation layer, not a substitute authentication authority.

Do not introduce competing lock timers that repeatedly lock and unlock each other.

Consolidate or remove redundant lock scheduling where applicable.

Ensure a frontend reload cannot defeat or reset the native security deadline.

Ensure a delayed configuration response cannot schedule a lock after wake.

Ensure the state is correct when Home is not in the foreground.

Test:

- Screen off for less than five seconds, then wake.
- Screen off for longer than five seconds, then wake.
- Wake at the five-second boundary.
- Rapid repeated power-button operations.
- Screen off while editing text.
- Screen off while a native application is active.
- Screen off during video playback.
- Screen off while Home is scrolling.
- Screen off during a WebKit reload.
- Screen off while the security provider is temporarily unavailable.
- Correct pattern unlock.
- Correct PIN fallback.
- Incorrect credential rejection.

Do not introduce any authentication bypass.

## ACTION 08 — ELIMINATE THE RECURRING ONE-SECOND DRAWER LATENCY

NEW OWNER CLARIFICATION:

The approximately one-second choppiness occurs EVERY TIME the application drawer is opened.

This includes repeated openings during the same active session.

Do not treat this exclusively as initial boot or GPU warm-up latency.

The drawer should be reopened, not rebuilt.

Preserve the offline viewport-reflow correction introduced in d1a6c1e.

The current drawer already has a cached node/signature mechanism. Preserve it and ensure no other path defeats it.

Eliminate unnecessary:

- DOM reconstruction.
- Registry refreshes.
- Icon decoding.
- Texture uploads.
- Full-surface repainting.
- Synchronous layout reads.
- Layer destruction and recreation.
- DMA-BUF pool destruction and recreation.
- Repeated shader compilation.
- Widget reconstruction.
- Hidden Home rendering.
- Redundant overlay-change notifications.
- Unnecessary orientation and zoom resets.

Inspect the first 1000 ms of every drawer opening.

Measure actual input-to-visible-frame latency and subsequent frame pacing.

Correlate the opening latency with WebKit main-thread activity, compositor events, GPU scheduling, texture uploads and allocation activity.

Correct the actual recurring lifecycle defect.

Keep reusable resources within a bounded memory budget.

Do not continuously render invisible surfaces.

Do not permanently pin GPU or CPU clocks.

Do not reduce animations or visual quality.

Test at least 100 consecutive drawer openings.

Include immediate close/reopen, reopening after prolonged idle, opening after returning from applications, and opening after screen-off/wake.

The drawer must respond smoothly from the first animation frame.

## ACTION 09 — FINISH AND REBUILD NATIVE DECON POWER HANDLING

Preserve D1 asynchronous GPU synchronization.

Incorporate the source correction in 41cc6c0.

The previously committed PERF18S implementation incorrectly cleared panel_on before the black-frame transaction could be submitted.

It could also lose an outstanding wake request after controller-unblank failure.

The new offline changes correct these defects.

Build and test the actual native implementation.

Verify that:

- Logical requested power is distinct from actual controller power.
- A screen-off request does not invalidate the hardware path required to submit secure black.
- Hardware black retires before controller power-down.
- Old front buffers are released only at the correct time.
- Failed unblank requests remain pending.
- Recovery is bounded.
- Retry timers are not overwritten by ordinary frame scheduling.
- An authorized current-generation frame is required before wake completion.
- No black-only retirement completes secure wake.
- Successful wake resumes ordinary rendering.
- Stale generations cannot expose previous content.

Keep actual physical display state, requested state and secure wake readiness separately observable.

Ensure the native five-second lock policy consumes the correct authoritative state.

Eliminate all remaining brightness EIO and panel transition failures, including correct recovery from legitimate transient hardware errors.

Run the actual backend tests in:

`tests/perf18d/test-native-decon.c`

Do not substitute a standalone duplicated state-machine model for testing the production implementation.

## ACTION 10 — BUILD EVERYTHING NATIVELY ON THE PHONE

Use the native ARM64 build toolchain already present on the S10+.

Use the repository's existing build infrastructure, including:

`tools/s10plus/a67/build-mesa-kbase-wayland.sh`

`tools/s10plus/a67/build-wlroots-kbase-linear.sh`

`tools/s10plus/a67/build-phoc-native.sh`

Use and complete the recovered canonical WebKitGTK build integration.

Build all affected components natively on the device:

- Mesa/Gallium.
- EGL components.
- wlroots.
- Native DECON backend.
- Phoc.
- WebKitGTK.
- JavaScriptCore.
- Applicable GTK integration.
- Native diagnostics.
- Performance workload tools.
- Any affected native display/security component.

Synchronize the authoritative sources before rebuilding.

Do not accidentally build an older commit.

Reuse compatible incremental build outputs.

Avoid unnecessary recompilation of already verified unchanged components.

Resolve compilation errors as they occur.

Use resource-conscious parallelism, storage checks and thermal protection.

Do not install partially built libraries.

Do not mix incompatible runtime generations.

Only rebuild or flash the kernel if an actual verified implementation requirement makes it necessary.

Preserve TWRP and existing recovery baselines.

## ACTION 11 — DEPLOY THE COMPLETE GENERATION LIVE

Use the supported transactional deployment infrastructure in:

`./scripts/`

Including the existing:

`./scripts/nuxel-deploy-live.py`

`./scripts/nuxel-live-install.py`

Inspect their supported arguments and manifests.

Deploy all corrected libraries, binaries, scripts, frontend assets, configurations and services.

Regenerate the canonical release artifacts, GPU manifest and SHA256SUMS.

Use the existing GPU release-asset synchronization tooling.

Make sure the installed release generation corresponds to the newly built source generation.

Verify all artifact hashes and build IDs.

Verify actual live process mappings.

Ensure WebKit processes are loading the newly compiled WebKitGTK and JavaScriptCore libraries, not older system libraries.

Ensure Phoc is loading the newly compiled wlroots and Mesa generation.

Verify the active graphics profile.

Verify that the production launcher loads the new JavaScript assets and service-worker generation.

Do not leave any required correction only in an on-device temporary directory.

Do not bypass the graphics integrity guardian.

Ensure boot bootstrap cannot restore obsolete release binaries.

Maintain a coherent known-good rollback generation.

Temporary rollback for recovery is allowed. Permanent software fallback is not the final solution.

## ACTION 12 — PROVE FULL PRODUCTION DMA-BUF

The production Nuxel Home surface must actually use native DMA-BUF.

Do not merely prove:

- EGL extension availability.
- DMA-BUF export function availability.
- Open Mali file descriptors.
- Open DMA-BUF file descriptors.
- GPU renderer strings.
- Successful standalone EGL tests.
- Compositor-to-panel zero-copy.
- A Level 4 numeric indicator.
- Existence of a proof file.

The existing GPU status implementation can report DMA-BUF PASS based on the presence of a proof file, and Level 4 based on compositor output alone.

Correct this reporting contract.

Require actual production-surface evidence, associated with the current boot, running process identities, runtime generation and successful frame delivery.

Distinguish:

- Hardware client rendering.
- WebProcess-to-UIProcess DMA-BUF.
- UIProcess/GDK-to-compositor DMA-BUF.
- SHM presentation.
- Hardware composition.
- Native DECON scanout.
- Actual CPU-copy-free presentation.
- Asynchronous synchronization.
- End-to-end verified acceleration.

The final status must not promote dmabuf-candidate to verified simply because transport file descriptors exist.

Demonstrate real creation, export, import, Wayland commit, release and reuse of the production buffers.

Verify that the primary launcher path contains no avoidable full-frame CPU pixel copy.

## ACTION 13 — PERMANENT PERFORMANCE QUALIFICATION

Use the existing corrected input harnesses:

`tools/s10plus/a67/nuxel-scroll-workload.c`

`tools/s10plus/a67/nuxel-touch-inject.c`

Qualify the actual real touch and pointer event paths.

Do not bypass the lockscreen to automate tests.

Do not perform destructive actions through automated input.

Measure actual changing visible content.

The previous run reported that the application drawer had no actual scroll overflow. Therefore, a wheel event count alone cannot establish sustained scrolling performance.

Ensure the workload genuinely changes visible content.

Where necessary, use a temporary controlled test fixture with sufficient content while preserving the normal production layout.

Measure:

- First-frame responsiveness.
- First 1000 ms after opening the drawer.
- 0–3 seconds.
- 3–5 seconds.
- 5–10 seconds.
- 10–30 seconds.
- 30–60 seconds.
- Sustained ten-minute interaction.
- Thirty-minute endurance.
- Sixty-minute mixed usage.

Target, for genuinely continuous animation on the 60 Hz panel:

- Sustained 57–60 FPS.
- P50 frame interval approximately 16.7 ms.
- P95 frame interval at most 20 ms.
- P99 frame interval at most 33.4 ms.
- No unexplained active-animation frame gap above 100 ms.
- No more than 5% degradation between comparable early and late interaction windows.
- No recurring one-second opening penalty.
- Zero unexpected fence timeouts.
- Zero failed display commits.
- Zero recurring graphical corruption.
- Zero recurring unexpected software fallback.

These are acceptance targets, not already achieved measurements.

Do not fabricate idle frames.

Do not force static screens to continuously render.

Distinguish compositor completion cadence from actual physical panel timing where appropriate.

Fix every actionable failure and repeat the failing workload.

## ACTION 14 — STREMIO: REAL PARKS AND RECREATION PLAYBACK

The owner specifically requires Stremio playback.

Preserve the restored hardware-kbase Flatpak configuration.

Verify the correct active Mali/EGL environment inside the Stremio sandbox.

Launch the actual Stremio application using the existing authorized application-launch mechanism.

Navigate to Parks and Recreation.

Resume an available episode from the owner's existing authorized streaming sources, preferably at 1080p.

Use the existing graphical remote-control facilities or authorized virtual input where applicable.

Do not stop at the claim that Stremio launches.

Do not stop at the claim that it opens /dev/mali0.

Actually start playback.

Verify:

- Video is visibly playing.
- Playback remains responsive.
- Audio is working.
- Seeking works.
- No recurring white or black frames.
- No repeated playback stalls attributable to graphics.
- No recurring compositor fallback.
- Correct frame presentation.
- Acceptable audio/video synchronization.

Distinguish hardware GPU presentation from hardware video decoding.

Do not claim hardware decoding without actual decoder evidence.

Do not add unauthorized streaming sources or bypass access restrictions.

If an existing account or source requires owner interaction, complete all independent testing and identify that exact remaining physical interaction.

At the end of the successful qualification, leave the requested episode playing if the owner has authorized that session.

## ACTION 15 — REBOOT AND PROVE PERSISTENCE

Do not declare success before reboot qualification.

Complete deployment first.

Preserve build checkpoints before rebooting.

Execute normal reboot cycles using the actual device.

Use the established SSH connection for management.

Use USB SSH if network connectivity becomes unavailable.

Use USB serial recovery only when necessary.

After every relevant reboot, verify:

- Correct physical display.
- Correct lockscreen.
- Normal brightness.
- Correct pattern and PIN authentication.
- Stable Home icons.
- Correct five-second delayed locking.
- Actual WebKit DMA-BUF transport.
- Native DECON.
- Asynchronous producer synchronization.
- Correct loaded graphics libraries.
- Exclusive framebuffer ownership.
- No unintended software fallback.
- Immediate drawer responsiveness.
- Sustained smoothness.
- Existing networking and mobile-stack functionality.

Run the outstanding 100-transition display matrix.

Complete the previously defined reboot qualification of 15 warm reboots and three genuine cold boots, using owner assistance for physical cold-boot and authentication steps where necessary.

Repeat sustained interaction testing after reboot.

Do not accept successful SSH reconnection as successful physical display qualification.

Do not accept telemetry alone as proof that no white screen or visual artifacts exist.

No manual command should be necessary to restore acceleration after a normal reboot.

The final configuration must activate automatically.

## ACTION 16 — PRESERVE THE REST OF NUXEL

Do not break any existing working subsystem.

Preserve:

- Shannon S5000AP mobile networking.
- LTE.
- Native IMS.
- SMS.
- Existing VoLTE functionality.
- Existing telephony audio.
- Wi-Fi.
- Bluetooth.
- Wi-Fi hotspot.
- USB tethering.
- USB SSH.
- Wi-Fi SSH.
- USB serial recovery.
- Remote GUI facilities.
- ABOX.
- USB-C audio.
- 3.5 mm audio.
- Notifications.
- Pattern authentication.
- PIN fallback.
- Application navigation.
- GTK applications.
- Flatpak applications.
- Nuxel Amp.
- Existing required systemd services.

Preserve the approximately 28-second ButterSmooth boot baseline where possible.

Do not introduce Android userspace dependencies.

Do not make unrelated experimental changes to camera, NFC, fingerprint or sensor support.

Do not disable security, thermal protection or essential power management to achieve benchmark results.

## ACTION 17 — FINAL CANONICAL DELIVERY

Every successful change must be committed to the authoritative repository.

No device-only fixes.

No missing WebKit patch.

No undocumented manually installed libraries.

No obsolete release artifacts overwriting the final implementation.

No stale runtime configuration.

Update:

- README.md.
- CHANGELOG.md.
- zc-report.md.
- Graphics architecture documentation.
- WebKit DMA-BUF build documentation.
- Display power-state documentation.
- Lock policy documentation.
- Performance results.
- Release manifests.
- SHA256SUMS.
- Build provenance.
- Known limitations.

Run all applicable regression suites.

Run the new Home display-state and viewport fixtures with Node.

Run the actual native DECON regression tests.

Run the relevant existing JavaScript performance and security tests.

Run release packaging and integrity checks.

Preserve v0.9.40-beta version consistency unless it has already been released and repository policy requires a new version.

Commit and push every intended change to:

`cs/perf18o-persistent-zerocopy`

Update PR #101.

Verify the intended merge base before final promotion.

Do not force-push.

Do not merge an unqualified implementation into main.

## FINAL SUCCESS CONTRACT

The mission is FULL_SUCCESS only when all required conditions are independently supported by evidence:

- WEBKIT_NATIVE_BUILD_COMPLETE = TRUE
- WEBKIT_NATIVE_DMA_BUF = TRUE
- WEBKIT_PRODUCTION_TRANSPORT_VERIFIED = TRUE
- CLIENT_CPU_PIXEL_COPY_ELIMINATED = TRUE
- MESA_COHERENCY_QUALIFIED = TRUE
- HARDWARE_GPU_RENDERING = TRUE
- NATIVE_DECON_ZERO_COPY = TRUE
- ASYNC_PRODUCER_SYNC = TRUE
- HOME_GRAPHICS_GLITCH_FREE = TRUE
- HOME_ICONS_STABLE = TRUE
- NO_RECURRING_ICON_DISAPPEARANCE = TRUE
- DRAWER_FIRST_FRAME_SMOOTH = TRUE
- RECURRING_ONE_SECOND_JANK_ELIMINATED = TRUE
- SUSTAINED_SMOOTHNESS = TRUE
- FIVE_SECOND_SCREEN_OFF_LOCK_CORRECT = TRUE
- SECURE_WAKE_CORRECT = TRUE
- PATTERN_AND_PIN_PRESERVED = TRUE
- NO_WHITE_SCREEN = TRUE
- NO_BLACK_SCREEN_DEADLOCK = TRUE
- STREMIO_PLAYBACK_VERIFIED = TRUE
- PARKS_AND_RECREATION_PLAYING = TRUE
- NATIVE_BUILDS_COMPLETE = TRUE
- ALL_COMPONENTS_DEPLOYED_LIVE = TRUE
- REBOOT_PERSISTENCE = TRUE
- COLD_BOOT_PERSISTENCE = TRUE
- RESOURCE_LIFETIME_STABLE = TRUE
- MOBILE_STACK_PRESERVED = TRUE
- REGRESSION_TESTS_PASS = TRUE
- RELEASE_PROVENANCE_COMPLETE = TRUE
- CANONICAL_SOURCE_COMPLETE = TRUE
- OWNER_VISUAL_ACCEPTANCE = TRUE

Every claim requires actual supporting evidence.

If a condition genuinely requires physical owner interaction, do not fabricate it. Complete every independently executable task first and consolidate the remaining owner interaction into a concise final acceptance procedure.

## EXECUTION ORDERS — BOSSMAN MODE

Do not return another audit.

Do not return another proposed implementation.

Do not stop because WebKit is large.

Do not stop because compilation takes many hours.

Do not waste completed compilation work.

Do not repeat already completed engineering missions.

Do not treat dmabuf-candidate as the finishing line.

Do not treat an EGL extension as the finishing line.

Do not treat hardware acceleration alone as the finishing line.

Do not treat a few seconds of smoothness as the finishing line.

Do not treat a green software status as proof of physical correctness.

The finishing line is the actual physical S10+ running production Nuxel with complete GPU acceleration, genuine WebKit DMA-BUF transport, native asynchronous zero-copy presentation, instant drawer responsiveness, stable icons, flawless locking and persistent visual integrity.

PATCH.

BUILD NATIVELY.

DEPLOY LIVE.

TEST THE ACTUAL PHONE.

FIX EVERY ACTIONABLE FAILURE.

REBOOT.

VERIFY PERSISTENCE.

REPEAT UNTIL QUALIFIED.

NO HALF-FINISHED IMPLEMENTATION.

NO PERMANENT WORKAROUNDS.

NO DISAPPEARING ICONS.

NO ONE-SECOND DRAWER CHOPPINESS.

NO WHITE SCREENS.

NO FAKE ZERO-COPY.

NO REGRESSIONS.

FULL LEVEL 4.

INSTANT BUTTERSMOOTH.

PERSISTENT BUTTERSMOOTH.

PIXEL-PERFECT BUTTERSMOOTH.

NUXEL ZEROCOPY BOSSMAN.

BEGIN EXECUTION IMMEDIATELY.
