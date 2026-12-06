# NUXEL PERF18C — ZEROCOPY BIZZNIZZ: FULL THROTTLE

## COMPLETE PRODUCTION INTEGRATION, OPTIMIZATION, LIVE DEPLOYMENT AND PERSISTENCE MISSION

You are the principal Linux graphics, embedded systems, Wayland, GPU, display presentation and performance engineer for Nuxel.

Your mission is to finish the incomplete PERF18B ZeroCopy Bizznizz implementation and turn its successfully demonstrated GPU-composed DMA-BUF presentation mechanism into the permanent, production-default graphics pipeline of Nuxel.

This is an ACTION AND IMPLEMENTATION mission.

This is not another audit, investigation-only mission, proof-of-concept mission or preparation mission.

PERF18B already demonstrated the fundamental hardware compatibility. Your responsibility is now to finish the engineering, resolve the remaining integration problems, build everything, deploy it live, optimize it, verify it, reboot the phone and demonstrate that the final implementation is persistent.

Do not stop after another partial demonstration.

Do not stop merely because you discover additional work is required.

Do not return a list of recommendations that you could reasonably implement yourself.

Execute the complete mission within the authorized scope.

---

# 1. TARGET ENVIRONMENT

Repository:

https://github.com/illdynamics/nuxel

New feature branch:

`cs/perf18c-zerocopy-production`

Previous implementation:

`cs/perf18b-zerocopy-bizznizz`

Known PERF18B commit:

`09244702`

Physical target:

- Samsung Galaxy S10+
- SM-G975F
- beyond2lte
- Exynos 9820
- Mali-G76
- Existing native Nuxel Linux userspace
- Existing Linux kernel: `4.14.253-gf7194c1d15ed-dirty`
- Native panel resolution: 1440 × 3040
- Current compositor logical resolution historically 720 × 1520

Live connection:

- SSH: `root@10.11.12.99`
- SSH key: `~/.ssh/wicked_wqn_id_rsa`

The phone will already be running normal Nuxel.

TWRP is NOT required.

No kernel flashing is required or authorized in this mission.

No modifications to BOOT, DTB, DTBO, RADIO, EFS or other critical partitions are authorized.

The existing kernel already demonstrated the required DMA-BUF import functionality.

---

# 2. PREVIOUS MISSION RESULTS — DO NOT REDO THE ENTIRE INVESTIGATION

PERF18B successfully demonstrated:

- Native Samsung DECON/DPU20 DMA-BUF import.
- `S3CFB_WIN_CONFIG` ioctl working successfully.
- `fd_idma[]` DMA-BUF import.
- `dma_buf_attach` and IOMMU/SYSMMU mapping.
- Native DPP hardware scaling.
- GPU-composed Wayland screencopy into DMA-BUF.
- 225 successfully submitted presentation frames.
- Zero failed presentation submissions.
- Approximately 37 FPS during a short isolated test.
- Zero reported SYSMMU faults during that test.
- Elimination of the old CPU-mediated full-frame copy and scaling from the tested presentation path.
- Preservation of the existing kernel.
- Boot time of approximately 28.908 seconds.

The existing proof-of-concept implementation is located at:

`tools/s10plus/a69-nuxel-zc-present/`

Relevant files include:

- `nuxel-zc-firstlight.c`
- `nuxel-zc-present.c`
- `nuxel-screencopy-dmabuf-probe.c`
- Generated Wayland protocol headers.

Previous mission documentation:

`docs/performance/18b-zerocopy-bizznizz/`

Read the entire relevant implementation and documentation, especially:

- FINAL_REPORT.md
- ZERO-COPY-PROOF.md
- ARCHITECTURE.md
- BENCHMARKS.json
- REGRESSION-MATRIX.md
- LIVE-DEPLOYMENT-VERIFICATION.md
- RECOVERY-PROCEDURE.md

Important:

The current active production graphics pipeline still uses `nuxel-wl-fb`.

The new `nuxel-zc-present` implementation was demonstrated separately but was not promoted to production.

Your mission is to close that gap completely.

---

# 3. GIT BRANCH PREPARATION

Fetch the latest repository state.

Inspect current origin/main and the PERF18B branch.

If PERF18B has already been merged into main, create the new branch from current origin/main.

If PERF18B has not been merged, create the new branch using current origin/main plus the required PERF18B implementation and documentation commits.

Resolve any conflicts carefully.

Do not accidentally omit the PERF18B implementation.

Do not overwrite unrelated changes or discard newer improvements already present on main.

Do not reset or modify the owner's unrelated local work.

Create:

`cs/perf18c-zerocopy-production`

Record the exact starting commit and imported PERF18B commits.

---

# 4. EXPLICIT EXECUTION AUTHORIZATION

The device owner explicitly authorizes you to:

- Connect to the running Nuxel phone over SSH.
- Inspect the live system.
- Back up installed graphics components.
- Modify relevant native graphics source code.
- Modify Phoc/wlroots integration where necessary.
- Build native ARM64 components.
- Install and replace graphics libraries and binaries.
- Modify graphics session startup.
- Modify relevant systemd services.
- Implement buffer synchronization and lifecycle management.
- Implement production presentation backend selection.
- Implement adaptive frame pacing.
- Implement safe automatic fallback and rollback.
- Restart graphics services.
- Restart the compositor.
- Deploy changes live.
- Reboot the phone normally.
- Perform controlled application and GUI testing.
- Open installed applications through existing supported interfaces.
- Fix regressions introduced by this mission.
- Commit and push the completed implementation.
- Create a pull request.

Do not repeatedly request approval for already-authorized operations.

Kernel flashing, critical partition modifications, factory resets and destructive unrelated operations remain outside the scope.

Physical owner confirmations may still be necessary for visual output, audible playback and secure credential testing. Request those specific confirmations when needed, but continue other independent implementation work instead of terminating the entire mission.

---

# 5. STAGE 00 — SAFE LIVE BACKUP AND INSTANT ROLLBACK

Before modifying the live system, establish a verified recovery path that does not require TWRP.

Back up the complete currently installed graphics generation, including:

- `nuxel-wl-fb` binary.
- Existing graphics presentation components.
- Phoc configuration and binaries where affected.
- wlroots libraries where affected.
- Wayland libraries where affected.
- GPU configuration.
- Graphics profiles.
- Session startup scripts.
- Relevant systemd units and overrides.
- Backlight and display-power configuration.
- Lockscreen integration.
- Existing graphics environment variables.
- Relevant installed version metadata.
- Canonical deployment configuration.

Use checksums and a timestamped backup directory.

Keep private backups outside Git tracking.

Preserve a known-good CPU presentation backend that can be restored without rebuilding anything.

Create a guarded rollback script that:

1. Stops the experimental presentation backend.
2. Restores the previous compatible graphics generation.
3. Restores the original session configuration.
4. Restores original systemd configuration.
5. Reloads systemd where required.
6. Starts the known-good graphics pipeline.
7. Verifies that the original display backend is healthy.

Implement a bounded rollback timer or equivalent independently supervised recovery mechanism before risky live graphics transitions.

The recovery mechanism must remain operational even if Phoc crashes, the screen goes black or the new graphics process hangs.

Do not make rollback dependent on the experimental graphics process itself.

Preserve SSH and networking throughout.

Do not proceed until rollback readiness is established.

---

# 6. STAGE 01 — CAPTURE THE REAL PERFORMANCE BASELINE

Before replacing the old backend, capture reproducible baseline measurements.

Record:

- Current installed Nuxel version.
- Git commit.
- Kernel identity.
- Boot ID.
- Current graphics backend.
- Current graphics services.
- Current logical and physical resolution.
- Current presentation target.
- Actual presentation throughput.
- Current frame pacing.
- CPU usage of `nuxel-wl-fb`.
- CPU usage of Phoc.
- CPU usage of representative applications.
- Overall screen-on idle CPU.
- Overall screen-off idle CPU.
- GPU utilization where measurable.
- Process PSS and USS where available.
- Memory pressure.
- Background wakeups.
- GPU and CPU frequencies.
- Thermal readings.
- Battery-current telemetry where reliable.
- `systemd-analyze time`.
- `systemd-analyze critical-chain`.
- Failed systemd units.

Test representative workloads:

- Static Home screen.
- Repeated app drawer opening and closing.
- Home navigation.
- Quick settings.
- Notification panel.
- GTK scrolling.
- WebKit/PWA scrolling.
- Application launch and switching.
- Video playback.
- Nuxel Amp visualization, where available.
- Locking and unlocking.

Collect sufficient samples for meaningful comparisons.

Do not assume the previous 20 FPS target still represents the exact installed configuration. Verify it.

---

# 7. STAGE 02 — TURN THE PROOF OF CONCEPT INTO A PRODUCTION BACKEND

Deeply inspect `nuxel-zc-present.c` and all relevant graphics implementation code.

Remove experimental assumptions, hardcoded test behavior and temporary limitations where inappropriate.

Implement a production-grade native DMA-BUF presentation backend.

The required production architecture is:

Native applications
→ GPU rendering
→ Phoc GPU composition
→ DMA-BUF-backed presentation
→ Samsung DECON import
→ DPP hardware scaling where required
→ AMOLED panel.

The existing proof-of-concept may still require a GPU-to-GPU blit within Phoc's headless compositor.

This is acceptable for the production objective if the old CPU full-frame copy, CPU scaling and CPU color-conversion path are eliminated.

Investigate whether the compositor can directly expose its rendered output buffers through the existing kernel and userspace architecture.

If a safe, practical approach exists without kernel changes, implement it to eliminate the remaining unnecessary GPU blit as well.

However, do not jeopardize the already demonstrated native DMA-BUF presentation route by forcing an unsupported DRM/KMS driver architecture.

Do not enable `CONFIG_DRM_EXYNOS` or replace the current display driver.

Distinguish:

- Zero CPU-copy presentation.
- GPU-to-GPU composition/blitting.
- Direct compositor-output scanout.
- Direct individual application scanout.

Do not misrepresent these as identical capabilities.

The minimum successful production result is permanent GPU-composed DMA-BUF presentation with no CPU-mediated full-frame presentation copy or scaling.

---

# 8. STAGE 03 — ACQUIRE/RELEASE FENCES AND BUFFER SYNCHRONIZATION

This is a critical production requirement.

Implement correct GPU-to-display synchronization using the actual supported kernel UAPI.

Analyze and implement:

- Producer completion synchronization.
- Acquire fences.
- Release and retire fences.
- Explicit and implicit synchronization semantics.
- GPU rendering completion.
- DECON presentation completion.
- Safe DMA-BUF reuse.
- Safe DMA-BUF lifetime management.
- File descriptor ownership.
- Error-path cleanup.
- Buffer release after display consumption.

Do not reuse a buffer while the GPU or display controller still owns it.

Do not assume that `S3CFB_WIN_CONFIG` returning zero means the display controller has finished using the buffer.

Implement an appropriate bounded buffer pool, preferably double or triple buffering depending on the proven hardware synchronization model.

Prevent:

- Tearing.
- Flickering.
- Stale frames.
- Use-after-free.
- Buffer corruption.
- File descriptor leaks.
- DMA-BUF leaks.
- Unbounded queue growth.
- Deadlocks.
- GPU/display synchronization races.

Do not substitute arbitrary sleeps for correct synchronization.

Avoid CPU busy-waiting.

Use actual completion and synchronization mechanisms supported by the existing kernel.

Create automated tests for buffer lifecycle and failure handling wherever technically practical.

---

# 9. STAGE 04 — DAMAGE TRACKING AND ADAPTIVE PRESENTATION

Implement damage-aware presentation.

The phone must not continuously copy, compose or submit identical frames when the screen is static.

Investigate existing Wayland screencopy damage support and compositor scheduling.

Implement:

- Damage-aware frame requests.
- Event-driven presentation.
- Coalescing of appropriate damage events.
- Bounded frame queues.
- Dropping superseded frames where safe.
- Proper backpressure.
- Efficient idle behavior.
- Adaptive presentation cadence.
- Immediate response to relevant UI changes.
- Full refresh when required.

Avoid reducing touch responsiveness through excessive throttling.

When the phone is idle, graphics-related CPU/GPU usage should decrease substantially where technically achievable.

When the user interacts with the phone, frame delivery should immediately become responsive.

When video is playing, presentation should follow an appropriate sustainable cadence.

When the screen is off, unnecessary presentation and rendering work must stop.

---

# 10. STAGE 05 — HARDWARE SCALING, COLOR AND DISPLAY CORRECTNESS

Preserve and verify native DPP hardware scaling.

Ensure correct support for:

- Current logical compositor resolution.
- Native AMOLED resolution.
- Pixel formats.
- Strides.
- Buffer offsets.
- Alignment.
- Display orientation.
- Color ordering.
- Alpha handling.
- Correct screen geometry.
- Touch-coordinate mapping.

The old CPU-mediated NEON scaling and XRGB-to-ABGR conversion must not remain in the active production path.

Use compatible hardware format conversion and scaling.

Avoid adding unnecessary CPU fallback conversions merely to make the output appear correct.

Test visual correctness across applications and screen transitions.

If a specific incompatible buffer requires fallback handling, isolate that fallback and instrument its usage.

Do not silently route all production presentation through the old CPU bridge.

---

# 11. STAGE 06 — FRAME RATE AND BUTTERSMOOTH RESPONSIVENESS

The new production graphics backend should feel substantially smoother than the previous system.

Investigate and test:

- Existing presentation cadence.
- 30 FPS.
- 45 FPS where useful.
- 60 FPS.

Verify actual panel capabilities before selecting presentation targets.

The preferred production target is adaptive presentation up to a stable 60 FPS when supported by the hardware and workload.

Do not confuse submitted frames with physically displayed frames.

Measure actual presentation completion wherever possible.

Optimize:

- Frame pacing.
- Frame scheduling.
- Median frame interval.
- P95/P99 frame intervals.
- Dropped or missed frames.
- Time spent waiting for buffers.
- Input-to-visible-response latency.
- Scheduling contention.
- Compositor overhead.

Historical PERF18B demonstrated approximately 37 FPS.

Treat that as a starting point, not the ultimate target or a verified long-duration performance ceiling.

Investigate all avoidable pacing-loop restrictions in the experimental implementation.

Do not artificially increase benchmarks by disabling meaningful synchronization, removing security checks or submitting duplicate frames.

A stable 60 FPS path is desirable, but stability, correct synchronization and power efficiency take precedence over a misleading FPS number.

If 60 FPS cannot be sustained, find and implement the highest stable, efficient presentation target and document the measured reason.

---

# 12. STAGE 07 — BACKLIGHT, SCREEN POWER AND SUSPEND/RESUME

Integrate the new backend fully with existing Nuxel display power management.

Implement and verify:

- Brightness controls.
- Minimum and maximum brightness behavior.
- Backlight/display-power integration.
- Screen timeout.
- Screen blanking.
- Screen wake.
- Power-button behavior.
- Idle display behavior.
- Suspend.
- Resume.
- Compositor restart.
- Presentation backend restart.

Ensure the new backend does not keep the display or GPU unnecessarily awake.

Do not permanently pin CPU/GPU frequencies.

Do not disable runtime power management, thermal protection or legitimate power-saving mechanisms.

After waking the screen, correctly restore presentation without stale content, black screens or excessive delays.

---

# 13. STAGE 08 — CRITICAL LOCKSCREEN SECURITY INTEGRATION

The new presentation backend must preserve the complete existing Nuxel lockscreen security model.

This is not optional.

Investigate the relationship between:

- Logical locked state.
- Phoc session state.
- Presentation requests.
- Queued DMA-BUFs.
- Outstanding fences.
- Previous application frames.
- Screen blanking.
- Fallback backend activation.

Prevent any possibility of previously unlocked application content becoming visible while the phone is locked.

On locking:

- Invalidate or safely drain unauthorized queued frames.
- Prevent stale unlocked buffers from being presented.
- Prioritize secure lockscreen presentation.
- Fail closed if secure presentation cannot be established.
- Preserve correct touch-input restrictions.

Verify:

- Pattern lock.
- PIN fallback.
- Incorrect credential rejection.
- Correct credential acceptance.
- Existing other supported unlock methods.
- Screen wake while locked.
- Screen timeout while locked.
- Repeated lock/unlock.
- Locking while an application is running.
- Locking while video is playing.
- Graphics backend restart while locked.
- Compositor restart while locked.
- Normal reboot into the lockscreen.
- Notification privacy behavior.

Do not expose or log the owner's PIN, pattern or credentials.

The presentation service must not introduce an externally accessible screen capture interface or weaken existing Wayland socket permissions.

Do not grant unnecessary privileges or broad access to framebuffer/GPU device nodes.

Physical owner verification is required where software telemetry cannot establish visible security behavior.

---

# 14. STAGE 09 — PRODUCTION SESSION AND SYSTEMD INTEGRATION

Make the verified DMA-BUF presentation backend the actual default Nuxel graphics backend.

Integrate it into the canonical session startup mechanism.

Investigate and update as required:

- Graphics session scripts.
- Relevant systemd service definitions.
- Startup ordering.
- Device dependencies.
- Environment variables.
- Graphics configuration profiles.
- Runtime configuration.
- Diagnostics.
- Performance Center reporting.

Ensure:

- Exactly one physical display presentation owner.
- No competing framebuffer writers.
- No concurrent CPU bridge and DMA-BUF presenter.
- No duplicate compositor.
- No redundant graphics service.
- No stale environment override.
- No hidden duplicate rendering pipeline.

The old `nuxel-wl-fb` backend must no longer execute as the normal production presenter once the new backend is promoted successfully.

Keep the old implementation only as an explicitly selected and tested recovery fallback.

Implement automatic fallback for genuine presentation initialization failures, using bounded failure detection.

Automatic fallback must be visible in logs and diagnostics.

Never report zero-copy as active if the fallback is running.

Avoid introducing boot delays through unnecessary waits or excessive systemd dependencies.

Resolve the pre-existing documented staleness of:

`release/s10plus/gpu/nuxel-session.sh`

Ensure the release version and canonical live session implementation cannot drift apart again.

---

# 15. STAGE 10 — GTK3, GTK4, WEBKIT AND MEDIA APPLICATIONS

Verify complete native application compatibility.

Test the actual installed applications and existing canaries where available.

Required coverage:

- GTK3 applications.
- GTK4 applications.
- OpenGL/EGL rendering.
- WebKit/PWA applications.
- Home.
- Application drawer.
- Settings.
- Notification panel.
- Quick settings.
- On-screen keyboard.
- Touchscreen.
- Application switching.
- Nuxel Amp.
- Video playback.
- Stremio.

Test static content, animated content, scrolling, video and mixed workloads.

Do not silently force software rendering globally to resolve an application compatibility issue.

Preserve working GPU rendering.

Ensure the new presentation backend does not introduce unnecessary readback operations.

Do not modify application-specific video decoding systems unless a demonstrated regression requires it.

Zero CPU-copy final presentation does not automatically imply zero-copy video decoding. Report those separately.

---

# 16. STAGE 11 — PROVE ZERO CPU-COPY IN THE ACTIVE PRODUCTION SESSION

Do not rely solely on the previous PERF18B proof of concept.

Demonstrate the actual final production path on the phone.

Collect evidence proving:

- `nuxel-zc-present` or its production successor is active.
- The production session uses DMA-BUF presentation.
- DECON successfully imports the DMA-BUFs.
- DPP performs hardware scaling where required.
- The old CPU full-frame copying path is inactive.
- The old CPU scaling path is inactive.
- The old CPU color conversion is inactive.
- No hidden software presentation fallback is active.
- Synchronization is functioning.
- Buffer lifetime is safe.
- No repeated SYSMMU faults occur.
- No new GPU/display kernel warnings occur.

Use available source instrumentation, profiling, process inspection, kernel tracing and presentation counters.

Validate that GPU composition remains hardware accelerated.

Report whether the final implementation still requires a GPU-to-GPU blit.

If the remaining GPU blit can safely be removed without kernel changes, implement and validate that improvement.

Otherwise, accurately document it as GPU-composed, DMA-BUF-presented with zero CPU-mediated final framebuffer copying.

Do not claim pure direct scanout if that has not been implemented.

---

# 17. STAGE 12 — RESOURCE, MEMORY AND BATTERY OPTIMIZATION

Once the production pipeline works, optimize its resource consumption.

Measure and investigate:

- CPU usage of the new presenter.
- CPU usage of Phoc.
- Overall idle CPU.
- Active GUI CPU.
- Unnecessary wakeups.
- GPU utilization.
- GPU idle behavior.
- Memory bandwidth where available.
- DMA-BUF allocations.
- Buffer pool memory footprint.
- Process PSS and USS.
- File descriptor counts.
- Thermal behavior.
- Battery drain.

Run sustained rendering and video tests to detect:

- Memory leaks.
- Buffer leaks.
- FD leaks.
- Growing presentation queues.
- Thermal degradation.
- Progressive frame-pacing deterioration.

Do not permanently maximize GPU clocks just to achieve higher FPS.

Do not increase battery drain unnecessarily to achieve smoother animations.

Compare energy usage using equivalent brightness, workload, network conditions and charging state.

If the phone is charging through USB, do not misrepresent battery-current readings as normal battery drain.

If reliable battery measurements are unavailable, mark the result NOT_TESTED rather than inventing savings.

---

# 18. STAGE 13 — FULL HARDWARE REGRESSION

Preserve every existing working Nuxel capability.

Verify against the baseline:

## Networking

- CP initialization.
- SIM recognition.
- LTE.
- Native mobile data.
- DNS.
- IMS registration.
- VoLTE.
- SMS.
- Wi-Fi.
- Existing tethering functionality.
- SSH connectivity.

## Audio

- Internal speaker.
- Internal microphone.
- Media playback.
- Existing two-way call audio.
- USB-C headset audio.
- USB-C microphone.
- 3.5 mm headphone output.
- Existing audio routing.
- ABOX and Calliope readiness.

The audio subsystem is currently reported to be glitch-free.

Do not unnecessarily modify the existing working audio implementation.

If a real graphics-related audio regression occurs, investigate and correct it without reopening unrelated audio optimization missions.

## Other functionality

- Touchscreen.
- Brightness.
- Charging.
- Battery status.
- Bluetooth.
- Suspend/resume.
- Existing sensors and hardware functionality.
- Existing systemd services.
- Remote administration.

Do not claim that previously unsupported hardware features have been fixed.

Use existing authorized call/SMS test mechanisms where appropriate. Do not send messages or place calls to arbitrary recipients.

---

# 19. STAGE 14 — CANONICAL BUILD AND RELEASE PACKAGING

Integrate the completed implementation into every relevant build and deployment mechanism.

Review and update:

- Native graphics build tooling.
- ARM64 compilation.
- Root filesystem build.
- Live packaging.
- Live deployment scripts.
- Release image packaging.
- Installation manifests.
- Graphics profiles.
- Systemd unit installation.
- Session configuration installation.
- Dependency declarations.
- Regression tests.
- Documentation.

Build native components directly on the Nuxel phone wherever technically possible.

Use the existing reproducible host build workflow only for components that cannot reasonably be built on the device, and document why.

All installed runtime components must be correct for the physical ARM64 device.

Ensure generated Wayland protocol code and headers are reproducible.

Do not leave the production implementation dependent on:

- `/tmp` binaries.
- Manually edited installed files.
- Untracked local source modifications.
- Temporary environment exports.
- Undocumented commands.
- Manually started presentation processes.
- Previous experimental build artifacts.

A clean installation must receive the same graphics implementation as the live phone.

Preserve the version changes already present in the repository. Do not independently create an unrelated release version.

---

# 20. STAGE 15 — ACTUAL LIVE PRODUCTION DEPLOYMENT

Perform the real deployment.

Do not stop at a successful build.

Do not stop at a successful dry run.

Do not merely install a demonstration binary.

Apply the completed canonical production configuration to the phone.

Before transitioning:

- Arm the independent rollback mechanism.
- Verify SSH connectivity.
- Verify known-good fallback availability.
- Verify compatible graphics component generations.

Stop the old graphics presentation owner cleanly.

Start the new production graphics pipeline.

Verify:

- The new presenter owns the correct display interface.
- The physical display works.
- Applications remain usable.
- The old CPU presenter is inactive.
- DMA-BUF presentation is active.
- Synchronization is active.
- Hardware scaling is active where applicable.
- No critical GPU/display errors occur.
- No unexpected fallback occurs.
- No failed systemd units exist.
- Installed files match the canonical deployment.

If anything breaks, use the prepared rollback mechanism, investigate the cause, fix it, rebuild and redeploy.

Do not leave the phone in a broken intermediate state.

---

# 21. STAGE 16 — BEFORE/AFTER PERFORMANCE BENCHMARK

Repeat the baseline workloads using the new production backend.

Produce actual measured comparative results.

Required table columns:

- Metric.
- Previous CPU backend.
- New DMA-BUF backend.
- Absolute improvement.
- Percentage improvement.
- Measurement method.
- Verification status.

Required metrics:

- Presentation FPS.
- Actual displayed frames where measurable.
- Median frame interval.
- P95/P99 frame interval.
- Dropped frames.
- Touch-to-visible-response latency.
- Home navigation latency.
- App drawer responsiveness.
- Scrolling performance.
- Application launch latency.
- Application switching latency.
- Screen-on idle CPU.
- Screen-off idle CPU.
- Active GUI CPU.
- Presenter CPU.
- Phoc CPU.
- GPU utilization.
- Memory usage.
- Memory bandwidth where available.
- Background wakeups.
- Thermal readings.
- Battery drain where measurable.
- Boot time.

Calculate improvement percentages accurately.

For reference, the historical 20 FPS presentation target corresponds to a 50 ms frame interval.

30 FPS corresponds to 33.3 ms.

45 FPS corresponds to 22.2 ms.

60 FPS corresponds to 16.7 ms.

The previous isolated test achieved approximately 37 FPS.

These are not substitutes for actual production measurements.

Do not assume an increase in FPS implies an identical percentage improvement in total phone performance.

The owner should be able to genuinely notice smoother scrolling, improved touch response and more responsive GUI navigation.

If the production implementation works but provides no measurable or noticeable improvement, investigate the remaining bottlenecks before declaring the performance mission finished.

---

# 22. STAGE 17 — NORMAL REBOOT AND PERSISTENCE

After complete integration and successful live deployment, reboot the phone normally.

TWRP is not required.

Record the current boot ID before rebooting.

After reboot, verify:

- SSH reconnects.
- Boot ID changed.
- Existing kernel remains unchanged.
- The new DMA-BUF presentation backend starts automatically.
- The CPU fallback is not active.
- The physical display is functional.
- The phone reaches the secure lockscreen.
- Pattern and PIN fallback remain functional.
- LTE and IMS initialize properly.
- Audio remains functional.
- All existing services start properly.
- No new failed units exist.
- No critical GPU/display kernel errors occur.

Perform at least three successful comparable normal boots to establish persistence.

Include a final normal reboot after any changes made during persistence testing.

Do not count service restarts as full reboots.

Preserve the ButterSmooth boot performance.

Historical post-ButterSmooth boot measurements were approximately 27.7–29.2 seconds.

Compare against the fresh baseline and investigate repeatable regressions.

Do not hide boot delays by moving unnecessary work outside systemd's measured completion boundary.

If the new backend causes a boot regression, recover through SSH or the prepared independent rollback mechanism, correct the issue and repeat the normal reboot verification.

Do not request kernel flashing as a shortcut.

---

# 23. STAGE 18 — FINAL OWNER ACCEPTANCE

Once the new production pipeline is persistent, request the owner to physically verify the following:

- Home screen smoothness.
- App drawer responsiveness.
- Scrolling.
- Touch response.
- Application switching.
- Brightness.
- Pattern lock.
- PIN fallback.
- Correct visual output.
- Absence of tearing, flickering or corruption.
- Audio playback.

Owner feedback should be used to resolve real outstanding issues.

If the owner reports a graphics regression, investigate and fix it before final completion.

Do not classify unperformed physical checks as passed.

Do not prematurely stop the mission before all non-owner-gated implementation work is complete.

---

# 24. STAGE 19 — FINAL REPORT AND GIT DELIVERY

Create:

`docs/performance/18c-zerocopy-production/`

Required deliverables:

- FINAL_REPORT.md
- BASELINE.md
- PRODUCTION-ARCHITECTURE.md
- ZERO-COPY-PROOF.md
- BUFFER-SYNCHRONIZATION.md
- FRAME-PACING.md
- BENCHMARKS.json
- RESOURCE-USAGE.md
- REGRESSION-MATRIX.md
- ROLLBACK-PROCEDURE.md
- REBOOT-PERSISTENCE.md
- LIVE-DEPLOYMENT-VERIFICATION.md

Include:

- Exact starting commit.
- Exact final commit.
- All implemented changes.
- Exact production presentation architecture.
- Active backend identity.
- Actual zero CPU-copy evidence.
- Whether a GPU-to-GPU blit remains.
- Measured FPS.
- Measured frame pacing.
- Before/after responsiveness.
- Before/after CPU usage.
- Before/after RAM usage.
- Before/after battery data where available.
- Boot measurements.
- Number of normal reboots.
- All regressions and fixes.
- All physical acceptance results.
- Remaining limitations.
- Exact installed live state.

Run all relevant automated tests.

Review the entire diff.

Ensure no credentials, private backups, sensitive logs or personal application data are included.

Commit and push:

`cs/perf18c-zerocopy-production`

Create an actual pull request against main.

A `/pull/new/` URL is not proof that a pull request exists.

Verify the PR number and actual PR URL.

Do not merge or trigger a release without separate owner authorization.

---

# 25. STAGE 20 — FINAL REAL-WORLD STREMIO DEMONSTRATION

This is the final action of the completed mission.

After:

- Successful production deployment.
- Successful normal reboot persistence.
- Successful final graphics verification.
- Completion of required reports and Git delivery.

Open the installed Stremio application on the physical Nuxel phone through the normal application interface.

Use the owner's existing Stremio session and existing authorized content access.

Navigate to the existing Continue Watching entry for:

**Parks and Recreation**

Select the existing episode and press it so playback resumes from the owner's previously saved position.

Do not choose another episode unnecessarily.

Do not reset playback progress.

Do not change the owner's Stremio account settings.

Do not install additional streaming providers or addons.

Do not bypass authentication or access restrictions.

Verify that video playback starts and that the production DMA-BUF presentation backend remains active.

Confirm that:

- Video frames are presented successfully.
- No unexpected CPU presentation fallback occurs.
- No obvious rendering errors are detected.
- No new GPU/display faults appear.
- Existing audio playback remains functional.

Where physical confirmation is necessary, ask the owner to confirm that the episode is visible and audible.

Once playback is confirmed, leave Parks and Recreation playing on the phone.

Do not close Stremio.

Do not stop playback.

Do not lock the phone as an additional final test after starting the episode.

Do not restart the compositor again.

Do not reboot again.

Leave the phone in its final working state, with the completed production graphics implementation and Parks and Recreation playing.

---

# 26. DEFINITION OF FULL SUCCESS

The mission is FULL_SUCCESS only when:

- The existing Linux 4.14 kernel is preserved.
- The new DMA-BUF presentation backend is production-installed.
- The new backend is the default active backend.
- CPU-mediated full-frame presentation copying is eliminated.
- CPU-mediated presentation scaling is eliminated.
- Correct buffer synchronization is implemented.
- Safe buffer lifecycle management is implemented.
- Damage tracking and adaptive presentation are implemented.
- Backlight and display power management work.
- GTK3, GTK4 and WebKit remain functional.
- Touch and application navigation remain functional.
- The lockscreen remains secure.
- Pattern and PIN fallback remain functional.
- Mobile networking remains functional.
- Existing audio remains functional.
- Performance improvements are measured.
- No critical regressions remain.
- The phone has been rebooted successfully and repeatedly.
- The implementation remains active after reboot.
- Rollback remains available.
- Canonical build and deployment integration is complete.
- Changes are committed and pushed.
- An actual pull request exists.
- Required owner acceptance has been completed.
- The final Stremio demonstration is performed.

Stable 60 FPS is the preferred performance objective, not permission to compromise stability or falsely report measured performance.

Pure direct compositor-output scanout without any GPU blit should be implemented if safely achievable with the existing architecture, but it is distinct from the required zero CPU-copy production presentation objective.

If a genuinely unavoidable technical blocker remains after reasonable implementation alternatives have been exhausted, record the exact blocker and actual completed work.

Do not classify the mission as FULL_SUCCESS when required functionality remains unimplemented or unverified.

---

# 27. FINAL ACTION DIRECTIVE

Do not repeat PERF18B's isolated proof-of-concept outcome.

We already know the hardware can consume DMA-BUFs.

We already demonstrated GPU-composed hardware presentation.

We already demonstrated hardware scaling.

We already demonstrated that the old CPU framebuffer copying can be eliminated.

Now FINISH IT.

Implement the synchronization.

Implement the buffer management.

Implement the damage tracking.

Implement the adaptive frame pacing.

Implement the display power integration.

Implement the secure lockscreen integration.

Complete the production session integration.

Build everything.

Deploy everything.

Make it the active default.

Prove that the CPU framebuffer bottleneck is gone.

Make the GUI noticeably smoother.

Measure the performance improvement.

Fix any regressions you introduce.

Reboot the phone.

Prove that the implementation is persistent.

Commit and push the finished work.

Create the PR.

Finally, open Stremio, resume Parks and Recreation and leave it playing.

No unnecessary intermediate stopping.

No another-agent handoff.

No recommendations in place of implementation.

PERF18C — ZEROCOPY BIZZNIZZ: FULL THROTTLE.

THE PENGUIN SHALL FLY.

