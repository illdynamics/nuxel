# PERF18M — ZEROCOPY: KILL THE GHOST FRAME

## MISSION: FINISH PRODUCTION ZERO-COPY

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/perf18d-zerocopy-break-the-wall`

PR: https://github.com/illdynamics/nuxel/pull/100

Starting HEAD: `4e285d52b50e225bebed1ab27e2cdc4a108c4898`

Final report: `./zc-report.md`

Physical device: Samsung Galaxy S10+ SM-G975F, Exynos9820, Mali-G76.

This is an implementation, repair, native compilation, deployment and physical qualification mission.

This is NOT another audit, research mission, feasibility study or recommendation exercise.

Continue implementing corrections until the production graphics stack is fully functional. Do not stop because an intermediate milestone passes.

Do not take shortcuts to save time or tokens.

---

# 01 — THE ACTUAL OWNER-REPORTED PROBLEM

The phone now successfully reboots into Nuxel with native DECON and Mali hardware acceleration enabled.

However, the physical display is still severely corrupted by overlapping presentation.

The owner reports:

- The original spinning penguin boot animation remains visible after boot.
- The penguin is still actively animated.
- The real lockscreen flashes through the animation.
- Swiping up changes the actual underlying lockscreen to the pattern authentication screen.
- Pattern authentication works.
- After unlocking, the actual desktop flashes through the animation.
- The real desktop underneath the animation is FAST AND SMOOTH.
- The old boot animation repeatedly reclaims the visible panel.

This is no longer merely a theoretical stale-buffer or colour-format problem.

An identifiable, continuously animated boot surface appears to be competing with the real desktop for physical presentation.

Eliminate this defect FIRST.

Do not begin with speculative RGB swaps, GPU clock changes, new compositors or wholesale graphics redesigns.

---

# 02 — INTEGRATE THE OFFLINE FIXES

The latest offline agent identified a concrete architectural omission.

Inspect the following sources:

```text
boot/initramfs/init.sh
tools/s10plus/nuxel-anim-player.c
tools/s10plus/a67/nuxel-wl-fb.c
tools/s10plus/common/nuxel-display-owner.h
tools/s10plus/a69-nuxel-zc-present/native/nuxel-decon.c
services/nuxel-preload-cinema/nuxel-preload-cinema
```

The initramfs animation player deliberately survives switch_root and continues looping until explicitly stopped.

It repeatedly executes:

```c
FBIOPAN_DISPLAY
FBIOBLANK
FBIOPUT_VSCREENINFO
```

The legacy framebuffer bridge contains a substantial animation handoff implementation that stops the boot animation, confirms the old painter has terminated and only then takes over presentation.

Native DECON previously bypassed that handoff.

Furthermore, the legacy bridge now exits with FB_OWNER_BUSY/status 9 when native DECON owns the shared flock.

Consequently, its animation-stop procedure is never executed.

The initramfs animation player itself does not participate in that native framebuffer ownership lock.

The result may be:

```text
Initramfs animation
    -> FBIOPAN_DISPLAY
    -> Legacy framebuffer backing
    -> Physical display

Native Phoc
    -> Mali-G76 GPU rendering
    -> DMA-BUF
    -> WIN_CONFIG
    -> Physical display
```

Both may continually replace each other's displayed frames.

The following commits implement the initial corrections:

- `f3b4cbdb`: native boot painter termination and framebuffer quiescence.
- `8f9573dd`: improved process/fd verification.
- `3547bf86`: handoff regression tests.
- `e9d03908`: native preload cinema readiness.
- `443fc31f`: legacy fallback compatibility.
- `ca9a98fc`: cinema readiness regression tests.
- `4e285d52`: updated report.

Review, compile and deploy these corrections.

Fix any defects discovered in these changes rather than simply reverting them.

---

# 03 — IMMEDIATE LIVE CONFIRMATION AND REPAIR

Before restarting the currently running phone, reproduce the flickering and identify every actual display writer.

Capture:

```bash
ps -eo pid,ppid,stat,comm,args
cat /var/lib/nuxel/animation
cat /var/lib/nuxel/fb-anim.pid
cat /var/lib/nuxel/fb-owner
cat /run/nuxel-fb-owner.lock
cat /run/nuxel-zc-present.json
```

Inspect the actual processes, executable paths, command lines, framebuffer descriptors and memory mappings.

Inspect both:

```text
/dev/fb0
/dev/graphics/fb0
```

They may represent the same framebuffer character device.

Specifically locate:

- nuxel-anim-player
- nuxel-fb-phone
- nuxel-wl-fb
- nuxel-ui
- nuxel-verbose-boot
- Phoc
- mpv
- nuxel-preload-cinema
- Any other framebuffer writer

Remember that Linux process comm names may be truncated.

The initramfs executable may appear with a deleted executable path after switch_root.

Do not rely only on stale PID files.

Trace actual ioctl activity and correlate it with the visible flickering.

Determine which PID is issuing:

```text
FBIOPAN_DISPLAY
FBIOPUT_VSCREENINFO
FBIOBLANK
S3CFB_WIN_CONFIG
```

Do not open and close the framebuffer merely to inspect it. The Samsung driver's framebuffer release path can itself disturb DECON power and presentation.

Once the initramfs animation painter has been positively identified, request its normal termination through the existing stop-file protocol:

```text
/var/lib/nuxel/anim-stop
/var/lib/nuxel/fb-hold-stop
```

Verify both painters stop and release their framebuffer resources.

Do not signal an unverified PID.

If normal termination fails, identify the actual process and implement a bounded, identity-verified termination procedure.

After termination, restore native DECON presentation using the correct native power and full-frame presentation path.

Do not issue legacy framebuffer pan operations to restore the native screen.

If necessary, restart the native compositor transactionally.

Ask the owner to physically confirm whether the spinning penguin has permanently disappeared and whether the real desktop is now stable and smooth.

If the glitch disappears after stopping the animation, document this as the proven live root cause.

If it does not, continue immediately with the remaining presentation sources in section 06.

---

# 04 — PERMANENTLY CORRECT THE BOOT HANDOFF

Do not rely on manually creating stop files after every boot.

The production startup sequence must automatically and safely transfer ownership from the initramfs display painter to native DECON.

The new offline candidate introduces:

- Explicit animation-stop and hold-stop markers.
- Verification of known live boot painters.
- Verification of framebuffer character-device descriptors.
- Consecutive quiescence checks.
- Bounded startup waiting.
- Refusal to open the framebuffer while another owner remains active.

The corrected handoff executes before native DECON opens `/dev/fb0`.

Verify and refine this implementation on the physical phone.

Pay special attention to:

- The player's directory FD surviving switch_root.
- Actual state-directory identity.
- Stale stop files from previous boots.
- Process termination and framebuffer release.
- The driver's decon_release behaviour.
- The existing shared ownership flock.
- Unknown framebuffer owners.
- Native compositor restart.
- Legacy recovery fallback.
- Rootfs service ordering.

Ensure the boot animation cannot resume after native presentation becomes active.

Do not unlink the ownership lock inode.

Do not bypass ownership checks simply because the candidate refuses to start.

If necessary, implement a stronger shared ownership protocol spanning initramfs and rootfs, or kernel-side enforcement of mutually exclusive legacy and native presentation ownership.

Prefer the smallest correct production implementation.

Preserve the original boot animation and its graceful transition wherever possible.

Do not create a circular dependency in which the boot animation waits for launcher readiness while Phoc refuses to start until the animation exits.

A clean, exclusive handoff is more important than maintaining the exact previous animation duration.

---

# 05 — FIX THE SECOND BOOT ANIMATION PATH

There is also a separate Wayland preload-cinema implementation.

Inspect:

```text
services/nuxel-preload-cinema/nuxel-preload-cinema
tools/s10plus/a45/nuxel-session.sh
pwa/nuxel-home/
```

The previous cinema controller hard-coded display readiness around:

```text
owner=nuxel-wl-fb
```

Native DECON publishes:

```text
owner=native-decon
```

The offline candidate adds native readiness based on fresh presentation telemetry rather than pretending the legacy bridge is active.

Verify:

- Fresh native presentation completion.
- Actual display readiness.
- No fatal backend condition.
- Correct wake state.
- Correct cinema player termination.
- Correct EOF handling.
- Correct PWA boot-cover removal.
- Correct startup and cleanup receipts.
- No persistent fullscreen mpv surface after the lockscreen becomes ready.
- No stale boot animation surface underneath or above Home.

Correct any hard-coded legacy ownership assumptions still present in other production components.

Do not fabricate legacy framebuffer readiness records.

The real native display ownership must be accurately represented.

Do not solve the issue by adding another overlay to hide the original overlay.

---

# 06 — IF GHOST FRAMES REMAIN, FOLLOW THE ACTUAL PIXELS

If the initramfs painter is gone but physical corruption remains, isolate the first pipeline stage that contains incorrect content.

Compare:

1. Phoc scene contents.
2. Actual GPU-rendered compositor output.
3. DMA-BUF identity.
4. DMA-BUF contents.
5. DECON window configuration.
6. DPP source addresses.
7. Hardware register state.
8. Physical AMOLED output.

Test alternating full-screen GPU patterns with distinct colours and frame numbers.

Verify that every new frame fully replaces the previous intended content.

Inspect:

- All active hardware windows.
- Legacy framebuffer backing.
- Kernel-side framebuffer refresh.
- DECON shadow register updates.
- DPP configuration.
- Partial-update regions.
- DSI command-mode triggering.
- TE interrupts.
- Hardware window enable masks.
- Buffer age and damage history.
- GPU cache coherency.
- Swapchain image reuse.
- Actual producer and consumer synchronization.

Confirm that the previously removed native-path FBIOPAN_DISPLAY operation has not reappeared through another code path.

If GPU readback is correct but the physical display is wrong, investigate the actual hardware scanout path.

If GPU readback contains the old penguin, investigate compositor scene ownership, surface lifetime and boot-cover handling.

Do not indiscriminately change GPU synchronization, format mappings or damage tracking without evidence.

Implement the necessary corrections immediately when the cause is found.

---

# 07 — BUILD EVERYTHING ON THE PHYSICAL PHONE

The phone contains its own native ARM64 toolchain.

Use it.

Compile all affected production components directly on the phone.

Use the existing pinned build infrastructure:

```text
tools/s10plus/a67/build-mesa-kbase-wayland.sh
tools/s10plus/a67/build-wlroots-kbase-linear.sh
tools/s10plus/a67/build-phoc-native.sh
tools/s10plus/a67/gen-gpu-manifest.py
tools/s10plus/a67/sync-gpu-release-assets.sh
tools/s10plus/a67/nuxel-gpu-image-verify.sh
```

Use correct source pins and fresh or explicitly verified build directories.

Execute:

```text
tests/perf18d/test_boot_handoff.py
tests/perf18d/test-native-decon.c
tests/perf18d/test-present-fence.c
tests/perf18d/test-present-state.c
tests/perf18d/test-dmabuf-low-fd.c
tests/perf18d/test_packaging.py
tests/perf18d/test_runtime_evidence.py
tests/pwnage31000/test_preload_cinema.py
```

Also execute all relevant existing handoff and preload readiness tests.

Fix test failures and compilation errors.

Rebuild the required native libraries and applications.

Regenerate the release binaries, manifest and SHA256SUMS.

Do not merely update a manifest hash to make an old binary appear current.

The previous mission already established that stale deployed binaries caused significant problems.

Verify that every deployed component corresponds to the actual latest corrected source.

---

# 08 — DEPLOY ALL CHANGES TO THE LIVE PHONE

Use the repository's existing deployment scripts:

```text
scripts/nuxel-deploy-live.py
scripts/nuxel-live-install.py
scripts/rollback-restore-nuxel.sh
scripts/s10plus-debug-pack/nuxel-live-deploy.sh
```

Read their actual arguments and use the appropriate deployment path.

Preserve transactional backups.

Deploy all changed components, including:

- Native wlroots.
- Phoc where required.
- Mesa where required.
- Boot handoff components.
- Preload cinema controller.
- Configuration changes.
- Systemd changes.
- Updated graphics manifest.
- Updated SHA256SUMS.

Verify deployed file hashes and actual loaded runtime library hashes.

Ensure the guardian uses the correct regenerated manifest.

Ensure no stale binary is silently loaded.

Expected production runtime:

```text
WLR_BACKENDS=nuxel-decon,libinput
WLR_RENDERER=gles2
MESA_KBASE_NODE=/dev/mali0
GL_RENDERER=Mali-G76 MC12 (Panfrost)
backend=native-decon
```

No legacy CPU display bridge may compete with the native backend.

The legacy fallback must remain available for recovery, but cannot be the accepted production path.

---

# 09 — COMPLETE D1: FRAME PACING AND GPU SYNCHRONIZATION

Only after physical ghost-frame corruption has been eliminated, address the remaining frame-pacing limitation.

The previous agent measured approximately 18–20 FPS in its native diagnostic and identified a synchronous producer-fence wait inside:

```text
wlroots/render/gles2/pass.c
render_pass_submit()
eglClientWaitSync()
```

The synchronous GPU wait can block the compositor event loop.

However, distinguish actual GPU execution time from waiting overhead and DECON presentation cadence.

The owner's observation is that the real desktop underneath the boot animation is already FAST AND SMOOTH.

Therefore repeat equivalent benchmarks after eliminating the competing framebuffer writer.

Do not assume the previous 18–20 FPS measurement represents the corrected native desktop.

Measure:

- GPU submission time.
- Actual GPU completion time.
- Producer-fence wait.
- DECON submission time.
- Retire/release fence completion.
- Scheduling delay.
- Panel TE intervals.
- Physical presentation cadence.

Where the actual GPU and kernel interfaces support it, implement nonblocking producer completion and explicit acquire-fence synchronization.

Use a safe event-driven architecture.

The compositor event loop must remain responsive.

If producer fences cannot be exported through the existing kbase implementation, implement an appropriate asynchronous completion mechanism with correct context ownership and bounded lifetime.

Do not simply remove eglClientWaitSync and allow DECON to consume unfinished buffers.

Do not move EGL context operations to another thread without correct context ownership and synchronization.

Preserve all buffer locks until their actual consumers finish.

Preserve finite error handling and proper recovery.

Aim for sustained 55–60 FPS on representative workloads where the hardware permits.

Do not sacrifice correctness for benchmark numbers.

---

# 10 — COMPLETE D2: POWER TRANSITIONS

The previous implementation passes individual power transitions but can stall during rapid toggling.

Fix the underlying event-loop and synchronization problems.

Test at least 50 off/on cycles.

Include:

- Rapid power-button presses.
- Power-off during active rendering.
- Power-on during pending presentation.
- Extended screen-off duration.
- Brightness changes.
- Wake into the lockscreen.
- Wake after application activity.
- Repeated pattern and PIN unlocking.

Ensure:

- No event-loop deadlock.
- No stale powered/enabled state.
- No permanent black screen.
- No boot-animation reappearance.
- No competing framebuffer owner.
- No incorrect brightness restoration.
- No leaked DMA-BUF locks.
- No stale private desktop content on wake.

Preserve secure black-before-authorized-wake behaviour.

Verify actual Phoc lock lifecycle integration.

Do not treat secure_authorized=true as proof of secure physical presentation by itself.

---

# 11 — COMPLETE D3: REAL CLIENT DMA-BUF TRANSPORT

The existing app profile remains software-safe and some applications still use SHM transport.

Finish the complete production graphics architecture.

Qualify:

- GTK3 GLArea.
- GTK4 hardware rendering.
- Native Wayland EGL WSI.
- WebKitGTK accelerated compositing.
- WebGL where supported.
- Real client-created DMA-BUF export.
- Compositor DMA-BUF import.
- Persistent reusable client buffers.
- Concurrent accelerated applications.
- Flatpak compatibility.

Investigate and correct:

```text
EGL_BAD_ALLOC
invalid dmabuf size
Failed to create texture
Failed to upload buffer
```

Preserve the existing fd-ownership fixes.

Do not bind VGEM as though it were the Mali GPU.

Use actual backing allocation identity, correct DMA-BUF size, stride, format, modifier and synchronization.

Qualify the accelerated profile before promoting production configuration to the appropriate GPU-rendered/DMA-BUF profile.

Do not falsely label software SHM transport as fully accelerated zero-copy.

Normal GPU composition is allowed. Direct scanout of every individual application is not required.

Distinguish hardware video decoding from hardware GUI rendering and qualify each supported capability independently.

---

# 12 — PHYSICAL COLOUR AND DRAWING ACCEPTANCE

GPU-mediated readback already demonstrated correct compositor RGB pixels.

Physical display correctness is still required.

Render and physically verify:

- Pure red.
- Pure green.
- Pure blue.
- White.
- Black.
- Cyan.
- Magenta.
- Yellow.
- Gradients.
- Checkerboards.
- Distinct numbered alternating frames.

Confirm the existing DRM-to-DECON format mapping against the actual physical display.

Do not change the colour mapping merely because the owner reported an unrelated overlay issue.

The owner must confirm:

- Correct physical colours.
- Correct brightness.
- No old boot animation.
- No duplicate icons.
- No stale frames.
- No overlapping Home content.
- No flickering.
- No tearing.
- Smooth scrolling.
- Smooth app-drawer transitions.
- Responsive touch input.

Test static screens as well as animations.

A static lockscreen or desktop must remain continuously visible without occasional legacy frame replacement.

---

# 13 — PERFORMANCE AND ENDURANCE

After fixing presentation correctness, measure actual performance.

Compare equivalent healthy legacy and accelerated workloads.

Run:

- 60-second animated presentation.
- 10-minute animation test.
- 30-minute endurance test.
- 60-minute endurance test.
- Continuous app-drawer scrolling.
- Repeated Home/app-drawer transitions.
- Application launch and switching.
- Browser scrolling.
- Stremio 1080p playback.

Measure:

- Actual completed presentations.
- Full-window FPS.
- Frame-time p50/p95/p99.
- Maximum frame gap.
- CPU usage.
- GPU activity.
- GPU memory.
- RAM consumption.
- Buffer reuse.
- Descriptor counts.
- Thermal behaviour.
- Power consumption where measurable.
- Fence errors.
- Failed commits.

Use the previously added diagnostic controls:

```bash
NUXEL_TEST_GPU_READBACK=1
NUXEL_TEST_SECONDS=60
NUXEL_TEST_MIN_FPS=50
NUXEL_TEST_MAX_GAP_MS=100
```

Separate intensive pixel-validation runs from performance benchmarks.

Do not count fake or skipped hardware transactions as presented frames.

Do not infer physical FPS from client callbacks alone.

Target sustained smoothness near the actual 60 Hz display capability.

---

# 14 — DO NOT BREAK ANY OTHER NUXEL COMPONENT

Preserve all existing functioning capabilities:

- Mobile networking.
- Modem initialization.
- Wi-Fi.
- Bluetooth.
- USB networking.
- SSH.
- USB serial.
- Audio.
- Microphone.
- Existing telephony capabilities.
- Systemd services.
- Touch input.
- App drawer.
- Home screen.
- Application launches.
- Lockscreen.
- Pattern authentication.
- PIN fallback.
- Other existing supported unlock methods.
- Boot performance.
- Recovery mechanisms.

Verify zero unexpected failed systemd units.

Do not modify unrelated subsystems.

Do not overwrite EFS, RADIO, recovery or unrelated partitions.

Preserve DTB and DTBO unless a specifically proven graphics defect requires modification.

---

# 15 — REBOOT AND PROVE PERSISTENCE

The previous agent achieved three normal warm boots.

However, those boots cannot be accepted as production graphics success because the physical display still showed the competing boot animation.

Repeat reboot qualification after the actual ghost-frame fix.

Complete at least three consecutive normal boots, including a physically verified cold boot.

After every boot, verify:

```text
Original boot animation starts normally
Boot animation terminates correctly
No surviving initramfs painter
No competing framebuffer writer
Native DECON owns physical display
GLES2 compositor active
Mali-G76 hardware rendering active
Correct deployed artifact hashes
No graphics fallback active
Correct physical colours
No flickering or stale frames
Working lockscreen
Working pattern/PIN unlock
Working power button
Working networking
Zero unexpected failed units
```

The entire transition must happen automatically.

Do not rely on manually creating stop files, restarting services, removing latches or performing repair commands after every boot.

---

# 16 — TWRP RECOVERY AGREEMENT

If we reboot and the phone appears in TWRP, consider that a FAILED NORMAL BOOT.

The owner may have manually placed the device into TWRP after observing a bootloop.

TWRP is not a successful Nuxel boot.

If this happens:

1. Record the failed candidate and exact boot attempt.
2. Retrieve available pstore, ramoops, last_kmsg and kernel crash evidence.
3. Preserve the recovery environment and existing rollback artifacts.
4. Identify the actual cause.
5. Implement the necessary correction.
6. Rebuild the corrected component on-device where possible, or recover the known-good Nuxel environment to rebuild natively.
7. Verify artifact hashes and the correct target partition.
8. Reflash only the necessary verified artifact using the established device procedure.
9. Reboot normally again.
10. Verify actual Nuxel userspace and physical accelerated presentation.

Repeat this evidence-driven repair cycle when required.

Do not repeatedly flash the same failing artifact.

Do not blindly experiment with partitions.

Do not overwrite TWRP.

Do not destroy known-good recovery images.

If a genuine physical intervention is required, request that specific intervention and continue afterward.

Returning to the legacy slow renderer is recovery, not mission completion.

---

# 17 — FINAL REPORT AND GITHUB DELIVERY

Maintain and complete:

```text
./zc-report.md
```

Preserve prior evidence and distinguish new findings from previous results.

Include:

- Exact ghost-frame root cause.
- Evidence identifying the competing writer.
- Before/after process and framebuffer ownership.
- Before/after ioctl traces.
- Actual boot-animation termination evidence.
- All implemented corrections.
- Changed files.
- Native compilation results.
- Regression test results.
- Deployed hashes.
- Actual loaded library hashes.
- Kernel identity.
- Physical colour acceptance.
- Physical drawing integrity.
- Client DMA-BUF qualification.
- Compositor-to-panel zero-copy qualification.
- Frame pacing results.
- Before/after performance.
- Endurance results.
- Power-cycle results.
- Secure lockscreen results.
- Subsystem regression results.
- Failed boot history and corrective actions.
- Successful normal reboot IDs.
- Cold-boot confirmation.
- Recovery procedure.
- Final owner acceptance.

Commit and push all production changes and the completed report to:

`cs/perf18d-zerocopy-break-the-wall`

Update PR #100.

Keep the PR open.

DO NOT merge into main. The owner will merge after final physical acceptance.

---

# FINAL SUCCESS CONDITION

The real physical Nuxel phone must have:

- Genuine Mali-G76 hardware acceleration.
- Native GLES2 composition.
- Working compositor-to-panel DMA-BUF zero-copy.
- Qualified accelerated client DMA-BUF transport.
- A clean boot-animation handoff.
- No competing framebuffer writers.
- No spinning penguin ghost frame.
- No overlapping old content.
- Correct colours and brightness.
- Smooth scrolling and animations.
- Responsive touch input.
- Reliable synchronization.
- Fully functional display sleep and wake.
- Secure lockscreen and authentication.
- No new subsystem regressions.
- Persistent native graphics across normal reboots.

The primary goal is a genuinely fast and smooth desktop that remains correctly visible on the physical panel.

Do not declare FULL_SUCCESS while the owner is still looking at a flickering or corrupted display.

Do not stop at another partial milestone simply because the remaining implementation is difficult.

Execute the complete:

FIX → BUILD → DEPLOY → TEST → REPAIR → RETEST → REBOOT → VERIFY

cycle until production acceptance is achieved or a genuine blocker requires owner intervention.

**KILL THE GHOST FRAME. FINISH ZEROCOPY. BREAK THE FINAL WALL.**
