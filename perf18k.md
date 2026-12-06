# NUXEL PERF18K — ZEROCOPY BIZZNIZZ: FINISH THE LAST BOSS

## ACTION ONLY — ONE OBJECTIVE — FULL LEVEL 4

Resume the existing engineering session IMMEDIATELY.

The owner has physically confirmed a major breakthrough:

THE AMOLED DISPLAY IS NOW VISIBLE.

THE APP ICONS MOVE EXTREMELY SMOOTHLY.

The owner can see the potential accelerated performance.

However, the physical output currently contains overlapping, stale and incorrect screen content. A blue-tinted version of the real screen flashes through the apparently frozen GUI during touch interaction.

The power button also fails to turn off the physical display.

The remaining mission is to correct these presentation, drawing, buffer ownership and display-control defects, then finish the entire Level 4 graphics mission.

ONE OBJECTIVE:

**100% FUNCTIONAL, CORRECT, SMOOTH, SECURE, PERSISTENT, PRODUCTION-READY NATIVE LEVEL 4 ZERO-COPY HARDWARE GRAPHICS ACCELERATION.**

No more intermediate checkpoint responses.

No permanent fallback.

No Level 3 substitution.

No stopping after identifying a root cause.

No declaring success based on telemetry while the physical display remains incorrect.

No unnecessary authorization negotiations.

Execute, investigate, fix, compile, deploy, test, optimize and repeat until the mission is genuinely complete, subject to safe recovery and actual execution capabilities.

---

# 00 — NEW OWNER OBSERVATIONS ARE AUTHORITATIVE

The owner reports:

- Physical AMOLED now displays content.
- Normal-looking GUI content appears to be stale or fake.
- Touch interaction produces a brief blue-colored flash of the actual current screen.
- The pattern lockscreen briefly appears in blue.
- Pattern authentication works.
- The owner successfully unlocked the phone.
- The app drawer can appear.
- Application icons move EXTREMELY SMOOTHLY during interaction.
- Multiple application icon positions and Home elements appear superimposed.
- The Nuxel logo appears underneath or through the app drawer.
- The physical power button cannot turn off the display correctly.

The owner supplied two physical photographs showing overlapping screen content.

This is NOT a successful physical presentation state.

This is NOT merely a brightness issue.

This is NOT necessarily the previously resolved fd-0 import error.

This is NOT necessarily a genuine 1 Hz panel refresh issue.

The owner can see smooth moving icons, so independently establish the actual physical refresh behavior before treating Samsung LPM/doze as the primary blocker.

A real rendered surface appears to flash through stale content.

Investigate the actual presentation conflict immediately.

---

# 01 — REPOSITORY AND DEVICE

Repository:

https://github.com/illdynamics/nuxel

Continue branch:

`cs/perf18d-zerocopy-break-the-wall`

Independent GitHub audit head:

`2d83d6430792900ba7b52ad3e18fc033086efd6b`

Previous reported implementation commit:

`640f0d4c`

Existing PR:

https://github.com/illdynamics/nuxel/pull/99

Host repository:

`/Users/wicked/x/nuxel`

Device:

- Samsung Galaxy S10+ beyond2lte
- Exynos 9820
- Mali-G76 MC12
- Samsung DECON/DPU20/DPP
- AMOLED command-mode panel
- Native ARM64 Linux Nuxel

SSH:

`root@10.11.12.99`

SSH key:

`~/.ssh/wicked_wqn_id_rsa`

Verify the existing trusted host key.

Determine actual local and remote branch identity.

Preserve unrelated owner files and engineering Markdown notes.

Do not create another branch.

Do not merge PR #99.

Do not unnecessarily discard previously successful implementation work.

---

# 02 — MANDATORY NATIVE ON-DEVICE BUILD STRATEGY

ALL ACTUAL COMPILATION MUST TAKE PLACE NATIVELY ON THE PHYSICAL NUXEL PHONE.

The device already has a working native ARM64 toolchain.

Use it.

Compile all necessary components directly on-device:

- Kernel.
- Mesa/Panfrost/kbase.
- wlroots.
- Phoc.
- Native DECON backend.
- WebKitGTK modifications where required.
- Wayland diagnostics.
- Regression tests.
- Native graphics test applications.

Reuse existing on-device source trees and build directories.

Use incremental builds wherever possible.

Do not waste time on macOS cross-compilation, Podman, libkrun, AppleHV or unrelated host build infrastructure.

The host machine is for repository management, source editing, SSH orchestration, file transfer, USB ADB, packaging orchestration and recovery.

Existing deployment scripts are located under:

`./scripts/`

Inspect and reuse the established scripts.

Extend them surgically when necessary.

Original Samsung firmware resources are located under:

`./packs/`

Consult these resources wherever necessary to understand:

- DECON ioctl semantics.
- DPP window configuration.
- FBIOPAN_DISPLAY behavior.
- Framebuffer backing allocation.
- DMA-BUF mapping.
- Samsung HWC presentation behavior.
- Panel power management.
- TE interrupts.
- LPM/doze behavior.
- Display wake.
- DSI refresh mode.
- Original firmware display initialization.

Use these resources as technical references.

Do not introduce Android userspace dependencies.

Do not flash unrelated firmware.

Manage native build resource usage carefully. Do not contaminate performance benchmarks with active compilation workloads.

---

# 03 — MANDATORY PRE-REBOOT AND TWRP AGREEMENT

The historical failure sequence was:

1. Nuxel boots but displays a WHITE SCREEN.
2. Sometimes only the three navigation buttons appear.
3. When rebooting, the spinning penguin becomes approximately 50% dimmer than normal.
4. The phone bootloops.
5. The phone is recovered into TWRP.

The phone is currently booted into Nuxel.

WE ARE NOT IN TWRP.

DO NOT REBOOT THE CURRENTLY CORRUPTED DISPLAY AS THE FIRST TROUBLESHOOTING STEP.

The present state is extremely valuable for live diagnostics.

Before EVERY planned normal candidate reboot, physically verify:

- No white screen.
- No black or blank screen.
- No unexpectedly dimmed screen.
- No duplicated icons.
- No stale screen overlays.
- No blue or red flashes.
- Correct actual Home or lockscreen content.
- Correct continuous animation.
- Correct touch response.
- Correct power-button screen-off and wake.
- Native DECON active.
- Mali-G76 hardware rendering active.
- Exclusive display ownership.
- Safe independent rollback available.

If physical output is white, black, corrupt, frozen, unexpectedly dim or displaying stale content, do not reboot that broken live candidate.

Fix the problem live first.

If the live candidate cannot safely be repaired, restore the verified known-good visible display configuration before continuing.

If a subsequent planned normal reboot results in TWRP, the candidate FAILED.

When this occurs:

1. Detect recovery through USB ADB.
2. Capture available pstore, ramoops and last_kmsg evidence before overwriting it.
3. Preserve the failed candidate's identity.
4. Identify the first actual exception or hardware failure.
5. Investigate.
6. Fix.
7. Rebuild natively on-device.
8. Repack and reflash the corrected BOOT image where technically required.
9. Verify BOOT partition identity and flash readback.
10. Restore the corresponding correct userspace generation.
11. Request normal boot.
12. Verify actual Nuxel display functionality.

If it returns to TWRP again, repeat the investigation, correction, build, flash and boot process with a genuinely corrected candidate.

Never blindly reflash an identical failed candidate.

If compilation is unavailable in TWRP, restore the verified known-good Nuxel environment first so native compilation is available again.

Preserve independent recovery at all times.

A successful recovery to Pixman is not final mission completion.

A normal boot with corrupted output is not final mission completion.

No unrelated partition modifications.

Do not modify EFS, RADIO, bootloader, recovery or partition layout.

Do not weaken watchdogs, panic reporting or authentication.

---

# 04 — IMMEDIATE ACTION: FIX THE POST-SUBMIT FRAMEBUFFER PAN CONFLICT

An independent GitHub source audit identified the strongest candidate for the current stale/overlapping/blue-flash drawing defect.

File:

`tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c`

At audited head, lines 336–345:

```c
if (b->powered && !b->failed) {
    struct fb_var_screeninfo v;
    if (ioctl(b->fb, FBIOGET_VSCREENINFO, &v) < 0 ||
        ioctl(b->fb, FBIOPAN_DISPLAY, &v) < 0)
        wlr_log_errno(WLR_ERROR, "DECON post-submit pan latch");
}
```

The native backend submits a fresh compositor-output DMA-BUF through S3CFB_WIN_CONFIG.

It waits for retirement.

It updates the front-buffer ownership.

It reports presentation completion.

It then calls FBIOPAN_DISPLAY.

This is highly suspicious.

FBIOPAN_DISPLAY is the presentation mechanism used by the legacy CPU framebuffer bridge.

Kernel patch 0030 explicitly preserves the original framebuffer allocation independently of the replaceable DECON DMA-BUF windows.

Its comment confirms that this allocation backs fix.smem_start for FBIOPAN_DISPLAY.

The current native backend may therefore be doing the following:

```text
Fresh Mali GPU-rendered content
    -> native DMA-BUF WIN_CONFIG
    -> correct physical frame briefly appears
    -> retire fence
    -> FBIOPAN_DISPLAY
    -> old framebuffer backing presented again
    -> stale GUI returns
```

This is a strong hypothesis that fits the owner's observations.

Prove or disprove it using the actual running kernel.

Inspect:

- decon_pan_display()
- decon_set_win_config()
- decon_update_regs()
- decon register update worker.
- DPP configuration.
- Framebuffer fix.smem_start.
- Persistent fb_backing.
- Default framebuffer window.
- DECON window enable masks.
- Window DMA addresses.
- Partial update regions.
- DSI command-mode trigger sequence.

Determine whether FBIOPAN_DISPLAY reprograms the legacy framebuffer address, window configuration or format after the fresh native DMA-BUF has completed.

Correlate actual addresses and frame identities.

Capture ioctl sequence evidence.

Instrument the first native RGB test frame and subsequent pan operation.

Use unique known patterns to distinguish fresh native content from legacy backing content.

Temporarily suppress the post-submit FBIOPAN_DISPLAY through a controlled diagnostic build, preserving rollback.

Test live.

Obtain the owner's physical observation.

If the fresh native image becomes stable and the stale GUI disappears, implement the permanent correction.

Do not simply remove a necessary hardware trigger without understanding its purpose.

If command-mode DSI requires an additional trigger, implement the correct native DECON trigger that retains the currently submitted DMA-BUF and DPP configuration.

It must not re-present the original framebuffer allocation.

Use the actual Samsung kernel implementation and original firmware behavior as references.

The successful final native path must not issue legacy framebuffer presentations after every native DMA-BUF transaction.

The native backend must not fight its own scanout state.

---

# 05 — FIX INCORRECT PADDED STRIDE HANDLING

In the same native backend, the inspected code sets:

```c
c->src = (struct decon_frame){
    .w = a.width,
    .h = a.height,
    .f_w = a.width,
    .f_h = a.height
};
```

However, the layout validation explicitly accepts padded strides:

```c
a->stride[0] >= a->width * 4
```

The existing native regression test constructs:

- Logical width: 720.
- Byte stride: 2944.
- Padded framebuffer width: 736 pixels.

The regression test explicitly asserts:

```c
wd->config[0].src.f_w == 736
```

The current implementation supplies 720 instead.

This is a concrete implementation inconsistency.

Inspect the actual Samsung DPP driver and register programming.

Determine where the hardware obtains its byte pitch.

If f_w encodes the padded full framebuffer width, set it from stride divided by bytes per pixel, while preserving the logical crop width separately.

For the above example:

- src.w = 720
- src.f_w = 736
- bytes per pixel = 4
- stride = 2944

If the hardware uses a separate pitch field, supply and validate that actual field instead.

Do not make assumptions based on naming alone.

Qualify both:

- Tight stride.
- Padded stride.

Test actual pixel correctness using:

- Colored rows.
- Colored columns.
- Corner markers.
- Checkerboard.
- Alternating frame patterns.
- Moving rectangles.
- Full Home rendering.

Do not modify the test merely to accept incorrectly addressed pixels.

---

# 06 — FIX STALE DAMAGE AND SWAPCHAIN CONTENT INTEGRITY

The photos show overlapping GUI elements, duplicate icons, visible Home graphics underneath the app drawer and apparently stale content.

Even if the framebuffer pan conflict is confirmed, independently verify compositor damage handling.

Use alternating GPU-rendered diagnostic frames:

FRAME A:

- Solid red background.
- White moving rectangle.
- Large frame number.

FRAME B:

- Solid green background.
- Black moving rectangle.
- Different large frame number.

FRAME C:

- Solid blue background.
- Distinct corner markers.

Each new frame must completely replace the previous intended content.

Inspect the actual compositor-output DMA-BUF before hardware submission.

Compare:

1. Compositor scene content.
2. GPU output buffer contents.
3. DMA-BUF identity.
4. DPP/DECON window address.
5. Actual physical screen.

Determine the first stage containing stale or overlapping pixels.

If stale content already exists in the GPU output buffer, investigate:

- Buffer age.
- Damage-ring history.
- Swapchain image reuse.
- Scene occlusion.
- Alpha handling.
- Clear operations.
- Previously damaged regions.
- Damage transformation.
- Render-pass load behavior.
- Full-screen background composition.
- Surface destruction.
- Scene-node visibility.
- Lock/unlock transitions.
- Producer synchronization.
- Render-to-texture coherency.

Use a temporary full GPU-rendered damage/clear experiment to isolate partial-damage corruption.

This is diagnostic only.

It does not authorize CPU readback or CPU copying in production.

If full damage eliminates the ghosting, fix the actual damage history and buffer-age implementation.

Do not leave a permanently inefficient full-redraw workaround where correct incremental GPU damage handling is possible.

If the output buffer is correct but the physical display is corrupt, investigate native scanout, window programming, pixel format and synchronization.

---

# 07 — FIX TRANSIENT SUBMISSION BUFFER LEAK

The independent audit identified another concrete bug.

The current native backend locks the pending output buffer:

```c
b->pending = wlr_buffer_lock(buffer);
```

It then calls S3CFB_WIN_CONFIG.

When remained_frames equals zero, it closes the retire fence, schedules another kick and returns false.

However, the skipped submission path does not consistently:

- Unlock the rejected pending buffer.
- Clear b->pending.
- Close and reset the release fence.
- Clear transaction state.
- Preserve correct front-buffer ownership.

A subsequent submission can overwrite the pending pointer and leak the previous buffer lock.

Repeated OFF/bypass skips could exhaust the persistent swapchain.

Implement a complete, transactional cleanup path for confirmed nonqueued submissions.

Requirements:

- Rejected new buffer is unlocked exactly once.
- Pending pointer is cleared.
- Returned unused fence descriptors are closed.
- The currently displayed front buffer remains protected.
- No false presentation notification.
- No false completed-frame increment.
- Correct damage preservation.
- Correct scheduling of a retry.
- Bounded retry behavior.
- Appropriate panel-power recovery where required.

Differentiate:

1. Confirmed nonqueued OFF/bypass submission.
2. EHOSTDOWN from corrected kernel patch 0032.
3. Genuine queued transaction.
4. Uncertain hardware ownership.
5. Fatal hardware failure.

Do not unlock a buffer that might still be scanned out.

Do not treat every possible error as safely nonqueued.

Add regression tests for hundreds or thousands of consecutive rejected submissions.

Verify:

- Buffer lock counts remain bounded.
- Pending state returns to the expected state.
- FD count remains bounded.
- Front buffer remains correctly protected.
- Recovery does not require restarting Phoc.
- Subsequent valid submission succeeds.

The existing code comment says the kick timer reasserts scanout, but inspect whether that actually happens. Implement the necessary controlled wake recovery rather than merely retrying forever against an OFF controller.

---

# 08 — FIX BLUE/RED FLASHES AND COLOR FORMAT CORRECTNESS

The previous agent reported a red/blue byte-order correction.

The owner now sees the actual current lockscreen flashing blue.

Do not assume color handling is completely correct.

The stale legacy framebuffer and native DMA-BUF may be interpreted using different format configurations.

Verify actual memory byte order for:

- DRM_FORMAT_XRGB8888
- DRM_FORMAT_ARGB8888
- DRM_FORMAT_XBGR8888
- DRM_FORMAT_ABGR8888

Verify actual Samsung DECON format definitions.

Verify the DPP hardware register format used for every accepted fourcc.

Compare native output against the known-good framebuffer golden-color tests.

Do not rely on similar enum names.

Do not blindly swap red and blue globally.

Test pure RGB primaries and white/black using the same actual allocator, renderer and native backend as production.

Verify:

- Correct red.
- Correct green.
- Correct blue.
- Correct white.
- Correct black.
- Correct alpha handling.
- Correct window opacity.
- Correct blending.
- Correct CSC behavior.
- Correct DPP rotation.
- Correct composition source.
- HDR disabled where appropriate.

The production compositor-output frame must be fully composed and opaque where intended.

Do not accidentally expose another hardware window through an alpha-bearing output format.

Inspect all active DECON window slots and ensure stale boot or framebuffer windows are disabled when native composition owns the panel.

---

# 09 — FIX POWER BUTTON, SCREEN-OFF AND WAKE INTEGRATION

The owner physically confirms that the power button cannot switch the display off.

This is a functional regression that must be fixed in this mission.

The existing nuxel-wl-fb CPU bridge implements:

`/run/nuxel-wl-fb.cmd`

The existing external presenter also provides this control endpoint.

The native backend has its own output power-control implementation.

Trace the complete physical power-button event:

```text
GPIO / evdev power key
    -> nuxel-button-manager
    -> Nuxel lock/wake controller
    -> compositor output power state
    -> native DECON
    -> actual physical AMOLED power state
```

Inspect:

- nuxel-button-manager.
- nuxel-button-manager.service.
- Existing lockscreen services.
- Existing screen-off timer.
- Legacy FIFO command producers.
- Display state files.
- Phoc output enable/disable.
- Output-power protocol.
- wlr_nuxel_decon_set_power().
- wlr_nuxel_decon_set_generation().
- Pending black-frame handling.
- Brightness restoration.
- FBIOBLANK powerdown.
- DECON runtime PM.

Find where the existing control flow stops.

Implement the correct native equivalent.

Either migrate the existing control producers to a supported native compositor control mechanism or provide a properly integrated compatibility endpoint.

Do not create a second framebuffer writer.

Preserve all existing physical button functionality.

Required behavior:

1. Press power button.
2. Existing lock behavior executes correctly.
3. Physical display turns completely off.
4. No previous unlocked frame remains visible.
5. Press power button again.
6. Correct fresh lockscreen appears.
7. Pattern authentication works.
8. PIN fallback works.
9. Successful authentication displays the correct current Home.
10. No stale screen flash.
11. No red or blue flash.
12. No unexpected brightness changes.
13. Native graphics remains active.

The previous native backend's generation value is not proof of actual secure content admission.

Wire security generations to the real lock/unlock lifecycle.

Never expose pre-lock unlocked content during wake.

---

# 10 — CORRECT FD-0 IMPORT FIX AND CANONICAL BUILD

Preserve the previous improvements:

- Mesa kbase WSI fd hoist.
- wlroots received DMA-BUF fd hoist.
- Deferred fence completion.
- Existing DMA-BUF import corrections.

However, the latest independent audit found:

`tools/s10plus/a67/build-wlroots-kbase-linear.sh`

applies the cumulative wlroots linear DMA-BUF patch but does not explicitly apply:

`tools/s10plus/a67/wlroots-kbase-fd-hoist.patch`

Ensure the fd-hoist correction is included in every canonical wlroots build.

Either incorporate it into the canonical cumulative patch or add it explicitly to the ordered patch application.

Verify clean application to pinned wlroots 0.19.3.

Also inspect the reported defensive change in render/egl.c.

Ensure every necessary live-only edit is committed in the canonical source or patch series.

A valid DMA-BUF can legally occupy fd 0.

A descriptor number below 3 does not intrinsically make its backing object invalid.

Investigate the actual descriptor lifetime bug:

- Why standard descriptors were closed.
- Whether fd 0 was overwritten or closed.
- Whether the importer mishandles low descriptor values.
- Whether another operation replaced the descriptor.
- Whether the descriptor originally referred to a valid DMA-BUF.

Use fstat, fdinfo and DMA-BUF size verification before and after ownership transfer.

The fd-hoist solution is acceptable protective hygiene, but the actual descriptor ownership must also be correct.

Test low fd allocation and transfer.

Verify no descriptor leak or accidental closure.

---

# 11 — VERIFY ACTUAL REFRESH RATE; DO NOT CHASE A FALSE 1 HZ DIAGNOSIS

The previous agent reports TE/vsync approximately 1.15 Hz.

The owner reports extremely smooth icon movement.

These observations must be reconciled with evidence.

Measure separately:

- Client animation FPS.
- Wayland frame callback rate.
- GPU render completion rate.
- Native output frame events.
- WIN_CONFIG submission rate.
- Real queued transaction rate.
- DECON retire completion rate.
- Physical TE interrupt rate.
- Actual physically visible unique frame rate.

Use monotonic timestamps and correlated sequence numbers.

Do not conflate idle TE frequency with active display refresh.

Do not assume that the interrupt being sampled is the correct physical panel timing source.

Do not assume that a runtime counter increment equals a unique visible frame.

The current native backend hardcodes a presentation refresh interval of 16666667 nanoseconds and advertises 60000 mHz output mode.

It also re-arms a kick timer every 4 ms.

These values are not proof of actual 60 FPS.

Inspect the actual TE source and its meaning.

If physical refresh is genuinely stuck in LPM/doze:

- Inspect the running Samsung panel and DSIM drivers.
- Inspect actual panel mode.
- Inspect display-on and LPM transitions.
- Compare known-good framebuffer behavior.
- Consult original firmware under ./packs/.
- Correct the actual normal-mode transition.
- Preserve correct power management.

Do not begin with speculative panel register changes.

Do not send random DSI commands.

Do not change kernel display timing until live evidence establishes that this is required.

First eliminate the post-submit framebuffer pan conflict and other presentation bugs.

Then measure actual refresh again.

---

# 12 — FINISH CONTINUOUS FRAME SCHEDULING

Retain the existing deferred completion fix.

Verify the pinned wlroots transaction ordering:

- Output commit.
- Commit sequence update.
- Frame pending.
- Actual hardware submission.
- Actual retirement.
- Presentation notification.
- Next frame scheduling.
- Client frame callback delivery.

Ensure immediate-ready fences are handled after the enclosing output commit transaction.

Ensure newly mapped clients and new damage can wake idle output independently of a prior DECON completion.

The current 4 ms kick timer is not an ideal final scheduling architecture.

Replace unnecessary polling with correct output scheduling hooks and event-driven pacing where the pinned wlroots API permits.

Required behavior:

- First frame of a new application.
- Continuous native Wayland animation.
- Continuous GTK animation.
- WebKit animation.
- Smooth Home.
- Smooth app drawer.
- Smooth touch scrolling.
- Fullscreen video.
- Returning from fullscreen.
- Damage arriving during a pending transaction.
- Idle-to-active transitions.
- Lock/unlock transitions.
- Screen-off and wake.

Do not use synthetic presentation completion to make clients appear healthy.

Do not force a permanent redraw loop during idle.

Build a real animated Wayland test client with a visible incrementing frame number.

Run it for at least 60 seconds.

Verify actual fresh physical frames.

---

# 13 — REPAIR AND EXECUTE REGRESSION TESTS

The existing test file:

`tests/perf18d/test-native-decon.c`

does not match the latest inspected implementation.

Concrete inconsistencies:

1. Test expects padded framebuffer width 736 but backend supplies 720.
2. Test expects a skipped submission to mark backend failed, but latest backend deliberately retries.
3. Mock ioctl only handles FBIOBLANK, SYNC_IOC_FILE_INFO and S3CFB_WIN_CONFIG, but latest backend invokes FBIOGET_VSCREENINFO and FBIOPAN_DISPLAY.
4. Existing tests do not sufficiently model the potential stale legacy framebuffer re-presentation.
5. Existing tests do not adequately verify pending-buffer cleanup after transient rejected submissions.

Correct implementation behavior first.

Then update the tests to validate the correct contract.

Add tests for:

- No legacy framebuffer pan after native presentation.
- Padded stride.
- Tight stride.
- RGB format selection.
- Window exclusivity.
- Transient OFF/bypass skip.
- EHOSTDOWN retry.
- Pending-buffer cleanup.
- Release-fence cleanup.
- Front-buffer protection.
- Immediate fence readiness.
- Repeated swapchain reuse.
- Damage preservation.
- Secure generation transitions.
- First authorized frame.
- Actual screen-off state.
- Wake.
- Exclusive display ownership.

Run the actual tests against the newly compiled native implementation.

Do not rely on older 39/39 or 56-test reports.

Do not claim tests pass without executing them.

---

# 14 — QUALIFY KERNEL PATCHES 0030, 0031 AND 0032

Preserve previously working kernel fixes.

Verify:

- Persistent legacy framebuffer backing lifetime.
- Correct independent native DMA-BUF mapping.
- Complete contiguous IOVA coverage.
- Correct mapping length.
- Correct scatter-gather behavior.
- Correct IOMMU domain.
- Correct mapping and unmapping symmetry.
- Correct DMA-BUF attachment ownership.
- Correct cache coherency.
- Correct retirement.
- Correct error cleanup.

Determine the actual running kernel.

The current backend permits operation with 0030/0031 and warns if the 0032 audit capability is missing.

Do not assume that every committed kernel correction is present in the running kernel.

Patch 0032 contains additional IOVMM lifetime and skipped-submission corrections.

Establish whether the final production kernel requires it.

If required:

- Apply the complete canonical patch series.
- Validate clean patch application.
- Compile natively on-device.
- Preserve unrelated kernel configuration.
- Repack the verified BOOT image.
- Follow the mandatory physical pre-reboot agreement.
- Flash only the verified BOOT partition when necessary.
- Verify flash readback.
- Apply the TWRP agreement if boot fails.

Do not perform a speculative kernel rebuild or flash if the remaining problem is userspace presentation logic.

---

# 15 — FIX CANONICAL DEPLOYMENT AND WRAPPER DRIFT

The latest branch contains:

`tools/s10plus/a67/nuxel-wayland-gpu-wrapper.sh.native`

Despite its filename, the inspected file specifies:

```sh
WLR_BACKENDS=headless,libinput
```

This creates deployment ambiguity.

Determine the actual canonical wrapper used by:

- Rootfs builder.
- Live deploy scripts.
- Release packaging.
- Systemd.
- Existing native deployment workflow.

Remove or correct misleading duplicate wrappers.

There must be one authoritative production graphics configuration and an explicitly separate recovery configuration.

Verify actual production environment:

```text
WLR_BACKENDS=nuxel-decon,libinput
WLR_RENDERER=gles2
MESA_KBASE_NODE=/dev/mali0
backend=native-decon
```

Synchronize:

- Mesa patches.
- wlroots patches.
- Native backend sources.
- Phoc integration.
- Kernel patches.
- Session launcher.
- Graphics profiles.
- Systemd services.
- Display controls.
- Existing ./scripts/ infrastructure.
- Release binaries.
- GPU manifest.
- SHA256SUMS.
- Performance Center diagnostics.

Verify actual installed binary hashes.

Ensure every necessary native build output is included in the canonical deployment workflow.

No essential implementation may remain only in an on-device temporary source tree.

---

# 16 — COMPLETE FULL LEVEL 4 ZERO-COPY

Final production architecture:

```text
Applications
    -> Mali-G76 hardware rendering where supported
    -> Phoc hardware composition
    -> persistent compositor DMA-BUF swapchain
    -> native nuxel-decon backend
    -> Samsung DECON/DPP
    -> physical AMOLED
```

Requirements:

- Correct physical frame content.
- No stale framebuffer overlay.
- No alternating legacy framebuffer presentation.
- No duplicate icons.
- No incorrect colors.
- No blue or red flashes.
- No CPU framebuffer readback in production.
- No CPU pixel copying in final presentation.
- No CPU scaling.
- No CPU pixel-format conversion.
- No external screencopy blit.
- Persistent bounded swapchain.
- Correct GPU producer synchronization.
- Correct display retirement.
- Correct hardware scaling.
- Exclusive native display ownership.
- Correct panel power management.
- Correct secure lockscreen behavior.

Verify application rendering and application-to-compositor transport separately.

Do not falsely label SHM transport as DMA-BUF transport.

Do not use VGEM as though it were the physical Mali GPU.

Complete supported application hardware acceleration without reintroducing previous WebKit failures.

---

# 17 — DELIVER THE ACTUAL WONQIFIED PERFORMANCE

The owner already reports that moving application icons appears EXTREMELY SMOOTH.

Preserve and maximize that improvement.

Measure equivalent workloads against the previous healthy GPU-rendered CPU-bridge baseline.

Do not compare against degraded Pixman to inflate the performance result.

Target +60–100% or greater active presentation throughput.

Target stable 45–60 FPS where physically supported.

Against a verified 20 FPS baseline:

- 32 FPS = +60%.
- 40 FPS = +100%.
- 45 FPS = +125%.
- 60 FPS = +200%.

These are targets and calculations, not guaranteed measured results.

Measure:

- Actual unique visible frames.
- Native DECON completion rate.
- Client callback rate.
- Frame-time p50/p95/p99.
- Missed frames.
- Touch response.
- Home animation.
- App drawer opening time.
- App drawer scrolling.
- Application switching.
- CPU consumption.
- GPU memory.
- Swapchain reuse.
- FD count.
- Thermals.
- Idle efficiency.

Do not artificially reduce visual quality.

Do not lower logical rendering resolution merely to inflate benchmark performance.

Do not introduce unnecessary permanent polling.

If the target is not achieved, identify the actual remaining bottleneck and optimize it.

Do not claim +100% overall phone speed based only on a presentation-throughput calculation.

---

# 18 — PHYSICAL ACCEPTANCE BEFORE REBOOT

Before performing any normal reboot, complete the following live acceptance:

- Correct Home.
- Correct app drawer.
- No duplicate icons.
- No stale overlays.
- No Nuxel logo unexpectedly bleeding through other screens.
- No blue lockscreen flash.
- No red lockscreen flash.
- Correct colors.
- Continuous visible animation.
- Smooth scrolling.
- Correct pattern authentication.
- Correct PIN fallback.
- Correct physical power-button screen-off.
- Correct physical wake.
- Native DECON active.
- Mali-G76 GLES2 active.
- Correct display brightness.
- No software fallback.

Obtain the necessary owner observations.

Do not pretend remote telemetry proves physical output.

Do not stop the entire mission merely because some physical observations require the owner.

Complete all remotely executable work and request only the specific physical observations needed at the relevant validation gate.

---

# 19 — ENDURANCE AND COMPLETE SYSTEM REGRESSION

Complete:

- 60 seconds continuous animation.
- 10 minutes active rendering.
- 30 minutes mixed GUI interaction.
- 60 minutes mixed active/idle/lock/wake operation.

Require:

- No stale or overlapping frames.
- No corruption.
- No blue/red flashes.
- No white screen.
- No unexpected black screen.
- No kernel panic.
- No EGL_BAD_ALLOC.
- No EPIPE.
- No uncontrolled allocation growth.
- No FD leaks.
- No swapchain starvation.
- No unexpected compositor restart.
- No software fallback.

Preserve all previously functioning Nuxel capabilities:

- Wi-Fi.
- LTE/mobile internet.
- SMS.
- Existing voice calls.
- Existing IMS/VoLTE functionality where supported.
- Telephony audio.
- Internal audio.
- USB-C audio.
- 3.5 mm audio.
- Bluetooth.
- USB networking.
- SSH.
- All systemd services.
- Touch.
- Navigation.
- Pattern lock and PIN fallback.
- Existing supported authentication methods.
- Existing native GTK apps.
- Flatpak apps.
- PWA apps.

Preserve the approximately 28-second healthy boot baseline wherever possible.

No Android userspace dependencies.

Do not fix graphics by breaking networking, telephony, audio, system stability or authentication.

---

# 20 — THREE CONSECUTIVE SUCCESSFUL NORMAL REBOOTS

Only after live physical acceptance passes, execute three separate normal reboot qualification cycles.

Before EVERY planned reboot, follow the mandatory physical pre-reboot agreement.

For each boot, verify:

- New boot ID.
- Normal penguin brightness.
- No bootloop.
- Correct physical display.
- Correct colors.
- No stale overlays.
- Correct lockscreen.
- Correct Home.
- Correct app drawer.
- Correct power button.
- Correct animation.
- Native DECON active automatically.
- Mali-G76 hardware rendering.
- No fallback.
- Network health.
- Zero unexpected failed units.

If the phone returns to TWRP, follow the TWRP investigation/fix/rebuild/reflash agreement.

Repeat using genuinely corrected candidates.

Reset the consecutive successful boot count after material changes that invalidate earlier qualification.

The phone must boot directly into fully functioning native Level 4 graphics without manual intervention.

---

# 21 — FINAL STREMIO DEMONSTRATION

After completing the physical, performance, endurance and reboot qualification:

Launch Stremio through the legitimate authorized user session.

Resume the owner's existing Parks and Recreation episode.

Verify:

- Actual visible video content.
- Correct colors.
- No stale overlays.
- No frame corruption.
- Continuous playback.
- Responsive GUI.
- Correct fullscreen rendering.
- Native DECON active.
- Mali-G76 hardware rendering active.
- No fallback.

Test 1080p playback where supported.

Distinguish graphics acceleration from hardware video decoding and network performance.

Do not claim Samsung MFC hardware decoding is working unless independently verified.

Leave the episode visibly playing on the actual physical phone.

---

# 22 — FINAL GIT DELIVERY

Commit all actual corrections to:

`cs/perf18d-zerocopy-break-the-wall`

Push the branch.

Update:

https://github.com/illdynamics/nuxel/pull/99

Include:

- Actual stale/overlapping display root cause.
- Post-submit pan conflict findings.
- Corrected presentation mechanism.
- Corrected stride handling.
- Corrected transient submission cleanup.
- Corrected color handling.
- Power-button integration.
- Secure lock/wake integration.
- Corrected frame scheduling.
- Actual refresh-rate measurements.
- Canonical build integration.
- Native regression tests.
- Actual performance results.
- Endurance evidence.
- Three successful boot IDs.
- Final physical demonstration.

Do not commit credentials, private device backups or private application data.

Do not merge PR #99 or publish a release without separate authorization.

---

# 23 — STRICT FULL_SUCCESS CRITERIA

Only declare FULL_SUCCESS when every condition is satisfied:

- [ ] Physical display continuously shows the actual current GUI.
- [ ] No stale framebuffer content.
- [ ] No overlapping or duplicated application icons.
- [ ] No unintended Home logo bleed-through.
- [ ] No blue/red flashes.
- [ ] Correct colors.
- [ ] Correct stride and buffer addressing.
- [ ] Correct display window ownership.
- [ ] Correct transient submission cleanup.
- [ ] No leaked buffer locks.
- [ ] No swapchain starvation.
- [ ] Correct power-button screen-off.
- [ ] Correct screen wake.
- [ ] Correct secure lock/unlock.
- [ ] Pattern lock and PIN fallback functional.
- [ ] Mali-G76 hardware rendering active.
- [ ] Native DECON active.
- [ ] Persistent reusable DMA-BUF swapchain.
- [ ] Zero CPU pixel copying in final presentation.
- [ ] No external screencopy blit.
- [ ] Correct continuous frame scheduling.
- [ ] Actual physical refresh behavior measured.
- [ ] Measurably improved performance.
- [ ] Targeted +60–100% throughput improvement pursued and tested with equivalent workloads.
- [ ] Owner-visible smooth GUI.
- [ ] All relevant native tests pass.
- [ ] All necessary components compiled natively on-device.
- [ ] Existing deployment scripts reused and synchronized.
- [ ] Canonical kernel and userspace build reproducible.
- [ ] Endurance qualification passed.
- [ ] Previously functional Nuxel features preserved.
- [ ] Production Level 4 enabled by default.
- [ ] Three consecutive successful normal Nuxel boots.
- [ ] Final Stremio episode visibly playing.
- [ ] Git changes committed and pushed.
- [ ] PR #99 updated.

Do not redefine success.

Do not stop because an isolated benchmark works.

Do not stop because Phoc is alive.

Do not stop because counters increment.

Do not stop because a screenshot looks correct.

Do not stop while the owner sees stale or incorrect output.

If a genuine external constraint makes further execution impossible, preserve the phone, record the exact blocker and explicitly mark FULL_SUCCESS as not achieved.

Otherwise continue executing.

---

# EXECUTE NOW

The hardware is finally producing visibly smooth moving content.

The owner can see it.

Preserve that breakthrough.

FIRST investigate the native backend's post-submit FBIOPAN_DISPLAY operation.

It may be re-presenting the persistent legacy framebuffer after each successful fresh DMA-BUF frame.

Prove the actual scanout behavior and remove the conflict correctly.

Then fix:

- Padded stride.
- Stale damage.
- Buffer ownership leaks.
- Color format correctness.
- Power-button integration.
- Secure lock/wake.
- Actual refresh pacing.
- Canonical deployment.

Build natively on the physical phone.

Use ./scripts/.

Consult ./packs/.

Do not reboot corrupted physical output.

Restore completely correct smooth native graphics.

Complete all remaining qualification.

Leave the phone working at its actual full accelerated potential.

ONE MISSION.

ONE OBJECTIVE.

LEVEL 4.

100% FUNCTIONAL.

FULLY BOOSTED.

FULLY WONQIFIED.

ZEROCOPY BIZZNIZZ.

FINISH THE LAST BOSS.

MAKE THE DAMN PENGUIN FLY.

W000000000000000000000000000000000000000000T!!!
