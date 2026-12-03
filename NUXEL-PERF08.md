# NUXEL PERF08 — LIVE DEPLOYMENT, TOUCH CPU PROFILING AND REGRESSION VERIFICATION

## Mission

Deploy and physically validate the Nuxel PERF08 touch/Home CPU optimization mission on the Samsung Galaxy S10+ running native Nuxel Linux.

Repository: https://github.com/illdynamics/nuxel

Feature branch: `cs/perf08-touch-cpu-spike`

Pull request: https://github.com/illdynamics/nuxel/pull/81

Expected feature commit: `ed189f66ad395943c6e8bf5d6ee643d41214e2ea`

Baseline commit: `2f1facf3be2689b00d33c9cbca5fd91162a74084`

Baseline version: `v0.9.17-beta`

## NON-NEGOTIABLE GUARDRAILS

- DO NOT break mobile networking.
- DO NOT break LTE, SMS, voice calls, Wi-Fi, Bluetooth, hotspot or telephony audio.
- DO NOT break pattern authentication, PIN fallback or any other supported authentication method.
- DO NOT weaken authentication enforcement or modify authoritative lock-state handling.
- DO NOT modify Nuxel Amp.
- DO NOT modify modem firmware, RadioD, SIPC5, RFS, IMS, ABOX or audio configuration.
- DO NOT modify kernel, DTB, DTBO, boot partitions or recovery partitions.
- DO NOT change CPU governors, IRQ affinity, touchscreen sampling rates, framebuffer FPS limits or power-management policies.
- DO NOT disable services to achieve cosmetically better performance measurements.
- DO NOT remove the existing pointer/touch gesture fallback.
- DO NOT introduce Android userspace dependencies.
- DO NOT conceal failures or mark untested functionality as passed.

This mission must remain surgical. Remove genuinely redundant work rather than adding workaround layers.

## STAGE 00 — Repository synchronization

Fetch the latest repository state.

If PR #81 has been merged, verify that the intended PERF08 changes are present in main.

Otherwise, check out the feature branch at the expected commit using a clean worktree.

Inspect all intervening changes if main has advanced. Do not overwrite newer fixes.

Read:

- `docs/performance/08-touch-cpu-spike/README.md`
- `docs/performance/A50/`
- Existing PERF01–PERF07 documentation
- Relevant deployment scripts in `./scripts`
- Existing touchscreen, Home, drawer and authentication regression tests

Verify the exact change scope.

Production changes should be limited to:

- `pwa/nuxel-home/js/launcher.js`
- `pwa/nuxel-home/js/scroll-indicators.js`
- `pwa/nuxel-home/sw.js`

Do not deploy unrelated modifications.

## STAGE 01 — Device connection

Connect using:

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa \
    -o IdentitiesOnly=yes \
    root@10.11.12.99
```

The target is a custom native mobile Linux operating system.

It may spoof its operating system identity as Windows. Ignore that spoofing. Determine the real runtime environment using kernel, filesystem and process information.

The device has a full build toolchain available.

Do not upload, disclose or commit the private SSH key.

## STAGE 02 — Predeployment baseline

Before modifying anything, capture:

- Current deployed Nuxel version.
- Kernel version and boot identity.
- Device uptime.
- Installed Home runtime file hashes.
- Active Home service-worker cache version.
- Running systemd services.
- Failed systemd units.
- Current memory consumption.
- Current CPU temperatures and frequencies.
- Current graphical rendering configuration.
- Framebuffer bridge frame timing statistics.
- Mobile registration and bearer status.
- Network interfaces and routing.
- Wi-Fi connection status.
- Authoritative lock-state status, excluding credential material.

Record the current working state of the complete telephony stack.

Useful read-only commands include:

```bash
systemctl --failed --no-pager
systemctl list-units --type=service --state=running
systemd-analyze time
systemd-analyze critical-chain
ip -br link
ip route
free -m
ps -eo pid,comm,%cpu,%mem --sort=-%cpu
```

Use the native Nuxel radio interfaces for modem verification. Do not assume ModemManager is the modem authority.

Store logs locally and redact subscriber identifiers, credentials and other sensitive information before committing evidence.

## STAGE 03 — Physical baseline profiling

Measure the current device before deploying PERF08.

Monitor:

- `phoc`
- `nuxel-wl-fb`
- `nuxel-pwa-host`
- `WebKitWebProcess`
- `WebKitNetworkProcess`
- `nuxel-navdock`
- Native status-bar processes
- RadioD and relevant networking processes
- Kernel input and interrupt activity

Use available tools such as `pidstat`, `/proc/PID/stat`, `/proc/stat`, `/proc/interrupts`, and existing framebuffer timing diagnostics.

Prefer time-window CPU deltas over instantaneous process percentages.

Normalize CPU utilization consistently to percentages of one logical CPU core.

Run at least three, preferably five, repetitions of each workload:

1. Screen-on idle at Home.
2. Repeated taps on Home.
3. Opening the application drawer.
4. Continuous vertical application drawer scrolling.
5. Closing the application drawer.
6. Horizontal desktop-page swipes.
7. Opening and closing applications.
8. Native Home button navigation.
9. Recents navigation and app switching.
10. Optional icon drag-and-drop on an expendable layout, with restoration afterward.

Record 30–60-second measurement windows where practical.

Keep brightness, display resolution, FPS cap, network state, thermal conditions and workload consistent between baseline and candidate tests.

Do not record PIN digits, pattern coordinates or authentication input events.

## STAGE 04 — Offline regression tests

Run:

```bash
node --check pwa/nuxel-home/js/launcher.js
node --check pwa/nuxel-home/js/scroll-indicators.js
node --check pwa/nuxel-home/sw.js

node tests/perf08/test_touch_hotpath.js
node tests/pwnage62000/test_drawer_gesture.js
```

Additionally run the relevant existing tests for:

- PERF02 lock-state propagation.
- PERF03 authentication startup.
- PERF07 service retirement.
- Edge-panel gesture recognition.
- App drawer opening and scrolling.
- Desktop drag-and-drop.
- Native Home navigation.
- Application launch and foreground visibility.
- Lock enforcement.

Discover actual test paths from the repository. Do not invent test files or falsely report missing tests as passing.

If a test fails, determine whether the failure exists on the baseline.

Fix PERF08-specific regressions surgically before deploying. Do not weaken assertions to make tests pass.

## STAGE 05 — Backup and rollback preparation

Discover the canonical deployment method and actual installed Home runtime directory using the repository scripts and live system configuration.

Do not assume the repository path is identical to the runtime path.

Back up the exact installed versions of all three modified runtime files, including permissions, ownership and hashes.

Prepare a working rollback procedure before making any change.

Retain the existing known-good boot and TWRP recovery baseline.

Keep an independent SSH connection available.

## STAGE 06 — Surgical deployment

Build or stage the modified Home files using the established Nuxel deployment process.

These are primarily JavaScript assets. Do not rebuild the kernel, native hardware drivers or unrelated applications unnecessarily.

Deploy the three changed runtime files together.

Expected Home cache epoch:

`v0917-perf08-touch01`

Verify that the active Home instance actually loads the updated JavaScript.

Do not assume that copying files automatically invalidates the service-worker cache.

Do not indiscriminately delete WebKit profiles, cookies, local storage, authentication configuration or application data.

If a Home reload or restart is required, use the canonical supported mechanism.

Do not restart unrelated services.

## STAGE 07 — Immediate functional verification

Verify the GUI returns successfully and that:

- Home renders normally.
- All existing application icons remain present.
- The touchscreen responds normally.
- App drawer opens and closes.
- Native scrolling remains functional.
- Scroll indicators display correctly and disappear after the existing timeout.
- Scroll indicators do not reappear after expiry without a new scroll.
- A scrolling gesture never accidentally launches an application.
- Horizontal desktop swipes work.
- Long-press behavior works.
- Icon drag-and-drop works.
- Drag cancellation works.
- Home, Back and Recents work.
- Quick Settings works.
- Edge-panel gestures work.
- Native GTK, Flatpak and PWA applications launch normally.
- Native Phone, Contacts and Messages remain functional.

Verify that the existing touch/pointer fallback continues to work.

## STAGE 08 — Mandatory authentication verification

Physically verify:

- Power button lock.
- Screen-off and wake.
- Automatic lock timeout.
- Correct pattern unlock.
- Incorrect pattern rejection.
- Correct PIN fallback.
- Incorrect PIN rejection.
- Repeated lock/unlock cycles.
- Application launch immediately after unlocking.
- Locked application-launch rejection.
- No false locked-state propagation.
- No unexpected PIN-to-pattern screen flicker.

Test any other supported authentication methods where hardware support is available.

Owner interaction is required for actual credential entry.

Never retrieve or store the owner's PIN or pattern.

If any authentication regression occurs, roll back immediately.

## STAGE 09 — Mandatory mobile networking verification

Verify:

- SIM detection.
- Shannon CP remains in its expected operational state.
- RadioD remains healthy.
- Cellular registration.
- LTE bearer creation and connectivity.
- Actual internet traffic over LTE with Wi-Fi disabled.
- Actual internet traffic over Wi-Fi.
- SMS transmission and reception using an owner-approved test recipient.
- Incoming and outgoing voice calls.
- Two-way telephony audio.
- Mobile hotspot operation.
- Bluetooth functionality where previously working.

For the outgoing call test, use the established owner-approved service-number procedure, such as 1200, if still appropriate.

Do not call emergency numbers.

Do not claim voice quality or incoming audio is verified without actual physical confirmation.

Compare the before/after systemd failure lists.

No new failures are acceptable.

## STAGE 10 — Repeat performance benchmarks

Repeat exactly the same workloads captured in STAGE 03.

Calculate before/after results for:

- Average CPU usage.
- Peak CPU usage.
- P95 CPU usage where sufficient samples exist.
- CPU time per interaction.
- WebKit CPU usage.
- Phoc CPU usage.
- Framebuffer bridge CPU usage.
- Frame time P50 and P95.
- Dropped or skipped frames.
- Input-to-visible-feedback latency where reliably measurable.
- Memory usage.
- Temperature.

Calculate relative improvements as:

`(baseline - candidate) / baseline × 100`

For FPS, use the corresponding higher-is-better calculation.

Report CPU percentage-point changes separately from relative percentage changes.

Do not equate software timestamps with verified physical touch-to-glass latency.

Do not claim a performance improvement if the workload differs or if the result is within measurement noise.

If substantial CPU spikes remain, identify which process consumes the CPU and which event triggers the spike.

Investigate without implementing unrelated renderer or hardware modifications.

## STAGE 11 — Controlled reboot verification

Only reboot after all immediate GUI, authentication and networking checks pass.

Verify recovery readiness first.

Perform a controlled normal reboot and confirm:

- Nuxel boots normally.
- Device does not return to TWRP.
- Expected systemd services start.
- No new failed units appear.
- Pattern authentication is available correctly.
- PIN fallback works.
- Home renders correctly after unlocking.
- Mobile networking initializes normally.
- Wi-Fi and LTE work.
- SMS and calls still work.

Returning to TWRP is a failure, not a successful deployment.

## STAGE 12 — Final report

Create:

`docs/performance/08-touch-cpu-spike/FINAL_REPORT.md`

Include:

1. Baseline identity and commit.
2. Deployed identity and commit.
3. Exact files changed.
4. Installed file hashes.
5. Test commands and results.
6. CPU profiling methodology.
7. Before/after CPU comparison.
8. Before/after frame timing comparison.
9. Touchscreen and GUI verification.
10. Authentication verification.
11. Mobile networking verification.
12. Systemd regression comparison.
13. Reboot verification.
14. Remaining bottlenecks.
15. Rollback procedure.
16. Final verdict.

Use a result table:

| Component | Baseline | PERF08 | Improvement | Status |
|---|---|---|---|---|

Mark each test as PASS, FAIL, BLOCKED or NOT TESTED.

Only declare PERF08 FULLY_COMPLETE when the physical regression gates are satisfied and the performance outcome has been measured.

If any critical functionality regresses, restore the previous runtime files and ensure the restored cache epoch serves matching assets. Verify the restored system.

Commit legitimate fixes and sanitized verification evidence to the appropriate feature branch or a follow-up branch if PR #81 is already merged. Push the changes and create a follow-up PR when appropriate.

Do not force-push main or silently merge unrelated changes.

The objective is a genuinely faster Nuxel with absolutely no accepted regression in functionality.
