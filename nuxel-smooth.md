# NUXEL — BUTTERSMOOTH BIZZ NIZZ
## PERF-16: Final Boot, Audio, Runtime Performance and Release Optimization Mission

**Repository:** https://github.com/illdynamics/nuxel
**Feature branch:** `cs/buttersmooth-bizznizz`
**Starting main commit:** `0a00060b7043d42853026c583f712ec052b6c6ea`
**Prepared candidate commit:** `b5b19389ec62ac2197c676ccc688423b32eb4ffd`
**Previous release:** v0.9.26-beta
**Target release:** v0.9.27-beta
**Hardware:** Samsung Galaxy S10+ SM-G975F / beyond2lte / Exynos9820
**Execution mode:** Autonomous investigation, implementation, compilation, physical deployment, regression verification, release preparation and PR merge.

---

# 00 — PRIMARY DIRECTIVE AND OWNER AUTHORIZATION

Act as a senior embedded Linux engineer, Samsung Exynos kernel engineer, systemd specialist, native mobile OS developer, audio DSP engineer and performance optimization specialist.

Your mission is to make Nuxel as responsive, efficient, stable and butter-smooth as technically possible while preserving every currently working feature.

The primary objective is to permanently resolve the approximately 53.9-second ABOX keepawake boot bottleneck.

Secondary objectives are to identify and resolve additional evidenced boot bottlenecks, unnecessary runtime work, resource consumption, initialization races, packaging inconsistencies and responsiveness problems.

This is an implementation mission. Do not stop after analysis, recommendations, a patch proposal or a successful compilation.

The owner explicitly authorizes:

- Controlled ABOX power-policy experiments.
- Building and deploying corrected userspace components to the physical Nuxel handset.
- Controlled reboots and subsequent verification.
- Performance measurements.
- Surgical fixes for additional proven problems.
- Repository-wide Nuxel OS version lockstep to v0.9.27-beta.
- Updating documentation.
- Git commits and feature branch pushes.
- Creating or updating the feature branch PR.
- Merging the completed, accepted PR into main.
- Triggering the canonical GitHub release workflow through that merge.

This authorization explicitly supersedes earlier PERF-06/PERF-06B instructions prohibiting version bumps, PR merges and release triggers.

It does NOT waive physical acceptance requirements, recovery safeguards, repository protection or tool permissions.

Do not repeatedly request approval for ordinary authorized actions. Request owner interaction only when genuinely necessary for physical tests, protected operations or additional authorization outside the defined scope.

# 01 — CONNECTION AND REPOSITORY

The physical Nuxel device is reachable over SSH:

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99
```

Use the same private key for authorized SCP transfers.

Verify the SSH host identity, device tree identity, actual kernel version and running Nuxel version before making changes.

Do not rely exclusively on hostname or `/etc/os-release`, since Nuxel supports identity spoofing.

Never print, upload, commit or disclose private key contents, credentials, subscriber identifiers or private communications.

Keep device-specific credentials and connection configuration out of newly committed public documentation.

Start with:

```bash
git fetch origin
git switch cs/buttersmooth-bizznizz
git status
git log -5 --oneline
git diff origin/main...HEAD
```

If the local tracking branch does not exist, create it from `origin/cs/buttersmooth-bizznizz`.

Preserve unrelated local modifications. Never use destructive resets or force-pushes to resolve a dirty worktree.

If main has advanced, inspect and safely integrate applicable changes before final testing. Do not discard previous performance fixes.

# 02 — EXISTING ONLINE IMPLEMENTATION

A candidate implementation has already been committed to the feature branch.

Read:

- `docs/performance/16-buttersmooth-bizznizz/ONLINE_HANDOFF.md`
- `docs/performance/06-parallel-boot/FINAL_REPORT.md`
- `docs/performance/13-performance-diagnostic-tooling/FINAL_REPORT.md`
- `docs/performance/14-docs-regression-tests/DEVICE-ACCEPTANCE.md`
- Relevant PERF-01 through PERF-15 reports.
- PR #74, which is already merged.
- Recent GPU and v0.9.26-beta release changes.

The online candidate:

1. Removes the `18c550*.abox-core/power/control` glob from the keepawake loop.
2. Preserves `abox-rdma` and `abox-effect` pins.
3. Preserves audio-session ordering.
4. Preserves the removal of the redundant radio daemon ordering dependency.
5. Logs failed writes instead of silently suppressing them, while retaining legacy best-effort service exit behavior.
6. Adds the canonical keepawake script and unit to the Fedora rootfs builder.
7. Adds the canonical files to the live deployment payload and installation mapping.
8. Extends the PERF-06 regression test with a core-pin mutation guard and packaging assertions.

Treat these as a proposed implementation requiring independent validation, not a fully hardware-verified fix.

Do not blindly trust the candidate. Correct it where necessary.

# 03 — NON-NEGOTIABLE FUNCTIONAL GUARDRAILS

Preserve all currently working functionality:

- Native Shannon modem CP boot and communication.
- SIPC5 and RFS.
- SIM detection.
- LTE registration and internet.
- PDP, IMS, CLAT, DNS and routing.
- Bidirectional SMS.
- Incoming and outgoing telephone calls.
- Real two-way VoLTE speech.
- Earpiece, speaker and internal microphone.
- USB-C audio and microphone.
- 3.5 mm audio.
- Bluetooth and Bluetooth audio where supported.
- Wi-Fi, hotspot and tethering.
- USB networking and ZeroTier.
- Nuxel Amp.
- Existing camera, NFC, fingerprint and sensor capabilities, including their currently documented limitations.
- Native applications, PWAs and Flatpaks.
- Notifications, alarms and timers.
- Launcher, app drawer, Home and navigation.
- GPU acceleration and the existing verified graphics profile.
- Lockscreen, pattern authentication, PIN authentication and PIN fallback.
- Incorrect credential rejection.
- Suspend, resume, screen blanking and wake.
- Existing power and thermal safeguards.
- Nuxel's zero Android userspace dependency architecture.

Do not modify modem firmware, bootloader, DTB, DTBO, partition layouts or unrelated kernel drivers.

Prefer userspace corrections.

If a kernel-level correction becomes necessary, establish proof that userspace cannot safely resolve the issue, build the proposed patch offline and obtain any required additional authorization before flashing.

Do not weaken security to improve performance.

Do not hide broken or redundant components behind additional overlays, wrappers or visual tricks. Remove genuinely obsolete code and configurations from their canonical ownership paths.

# 04 — CAPTURE THE REAL BEFORE BASELINE

Before deploying the candidate, capture the currently installed known-good implementation.

Check whether the latest live handset already matches v0.9.26-beta and whether device-only modifications exist.

Record:

```bash
uname -a
cat /proc/sys/kernel/random/boot_id
cat /proc/uptime
systemd-analyze time
systemd-analyze blame
systemd-analyze critical-chain
systemd-analyze critical-chain multi-user.target
systemctl --failed
systemctl cat nuxel-abox-keepawake.service
systemctl cat nuxel-abox-firmware-reload.service
systemctl cat nuxel-audio-session.service
systemctl cat nuxel-fallback.service
```

Collect relevant monotonic boot journal timestamps and the effective dependency graph.

Capture installed script and unit hashes, ownership, permissions, symlink targets, drop-ins and effective configuration.

Use the existing diagnostic tools:

- `tools/diagnostics/nuxel-perf-sample.py`
- Existing systemd graph diagnostics.
- Nuxel Performance Center where useful.

Establish the baseline for:

- Kernel startup.
- Userspace startup.
- Total systemd boot duration.
- Physical power-on/reboot-to-interactive-lockscreen duration.
- First successful physical interaction.
- Home readiness.
- Multi-user target.
- Keepawake activation duration.
- Individual ABOX power-write duration.
- Calliope firmware readiness.
- Audio session and route readiness.
- First playable media.
- First usable telephone call.
- CP ONLINE.
- Network registration.
- LTE IP connectivity.
- IMS registration.
- Idle CPU.
- Memory usage.
- Process CPU utilization.
- Thermal state.
- Frame timing, missed frames and touch latency where measurable.

Record three comparable baseline boots where practical. At minimum obtain a fresh measured baseline before candidate deployment.

Do not compare a cold power-on with a warm reboot as though they are equivalent.

Control temperature, charger state, SIM, Wi-Fi, screen brightness, graphics profile and background workload.

Preserve raw evidence privately. Publish only sanitized results.

# 05 — PREPARE EXACT ROLLBACK

Before making changes:

- Verify recovery access independently of the SSH connection.
- Ensure no telephone call or critical operation is active.
- Preserve the current known-good files and effective enablement.
- Record SHA-256 checksums.
- Prepare an exact atomic restoration procedure.
- Preserve existing BOOT and recovery backups.
- Ensure the owner knows the maintenance operation is underway where physical participation is needed.

Use a protected root-only backup directory.

Maintain the established TWRP agreement:

**Any unexpected reboot into TWRP is a failed deployment.**

Recover the known-good Nuxel system before continuing.

Never continue stacking experimental changes onto an already failed deployment.

# 06 — ABOX ROOT CAUSE INVESTIGATION

The historical bottleneck is:

```text
18c550*.abox-core/power/control
```

The previously reported core nodes are:

```text
18c55000.abox-core
18c55080.abox-core
```

Reported runtime status: `unsupported`.

Reported keepawake delay: approximately 53.7–53.9 seconds.

Investigate the actual matching nodes, not just historical names.

Inspect the parent ABOX device:

```text
/sys/devices/platform/18c50000.abox
```

Establish the actual relationships between:

- ABOX parent.
- ABOX core.
- RDMA.
- Effect processing.
- Runtime PM.
- Calliope firmware.
- DSP initialization.
- ALSA streams.
- PipeWire/WirePlumber.
- Native telephony audio.

Read the matching Samsung 4.14 kernel source and existing Nuxel kernel patches.

In particular, inspect the relevant `power/control` sysfs implementation, runtime PM forbid/resume paths, ABOX runtime callbacks, completion waits and firmware loading behavior.

Determine why writing `on` reportedly blocks even when the core reports unsupported runtime PM.

Do not assume `unsupported` proves a device is safe to exclude.

Identify whether the block involves firmware initialization, a runtime PM dependency, a lock, a completion, a parent-device transition or a kernel timeout.

Use bounded diagnostic tracing only where supported and necessary.

Instrument individual writes with monotonic timestamps, recording start, completion and success.

Do not repeatedly execute a known blocking sysfs write merely to gather additional evidence.

A process stuck in uninterruptible D-state cannot necessarily be terminated by `timeout` or SIGKILL. Do not treat a timeout wrapper as proof that the hardware operation has stopped.

# 07 — IMPLEMENT THE SMALLEST SAFE ABOX CORRECTION

Evaluate the prepared candidate first.

Expected desired data-path selection:

```sh
for p in /sys/bus/platform/devices/18c5*.abox-rdma/power/control \
         /sys/bus/platform/devices/18d2e*.abox-effect/power/control; do
    # Preserve justified data-path power pinning.
done
```

Do not restore the ABOX core glob unless evidence demonstrates it is required.

Do not change all ABOX devices to `auto`.

Do not remove the ABOX driver or Calliope firmware.

Do not reintroduce radio daemon serialization behind the audio DSP.

Test these alternatives individually in risk order:

A. Remove only the redundant core-device pin.

B. Apply device-specific capability-aware pinning if necessary.

C. Avoid proven redundant writes without breaking required runtime PM transitions.

D. Correct firmware readiness ordering if the core pin is genuinely required.

E. Establish one authoritative owner for audio power management and eliminate duplicate operations.

F. Remove the complete keepawake service only if EVERY remaining operation is proven redundant.

G. Consider a surgical kernel correction only if no safe userspace solution exists.

Do not implement every candidate simultaneously.

Maintain exact rollback between candidates.

Verify that no required audio data-path block is left unpinned.

Investigate whether missing required nodes and write failures should result in explicit degraded readiness, rather than a falsely successful audio initialization status.

Do not introduce a new boot failure simply by treating an optional absent node as fatal.

# 08 — NO FAKE PERFORMANCE OPTIMIZATIONS

Never hide a blocking operation with:

- `&`
- `nohup`
- Detached subprocesses.
- Arbitrary background services.
- Misleading systemd service types.
- Fixed startup delays.
- Error suppression.
- Premature readiness markers.
- Unjustified timeouts.
- Removing dependencies that are genuinely needed.

A legitimate asynchronous lifecycle is acceptable only where independently verified dependencies remain correct and true hardware readiness is tracked.

Ensure the original delay is not transferred into first media playback, first telephone call or suspend/resume.

# 09 — ADDITIONAL ABOX FIRMWARE RELOAD OPTIMIZATION

Audit:

```text
services/nuxel-s10/bin/nuxel-abox-firmware-reload.sh
services/nuxel-s10/bin/nuxel-abox-firmware-reload-boot.sh
services/nuxel-s10/systemd/nuxel-abox-firmware-reload.service
services/nuxel-s10/systemd/nuxel-abox-firmware-reload.timer
```

The existing firmware reload implementation contains:

- An approximately 50-second potentially uninterruptible runtime-resume operation.
- Fixed sleeps.
- Multiple firmware reload attempts.
- Audio session stop/start cycles.
- Socket polling.
- Global process-name-based termination fallbacks.
- A deferred timer starting after approximately 20 seconds.

Determine which operations are necessary.

Investigate:

- Whether firmware is already available at the earliest required point.
- Whether firmware initialization can complete correctly in one PM cycle.
- Whether the timer delay is justified.
- Whether fixed waits can be replaced by real readiness conditions.
- Whether redundant audio-session startup and subsequent restart can be removed.
- Whether process ownership can safely be scoped to the intended service cgroup.
- Whether Flatpak Pulse relay restoration is reliable.
- Whether audio route retries are still necessary in their current form.

Do not create overlapping or concurrent ABOX PM cycles.

Do not tear down the compositor or GUI to restart audio.

Preserve the verified Calliope firmware version `MUB0` and ABOX Audio Mode `NORMAL`.

Measure firmware readiness independently of keepawake service completion.

If a firmware initialization change is risky, retain the known-good implementation and document the remaining delay.

# 10 — SECOND BOOT BOTTLENECK: FALLBACK UI

Investigate:

```text
services/nuxel-session/systemd/nuxel-fallback.service
tools/s10plus/a29/nuxel-launcher-ready-wait.sh
```

The current fallback unit uses:

```ini
ExecCondition=/usr/lib/nuxel/nuxel-launcher-ready-wait 60
```

The helper checks `/run/nuxel-launcher-ready` once per second.

A historical measurement showed approximately 38.108 seconds in this service.

Determine:

- Why the launcher-ready marker appears when it does.
- Whether the marker represents actual interactive GUI readiness.
- Whether the fallback condition unnecessarily delays normal systemd startup.
- Whether the fallback is still required on the normal production path.
- Whether stale or duplicated readiness markers exist.
- Whether the normal launcher and fallback have a reliable single-owner contract.

Investigate an event-driven readiness/failure mechanism using established systemd or existing application lifecycle facilities.

Do not merely replace one-second polling with a more aggressive polling loop.

Do not remove emergency fallback functionality.

Do not allow both framebuffer owners to control the panel simultaneously.

Do not publish fake Home or lockscreen readiness.

Validate normal successful startup, genuine launcher failure, stale marker handling and recovery.

Only retain a change if actual boot or reliability improvement is established.

# 11 — THIRD BOOT INVESTIGATION: NETWORKING DEPENDENCIES

Inspect whether `NetworkManager-wait-online.service` is still present, slow or failing.

Earlier reports documented a pre-existing failure; more recent reports showed zero failed units.

Reconcile current reality rather than assuming the historical failure persists.

Inspect all reverse dependencies on `network-online.target`.

Determine whether any service unnecessarily waits for full networking despite supporting dynamic connectivity.

Preserve services that genuinely require network readiness.

Do not globally mask NetworkManager-wait-online or remove network dependencies without establishing their necessity.

Protect modem, LTE, IMS, DNS, firewall, Wi-Fi, hotspot, SSH and ZeroTier behavior.

Measure network readiness separately from the systemd boot transaction.

Do not trade earlier GUI startup for delayed mobile connectivity.

# 12 — BUTTERSMOOTH RUNTIME PERFORMANCE SWEEP

Use actual profiling to identify the remaining bottlenecks after the previous PERF-01 through PERF-15 improvements.

Prioritize:

A. WebKit renderer and Nuxel PWA host CPU utilization.

B. Compositor and framebuffer bridge activity.

C. Touch, swipe, scrolling, Home, drawer and app-switching latency.

D. Existing GPU acceleration and graphics profile efficiency.

E. Damage-driven rendering and unnecessary frame updates.

F. Redundant JavaScript event listeners, DOM mutations and layout recalculations.

G. Polling loops active while an application is hidden or the screen is off.

H. D-Bus and bridge request duplication.

I. Repeated process spawning.

J. Avoidable logging storms.

K. Background daemon wakeups.

L. Audio buffer underruns, jitter and scheduling contention.

M. Memory leaks, orphaned processes and unused application caches.

N. Unnecessary startup work and duplicate application initialization.

O. Disk I/O, write amplification and excessive diagnostic logging.

P. CPU and I/O scheduling contention during boot.

Use the existing GPU-enabled v0.9.26-beta configuration as the starting point.

Do not revert GPU acceleration to an obsolete software-rendering path merely because it simplifies testing.

Do not force maximum CPU frequencies, disable thermal management, increase unsafe scheduling priority, disable swap blindly or reduce functional frame rate to fabricate a performance improvement.

Use targeted fixes only when profiling, source inspection or regression evidence identifies an actual issue.

Keep each independent optimization in a separately attributable commit or change group.

For every fix, record:

- Root cause.
- Previous behavior.
- Exact modification.
- Measured impact.
- Regression tests.
- Rollback.
- Whether retained or rejected.

Do not pursue open-ended rewrites or unrelated speculative hardware development.

# 13 — PERFORMANCE MEASUREMENT TARGETS

Historical PERF-13 baseline:

- Kernel startup: 4.652 seconds.
- Userspace startup: 69.656 seconds.
- Total startup: 74.308 seconds.
- ABOX keepawake: 53.949 seconds.
- Screen-on idle CPU approximately 11–14%.

These are historical values, not the current measured baseline.

Engineering targets:

| Metric | Target |
|---|---|
| Unnecessary ABOX core pin | Removed if proven safe |
| Keepawake service | Preferably under 1 second |
| Actual total boot | Aim for 35–50 seconds |
| Stretch boot target | Under 30 seconds if achievable |
| Lockscreen readiness | Measurably earlier where possible |
| First audio latency | No regression |
| First telephone call audio | No regression |
| Mobile networking | Preserve or improve readiness |
| Idle CPU | Reduce proven unnecessary activity |
| Touch-to-display latency | Improve where measured |
| Memory consumption | No regression; reduce proven waste |
| New functional regressions | Zero |
| Unexpected failed units | Zero |

These are targets, not permission to manipulate results.

Report absolute and percentage improvements using comparable actual measurements.

# 14 — OFFLINE VALIDATION AND BUILD

Run relevant tests before deploying.

At minimum:

```bash
sh -n services/nuxel-s10/bin/nuxel-abox-keepawake.sh
bash -n images/s10plus/build-phone-rootfs-inside-fedora.sh
node tests/perf06/test_abox_keepawake_order.js
node tests/perf06/test_boot_ownership.js
node tests/perf04/test_dependency_graph.js
node tests/perf07/test_redundant_services.js
node tests/perf08/test_touch_hotpath.js
python3 tests/perf13/test_perf_sample.py
python3 tests/perf15/test_performance_center.py
python3 tests/pwnage90000/test_release_assets.py
python3 -m py_compile scripts/nuxel-deploy-live.py tools/s10plus/a43/package-live.py
```

Run the current PERF-14 regression suite and applicable lockscreen, telephony, networking, graphics and audio tests.

Run the service-graph verifier and compare any pre-existing failures against the original baseline.

Do not suppress failures by deleting assertions.

Add behavioral mock-sysfs tests covering:

- Multiple RDMA devices.
- Multiple effect devices.
- Core nodes remaining untouched.
- Parent ABOX remaining untouched.
- Missing optional nodes.
- Existing control state.
- Repeated execution.
- Actual write errors.
- Mutation restoring the prohibited core glob.

Ensure fixture tests cannot access real sysfs.

Verify that relevant regression tests fail against the defective implementation and pass against the corrected implementation.

Validate the canonical rootfs installation, live payload mapping, service enablement and generated image contents.

Build all affected binaries and applications using the established toolchains.

Do not unnecessarily rebuild or flash the kernel for userspace changes.

# 15 — LIVE DEPLOYMENT

Build a hash-manifested deployment payload from the exact candidate source.

Use the canonical repository deployment infrastructure:

```text
tools/s10plus/a43/package-live.py
scripts/nuxel-deploy-live.py
```

Inspect their current argument contracts before invoking them.

Use the established SSH connection and private key.

Verify the payload before installation.

Apply the changes transactionally, with protected backups.

Confirm:

- Installed bytes match repository bytes.
- Permissions and ownership are correct.
- Canonical unit and script are installed.
- Existing keepawake enablement is correct.
- No stale drop-in restores the old radio ordering.
- No obsolete copy of the core-pin script remains authoritative.
- Fresh-image enablement matches the accepted handset configuration.
- Systemd configuration reload succeeds.

Do not blindly enable or restart every service.

Do not execute the old core-pin operation again through an unnecessary service restart.

Reboot at the appropriate stage to validate actual boot-time behavior.

# 16 — PHYSICAL AUDIO ACCEPTANCE

Test the following after each meaningful ABOX policy change:

- Calliope firmware reaches `MUB0`.
- ABOX Audio Mode is `NORMAL` when idle.
- All required RDMA and effect blocks are correctly pinned.
- Audio devices are present.
- No new ABOX kernel errors.
- No DSP reset storm.
- No repeated firmware reload loop.
- No frozen PCM hardware pointer.
- No PipeWire re-prepare storm.
- Media playback on speaker.
- Internal microphone capture.
- Earpiece audio.
- USB-C audio and microphone.
- 3.5 mm audio.
- Bluetooth audio where currently supported.
- Correct route switching and restoration.

Use Nuxel Amp and the established test files if available:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
Ill Dynamics - Explode [WIP 1.04].wav
```

Use Notes for owner confirmation:

- `yes` = heard correctly.
- `no` = failed.
- No response = NOT_TESTED.

Where still authorized and appropriate, use telephone test destination `1200`.

The established DTMF confirmation is:

- `*` = tested audio path confirmed.
- `#` = tested audio path failed.
- No response = NOT_TESTED.

Do not use the 1200 downlink test alone as proof of full-duplex speech.

Arrange an authorized test call with a cooperating person or verified two-way facility.

Confirm both directions of speech.

Test incoming calls while locked, outgoing calls after unlocking, repeated calls and restoration of media audio after termination.

Test immediate playback, after 5 minutes idle, after 15 minutes idle and after 30 minutes idle.

Test suspend/resume and screen blanking/wake.

Measure first-audio latency and ensure the boot delay has not moved into the first telephone call.

If any audio path that worked previously fails, investigate and correct it or restore the known-good configuration.

Never ship broken telephony to obtain a faster boot.

# 17 — COMPLETE REGRESSION ACCEPTANCE

Physically verify all applicable currently working functionality.

Mandatory owner-assisted checks:

- Pattern unlock.
- PIN fallback.
- Incorrect credential rejection.
- Repeated lock/unlock.
- Physical touch and navigation.
- Bidirectional SMS.
- Incoming and outgoing calls.
- Actual two-way telephone speech.
- Playback and microphone acceptance.

Automated checks must establish:

- Systemd services healthy.
- GUI renders.
- Correct lock-state propagation.
- No duplicate legacy topbar or dock.
- App drawer and launcher functioning.
- Wi-Fi independent connectivity.
- LTE independent connectivity.
- CP ONLINE, SIM, PDP, IMS and routing healthy.
- Hotspot/tethering preserved.
- SSH and ZeroTier reconnect.
- GPU renderer and graphics profile correct.
- Audio routing intact.
- Existing native applications functioning.
- No new kernel, thermal or power-management errors.

Where a capability was unsupported before the mission, preserve its baseline status.

Do not classify a regression as unsupported.

Record PASS, FAIL, NOT_TESTED or BASELINE_UNSUPPORTED individually.

Do not fabricate physical acceptance using process state or mocked tests.

# 18 — THREE-BOOT MINIMUM VERIFICATION

Perform at least the following three comparable measured boot events:

**BOOT A — BEFORE**

Known-good original implementation, before deploying the correction.

**BOOT B — AFTER**

Final optimized implementation, built and deployed live.

**BOOT C — CONFIRMATION**

Reboot the same optimized implementation again.

Verify a distinct boot ID for every event.

Prefer three additional baseline and three optimized observations where practical, and include a genuine cold power-on comparison with owner participation.

Use orderly reboot procedures.

For every boot, capture:

- Total boot duration.
- Kernel duration.
- Userspace duration.
- Keepawake duration.
- Fallback service duration.
- Multi-user readiness.
- Interactive lockscreen readiness.
- Home readiness.
- Calliope readiness.
- Audio playback readiness.
- CP ONLINE.
- LTE and IMS registration.
- Failed services.
- Device temperature.
- Installed version.
- Installed file hashes.

After BOOT C, confirm the optimized implementation persists.

If subsequent changes affect runtime behavior, repeat the relevant boot and regression tests on the final candidate.

Do not use an earlier successful boot as acceptance evidence for newer untested code.

# 19 — VERSION BUMP TO V0.9.27-BETA

Update all active Nuxel OS version declarations to:

```text
v0.9.27-beta
```

Follow the existing whole-repository version lockstep convention used by recent releases.

Inspect:

- Root `VERSION`.
- Release metadata.
- Build scripts.
- Live deployment metadata.
- Bridge version.
- UI/statusbar version.
- Relevant image configuration.
- Version-dependent application integration metadata.
- Documentation.
- Release notes and changelog.
- Existing release regression tests.

Do not indiscriminately replace historical version references in previous reports.

Do not bump independently versioned applications such as Nuxel Amp unless specifically required by their own version contract.

Build and deploy the final v0.9.27-beta implementation.

Verify the version on the actual handset and in all canonical release metadata.

Ensure the final version survives reboot.

# 20 — EXACT LIVE DEVICE AND RELEASE IMAGE PARITY

This is a mandatory release gate.

Inspect:

```text
.github/workflows/release.yml
release/s10plus/INSTALLED-IMAGES.json
release/s10plus/gpu/
tools/release/capture-installed-image.sh
tools/release/update-installed-manifest.py
tools/release/verify-installed-image.py
```

Current main's installed-image manifest historically still names v0.7.4-beta.

Do not merely relabel the old capture.

Refresh actual installed-image evidence from the final verified live handset.

Use the existing read-only capture tool where appropriate:

```bash
SSH_KEY=~wicked/.ssh/wicked_wqn_id_rsa \
  bash tools/release/capture-installed-image.sh root@10.11.12.99
```

Verify the actual device identity and partition mapping first.

Review the capture script for hardcoded identity fallbacks, error suppression, host verification and provenance inaccuracies.

Do not include unnecessary device serial numbers or private data in new public artifacts.

Ensure capture failures cannot silently produce a misleading manifest.

Verify:

- Exact installed BOOT partition hash.
- Kernel and ramdisk hashes.
- Compressed and decompressed artifact integrity.
- Installed userspace inventory.
- Actual deployed script and service hashes.
- GPU artifact checksums.
- Graphics profile.
- Live payload hash.
- Actual version.
- Deployed source provenance.
- Canonical installed-image metadata.
- Workflow source checkout.

Extend the installed-image verification gate to validate userspace inventory integrity and release-version consistency where missing.

Ensure the workflow builds the exact accepted source and runtime payload, not a stale branch, cached package or older commit.

Record the deployed runtime source/tree identity and verify that the final merged tree contains identical production runtime contents.

Account for the fact that a merge commit may have a different commit SHA from the tested feature branch.

Distinguish these three artifacts truthfully:

1. Exact installed BOOT partition.
2. Verified installed userspace file inventory.
3. CI-rebuilt image from the accepted source.

Do not claim the CI-rebuilt rootfs is bit-for-bit identical to the currently mounted handset filesystem unless independently proven.

Do not freeze or snapshot a live rootfs block device without appropriate authorization and consistency safeguards.

If exact binary parity is required for a component, ship the actual verified artifact or establish reproducible build equivalence.

Fail the release gate if the current workflow would ship outdated runtime components.

# 21 — DOCUMENTATION AND FINAL REPORT

Create:

```text
docs/performance/16-buttersmooth-bizznizz/FINAL_REPORT.md
```

Include:

- Original ABOX root cause.
- Exact kernel path where established.
- Why the old keepawake script existed.
- Whether the core pin was necessary.
- Whether the remaining data-path pins are necessary.
- Whether the complete keepawake service is required.
- Firmware reload findings.
- Fallback UI findings.
- Networking dependency findings.
- Runtime performance findings.
- Every modified file.
- Every retained or rejected optimization.
- Automated test results.
- All physical acceptance results.
- Rollback instructions.
- Deployment payload and installed hashes.
- Release-image parity verification.
- Remaining limitations.

Include the following table using actual measured numbers:

| Metric | BOOT A before | BOOT B after | BOOT C confirmation | Improvement |
|---|---:|---:|---:|---:|
| Kernel startup | | | | |
| Userspace startup | | | | |
| Total boot | | | | |
| ABOX keepawake | | | | |
| Fallback service | | | | |
| Interactive lockscreen | | | | |
| Home ready | | | | |
| Multi-user ready | | | | |
| Calliope firmware ready | | | | |
| First audio available | | | | |
| CP ONLINE | | | | |
| LTE registered | | | | |
| IMS registered | | | | |
| Failed units | | | | |

Also report comparative idle CPU, memory, process wakeups, graphics performance, touch latency, thermals and battery current where measurements are reliable.

Update all relevant current documentation and the v0.9.27-beta changelog.

# 22 — FINAL WoNQ sQore BOARD

Produce evidence-based scores from 0 to 100 for:

- ABOX root cause identification.
- Core pin elimination.
- Keepawake optimization.
- Actual boot improvement.
- Firmware readiness.
- Media playback.
- Microphone functionality.
- Telephony downlink.
- Telephony uplink.
- Real two-way speech.
- Extended-idle audio stability.
- Suspend/resume.
- Mobile networking.
- Lockscreen/security.
- Fallback UI reliability.
- GUI responsiveness.
- GPU performance.
- CPU optimization.
- Memory efficiency.
- Power efficiency.
- Regression coverage.
- Deployment persistence.
- Release image consistency.
- Rollback safety.
- Overall mission completion.

Justify every score.

Do not award full acceptance scores when physical tests remain unverified.

# 23 — FINAL GIT DELIVERY AND RELEASE

After all implementation, building, deployment, verification, documentation and mandatory owner acceptance gates have passed:

1. Review the complete diff.
2. Remove temporary instrumentation and obsolete artifacts.
3. Verify no secrets or private diagnostic data are staged.
4. Confirm the full version lockstep.
5. Verify the final live runtime bytes.
6. Verify release artifacts and manifests.
7. Run final tests.
8. Commit all intended changes.
9. Push `cs/buttersmooth-bizznizz` without force.
10. Create or update its PR targeting main.
11. Include actual measured improvements and regression evidence.
12. Verify the PR head is the accepted candidate.
13. Ensure integration with main does not change the tested production runtime tree.
14. Merge the PR through the normal authorized repository process.
15. Confirm main contains the correct v0.9.27-beta release source.
16. Confirm the canonical release workflow has been triggered for that main revision.

The owner explicitly authorizes this PR merge after acceptance.

Do not bypass branch protection.

If a required acceptance gate fails, retain the PR as a draft, restore known-good behavior as necessary and report the blocker.

Do not publish a release known to contain regressions.

# 24 — DO NOT MONITOR GITHUB ACTIONS

The release workflow can take approximately two hours.

The owner will monitor it manually.

Once the final accepted PR has been merged and the correct release workflow trigger is confirmed:

- Do not use `gh run watch`.
- Do not poll workflow status repeatedly.
- Do not sleep waiting for completion.
- Do not monitor job logs.
- Do not download incomplete release artifacts.
- Do not rerun workflows unnecessarily.
- Do not claim that the release build succeeded before it has completed.

Return the final merged commit, PR URL, workflow run URL if available, version, measured improvements and verification results.

Your mission ends when the correct release build has been triggered.

# 25 — FINAL STATUS

Use an accurate status:

- COMPLETE — BUTTERSMOOTH BIZZ NIZZ, ALL ACCEPTANCE PASSED, RELEASE TRIGGERED.
- COMPLETE — MAXIMUM SAFE PERFORMANCE IMPROVEMENT VERIFIED, RELEASE TRIGGERED.
- IMPLEMENTED — PHYSICAL OWNER ACCEPTANCE PENDING.
- PARTIALLY COMPLETE — REMAINING HARDWARE OR PERFORMANCE BLOCKER.
- BLOCKED — PROVEN DEPENDENCY OR RECOVERY CONSTRAINT.
- FAILED — REGRESSION DETECTED AND ROLLBACK REQUIRED.

Do not mark COMPLETE with unresolved mandatory physical acceptance.

# FINAL EXECUTION DIRECTIVE

Do not stop after removing a line.

Do not stop after a successful boot.

Do not stop after `systemd-analyze` improves.

Do not stop after automated audio checks.

Build, deploy, physically verify, reboot, measure, confirm persistence, complete regression tests, synchronize the release image, update documentation, version-bump to v0.9.27-beta, commit, push, create the PR, merge and trigger the release workflow.

Fix the actual bottlenecks.

Preserve all the functionality we worked so hard to achieve.

No cosmetic performance tricks.

No broken mobile networking.

No broken audio.

No broken lockscreen.

No stale release images.

Make Nuxel properly butter-smooth.

**BEGIN EXECUTION — BUTTERSMOOTH BIZZ NIZZ.**

P.S. I connected USB now so do whatever you need to do you cna use usb ssh over 10.100.10.1 or usb serial live console or even reboot to recovery for TWRP if needed but that shouldnt be needed.
