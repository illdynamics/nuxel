# NUXEL PERF18W — OPERATION BUTTERSMOOTH IMMORTAL
## FINAL LEVEL 4 PRODUCTION QUALIFICATION
### NATIVE HARDWARE ACCELERATION — ZERO-COPY — DMA-BUF — PERSISTENCE — STREMIO
### v0.9.42-beta FINAL RELEASE

Repository: https://github.com/illdynamics/nuxel

Feature branch: `cs/perf18w-buttersmooth-final-qualification`

Existing PR: https://github.com/illdynamics/nuxel/pull/108

Base main: `0bf90ababc932ba5b31b5020153fdefb201be751`

Latest offline implementation: `64f1d71de3edb68bed222b20c667d24e456466d1`

Target: Physical Samsung Galaxy S10+ beyond2lte, SM-G975F, Exynos 9820, Mali-G76 MP12, native Fedora 43 ARM64 Nuxel userspace, Samsung Linux 4.14.253.

Final version: **v0.9.42-beta**

---

## ABSOLUTE MISSION DIRECTIVE

FINISH THE ENTIRE PERSISTENT BUTTERSMOOTH GRAPHICS OPERATION.

This is an action, implementation, compilation, deployment, repair, physical qualification and release mission.

Not another audit.

Not another speculative research mission.

Not another incomplete final report.

All four architectural levels are already implemented and the primary Home graphics path has demonstrated actual DMA-BUF operation on the physical phone.

Your job is to make the entire implementation persistent, reliable, correctly measured, production-qualified and successfully released.

The owner authorizes necessary repository operations, native compilation, package installation, compatible dependencies, controlled service restarts, transactional deployment, device testing, approved reboot operations, Git commits, pushes, PR finalization, merging and release operations.

Preserve security, authentication, thermal protection, charging protection, sandboxing, permissions and established recovery mechanisms.

All required native builds must be performed on the physical Samsung S10+.

Every changed runtime component must be actually built where necessary and deployed to the live physical phone.

Do not stop after modifying repository source code.

Do not unnecessarily rebuild components that are already compiled, compatible and verified.

Do not stop because of an arbitrary token budget.

Preserve durable execution checkpoints.

Continue until all actionable engineering work is completed and all applicable acceptance gates pass.

---

## ACTION 00 — RECONCILE THE COMPLETE CURRENT STATE

Immediately read:

- `docs/perf18s/perf18w-final-qualification.md`
- `docs/perf18s/perf18v-live-checkpoint.md`
- `docs/perf18s/perf18v-final-boss-0.9.42.md`
- `docs/perf18s/perf18v-final-boss-continuation.md`
- `status.md`
- `zc-report.md`
- `wf.md`, if present.

Inspect current main, feature branch, PR #108, installed live version, native build directories and actual installed graphics generation.

Synchronize the complete canonical source tree to the phone's `/nuxel` directory.

Preserve all known-good rollback generations and native build artifacts.

Preserve the newly merged Nuxel Book Player implementation and any other newer main changes.

Do not overwrite another agent's uncommitted changes or active native build.

Previous physically reported qualification:

- Native Mali-G76 hardware rendering operational.
- Phoc/wlroots GPU composition operational.
- Native DECON zero-copy output operational.
- Customized WebKitGTK 2.54.1 and JavaScriptCore deployed.
- Internal WebKit DMA-BUF exchange verified.
- GTK3 early-GL painting permanently implemented.
- Actual Home DMA-BUF content submissions verified.
- Independent compositor DMA-BUF imports and presentation completions verified.
- Fully accelerated profile enabled.
- Three warm reboots passed.
- 1,660 Home DMA-BUF commits across three reboot tests.
- Zero SHM commits in those tests.
- 3,000 cross-process pixel-coherence cycles passed.
- 107 prior mission-listed regression tests and 4 JavaScript tests passed.

Treat this as historical evidence for the previous native generation.

Do not redo completed engineering unnecessarily.

Do not assume historical evidence proves newly modified binaries.

---

## ACTION 01 — BUILD THE FINAL SCHEMA-2 PHOC EVIDENCE IMPLEMENTATION

The new PERF18W offline implementation modifies:

`tools/s10plus/a69-nuxel-zc-present/phoc-integration/nuxel-surface-evidence.h`

and:

`tools/s10plus/a67/nuxel-gpu-status`

The compositor now records exact compositor and client process start ticks, actual Home XDG toplevel identity, current imported DMA-BUF backing and explicit rendering/presentation counters.

The diagnostic reader now requires schema 2.

Compile the complete updated Phoc implementation natively against the correct pinned wlroots generation.

Relevant builder:

`tools/s10plus/a67/build-phoc-native.sh`

Verify all six patches apply cleanly.

Verify the XDG toplevel API against the pinned wlroots 0.19.3 headers.

Correct any compiler errors or ABI/API incompatibilities without weakening the evidence contract.

Preserve the existing renderer and native DECON output implementation.

Verify:

- Correct process start tick parsing.
- Exact compositor identity.
- Exact native Home client identity.
- Actual XDG toplevel identity.
- Current DMA-BUF backing.
- Correct null-buffer/unmap handling.
- Correct imported-buffer lifecycle.
- Correct surface destruction.
- Correct output commit sequence.
- Correct presentation completion.
- No false qualification from unrelated surfaces.
- No generic-counter substitution.
- No stale or reused PID qualification.
- No cross-boot evidence reuse.
- No false qualification after software fallback.

Deploy the newly compiled Phoc binary and schema-2 diagnostic helper together as a coherent transaction.

The committed release Phoc binary still represents the previous schema-1 generation.

Do not merely relabel its provenance.

Build the real replacement, stage it, verify its ELF identity and regenerate the GPU manifest and SHA256SUMS based on actual new bytes.

A temporary diagnostic downgrade to Level 3 before schema-2 evidence becomes available is intentional.

Restore genuine Level 4 through successful native deployment and runtime proof, not by weakening the reader.

---

## ACTION 02 — VERIFY THE COMPLETE FOUR-LEVEL GRAPHICS PATH

Prove each boundary separately on the actual production Home surface:

1. Native Mali-G76 hardware rendering.
2. Customized WebKitGTK internal DMA-BUF export/import.
3. GTK3 GPU-backed window painting.
4. Actual Wayland DMA-BUF buffer creation.
5. Actual surface attachment and commit.
6. Compositor import.
7. GPU composition.
8. Native DECON DMA-BUF output.
9. Actual presentation completion.

Use:

`tools/s10plus/a67/wayland-surface-trace.py`

Capture an isolated client trace from the identified Home connection.

Correlate it with compositor schema-2 evidence.

For representative dynamic qualification windows require at least 120 actual content-buffer submissions, zero unexpected SHM or unknown content commits, and zero import failures.

Prove actual presentation completion.

Inspect:

- Buffer allocation and reuse.
- CPU readback paths.
- Cairo fallback paths.
- EGL image import.
- Wayland WSI.
- Producer and consumer synchronization.
- DMA-BUF buffer release.
- GPU memory coherence.
- Native output completion.

Current `cpu_readbacks` and `buffer_releases` telemetry is null.

Implement the necessary bounded instrumentation to measure relevant graphics-copy and buffer-lifetime behavior.

Do not report null or unknown counters as zero.

Do not infer no CPU copies solely from DMA-BUF descriptor existence.

Prove that the qualified production path avoids CPU pixel-copy presentation and unexpected readbacks.

GPU composition and GPU-to-GPU operations remain legitimate.

Do not misrepresent zero CPU copies as universal direct scanout or the complete absence of CPU activity.

Keep legitimate SHM compatibility for applications that require it.

The objective is zero unnecessary CPU pixel copying wherever the hardware-accelerated path is applicable.

---

## ACTION 03 — COMPLETE PRODUCTION PROFILE AND DIAGNOSTICS

Preserve the existing default:

`fully-accelerated`

Do not revert it unnecessarily.

Verify:

- `gpu-rendered-dmabuf-presented` available and measured.
- `fully-accelerated` available and measured.
- Permanent early GTK3 GL painting.
- Correct WebKit hardware rendering.
- Correct Mali-G76 Panfrost renderer.
- Correct Kbase EGL environment.
- DMA-BUF v3 advertisement.
- Native DECON output.
- Fresh schema-2 surface evidence.
- Same compositor identity across rendering and display telemetry.

Relevant files:

- `configs/nuxel/graphics/graphics-profile.json`
- `tools/s10plus/a45/nuxel-graphics-profile`
- `tools/s10plus/a45/nuxel-pwa-host.c`
- `tools/s10plus/a67/nuxel-gpu-status`

Verify the actual CLI and bridge API.

Verify Device Management and Performance Center display the real runtime state.

If the sandboxed bridge cannot access required read-only process evidence, fix the narrow telemetry-access issue securely.

Do not grant unrestricted process or filesystem access.

Do not spoof evidence.

Do not permit an unrelated client's surface to qualify Home.

Preserve software-safe recovery.

Verify fallback selection and restoration of the qualified accelerated generation.

Distinguish graphics acceleration, DMA-BUF transport, GPU composition, CPU-copy status, display presentation and hardware video decoding.

---

## ACTION 04 — PERMANENT BUTTERSMOOTH PERFORMANCE

Finish every outstanding actual performance defect:

- Initial app-drawer opening stall.
- Repeated app-drawer choppiness.
- Disappearing application icons.
- Smooth animation followed by periodic sluggishness.
- Five-second screen-off or lockscreen races.
- Unexpected rendering stalls.
- Unbounded buffer allocation.
- Increasing DMA-BUF descriptor consumption.
- Unbounded GPU memory usage.
- Redundant drawing.
- Unnecessary display-off rendering.

Use the actual production UI.

Measure the real refresh rate and frame pacing.

For 60 Hz operation, target approximately 16.67 ms frame deadlines.

Collect median, P95, P99 and maximum frame time, missed deadlines and long-stall counts.

Compare identical workloads before and after the fixes.

Inspect GTK frame clocks, WebKit rendering callbacks, Mesa buffer reuse, fences, compositor scheduling and native output completion.

Investigate the customized WebKit `glFinish()` fallback where it introduces measurable synchronization stalls.

Never remove required synchronization merely to increase FPS.

Preserve pixel integrity.

The historical 218.8 FPS GLES2 benchmark is not Home refresh rate.

Do not confuse isolated GPU throughput with actual presentation performance.

No unexplained recurring stalls or progressive deterioration may be accepted as ButterSmooth.

---

## ACTION 05 — QUALIFY EVERY INSTALLED APPLICATION

Create a complete application inventory.

Exercise every installed launchable application and identify its actual rendering class.

Include:

- Home, lockscreen and app drawer.
- Settings and quick settings.
- Nuxel web applications.
- GTK3 applications.
- GTK4 applications.
- WebKitGTK 4.1.
- WebKitGTK 6.0.
- Native Browser.
- Nuxel Amp.
- Nuxel Book Player.
- Performance Center.
- Device Management.
- PenGuru.
- Flatpak applications.
- Firefox, Electron and Qt applications where installed.
- Stremio.

Record for each:

- Application identity.
- Toolkit/runtime.
- Graphics renderer.
- Hardware acceleration.
- Buffer transport.
- Compositor import.
- Actual presentation.
- Fallback reason.
- Stability.
- Test result.

Fix unexpected GPU or DMA-BUF fallbacks wherever technically applicable.

Do not assume all applications share the customized GTK3 WebKitGTK implementation.

Do not globally force inappropriate renderer settings into CPU-only applications.

Do not remove working software recovery paths merely to achieve a misleading 100% metric.

Existing Flatpak software policies must be individually requalified before promotion.

---

## ACTION 06 — COMPLETE STREMIO NATIVE GRAPHICS INTEGRATION

Stremio is the ultimate production application test.

Use the normal Nuxel app-drawer launcher.

Relevant infrastructure:

- `services/nuxel-s10/bin/nuxel-flatpak-stremio`
- `services/nuxel-bridge/src/flatpak_provider.py`
- `tools/s10plus/a67/stage-gpu-egl-flatpak.sh`

The latest offline change implements actual atomic per-file Flatpak vendor replacement.

Stop consuming applications before replacing their graphics generation.

Stage the correct manifest-qualified Mesa/EGL vendor files.

Verify both direct and bridge launch paths.

Inspect the actual installed Stremio runtime:

- Flatpak application ID.
- ARM64 architecture.
- GTK4.
- WebKitGTK 6.0 where applicable.
- libmpv.
- Runtime Mesa/EGL dependencies.
- Graphics-driver extensions.
- GPU-device permissions.
- Actual Wayland surfaces.
- Actual video decoder.

Resolve runtime ABI incompatibilities, missing libraries, inappropriate VGEM selection, EGL failures, software rendering, crashes and blank windows.

Build runtime-compatible components natively on the phone where required.

Do not inject incompatible host GTK3 WebKitGTK libraries into GTK4/WebKit6 applications.

Do not disable Flatpak sandboxing.

Do not grant unrestricted host filesystem access as a graphics fix.

Qualify Stremio's UI and video surfaces separately.

Ensure actual Mali-G76 hardware rendering.

Ensure DMA-BUF presentation wherever applicable.

Verify real video presentation rather than relying on an open `/dev/mali0` descriptor.

Hardware video decoding is separate from GPU graphics acceleration.

Inspect the Exynos MFC firmware and driver situation.

The current decoder is reported as `BLOCKED_GUARDED`.

Never bypass the existing guard without establishing a safe and valid firmware/driver path.

If hardware decode remains unavailable but smooth 1080p playback is achievable through software decoding and GPU presentation, report that distinction accurately.

---

## ACTION 07 — COMPLETE ALL NATIVE BUILDS AND LIVE DEPLOYMENTS

Perform all necessary compilation on the actual physical S10+.

Reuse existing completed build trees.

Do not delete the enormous completed WebKit build.

Prefer incremental compilation.

Rebuild affected components as required:

- Phoc.
- wlroots.
- Mesa/Panfrost.
- WebKitGTK.
- JavaScriptCore.
- GTK3/GTK4.
- Flatpak-compatible graphics runtime components.
- Nuxel native application hosts.
- Supporting diagnostics.

Monitor available RAM, swap, storage, battery temperature and thermal zones.

Do not overclock or disable protections.

Verify no conflicting native build is running.

Use the canonical transactional deployment infrastructure:

- `scripts/nuxel-deploy-live.py`
- `scripts/nuxel-live-install.py`
- `tools/s10plus/a43/package-live.py`
- `tools/s10plus/a43/verify-live.py`
- `tools/s10plus/a67/gen-gpu-manifest.py`
- `tools/s10plus/a67/sync-gpu-release-assets.sh`

Every runtime source modification must correspond to the correct installed runtime artifact.

Verify installed hashes and actual process mappings.

Preserve known-good rollback.

Verify D-Bus reload behavior, service recovery and graphical-session activation.

Do not leave `nuxel-wayland` inactive following deployment.

Do not truncate mapped libraries.

Do not perform unnecessary kernel flashing.

Use established owner-approved recovery procedures if kernel changes become genuinely indispensable.

---

## ACTION 08 — REGRESSION PROTECTION

Preserve all previously working Nuxel functionality:

- Native Shannon mobile networking.
- LTE, IMS and SMS.
- Previously working telephony.
- Wi-Fi.
- Bluetooth.
- USB networking.
- Hotspot.
- USB tethering.
- SSH.
- Audio output and microphone.
- Headphone routing.
- Charging and battery reporting.
- Touchscreen.
- Rotation.
- Existing sensors and hardware support.
- Firewall and permissions.
- Notifications.
- D-Bus.
- Flatpak.
- Remote desktop.
- Boot animation.
- Nuxel Book Player.
- Nuxel Amp.
- Secure lockscreen.

Preserve pattern unlock and PIN fallback.

Never bypass authentication for automated testing.

Do not falsely promote previously incomplete unrelated hardware features.

Run:

- Complete `tests/perf18d`.
- `tests/pwnage50000/test_graphics_profile.py`
- Relevant `tests/pwnage60000` graphics and manifest tests.
- `tests/pwnage85000/test_flatpak_launch_perf.py`
- `tests/pwnage90000/test_release_assets.py`
- `tests/ci/test_rootfs_pip_network.py`
- All relevant deployment, rollback, boot and display ownership tests.
- All relevant JavaScript UI tests.

Run JavaScript tests correctly, individually or through the canonical runner.

Check actual exit statuses.

Use pipefail where necessary.

Repair actionable failures.

Do not weaken assertions merely to produce green test output.

Record unrelated pre-existing failures separately and demonstrate they were not introduced by this mission.

---

## ACTION 09 — 100 SECURE LOCK/WAKE/UNLOCK TRANSITIONS

Perform 100 meaningful representative transitions.

Include:

- Screen off/on.
- Lock/wake.
- Pattern unlock.
- PIN fallback.
- Rapid wake.
- Delayed wake.
- Display timeout.
- Application switching.
- Repeated drawer opening.
- Media playback transitions.
- Orientation changes where supported.

Automate legitimate transitions wherever possible.

Use the owner only for genuine authentication or physical confirmation.

Do not bypass security.

Record every result.

Require no unexpected black or white screens, frozen frames, lost ownership, exposed unauthorized content, missing icons, compositor crashes or unexpected graphics fallback.

After every relevant transition verify the qualified graphics path resumes correctly.

Fix failures and repeat affected qualification.

---

## ACTION 10 — ONE-HOUR ENDURANCE QUALIFICATION

Run at least one full hour of representative production use.

Include Home, drawer animations, scrolling, Settings, web applications, native apps, Flatpak, media, app switching and idle intervals.

Monitor:

- Frame pacing.
- CPU/GPU usage and frequencies.
- RAM.
- GPU memory.
- DMA-BUF allocations.
- Buffer reuse and releases.
- Open file descriptors.
- Process counts.
- CPU readbacks.
- Compositor imports.
- Presentation completions.
- Fence failures.
- GPU faults.
- Thermal zones.
- Battery and charging state.

Use bounded instrumentation.

Do not leave verbose Wayland tracing enabled during performance testing.

Compare beginning, middle and end of the run.

Reject progressively increasing resource usage, recurring choppiness, unexplained stalls, buffer starvation, crashes, GPU resets and persistent unexpected fallback.

Correct the actual cause.

Repeat endurance testing after material runtime changes.

---

## ACTION 11 — FINAL WARM AND COLD BOOT PERSISTENCE

The previous generation passed three warm reboots.

The new schema-2 generation must also be qualified.

Perform:

- Three successful warm reboots.
- Two owner-approved cold boots.

After every reboot verify:

- Correct v0.9.42-beta version.
- Correct binary generation.
- Correct installed hashes.
- Correct WebKit/JSC mappings.
- Correct Phoc build identity.
- Permanent GTK3 early-GL.
- Mali-G76 hardware rendering.
- Actual Home DMA-BUF content submission.
- Fresh schema-2 evidence.
- Successful compositor import.
- Native DECON output.
- Fully accelerated runtime Level 4.
- Secure lockscreen and unlock.
- Essential services.
- Working networking and audio.

Do not reuse stale runtime proof.

Verify no startup bootstrap overwrites the newly qualified graphics stack.

Preserve the previous approximately 28-second usable GUI boot baseline where possible.

Distinguish GUI readiness from USB gadget SSH availability.

Record actual timing.

---

## ACTION 12 — REPAIR AND COMPLETE THE RELEASE WORKFLOW

The latest main release run failed:

https://github.com/illdynamics/nuxel/actions/runs/47801115539

Four version-lockstep fields were wrong.

The offline changes already correct:

- `pwa/launcher/meson.build`
- `shell/nuxel-home-native/meson.build`
- `shell/nuxel-shell/meson.build`
- Home metainfo release entry.

The workflow now resolves its selected release revision before running preflight checks.

Verify the actual checkout identity.

Do not rerun an old failing commit and claim that the source corrections were tested.

Verify from a clean checkout:

- Git LFS objects hydrate successfully.
- Actual WebKitGTK ELF exists.
- Actual JavaScriptCore ELF exists.
- Both match the canonical manifest.
- All required WebKit process binaries and injected bundles exist.
- Required SONAME symlinks resolve.
- Final native Phoc schema-2 binary exists.
- Final Phoc source and build provenance match the actual compiled generation.
- Canonical GPU source and release copies match.
- No LFS pointers are installed as libraries.
- Full release image includes the customized graphics stack.
- Live payload includes all required runtime components.
- Bootstrapping cannot restore obsolete GPU libraries.

Run the fresh-rootfs WebKit staging implementation:

`tools/s10plus/a67/install-webkit-release.py`

Verify the complete release image and live payload using canonical tools.

Repair all actual release workflow failures.

No bypassing checks.

No reducing image content to achieve green CI.

---

## ACTION 13 — FINAL VERSION LOCKSTEP

The project already declares v0.9.42-beta.

Keep the requested target:

**v0.9.42-beta**

Ensure all remaining canonical version locations agree.

Do not bump again unnecessarily.

Check whether the requested tag/release has been created by any concurrent main integration before publication.

Never overwrite or force-retag an existing published release.

Update:

- VERSION and package versions.
- Home and bridge versions.
- Application manifests.
- Meson project versions.
- Device APKBUILD files.
- Home metainfo.
- OTA metadata.
- Service-worker versions where necessary.
- README.
- CHANGELOG.
- status.md.
- zc-report.md.
- Graphics architecture documentation.
- Build and deployment instructions.
- Actual measured qualification results.
- Release notes.

Remove duplicated or misleading current-status documentation while preserving legitimate history.

Document the exact limitations of unmeasured or unsupported features.

Deploy the final qualified versioned generation to the actual live phone.

---

## ACTION 14 — THE ULTIMATE FINAL STREMIO PLAYBACK TEST

This is the final live acceptance event of the entire mission.

After integration, stability, power transitions and reboot qualification, launch Stremio on the physical S10+ through the normal Nuxel application drawer.

Use the owner's existing authorized account and lawful content source.

If authentication is required, the owner enters credentials directly.

Never capture, expose or store account credentials.

Open Parks and Recreation.

Select a playable episode.

Select actual 1080p playback.

Start playback on the real device.

Physically confirm moving video and audible sound.

Run at least 30 continuous minutes of playback.

Measure:

- Actual video resolution.
- Codec.
- Source frame rate.
- Selected decoder.
- Hardware decoder status.
- Actual Mali-G76 rendering.
- Actual UI and video surface buffer transport.
- Compositor DMA-BUF imports.
- Native output presentation.
- Dropped video frames.
- Frame timing.
- A/V synchronization.
- CPU/GPU utilization.
- Memory usage.
- GPU buffer usage.
- Descriptor growth.
- Thermal behavior.
- Charging state.
- Network buffering.

Test pause/resume, seeking, fullscreen, volume, Home navigation, app switching, reopening and post-reboot playback.

Distinguish source buffering from actual rendering stutter.

Fix remaining actionable playback and presentation defects.

Do not substitute a lower-resolution video and report 1080p success.

Do not report successful playback merely because the application launched.

The final live result must be real, smooth Parks and Recreation playback using the qualified native graphics implementation.

If actual authorized 1080p content is unavailable, state that specific blocker and complete every other actionable engineering task.

Never fabricate playback results.

---

## ACTION 15 — FINAL ACCEPTANCE GATES

- [ ] Level 1 native Mali hardware rendering operational.
- [ ] Level 2 GPU composition operational.
- [ ] Level 3 native DECON zero-copy output operational.
- [ ] Level 4 actual production Home DMA-BUF operational.
- [ ] Schema-2 native Phoc built and deployed.
- [ ] Exact compositor/client process generation verified.
- [ ] Actual Home toplevel identity verified.
- [ ] Current imported DMA-BUF backing verified.
- [ ] No unexpected SHM content presentation in qualified Home workloads.
- [ ] CPU-copy and readback behavior independently assessed.
- [ ] Buffer lifecycle and reuse verified.
- [ ] Fully accelerated profile operational.
- [ ] Persistent smooth Home and app drawer.
- [ ] No recurring unexplained rendering stalls.
- [ ] No disappearing icons.
- [ ] All installed application classes qualified where applicable.
- [ ] 100 secure lock/wake/unlock transitions passed.
- [ ] One-hour endurance passed.
- [ ] Three warm reboots passed.
- [ ] Two cold boots passed.
- [ ] Essential networking and audio preserved.
- [ ] Nuxel Book Player and other previously working apps preserved.
- [ ] Transactional deployment and rollback verified.
- [ ] Applicable regression suites passed.
- [ ] Full release-image qualification passed.
- [ ] Actual LFS binary hydration verified.
- [ ] Complete customized WebKit/JSC release generation included.
- [ ] All canonical versions agree on v0.9.42-beta.
- [ ] Final versioned generation running on physical phone.
- [ ] Stremio hardware graphics acceleration proven.
- [ ] Stremio video presentation qualified.
- [ ] Actual Parks and Recreation 1080p playback.
- [ ] Thirty-minute playback qualification.
- [ ] Documentation complete.
- [ ] Applicable CI checks green.

No false passes.

No interpreting an implementation as physically qualified without actual evidence.

Do not declare 100% while required acceptance gates remain outstanding.

---

## ACTION 16 — FINALIZE PR #108, MERGE AND RELEASE

After actual physical qualification:

1. Reconcile current main with the feature branch.
2. Preserve all intervening working changes.
3. Rebuild and deploy affected runtime changes.
4. Requalify material changes.
5. Stage all intentional implementation, test, documentation and qualified binary changes.
6. Verify all required Git LFS objects.
7. Exclude credentials, private logs, personal media and scratch files.
8. Git add, commit and push to `cs/perf18w-buttersmooth-final-qualification`.
9. Update the existing PR #108.
10. Verify CI and physical acceptance.
11. Mark PR #108 ready.
12. Merge PR #108 into main.
13. Execute or monitor the canonical release workflow.
14. Verify v0.9.42-beta tag identity.
15. Verify actual GitHub release publication.
16. Verify published archives and checksums.
17. Verify the complete customized graphics generation is contained in the published image.
18. Verify latest-release designation according to the existing project workflow.

Do not create a competing PR unnecessarily.

Do not force-push main.

Do not overwrite an existing published tag.

Do not report release success merely because a workflow started.

The final physical device and final repository must agree.

---

## FINAL MISSION REPORT

Provide actual measured implementation and qualification results.

Include:

- Installed version.
- Qualified source commit.
- Final merge commit.
- Final GitHub release URL.
- All four graphics levels.
- Actual Home DMA-BUF evidence.
- CPU-copy/readback evidence.
- GPU compositor evidence.
- Native DECON output evidence.
- Frame pacing.
- Buffer and memory stability.
- Application qualification matrix.
- 100-transition results.
- One-hour endurance results.
- Warm and cold boot results.
- Regression results.
- Release-image and LFS results.
- Actual Stremio renderer and decoder.
- Actual Parks and Recreation 1080p playback results.
- Recovery and rollback status.

If an unavoidable owner interaction remains, complete every other actionable task and identify precisely the remaining required physical interaction.

ONE MISSION.

FOUR LEVELS.

NATIVE GPU RENDERING.

REAL DMA-BUF PRESENTATION.

ZERO UNNECESSARY CPU PIXEL COPYING.

PERSISTENT BUTTERSMOOTH PERFORMANCE.

BUILD ON THE PHONE.

DEPLOY ON THE PHONE.

QUALIFY ON THE PHONE.

WATCH PARKS AND RECREATION ON THE PHONE.

MERGE PR #108.

RELEASE v0.9.42-beta.

OPERATION BUTTERSMOOTH IMMORTAL.

GO. ACTION ONLY.
