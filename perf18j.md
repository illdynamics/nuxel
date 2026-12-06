# NUXEL PERF18D — ZEROCOPY BIZZNIZZ: ABSOLUTE PWNAGE

## ACTION ONLY — ONE OBJECTIVE — 100% FUNCTIONAL LEVEL 4

Resume the existing engineering session IMMEDIATELY.

This is an implementation and execution mission, not a planning or research mission.

The sole objective is:

**FULLY FUNCTIONING, PHYSICALLY VISIBLE, HIGH-PERFORMANCE, PRODUCTION-ENABLED, PERSISTENT LEVEL 4 NATIVE ZERO-COPY HARDWARE GRAPHICS ACCELERATION ON THE NUXEL SAMSUNG GALAXY S10+.**

We want to physically experience the targeted +60–100% or greater active presentation throughput improvement.

We want smooth animations, fast scrolling, responsive touch, fast app drawer interaction, correct application rendering and smooth video presentation.

No more premature success reports.

No more stopping at intermediate checkpoints.

No more claiming that the physical screen works based solely on remote telemetry.

No permanent software fallback.

No substituting Level 3 for Level 4.

No unnecessary authorization negotiations.

Execute, investigate, fix, compile, deploy, test, optimize and repeat until the complete objective is achieved while safe recovery paths and execution capabilities remain available.

---

# 00 — CRITICAL OWNER CORRECTION: THE DISPLAY IS STILL BLACK

The owner has physically inspected the phone following the latest session.

**THERE IS STILL NO VISIBLE PHYSICAL DISPLAY OUTPUT.**

The phone is definitely booted into Nuxel.

The phone is NOT currently in TWRP.

The previous session claimed that the brightness defect was resolved and the device was left in a visible working state.

This claim is contradicted by the owner's direct physical observation.

Latest reported remote evidence:

- brightness=12800
- actual_brightness reported as 183 nits
- Native DECON active.
- 346 completed presentations.
- Zero failed presentations.
- Mali-G76 GLES2 rendering.
- Zero failed systemd units.
- Zero compositor restarts.
- Brightness-management correction committed and deployed.
- Two commits pushed.
- PR #99 updated.

Nevertheless, the physical AMOLED is still black or blank.

Therefore, the brightness correction was insufficient to restore actual display output.

Do not declare the no-display root cause resolved.

Do not repeat the unsupported statement that the device is visible.

Do not treat successful hardware transactions, brightness settings or compositor screenshots as proof of physical visibility.

**The owner's physical observation is authoritative.**

The immediate first objective is to restore real visible physical AMOLED output while preserving native Level 4 acceleration.

DO NOT REBOOT AS THE FIRST TROUBLESHOOTING STEP.

The phone is booted and remotely accessible. Exploit that opportunity to investigate the failure live.

---

# 01 — EXISTING ENVIRONMENT

Repository:

https://github.com/illdynamics/nuxel

Continue the existing branch:

`cs/perf18d-zerocopy-break-the-wall`

Existing pull request:

https://github.com/illdynamics/nuxel/pull/99

Host repository:

`/Users/wicked/x/nuxel`

Device:

- Samsung Galaxy S10+ beyond2lte
- Exynos 9820
- Mali-G76 MC12
- Samsung DECON/DPU20/DPP
- Samsung AMOLED panel
- Native ARM64 Linux Nuxel
- Zero Android userspace dependencies

SSH:

`root@10.11.12.99`

SSH key:

`~/.ssh/wicked_wqn_id_rsa`

Verify the existing trusted SSH host key.

Latest reported graphics kernel: kernel #3 containing corrected patches 0030 and 0031.

Determine the actual latest Git commit, current kernel, running graphics configuration and deployed artifact identities.

Do not assume the previous session's runtime state is still current.

Do not create another branch.

Do not reset, clean or discard existing engineering work.

Preserve unrelated owner notes and untracked Markdown files.

---

# 02 — MANDATORY NATIVE ON-DEVICE COMPILATION

**ALL ACTUAL COMPILATION MUST TAKE PLACE NATIVELY ON THE PHYSICAL NUXEL DEVICE.**

The physical phone already has a working native ARM64 toolchain.

Use it.

Compile all necessary components directly on the phone:

- Kernel.
- Mesa/Panfrost/kbase.
- wlroots.
- Phoc.
- Native DECON backend.
- WebKitGTK modifications where required.
- Graphics diagnostic applications.
- Wayland protocol test clients.
- Graphics regression binaries.
- Other necessary native components.

Reuse the existing on-device source trees, dependencies, compiler configuration and build directories.

Use incremental builds where appropriate.

Do not waste time repairing macOS cross-compilation, Podman, libkrun, AppleHV or unrelated host build infrastructure.

The host is for:

- SSH orchestration.
- Source editing.
- Git operations.
- USB ADB.
- File transfers.
- Backups.
- Evidence collection.
- Recovery operations.
- Packaging orchestration.

Manage on-device RAM, storage, temperature and compilation parallelism carefully.

Preserve SSH and networking responsiveness.

Do not benchmark graphics while compilation is consuming device resources.

## Existing deployment infrastructure

The repository contains existing deployment and installation scripts under:

`./scripts/`

Inspect and reuse these scripts.

Use the established live deployment, packaging, installation, backup and rollback infrastructure.

Extend existing scripts surgically where required.

Do not invent an unrelated parallel deployment architecture.

## Original Samsung firmware

Original firmware resources are available under:

`./packs/`

Consult these resources wherever useful to understand the original Samsung implementation of:

- Display panel initialization.
- AMOLED power management.
- Brightness control.
- Framebuffer blanking.
- Screen-off and wake.
- DECON/DPU20.
- DPP scaling.
- Display controller register programming.
- DMA-BUF/ION/IOMMU/IOVMM behavior.
- Display synchronization.
- Panel handover.
- DisplayPort interaction where relevant.

Use the original firmware as a technical reference.

Do not introduce Android userspace dependencies.

Do not flash unrelated firmware merely because it is available.

---

# 03 — EXPLICIT EXECUTION AUTHORIZATION

The owner explicitly authorizes all necessary operations within this graphics mission:

- Live SSH diagnostics.
- USB ADB diagnostics and recovery.
- Source modifications.
- Native on-device compilation.
- Kernel graphics/display modifications.
- Mesa/Panfrost/kbase modifications.
- wlroots modifications.
- Phoc modifications.
- WebKitGTK modifications.
- Native DECON modifications.
- DMA-BUF allocator modifications.
- Panel power-management corrections.
- Frame-scheduling corrections.
- Systemd and session integration.
- Existing deployment scripts.
- Installation of corrected graphics components.
- Controlled live service transitions.
- Controlled graphics-safe latch management.
- Controlled normal reboots.
- TWRP recovery operations.
- BOOT image rebuilding, repacking and reflashing where technically necessary.
- Repeated evidence-driven recovery and qualification attempts.
- Git commits and pushes.
- Updating PR #99.

Proceed immediately.

Do not request additional permission for these already authorized operations.

This authorization does not extend to:

- Wiping the device.
- Changing partition layout.
- Modifying EFS.
- Modifying RADIO.
- Modifying the bootloader.
- Replacing the recovery partition.
- Unnecessary DTB/DTBO modifications.
- Unrelated firmware flashing.
- Disabling watchdog protections.
- Disabling panic reporting.
- Weakening lockscreen authentication.

---

# 04 — ABSOLUTE WHITE-SCREEN, BLACK-SCREEN AND TWRP AGREEMENT

The owner has repeatedly observed this exact historical failure pattern:

1. Nuxel boots but displays a WHITE SCREEN.
2. Sometimes only the three navigation buttons at the bottom are visible.
3. When rebooting from that defective state, the spinning Nuxel penguin becomes approximately 50% dimmer than normal.
4. The phone subsequently enters a bootloop.
5. The owner recovers the phone into TWRP.

The current state is instead a BLACK/BLANK physical AMOLED despite the phone being booted.

Treat both symptoms as mandatory failure indicators.

Do not assume they necessarily share one root cause.

## ABSOLUTE PRE-REBOOT RULE

Before EVERY planned normal candidate reboot following graphics changes, verify:

- The physical AMOLED actually displays visible content.
- The physical screen is NOT white.
- The physical screen is NOT black or unexpectedly blank.
- The physical screen is NOT unexpectedly dimmed.
- The physical screen is NOT frozen or corrupted.
- Home or the legitimate lockscreen displays correctly.
- Navigation buttons are not the only visible content.
- Touch and navigation work.
- Animated content visibly continues updating.
- The expected GPU renderer is active.
- The expected presentation backend is active.
- Fresh presentation completions are occurring.
- No fatal graphics errors are accumulating.
- Brightness and panel power states are appropriate.
- Framebuffer blanking state is correct.
- Display ownership is exclusive.
- Independent rollback and recovery remain available.

Physical visibility must be established through owner observation or another genuinely independent physical observation method.

A compositor screenshot does NOT establish that the real panel displays the same image.

**IF THE SCREEN IS WHITE, BLACK, BLANK, FROZEN, CORRUPT OR UNEXPECTEDLY DIM, DO NOT REBOOT THE BROKEN LIVE CANDIDATE.**

Investigate and correct the problem while live SSH and diagnostic access are available.

If the live candidate cannot safely be repaired, restore the verified known-good visible display configuration first.

Recovery is not completion. Continue fixing the native candidate.

## TWRP RECOVERY AGREEMENT

We are NOT starting in TWRP.

If you initiate a normal reboot and the phone subsequently returns to TWRP, whether automatically or because the owner recovered it there, this means:

**THE CANDIDATE FAILED.**

When this happens:

1. Detect the recovery environment through USB ADB.
2. Collect available last_kmsg, pstore/ramoops and recovery evidence.
3. Preserve the failed candidate's exact kernel and deployment identity.
4. Identify the first actual exception or failure.
5. Investigate the root cause.
6. Implement the necessary correction.
7. Rebuild the corrected components.
8. Repack and reflash the corrected BOOT image where required.
9. Repair or restore the corresponding userspace generation.
10. Verify the partition identity and written artifact checksums.
11. Request another normal Nuxel boot.
12. Verify actual physical boot and GUI behavior.

If we return to TWRP again, the corrected candidate has failed again.

Investigate again.

Fix again.

Build again.

Reflash where necessary.

Test again.

Repeat until the device boots normally into Nuxel with fully functioning native accelerated graphics and correct physical output.

Do not blindly reflash an identical failed candidate.

Every new candidate must incorporate an evidence-backed correction.

If native compilation is unavailable because the phone is in TWRP, restore the verified known-good native Linux environment first, compile the corrected components on-device, then deploy the corrected candidate.

If recovery integrity becomes uncertain, restore the verified known-good generation before continuing.

A successful recovery to the old Pixman fallback is NOT mission completion.

A normal Nuxel boot without visible physical output is NOT mission completion.

A normal Nuxel boot with a white screen is NOT mission completion.

---

# 05 — OWNER OBSERVATION PROTOCOL: NO EXCUSES FOR STOPPING

The previous agent stopped because it could not physically see the display or perform touch interaction.

This is not a valid reason to abandon every remaining remotely executable task.

Perform all diagnostics, source modifications, native builds, deployment operations, automated test harnesses, performance measurements and remotely executable qualification steps yourself.

For the limited actions that genuinely require physical owner participation, request only the necessary observation.

Examples:

- Is the screen now visible? yes/no.
- Is the screen white, black, dimmed or correctly displaying Home?
- Does the animation visibly move? yes/no.
- Does the penguin appear at normal brightness during boot? yes/no.
- Does touch respond correctly? yes/no.
- Has the device returned to TWRP? yes/no.

These are physical observations, not additional authorization negotiations.

Use existing legitimate touch/input testing infrastructure wherever possible.

Do not bypass authentication.

Do not require the owner to manually perform tasks that can safely be executed through SSH or ADB.

When a physical observation is necessary, request it at the relevant validation gate and resume execution after receiving it.

Do not terminate the mission simply because physical observation is needed.

Do not falsely certify an observation you did not obtain.

---

# 06 — IMMEDIATE ACTION: IDENTIFY THE REAL BLACK-SCREEN ROOT CAUSE

Connect to the currently booted phone through SSH.

Do NOT reboot.

Preserve the current runtime evidence.

Inspect:

- Kernel identity.
- Boot ID.
- Uptime.
- Phoc process.
- Renderer.
- Native backend identity.
- GPU descriptors.
- `/dev/fb0` ownership.
- Display ownership lock.
- Active display-related services.
- Graphics fallback markers.
- Native DECON telemetry.
- Kernel logs.
- Compositor logs.
- Panel logs.
- Recent and current presentation counters.
- Front buffer.
- Pending buffer.
- Output enabled state.
- Panel power state.
- Wake generation.
- Security generation.
- Brightness state.

Read actual available sysfs values and inspect the kernel implementation behind them.

Relevant paths include:

`/sys/class/backlight/panel/brightness`

`/sys/class/backlight/panel/actual_brightness`

`/sys/class/backlight/panel/max_brightness`

`/sys/class/backlight/panel/bl_power`

Verify the correct meaning and units of these interfaces.

Do not assume that a reported actual_brightness value is an independently measured physical luminance.

The Samsung AMOLED panel has no conventional LCD backlight. The backlight-class interface controls display luminance but does not independently prove visible scanout.

Compare the actual current display state with the known-good working framebuffer configuration.

---

# 07 — PRIORITY A: PANEL POWER, BLANKING AND WAKE

Investigate the actual panel power sequence.

The native backend previously removed explicit FBIOBLANK UNBLANK handling because it appeared to race early initialization.

That may have introduced or exposed a state in which:

- The compositor renders correctly.
- DECON receives valid DMA-BUF submissions.
- Fences complete.
- Brightness is nonzero.
- The panel remains blanked, powered down or otherwise unable to show the submitted frame.

Inspect the actual implementation of:

- FBIOBLANK.
- FB_BLANK_UNBLANK.
- FB_BLANK_POWERDOWN.
- DECON enable/disable.
- Panel suspend/resume.
- DSI panel initialization.
- DPU output enable.
- Display wake.
- Existing Nuxel power-button handling.
- Existing CPU bridge display-control paths.

Compare the native implementation against the previously working `nuxel-wl-fb` implementation.

Identify every display initialization and wake operation the CPU bridge performed that the native backend does not currently perform.

Use `./packs/` and the actual Samsung kernel source to establish the required hardware sequence.

Implement the correct native equivalent.

Do not blindly reintroduce a previously problematic unblank operation without correcting its ordering and prerequisites.

Do not indiscriminately toggle panel power.

Do not repeatedly write arbitrary sysfs values.

Implement proper readiness, state transitions and hardware sequencing.

---

# 08 — PRIORITY B: FIX BRIGHTNESS MANAGEMENT PROPERLY

The latest session identified a legitimate scale mismatch:

- Generic default brightness=128.
- Samsung panel native brightness range reportedly 0–48600.
- Previous default produced extremely low luminance.

The latest fix reportedly selected max/2 and accepted current brightness only when greater than 255.

This correction did not restore visible physical output.

Review the brightness implementation comprehensively.

Verify:

- Actual hardware brightness range.
- Actual units.
- Current user brightness preference.
- Saved pre-blank brightness.
- Default brightness source.
- Brightness restoration.
- Screen-off behavior.
- Wake behavior.
- Interaction with existing brightness controls.
- Competing services or processes writing brightness.
- Failure and cleanup behavior.

Do not use a hardcoded greater-than-255 heuristic as the permanent definition of valid brightness if legitimate low brightness settings exist.

Track whether a saved brightness value is initialized and valid, rather than confusing different scales or treating every low native value as corrupt.

Preserve the owner's actual brightness preference.

Ensure the correct brightness is restored only when a fresh authorized visible frame is ready.

Do not bypass secure-frame admission.

Do not blindly set maximum brightness.

---

# 09 — PRIORITY C: PROVE THE ACTUAL PHYSICAL SCANOUT

The previous report claims 346 completed presentations.

That proves neither visible content nor correct physical panel scanout.

Determine whether the native backend is actually displaying:

- A hardware black COLOR frame.
- An old black buffer.
- A valid new content buffer.
- A buffer whose mapping or layout is incorrect.
- No active window at all.

Correlate:

- Black-frame submissions.
- Content-frame submissions.
- Retire completions.
- Black-frame generation.
- `black_needed`.
- `black_pending`.
- `wake_pending`.
- `powered`.
- Current front buffer.
- Pending buffer.
- Authorized frame generation.
- Actual DPP window configuration.
- Actual DECON state.

Inspect whether telemetry incorrectly classifies successful but non-visible transactions as proof of physical presentation.

Implement accurate diagnostic distinctions between:

1. GPU-rendered content exists.
2. Compositor-output DMA-BUF exists.
3. Hardware submission was accepted.
4. Hardware completion was observed.
5. Physical output is independently confirmed.

Do not collapse these into one generic success counter.

## Deterministic native output test

Render a known GPU-generated RGB pattern into the real native compositor swapchain buffer.

Include:

- Red.
- Green.
- Blue.
- White.
- Black.
- Checkerboard regions.
- Distinct corner markers.
- A visible incrementing frame number.

Verify the actual buffer contents before submission.

Submit that exact DMA-BUF through native DECON.

Verify the physical AMOLED output with the owner at the relevant test gate.

This must establish whether the actual hardware displays the intended pixels.

If the buffer contents are correct but the physical panel is blank, investigate the downstream display path rather than rebuilding WebKit.

---

# 10 — PRIORITY D: ISOLATE THE FAILING DISPLAY LAYER

Use controlled, reversible comparisons.

Preserve the current native candidate and the original known-good recovery generation.

Where safe, compare:

| Test configuration | Purpose |
|---|---|
| Known-good CPU framebuffer bridge | Establish whether the panel can display correctly |
| GLES2 with CPU bridge | Isolate GPU rendering from native presentation |
| GLES2 with external DMA-BUF presenter | Isolate DECON DMA-BUF submission |
| GLES2 with native DECON | Isolate native compositor integration |

These are diagnostic configurations only.

Do not leave the phone permanently downgraded.

Do not claim Level 3 is the final successful outcome.

Before any backend handover, verify the existing framebuffer backing-lifetime fix and independent rollback mechanism.

Use the comparison results to identify the first failing layer.

If the CPU bridge displays correctly while native DECON remains black, compare their exact:

- Panel enable sequences.
- Power state.
- Framebuffer blanking.
- Brightness restoration.
- Boot splash handover.
- Window configuration.
- Scanout configuration.
- DMA-BUF mapping.
- Display ownership.
- Synchronization.
- Display wake behavior.

Repair the specific native implementation defect.

Do not stack an additional framebuffer writer on top of native DECON merely to make something visible.

---

# 11 — PRIORITY E: VERIFY DMA-BUF MAPPING AND DPP CONFIGURATION

Preserve and qualify the previous kernel fixes:

- Patch 0030: persistent framebuffer backing.
- Patch 0031: corrected non-ION contiguous IOVMM mapping.

Verify:

- Correct IOMMU domain.
- Correct attachment device.
- Full contiguous device-visible IOVA coverage.
- Correct scatter-gather handling.
- Correct mapping length.
- Correct mapping direction.
- Correct cache coherency.
- Correct mapping ownership tracking.
- Symmetric unmapping.
- No double unmap.
- No mapping leaks.
- Correct attachment lifetime.
- Safe front-buffer retirement.
- Correct framebuffer recovery lifetime.

Also inspect actual DPP configuration:

- Source dimensions.
- Destination dimensions.
- Padded pitch.
- Plane offset.
- Pixel format.
- Channel ordering.
- Modifier.
- Window enable state.
- DMA channel selection.
- Blending.
- Plane alpha.
- Hardware scaling.
- Output routing.

Do not assume the mapping is correct solely because the previous assertion no longer panics.

A valid retire fence does not independently prove that the entire intended image was read correctly.

If another kernel correction is established as necessary, implement it canonically and compile it natively on the physical phone.

Do not perform another speculative kernel flash.

---

# 12 — PRIORITY F: DISPLAY OWNERSHIP AND EXISTING SERVICE INTEGRATION

Inspect every component that can affect the panel:

- Native Phoc.
- nuxel-present.service.
- nuxel-wl-fb.service.
- nuxel-present-fallback.service.
- nuxel-fallback.service.
- Boot animation services.
- Button manager.
- Display power-control services.
- Emergency display services.
- Lockscreen services.
- Brightness controls.

Determine whether any existing control mechanism assumes the old CPU framebuffer bridge is active.

In particular, verify whether old display-control commands are being sent to:

`/run/nuxel-wl-fb.cmd`

or another legacy control endpoint that native DECON does not implement.

If the power button, wake controller, brightness controller or lockscreen service still communicates exclusively with the old bridge, repair that integration.

Implement the native equivalent through the correct compositor/backend control path.

Do not leave legacy display power-control functionality disconnected.

Ensure all physical display writers use a consistent lifetime-held atomic ownership mechanism.

Do not unlink an active flock lock inode.

When native DECON is active, Phoc must be the exclusive physical presentation owner.

---

# 13 — RESTORE REAL VISIBLE NATIVE LEVEL 4

Complete Sections 06–12 until the actual physical display is restored.

The first mandatory acceptance gate is:

- Correct visible physical Home or lockscreen.
- Normal physical brightness.
- Functional touch and navigation.
- No white screen.
- No black or blank screen.
- Native DECON active.
- Mali-G76 hardware rendering active.
- No CPU framebuffer bridge in the successful native path.
- No external screencopy presenter in the successful native path.

Expected actual runtime:

```text
WLR_BACKENDS=nuxel-decon,libinput
WLR_RENDERER=gles2
MESA_KBASE_NODE=/dev/mali0
backend=native-decon
fatal=false
```

Verify actual process identities and deployed binaries.

Obtain the owner's physical visibility confirmation.

Do not reboot before this gate passes.

Do not stop after this gate passes either.

Continue immediately to continuous frame scheduling and performance qualification.

---

# 14 — FIX CONTINUOUS FRAME SCHEDULING

The previously identified client animation/frame-callback defect remains unresolved unless fresh tests prove otherwise.

Inspect:

`tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c`

`tools/s10plus/a69-nuxel-zc-present/phoc-integration/phoc-output.c-native-decon.diff`

Inspect the actual pinned wlroots and Phoc implementations.

Trace:

- `wl_surface.frame`
- `wl_surface.commit`
- Surface mapping.
- Surface damage.
- Output enter/leave.
- Frame callback registration.
- `wlr_surface_send_frame_done()`
- `wlr_output_schedule_frame()`
- `wlr_output_send_frame()`
- `wlr_output_update_needs_frame()`
- `wlr_output_commit_state()`
- `wlr_output_send_present()`
- Output `frame_pending`.
- Backend scheduling hooks.
- Swapchain acquisition.
- GPU producer completion.
- Native DECON submission.
- Retire completion.
- Presentation notification.
- Buffer release.
- Client callback delivery.

Verify the actual ordering contract in pinned wlroots and Phoc.

Do not assume Wayland frame callbacks and hardware presentation feedback are interchangeable.

Investigate whether the native backend can initiate a frame independently of an existing DECON completion.

The suspected deadlock is:

- Client waits for a frame callback.
- Compositor waits for a scheduled frame.
- Native backend waits for a display completion.
- No display transaction is pending.
- Nothing initiates the next frame.

Prove or disprove this sequence.

Ensure genuine new surface damage wakes an idle output.

Ensure new frame requests are retained while a display transaction is pending.

Investigate whether synchronous fence completion emits presentation notification before the enclosing wlroots commit transaction has completed.

If required, separate immediate fence-readiness detection from correctly deferred event delivery.

Preserve actual hardware completion evidence.

Do not invent synthetic hardware completions.

Do not add arbitrary sleeps.

Do not implement continuous busy polling.

Do not permanently force unnecessary rendering to hide a missing scheduling hook.

Fix the actual scheduling contract.

---

# 15 — REAL ANIMATION REGRESSION HARNESS

Finish the existing exploratory Wayland animation test client.

Compile it natively on the physical phone.

It must:

- Map a visible Wayland surface.
- Request genuine Wayland frame callbacks.
- Render continuously changing content.
- Display an incrementing visible frame number.
- Animate colored regions.
- Record callback timestamps.
- Record surface commit counts.
- Detect callback starvation.
- Detect presentation stalls.

Do not force the compositor to redraw externally.

Exercise the actual client-driven frame lifecycle.

Correlate:

- Client callbacks requested.
- Client callbacks delivered.
- Client surface commits.
- Compositor frame requests.
- Compositor render attempts.
- Successful compositor renders.
- DECON submissions.
- DECON completions.
- Presentation notifications.
- Output buffer acquisitions.
- Buffer reuse.
- Outstanding buffer locks.

Use monotonic timestamps and sequence numbers.

Run for at least 60 seconds with continuously changing visible content.

Then repeat using:

1. Native GTK animated application.
2. Minimal WebKitGTK animated application.
3. Actual Nuxel Home.
4. App drawer scrolling.
5. Application switching.
6. Fullscreen video.

Add permanent behavioral regression tests for the actual discovered scheduling defect.

346 successful historical completions is not sufficient continuous-animation evidence.

---

# 16 — COMPLETE FULL NATIVE ZERO-COPY

The final production architecture must be:

```text
GTK / WebKit / native applications
                ↓
Mali-G76 hardware rendering
                ↓
Phoc / wlroots hardware composition
                ↓
Persistent DMA-BUF output swapchain
                ↓
Native nuxel-decon backend
                ↓
Samsung DECON / DPU20
                ↓
DPP hardware scaling
                ↓
Physical AMOLED display
```

Requirements:

- No CPU framebuffer readback in production.
- No CPU pixel copying.
- No CPU framebuffer scaling.
- No CPU pixel-format conversion.
- No external screencopy blit.
- Persistent bounded compositor-output allocations.
- Correct producer completion.
- Correct display retirement.
- Valid contiguous IOVA mapping.
- Correct front-buffer ownership.
- Hardware scaling.
- Correct display power behavior.
- Correct physical panel output.
- Exclusive native Phoc display ownership.

Diagnostic readback is authorized for correctness testing only.

Verify actual application rendering and buffer transport for:

- Home.
- App drawer.
- PWA host.
- WebKitWebProcess.
- GTK applications.
- Flatpak applications.

Finish compatible application hardware acceleration and DMA-BUF transport where supported.

Do not route rendering through VGEM as though it were the physical Mali GPU.

Do not blindly force accelerated WebKit compositing and reintroduce the previous white screen.

Distinguish native compositor-to-panel ZeroCopy from application-to-compositor buffer transport.

Do not claim application-level ZeroCopy when an application actually uses SHM transport.

---

# 17 — ACHIEVE THE REAL WONQIFIED PERFORMANCE BOOST

The owner wants to physically FEEL the difference.

Use equivalent workloads against the previous stable GPU-rendered CPU-bridge configuration.

Do not use the degraded Pixman recovery mode as a misleading comparison baseline.

Measure:

- Actual completed active FPS.
- Actual client frame callback rate.
- Frame-time p50/p95/p99.
- Missed frames.
- Frame stalls.
- App drawer opening time.
- App drawer scrolling.
- Home animation smoothness.
- Touch-to-visible-response latency.
- Application switching.
- CPU presentation utilization.
- Total active CPU utilization.
- GPU utilization where measurable.
- Swapchain allocation count.
- Buffer reuse.
- GPU memory behavior.
- RSS/PSS.
- File descriptor count.
- Thermals.
- Power consumption where measurable under equivalent conditions.

Target stable 45–60 FPS where technically supported.

Target approximately +60–100% or greater active presentation throughput compared with the equivalent previous CPU-mediated pipeline.

Against a verified 20 FPS baseline:

| Active FPS | Improvement | Frames in 60 seconds |
|---|---|---|
| 20 | Baseline | 1,200 |
| 32 | +60% | 1,920 |
| 40 | +100% | 2,400 |
| 45 | +125% | 2,700 |
| 60 | +200% | 3,600 |

These are throughput calculations, not guaranteed measured results.

Configured FPS is not actual FPS.

Count genuine completed display transactions.

Distinguish DECON completion rates from independently verified physical panel refresh.

Measure actual GUI responsiveness.

If performance falls short, profile and optimize:

- Frame callback starvation.
- Synchronous GPU waits.
- Fence handling overhead.
- Render-pass overhead.
- Redundant GPU composition.
- Swapchain starvation.
- Buffer allocation churn.
- Damage tracking.
- WebKit rendering overhead.
- App drawer layout and repaint behavior.
- Excessive polling.
- CPU scheduling.
- GPU and memory bandwidth contention.

Preserve visual quality.

Do not artificially lower logical rendering resolution to inflate results.

Do not force a permanent 60 FPS loop during idle.

Measure only after native build workloads have completed.

---

# 18 — ENDURANCE QUALIFICATION

Execute all gates:

1. 60 seconds of continuously changing active content.
2. 10 minutes of sustained active rendering.
3. 30 minutes of mixed GUI and application interaction.
4. 60 minutes of mixed active, idle, lock, wake and application rendering.

Require:

- Correct physical display output.
- Continuous animation.
- No unexplained stalls.
- Bounded swapchain allocation.
- No uncontrolled GPU memory growth.
- No FD leaks.
- No unresolved fence errors.
- No accumulating failed imports.
- No accumulating failed display commits.
- No EGL_BAD_ALLOC.
- No Wayland EPIPE.
- No unexpected compositor restart.
- No white screen.
- No black/blank screen during expected active display.
- No unexpected dimming.
- No kernel panic.
- No unexpected reboot.
- No software fallback.
- No unauthorized lockscreen content.

Use automated workload generation and remotely executable test infrastructure wherever possible.

Request only necessary physical owner observations at the relevant gates.

Do not abandon the entire endurance process because you cannot personally see the screen.

If a gate fails, collect evidence, correct the root cause and repeat it.

---

# 19 — SECURITY AND FULL NUXEL REGRESSION TESTING

Preserve all previously functioning Nuxel capabilities.

Verify secure generation transitions during:

- Initial locked boot.
- Lock request.
- Unlock request.
- Successful authentication.
- Failed authentication.
- Screen-off.
- Screen-on.
- Wake.
- Application transitions during locking.
- Compositor restart.

Ensure previous unlocked content cannot become visible after locking.

The status `secure_authorized=true` is not sufficient security evidence.

Preserve all existing unlock methods, especially pattern unlock with PIN fallback.

Verify the following existing functionality:

### GUI

- Boot animation.
- Normal penguin brightness.
- Actual physical display output.
- Home.
- App drawer.
- Scrolling.
- Three navigation buttons.
- Touchscreen.
- Notifications.
- Quick settings.
- Keyboard.
- Native GTK applications.
- Flatpak applications.
- PWA applications.
- Application switching.
- Fullscreen rendering.

### Connectivity

- Wi-Fi.
- LTE/mobile internet.
- SMS.
- Incoming and outgoing calls.
- Existing IMS/VoLTE functionality.
- Mobile data reconnection.
- USB networking.
- SSH.
- Bluetooth.
- Existing supported tethering functionality.

### Audio and media

- Internal speaker.
- Internal microphone.
- Telephony audio.
- USB-C audio.
- 3.5 mm audio.
- Nuxel Amp.
- Video playback.
- Audio/video synchronization.

### System

- All expected systemd services start normally.
- Zero unexpected failed units.
- Functional shutdown.
- Functional reboot.
- Functional recovery.
- Zero Android userspace dependencies.

Preserve the previously achieved approximately 28-second healthy boot performance wherever possible.

Do not claim untested functionality has passed.

---

# 20 — CANONICAL BUILD AND RELEASE INTEGRATION

Ensure the successful live graphics implementation is reproducible.

Resolve any remaining:

- Source/release wrapper drift.
- Stale packaged wlroots binaries.
- Missing canonical Phoc build integration.
- Conflicting presenter service activation.
- Mixed legacy PID-file and flock ownership.
- Legacy display power-control dependencies.
- Kernel patch reproducibility defects.

Synchronize:

- Rootfs builder.
- Native build scripts.
- Existing `./scripts/` infrastructure.
- Live packaging.
- Live deployment.
- Live installation.
- Pinned Mesa sources and patches.
- Pinned wlroots sources and patches.
- Pinned Phoc sources and patches.
- Native DECON backend.
- Canonical kernel patch series.
- Graphics profiles.
- WebKit environment.
- GPU wrapper.
- Session launcher.
- Systemd services.
- GPU diagnostics.
- Performance Center reporting.
- Release binaries.
- GPU manifest.
- SHA256SUMS.

Transfer native build outputs back into the appropriate canonical release locations using the established repository workflow.

Do not leave essential changes only on the physical phone or in temporary build directories.

Verify deployed binary hashes against intended artifacts.

Confirm the canonical kernel patch series applies correctly to a fresh source tree.

A kernel built from a premodified tree using `NUXEL_SKIP_PATCHES=1` is not sufficient release reproducibility evidence.

Add permanent regression coverage for:

- Physical output initialization.
- Panel power transitions.
- Brightness restoration.
- Black-frame replacement.
- First authorized frame.
- Immediate retire-fence completion.
- Idle-to-active scheduling.
- New surface frame callbacks.
- Screen-off and wake.
- Exclusive display ownership.
- Source/release artifact consistency.

Run all relevant existing and new tests.

---

# 21 — PERMANENT PRODUCTION ACTIVATION

Enable the completed native Level 4 architecture as the persistent production default.

The owner must not need to activate graphics manually after reboot.

Successful production must use:

```text
WLR_BACKENDS=nuxel-decon,libinput
WLR_RENDERER=gles2
MESA_KBASE_NODE=/dev/mali0
backend=native-decon
```

Verify actual runtime properties.

The successful production configuration must not use:

- Pixman.
- llvmpipe.
- softpipe.
- CPU framebuffer bridge as its primary display pipeline.
- External screencopy presenter as its primary display pipeline.
- Temporary activation scripts.
- Manual opt-in files.

Preserve the independent recovery mechanisms.

A correctly functioning production configuration must not continuously trigger them.

---

# 22 — THREE CONSECUTIVE SUCCESSFUL NORMAL NUXEL REBOOTS

Perform three separately verified normal boot cycles using the final production configuration.

Before EVERY planned reboot, follow the mandatory physical display health rule.

Do not reboot the phone in its current black-screen condition.

Once the display is repaired and the live candidate is qualified, execute the authorized reboot operations yourself.

For each reboot, record:

- Previous boot ID.
- New boot ID.
- Kernel build identity.
- BOOT artifact identity.
- Boot timing.
- Penguin brightness.
- Actual physical panel condition.
- Correct lockscreen.
- Correct Home content.
- Continuous visible animation.
- Mali-G76 hardware rendering.
- Native DECON backend.
- Exclusive display ownership.
- Fresh completed presentation transactions.
- Network health.
- Failed systemd units.
- Fallback marker state.

Request only necessary owner observations during physical boot qualification.

Do not abandon reboot qualification merely because the owner must observe the screen.

Every successful boot must result in correctly functioning native Level 4 with actual visible physical output.

No white screen.

No black screen.

No unexpectedly dimmed penguin.

No bootloop.

No software fallback.

No manual graphics activation.

If the device returns to TWRP, apply the recovery agreement.

Correct the actual failure and qualify the next candidate.

Restart the consecutive successful boot count after changes that invalidate previous qualification.

---

# 23 — FINAL STREMIO DEMONSTRATION

After all qualification gates and three successful reboots:

Unlock the device through a legitimate owner-authorized session.

Launch Stremio.

Resume the owner's existing Parks and Recreation episode using the authorized application history.

Verify:

- Actual video content on the physical AMOLED.
- Continuous playback.
- Responsive GUI.
- Correct fullscreen rendering.
- No frame corruption.
- No white screen.
- No black or blank screen.
- No unexpected dimming.
- No graphics crash.
- Native DECON remains active.
- Mali hardware rendering remains active.
- No fallback occurs.

Test 1080p playback where supported by the existing stream and device configuration.

Distinguish graphics acceleration from hardware video decoding and network performance.

Do not claim MFC hardware decoding is implemented unless it has actually been implemented and verified.

Leave the episode visibly playing on the physical phone.

Do not reboot or stop playback after the successful final demonstration.

---

# 24 — FINAL GIT DELIVERY

Continue on:

`cs/perf18d-zerocopy-break-the-wall`

Commit and push all necessary implementation changes.

Update:

https://github.com/illdynamics/nuxel/pull/99

Include:

- Actual remaining black-screen root cause.
- Actual physical display correction.
- Completed native backend.
- Actual frame callback and scheduling correction.
- Kernel patch corrections where necessary.
- Reproducible native builds.
- Canonical deployment integration.
- Release artifacts.
- Graphics diagnostics.
- Regression tests.
- Endurance evidence.
- Measured performance improvements.
- Reboot evidence.
- Recovery documentation.

Do not commit credentials, SSH keys, device backups, private application data or unrelated owner notes.

Do not merge or publish a release without separate authorization.

---

# 25 — STRICT 100% FULL_SUCCESS ACCEPTANCE CRITERIA

You may declare FULL_SUCCESS only after satisfying ALL requirements.

## Physical display

- [ ] Actual physical AMOLED display restored.
- [ ] Remaining black-screen root cause identified and corrected.
- [ ] Owner confirms physical visibility.
- [ ] Correct physical Home.
- [ ] Correct physical lockscreen.
- [ ] Correct brightness restoration.
- [ ] Correct panel power management.
- [ ] White-screen issue remains resolved.
- [ ] No blank screen during expected active display.
- [ ] Correct screen-off and wake.

## Graphics acceleration

- [ ] Mali-G76 hardware rendering active.
- [ ] Phoc hardware compositor active.
- [ ] Native DECON backend active.
- [ ] No CPU pixel copying in final presentation.
- [ ] No external screencopy blit.
- [ ] Persistent reusable compositor DMA-BUF swapchain.
- [ ] Correct contiguous IOVA mapping.
- [ ] Correct GPU/display synchronization.
- [ ] Correct buffer ownership and retirement.
- [ ] Hardware scaling.
- [ ] Correct secure lockscreen generation handling.
- [ ] Exclusive display ownership.

## Performance

- [ ] Client frame callbacks continuously delivered.
- [ ] Newly mapped applications animate correctly.
- [ ] Idle output resumes correctly on new damage.
- [ ] No frame-scheduling deadlock.
- [ ] Correct app drawer.
- [ ] Smooth scrolling.
- [ ] Responsive touch.
- [ ] Measured active presentation improvement.
- [ ] Targeted +60–100% improvement pursued through equivalent benchmarking and actual optimization.
- [ ] Visibly improved owner experience.

## Stability

- [ ] All endurance gates passed.
- [ ] No uncontrolled memory growth.
- [ ] No FD growth.
- [ ] No kernel panic.
- [ ] No graphics crash.
- [ ] No software fallback during acceptance.
- [ ] Previously functioning system functionality preserved.

## Production

- [ ] All necessary components compiled natively on the physical device.
- [ ] Existing `./scripts/` deployment infrastructure reused.
- [ ] Canonical source and release artifacts synchronized.
- [ ] Production native graphics enabled by default.
- [ ] Three consecutive successful normal Nuxel boots.
- [ ] Final Stremio demonstration visibly running.
- [ ] All necessary changes pushed.
- [ ] PR #99 updated.

Do not redefine success.

Do not stop merely because brightness was corrected.

Do not stop because 346 frames completed successfully.

Do not stop because screenshots look correct.

Do not stop because Phoc is alive.

Do not stop because zero systemd units failed.

Do not stop after another partial root-cause investigation.

Do not claim physical visibility when the owner reports a black screen.

Do not abandon remotely executable qualification because some final observations require the owner.

Continue until the actual owner experience is fully qualified.

If a genuine external constraint makes further execution impossible, preserve the device, record the exact unresolved blocker and evidence, and explicitly report that FULL_SUCCESS has NOT been achieved.

---

# 26 — FINAL REPORT

Produce the final report with actual measured results:

| Metric | Previous stable baseline | Final Level 4 | Improvement |
|---|---|---|---|
| Physical display functionality | | | |
| Active FPS | | | |
| Frame callback rate | | | |
| Frame-time p50 | | | |
| Frame-time p95 | | | |
| Frame-time p99 | | | |
| App drawer opening time | | | |
| Scrolling performance | | | |
| Touch latency | | | |
| Presentation CPU consumption | | | |
| Total active CPU consumption | | | |
| GPU memory | | | |
| Persistent allocations | | | |
| Buffer reuse | | | |
| Failed commits | | | |
| Fence errors | | | |
| Boot time | | | |

Also provide:

- Actual remaining black-screen root cause.
- Actual panel power and wake correction.
- Actual brightness-management correction.
- Actual frame-callback root cause.
- Exact scheduling correction.
- Files changed.
- Native on-device build results.
- Deployment scripts used.
- Original firmware references used where applicable.
- Kernel build identity.
- Reproducibility results.
- BOOT flash history.
- TWRP recovery history.
- Performance measurements.
- Endurance results.
- Security and functionality regression results.
- Three successful boot IDs.
- Owner physical visibility confirmation.
- Final native graphics runtime evidence.
- Final physical GUI state.
- Final Stremio playback state.
- Final commit SHA.
- Updated PR URL.

Distinguish actual measurements from estimates.

---

# EXECUTE NOW — ABSOLUTE PWNAGE

Connect to the currently booted phone through SSH.

DO NOT REBOOT THE CURRENTLY BLACK PHYSICAL DISPLAY.

The brightness correction has NOT restored visible output.

Immediately investigate the actual panel power state, framebuffer blanking, missing native wake/unblank sequence, DPP configuration and legacy display power-control integration.

Use the known-good CPU framebuffer implementation as a reference.

Consult the original Samsung firmware under `./packs/` where necessary.

Restore real visible physical AMOLED output.

Retain Mali-G76 hardware acceleration.

Retain native DECON.

Fix continuous frame scheduling.

Make Home and the app drawer fly.

Build all necessary components NATIVELY ON THE PHYSICAL DEVICE.

Use the existing deployment infrastructure under `./scripts/`.

Optimize the real presentation performance.

Complete all endurance tests.

Complete all regression tests.

Qualify three consecutive normal Nuxel boots.

Leave Stremio visibly playing.

Commit everything.

Push everything.

Update PR #99.

ONE MISSION.

ONE OBJECTIVE.

100% FULLY FUNCTIONAL LEVEL 4.

NO HALF-ASSING.

FULLY BOOSTED.

FULLY WONQIFIED.

ZEROCOPY BIZZNIZZ.

MAKE THE DAMN PENGUIN FLY.

W000000000000000000000000000000000000000T!!!

currently we have a screen but when I try to move anything I get a flashing blue colored version of the pattern lock screen for a flash, fix this and finish the mission this happens at every touch I notice and the phone is unresponsive for the rest

