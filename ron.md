# PERF18W — OPERATION PENGUIN BOSSMAN
## RON SWANSON: THE FINAL POLISH

### MISSION STATUS: OWNER-CONFIRMED 1080P PLAYBACK SUCCESS

The owner has now physically tested the actual Stremio application on the Samsung Galaxy S10+ and confirms:

- Stremio launches successfully from its actual application icon.
- Stremio is functional and interactive.
- 1080p video playback is completely smooth.
- 4K video playback works but is slightly choppy.
- Startup and menu navigation cause visible screen flickering for several seconds.
- Once video playback begins, playback is smooth.
- Stremio is configured through Nuxel application settings to force landscape orientation.
- When Stremio exits, the device does not correctly restore its previous orientation state.

The previous major Stremio black-screen blocker is therefore resolved according to the owner's physical test.

DO NOT restart the entire graphics acceleration implementation.

DO NOT destabilize the working Stremio playback pipeline.

The remaining mission is to eliminate flickering, implement correct application-scoped orientation restoration, make everything persistent, complete final qualification, version-bump to v0.9.48-beta and merge PR #108 into main.

---

## 1. Repository and execution environment

- Repository: https://github.com/illdynamics/nuxel
- Local repository: `/Users/wicked/x/nuxel`
- Feature branch: `cs/perf18w-buttersmooth-final-qualification`
- Existing pull request: #108
- Target version: `v0.9.48-beta`
- Live device: Samsung Galaxy S10+ Exynos, beyond2lte
- SSH target: `nuxel-s10`
- GPU: ARM Mali-G76 MP12
- Kernel: existing Samsung 4.14-based kernel
- Existing graphics stack: Mesa/Panfrost/Kbase, GLES2 Phoc/wlroots, DMA-BUF and native DECON presentation.
- Existing build factory: `.buildstreets/`
- Existing device build toolkit and deployment scripts are available.

Resume from the actual current working tree and latest successful implementation.

Inspect the current HEAD, local changes, remote branch, checkpoints and deployed device state.

Do not reset to an older checkpoint merely because it was referenced in previous prompts.

The current working Stremio implementation is the baseline to preserve.

Coordinate exclusive device access with other agents and preserve unrelated concurrent development.

---

## 2. Preserve the working baseline immediately

Before making further changes:

- Save the current working repository state.
- Record the actual live-device graphics configuration.
- Record the working Stremio launch configuration.
- Record the actual loaded WebKitGTK, EGL, Mesa and JavaScriptCore libraries.
- Record the effective Flatpak runtime and overrides.
- Record the current orientation configuration.
- Record the relevant application lifecycle and compositor state.
- Preserve all working deployment artifacts.
- Establish a reliable rollback checkpoint.

Capture a representative working 1080p playback telemetry baseline.

Do not fabricate measurements that cannot be collected.

The current owner-confirmed smooth playback must remain functional throughout this mission.

---

## 3. ACTION-01 — Eliminate Stremio startup and navigation flickering

The owner reports that the screen flickers for several seconds when:

- Opening Stremio.
- Navigating to another menu.
- Transitioning between application views.

Once video playback starts, playback is smooth.

Investigate the exact cause of the flickering using live evidence.

Focus on the rendering and presentation lifecycle rather than unnecessarily rebuilding the entire graphics stack.

Investigate, where applicable:

- WebKit accelerated backing-store lifecycle.
- WebKit WebProcess surface recreation.
- EGL surface recreation.
- Swapchain and buffer-pool lifecycle.
- Wayland configure and acknowledge ordering.
- Surface resize events.
- Forced landscape orientation transitions.
- Duplicate or conflicting geometry updates.
- DMA-BUF allocation, import and release ordering.
- Acquire and release fences.
- Buffer reuse before presentation completion.
- DECON presentation synchronization.
- Damage tracking.
- Frame callbacks.
- Compositor surface activation.
- Premature presentation of cleared or incomplete buffers.
- Transient software-renderer fallback.
- Repeated GPU context initialization.
- WebKit navigation and accelerated compositing transitions.

These are investigation candidates, not assumed root causes.

Identify the first actual failure or incorrect state transition.

Implement the correct permanent fix in the responsible component.

Where supported by the actual architecture, preserve the last valid presented frame until the replacement frame is complete and ready for presentation.

Ensure buffer ownership, synchronization and release semantics remain correct.

Do not conceal flickering using arbitrary sleeps, artificial black overlays, unnecessary loading screens or forced software rendering.

Do not introduce excessive buffering that increases input latency.

Do not disable GPU acceleration, DMA-BUF, zero-copy presentation or security protections.

### Acceptance criteria

- No visible flickering when opening Stremio.
- No visible flickering when navigating between menus.
- No repeated black or white flashes.
- No transient corruption.
- No multi-second presentation instability.
- Smooth transitions between application views.
- Smooth transition into video playback.
- Smooth transition out of video playback.
- Existing smooth 1080p playback preserved.

Test repeatedly through the actual Stremio application icon and real interactive navigation.

Obtain physical owner confirmation where visual correctness cannot be verified remotely.

---

## 4. ACTION-02 — Implement application-scoped orientation restoration

Stremio is configured through Nuxel application settings to force landscape orientation.

That functionality must remain intact.

However, when Stremio exits, the previous device orientation state must be restored automatically.

Implement this as a generic Nuxel application lifecycle feature, not as a fragile Stremio-specific shell workaround.

### Required behavior

When an application with a forced orientation policy becomes active:

1. Capture the previous effective orientation.
2. Capture the previous orientation lock state.
3. Capture the previous automatic rotation policy.
4. Capture any existing application-scoped orientation override.
5. Apply the application's requested orientation.
6. Maintain that orientation while the application owns the foreground orientation policy.

When the application exits or loses foreground ownership:

1. Release its application-scoped orientation override.
2. Restore the appropriate previous orientation policy.
3. Restore the previous orientation lock state.
4. Restore the previous automatic rotation behavior.
5. Restore the previous effective orientation when appropriate.
6. Reconcile the current physical orientation if automatic rotation was previously enabled.
7. Avoid unnecessary duplicate display reconfiguration.

Do not unconditionally force portrait on application exit.

The owner explicitly requires restoration of the state that existed before opening Stremio.

### Required scenarios

| Previous state | Stremio state | Expected state after exit |
|---|---|---|
| Portrait locked | Forced landscape | Portrait locked |
| Landscape locked | Forced landscape | Landscape locked |
| Reverse portrait locked | Forced landscape | Reverse portrait locked, where supported |
| Automatic rotation enabled | Forced landscape | Automatic rotation restored |
| Another application's orientation override | Forced landscape | Correct previous application policy restored |
| Home portrait | Forced landscape | Home portrait |

### Lifecycle handling

Handle:

- Normal application close.
- Application termination.
- Application crash.
- Return to Home.
- Application switching.
- Background and foreground transitions.
- Lock and unlock.
- Session restart.
- Bridge restart.
- Compositor restart.
- Reboot.
- Multiple applications requesting different orientations.
- Repeated launch requests.
- Stale orientation ownership.

Use a centralized, lifecycle-aware orientation policy with explicit ownership and deterministic cleanup.

Do not overwrite global user orientation preferences when applying a temporary application override.

Do not allow a crashed application to leave the device permanently stuck in landscape.

Avoid restoring stale orientation state over a newer explicit user preference.

Ensure the implementation is idempotent and safe under repeated application transitions.

Use the existing Nuxel settings, application registry, bridge and compositor interfaces wherever appropriate.

Add targeted automated regression tests.

### Acceptance criteria

- Opening Stremio from portrait correctly enters landscape.
- Closing Stremio restores portrait.
- Opening Stremio from landscape and closing it preserves landscape.
- Automatic rotation settings are correctly restored.
- Application switching behaves correctly.
- Application crashes do not leave stale orientation overrides.
- Repeated launch/close cycles do not accumulate incorrect orientation state.
- Orientation transitions do not introduce flickering.

---

## 5. ACTION-03 — Preserve the complete graphics acceleration stack

All existing qualified graphics functionality must remain intact.

Preserve:

- Native Mali-G76 hardware acceleration.
- Mesa/Panfrost/Kbase integration.
- OpenGL ES hardware rendering.
- GLES2 Phoc/wlroots compositor.
- Wayland linux-dmabuf transport.
- Native DECON presentation.
- Applicable zero-copy presentation.
- Existing asynchronous synchronization improvements.
- Existing WebKitGTK compatibility fixes.
- Existing Stremio runtime compatibility.
- Existing application launch policies.

Verify the actual hardware renderer and buffer transport after implementing the flickering and orientation fixes.

Do not infer universal zero-copy solely from DMA-BUF availability.

Maintain the distinction between hardware rendering, DMA-BUF transport, GPU composition and direct scanout.

Do not introduce unnecessary copies as a workaround for flickering.

Preserve the complete all-app graphics qualification matrix covering native GTK3, GTK4, PWA, WebKitGTK and Flatpak applications.

---

## 6. ACTION-04 — Make all changes permanent

Every required fix must exist in the repository-managed production implementation.

The device must not depend on:

- Interactive SSH sessions.
- Temporary environment exports.
- Agent-owned processes.
- Temporary systemd units.
- Manually mounted directories.
- Temporary Flatpak overrides.
- Manually restarted services.
- Build-directory libraries.
- Uncommitted configuration.
- Temporary files.

Ensure the permanent configuration is included in the appropriate packages, deployment scripts, application policies, systemd services and boot-time initialization.

Verify that the working Stremio runtime and GPU configuration survive normal application and system lifecycle events.

If the current implementation requires a pinned GNOME runtime, preserve the working configuration while documenting its scope, security implications, rollback procedure and future upgrade path.

Keep WebKit sandboxing and Flatpak isolation enabled.

Build every changed production component using the existing build toolkit.

Use the existing Mac build factory for heavyweight components where appropriate.

Reuse working artifacts and avoid unnecessary full WebKitGTK rebuilds.

Deploy all final changes to the live Samsung Galaxy S10+.

Verify actual running executables, loaded libraries, configuration, package versions and repository/device checksums.

---

## 7. ACTION-05 — Final Ron Swanson acceptance test

The owner has already confirmed that 1080p playback works smoothly.

Preserve this as genuine owner-confirmed evidence, but repeat the relevant acceptance tests after the final changes.

Launch Stremio from its actual existing Home icon.

Verify:

- Immediate visible and interactive application startup.
- No startup flickering.
- Correct forced landscape orientation.
- Correct dark theme.
- No menu navigation flickering.
- Smooth transition into playback.
- Smooth 1080p playback.
- Correct audio/video synchronization.
- Pause and resume.
- Seeking.
- Fullscreen.
- Volume.
- Subtitles.
- Application switching.
- Smooth transition out of playback.
- Correct restoration of the previous orientation after exiting.

Complete the previously required full-episode and at least 30-minute playback qualification if it has not already been recorded.

Record available CPU, GPU, decoder, frame delivery, dropped-frame, thermal and memory telemetry.

Obtain physical owner confirmation of visual behavior.

### 4K playback scope

The owner reports that 4K playback already works but is slightly choppy.

Record this as a known current limitation.

Do not turn this final PERF18W mission into a hardware video decoding implementation mission.

Do not delay the PERF18W merge solely because software-decoded 4K is not perfectly smooth.

Native Samsung MFC hardware video decoding belongs to PERF19 — Operation Penguin Cinema.

Preserve the existing MFC firmware guard.

Do not falsely claim hardware decoding is active.

Smooth 1080p playback is the required video acceptance target for PERF18W.

---

## 8. ACTION-06 — Final lifecycle and persistence qualification

Complete any outstanding mandatory qualification gates from the existing PERF18W mission.

Reuse valid existing evidence instead of repeating already qualified work unnecessarily.

Repeat affected tests after the final flickering and orientation changes.

Required qualification includes:

- At least 20 successful Stremio launch/close cycles.
- Repeated interactive menu transitions.
- Repeated portrait-to-landscape transitions.
- Correct restoration of previous orientation state.
- Repeated application switching.
- Application crash and recovery.
- Home restart.
- Session restart.
- One-hour endurance qualification.
- At least 100 secure lock/unlock transitions.
- Three warm reboots.
- One owner-assisted cold boot.

After every reboot, verify:

- Hardware GPU acceleration.
- Correct compositor renderer.
- DMA-BUF transport.
- Applicable zero-copy presentation.
- Smooth Home and app drawer behavior.
- Correct Stremio runtime configuration.
- Successful launch through the actual application icon.
- Absence of startup and menu flickering.
- Correct orientation restoration after exit.

At least the final reboot must be followed by the owner independently opening Stremio from Home without manual preparation by the agent.

Verify that the fix survives agent disconnection.

No manual repair or SSH preparation is acceptable.

---

## 9. ACTION-07 — Regression and security verification

Run relevant targeted and broader regression tests.

Add regression tests covering:

- Stremio launch configuration.
- Application-scoped orientation ownership.
- Previous orientation restoration.
- Application crash cleanup.
- Repeated orientation transitions.
- Session lifecycle cleanup.
- Any corrected graphics synchronization or presentation behavior.

Verify previously reported unrelated test failures against the current main baseline.

Do not introduce new failures.

Preserve:

- Existing boot-time optimizations.
- Telephony and mobile networking.
- Audio functionality.
- Wi-Fi and Bluetooth.
- Secure lockscreen behavior.
- Application isolation.
- WebKit sandboxing.
- Thermal protections.
- GPU power management.
- Existing rollback mechanisms.

Do not permanently force maximum GPU frequencies.

Do not overclock or disable thermal safeguards.

---

## 10. ACTION-08 — Integrate latest main

Fetch the latest repository state.

Integrate current main into:

`cs/perf18w-buttersmooth-final-qualification`

Resolve conflicts carefully.

Preserve all unrelated concurrent work, especially mobile networking, telephony and boot optimization changes.

Rebuild and redeploy affected components after integration.

Repeat relevant qualification tests if integration changes production behavior.

Do not force-push over unrelated remote commits.

---

## 11. ACTION-09 — Version-bump the entire repository

After all required acceptance gates pass, version-bump the entire Nuxel repository to:

**v0.9.48-beta**

Update every authoritative version location in lockstep.

Include, where applicable:

- VERSION files.
- Package metadata.
- Runtime version metadata.
- Release manifests.
- Deployment manifests.
- Application version displays.
- Documentation.
- Changelog.
- Build metadata.
- Release validation configuration.

Verify that v0.9.48-beta has not already been consumed by a concurrent release.

Build and deploy the final version to the live Samsung Galaxy S10+.

Verify the actual installed version and deployed artifact checksums.

---

## 12. ACTION-10 — Update all documentation

Update all relevant repository documentation, including the existing PERF18W qualification documents.

Document:

- The original Stremio black-screen problem.
- The proven WebKitGTK runtime compatibility issue.
- The persistent application launch implementation.
- Owner-confirmed smooth 1080p playback.
- The actual root cause of startup and menu flickering.
- The permanent flickering fix.
- Application-scoped orientation architecture.
- Orientation ownership and restoration semantics.
- Application lifecycle behavior.
- Runtime compatibility and security considerations.
- Deployment and rollback procedures.
- GPU acceleration architecture.
- DMA-BUF and applicable zero-copy evidence.
- All-app graphics qualification.
- Ron Swanson acceptance results.
- Endurance and reboot persistence results.
- Regression test results.
- Final deployed version.
- Remaining software-decoded 4K limitations.
- Native hardware decoding as the future PERF19 mission.

Update the existing README, changelog, architecture documentation and relevant release documentation where appropriate.

Do not fabricate official benchmark results.

Do not mark unverified functionality as completed.

---

## 13. ACTION-11 — Git add, commit, push and merge

Once all required gates pass:

1. Review the complete repository diff.
2. Review untracked files.
3. Exclude temporary build artifacts and unrelated files.
4. Stage all intended production changes.
5. Stage all required documentation and qualification evidence.
6. Verify required Git LFS artifacts are present and hydrated.
7. Commit all final changes.
8. Push to `cs/perf18w-buttersmooth-final-qualification`.
9. Update the existing PR #108.
10. Remove draft status when qualified.
11. Resolve merge conflicts.
12. Complete required checks.
13. Verify mergeability.
14. Merge PR #108 fully into main.
15. Verify the resulting main merge commit.
16. Verify main contains v0.9.48-beta.
17. Verify the final remote repository state.

Do not create a replacement PR unnecessarily.

Do not stop after a local-only commit.

Do not stop after pushing the feature branch.

The required final repository outcome is a successfully merged PR #108 into main.

Do not create an additional release tag unless separately authorized.

---

## 14. Execution efficiency

The previous executions consumed enormous amounts of tokens.

This is now a targeted final-polish mission.

The owner has confirmed working 1080p playback.

Do not restart solved investigations.

Do not rebuild the entire graphics stack without evidence that it is necessary.

Do not repeatedly investigate the already-resolved black-screen problem.

Focus on:

1. Flickering.
2. Orientation restoration.
3. Persistence.
4. Final qualification.
5. Version bump.
6. Documentation.
7. Commit.
8. Push.
9. Merge.

Save durable checkpoints after meaningful implementation steps.

If the same approach fails three times, change strategy based on new evidence.

Do not spend millions of tokens repeating identical diagnostics.

Prioritize actual implementation and successful deployment.

---

## 15. Final completion report

Provide a concise final report containing:

- Proven flickering root cause.
- Permanent flickering fix.
- Orientation restoration implementation.
- Actual Stremio icon launch result.
- Menu navigation result.
- 1080p playback result.
- Orientation restoration test results.
- Application lifecycle results.
- All-app graphics qualification result.
- DMA-BUF and zero-copy qualification result.
- Endurance result.
- Reboot persistence result.
- Regression and security results.
- Final deployed version.
- Final feature branch commit.
- PR #108 merge status.
- Final main merge commit.
- Genuine remaining limitations.

Do not declare success without evidence.

---

## 16. Authorization and final mission definition

The owner authorizes all necessary repository modifications, builds, deployments, coordinated service restarts, reboots, tests, commits, pushes and qualified PR merge required to complete this mission.

Preserve user data, device safety, security protections and unrelated concurrent work.

Request owner interaction only when genuinely necessary for physical visual confirmation, secure unlock, playback access or cold boot.

The final user experience must be:

- Pick up the phone.
- Tap Stremio.
- Automatically enter landscape.
- Open without flickering.
- Navigate without flickering.
- Watch Ron Swanson in completely smooth 1080p.
- Close Stremio.
- Automatically restore the previous orientation state.
- Reboot the phone.
- Repeat successfully without any manual preparation.

That is the finish line.

**PERF18W COMPLETE.**

**PERSISTENT BUTTERSMOOTH.**

**NUXEL v0.9.48-beta.**

**PR #108 MERGED INTO MAIN.**

**NO HALF-ASSING. NO REGRESSIONS. NO TEMPORARY FIXES.**

**FINISH THE PENGUIN BOSSMAN. BAAAAAAAAM!**
