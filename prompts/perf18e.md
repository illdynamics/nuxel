# PERF18D — ZEROCOPY BIZZNIZZ: FINAL ASSAULT

## CONTINUE THE EXISTING MISSION — ACTION ONLY

Your sole objective is to finish the complete native hardware-accelerated, zero CPU-copy graphics presentation pipeline on the physical Nuxel phone.

You are continuing an existing engineering mission.

You are NOT starting a new investigation.

You are NOT being asked to prepare another task plan.

You are NOT being asked to produce another checkpoint report and terminate.

You already spent substantial resources investigating the root cause. The next implementation step is known.

EXECUTE IT.

The final deliverable is a working, permanent, production-default, hardware-accelerated Nuxel graphics stack that the owner can actually use and experience.

The owner wants substantially improved scrolling, animations, touch responsiveness and everyday GUI performance, targeting the previously discussed 60–100% perceived smoothness improvement where technically achievable.

Do not confuse that ambition with a measured result.

---

# 1. RESUME EXACTLY WHERE YOU STOPPED

Repository:

https://github.com/illdynamics/nuxel

Local repository:

`/Users/wicked/x/nuxel`

Existing feature branch:

`cs/perf18d-zerocopy-break-the-wall`

Do not create another branch.

Do not reset, discard or overwrite the four existing local commits.

Do not restart from main.

Inspect the existing committed work, recover the current task plan and continue from the exact outstanding implementation task.

Previous work includes:

- PERF18B DMA-BUF hardware presentation proof.
- PERF18C production presenter implementation.
- PERF18D root-cause investigation.
- Two native diagnostic import/render stress probes.
- ROOT-CAUSE-EGL-BAD-ALLOC.md.
- Captured last_kmsg and ramoops evidence.
- CONFIG_DRM_VGEM=y kernel fragment modification.
- Verified recovery infrastructure.
- Pending kernel build and flash.

Existing native kernel candidate tree:

`/root/usbc-kernel-candidate/`

Live phone:

`root@10.11.12.99`

SSH key:

`~/.ssh/wicked_wqn_id_rsa`

Use the established verified SSH host key.

Target:

- Samsung Galaxy S10+
- beyond2lte
- SM-G975F
- Exynos 9820
- Mali-G76
- Existing Linux 4.14.253 kernel family
- Samsung vendor kbase GPU interface
- Native Samsung DECON/DPU20/DPP display infrastructure

The phone currently runs the known-good CPU presentation bridge.

That is a temporary recovery state, not the desired final outcome.

---

# 2. DO NOT REPEAT DISPROVEN CONCLUSIONS

The previous investigation established:

- The GPU does NOT have a demonstrated hard 42 MB memory capacity.
- The 64 MB kbase pool limit is reportedly a free-page cache limit, not a total allocation ceiling.
- WebKit GPU allocations have reached approximately 180 MB.
- The live kernel already has CONFIG_DRM=y.
- The missing component is a suitable DRM device driver and device node.
- Standalone EGL import/render stress tests succeed.
- The failure requires the real compositor workload or its particular allocation/import behavior.
- Multiple kbase failure paths collapse into ENOMEM and eventually EGL_BAD_ALLOC.
- Unexpected reboot and watchdog panic evidence exists.
- The Samsung DECON DMA-BUF import and hardware scaling mechanism has already been demonstrated successfully.

Do not spend another extensive investigation proving these same findings again.

Read the existing evidence and act on it.

Do not assume that the observed watchdog panic, systemd reboot and EGL allocation failure necessarily share one root cause until their causal relationship is established.

---

# 3. IMMEDIATE ACTION — BUILD THE VGEM KERNEL CANDIDATE

Your next implementation task is the pending kernel build.

Connect to the live phone.

Verify the existing native kernel tree:

`/root/usbc-kernel-candidate/`

Confirm that its source, configuration, patches and toolchain correspond to the current working Nuxel kernel.

Because this tree originated from earlier USB-C work, specifically ensure that building from it will not accidentally revert subsequent kernel fixes.

Compare the candidate configuration against the actual installed kernel configuration.

Verify:

- CONFIG_DRM=y remains enabled.
- CONFIG_DRM_VGEM=y is incorporated correctly.
- Samsung EXYNOS_DPU20 remains enabled and retains display ownership.
- No conflicting Exynos DRM display driver is accidentally enabled.
- Existing kbase support remains intact.
- Existing modem, audio, USB, charging, Wi-Fi, Bluetooth and storage configuration remains intact.
- Existing ButterSmooth behavior remains intact.

Inspect the exact vendor VGEM driver implementation to establish whether it advertises DRM render-node support.

Do not assume upstream VGEM behavior is identical to this vendor kernel.

If the actual kernel supports a compatible loadable VGEM module without rebuilding BOOT, you may test that smaller change first, provided module compatibility is verified.

Otherwise, proceed immediately with the prepared built-in VGEM kernel candidate.

Build the kernel natively on the phone using the established reproducible build infrastructure.

Bound build parallelism according to available memory and thermal conditions.

Do not disable thermal protection.

Complete the actual build.

Produce the compatible BOOT image.

Do not terminate with another statement that the kernel is ready to build.

BUILD IT.

---

# 4. VERIFIED BACKUP AND TWRP AGREEMENT

All necessary in-scope kernel builds, BOOT flashes, recovery operations and normal reboots are authorized by the owner.

Before flashing, verify the existing recovery infrastructure and current installed BOOT image.

Ensure that:

- The original known-good BOOT backup is complete.
- Its size and SHA-256 are verified.
- The backup corresponds to the current working phone.
- A verified host-side recovery copy exists.
- Matching kernel modules and userspace rollback generations are available.
- Recovery is possible independently of the experimental graphics stack.
- The actual target BOOT partition is independently verified.
- ADB connectivity and TWRP recovery are available.

Do not blindly trust historical block-device numbers.

Preserve DTB and DTBO unchanged unless a separately authorized change becomes indispensable.

Never modify RADIO, EFS, bootloader, recovery or partition layout.

When ready, enter TWRP and flash the verified candidate BOOT image.

Verify the flashed image through readback.

Request a NORMAL Nuxel boot.

Mandatory TWRP agreement:

- Planned entry into TWRP for flashing is intentional.
- Booting normally into Nuxel means the candidate passed its initial boot gate.
- Unexpectedly returning to TWRP after requesting normal boot means the candidate FAILED.
- The owner may have manually returned the phone to TWRP because the candidate bootlooped, froze or displayed a black screen.

If the phone returns to TWRP unexpectedly:

1. Record failure.
2. Collect retained kernel evidence.
3. Restore the last known-good compatible BOOT and userspace generation.
4. Verify restoration.
5. Reboot normally.
6. Confirm recovery.
7. Correct the actual problem.
8. Build and test a materially different candidate.

Do not repeatedly flash the same failed candidate.

If connectivity is lost, use bounded timeouts and request the specific physical recovery action needed.

No blind destructive operations.

---

# 5. VERIFY VGEM AND REAL DEVICE DISCOVERY

After the modified kernel successfully boots, immediately verify:

- New boot ID.
- Expected kernel identity.
- Effective kernel configuration.
- VGEM driver initialization.
- Actual DRM device nodes.
- Device driver identity.
- GEM buffer functionality.
- PRIME import/export capabilities.
- Render-node availability where supported.
- Existing Mali GPU device.
- Existing DECON display ownership.
- Working physical display.
- Working SSH.
- Zero unexpected failed systemd units.

Test the actual WebKit drmMainDevice() discovery path.

Determine whether the new DRM device genuinely resolves the previous discovery failure.

Do not create fake device nodes or spoof successful hardware detection.

VGEM provides memory-sharing functionality; it is not itself a Mali hardware rendering driver.

Verify that Mesa and WebKit still use actual Mali-G76 hardware rendering through the intended GPU driver.

Check that no software renderer such as llvmpipe has silently become active.

Test allocation, import, rendering and presentation together.

If VGEM resolves device discovery and provides a useful allocation path, integrate it.

If VGEM does not resolve EGL_BAD_ALLOC, continue immediately with the driver and allocator fixes below.

A successful VGEM kernel boot is not mission completion.

---

# 6. FIX THE EXACT EGL_BAD_ALLOC FAILURE

Use the existing diagnostic probes and root-cause findings.

The standalone EGL tests pass, so expand them to reproduce the actual production compositor conditions.

Do not simply repeat identical standalone probes.

Match the real compositor's:

- EGL context.
- DMA-BUF allocation method.
- Import flags.
- Buffer format and stride.
- Modifier.
- Buffer dimensions.
- EGLImage creation behavior.
- GPU rendering usage.
- Buffer reuse.
- Fence handling.
- Concurrent WebKit GPU workload.
- Resource lifetime.

Instrument the relevant kbase import paths in:

`mali_kbase_mem_linux.c`

Distinguish the individual failure causes currently collapsing into ENOMEM.

Establish whether the failure originates from:

- SAME_VA allocation.
- GPU virtual-address exhaustion.
- Cookie or mapping exhaustion.
- DMA-BUF attachment failure.
- Scatter/gather mapping failure.
- Incorrect import flags.
- Retained GPU mappings.
- Repeated EGLImage allocation.
- Incorrect reference counting.
- Actual memory allocation failure.
- GPU/display synchronization.
- Another exact source-level failure.

Implement diagnostic instrumentation that identifies the real failing branch.

Build and deploy it.

Reproduce the problem using a bounded test with recovery ready.

Once the failing branch is identified, implement the actual fix.

Do not merely improve the error message.

Do not blindly increase memory limits.

Do not disable allocation safeguards.

Do not remove the Home PWA to free memory.

Do not disable WebKit GPU rendering.

The normal production application workload must remain supported.

---

# 7. FIX THE WATCHDOG PANIC AND UNEXPECTED REBOOT

This is a newly discovered critical blocker.

Analyze the previously captured:

- last_kmsg.
- ramoops.
- pstore.
- systemd journal.
- Watchdog panic stack traces.
- GPU/display kernel logs.

Establish the exact sequence leading to the unexpected reboot.

Distinguish:

- Userspace requesting an orderly reboot.
- Kernel oops triggering panic.
- GPU job timeout.
- Fence deadlock.
- Display-controller hang.
- Workqueue starvation.
- Runtime PM deadlock.
- Watchdog expiry.
- Another actual root cause.

Identify the first failing subsystem rather than assuming the watchdog itself is defective.

Instrument and correct the responsible code.

Investigate interactions between:

- GPU rendering jobs.
- DECON presentation.
- DMA-BUF mapping.
- Acquire/release fences.
- Buffer destruction.
- Display ownership.
- Kernel workqueues.
- Runtime power management.

Do not disable the watchdog.

Do not suppress kernel panics as a substitute for fixing the underlying defect.

Do not extend timeouts indefinitely to hide deadlocks.

The final graphics pipeline must run without unexpected reboots, GPU hangs, watchdog panics or compositor termination.

---

# 8. FIX THE ALLOCATION ARCHITECTURE PERMANENTLY

Prioritize persistent, correctly synchronized presentation buffers.

Investigate and implement the most suitable compatible allocation mechanism:

1. Existing udmabuf with corrected import behavior.
2. ION-backed DMA-BUF allocation.
3. GPU-native exportable allocations.
4. VGEM/GEM/PRIME-backed allocation where compatible.
5. Compatible GBM allocation.
6. A narrowly scoped native allocator implementation where required.

Test each relevant route using actual GPU rendering and DECON consumption.

Determine whether the buffer can be used as a genuine GPU render target and display input.

Allocate buffers once where supported.

Import each persistent buffer once where supported.

Reuse compatible EGLImages, textures and framebuffer objects rather than recreating them unnecessarily.

Use the smallest practical bounded swapchain.

Implement correct buffer ownership and release.

Ensure that repeated rendering and presentation does not steadily accumulate GPU mappings, allocations, file descriptors or pinned pages.

Fix Mesa's kbase integration if the defect is in userspace.

Fix the kernel kbase driver if the defect is in the kernel.

Both are explicitly authorized.

---

# 9. IMPLEMENT DIRECT NATIVE DECON COMPOSITOR OUTPUT

Do not endlessly optimize the same fragile external screencopy loop.

The preferred final architecture is:

Native applications
→ Phoc/wlroots hardware GPU composition
→ Persistent display-compatible DMA-BUF output buffers
→ Native DECON/DPP presentation
→ Physical AMOLED panel.

Implement a native DECON output backend or equivalent direct compositor-output integration.

Use the exact installed versions of Phoc and wlroots.

Integrate with the genuine version-specific:

- Renderer.
- Allocator.
- Swapchain.
- Output commit mechanism.
- Buffer lifecycle.
- Output damage.
- Frame scheduling.
- Presentation feedback.
- Output enable/disable.
- Suspend/resume.

Render directly into display-compatible output buffers where possible.

Remove the external screencopy intermediary from the production path if it is responsible for repeated allocation, synchronization or compositor failures.

The preferred implementation avoids both:

- CPU framebuffer copying.
- An unnecessary additional GPU-to-GPU screencopy blit.

Ordinary GPU composition remains acceptable and necessary for many desktop scenes.

If direct compositor-output presentation cannot be achieved safely but a stable hardware DMA-BUF path with one additional GPU blit meets all production requirements, that path remains technically acceptable.

However, no CPU-mediated full-frame presentation copy or scaling is acceptable as the successful outcome.

---

# 10. ESCALATE THE DRIVER IMPLEMENTATION IF REQUIRED

The following work is authorized whenever justified by the actual root cause:

- Mesa/Panfrost patches.
- kbase kernel driver patches.
- Native DMA-BUF allocator improvements.
- DRM/GEM/PRIME infrastructure changes.
- Compatible graphics-driver backports.
- wlroots native output backend implementation.
- Phoc integration.
- WebKit graphics memory lifecycle fixes.

If the existing vendor kbase approach cannot provide stable hardware rendering and presentation after its actual defects are addressed, implement the required compatible GPU driver infrastructure.

A targeted Panfrost DRM backport is permitted if genuinely necessary.

Retain the existing Linux 4.14.x kernel family.

Do not migrate the entire phone to Linux 6.x.

Preserve Samsung DECON/DPU20 display ownership.

Do not allow incompatible GPU drivers to claim the Mali hardware simultaneously.

Do not enable competing display drivers merely to obtain a DRM node.

If a route fails, proceed to the next justified implementation route.

Do not terminate merely because a different subsystem now requires modifications.

---

# 11. MAKE THE PRODUCTION GUI ACTUALLY FAST

Once the allocation and synchronization blockers are fixed, optimize the complete presentation path.

Target:

- Stable adaptive presentation.
- 40–60 FPS under interactive workloads where supported.
- Correct frame pacing.
- Immediate response to touch.
- Smooth scrolling.
- Smooth animations.
- Responsive app switching.
- Minimal idle rendering.
- Reduced CPU framebuffer overhead.
- Efficient GPU/display power management.

Implement:

- Damage-aware frame scheduling.
- Persistent render targets.
- Correct synchronization.
- Bounded frame queues.
- Hardware scaling.
- Event-driven presentation.
- Screen-off rendering suspension.

Do not inflate FPS by presenting duplicate frames.

Do not confuse submission rate with actual completed display presentation.

Do not permanently maximize GPU clocks.

Do not degrade battery life unnecessarily.

Do not reduce resolution or disable normal animations just to obtain a favorable benchmark.

The owner should experience the improvement during normal use.

---

# 12. MANDATORY LONG-DURATION STABILITY

Previous short demonstrations were insufficient.

The production implementation must pass:

1. Repeated allocation/import/release tests.
2. Continuous presentation for 60 seconds.
3. Continuous presentation for 10 minutes.
4. Normal GUI navigation for 30 minutes.
5. Mixed GUI and video workload for at least 60 minutes.
6. Normal Home/WebKit workload throughout.
7. Multiple running applications.
8. Repeated app opening and closing.
9. Repeated screen blank/wake.
10. Repeated lock/unlock.
11. Suspend/resume where supported.

Monitor:

- EGL allocation failures.
- GPU mapping failures.
- SYSMMU faults.
- GPU memory growth.
- DMA-BUF lifetime.
- File descriptor growth.
- Kernel warnings.
- Compositor restarts.
- Watchdog events.
- Unexpected reboots.
- Frame pacing.
- Thermal behavior.

If any mandatory gate fails:

Diagnose → patch → build → deploy → repeat.

Do not advance a broken implementation into production.

Do not call a short stress test full success.

---

# 13. PRESERVE THE COMPLETE WORKING PHONE

Protect all existing functionality:

- LTE.
- Native mobile data.
- SIM detection.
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
- Existing hardware support.
- All systemd services.

Preserve the currently glitch-free audio:

- ABOX.
- Calliope.
- Internal speaker.
- Internal microphone.
- USB-C headset audio.
- USB-C microphone.
- 3.5 mm headphone output.
- Two-way telephony speech.

Do not modify unrelated subsystems.

Preserve the secure lockscreen:

- Pattern lock.
- PIN fallback.
- Incorrect credential rejection.
- Correct credential acceptance.
- Notification privacy.
- Secure input routing.
- Reboot into locked state.
- Screen blanking and wake.
- Backend restart while locked.

No stale unlocked application frame may become visible while logically locked.

Fail closed if secure presentation cannot be established.

Request physical owner confirmation where necessary, without exposing credentials.

Continue independent engineering work while awaiting any required owner-only interaction.

---

# 14. PERMANENT PRODUCTION DEPLOYMENT

When the implementation passes the required gates, make it the permanent default.

Update:

- Kernel build configuration where required.
- Kernel patches and modules.
- Mesa packaging.
- wlroots/Phoc packaging.
- Native graphics build.
- Session startup.
- Systemd.
- Graphics profiles.
- Live deployment scripts.
- Root filesystem build.
- Release image packaging.
- Performance Center diagnostics.
- Regression tests.

Resolve existing stale and duplicate graphics session configurations.

Exactly one presentation backend may own the display.

The old nuxel-wl-fb CPU bridge must not run during successful normal operation.

Retain it only as a verified emergency fallback.

No opt-in-only implementation.

No temporary demonstration binary.

No manual startup requirement.

No undocumented runtime override.

Build and deploy all necessary components to the actual physical phone.

Perform the actual production transition.

Verify that the new backend is active and hardware presentation is working.

Do not stop at the build, dry run or package installation stage.

---

# 15. MEASURE THE IMPROVEMENT

Compare the existing CPU bridge against the final production graphics pipeline using identical workloads.

Historical baseline:

- Presentation target: 20 FPS.
- Boot time: approximately 27.841 seconds.
- Screen-off idle wl-fb CPU: approximately 2.2%.
- Screen-off idle Phoc CPU: approximately 3.7%.

Obtain fresh comparable measurements where necessary.

Measure:

- Actual completed presentation FPS.
- Median frame interval.
- P95/P99 frame interval.
- Dropped frames.
- Touch-to-visible-response latency.
- Scrolling.
- Home navigation.
- App drawer responsiveness.
- App launch latency.
- App switching.
- Presenter CPU.
- Phoc CPU.
- Overall screen-on idle CPU.
- Screen-off idle CPU.
- Active GUI CPU.
- GPU utilization.
- Memory usage.
- GPU allocation stability.
- Background wakeups.
- Thermals.
- Battery drain where reliable telemetry is available.
- Boot time.

Calculate actual percentages.

Target a substantial real improvement in everyday use.

Do not claim 60–100% overall performance improvement solely from increased FPS.

The performance improvement must be supported by measurements and owner acceptance.

---

# 16. NORMAL REBOOT PERSISTENCE

After complete production deployment, perform at least three successful normal reboots.

For each reboot verify:

- New boot ID.
- Expected running kernel.
- Expected installed graphics generation.
- Automatically active DMA-BUF presentation.
- Old CPU bridge inactive.
- No unexpected fallback.
- Secure lockscreen.
- Working display.
- Working touchscreen.
- Working applications.
- LTE.
- IMS.
- Audio.
- Zero critical GPU/display errors.
- Zero unexpected failed systemd units.

Preserve the approximately 28-second ButterSmooth boot baseline.

Investigate and fix meaningful repeatable regressions.

Do not move initialization delays outside systemd timing to conceal regressions.

The new graphics implementation must remain active after reboot without any manual command.

---

# 17. GIT CHECKPOINT AND FINAL DELIVERY

Retain the existing PERF18D branch.

Continue making focused implementation commits.

Push sanitized engineering checkpoints to the feature branch when useful to prevent progress loss from another session termination.

Never commit private backups, credentials, device images or sensitive logs.

Do not merge experimental code into main.

Once the complete implementation works:

- Review the full diff.
- Run relevant tests.
- Verify build and deployment reproducibility.
- Update the existing PERF18D documentation.
- Record actual measured results.
- Commit and push the completed branch.
- Create or update an actual pull request.
- Verify the PR number and URL.

Document the exact final installed kernel and graphics generation.

Documentation is evidence of completed engineering, not an alternative to engineering.

Do not spend extensive additional resources writing repeated interim summaries.

---

# 18. FINAL REAL-WORLD DEMONSTRATION

Once production zero-copy is active and reboot persistence is verified:

Open Stremio.

Use the owner's existing authorized session.

Open the existing Continue Watching entry for Parks and Recreation.

Resume the existing episode from its saved playback position.

Verify sustained video presentation with the new production graphics backend active.

Verify:

- No CPU presentation fallback.
- No EGL_BAD_ALLOC.
- No compositor termination.
- No watchdog panic.
- No unexpected reboot.
- Correct visual playback.
- Working audio.

Request owner confirmation of visible and audible playback if necessary.

Leave Parks and Recreation playing.

Do not subsequently restart the compositor, reboot, close Stremio or stop playback.

---

# 19. SINGLE COMPLETION CONTRACT

FULL_SUCCESS requires:

- Stable production-default hardware DMA-BUF presentation.
- Actual elimination of CPU full-frame presentation copying and scaling.
- EGL_BAD_ALLOC resolved.
- Unexpected watchdog/reboot failure resolved.
- Real normal WebKit workload supported.
- Correct synchronization.
- Stable buffer and memory lifecycle.
- Substantial measured graphics responsiveness improvement.
- Secure lockscreen.
- Existing working networking and audio preserved.
- Sustained stress tests passed.
- Complete canonical integration.
- Live deployment.
- Successful normal reboot persistence.
- Verified recovery capability.
- Git delivery and real pull request.
- Successful final Stremio demonstration.

The following do NOT constitute success:

- Another root-cause report.
- Another task plan.
- Another kernel fragment.
- Another prepared build command.
- A successful kernel flash alone.
- A new DRM render node alone.
- An isolated EGL stress test.
- A few successfully presented frames.
- A temporary opt-in presenter.
- A production CPU fallback.
- Another agent handoff.

Do not stop while a concrete, safe, authorized implementation action remains available.

Only an indispensable external prerequisite, inability to safely recover the phone, or an evidence-backed exhaustion of viable engineering routes can prevent further execution.

If genuinely blocked, never fabricate success. Preserve recoverability and identify the exact unresolved condition.

Otherwise continue the implementation loop until the entire production objective is complete.

---

# 20. START IMMEDIATELY

Your previous session already identified the next action.

The matching native kernel tree exists.

The VGEM configuration fragment is prepared.

The recovery infrastructure exists.

The previous work is committed.

STOP PLANNING.

VERIFY THE KERNEL BUILD INPUTS.

BUILD THE KERNEL.

FLASH IF REQUIRED.

VERIFY THE NEW DRM DEVICE.

FIX THE REAL EGL IMPORT FAILURE.

FIX THE WATCHDOG FAILURE.

IMPLEMENT THE PERMANENT HARDWARE PRESENTATION BACKEND.

BUILD AND DEPLOY THE COMPLETE GRAPHICS STACK.

TEST IT UNDER REAL LOAD.

MAKE NUXEL NOTICEABLY FASTER.

REBOOT.

PROVE PERSISTENCE.

FINISH THE PR.

RESUME PARKS AND RECREATION.

ONE MISSION.

ONE PRODUCTION GRAPHICS PIPELINE.

PERF18D — FINAL ASSAULT.

THE PENGUIN SHALL FLY.

