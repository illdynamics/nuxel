# NUXEL PERF18V — FINAL BOSS: FATALITY
## OPERATION PERSISTENT BUTTERSMOOTH PENGUIN SMARTPHONE LINUX OS
### FINAL PRODUCTION RELEASE — v0.9.42-beta

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/perf18v-butter-smooth-final`

Existing PR: https://github.com/illdynamics/nuxel/pull/104

Latest offline implementation commit:

`414caa266787714338f35c04ae2e1684c621bae1`

Previous live breakthrough commit:

`92edbff2d7082978de9b1b6da00017e751892957`

Target: Physical Samsung Galaxy S10+ beyond2lte, SM-G975F, Exynos 9820, Mali-G76 MP12, native Fedora 43 ARM64 Nuxel userspace.

Current version: v0.9.41-beta.

Final mandatory version: **v0.9.42-beta**.

---

## MISSION DIRECTIVE

FINISH THE ENTIRE OPERATION.

This is an action mission. Not an audit, research mission, speculative investigation or another premature completion report.

The actual production Nuxel Home surface has now successfully demonstrated:

- 180 DMA-BUF surface commits.
- Zero SHM surface commits.
- Zero unknown surface commits.
- Zero Wayland protocol errors.
- 192/192 native DECON presentations.
- Zero presentation failures.
- Zero fence timeouts.

The early GTK3 GL painting implementation appears to have overcome the final GTK-to-Wayland SHM boundary.

DO NOT unnecessarily restart the enormous WebKitGTK build or repeat completed engineering stages.

Finish integrating, independently qualifying, stabilizing, packaging and releasing the complete implementation.

Build all required native components on the physical Samsung S10+.

Deploy EVERY runtime change to the actual live physical device.

The owner authorizes all necessary repository operations, native compilation, package installation, compatible dependency installation, scoped service restarts, transactional deployment, device testing, approved reboot operations, Git commits, pushes, PR finalization, merging and release operations.

Do not disable security, authentication, permissions, thermal protection, charging protection, sandboxing or recovery safeguards.

Do not stop because of an arbitrary token or time budget.

Continue until all actionable engineering work is completed and all applicable acceptance gates pass.

---

## ACTION 00 — RECONCILE THE NEW BREAKTHROUGH STATE

Read:

- `docs/perf18s/perf18v-live-checkpoint.md`
- `docs/perf18s/perf18v-final-boss-0.9.42.md`
- `docs/perf18s/perf18v-final-boss-continuation.md`
- `docs/perf18s/perf18v-finalization.md`
- `zc-report.md`
- `status.md`
- `wf.md`, if present.

Inspect current local branch, remote branch, main and PR #104.

Integrate the latest offline commit without destroying local uncommitted changes or another agent's active work.

Synchronize the actual current canonical source tree to `/nuxel` on the live phone.

Verify all required files and patches were synchronized.

Do not repeat the stale device-source problem.

Preserve:

- Existing native WebKit build tree.
- Existing staged WebKit/JSC generation.
- Existing wlroots build tree.
- Existing Phoc build artifacts.
- Existing known-good recovery generation.
- Existing rollback directories.

Previous reported state:

- Native WebKitGTK/JSC compilation complete.
- Customized WebKitGTK 2.54.1 deployed.
- wlroots five-patch generation deployed.
- Phoc five-patch generation deployed.
- Six-patch Phoc source now available.
- DMA-BUF v3 protocol active.
- 69 LINEAR formats advertised.
- 3000-cycle cross-process EGL pixel test passed.
- Native DECON presentation active.
- Early GTK3 GL painting candidate live-tested.
- Actual production Home surface emitted 180 DMA-BUF commits, zero SHM.
- WebKit/JSC LFS pointers committed remotely.

Reconcile these facts against the actual installed generation.

Do not treat historical evidence as automatically valid for newly rebuilt binaries.

---

## ACTION 01 — BUILD AND DEPLOY THE FINAL PHOC EVIDENCE IMPLEMENTATION

Immediately complete the native six-patch Phoc build.

Relevant files:

- `tools/s10plus/a67/build-phoc-native.sh`
- `tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-surface-evidence.diff`
- `tools/s10plus/a69-nuxel-zc-present/phoc-integration/nuxel-surface-evidence.h`
- `tools/s10plus/a67/gen-gpu-manifest.py`

The new evidence implementation distinguishes generic compositor drawing and presentation from actual imported DMA-BUF drawing and presentation.

Compile it on the phone using the pinned wlroots generation.

Verify all six patches apply cleanly.

Verify all required native symbols.

Correct any compiler errors, wlroots API incompatibilities, buffer lifecycle mistakes, event-ordering defects or presentation-sequence correlation defects.

Do not weaken the evidence implementation merely to make compilation succeed.

Validate the actual compositor commit lifecycle, including:

- Current client-buffer ownership.
- DMA-BUF import.
- SHM classification.
- Null-buffer unmap.
- Failed import.
- Destroyed buffers.
- Surface destruction.
- Surface ID reuse.
- Process identity.
- Output commit sequence.
- Successful rendering.
- Actual completed output presentation.

The final counters must distinguish:

- DMA-BUF commits.
- SHM commits.
- Unknown commits.
- Imported commits.
- Import failures.
- Generic draws.
- DMA-BUF draws.
- Generic completions.
- DMA-BUF completions.
- Discarded presentations.

Correctly associate a completed presentation with the actual DMA-BUF-backed content drawn into that output commit.

Do not count unrelated compositor output as proof of the Home surface.

Do not infer successful texture rendering merely from the presence of a texture object without validating the relevant rendering path.

Deploy the final Phoc generation transactionally.

Prove the running compositor maps the newly built wlroots and Phoc generation.

Update manifests only after actual binaries have been built.

---

## ACTION 02 — MAKE THE GTK3 BREAKTHROUGH PERMANENT

The successful temporary experiment used:

`NUXEL_GTK3_GL_PAINT=1`

and:

`GDK_GL=gles,always`

before GTK initialization.

The latest offline implementation modifies the actual production host:

`tools/s10plus/a45/nuxel-pwa-host.c`

It now automatically uses early GL painting when a qualified DMA-BUF profile is active.

The unqualified SHM profile remains opt-in.

Software-safe recovery remains protected.

Explicit `NUXEL_GTK3_GL_PAINT=0` remains available for recovery.

Build the actual production a45 Nuxel PWA host natively on the physical phone using the canonical image-builder flags and dependencies.

Do not accidentally build the unrelated GTK4 native launcher.

Stage and deploy the actual executable:

`/usr/lib/nuxel/nuxel-pwa-host`

Establish a permanent canonical build and deployment path for this executable.

Do not leave the successful implementation existing only as a temporary manually installed binary.

Remove temporary qualification-only session edits once the permanent implementation is operational.

Remove temporary trace redirects and diagnostic-only environment overrides.

Ensure the correct production configuration survives reboot naturally.

Verify Home, Settings, app drawer, lockscreen and WebKit content render correctly.

---

## ACTION 03 — COMPLETE INDEPENDENT END-TO-END DMA-BUF QUALIFICATION

Use:

`tools/s10plus/a67/wayland-surface-trace.py`

The client trace already demonstrated 180 DMA-BUF commits and zero SHM.

Repeat the test against the final native Home and Phoc generation.

Identify the actual production Home surface by application identity, client connection, PID, surface object and generation.

Correlate:

1. WebKit internal DMA-BUF export.
2. GTK early GPU-backed painting.
3. Actual Wayland DMA-BUF buffer creation.
4. Actual surface attachment and commit.
5. Compositor import.
6. Compositor GPU rendering.
7. Native DECON output commit.
8. Successful presentation completion.

Require at least 120 actual content-buffer submissions during a representative dynamic workload.

Measure and report any SHM fallback, unknown buffer type, failed import, rendering failure or presentation failure.

Correlate the compositor evidence with the independently identified client surface.

Bind evidence to:

- Current boot ID.
- Current compositor PID and process start time.
- Current client PID and process start time.
- Client connection and surface generation.
- Installed source/binary identity.
- Active renderer and graphics profile.
- Fresh monotonic timestamp.

Ensure stale evidence cannot qualify a newly started process or a different boot.

Do not claim zero CPU copies solely from DMA-BUF descriptor presence or successful buffer submission.

Verify the relevant rendering path does not perform hidden CPU pixel readbacks or SHM conversion.

Unmeasured counters must remain unknown, not falsely reported as zero.

Where GPU composition produces a separate output buffer, describe that accurately. Do not confuse zero CPU copies with universal direct scanout.

Disable verbose tracing before actual performance qualification.

---

## ACTION 04 — PROMOTE THE REAL FULLY ACCELERATED PROFILE

The existing configuration still truthfully reports:

`gpu-rendered-shm-presented`

The following remain unavailable:

- `gpu-rendered-dmabuf-presented`
- `fully-accelerated`

Complete the actual production qualification contract.

Update:

- `configs/nuxel/graphics/graphics-profile.json`
- `tools/s10plus/a45/nuxel-graphics-profile`
- `tools/s10plus/a67/nuxel-gpu-status`
- Corresponding release mirrors.
- Device Management.
- Performance Center.
- Relevant bridge diagnostics.
- Regression tests.
- Image and live payload verifiers.

Existing offline safeguards deliberately cap the runtime graphics level at 3 until genuine client evidence is integrated.

Do not simply remove this cap.

Implement Level 4 based on actual qualified runtime evidence.

The release-image verifier currently includes historical restrictions requiring the SHM profile and rejecting availability of the accelerated profiles.

Replace those obsolete restrictions with an explicit, fail-closed, generation-bound qualification contract.

Do not delete the verification logic or make it pass unconditionally.

Distinguish release-time hardware qualification from current-boot runtime evidence: a fresh installation can select a previously qualified compatible configuration, but current runtime diagnostics must remain pending until current-generation evidence is available.

When actual qualification supports it, promote:

`fully-accelerated`

as the appropriate production profile.

Ensure:

- WebKit remains hardware accelerated.
- GTK3 uses the permanent early-GL implementation.
- GTK4 uses its validated GL renderer where applicable.
- Real application DMA-BUF transport is measured.
- Native DECON presentation is active.
- Recovery falls back safely when the actual GPU path fails.

Never leave the fully accelerated profile configured internally as software rendering.

Test software-safe recovery and restore the qualified accelerated generation.

---

## ACTION 05 — FINISH TRANSACTIONAL DEPLOYMENT RELIABILITY

The latest offline commit changes:

`scripts/nuxel-live-install.py`

It avoids replacing identical installed files, preserving live library inodes, and replaces unnecessary system D-Bus restarts with a system policy reload.

The prior live report documented that nuxel-wayland became inactive after deployment.

Investigate the actual causal relationship between service dependency handling, D-Bus activation and graphical-session lifecycle.

Verify the new behavior on the physical device.

Required:

- No unnecessary system bus restart.
- Correct application of changed system policy.
- Correct session policy activation through the real session bus lifecycle.
- No dropped modem, audio, permissions or bridge services.
- No inactive graphical session after deployment.
- No stale mapped graphics generation.
- No overwritten currently mapped shared library inodes.
- Correct rollback after failed deployment.
- Correct restart and health qualification of the actual graphical session.

Inspect the previous rollback and service health-window fixes.

Run behavior tests rather than only checking source strings.

Ensure all activation-deferred operations are clearly identified and subsequently activated and verified.

Do not report deployment success until the intended runtime changes are active.

---

## ACTION 06 — FIX REMAINING HOME AND LOCKSCREEN PERFORMANCE DEFECTS

Permanently resolve:

- Initial app-drawer stall.
- Repeated app-drawer sluggishness.
- Disappearing application icons.
- Smooth animation followed by periodic choppiness.
- Five-second screen-off or lockscreen races.
- Long-running rendering degradation.
- Unexpected CPU and GPU synchronization stalls.
- Unbounded buffer and descriptor growth.

Use actual production workloads.

Investigate buffer reuse, GTK frame clocks, WebKit frame callbacks, compositor scheduling, native output completion, producer fences, GPU waits, unnecessary redraw and screen-off rendering.

Do not remove required synchronization for the sake of FPS.

Preserve pixel integrity.

Measure:

- Actual display refresh rate.
- Median frame time.
- P95 frame time.
- P99 frame time.
- Maximum frame time.
- Missed frame deadlines.
- Long stalls.
- CPU/GPU usage.
- Memory growth.
- DMA-BUF allocation growth.
- Descriptor growth.

Target stable 60 Hz presentation for ordinary interactive workloads.

Our 218.8 FPS isolated GLES2 result is not the display refresh rate.

Do not present it as actual Home performance.

Ensure the ButterSmooth experience persists rather than merely lasting several seconds.

---

## ACTION 07 — QUALIFY THE ENTIRE APPLICATION ECOSYSTEM

Test every installed launchable application and representative rendering path.

Include:

- Nuxel Home.
- Lockscreen.
- App drawer.
- Settings.
- Quick settings.
- Nuxel Browser.
- Nuxel PWAs.
- Native GTK3 applications.
- Native GTK4 applications.
- WebKitGTK 4.1.
- WebKitGTK 6.0.
- Qt applications where installed.
- EGL/GLES/OpenGL applications.
- Native media players.
- Firefox where installed.
- Flatpak applications.
- Nuxel Amp.
- Performance Center.
- Device Management.
- PenGuru.
- Stremio.

Record the actual toolkit, renderer, GPU usage, buffer transport, compositor import and fallback behavior.

Make proper graphics acceleration and DMA-BUF available wherever technically applicable.

Do not unnecessarily force simple CPU-oriented applications into GPU rendering.

The customized GTK3 WebKitGTK 4.1 build does not automatically qualify GTK4/WebKitGTK 6.0.

Resolve the applicable separate toolkit and runtime compatibility boundaries.

Create a truthful complete application qualification matrix.

Fix every unexpected launch failure, crash, graphics corruption or inappropriate software fallback found during this mission.

---

## ACTION 08 — FINAL STREMIO IMPLEMENTATION

Stremio remains the ultimate real-world application test.

Use its normal Nuxel production launcher.

Inspect the installed application and actual runtime:

- Flatpak application ID.
- Runtime version.
- Architecture.
- GTK version.
- WebKitGTK version.
- libmpv version.
- EGL/GLES libraries.
- Graphics-driver extensions.
- GPU-device permissions.
- Runtime namespace.
- Wayland transport.
- Video decoder.

Use the existing canonical Nuxel Flatpak graphics integration.

Relevant files:

- `services/nuxel-s10/bin/nuxel-flatpak-stremio`
- `tools/s10plus/a67/stage-gpu-egl-flatpak.sh`
- `services/nuxel-bridge/src/flatpak_provider.py`

Ensure the application genuinely uses the Mali-G76 GPU.

Qualify Stremio's UI rendering and actual video presentation separately.

Repair any EGL, graphics-driver, WebKit, GTK4, libmpv or Wayland integration defect.

Build additional runtime-compatible components natively on the phone where required.

Do not rebuild WebKitGTK 6.0 unnecessarily if the existing runtime can already use the correct accelerated path.

Do not inject incompatible host libraries into Flatpak.

Do not disable sandboxing or grant unrestricted host filesystem access as a graphics fix.

Hardware video decoding is a separate capability.

Report the actual decoder selected by the video player.

If hardware decode requires additional safe implementation, complete what is necessary and feasible without breaking the existing MFC safeguards.

Never remove a known-blocking firmware guard merely to claim hardware decoding.

---

## ACTION 09 — THE ULTIMATE PARKS AND RECREATION 1080P TEST

Launch Stremio through the normal Nuxel app drawer.

Use the owner's existing authorized account and lawful content source.

If authentication is required, the owner enters credentials directly.

Never capture, store or expose credentials.

Open Parks and Recreation.

Select a playable episode.

Select 1080p playback.

Start actual video playback on the physical S10+.

Require at least 30 continuous minutes of representative playback.

Measure:

- Actual source resolution.
- Video frame rate.
- Codec.
- Selected decoder.
- Hardware video decoding status.
- GPU renderer.
- Actual video buffer transport.
- DMA-BUF import.
- Dropped video frames.
- Frame timing.
- A/V synchronization.
- CPU/GPU utilization.
- Memory usage.
- GPU memory and buffer usage.
- Descriptor growth.
- Thermal behavior.
- Charging state.
- Buffering events.

Test:

- Pause and resume.
- Seek forward and backward.
- Fullscreen.
- Volume control.
- Home navigation and return.
- Application switching.
- Lock/wake and recovery.
- Reopen Stremio.
- Playback after reboot.

Distinguish network buffering from renderer or decoder overload.

Fix all actionable graphics defects exposed by this test.

If genuine 1080p content is unavailable, state that explicitly rather than passing a lower-resolution test as 1080p.

Do not claim successful playback merely because Stremio launched or mapped `/dev/mali0`.

Real video playback is mandatory.

---

## ACTION 10 — COMPLETE ALL NATIVE BUILDS AND LIVE DEPLOYMENTS

Perform all required native compilation on the Samsung S10+.

Reuse the completed native build trees.

Prefer incremental compilation.

Do not delete the existing massive WebKit build.

Build or rebuild all affected components, including:

- Actual production Nuxel PWA host.
- Six-patch Phoc.
- wlroots where necessary.
- Mesa where necessary.
- WebKitGTK/JSC where necessary.
- GTK3/GTK4 where necessary.
- Flatpak-runtime-compatible graphics components.
- Native diagnostics.
- Supporting native applications.

Verify no conflicting build is running.

Monitor available RAM, swap, storage, battery temperature and thermal zones.

Preserve thermal and charging protection.

Do not overclock.

Every runtime source modification must result in the correct built and installed runtime artifact.

Use the canonical transactional deployment infrastructure.

Verify installed hashes and actual running process mappings.

Do not leave implementation changes existing only in Git or a staging directory.

---

## ACTION 11 — COMPLETE WEBKIT/JSC RELEASE PACKAGING

Both required LFS pointers now exist remotely:

- `release/s10plus/gpu/webkit/libwebkit2gtk-4.1.so.0.24.4`
- `release/s10plus/gpu/webkit/libjavascriptcoregtk-4.1.so.0.11.8`

Their OIDs match the currently recorded native library SHA-256 values.

Verify actual object hydration from a clean checkout.

Execute Git LFS integrity checks.

Confirm GitHub Actions can retrieve the actual binary objects.

If the final implementation changes these libraries, update their exact LFS objects and manifest.

Never confuse committed pointers with available ELF binaries.

The latest offline implementation also adds:

`tools/s10plus/a67/install-webkit-release.py`

and integrates it into:

`images/s10plus/build-phone-rootfs-inside-fedora.sh`

Previously the fresh image builder did not explicitly install the complete customized WebKit/JSC generation.

Test the new helper and fix any defects.

Verify it correctly installs:

- libwebkit2gtk.
- libjavascriptcoregtk.
- Injected bundle.
- WebKitWebProcess.
- WebKitNetworkProcess.
- WebKitGPUProcess.
- All four required SONAME symlinks.

Verify required WebKit runtime data and dependencies are compatible.

Inspect whether later package-installation or bootstrapping operations overwrite the staged customized libraries.

Ensure the final fresh release image actually ships the same qualified WebKit/JSC generation.

Run the canonical GPU image verifier.

Run the canonical live payload verifier.

Verify architecture, hashes, modes, dependency resolution, ELF build IDs and symlinks.

Include all final qualified graphics assets and build receipts.

No release may silently revert to stock WebKitGTK.

---

## ACTION 12 — PRESERVE ALL EXISTING SUBSYSTEMS

Protect and regress all previously working Nuxel functionality:

- Mobile networking.
- Native Shannon modem.
- LTE.
- IMS.
- SMS.
- Previously working telephony.
- Wi-Fi.
- Bluetooth.
- USB networking.
- USB tethering.
- Hotspot.
- SSH.
- Audio output.
- Microphone.
- Headphone routing.
- Charging.
- Battery reporting.
- Touchscreen.
- Rotation.
- Existing sensors.
- Existing camera functionality.
- Existing NFC state.
- Existing fingerprint state.
- Firewall.
- Permissions.
- Notifications.
- D-Bus.
- Flatpak.
- Remote desktop.
- Boot animation.
- Secure lockscreen.

Preserve pattern unlock and PIN fallback.

Do not bypass authentication for automated testing.

Do not falsely classify previously incomplete hardware capabilities as working.

Do not introduce unrelated kernel modifications or require TWRP unless genuinely necessary.

Preserve the established recovery baseline.

---

## ACTION 13 — COMPLETE ALL REGRESSION TESTS

Run the complete applicable test suites.

Include:

- `tests/perf18d`
- `tests/ci/test_rootfs_pip_network.py`
- Existing graphics profile tests.
- Existing Flatpak integration tests.
- Native DECON tests.
- Native producer synchronization tests.
- Wayland surface trace tests.
- Runtime evidence tests.
- Deployment rollback tests.
- New `test_webkit_release_stage.py`.
- Packaging verification tests.
- Secure display ownership tests.
- Display lock watchdog tests.
- JavaScript app drawer tests.
- JavaScript registry tests.
- JavaScript display race tests.

Run JavaScript tests correctly and individually where necessary.

Use actual command exit statuses.

Use pipefail wherever pipelines might conceal a build or test failure.

Do not accept passing source-string assertions as the only evidence for runtime behavior.

Add missing behavioral tests.

Fix all regressions.

Rerun the affected tests and full applicable suite.

Record actual test counts and failures.

---

## ACTION 14 — COMPLETE 100 LOCK/WAKE/UNLOCK TRANSITIONS

Perform 100 meaningful representative display and authentication transitions.

Include:

- Screen off/on.
- Lock/wake.
- Pattern unlock.
- PIN fallback.
- Rapid wake.
- Delayed wake.
- Repeated drawer opening.
- Application switching.
- Idle timeout.
- Media playback transitions.
- Orientation changes where applicable.

Use automation for legitimate test operations.

Request owner interaction only for actual authentication or physical confirmation that cannot be automated securely.

Record the result of every transition.

Require:

- No black screen.
- No white screen.
- No frozen frame.
- No stale lockscreen.
- No exposed unauthorized content.
- No missing icons.
- No failed display ownership transitions.
- No unintended graphics fallback.
- No GPU faults.
- No unexpected compositor restarts.

Fix the cause of failures and repeat the affected matrix.

---

## ACTION 15 — ONE-HOUR ENDURANCE QUALIFICATION

Run at least one full hour of representative production use.

Include Home, drawer animations, scrolling, Settings, browser, WebApps, native apps, Flatpak, media, application switching and idle periods.

Monitor:

- Frame pacing.
- CPU usage.
- GPU usage.
- GPU frequencies.
- RAM.
- DMA-BUF allocations.
- File descriptors.
- Process counts.
- Buffer releases.
- Compositor import counters.
- Native presentation counters.
- Fence timeouts.
- GPU faults.
- Thermal behavior.
- Battery temperature and charging.

Compare beginning, middle and end.

Reject:

- Monotonic resource growth.
- Recurring choppiness.
- Periodic long stalls.
- Buffer starvation.
- Renderer crash.
- Compositor crash.
- GPU reset.
- Unexpected SHM fallback in qualified surfaces.
- Display ownership conflicts.
- Broken authentication.

Fix the actual cause.

Repeat endurance testing after material runtime changes.

---

## ACTION 16 — WARM AND COLD BOOT PERSISTENCE

Perform at least three warm reboots and two owner-approved cold boots.

After every boot prove:

- Correct installed version.
- Correct source/binary generation.
- Correct installed hashes.
- Correct WebKit/JSC process mappings.
- Permanent early GTK3 GL painting.
- Actual client DMA-BUF submission.
- Correct compositor import.
- Correct native DECON presentation.
- Sole framebuffer ownership.
- Fully accelerated profile operation where qualified.
- Correct lockscreen.
- Correct secure unlock.
- Working Home and app drawer.
- Working essential system services.

Collect fresh evidence for every boot.

Do not reuse stale runtime proof.

Verify no startup bootstrap overwrites the newly qualified graphics stack.

Preserve the previous approximately 28-second usable boot baseline where possible.

Distinguish usable GUI boot time from complete SSH/service readiness.

Report genuine boot regressions.

---

## ACTION 17 — FINAL DIAGNOSTICS AND BENCHMARKS

Make Device Management and Performance Center accurately report:

- GPU renderer.
- Actual GPU acceleration.
- Active Mesa generation.
- EGL/OpenGL ES versions.
- WebKitGTK generation.
- Client buffer transport.
- Actual DMA-BUF import.
- GPU composition.
- Native DECON presentation.
- CPU copy status.
- Direct scanout versus composition.
- Active graphics profile.
- Fallback reason.
- Frame pacing.
- Hardware video decoder status.

Do not report unsupported or unknown capabilities as active.

Keep diagnostics bounded and lightweight.

Retain the historical 218.8 FPS raw GLES2 result with its correct workload description.

Run comparable native graphics benchmarks where available.

Use GLMark2 ES2 Wayland or an equivalent standardized native Linux workload.

If a legitimate compatible ARM64 GFXBench implementation is available, additionally run T-Rex 1080p Offscreen and Manhattan.

Do not waste this mission trying to port an unavailable proprietary benchmark.

Do not compare GLMark2 scores or isolated GLES2 results directly against GFXBench FPS.

Persistent production performance remains the primary acceptance target.

---

## ACTION 18 — RELEASE WORKFLOW REPAIR AND FINAL IMAGE

Inspect the previous release workflow failures, including `wf.md` if available.

The earlier rootfs pip DNS issue has an offline wheel-resolution and hash-locked no-index implementation.

Verify the actual workflow behavior.

Do not claim the problem is solved merely because the corresponding static tests pass.

Build and verify the complete release image from a clean source checkout.

Ensure:

- All LFS objects hydrate.
- Every required asset exists.
- The six-patch Phoc generation is included.
- The final Home host is included.
- Customized WebKit/JSC is included.
- All libraries match the qualified generation.
- All source pins and patches are recorded.
- All required manifest hashes match.
- No ignored local binary is required.
- No stock graphics library shadows the customized implementation.
- No historical SHM-only rule prevents a legitimately qualified accelerated profile.

Repair all actionable release blockers.

Do not bypass tests or reduce required image content to make CI green.

---

## ACTION 19 — VERSION BUMP AND PRODUCTION ACCEPTANCE

Only after all applicable engineering and physical acceptance gates pass:

Version-bump the entire project to:

**v0.9.42-beta**

Update every canonical version location.

Include:

- VERSION.
- Home/status-bar version.
- Bridge version.
- Package versions.
- Device APKBUILD files.
- Application manifests.
- Relevant service-worker versions.
- Release metadata.
- OTA metadata.
- Other existing version-lockstep files.

Do not blindly replace historical version references.

Update all relevant documentation:

- README.
- CHANGELOG.
- status.md.
- zc-report.md.
- Graphics architecture documentation.
- Hardware capability matrices.
- Deployment documentation.
- Build documentation.
- Release notes.
- Actual performance results.
- Actual Stremio playback results.
- Remaining unrelated hardware limitations.

Deploy the final versioned generation to the actual live phone.

Verify it reports v0.9.42-beta.

Reconfirm installed hashes, process identity, production rendering and essential services.

Mandatory final acceptance:

- [ ] Native GPU acceleration.
- [ ] WebKit internal DMA-BUF.
- [ ] Actual GTK-to-Wayland DMA-BUF.
- [ ] Independent compositor import evidence.
- [ ] Correlated DMA-BUF rendering and presentation completion.
- [ ] Fully accelerated production profile.
- [ ] Persistent smooth Home and app drawer.
- [ ] No disappearing icons.
- [ ] No recurring unexplained rendering stalls.
- [ ] All installed application classes qualified where applicable.
- [ ] Stremio GPU acceleration.
- [ ] Actual Parks and Recreation 1080p playback.
- [ ] At least 30 minutes playback qualification.
- [ ] 100-transition matrix.
- [ ] One-hour endurance.
- [ ] Three warm reboots.
- [ ] Two cold boots.
- [ ] Secure authentication preserved.
- [ ] Existing working networking and audio preserved.
- [ ] Native builds and deployed runtime artifacts reconciled.
- [ ] Regression suites passed.
- [ ] Transactional deployment and rollback verified.
- [ ] Complete WebKit/JSC LFS hydration.
- [ ] Complete fresh release image.
- [ ] Documentation updated.
- [ ] v0.9.42-beta live on physical phone.
- [ ] Applicable CI checks green.

No false passes.

No partial-success report disguised as complete success.

---

## ACTION 20 — FINALIZE PR #104, MERGE AND RELEASE

Complete the final repository delivery.

1. Reconcile current main with the feature branch.
2. Resolve conflicts without losing any qualified implementation.
3. Rebuild and redeploy affected runtime changes.
4. Requalify material changes introduced during reconciliation.
5. Stage all intentional changes.
6. Verify all required Git LFS objects.
7. Exclude credentials, private logs, personal media and scratch artifacts.
8. Commit the complete qualified implementation.
9. Push to `cs/perf18v-butter-smooth-final`.
10. Update existing PR #104.
11. Verify all acceptance gates.
12. Mark PR #104 ready for review.
13. Merge PR #104 to main.
14. Execute or monitor the canonical release workflow.
15. Verify creation of v0.9.42-beta on the correct qualified release commit.
16. Verify the actual published GitHub release.
17. Verify published archives and checksums.
18. Verify the complete customized graphics generation is contained in the published image.
19. Verify the correct latest-release designation according to the existing project workflow.

Do not create a competing PR unnecessarily.

Do not force-push main.

Do not prematurely create a conflicting release tag.

Do not claim release success until release assets are actually published and verified.

The final physically deployed phone and final repository must agree.

---

## FINAL MISSION REPORT

Provide actual measured results only.

Include:

- Final installed version.
- Final qualified source commit.
- Final merge commit.
- Final release URL.
- Final graphics profile.
- Actual WebKit internal DMA-BUF evidence.
- Actual GTK-to-Wayland DMA-BUF evidence.
- Actual compositor import and presentation evidence.
- Home and app-drawer frame timings.
- Memory and descriptor stability.
- Application qualification matrix.
- Actual Stremio renderer and decoder.
- Parks and Recreation 1080p playback results.
- 100-transition matrix results.
- One-hour endurance results.
- Warm and cold boot results.
- Regression test results.
- Thermal and charging results.
- Release verification results.
- Recovery and rollback status.

If an unavoidable owner interaction remains, complete every other actionable engineering task and identify precisely the remaining physical interaction.

Do not use owner interaction as an excuse to stop engineering implementation.

ONE MISSION.

ONE FINAL QUALIFIED GRAPHICS GENERATION.

NATIVE HARDWARE ACCELERATION.

REAL APPLICATION-LEVEL DMA-BUF.

PERSISTENT BUTTERSMOOTH PERFORMANCE.

BUILD ON THE PHONE.

DEPLOY ON THE PHONE.

TEST ON THE PHONE.

FINISH THE STREMIO TEST.

RELEASE v0.9.42-beta.

FINAL BOSS: FATALITY.

GO. ACTION ONLY.
