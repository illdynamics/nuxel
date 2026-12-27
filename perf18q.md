# NUXEL PERF18Q — ZEROCOPY ULTRASMOOTH FOREVER
## FINAL PRODUCTION IMPLEMENTATION — NO MORE TEMPORARY SUCCESS

Repository: https://github.com/illdynamics/nuxel

Working branch: `cs/perf18o-persistent-zerocopy`

Target release: `v0.9.40-beta`

Target device: Samsung Galaxy S10+ SM-G975F / beyond2lte

Hardware: Exynos 9820 / Mali-G76 MC12

Current kernel baseline: Linux 4.14.253

**MISSION: Finish the complete hardware graphics acceleration and end-to-end zero-copy implementation permanently.**

You are the implementation, build, deployment and live-device execution agent. You have access to the actual physical phone, native ARM64 compilation toolchain, repository, SSH connectivity and deployment scripts in `./scripts`.

Use them.

This is NOT an investigation-only mission. This is NOT a documentation mission. This is NOT another temporary proof of concept.

You are responsible for delivering the final working implementation and resolving all remaining graphics-related problems from the previous PERF18 missions.

The phone must remain buttery smooth throughout its entire operating session, not merely during the first few seconds after opening an application, waking the display or restarting the compositor.

---

## 1. PRIMARY FAILURE THAT MUST BE ELIMINATED

The owner has supplied a video demonstrating the following behaviour:

- The applications drawer initially operates smoothly.
- Hardware-accelerated scrolling appears to work correctly for several seconds.
- Scrolling subsequently becomes choppy, sluggish and inconsistent.
- Closing and reopening the applications drawer does not reliably restore sustained smoothness.
- Display power transitions can affect the perceived performance.
- Earlier recordings also demonstrated empty, stale or overlapping frames.

This behaviour is unacceptable.

Do not assume that hardware acceleration is actually switching off. Previous live evidence demonstrated that native DECON zero-copy can remain active while the interface still experiences poor frame pacing.

An active GPU renderer does not automatically mean a responsive interface.

A successful DMA-BUF import does not automatically mean smooth scrolling.

A configured 60 FPS target does not mean that 60 FPS is reaching the physical display.

Find and eliminate the actual causes of the slowdown.

The final implementation must remain smooth:

- Immediately after boot.
- Immediately after opening the applications drawer.
- After 5, 10, 30 and 60 seconds of continuous interaction.
- After repeatedly opening and closing applications.
- After prolonged idle periods.
- After screen-off and screen-on.
- After locking and unlocking.
- After running for hours.
- After warm and cold reboots.
- Without manually restarting services, applying environment variables or reactivating acceleration.

The acceleration must be the normal, persistent production operating mode of Nuxel.

---

## 2. MANDATORY EXECUTION RULES

You must execute the complete engineering cycle:

REPRODUCE → FIX → BUILD → DEPLOY → TEST → CORRECT → REPEAT → QUALIFY → COMMIT → PUSH.

Do not finish after reproducing the issue.

Do not finish after identifying a possible root cause.

Do not finish after editing source code.

Do not finish after compiling successfully.

Do not finish after observing several successful frames.

Do not finish after one successful reboot.

Do not defer implementation work into another PERF18 mission when the remaining work is actionable now.

Do not create another diagnostic-only report instead of fixing the implementation.

Do not substitute synthetic benchmarks for actual launcher interaction.

Do not weaken tests to make them pass.

Do not fabricate results or mark untested functionality as working.

Do not use CPU rendering, CPU framebuffer copying, lowered resolution, disabled animations or reduced refresh rates to conceal the remaining performance problems.

Do not use permanent maximum CPU/GPU clocks, excessive keepawake services or disabled thermal protection as a production solution.

Preserve a verified recovery path. Emergency fallback is permitted for recovery purposes, but it does not qualify as successful production operation.

If a genuine hardware, access or safety blocker cannot be resolved, report the exact blocker with reproducible evidence. Never claim FULL_SUCCESS without completing the acceptance criteria.

---

## 3. START FROM THE ACTUAL LATEST IMPLEMENTATION

Fetch and update the existing feature branch.

    git fetch origin
    git switch cs/perf18o-persistent-zerocopy
    git pull --ff-only origin cs/perf18o-persistent-zerocopy

Preserve any legitimate uncommitted owner changes.

Do not create another disconnected implementation branch.

Read the current implementation and relevant historical evidence in:

- `zc-report.md`
- `wf.md`
- `README.md`
- `CHANGELOG.md`
- `VERSION`
- `./scripts/`
- `./tools/s10plus/a67/`
- `./tools/s10plus/a45/`
- `./configs/nuxel/graphics/`
- `./services/nuxel-s10/`
- `./services/nuxel-bridge/`
- `./shell/`
- `./pwa/nuxel-home/`
- `./tests/perf18d/`
- Relevant kernel patches and native DECON sources.

Ensure the latest fixes are incorporated, including:

- `ed8df0be` — registry refresh coalescing, drawer reset corrections and repository cleanup.
- `263682c6` — ARM64 offline wheel installation and release build fixes.
- `a5c41516` — removal of persistent scroll-blocking touch listeners and forced launcher prewarming.
- `635a7cbf` — truthful native DECON status reporting and production profile promotion.
- `9f633b05` — Stremio hardware-kbase rendering.
- `be2ce1f7` — prevention of boot-stage graphics rollback.
- `78f93a13` — v0.9.40-beta version lockstep.

Treat these commits as existing foundations, not proof that the final problem has been solved.

The latest PERF18P offline changes have not yet been fully qualified on the physical phone. Deploy and verify them before drawing further conclusions.

---

## 4. ELIMINATE THE APPS DRAWER PERFORMANCE COLLAPSE

Immediately deploy the latest launcher and bridge improvements using the canonical deployment mechanism.

Ensure that the running WebKit process actually receives the new assets. Verify service-worker generation, served JavaScript hashes and loaded application resources.

Do not leave the phone executing stale cached JavaScript.

Correct any remaining performance defects in:

- `pwa/nuxel-home/js/app.js`
- `pwa/nuxel-home/js/apps.js`
- `pwa/nuxel-home/js/launcher.js`
- `pwa/nuxel-home/css/launcher.css`
- `pwa/nuxel-home/sw.js`
- Associated manifests and bridge integration.

Implement permanent event-driven behaviour wherever appropriate.

Ensure ordinary scrolling uses WebKit's optimized scrolling path without unnecessary JavaScript intervention.

The application drawer must reuse its existing DOM whenever the underlying application data has not changed.

Eliminate unnecessary:

- Full drawer reconstruction.
- Icon decoding during scrolling.
- Synchronous layout calculations.
- Layout thrashing.
- Repeated geometry queries.
- Blocking touch handlers.
- Forced scroll-position resets.
- Duplicate event listeners.
- Duplicate bridge requests.
- Registry change notifications for unchanged data.
- Background polling that interrupts interactive rendering.
- Timer accumulation across drawer open/close cycles.
- MutationObserver feedback loops.
- Unnecessary CSS repaints and texture uploads.

A genuine application install, removal, icon change or metadata update must still correctly update the launcher.

Preserve drag-and-drop, folders, dock management, context menus, application launching, gestures and navigation.

Do not disable existing functionality merely to achieve a better benchmark.

Ensure every drawer opening and closing has a symmetrical lifecycle, with no leaked callbacks, event handlers, animations, pending requests or rendering resources.

If a brief smooth period is followed by degradation, correlate the precise moment of degradation with JavaScript tasks, bridge activity, GPU waits, frame completion, power management and thermal behaviour.

Fix whichever subsystem actually causes the transition.

---

## 5. D1 — FINISH ASYNCHRONOUS NATIVE GPU SYNCHRONIZATION

This is a mandatory implementation objective.

The previous PERF18 reports identify a remaining synchronous producer-fence wait in the native presentation path.

Complete the synchronization implementation across the actual affected components:

- Mesa Panfrost/Kbase integration.
- EGL and Wayland WSI.
- wlroots.
- Phoc.
- Native Nuxel DECON backend.
- Relevant kernel DMA-BUF and display synchronization interfaces.

Where the existing hardware and driver interfaces support it, replace compositor-blocking producer waits with correct asynchronous fence-driven scheduling.

Use existing event-loop integration and synchronization primitives rather than introducing unnecessary parallel infrastructure.

Implement a correctly bounded buffer lifecycle:

    FREE
      → GPU_RENDERING
      → PRODUCER_READY
      → DISPLAY_PENDING
      → SCANNING_OUT
      → CONSUMER_RELEASED
      → FREE

Adapt this conceptual lifecycle to the existing wlroots architecture and actual driver semantics.

Requirements:

- Never display an incompletely rendered buffer.
- Never recycle a buffer still being scanned out.
- Never release GPU memory prematurely.
- Never ignore a synchronization failure.
- Correctly manage producer and consumer fences.
- Correctly handle split-fence completion ordering.
- Correctly manage file-descriptor ownership.
- Prevent double-closing and descriptor reuse races.
- Prevent lost wakeups and permanently armed completed fences.
- Keep the compositor event loop responsive while awaiting GPU completion.
- Bound the number of frames in flight.
- Apply correct backpressure rather than allowing an expanding presentation queue.
- Avoid excessive buffering that increases touch-to-display latency.
- Preserve correct frame ordering and full/partial damage handling.
- Handle cancellation, teardown, display power transitions and compositor shutdown.

Do not simply remove `glFinish`, fence waits or equivalent synchronization operations without replacing their correctness guarantees.

If asynchronous synchronization requires additional Kbase or DECON driver support, implement the necessary targeted driver changes and validate them properly.

Do not fake asynchronous operation with arbitrary sleeps, periodic polling or an unbounded worker queue.

The compositor must be able to process new input, schedule frames and remain responsive without unnecessarily blocking on GPU completion.

The objective is sustained, evenly paced presentation with minimal latency.

---

## 6. MAKE THE NATIVE ZERO-COPY PATH PERMANENT

The intended production display pipeline is:

    Native GTK / WebKit / EGL application
                    ↓
             GPU-rendered buffer
                    ↓
          Wayland DMA-BUF transport
                    ↓
         Phoc / wlroots GLES2 compositor
                    ↓
          GPU-rendered output buffer
                    ↓
            Native DECON scanout
                    ↓
               AMOLED panel

Normal production operation must not require the legacy `nuxel-wl-fb` CPU framebuffer bridge.

Verify and preserve:

- `WLR_BACKENDS=nuxel-decon,libinput`
- `WLR_RENDERER=gles2`
- `MESA_LOADER_DRIVER_OVERRIDE=panfrost`
- `MESA_KBASE_NODE=/dev/mali0`
- Mali-G76 MC12 hardware rendering.
- Correct EGL vendor configuration.
- Valid GPU manifest and SHA256 provenance.
- Exclusive native display ownership.
- Automatic selection of the qualified production graphics path.

Use the actual canonical repository configuration rather than manually exporting temporary shell variables.

Investigate and correct any remaining cases where the following can change graphics behaviour unexpectedly:

- Boot bootstrap services.
- Stale staged assets.
- Graphics profiles.
- Legacy graphics-safe latches.
- Watchdog or fallback policies.
- Session restarts.
- Service ordering.
- EGL symlink restoration.
- Package or OTA updates.
- Screen power transitions.

Do not delete fallback safeguards indiscriminately. Fix their activation conditions and preserve deliberate recovery capability.

Ensure explicit installations and updates are the only mechanisms that replace qualified graphics binaries and configuration.

Boot-time restoration must never silently downgrade an installed graphics generation.

---

## 7. ELIMINATE POWER MANAGEMENT AND CLOCK-RELATED STUTTER

The smooth-for-several-seconds symptom may also be affected by runtime power management, GPU frequency scaling, CPU scheduling or thermal transitions.

Measure and correlate:

- Actual Mali GPU frequency.
- GPU utilization.
- CPU frequencies and utilization.
- CPU scheduling latency.
- GPU job submission and completion.
- Kbase runtime power state.
- Display refresh and presentation cadence.
- Memory bandwidth pressure.
- Thermal zones and throttling events.
- Runtime suspend/resume activity.
- Background service activity.

Compare the first five seconds of drawer scrolling against the period in which scrolling becomes sluggish.

If a frequency or power transition causes the regression, correct the underlying runtime PM or workload-governor integration.

Implement appropriate dynamic performance behaviour:

- Rapid response to interactive rendering workloads.
- Stable performance while scrolling or animating.
- Appropriate idle power reduction.
- Correct GPU wake-up and clock restoration.
- No repeated unnecessary GPU power cycling during active interaction.
- No artificial permanent high-performance mode.

Preserve thermal protection and battery efficiency.

The final system must be fast because its graphics pipeline is efficient, not because it burns battery continuously.

---

## 8. D2 — COMPLETE DISPLAY POWER AND WAKE PERSISTENCE

Finish all previously outstanding display lifecycle failures.

Implement and qualify correct handling of:

- Screen-off.
- Screen-on.
- Power-button events.
- Display timeout.
- Suspend and resume where supported.
- Lock and unlock.
- Rapid repeated power transitions.
- GPU runtime suspend and resume.
- DECON reinitialization.
- Fence cancellation and buffer retirement.
- Session recovery.

Ensure the accelerated graphics pipeline resumes automatically after every supported transition.

Prevent:

- Black screens.
- White screens.
- Red flashes.
- Frozen frames.
- Ghost frames.
- Stale framebuffer contents.
- Overlapping images.
- Incorrect brightness.
- Unresponsive touch input.
- Permanent software fallback.
- Display ownership conflicts.
- Secure sleep states that never recover.

Retain secure black-before-authorized-wake behaviour.

Never display unlocked application content before authentication has completed.

Preserve all existing unlock methods, especially pattern lock with PIN fallback.

Execute at least 100 automated or repeatable display power transitions across idle, animated, locked and application-active states.

Every reproducible transition failure must result in a source correction, rebuild, redeployment and retest.

---

## 9. D3 — COMPLETE LEVEL 4 END-TO-END ZERO-COPY

Native compositor-to-panel zero-copy is already substantially implemented.

The remaining objective is to complete the application-to-compositor transport.

Previous reports indicate WebKit may still render using the GPU while transporting buffers through shared memory.

This is not full end-to-end zero-copy.

Complete the supported DMA-BUF allocation, export, import and presentation paths for:

- WebKitGTK.
- GTK3.
- GTK4.
- Native EGL/Wayland applications.
- Nuxel Home.
- Native Nuxel applications.
- Flatpak applications where compatible.

Correct the underlying issues involving:

- Wayland `linux-dmabuf` protocol advertisement.
- Format and modifier negotiation.
- EGLImage import/export.
- Kbase allocation compatibility.
- Linear buffer handling where required by DECON.
- Stride and pitch calculations.
- Buffer dimensions and allocation sizes.
- Multi-plane formats where supported.
- File-descriptor ownership and lifetime.
- Producer and consumer synchronization.
- Cache coherency.
- Buffer reuse.
- Cross-process GPU buffer import.

The existing VGEM render node is not a hardware GPU. Do not mistake its presence for successful Mali GPU transport.

If WebKit's DRM-device detection prevents DMA-BUF activation, correct the actual device-selection and capability integration using truthful supported functionality.

Do not advertise unsupported formats or modifiers to trick clients into enabling acceleration.

Prove that the actual launcher uses GPU-backed DMA-BUF transport across process boundaries, not merely that the compositor exposes the protocol.

Verify actual GPU buffer provenance and import activity.

Distinguish ordinary GPU composition from direct client scanout. Full zero-copy does not require disabling necessary GPU composition.

The final target is genuine GPU rendering and DMA-BUF-based transport without avoidable CPU pixel copies.

Where hardware limitations prevent a particular application path, implement all supported improvements and accurately identify the remaining limitation.

Do not claim universal Level 4 completion while the primary WebKit launcher remains SHM-presented.

---

## 10. ELIMINATE GRAPHICS ARTIFACTS PERMANENTLY

Preserve all previous fixes involving:

- Red/blue channel swaps.
- Incorrect pixel formats.
- Ghost frames.
- Competing framebuffer writers.
- Stale boot animation overlays.
- Brightness defects.
- Incorrect alpha handling.
- Partial damage corruption.
- Empty drawer frames.
- Overlapping application icons.
- Black, white or red screens.

Verify physical display correctness using:

- Red, green and blue primary colours.
- Black and white.
- Gradients.
- Transparency.
- Alternating numbered frames.
- Full-screen animation.
- Partial-screen updates.
- Rapid drawer scrolling.
- Application transitions.
- Lock and unlock transitions.

Ensure the boot animation process relinquishes framebuffer ownership completely when Phoc takes over.

Exactly one authorized presentation owner may control the physical display at any given time.

Do not introduce CPU colour conversion, screenshot copying or cosmetic overlays to conceal incorrect rendering.

Fix the actual pixel-format, damage, ownership or synchronization boundary.

---

## 11. FINISH STREMIO AND VIDEO PERFORMANCE

Preserve the newly implemented Stremio `hardware-kbase` acceleration path.

Ensure the Flatpak graphics libraries originate from the same qualified Mesa build used by the host, with correct provenance and ABI compatibility.

Verify that Stremio uses the actual Mali-G76 GPU instead of llvmpipe.

Test actual 1080p Parks and Recreation playback using the existing authorized media setup.

Verify:

- Smooth playback.
- Video frame delivery.
- Dropped-frame statistics.
- Audio/video synchronization.
- Seeking.
- Fullscreen transitions.
- Playback after display wake.
- Playback after application reopen.
- System responsiveness during playback.
- CPU/GPU usage and thermal behaviour.

Investigate native hardware video decoding where supported by the existing Exynos media stack.

Do not confuse GPU-accelerated video presentation with hardware video decoding. Qualify and report these independently.

Fix any newly introduced Stremio graphics regressions.

Preserve Flatpak sandbox security and avoid unnecessarily exposing host resources.

---

## 12. BUILD EVERYTHING NATIVELY ON THE PHONE

This is mandatory.

Use the existing ARM64 build chain on the physical S10+.

Use the canonical build scripts and pinned dependencies, including:

    tools/s10plus/a67/build-mesa-kbase-wayland.sh
    tools/s10plus/a67/build-wlroots-kbase-linear.sh
    tools/s10plus/a67/build-phoc-native.sh

Build the final corrected implementation of:

- Mesa.
- Panfrost/Kbase integration.
- EGL and WSI libraries.
- wlroots.
- Native DECON backend.
- Phoc.
- Relevant native Nuxel components.
- Graphics status and profile helpers.
- Flatpak graphics runtime assets.
- Any additional modified native dependencies.

Build the modified kernel only if required by the actual implementation.

Use the existing pinned source revisions and patch pipeline unless a verified compatibility correction requires changing them.

Do not compile against stale device-side source trees.

Synchronize the actual final repository sources and patches to the phone before compilation.

Verify that the expected patches were applied.

Avoid accidentally packaging binaries from earlier PERF18 builds.

Record final build IDs, SHA256 hashes, dependency pins and source commit provenance.

Resolve compilation failures immediately.

Do not leave the implementation as uncompiled source code.

---

## 13. DEPLOY THE COMPLETE FINAL IMPLEMENTATION LIVE

Use the existing canonical deployment infrastructure, including:

    scripts/nuxel-deploy-live.py
    scripts/nuxel-live-install.py

Inspect and use their supported arguments.

Deploy all affected components, not just individual test binaries.

Synchronize:

- Native executables.
- Shared libraries.
- Kernel components if required.
- Graphics configurations.
- EGL manifests.
- Systemd services.
- Boot entrypoints.
- Launcher and PWA assets.
- Service workers.
- Bridge components.
- Flatpak GPU assets.
- Version files.
- Release assets.

Use transactional installation and retain a verified known-good rollback generation.

Regenerate the production graphics artifacts using the canonical tooling, including:

    tools/s10plus/a67/sync-gpu-release-assets.sh
    tools/s10plus/a67/gen-gpu-manifest.py
    tools/s10plus/a67/nuxel-gpu-image-verify.sh

Verify the running processes actually map the newly compiled libraries.

Verify `/proc` mappings, executable hashes and runtime environment.

Do not mistake installing a file on disk for activating the new implementation.

Restart the necessary components safely and in the correct order.

Perform normal reboot qualification.

Avoid TWRP or kernel flashing unless genuinely required. If kernel flashing becomes necessary, verify the device, target partition, image integrity and recovery prerequisites first.

Never overwrite recovery, modem, EFS or unrelated partitions.

---

## 14. HARD PERFORMANCE ACCEPTANCE CRITERIA

The primary success metric is sustained perceived smoothness on the physical display.

Measure actual active presentation cadence rather than relying exclusively on client-side FPS or submitted-frame counters.

For continuous animation and scrolling on the 60 Hz panel, target:

- Average presented frame rate: at least 57 FPS.
- Ideal frame budget: 16.67 milliseconds.
- P95 frame interval: no more than 20 milliseconds.
- P99 frame interval: no more than 33.4 milliseconds.
- No unexplained active-animation frame gap exceeding 100 milliseconds.
- Zero unexpected fence timeouts.
- Zero failed display commits.
- Zero recurring graphics corruption.
- Zero unexpected software fallback.

Treat these as engineering acceptance targets, not already-achieved results.

Do not exclude the slow portion of a test to improve its average.

Measure and compare the following active-interaction windows:

- 0–5 seconds.
- 5–15 seconds.
- 15–30 seconds.
- 30–60 seconds.
- 1–10 minutes.
- 10–30 minutes.
- 30–60 minutes.

The first five seconds must not be significantly smoother than subsequent equivalent interaction windows.

Target no more than a 5% sustained FPS degradation between equivalent early and late workloads.

Measure P50, P95, P99 and maximum frame intervals, missed refresh opportunities, dropped frames and input-to-presentation latency.

Where kernel latch/retire events can confirm display delivery, use them.

Where software instrumentation cannot establish actual physical presentation, use external high-frame-rate recording or equivalent physical verification.

Do not count idle frames as dropped frames. Idle rendering must remain damage-driven and power-efficient.

---

## 15. MANDATORY REAL-WORLD ENDURANCE TESTS

Execute the following on the actual S10+:

1. Continuous real applications drawer scrolling for 60 seconds.
2. At least 100 applications drawer open/close cycles.
3. Repeated application launching, closing and switching.
4. Ten-minute interactive stress test.
5. Thirty-minute interactive endurance test.
6. Sixty-minute mixed graphics endurance test.
7. At least 100 display power transitions.
8. Repeated pattern-lock and PIN-unlock testing.
9. Stremio 1080p playback.
10. Extended idle followed by immediate interactive use.
11. At least three normal reboot cycles, including a cold boot.

Where feasible, automate real input events rather than merely updating an offscreen synthetic scene.

Capture resource usage before and after each endurance stage.

Verify that the following remain bounded and stable:

- Resident RAM.
- GPU allocations.
- DMA-BUF allocations.
- Open file descriptors.
- Pending fences.
- Frame queues.
- Timers.
- Event listeners.
- WebKit processes.
- CPU utilization.
- Thermal behaviour.

Any sustained resource growth or performance degradation must be investigated sufficiently to implement its correction.

Continue the build/deploy/test cycle until the regression is eliminated or a genuine blocker is established.

---

## 16. DO NOT BREAK THE REST OF NUXEL

This is a surgical graphics performance mission.

Preserve all currently working functionality.

Mandatory regression coverage includes:

- Mobile networking and existing modem bring-up.
- Wi-Fi.
- Bluetooth.
- Existing LTE functionality or modem readiness baseline.
- Existing telephony services.
- Audio and ABOX.
- Call audio paths.
- USB networking.
- USB-C audio.
- 3.5 mm audio.
- Touchscreen.
- Navigation controls.
- Lockscreen.
- Pattern lock and PIN fallback.
- Notifications.
- Application drawer and dock.
- Native GTK applications.
- NuxTore.
- Existing Flatpak applications.
- Nuxel Amp.
- Existing camera, NFC, fingerprint and sensor development baselines.
- All existing required systemd services.

Do not introduce Android userspace dependencies.

Do not undertake unrelated modem, camera or sensor development during this graphics mission.

Preserve the established ButterSmooth boot baseline of approximately 28 seconds wherever possible.

Do not introduce lengthy blocking graphics initialization or new boot delays.

Check the systemd critical chain, failed units and interactive readiness after reboot.

No existing working subsystem may regress because of the graphics finalization.

---

## 17. FIX ALL REMAINING RELATED TEST AND RELEASE FAILURES

Run the complete applicable regression suite.

Include:

- PERF08 touch hot-path tests.
- PERF09 JavaScript/GTK tests.
- PERF18 graphics tests.
- Native DECON lifecycle tests.
- DMA-BUF allocation/import tests.
- Fence synchronization tests.
- Graphics persistence tests.
- EGL guardian tests.
- Launcher drawer lifecycle tests.
- Application registry tests.
- Service-worker migration tests.
- PWNAGE90000 version lockstep tests.
- Relevant integration and release tests.

Add regression tests for every newly fixed root cause.

Do not remove failing tests simply to obtain a successful result.

Resolve the outstanding workflow problems described in `wf.md`.

Specifically verify the previously introduced ARM64 Python wheelhouse correction for the ONNX Runtime installation failure.

Ensure:

- Matching target architecture and Python ABI.
- Correct dependency resolution.
- Verified package hashes.
- Complete offline dependency installation inside the target chroot.
- No reliance on working DNS inside the chroot.
- No omitted mandatory packages.
- Reproducible rootfs builds.

Run the actual release build and verify that the generated image incorporates the same qualified production graphics configuration and binaries as the live device.

A successful live deployment with a broken release image is not final production readiness.

---

## 18. FINAL VERSIONING, DOCUMENTATION AND GIT DELIVERY

Maintain the intended release version:

    v0.9.40-beta

Ensure version consistency across all active version-bearing components.

If this version has already been officially published, do not silently overwrite an existing immutable release. Follow the repository's versioning policy.

Update:

- README.
- CHANGELOG.
- Graphics architecture documentation.
- Zero-copy documentation.
- Hardware compatibility matrix.
- Benchmark documentation.
- Deployment instructions.
- Recovery instructions.
- Known limitations.
- `zc-report.md`.
- Relevant manifests and release metadata.

Remove obsolete claims about the graphics implementation where appropriate, while preserving historical evidence.

Create a final machine-readable benchmark record containing measured results and associated commit/build identifiers.

Commit all legitimate source changes, tests, production artifacts and documentation.

    git status
    git diff --check
    git add -A
    git commit -m "perf18q: finalize persistent native GPU acceleration and end-to-end zero-copy"
    git push origin cs/perf18o-persistent-zerocopy

Review the staged changes before committing. Exclude secrets, private logs, temporary build directories and unrelated owner changes.

Update or create the existing pull request targeting main.

Do not force-push or bypass repository protections.

Once all production gates pass, complete the authorized release workflow. Merge and create the v0.9.40-beta release tag only when owner authorization and repository requirements are satisfied.

Verify the GitHub Actions release workflow and final downloadable artifacts.

Do not publish an unqualified image as the completed zero-copy release.

---

## 19. FINAL SUCCESS CONTRACT

You may declare `FULL_SUCCESS` only when all mandatory applicable conditions are demonstrated:

- Hardware GPU acceleration is operational.
- Accelerated Phoc/wlroots compositor is operational.
- Native DECON zero-copy presentation is operational.
- Primary launcher DMA-BUF transport is operational.
- The applications drawer remains consistently smooth.
- The few-seconds-only smoothness regression is eliminated.
- Correct asynchronous GPU synchronization is implemented and qualified.
- No recurring ghost, empty, stale or overlapping frames.
- No unexpected CPU presentation fallback.
- No recurring fence timeouts.
- No display ownership conflicts.
- Stable GPU and CPU resource usage.
- Sustained frame-pacing targets achieved.
- Display power transition matrix passed.
- Lock and unlock remain secure and functional.
- Acceleration survives reboot and cold boot.
- Existing working subsystems remain functional.
- Native builds successfully completed.
- Correct binaries actively running on the physical device.
- Relevant regression tests passed.
- Release build qualified.
- Source code committed and pushed.
- Owner physical visual acceptance obtained.

Report any unsupported hardware capabilities accurately.

Do not use a successful status helper, synthetic benchmark or short screen recording as a substitute for these conditions.

---

## 20. FINAL ORDERS

Do not respond with another proposed plan.

Execute the mission.

Do not merely tell me what needs to be changed. Change it.

Do not merely tell me what needs to be compiled. Compile it.

Do not merely tell me what needs to be deployed. Deploy it.

Do not merely tell me what needs to be tested. Test it.

Do not stop at the first successful result.

If something breaks, correct it surgically, rebuild the affected components, redeploy and repeat the failing test.

Do not stack workarounds on workarounds. Remove obsolete and conflicting implementations where applicable.

The final result must be a production-quality, persistent, hardware-accelerated, low-latency, DMA-BUF-based native Linux smartphone graphics pipeline.

We have already demonstrated that this hardware can deliver dramatically smoother interaction. Finish the implementation so that this performance becomes the normal operating behaviour of Nuxel.

Not for five seconds.

Not until the next application.

Not until the next screen-off.

Not until the next reboot.

**ULTRASMOOTH. PERSISTENT. NATIVE. ZERO-COPY.**

**MAKE IT STICK.**

BEGIN IMPLEMENTATION NOW.
