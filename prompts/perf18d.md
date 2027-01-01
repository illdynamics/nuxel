# NUXEL PERF18D — ZEROCOPY BIZZNIZZ: BREAK THE WALL

## SINGLE OBJECTIVE: COMPLETE NATIVE HARDWARE GRAPHICS PRESENTATION

You are the principal Linux kernel, Mali GPU, Mesa/Panfrost, Wayland, wlroots, Phoc, embedded display and performance engineer for Nuxel.

Your sole mission is to implement a stable, permanent, production-default, genuinely hardware-accelerated, zero CPU-copy graphics presentation pipeline on the physical Samsung Galaxy S10+ running Nuxel.

PERF18B demonstrated the hardware capability.

PERF18C attempted production integration but failed because the current DMA-BUF allocation/import and compositor architecture cannot sustain normal operation.

This mission explicitly removes the previous restriction against necessary kernel and graphics driver modifications.

You are authorized to address the actual underlying blockers across the entire graphics stack.

This is an ACTION-ONLY implementation mission.

Investigation must lead directly to implementation, compilation, physical deployment and verification.

Do not finish with another isolated proof of concept.

Do not finish with another opt-in presenter.

Do not finish by restoring the CPU bridge and calling the graphics mission successful.

Do not finish merely because you identified a problem requiring kernel, Mesa, wlroots, Phoc or WebKit modifications.

Those modifications are now within scope.

There is one production objective:

**A stable, persistent, genuinely hardware-presented Nuxel desktop and application environment without CPU framebuffer copying or CPU scaling, with substantially improved everyday responsiveness.**

---

# 1. ENVIRONMENT AND BRANCH

Repository:

https://github.com/illdynamics/nuxel

Create:

`cs/perf18d-zerocopy-break-the-wall`

Import all relevant previous work from:

- `cs/perf18b-zerocopy-bizznizz`
- `cs/perf18c-zerocopy-production`

Known previous commits:

- PERF18B: `09244702`
- PERF18C latest reported: `3262a32b`
- Earlier PERF18C performance demonstration: `8f329872`
- Subsequent rollback: `9caa7557`

Existing PERF18C PR:

https://github.com/illdynamics/nuxel/pull/98

Fetch and verify the actual current repository state.

Branch from current main with the necessary previous implementation commits incorporated.

If previous work is already merged, do not duplicate it.

Preserve unrelated newer changes.

Target:

- Samsung Galaxy S10+
- SM-G975F
- beyond2lte
- Exynos 9820
- Mali-G76
- Existing Samsung-derived Linux 4.14.253 kernel
- Existing native Nuxel Linux userspace
- Phoc 0.54 and wlroots 0.19.3, subject to current-version verification
- Mesa Panfrost with vendor kbase integration
- Native Samsung DECON/DPU20/DPP display infrastructure
- Physical display: 1440 × 3040
- Historical logical compositor resolution: 720 × 1520

Connection:

- SSH: `root@10.11.12.99`
- SSH key: `~/.ssh/wicked_wqn_id_rsa`
- USB and ADB/TWRP available when required.

Start from the currently running known-good Nuxel system.

Use the existing verified SSH host key.

Do not disable SSH host verification.

---

# 2. PREVIOUS RESULTS — ESTABLISHED EVIDENCE

Read all relevant PERF18B and PERF18C implementation and documentation.

Previous implementation locations include:

`tools/s10plus/a69-nuxel-zc-present/`

`docs/performance/18b-zerocopy-bizznizz/`

`docs/performance/18c-zerocopy-production/`

PERF18B established:

- Native DECON accepts DMA-BUF import through `S3CFB_WIN_CONFIG`.
- DPP hardware scaling works.
- GPU-composed DMA-BUF presentation worked in an isolated demonstration.
- 225 presentation submissions succeeded.
- Approximately 37 FPS was demonstrated during a short test.
- No SYSMMU faults were reported.
- CPU full-frame copying, scaling and color conversion were absent from the demonstrated path.

PERF18C established:

- Earlier short tests reported approximately 62 FPS.
- Sustained normal operation failed.
- Failure may occur after approximately 15 seconds or as early as the second capture.
- `eglCreateImageKHR` returns `EGL_BAD_ALLOC`.
- The Wayland connection subsequently terminates with EOF/EPIPE.
- Existing kernel reportedly has `CONFIG_DRM` disabled.
- No `/dev/dri` nodes are available.
- Current Mesa uses the vendor kbase `/dev/mali0` interface.
- The current presentation path imports LINEAR udmabuf DMA-BUFs.
- GPU allocation accounting reportedly shows approximately 42 MB, with WebKit accounting for approximately 39.6 MB.
- The headless compositor output cannot currently be exported through the attempted `zwlr_export_dmabuf_v1` route.
- The improved presenter has synchronization, bounded buffers, damage tracking and rollback support.
- The CPU bridge remains the active production backend.

Do not interpret these findings as proof that the Mali-G76 is physically incapable of sustained zero-copy presentation.

The hardware already demonstrated the fundamental operation.

The remaining problem is implementing the correct allocation, rendering, synchronization and presentation architecture.

---

# 3. AUTHORIZED SCOPE — REMOVE THE PREVIOUS BLOCKER

The device owner authorizes relevant modifications to:

- Existing Linux 4.14.x kernel source.
- Kernel configuration.
- Samsung Mali kbase driver.
- GPU memory allocation and mapping.
- GPU virtual-address handling.
- DMA-BUF import/export.
- ION and compatible memory allocators.
- DRM core.
- GEM/PRIME infrastructure.
- VGEM where useful.
- Compatible DRM render-node infrastructure.
- Targeted graphics-driver backports.
- Mesa/Panfrost kbase integration.
- EGL and GBM allocation paths.
- wlroots renderer and allocator code.
- wlroots output backends.
- Phoc integration.
- WebKit graphics memory behavior where a demonstrated issue requires modification.
- Native Nuxel graphics services.
- Display power management.
- Production startup and packaging.
- Graphics-related systemd services.

You are authorized to:

- Build modified kernels.
- Build matching modules.
- Construct compatible BOOT images.
- Flash verified BOOT candidates using TWRP and ADB.
- Restore verified known-good BOOT images.
- Restart services.
- Replace graphics binaries and libraries.
- Reboot the physical phone.
- Perform controlled graphics stress tests.
- Roll back and retry failed implementations.
- Deploy the finished implementation live.
- Commit, push and create a pull request.

Do not request repetitive authorization for already-approved in-scope operations.

Retain the existing Linux 4.14.x kernel family.

Do not migrate the entire phone to Linux 6.x during this mission.

Preserve the currently working Samsung display and panel drivers unless an independently validated replacement is explicitly necessary.

Do not enable competing display-driver ownership blindly.

DTB and DTBO must remain unchanged unless a separately reviewed and owner-authorized change is necessary.

Never modify:

- EFS.
- RADIO firmware.
- Modem firmware.
- Bootloader partitions.
- Partition layout.
- User-data formatting.
- Recovery partition.
- Unrelated security policies.

---

# 4. STAGE 00 — VERIFIED BACKUP, RECOVERY AND TRANSACTIONAL ROLLBACK

Before modifying anything, prepare verified rollback infrastructure for the complete graphics generation.

Back up:

- Exact currently installed BOOT partition.
- Existing DTB/DTBO images.
- Current kernel configuration.
- Relevant kernel modules.
- Current Mesa libraries and GPU configuration.
- Current EGL/GBM libraries.
- Current Phoc/wlroots binaries and libraries.
- Current presentation binaries.
- Current WebKit configuration and affected components.
- Graphics profiles.
- Relevant systemd units.
- Session startup scripts.
- Installed version metadata.
- Installed image manifests.

Use the existing PERF18B/PERF18C recovery infrastructure if valid, but verify that the backups correspond to the current running installation.

Existing PERF18C rollback script reportedly:

`/usr/local/bin/nuxel-perf18c-rollback.sh`

Do not blindly trust an older recovery generation.

Record checksums, image sizes, device identity and compatibility.

Maintain an immutable known-good recovery copy on the host.

Keep private backups outside Git tracking.

Prepare and test:

- Graphics-only rollback.
- Mesa/wlroots/Phoc generation rollback.
- Matching kernel/module/userspace rollback.
- ADB/TWRP BOOT restoration.
- Independent watchdog-based recovery from a failed graphics transition.

Rollback must not rely on the new experimental graphics process.

Preserve SSH access whenever possible.

Ensure recovery remains available when the display is completely black.

---

# 5. MANDATORY TWRP AGREEMENT

Only use TWRP if kernel modifications actually require flashing.

A planned agent-requested entry into TWRP is intentional.

After flashing a candidate and requesting a NORMAL Nuxel boot:

## If the phone boots into Nuxel

The candidate passed its initial boot gate.

Verify the expected kernel identity, new boot ID, SSH, display, touch, lockscreen and systemd services.

Then continue directly with implementation.

## If the phone returns to TWRP

THE CANDIDATE FAILED.

The owner may manually return the device to recovery because the candidate bootlooped, froze, produced a black screen or otherwise failed to boot.

Treat this as a negative result.

Do not misinterpret recovery ADB connectivity as successful Nuxel boot.

Record the failure.

Collect available pstore/ramoops and recovery evidence.

Restore the last known-good compatible BOOT image and userspace generation.

Reboot normally.

Verify recovery.

Diagnose the failure.

Prepare a materially corrected candidate.

Continue.

Never repeatedly flash the same failed candidate without a justified change.

Use bounded boot timeouts.

If neither Nuxel nor recovery is reachable, request the specific owner action needed to restore connectivity. Do not perform blind partition writes.

---

# 6. STAGE 01 — REPRODUCE AND IDENTIFY THE ACTUAL EGL_BAD_ALLOC ROOT CAUSE

The previous conclusion that the GPU has only approximately 42 MB of available memory is NOT yet established as a physical hardware limitation.

Determine exactly what the reported memory counters represent.

Investigate:

- Physical system RAM.
- Available memory.
- GPU context memory.
- GPU virtual-address space.
- Per-context allocation limits.
- kbase memory pools.
- Allocation accounting.
- Imported DMA-BUF accounting.
- GPU page-table usage.
- GPU memory group restrictions.
- ION heap restrictions.
- DMA32 constraints where applicable.
- Contiguous allocation requirements.
- Scatter/gather mapping.
- IOMMU/SYSMMU mappings.
- Page pinning.
- DMA-BUF attachment limits.
- Same-VA restrictions.
- Allocation flags.
- EGLImage lifetime.
- GEM/PRIME ownership where available.
- File descriptor and mapping retention.
- Resource leaks.

Locate the exact Mesa/Panfrost call path that returns `EGL_BAD_ALLOC`.

Instrument it.

Trace the failure down to the actual underlying condition, including the failing ioctl, allocation call, import operation or mapping operation and errno where available.

Do not treat `EGL_BAD_ALLOC` itself as the root cause.

Determine whether the second-frame failure is caused by:

- Actual allocation exhaustion.
- Incorrect memory flags.
- Unsupported imported buffer usage.
- Invalid stride or modifier.
- Incorrect GPU virtual-address mapping.
- Incompatible DMA-BUF backing pages.
- A failed second import of the same buffer.
- Leaked EGLImages.
- Retained textures or framebuffer objects.
- Incorrect reference counting.
- Incorrect fence lifetime.
- Driver resource leakage.
- Mesa's kbase compatibility implementation.
- Another concrete issue.

Reproduce with controlled tests:

1. Fresh boot before WebKit starts.
2. Phoc running with minimal clients.
3. Normal Home PWA running.
4. Normal multi-application workload.
5. Controlled WebKit memory-pressure workload.
6. Repeated imports of the same DMA-BUF.
7. Imports of separate DMA-BUFs.
8. Persistent EGLImage reuse.
9. Allocation/import/release cycles.

Compare memory counters before and after each operation.

Proceed from the identified failure directly to an implemented fix.

---

# 7. STAGE 02 — FIX GPU MEMORY AND DMA-BUF ALLOCATION

Implement the necessary changes in the relevant allocation/import layer.

Investigate and test all compatible allocation paths:

- Existing udmabuf allocation.
- ION-backed DMA-BUF allocation.
- Compatible system heap allocations.
- GPU-native exportable allocations where supported.
- GBM-backed allocations where supported.
- GEM/PRIME allocations where supported.
- Other existing native allocators justified by the actual kernel source.

For each allocator determine:

- Supported pixel formats.
- Supported modifiers.
- Actual stride.
- Alignment.
- Page backing.
- GPU import compatibility.
- Display-controller import compatibility.
- GPU render-target compatibility.
- Synchronization semantics.
- Lifetime requirements.
- Memory usage.

Prefer allocating presentation buffers once and importing them once.

Reuse a small persistent pool of correctly synchronized buffers.

Do not repeatedly create and destroy large EGLImages for every frame if persistent resources are supported.

Investigate whether the existing framebuffer/EGL import code unnecessarily retains duplicate GPU mappings.

Implement correct reference ownership and destruction.

If the actual failure originates in Mesa's kbase implementation, patch and build the relevant Mesa driver.

If the failure originates in the kernel kbase import implementation, patch and build the corresponding kernel driver.

If a configurable allocation limit is genuinely responsible, determine its purpose and adjust it safely using actual system memory and address-space constraints.

Do not blindly increase memory limits, remove allocation validation or disable safeguards.

Do not disable GPU acceleration in WebKit to make the presenter appear successful.

The final implementation must support the normal Nuxel workload with its normal applications running.

---

# 8. STAGE 03 — FIX WEBKIT GRAPHICS MEMORY RETENTION

WebKit reportedly accounts for approximately 92% of the observed GPU allocation total.

Determine whether this is:

- Normal legitimate GPU memory use.
- Excessive render-target allocation.
- Duplicate surfaces.
- Unreleased textures.
- Retained backing stores.
- Excessive compositing layers.
- Inappropriate graphics cache behavior.
- Incorrect memory accounting.
- A GPU memory leak.

Profile the actual Home PWA and WebKit processes.

Investigate resource creation, retention and destruction across:

- Home navigation.
- Opening and closing the app drawer.
- Application transitions.
- Repeated scrolling.
- Screen blanking.
- Locking and unlocking.
- Prolonged idle.

If unnecessary retention or leakage exists, correct it.

Implement appropriate resource reuse and bounded caching without degrading normal functionality.

Do not treat WebKit as an expendable process.

Do not terminate WebKit periodically to artificially maintain graphics stability.

Do not disable hardware rendering or remove animations merely to obtain a successful presentation test.

Normal production Nuxel must operate with the real Home PWA, normal applications and hardware graphics enabled.

---

# 9. STAGE 04 — BUILD A REAL NATIVE DECON OUTPUT BACKEND

The current external Wayland screencopy presenter is an architectural compromise.

The preferred final architecture is:

Native applications
→ Phoc/wlroots GPU composition
→ Persistent display-compatible DMA-BUF render targets
→ Native DECON output backend
→ DPP hardware scaling
→ Physical AMOLED panel.

Investigate the exact installed Phoc and wlroots versions and their corresponding source code.

Implement a native Samsung DECON output backend or an equivalently direct compositor-output integration where practical.

Integrate the backend with the existing compositor's:

- Output lifecycle.
- Renderer.
- Allocator.
- Swapchain.
- Output commit mechanism.
- Buffer locking and unlocking.
- Output damage.
- Frame scheduling.
- Presentation feedback.
- Output enable/disable.
- Mode handling.
- Suspend/resume.

Use the actual version-specific wlroots interfaces.

Do not invent APIs.

Build the compositor output directly into buffers that DECON can consume.

Where technically supported, pass the completed compositor output buffer directly to DECON without an external screencopy operation.

This would eliminate:

- CPU framebuffer readback.
- CPU full-frame copying.
- CPU scaling.
- CPU color conversion.
- The unnecessary compositor-to-screencopy GPU blit.
- Repeated external DMA-BUF imports.

Preserve Phoc, Wayland input handling and Nuxel session security.

Do not replace the entire Nuxel shell merely to implement presentation.

Use one physical display owner.

The external screencopy path may be used for diagnostics, but should not remain a fragile production architecture if a direct native backend can solve the problem.

A stable hardware DMA-BUF presentation implementation with one additional GPU blit is acceptable only if there is measured evidence that direct compositor-output presentation is not practical within the existing platform and the full zero CPU-copy production goal is otherwise satisfied.

Do not classify CPU-mediated presentation as success.

---

# 10. STAGE 05 — DRM/GEM/PRIME INFRASTRUCTURE WHEN REQUIRED

If the existing kbase allocation and native DECON integration cannot provide reliable renderable/exportable buffers, implement the necessary kernel graphics infrastructure.

The previous mission's prohibition against DRM kernel work no longer applies.

Start with the exact existing kernel configuration and source.

Investigate:

- `CONFIG_DRM`
- `CONFIG_DRM_VGEM`
- GEM support.
- PRIME import/export.
- DMA-BUF support.
- Compatible allocator infrastructure.
- DRM render-node support.
- Synchronization support.
- Relevant existing vendor backports.

Enable only what the selected architecture actually requires.

Important:

VGEM is not a GPU rendering driver.

A `/dev/dri/renderD128` node by itself does not prove that Mesa can allocate GPU-renderable display buffers.

Prove the actual allocation, import, rendering and presentation operations.

Keep Samsung DECON/DPU20 in control of the physical display.

Do not blindly enable `CONFIG_DRM_EXYNOS` if it conflicts with the existing display controller or panel.

Validate driver ownership, device matching, power domains, IOMMU resources and clocks before enabling competing drivers.

If a compatible GEM/PRIME allocator alongside the existing kbase and DECON drivers provides the required functionality, prefer that solution over replacing the complete graphics stack.

Build, flash and verify the required kernel candidate if justified.

---

# 11. STAGE 06 — TARGETED PANFROST DRM BACKPORT IF NECESSARY

If the existing vendor kbase graphics architecture proves fundamentally inadequate for sustained reliable native graphics presentation, investigate and implement a targeted compatible Panfrost DRM kernel-driver backport.

The Mali-G76 belongs to the Bifrost GPU architecture.

Use upstream kernel and Mesa sources as reference.

Identify a compatible upstream driver generation.

Determine required backports for:

- DRM GPU scheduler.
- GEM memory management.
- PRIME.
- DMA-BUF.
- MMU support.
- Job submission.
- Synchronization.
- Runtime PM.
- Interrupt handling.
- Clock handling.
- Power domains.
- Relevant device-tree binding compatibility.

Do not assume modern upstream code will compile or operate unchanged on Linux 4.14.

Maintain exact userspace/kernel ABI compatibility.

Do not allow both Panfrost DRM and Samsung kbase to claim the same GPU simultaneously.

Isolate and test the transition.

Keep the known-good vendor display path whenever possible.

Do not pursue this expensive route if a smaller kbase/Mesa/allocator fix already provides the complete production result.

This is an authorized engineering route, not a reason to stop the mission when smaller changes are insufficient.

---

# 12. STAGE 07 — NATIVE BUILD AND CONTROLLED KERNEL FLASHING

Build all native graphics components on the physical phone wherever technically feasible.

Use reproducible host compilation for components that cannot reasonably be built on-device.

Produce correct ARM64 binaries.

For kernel builds:

- Preserve the existing working configuration.
- Make the smallest justified configuration and source changes.
- Preserve modem, ABOX, audio, Wi-Fi, Bluetooth, storage, touchscreen and USB functionality.
- Preserve the ButterSmooth improvements.
- Build matching modules.
- Verify module vermagic.
- Preserve compatible BOOT image formatting.
- Preserve existing DTB/DTBO unless separately authorized.

Before flashing:

- Verify device identity.
- Resolve actual BOOT partition mapping.
- Verify image size.
- Verify image checksum.
- Verify recovery access.
- Verify the original rollback image.
- Record exact source and build identity.

Flash only the verified BOOT target.

Verify readback.

Reboot normally.

Apply the mandatory TWRP agreement.

Do not stop after a successful kernel boot.

A successful kernel boot only permits the remaining graphics implementation work to proceed.

---

# 13. STAGE 08 — CORRECT BUFFER SYNCHRONIZATION AND OWNERSHIP

Retain or improve the useful synchronization work from PERF18C.

Implement:

- GPU producer-completion synchronization.
- Acquire fences.
- Display release/retire fences.
- Safe buffer reuse.
- Safe buffer destruction.
- Correct file descriptor ownership.
- Bounded swapchain management.
- Error-path resource cleanup.
- Display ownership transitions.

Use the real supported kernel UAPI.

Do not assume successful ioctl submission means display consumption has completed.

Do not reuse a buffer while it remains in use by the GPU or DECON.

Eliminate arbitrary sleeps as synchronization substitutes.

Prevent:

- Tearing.
- Flickering.
- Use-after-free.
- Buffer corruption.
- Unbounded frame queues.
- FD leaks.
- DMA-BUF leaks.
- EGLImage leaks.
- Stale GPU mappings.
- Deadlocks.
- GPU/display synchronization races.

Ensure resource use reaches a stable plateau under sustained normal operation.

---

# 14. STAGE 09 — DAMAGE TRACKING AND 60 FPS PERFORMANCE

Once the underlying allocation and presentation path is stable, optimize it for genuine everyday performance.

The preferred target is adaptive hardware presentation up to 60 FPS, subject to actual physical panel capabilities.

Implement:

- Damage-aware rendering.
- Event-driven presentation.
- Hardware-supported presentation timing.
- Bounded queues.
- Appropriate frame dropping.
- Efficient idle behavior.
- Immediate response to touch and UI changes.
- Appropriate video presentation cadence.
- Screen-off rendering suspension.

Test 30, 45 and 60 FPS where supported.

Do not merely increase a configured FPS cap.

Measure completed presentation and physically visible frame delivery where possible.

Distinguish:

- Application rendering FPS.
- Compositor rendering FPS.
- Presentation submission FPS.
- Presentation completion FPS.
- Physical display refresh.

Remove unnecessary pacing-loop limitations.

Do not submit duplicate frames to inflate benchmarks.

Do not sacrifice correctness, stability or security to reach 60 FPS.

The mission's performance ambition is a substantial, noticeable improvement over the historical 20 FPS CPU bridge.

Target approximately 60–100% improved perceived graphics smoothness where supported by actual measurements and owner acceptance.

Do not report subjective percentage improvements as measured objective data.

---

# 15. STAGE 10 — MANDATORY SUSTAINED STABILITY GATES

The previous missions failed because short demonstrations were treated as substantial progress despite sustained operation failing.

This mission must validate progressively longer realistic workloads.

Run:

1. Static hardware-presented frames.
2. Repeated buffer cycling.
3. Continuous rendering for at least 60 seconds.
4. Continuous rendering for at least 10 minutes.
5. Mixed GUI navigation for at least 30 minutes.
6. Sustained normal graphics and media workload for at least 60 minutes.
7. Repeated screen blank/wake and lock/unlock transitions.
8. Sustained operation with WebKit and multiple normal applications running.

During these tests monitor:

- EGL errors.
- GPU memory allocation.
- GPU virtual-address usage where exposed.
- DMA-BUF lifetime.
- File descriptor counts.
- Process PSS/USS.
- Kernel GPU warnings.
- SYSMMU faults.
- Frame delivery.
- Frame pacing.
- Thermal behavior.
- Compositor stability.

Required:

- No reproducible `EGL_BAD_ALLOC`.
- No compositor termination.
- No repeated presentation failures.
- No recurring GPU mapping faults.
- No unbounded graphics memory growth.
- No steadily increasing FD counts.
- No unexpected CPU presentation fallback.

If an earlier gate fails, diagnose, patch, rebuild and repeat it before proceeding.

Do not claim production stability based on a single frame, 225 frames, a short 62 FPS demonstration or an idle compositor with the normal applications disabled.

---

# 16. STAGE 11 — DISPLAY POWER AND BATTERY EFFICIENCY

Integrate the completed backend with:

- Brightness controls.
- Backlight/display-power management.
- Screen timeout.
- Power button.
- Screen blanking.
- Screen wake.
- Suspend/resume.
- Existing display configuration.

Ensure GPU and display activity decreases when the screen is static.

Stop unnecessary rendering when the screen is off.

Do not permanently pin CPU or GPU clocks at maximum frequency.

Do not disable thermal management or legitimate power-saving mechanisms.

Measure:

- Presenter CPU usage.
- Compositor CPU usage.
- Overall screen-on idle CPU.
- Overall screen-off idle CPU.
- Active GUI CPU.
- GPU utilization.
- Memory pressure.
- Background wakeups.
- Thermal behavior.
- Battery drain under equivalent workloads.

Battery measurements must distinguish charging current from discharge current.

If reliable battery telemetry is unavailable, mark it NOT_TESTED.

Do not fabricate savings.

---

# 17. STAGE 12 — LOCKSCREEN SECURITY IS NON-NEGOTIABLE

Preserve the existing Nuxel security model.

The new display architecture must never expose an unlocked application frame while the phone is logically locked.

Implement secure handling of:

- Queued frames.
- Previous application buffers.
- Outstanding GPU jobs.
- Outstanding display fences.
- Compositor restarts.
- Output backend restarts.
- Screen blanking.
- Automatic rollback and fallback.

On lock, invalidate unauthorized queued content and establish secure presentation.

Fail closed if secure presentation cannot be guaranteed.

Verify physically:

- Pattern lock.
- PIN fallback.
- Incorrect credential rejection.
- Correct credential acceptance.
- Existing supported unlock methods.
- Locking while an application is active.
- Locking during video playback.
- Screen wake while locked.
- Backend restart while locked.
- Reboot into locked state.
- Notification privacy.
- Touch restrictions while locked.

Do not log, capture or expose the owner's credentials.

Do not loosen Wayland socket permissions or introduce unauthorized screen-capture access.

Do not bypass security checks to improve FPS.

---

# 18. STAGE 13 — FULL PRODUCTION APPLICATION COMPATIBILITY

Test normal production applications with hardware presentation active.

Required coverage:

- Nuxel Home.
- Application drawer.
- Quick settings.
- Notifications.
- On-screen keyboard.
- GTK3.
- GTK4.
- WebKit/PWA.
- Native EGL/OpenGL applications.
- Nuxel Amp.
- Video playback.
- Stremio.
- Application switching.
- Multiple simultaneously running applications.

Do not disable WebKit GPU rendering.

Do not replace normal applications with lightweight test substitutes for final validation.

Do not remove the Home PWA to free GPU memory.

Do not use a permanently reduced logical resolution merely to hide memory allocation problems.

Any deliberate resolution change must be justified by quality and performance measurements and must not silently reduce the existing user experience.

The final graphics stack must function under realistic everyday Nuxel usage.

---

# 19. STAGE 14 — PRESERVE EVERYTHING THAT WORKS

This is a graphics mission, not permission to destabilize the remainder of Nuxel.

Verify:

- Native CP initialization.
- SIPC5/RFS.
- SIM detection.
- LTE.
- Native mobile data.
- DNS.
- IMS registration.
- VoLTE.
- SMS.
- Wi-Fi.
- Bluetooth.
- Existing tethering capabilities.
- SSH.
- Touchscreen.
- Charging.
- Battery reporting.
- Existing hardware functionality.
- All systemd services.

Audio is currently reported as glitch-free.

Preserve:

- ABOX.
- Calliope firmware readiness.
- Internal speaker.
- Internal microphone.
- USB-C headset audio.
- USB-C microphone.
- 3.5 mm audio.
- Two-way call speech.
- Existing routing behavior.

Do not unnecessarily reopen audio optimization work.

Perform owner-authorized physical call/audio tests where required.

Do not mark untested audio as passed merely because related files were unchanged.

---

# 20. STAGE 15 — PERMANENT PRODUCTION PROMOTION

After the sustained stability and security gates pass, replace the active production CPU presentation path.

Integrate the completed graphics architecture into:

- Canonical Nuxel session startup.
- Phoc/wlroots startup.
- Native graphics services.
- Systemd.
- Graphics profiles.
- Root filesystem build.
- Live deployment.
- Release image packaging.
- Kernel build and module packaging where applicable.
- Dependency declarations.
- Performance Center diagnostics.
- Regression tests.

Resolve documented session-script staleness and duplicate configuration sources.

Ensure the old `nuxel-wl-fb` CPU bridge is not running during normal production operation.

Retain it only as a verified emergency recovery backend.

A recovery fallback is required, but fallback operation is not the successful production outcome.

The actual physical phone must run the new graphics implementation by default.

No opt-in-only mode.

No temporary `/tmp` executable.

No manually started proof-of-concept process.

No dependence on undocumented environment exports.

No alternative session that works only while the normal Home application is disabled.

The canonical deployment must reproduce the verified installed state.

---

# 21. STAGE 16 — PROVE THE COMPLETE ZERO-COPY PATH

Collect evidence from the actual active production system.

Demonstrate:

- GPU hardware rendering.
- GPU hardware composition.
- Persistent display-compatible output buffers.
- DMA-BUF transfer to the display controller.
- Correct GPU/display synchronization.
- Hardware scaling.
- Absence of CPU full-frame copying.
- Absence of CPU full-frame scaling.
- Absence of CPU color conversion in final presentation.
- Absence of the old CPU presentation bridge.
- Absence of hidden software fallback.

Prefer direct compositor-output DMA-BUF presentation without an external screencopy blit.

If GPU-to-GPU composition or an additional GPU blit remains, describe it accurately.

Ordinary GPU composition is not a violation of the zero CPU-copy objective.

Do not claim direct scanout if an additional copy remains.

Distinguish application buffer transport, compositor output presentation and video decoding paths.

The zero-copy claim must be supported by actual running-system evidence and source-level verification.

---

# 22. STAGE 17 — MEASURE THE REAL PERFORMANCE IMPROVEMENT

Compare the old CPU bridge and the final new production backend using equivalent workloads.

Historical baseline:

- Presentation target: 20 FPS.
- Boot time: approximately 27.841 seconds.
- Screen-off idle `nuxel-wl-fb` CPU: approximately 2.2%.
- Screen-off idle Phoc CPU: approximately 3.7%.

Obtain fresh comparable measurements.

Measure:

- Presentation FPS.
- Actual completed frames.
- Median frame interval.
- P95/P99 frame interval.
- Dropped frames.
- Touch-to-visible-response latency.
- Home responsiveness.
- App drawer responsiveness.
- Scrolling.
- Application switching.
- Application launch time.
- Presenter CPU.
- Compositor CPU.
- Overall idle CPU.
- Active GUI CPU.
- GPU utilization.
- Memory usage.
- Memory bandwidth where available.
- Background wakeups.
- Thermals.
- Battery drain where measurable.
- Boot time.

Calculate absolute and percentage improvements.

For reference:

- 20 FPS = 50 ms frame interval.
- 40 FPS = 25 ms frame interval.
- 60 FPS = approximately 16.7 ms frame interval.

Moving from 20 to 60 FPS represents 200% more frames per second, not a guaranteed 200% increase in overall phone performance.

Owner acceptance should confirm that the difference is noticeable during normal Nuxel operation.

If performance remains disappointing despite stable zero-copy presentation, investigate the remaining avoidable graphics bottlenecks before finalizing.

---

# 23. STAGE 18 — NORMAL REBOOT PERSISTENCE

After final live deployment, perform at least three successful comparable normal reboots.

For every reboot verify:

- New boot ID.
- Expected kernel identity.
- Expected installed graphics generation.
- Secure lockscreen.
- Touchscreen.
- Automatically started production hardware backend.
- Old CPU presenter inactive.
- Actual working DMA-BUF presentation.
- LTE.
- IMS.
- Audio.
- No failed systemd units.
- No GPU/display kernel faults.
- No unexpected fallback.

Preserve the approximately 28-second ButterSmooth boot baseline.

Investigate repeatable boot regressions.

Do not hide initialization delays outside systemd timing.

Perform a final normal reboot after any changes made during persistence testing.

The new presentation backend must work immediately as part of normal Nuxel startup without manual intervention.

---

# 24. STAGE 19 — COMPLETE GIT DELIVERY

Create:

`docs/performance/18d-zerocopy-break-the-wall/`

Required deliverables:

- FINAL_REPORT.md
- ROOT-CAUSE-EGL-BAD-ALLOC.md
- GPU-MEMORY-ANALYSIS.md
- ALLOCATOR-ARCHITECTURE.md
- DISPLAY-BACKEND-ARCHITECTURE.md
- ZERO-COPY-PROOF.md
- KERNEL-CONFIG-DIFF.md
- KERNEL-BUILD-MANIFEST.json
- MESA-WLROOTS-PATCH-MANIFEST.md
- BUFFER-LIFECYCLE.md
- STABILITY-TESTS.md
- BENCHMARKS.json
- REGRESSION-MATRIX.md
- REBOOT-PERSISTENCE.md
- LIVE-DEPLOYMENT-VERIFICATION.md
- RECOVERY-PROCEDURE.md

Documentation is evidence of completed engineering, not a substitute for completed engineering.

Review the entire implementation.

Run relevant automated tests.

Remove unnecessary experimental artifacts and temporary production overrides.

Preserve useful diagnostic tools.

Verify that no private backups, credentials, personal application data or sensitive logs are committed.

Commit and push:

`cs/perf18d-zerocopy-break-the-wall`

Create a real pull request against main.

Verify the PR number and actual URL.

Do not merge or trigger a release without separate owner authorization.

---

# 25. STAGE 20 — FINAL PARKS AND RECREATION DEMONSTRATION

Once production integration, stability, regression tests and reboot persistence are complete:

Open Stremio on the physical phone.

Use the owner's existing authorized session.

Open the existing Continue Watching entry for Parks and Recreation.

Resume the existing episode from its saved playback position.

Do not reset progress or modify account settings.

Do not install additional providers or bypass content-access restrictions.

Verify:

- Video frames are displayed correctly.
- Hardware presentation remains active.
- No CPU presentation fallback occurs.
- No EGL allocation failure occurs.
- No compositor termination occurs.
- Audio remains functional.
- No new GPU/display faults appear.

Observe sustained playback rather than accepting the first visible frame as success.

Obtain owner confirmation that the episode is visible and audible.

Once verified, leave the episode playing.

Do not reboot, restart the compositor, close Stremio or interrupt playback again.

---

# 26. SINGLE SUCCESS DEFINITION

The mission is FULL_SUCCESS only when:

- The EGL_BAD_ALLOC failure has been resolved.
- The actual allocation/import root cause has been identified and corrected.
- The normal WebKit/Home workload remains functional.
- The production graphics pipeline uses genuine DMA-BUF hardware presentation.
- CPU full-frame copying is eliminated.
- CPU presentation scaling is eliminated.
- GPU rendering remains enabled.
- Buffer synchronization is correct.
- Buffer memory usage is stable.
- The implementation survives sustained realistic workloads.
- Presentation is smooth and measurably improved.
- Display power management works.
- Lockscreen security is preserved.
- Mobile networking remains functional.
- Audio remains functional.
- The old CPU bridge is not active during normal operation.
- The new implementation is canonical and production-default.
- It survives repeated normal reboots.
- Recovery remains available.
- The final implementation is built and deployed live.
- Changes are committed and pushed.
- An actual pull request exists.
- Required owner acceptance has been completed.
- The final Stremio demonstration is successful.

A kernel build alone is not success.

A DRM node alone is not success.

A successful EGL import alone is not success.

One visible frame is not success.

A short 60 FPS test is not success.

An opt-in presenter is not success.

Restoring the CPU bridge is not success.

A report describing how another agent might solve the problem is not success.

---

# 27. ANTI-PREMATURE-TERMINATION EXECUTION CONTRACT

Do not repeatedly reconsider whether to write the final report while actionable implementation work remains.

Maintain a structured engineering task list.

For each failed test:

1. Capture the precise failure.
2. Identify the responsible subsystem.
3. Form a testable root-cause hypothesis.
4. Implement a corrective change.
5. Build the change.
6. Deploy it.
7. Repeat the failing test.
8. Continue to the next unresolved acceptance gate.

If the existing userspace allocator cannot work, implement a compatible allocator.

If Mesa's kbase import path is defective, patch Mesa.

If kbase is defective, patch kbase.

If the kernel lacks required graphics infrastructure, add the infrastructure.

If the headless compositor architecture is unsuitable, implement a native output backend.

If WebKit retains unnecessary GPU allocations, fix the resource management.

If a test fails, recover and continue with a materially different evidence-based implementation.

Do not repeat equivalent failed experiments without new evidence.

The previous mission stopped because the necessary graphics driver and kernel modifications were outside its scope.

They are now inside the authorized scope.

Do not reuse that previous scope limitation as the reason for stopping.

Only a demonstrated external prerequisite, exhausted viable engineering alternatives, inability to safely recover the physical device or indispensable owner-only interaction may prevent further execution.

If genuinely blocked, preserve the known-good system and report the exact unresolved condition and incomplete acceptance criteria. Never falsely declare success.

No unnecessary intermediate handoff.

No scope reduction to an opt-in demo.

No cosmetic replacement of the same underlying CPU pipeline.

No unsafe shortcuts.

One objective.

One working production graphics pipeline.

Complete it.

PERF18D — ZEROCOPY BIZZNIZZ: BREAK THE WALL.

THE PENGUIN SHALL FLY.

