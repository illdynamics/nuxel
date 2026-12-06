# PERF18L — ZEROCOPY: BREAK THE FINAL WALL

## MISSION: FULL IMPLEMENTATION AND LIVE QUALIFICATION

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/perf18d-zerocopy-break-the-wall`

Pull request: https://github.com/illdynamics/nuxel/pull/100

Starting commit: `20a4a5978a8fb3f9dd67fdb339c449d3b6294a8d`

Final report: `./zc-report.md`

You are taking over the existing Nuxel native hardware graphics acceleration and ZeroCopy implementation on the physical Samsung Galaxy S10+.

The phone is currently back on the legacy, slower display implementation because it provides correct colours and no drawing glitches.

Your mission is to deliver the responsiveness and smoothness of the accelerated implementation combined with the visual correctness, reliability and functionality of the legacy implementation.

This is an implementation, repair, deployment and testing mission.

**This is NOT another research mission, feasibility study, audit or recommendation exercise.**

Investigate only as necessary to identify defects, then immediately implement, build, deploy and test their corrections.

Do not stop at PARTIAL_SUCCESS merely because significant progress has been made. Continue through the repair and validation cycle until FULL_SUCCESS is achieved, unless a genuine physical intervention or safety-critical blocker prevents further execution.

Do not take shortcuts to save time or tokens.

---

## 01 — Final required architecture

The intended production pipeline is:

```text
Native GTK / WebKit / EGL applications
                |
        Mali-G76 / Panfrost
                |
        DMA-BUF client transport
                |
         Phoc / wlroots GLES2
                |
    Persistent DMA-BUF swapchain
                |
       Native nuxel-decon backend
                |
        Samsung DECON / DPP
                |
            AMOLED panel
```

Mandatory characteristics:

- Real Mali-G76 hardware rendering.
- Native accelerated Phoc compositor.
- Persistent, reusable DMA-BUF output buffers.
- Zero CPU framebuffer copying between compositor and display.
- Correct GPU producer synchronization.
- Correct DECON consumer synchronization.
- Hardware display scaling.
- Correct buffer ownership and lifetime.
- Correct colours and brightness.
- No stale or overlapping GUI elements.
- No flashing, corruption, tearing or frozen frames.
- Fully functional lockscreen and authentication.
- Fully functional display sleep and wake.
- Automatic activation after reboot.
- No Android userspace dependencies.

Implement actual client-to-compositor DMA-BUF transport for compatible accelerated clients as well. Do not confuse compositor-to-panel zero-copy with complete client-to-panel zero-copy.

Normal GPU composition is allowed and necessary for overlapping surfaces. Direct scanout of every individual application is not required.

Do not claim zero-copy for clients that are still transporting their rendered content through shared memory.

---

## 02 — Integrate the latest offline corrections

Pull in the latest branch commits.

The offline changes include:

- `43f5a4ac`: completed DECON fence watcher removal and deadline race correction.
- `372dab1b`: split-fence regression coverage.
- `e57bf0bc`: corrected diagnostic readback path and sustained-performance acceptance controls.
- `20a4a597`: initial ZeroCopy completion report.

Review and reconcile the branch divergence with current main without discarding either branch's valid changes. Do not force-push and do not merge the PR into main.

Build and execute the new regression tests.

Fix any compilation errors, test failures or integration defects encountered.

Do not revert valid earlier improvements merely to make new tests pass.

---

## 03 — Preserve the known-good phone

Before changing the running graphics stack:

- Identify the actual live kernel, boot ID, device revision and installed graphics components.
- Establish why the current phone is running the legacy display path.
- Record whether `/var/lib/nuxel/graphics-safe` or `/run/nuxel-gpu-fallback` is active.
- Preserve the existing working recovery images.
- Verify rollback image hashes.
- Back up the current working userspace graphics implementation.
- Verify SSH, USB serial and TWRP recovery access.
- Preserve the existing device configuration and user data.

Do not modify modem, EFS, RADIO, recovery or unrelated partitions.

Preserve DTB and DTBO unless a specifically demonstrated graphics defect genuinely requires a change.

Capture a healthy legacy-renderer performance baseline before switching to native acceleration.

---

## 04 — Build everything natively on the physical phone

The Nuxel phone has a working native ARM64 build toolchain.

Use it.

Build every changed production component on the phone itself, including Mesa, wlroots, Phoc, diagnostics, graphics integration components and the kernel if kernel modifications are required.

Use the existing canonical scripts, including:

```text
tools/s10plus/a67/build-mesa-kbase-wayland.sh
tools/s10plus/a67/build-wlroots-kbase-linear.sh
tools/s10plus/a67/build-phoc-native.sh
tools/s10plus/a67/gen-gpu-manifest.py
tools/s10plus/a67/sync-gpu-release-assets.sh
tools/s10plus/a67/nuxel-gpu-image-verify.sh
```

Read their actual arguments and environment requirements.

Use fresh or explicitly verified build directories.

Do not use stale build artifacts, stale patches or outdated binaries from previous missions.

Verify:

- Source revisions.
- Patch application.
- Build configuration.
- Native AArch64 ELF architecture.
- Linked dependencies.
- Exported symbols.
- Build receipts.
- SHA256 hashes.
- Actual runtime library mappings.

Regenerate the canonical release assets, GPU manifest and SHA256SUMS.

Do not build the correct source and accidentally deploy the previous binary.

---

## 05 — Deploy the actual accelerated implementation

Use the repository's existing live deployment infrastructure, including:

```text
scripts/nuxel-deploy-live.py
scripts/nuxel-live-install.py
scripts/rollback-restore-nuxel.sh
scripts/s10plus-debug-pack/nuxel-live-deploy.sh
```

Use transactional deployment and verified backups.

Ensure the correct production wrapper, graphics profile, compositor, Mesa libraries, wlroots libraries and service configuration are installed.

Verify that the running processes actually load the new binaries and libraries.

The expected native runtime configuration is:

```text
WLR_BACKENDS=nuxel-decon,libinput
WLR_RENDERER=gles2
MESA_KBASE_NODE=/dev/mali0
GL_RENDERER=Mali-G76 MC12 (Panfrost)
backend=native-decon
```

Do not allow both the legacy framebuffer bridge and native DECON backend to own the physical display simultaneously.

Preserve the recovery fallback, but do not use it as the successful production configuration.

Clear recovery latches only after the candidate has been staged and verified and recovery access is available.

---

## 06 — Eliminate the colour glitch permanently

The previous implementation produced blue/red-tinted colours.

The repository already contains a corrected WIN_CONFIG UAPI format translation, but physical acceptance remains outstanding.

Verify the entire real colour pipeline:

```text
GPU output format
DMA-BUF fourcc
Little-endian byte layout
WIN_CONFIG UAPI format
dpu_translate_fmt_to_dpp
DPP register format
DECON OUTFIFO RGB/BGR order
Physical AMOLED colours
```

Use actual kernel source and the actual running kernel.

Render known GPU-generated patterns containing:

- Pure red.
- Pure green.
- Pure blue.
- White.
- Black.
- Cyan.
- Magenta.
- Yellow.
- Colour gradients.
- Asymmetric corner markers.
- Checkerboards.
- Distinct numbered frames.

Verify both GPU buffer contents and the physical panel.

Use static patterns long enough for the owner to identify the physical colours correctly.

If the GPU output is correct but the physical panel is wrong, correct the canonical DECON/DPP format translation or output colour-order boundary responsible.

Do not stack compensating swaps across multiple layers.

Do not implement colour-filter workarounds in the GUI.

Do not introduce a CPU pixel conversion.

Preserve correct alpha and opaque-composition behaviour.

Test supported XRGB, ARGB, XBGR and ABGR paths.

Use GPU-mediated readback for diagnostic validation where direct readback is affected by the documented coherency problem.

Remember that successful GPU readback does not establish correct physical scanout.

Continue until the owner confirms the panel's physical colours are correct.

---

## 07 — Eliminate drawing glitches and stale content

The earlier accelerated implementation exhibited:

- Duplicate icons.
- Old Home content underneath the app drawer.
- Overlapping content.
- Stale frames.
- Red flashes.
- Rendering corruption.
- Intermittent unresponsiveness.

The repository already removes the legacy post-submit FBIOPAN_DISPLAY operation and corrects padded source stride handling.

Verify these corrections against the deployed binaries and real ioctl sequence.

Native WIN_CONFIG must not subsequently be overwritten with legacy framebuffer backing.

Check all hardware windows and ensure unused windows are disabled.

Verify correct:

- Source dimensions.
- Padded framebuffer width.
- Logical crop.
- Byte stride.
- Destination dimensions.
- Hardware scaling.
- DMA-BUF size.
- Full contiguous device IOVA coverage.
- Format and modifier.
- Plane offsets.
- Opaque composition.
- Buffer age and damage history.
- Scene occlusion.
- Render-pass clear/load behaviour.
- Surface destruction.
- Swapchain reuse.

Use alternating numbered GPU frames with entirely different backgrounds to identify the first pipeline stage where incorrect pixels appear.

If needed, temporarily use full GPU-rendered damage to isolate partial-damage defects.

Do not permanently disable an optimization merely to hide an unresolved correctness problem.

Do not solve stale content by switching back to pixman or CPU framebuffer copying.

Remove the underlying defect.

---

## 08 — Complete DMA-BUF synchronization and lifetime

Verify and correct synchronization at every producer/consumer boundary.

GPU rendering must complete before DECON consumes the relevant pixels.

DECON must finish with an old buffer before that buffer can be reused.

Verify:

- Producer fences.
- Retire fences.
- Release fences.
- Actual Samsung fence semantics.
- Event-loop ordering.
- Deadline handling.
- Both possible split-fence completion orders.
- Persistent front-buffer ownership.
- Pending-buffer ownership.
- Failed submission cleanup.
- EHOSTDOWN recovery.
- Nonqueued WIN_CONFIG handling.
- DMA-BUF descriptor ownership.
- IOVA map/unmap symmetry.
- Kernel attachment lifetime.
- GPU cache maintenance and coherency.

Do not count fake or skipped hardware transactions as displayed frames.

Verify the actual kernel semantics of remained_frames rather than assuming a zero value always has the same meaning on every kernel revision.

The previous offline corrections remove completed fence event watchers to avoid repeated event-loop wakeups.

Execute and extend those regression tests.

Investigate the actual frame pacing bottleneck. Determine how much time is spent rendering, waiting for GPU completion, submitting WIN_CONFIG, waiting for retirement and scheduling the next frame.

Where supported, implement asynchronous producer-to-display synchronization instead of unnecessary blocking waits.

Do not remove synchronization simply to improve benchmark numbers.

Never permit GPU rendering into a buffer still owned by the display controller.

---

## 09 — Complete accelerated client transport

The existing implementation previously encountered:

```text
eglCreateImageKHR failed: EGL_BAD_ALLOC
Failed to create texture
Failed to upload buffer
invalid dmabuf size
```

The imported-BO export_fd ownership defect has already been identified and patched.

A valid DMA-BUF descriptor may legally have the value 0.

Do not assume descriptor-number hoisting alone repairs every DMA-BUF import defect.

Verify the real backing object identity, allocation size, stride, modifier, ownership and lifetime.

Complete and qualify:

- Native Wayland EGL WSI.
- Mali kbase DMA-BUF import/export integration.
- Exportable udmabuf-backed GPU allocations.
- Compositor import of client-created buffers.
- Repeated client allocation/reuse/destruction.
- GTK3 GLArea.
- GTK4 accelerated rendering.
- WebKitGTK accelerated compositing.
- WebGL where supported.
- Application launch and shutdown.
- Flatpak application compatibility.

Do not bind VGEM as though it were the real Mali rendering device.

Do not advertise unsupported DMA-BUF formats or modifiers.

Test applications simultaneously, not just isolated EGL probes.

Prove actual hardware rendering and actual client buffer transport independently.

Where a client still requires SHM, identify and repair its underlying limitation where technically possible. Explicitly document any remaining SHM path instead of claiming complete end-to-end zero-copy.

---

## 10 — Power, brightness and secure lockscreen

The previous agent corrected a backend power-state deadlock involving the existing display-control FIFO.

Physically verify that fix.

Test at least 50 display-off/display-on cycles.

Include:

- Rapid power-button presses.
- Power-off during active animation.
- Power-on after prolonged sleep.
- Wake during pending presentation.
- Brightness changes.
- Locking while an application is active.
- Waking directly into the lockscreen.
- Pattern unlock.
- PIN fallback.
- Other existing supported unlock methods.
- Incorrect authentication attempts.
- Repeated lock/unlock transitions.

Inspect actual compositor lock lifecycle integration.

A nonzero security generation and secure_authorized=true are not sufficient proof that the currently displayed content is authorized.

Verify that lock transitions invalidate old presentation authorization.

Guarantee that the display cannot reveal previously unlocked content during wake or authentication.

Preserve black-before-authorized-wake behaviour.

Fix any direct backend power-state manipulation that leaves Phoc or wlroots output state inconsistent.

Do not weaken security to make presentation work.

---

## 11 — Performance qualification

The previous diagnostic measured approximately 38.5 native presentations per second.

A separate GTK animation measured approximately 59.1 FPS, but that is not proof of sustained physical panel presentation.

Aim for the Galaxy S10+'s 60 Hz native display capability.

Initial active-workload targets:

- Sustained 55–60 FPS where the workload permits.
- Approximately 16.7 ms frame intervals at 60 FPS.
- Consistent frame pacing.
- No visible animation stalls.
- No sustained CPU polling.
- Stable memory usage.
- Stable GPU allocations.
- Zero unexpected fence timeouts.
- Zero fatal presentation failures.
- Zero unexpected DMA-BUF import errors.
- Zero rendering corruption.

Use the updated native diagnostic controls:

```bash
NUXEL_TEST_GPU_READBACK=1
NUXEL_TEST_SECONDS=60
NUXEL_TEST_MIN_FPS=50
NUXEL_TEST_MAX_GAP_MS=100
```

Use `NUXEL_TEST_VERIFY_EVERY` for periodic pixel-validation runs.

Separate pixel-validation workloads from pure performance workloads so diagnostic readback overhead does not distort performance comparisons.

Measure equivalent workloads on both the legacy and accelerated implementations.

Run:

- 60-second animated presentation.
- 10-minute animated presentation.
- 30-minute endurance test.
- 60-minute endurance test.
- Continuous app-drawer scrolling.
- Repeated Home/app-drawer transitions.
- Application switching.
- Browser scrolling.
- Stremio 1080p playback.

Capture:

- Actual completed presentations.
- Full-window FPS.
- Frame-time p50/p95/p99.
- Maximum frame gap.
- CPU usage.
- GPU activity.
- GPU memory.
- System RAM.
- Buffer allocations and reuse.
- File descriptor counts.
- Fence errors.
- Thermal behaviour.
- Power consumption where measurable.

Use physical display observation and real hardware presentation evidence.

Do not claim 60 FPS based solely on client animation callbacks.

Do not artificially increase presentation counters.

---

## 12 — Preserve everything else

Do not break any existing Nuxel functionality while implementing graphics acceleration.

Specifically preserve:

- Wi-Fi.
- Mobile networking.
- Existing modem initialization.
- Bluetooth.
- USB networking.
- SSH and serial access.
- Audio playback and microphone functionality.
- Existing telephony functionality.
- Touch input.
- App drawer.
- Application launching.
- Home screen.
- Lockscreen.
- All existing unlock methods.
- Systemd services.
- Brightness and power management.
- Existing recovery mechanisms.

Preserve the existing boot-performance improvements.

Compare every subsystem against its actual healthy baseline. Do not claim previously incomplete hardware capabilities have been fixed unless they were genuinely fixed and tested.

Ensure zero unexpected failed systemd units.

Do not modify unrelated subsystems unless necessary to repair a regression introduced by this mission.

---

## 13 — Reboot and prove persistence

A working live deployment is NOT mission completion.

Once the implementation is fully functional, reboot the physical phone normally.

After each reboot, verify:

```text
Native DECON backend active
GLES2 compositor active
Mali-G76 hardware renderer active
Correct graphics components loaded
No software fallback active
Correct physical colours
No drawing glitches
Lockscreen functioning
Power-button wake functioning
Networking functioning
No unexpected failed units
```

Complete at least three consecutive successful normal boots, including a cold boot.

Repeat representative presentation and lock/wake tests after each boot.

Confirm that activation requires no manual environment changes, service restarts, latch removal or repair commands.

The accelerated implementation must be the persistent production default.

---

## 14 — TWRP recovery agreement

IMPORTANT:

If the phone is rebooted and subsequently becomes available in TWRP, interpret that as a failed normal boot.

The owner may have manually placed it into TWRP because Nuxel bootlooped.

TWRP is NOT evidence of a successful reboot.

If this happens:

1. Record the failed boot and associated candidate build.
2. Collect available pstore, ramoops, kernel panic logs and boot diagnostics.
3. Preserve the recovery environment.
4. Identify and correct the cause of the failure.
5. Rebuild the corrected component.
6. Verify artifact integrity, target partition and recovery prerequisites.
7. Deploy or reflash the corrected candidate using the established device procedure.
8. Reboot normally again.
9. Verify actual Nuxel userspace and the native graphics stack.

Repeat the evidence-driven repair cycle as necessary.

Do not repeatedly flash the same failing artifact.

Do not blindly experiment with partitions.

Do not overwrite the recovery environment or known-good rollback images.

If physical owner intervention is genuinely necessary, request only that specific intervention and resume the mission afterward.

Never treat a rollback to the old slow renderer as FULL_SUCCESS.

---

## 15 — Final owner acceptance

The owner must physically confirm:

- Correct colours.
- Correct brightness.
- No blue or red tint.
- No duplicated icons.
- No overlapping or stale GUI content.
- No flickering.
- No visible tearing.
- Smooth app-drawer scrolling.
- Responsive touch input.
- Correct Home transitions.
- Correct lockscreen behaviour.
- Correct power-off and wake.
- Working application rendering.
- Successful accelerated rendering after normal reboot.

If any acceptance test fails, continue implementing corrections.

Do not produce another lengthy report explaining why the implementation is theoretically working while the owner is looking at a broken display.

Physical visual correctness is mandatory.

---

## 16 — Final report and GitHub delivery

Maintain and complete:

```text
./zc-report.md
```

Include:

- Final objective status.
- Starting and final commit hashes.
- Exact root causes discovered.
- Every implemented correction.
- Changed files.
- Native build receipts.
- Deployed artifact hashes.
- Loaded runtime library hashes.
- Kernel identity.
- Actual graphics architecture.
- Client-to-compositor transport qualification.
- Compositor-to-panel zero-copy qualification.
- Physical colour verification.
- Drawing integrity results.
- Frame pacing measurements.
- Before/after performance comparison.
- Endurance results.
- CPU and GPU resource usage.
- Memory stability.
- Security and lockscreen tests.
- Power and brightness tests.
- Networking and subsystem regression results.
- All failed boots and their corrections.
- Successful reboot IDs.
- Recovery instructions.
- Physical owner confirmations.
- Any genuinely remaining limitations.

Commit and push all production source changes, tests, build integration and the final report to:

`cs/perf18d-zerocopy-break-the-wall`

Update PR #100.

Keep the PR open.

Do not merge into main. The owner will merge it after final acceptance.

---

# FINAL SUCCESS CONDITION

FULL_SUCCESS requires the actual physical Nuxel phone to be running with:

- Genuine Mali-G76 hardware acceleration.
- Verified native compositor-to-panel DMA-BUF zero-copy.
- Qualified accelerated DMA-BUF client transport.
- Correct physical colours.
- Correct brightness.
- No stale content.
- No drawing glitches.
- Smooth and responsive animations.
- Correct synchronization and buffer ownership.
- Fully working display sleep and wake.
- Secure lockscreen and unlock functionality.
- No newly broken subsystems.
- Persistent accelerated operation across normal reboots.
- Completed performance and endurance testing.

Do not replace implementation with recommendations.

Do not stop because the implementation has become difficult.

Do not mark unfinished work as completed.

Execute the complete build → deploy → test → repair → retest → reboot → verify cycle.

The objective is a genuinely working production-quality Nuxel accelerated graphics stack, not another experimental milestone.

**BREAK THE FINAL WALL.**
