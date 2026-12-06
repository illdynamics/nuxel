# PERF18D — ZEROCOPY BIZZNIZZ: NO MORE EXCUSES

## SINGLE GOAL — FINISH PRODUCTION ZERO-COPY GRAPHICS

Continue the existing PERF18D mission immediately.

This is an ACTION-ONLY engineering mission.

The sole objective is a fully functional, persistent, production-default, hardware-accelerated graphics presentation pipeline on the physical Nuxel phone, eliminating CPU-mediated framebuffer copying and scaling and delivering substantially improved everyday responsiveness.

Do not create another investigation mission.

Do not create another branch.

Do not repeat previous root-cause investigations unnecessarily.

Do not produce another final report while actionable engineering tasks remain.

Do not stop because an existing build environment is unavailable when alternative build environments can reasonably be established.

Fix the build infrastructure, fix the graphics stack, build it, deploy it, test it, optimize it, reboot it and finish it.

---

# 1. CONTINUE THE EXISTING WORK

Repository:

https://github.com/illdynamics/nuxel

Local repository:

`/Users/wicked/x/nuxel`

Existing feature branch:

`cs/perf18d-zerocopy-break-the-wall`

All eight commits from the previous session have reportedly been pushed.

Preserve all previous work and unrelated local files.

Do not reset the branch to main.

Do not discard previous PERF18B, PERF18C or PERF18D changes.

Physical target:

- Samsung Galaxy S10+
- SM-G975F
- beyond2lte
- Exynos 9820
- Mali-G76
- Existing Linux 4.14.253 kernel family
- Currently running modified kernel #5
- Samsung vendor kbase GPU driver
- Samsung DECON/DPU20/DPP display driver
- Native Nuxel Linux userspace
- Phoc and wlroots
- Native Mesa/Panfrost kbase integration

Connection:

- SSH: `root@10.11.12.99`
- Key: `~/.ssh/wicked_wqn_id_rsa`

Use the established verified SSH host key.

The phone is currently operational, with zero failed systemd units and the known-good CPU framebuffer bridge active.

That is a temporary recovery configuration, NOT the final deliverable.

---

# 2. ESTABLISHED FINDINGS — DO NOT REDISCOVER THEM

The previous session already accomplished:

- Kernel #5 compiled natively.
- Modified BOOT image flashed and readback-verified.
- Normal Nuxel reboot successful.
- VGEM DRM device available.
- `/dev/mali0` available.
- `/dev/fb0` available.
- Nine kbase import diagnostic markers implemented in patch 0029.
- Fifty consecutive standalone GPU DMA-BUF import/render operations passed.
- No import failures during that standalone stress test.
- Incorrect GPU device selection identified through strace.
- Exact wlroots/Mesa implementation target identified.

The newly identified problem:

Phoc's GLES2 renderer fails initialization because wlroots automatically discovers `/dev/dri/renderD128`, which belongs to VGEM.

The kbase VERSION_CHECK and GET_GPUPROPS ioctls are then incorrectly issued against VGEM.

VGEM returns ENOTTY.

EGL initialization fails.

Phoc falls back to Pixman software rendering.

The actual Mali device `/dev/mali0` is reportedly never opened by the failing renderer path, despite MESA_KBASE_NODE being configured.

Relevant existing patch:

`tools/s10plus/a67/wlroots-kbase-surfaceless.patch`

The previous session could not rebuild the corrected wlroots/Mesa stack because the macOS Podman libkrun VM failed to remain reachable.

This continuation explicitly authorizes resolving that infrastructure problem.

---

# 3. EXPANDED BUILD INFRASTRUCTURE AUTHORIZATION

You are authorized to perform the necessary non-destructive build infrastructure work, including:

- Diagnose and repair the existing Podman machine.
- Restart the existing Podman machine.
- Repair incorrect Podman system connection settings.
- Create a separate AppleHV-backed Podman machine.
- Create a dedicated ARM64 Linux build environment.
- Install necessary build dependencies.
- Use native ARM64 compilation on the physical Nuxel phone.
- Use an alternative available Linux VM.
- Use compatible container tooling.
- Cross-compile for ARM64 with the correct target sysroot.
- Use an existing authorized Linux build host.
- Use existing repository-compatible ARM64 CI infrastructure.

Preserve existing unrelated containers, images, volumes, VM configurations and user data.

Do not run global Podman resets, delete existing machines or wipe unrelated build infrastructure.

You are not authorized to destroy unrelated environments just to fix this build.

The build infrastructure is now part of the mission.

Do not classify an unavailable Podman socket as an automatic terminal blocker.

---

# 4. IMMEDIATE ACTION — RESTORE ARM64 BUILD CAPABILITY

Start by inspecting the existing Podman installation.

Use appropriate commands, including:

- `podman machine list`
- `podman machine inspect`
- `podman system connection list`
- `podman machine info`
- `podman machine ssh`
- `podman info`
- `podman ps`

Inspect the actual VM process, provider, socket configuration, connection metadata and relevant startup logs.

The previously reported failure involved:

- macOS ARM64.
- Podman 6.2.1.
- libkrun provider.
- Local API connection refused on port 61937.
- Machine list incorrectly reporting a running machine while SSH reported it was not running.

Use a bounded repair attempt.

Do not spend hours repeating identical Podman start commands.

If the existing libkrun machine cannot be restored promptly, create a separate dedicated AppleHV machine using the installed Podman version's supported options.

For example, after verifying the supported command syntax:

`podman machine init --provider applehv --cpus 8 --memory 12288 --disk-size 80 nuxel-arm64-build`

Then:

`podman machine start nuxel-arm64-build`

Adjust CPU, RAM and disk allocation according to actual available resources.

Use the new machine's correct Podman connection.

Do not accidentally redirect unrelated existing container workloads.

Verify:

- Linux guest reachable.
- ARM64/aarch64 architecture.
- Container engine operational.
- Required source tree accessible.
- Required build dependencies available.
- Sufficient storage and memory.
- Ability to compile and produce ARM64 ELF binaries.

If AppleHV is unavailable, immediately proceed to another viable build route.

Preferred alternatives include:

1. Native build on Nuxel.
2. Dedicated ARM64 Linux VM.
3. Existing authorized Docker or compatible Linux container environment.
4. ARM64 cross-compilation on an available Fedora/Linux host.
5. Existing ARM64 repository CI builder.

Use pinned source revisions, compatible dependencies and the correct target ABI.

Do not substitute incompatible distribution builds.

Verify the resulting build artifacts against the actual installed phone userspace.

Do not stop after restoring the build environment.

Immediately proceed with the graphics fix.

---

# 5. IMPLEMENT THE WLROOTS GPU DEVICE-SELECTION FIX

Read the exact existing wlroots source revision and Nuxel patches.

Inspect:

- `wlr_renderer_autocreate`
- Renderer autocreation with a DRM file descriptor.
- EGL device discovery.
- EGL platform selection.
- Headless backend initialization.
- Existing Nuxel kbase surfaceless integration.
- Mesa device selection and kbase configuration.
- Existing Nuxel graphics environment variables.
- Allocator initialization.
- DMA-BUF protocol device advertisement.

Implement an explicit and correct distinction between:

- The actual Mali hardware rendering device.
- The VGEM memory-sharing/device-discovery infrastructure.
- The Samsung DECON physical display controller.

When the Nuxel headless GLES2 renderer uses the vendor kbase path, ensure the genuine Mali hardware renderer is selected.

Do not let generic DRM discovery silently replace the intended kbase GPU with VGEM.

Do not blindly pass `/dev/mali0` into APIs that require a genuine DRM file descriptor.

The kbase device is not a DRM render node.

Instead, correct the renderer/EGL selection path so the supported surfaceless kbase mechanism opens the Mali device through its proper interface.

Keep VGEM available where it legitimately assists WebKit or buffer allocation.

Do not route Mali-specific ioctls to VGEM.

Inspect the existing wlroots environment-variable handling, including WLR_RENDERER, WLR_RENDER_DRM_DEVICE and Nuxel-specific MESA_KBASE_NODE behavior.

Do not assume environment variables alone solve the underlying file-descriptor routing problem.

Implement the required source patch.

Update the existing canonical Nuxel patch series.

Build the corrected wlroots stack.

Rebuild the pinned Wayland-WSI Mesa stack if necessary for correctness or ABI compatibility.

Rebuild Phoc if required.

Do not stop at preparing patch files.

---

# 6. DEPLOY AND PROVE HARDWARE GPU RENDERING

Prepare verified backups of the currently installed graphics libraries, compositor and configuration.

Arm the independent graphics rollback mechanism before deployment.

Install the corrected compatible graphics stack.

Restart the graphics session through its canonical startup mechanism.

Verify:

- Phoc starts successfully.
- GLES2 renderer initializes.
- Mali-G76 hardware rendering is active.
- `/dev/mali0` is opened through the correct path.
- kbase VERSION_CHECK succeeds.
- kbase GET_GPUPROPS succeeds.
- VGEM remains available.
- Mali-specific ioctls are not incorrectly issued against VGEM.
- No unintended Pixman fallback occurs.
- No llvmpipe or softpipe fallback occurs.
- Home PWA remains operational.
- WebKit GPU rendering remains operational.
- DECON retains physical panel ownership.

Use:

- EGL renderer information.
- Actual process file descriptors.
- strace.
- Relevant compositor logs.
- GPU allocation and activity information.
- Existing native test programs.

Prove the hardware renderer is genuinely functioning.

Do not mistake fixing GLES2 initialization for completing zero-copy presentation.

This is only the first outstanding implementation gate.

---

# 7. REPRODUCE AND FIX THE ORIGINAL EGL_BAD_ALLOC

Once the real GPU compositor is functioning again, resume the original zero-copy failure investigation using the existing kernel #5 instrumentation.

The standalone import/render probe already passes.

Run the production compositor workload with:

- Home PWA active.
- WebKit hardware rendering active.
- Multiple ordinary applications.
- Actual compositor output buffers.
- Correct production allocation flags.
- Actual DMA-BUF imports.
- Real display presentation.

Capture the existing PERF18D-IMPORT diagnostic markers when failures occur.

Use those markers to identify the precise failing allocation/import branch.

Distinguish:

- DMA-BUF attachment failures.
- SAME_VA restrictions.
- GPU virtual-address exhaustion.
- Cookie exhaustion.
- Mapping failures.
- Incorrect memory flags.
- Resource lifetime errors.
- Repeated EGLImage allocation.
- GPU/display synchronization errors.

If the original error returns, implement the actual corrective patch in the responsible layer.

Mesa fixes are authorized.

kbase kernel fixes are authorized.

Allocator fixes are authorized.

wlroots fixes are authorized.

Phoc fixes are authorized.

WebKit graphics lifecycle fixes are authorized where justified by evidence.

Do not merely add more diagnostics.

Do not blindly increase memory limits.

Do not disable GPU rendering.

Do not remove the Home PWA.

Do not periodically terminate WebKit to conceal a leak.

---

# 8. FINISH THE REAL ZERO-COPY ARCHITECTURE

The intended production architecture is:

Native applications
→ Mali-G76 GPU rendering
→ Phoc/wlroots hardware composition
→ Persistent DMA-BUF output buffers
→ Native Samsung DECON/DPP presentation
→ AMOLED panel.

Prefer direct compositor-output integration.

Implement a native DECON output backend or an equivalent direct output-buffer mechanism if needed to eliminate the fragile external screencopy architecture.

Avoid unnecessary intermediate GPU blits wherever safely achievable.

Implement:

- Persistent display-compatible render targets.
- Correct GPU/display buffer allocation.
- Correct format, modifier, stride and alignment handling.
- Correct DMA-BUF attachment and mapping.
- Acquire and release fences.
- Display retire synchronization.
- Safe buffer reuse.
- Bounded swapchain management.
- Correct DMA-BUF and EGLImage lifecycle.
- Hardware DPP scaling.
- Damage tracking.
- Event-driven presentation.
- Adaptive frame pacing.

The old CPU framebuffer copying, NEON scaling and CPU color conversion must disappear from the active production presentation path.

A genuine hardware-composed DMA-BUF path with an additional GPU blit must be accurately distinguished from pure direct compositor-output scanout.

Continue pursuing elimination of that extra blit where practical.

Do not claim zero-copy if the CPU is still performing the full-frame presentation copy.

---

# 9. FIX WATCHDOG AND UNEXPECTED REBOOT FAILURES

Previous sessions captured watchdog panic and unexpected reboot evidence.

These failures are not resolved simply because the GPU renderer now initializes.

Inspect previous last_kmsg, ramoops, pstore and systemd journal evidence.

Determine whether the failures involve:

- GPU job hangs.
- Display-controller hangs.
- Fence deadlocks.
- DMA-BUF lifecycle errors.
- Workqueue starvation.
- Runtime PM deadlocks.
- Kernel oops.
- Userspace requesting reboot.

Establish the actual causal relationship.

Implement the responsible fix.

Do not disable watchdogs.

Do not suppress kernel panics.

Do not use unlimited timeouts to conceal hangs.

The final production graphics pipeline must run without unexpected compositor termination, watchdog panics or spontaneous reboots.

---

# 10. KERNEL CHANGES AND TWRP AGREEMENT

Kernel #5 already boots and provides the required diagnostic infrastructure.

Do not reflash unnecessarily.

If further kernel changes are genuinely required, they remain authorized within the existing PERF18D mission scope.

Retain Linux 4.14.x.

Preserve the Samsung display driver, modem, audio, storage, touchscreen and USB functionality.

Before flashing any further BOOT candidate:

- Verify device identity.
- Verify current known-good BOOT backup.
- Verify host-side recovery copy.
- Verify candidate image size and checksum.
- Verify exact target partition.
- Verify matching modules.
- Verify TWRP/ADB availability.
- Preserve DTB and DTBO unless separately authorized.

Mandatory TWRP agreement:

- Planned recovery entry is intentional.
- Normal boot into Nuxel passes the initial candidate boot gate.
- Unexpected return to TWRP after requesting normal boot means the candidate FAILED.
- The owner may have manually returned the phone to recovery because the candidate failed.

On failure:

Collect evidence, restore the verified known-good compatible generation, reboot normally, diagnose, patch, rebuild and retry.

Do not repeatedly flash an unchanged failed image.

Do not modify RADIO, EFS, bootloader, recovery or partition layout.

---

# 11. DELIVER THE ACTUAL PERFORMANCE IMPROVEMENT

The historical production CPU bridge targets approximately 20 FPS.

The intended new production presentation target is adaptive 40–60 FPS where physically supported.

Implement and optimize:

- Hardware presentation.
- Smooth frame delivery.
- Low presentation latency.
- Responsive touch handling.
- Smooth scrolling.
- Smooth animations.
- Responsive application switching.
- Minimal static-screen rendering.
- Screen-off rendering suspension.

Target a substantial improvement in perceived GUI smoothness, with the owner's desired 60–100% improvement as the engineering ambition.

Do not inflate FPS by presenting duplicate frames.

Measure actual presentation completion.

Distinguish application rendering rate, compositor rendering rate, submission rate and physically displayed frames.

Do not sacrifice battery efficiency, security or stability to reach an arbitrary FPS target.

Measure equivalent before/after workloads.

Required measurements:

- Actual presentation FPS.
- Median frame interval.
- P95/P99 frame intervals.
- Dropped frames.
- Touch-to-visible-response latency where measurable.
- Home navigation.
- App drawer responsiveness.
- Scrolling.
- Application launch and switching.
- Presenter CPU.
- Phoc CPU.
- Overall screen-on idle CPU.
- Screen-off idle CPU.
- Active graphics CPU.
- GPU utilization.
- Memory usage.
- GPU allocation stability.
- Background wakeups.
- Thermals.
- Battery drain where reliably measurable.

Do not fabricate measurements.

---

# 12. MANDATORY SUSTAINED PRODUCTION STABILITY

Do not repeat the mistake of treating a short demonstration as production completion.

Pass all these gates with the real GPU renderer, actual Home PWA and zero CPU-copy presentation active:

- Repeated buffer allocation/import/release cycles.
- At least 60 seconds continuous rendering.
- At least 10 minutes continuous rendering.
- At least 30 minutes mixed GUI interaction.
- At least 60 minutes realistic graphics and media workloads.
- Multiple normal applications running.
- WebKit active throughout representative tests.
- Repeated lock/unlock.
- Repeated screen blank/wake.
- Suspend/resume where supported.
- Compositor and presentation restart recovery.

Monitor EGL errors, GPU allocations, file descriptors, DMA-BUF lifetimes, memory consumption, kernel faults, frame pacing and unexpected reboots.

Resource usage must remain bounded.

If any mandatory gate fails:

Diagnose → patch → build → deploy → repeat.

Do not fall back permanently to the CPU bridge and declare the objective complete.

The CPU bridge remains available exclusively for safe recovery.

---

# 13. PRESERVE EVERYTHING THAT ALREADY WORKS

Maintain:

- Native LTE.
- Native mobile data.
- SIM detection.
- CP initialization.
- SIPC5/RFS.
- IMS.
- VoLTE.
- SMS.
- Wi-Fi.
- Bluetooth.
- SSH.
- USB.
- Charging.
- Touchscreen.
- Brightness.
- Existing supported hardware functionality.
- All systemd services.

Preserve the currently working audio implementation:

- ABOX.
- Calliope.
- Internal speaker.
- Internal microphone.
- USB-C headset audio and microphone.
- 3.5 mm audio.
- Two-way call speech.

Preserve the full existing secure lockscreen:

- Pattern lock.
- PIN fallback.
- Incorrect credential rejection.
- Correct credential acceptance.
- Notification privacy.
- Secure input routing.
- Reboot into locked state.
- Screen blanking and wake.

No stale unlocked application buffer may be displayed while the phone is logically locked.

Fail closed when secure presentation cannot be guaranteed.

Do not log credentials.

Do not weaken security to improve performance.

Request indispensable physical owner confirmations while continuing other independent implementation work.

---

# 14. PERMANENT LIVE PRODUCTION INTEGRATION

Once the full graphics stack passes stability and security gates, integrate it into:

- Canonical kernel build configuration.
- Relevant kernel patches.
- Canonical Mesa build.
- wlroots/Phoc build.
- Native graphics packaging.
- Graphics profiles.
- Session startup.
- Systemd.
- Live deployment scripts.
- Root filesystem build.
- Release image packaging.
- Performance Center diagnostics.
- Regression tests.

Resolve stale and duplicate graphics configuration sources.

The production phone must automatically start the new hardware graphics backend.

The old `nuxel-wl-fb` CPU bridge must not be running during successful normal operation.

Exactly one display presentation owner is permitted.

No opt-in-only implementation.

No manually started experimental process.

No temporary `/tmp` binaries.

No hidden software-rendering fallback.

No dependence on undocumented environment exports.

Build everything required.

Deploy everything required.

Perform the actual live production transition.

Verify it.

---

# 15. REBOOT AND PERSISTENCE

After final integration, perform at least three successful normal reboots.

For every reboot verify:

- New boot ID.
- Expected kernel identity.
- Correct installed graphics generation.
- Actual Mali hardware renderer.
- Automatically active DMA-BUF production presentation.
- CPU bridge inactive.
- No unexpected fallback.
- Correct display output.
- Secure lockscreen.
- Touchscreen.
- Working Home PWA.
- LTE.
- IMS.
- Audio.
- No unexpected failed systemd units.
- No critical GPU/display errors.

Preserve the approximately 28-second ButterSmooth boot baseline.

Investigate meaningful repeatable regressions.

Do not conceal initialization delays by moving unnecessary work outside systemd timing.

The implementation must survive normal reboots without manual intervention.

---

# 16. GIT DELIVERY

Continue on:

`cs/perf18d-zerocopy-break-the-wall`

Push focused, sanitized engineering checkpoints when useful.

Preserve all prior implementation work.

Do not commit private recovery images, credentials, personal application data or sensitive logs.

At final delivery:

- Review the complete diff.
- Run relevant tests.
- Verify reproducible builds.
- Verify canonical deployment parity.
- Update the existing PERF18D documentation.
- Include measured performance results.
- Include sustained stability results.
- Include exact kernel and userspace identities.
- Include zero-copy evidence.
- Include reboot persistence evidence.
- Include owner acceptance results.
- Commit and push.
- Create or update an actual pull request.
- Verify the PR URL and number.

Do not merge or trigger a release without separate owner authorization.

Documentation must describe completed engineering, not replace it.

---

# 17. FINAL STREMIO DEMONSTRATION

Once the new production graphics backend is fully working and reboot persistence is verified:

Open Stremio.

Use the owner's existing authorized session.

Select the existing Continue Watching entry for Parks and Recreation.

Resume the episode from its saved playback position.

Verify sustained video presentation with:

- Actual Mali hardware rendering.
- Active production DMA-BUF presentation.
- No CPU framebuffer fallback.
- No EGL_BAD_ALLOC.
- No compositor termination.
- No watchdog panic.
- No unexpected reboot.
- Correct audio and video output.

Request owner confirmation where necessary.

Do not change account settings or install additional streaming providers.

Leave the episode playing.

Do not reboot, restart the compositor or interrupt playback after the final demonstration.

---

# 18. SINGLE SUCCESS DEFINITION

The sole successful outcome is:

A persistent, stable, production-default Nuxel graphics pipeline using real Mali hardware rendering and native DMA-BUF hardware presentation, with the old CPU-mediated full-frame copying and scaling eliminated, normal applications working, substantially improved graphics responsiveness, no critical regressions and successful reboot persistence.

FULL_SUCCESS requires all mandatory acceptance gates to pass.

The following do NOT constitute success:

- Repairing Podman alone.
- Creating another Linux VM alone.
- Writing the wlroots patch alone.
- Successfully compiling wlroots alone.
- Installing Mesa alone.
- Restoring GLES2 alone.
- A successful standalone EGL import.
- A successful kernel flash.
- A working VGEM node.
- A temporary zero-copy demo.
- A short FPS test.
- An opt-in presentation backend.
- An active CPU fallback.
- Another report proposing future engineering work.

The agent is authorized to fix all necessary in-scope build and graphics infrastructure.

Do not stop simply because a task turns out to involve a different component.

Use an alternative viable implementation or build route when the current one fails.

Do not repeat equivalent failed experiments indefinitely.

Only a genuinely indispensable external prerequisite, inability to safely recover the phone, required owner-only interaction, or evidence-backed exhaustion of viable engineering routes may prevent further execution.

Never fabricate success.

If a genuine blocker remains, preserve the known-good phone and report exactly what remains unresolved.

Otherwise continue executing.

---

# 19. IMMEDIATE EXECUTION ORDER

START NOW.

1. Restore ARM64 build capability.
2. Switch away from libkrun if necessary.
3. Patch wlroots GPU device selection.
4. Build the corrected graphics stack.
5. Deploy it live.
6. Prove real Mali GLES2 rendering.
7. Reproduce the original sustained DMA-BUF failure.
8. Fix the exact allocation/import problem.
9. Fix the watchdog/reboot problem.
10. Finish direct hardware presentation.
11. Eliminate the active CPU framebuffer bridge.
12. Optimize frame delivery.
13. Pass sustained stability tests.
14. Preserve every existing working feature.
15. Complete canonical production deployment.
16. Measure the actual speedup.
17. Reboot and prove persistence.
18. Finish Git delivery.
19. Resume Parks and Recreation.

NO MORE UNNECESSARY CHECKPOINT-ONLY MISSIONS.

NO MORE BUILD-ENVIRONMENT EXCUSES WHEN VIABLE ALTERNATIVES EXIST.

NO OPT-IN-ONLY FINAL RESULT.

ONE OBJECTIVE.

WORKING PRODUCTION ZERO-COPY GRAPHICS.

PERF18D — ZEROCOPY BIZZNIZZ.

THE PENGUIN SHALL FLY.

