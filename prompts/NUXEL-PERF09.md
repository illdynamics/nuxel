# NUXEL PERF09 — JavaScript & GTK Optimization
## Live deployment, performance measurement and regression validation

### MISSION

Build, deploy, benchmark and fully validate the PERF09 JavaScript and GTK optimizations on the physical Samsung Galaxy S10+ running Nuxel.

Repository: https://github.com/illdynamics/nuxel

Branch: `cs/perf09-js-gtk-optimize`

Pull request: https://github.com/illdynamics/nuxel/pull/87

Implementation commit: `bac8d0e724142b0045da0bffe38d0c20c1b35040`

Baseline main commit: `5f120dd7faf204a3fa009c42d13b71556fa8dd46`

Baseline release: `v0.9.18-beta`

### DEVICE CONNECTION

Connect using:

```bash
ssh -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99
```

The device is a custom native mobile Linux operating system, not Windows. Ignore the intentional Windows identity spoofing.

The device has a full native build toolchain available.

Deployment scripts are available in `./scripts`. Inspect these scripts and existing deployment documentation before selecting the appropriate deployment procedure.

Never print, export or upload the SSH private key.

### ABSOLUTE REGRESSION GUARDRAILS

Do not break or unnecessarily modify:

- Shannon modem, SIPC5, RFS, RadioD and mobile networking.
- LTE registration, bearer creation, internet connectivity and CLAT.
- Wi-Fi, Bluetooth, hotspot and tethering.
- SMS transmission and reception.
- Voice calls, DTMF and telephony audio.
- Pattern authentication and PIN fallback.
- Other existing authentication methods.
- Lockscreen enforcement and locked-state propagation.
- Screen-off locking delay.
- Systemd services and boot ordering.
- Native topbar and navdock.
- Home, app drawer, application lifecycle and gesture navigation.
- Nuxel Amp or its configuration.
- USB-C, 3.5 mm audio and speaker routing.
- Kernel, firmware, boot partitions, DTB, DTBO and recovery.

Do not mask underlying issues by adding alternative services, competing renderers, arbitrary delays or additional overlays.

A normal reboot must return to Nuxel. Returning to TWRP is a deployment failure.

### STAGE 00 — Repository and device baseline

Verify the current branch, working tree and commit SHA.

Read:

- `docs/performance/09-js-gtk-optimize/README.md`
- `docs/performance/08-touch-cpu-spike/FINAL_REPORT.md`

Identify whether the physical device is already running the expected baseline or contains additional owner-approved fixes.

Never overwrite unrelated newer changes.

Record:

- Current installed Nuxel version.
- Installed and served JavaScript hashes.
- Current service worker and manifest cache versions.
- Installed Messages executable and its SHA-256.
- Systemd failed units.
- Boot timing.
- Memory usage.
- CPU utilization.
- RadioD health and mobile registration.
- Wi-Fi and LTE connectivity.
- Current authoritative lock state.
- Running shell and compositor processes.

### STAGE 01 — Pre-deployment benchmarks

Measure each workload independently before deployment.

Use at least five repetitions per workload, preferably ten.

Workloads:

1. Home refresh without widgets.
2. Home refresh with Notes and Calendar widgets, where configured.
3. Desktop transitions.
4. App rearrangement and drag-to-adjacent-desktop operations.
5. Opening and closing the application drawer.
6. Application searches with no, few and many matching results.
7. Opening the native Messages recipient picker.
8. Reopening the recipient picker after previously entering a nonempty search.
9. Screen-on idle and screen-off idle.

Record CPU time per action, wall-clock latency and p50/p95 frame timing where measurement facilities are available.

Measure the relevant processes individually:

- WebKitWebProcess
- nuxel-pwa-host
- nuxel-messages
- phoc
- nuxel-wl-fb

Use identical workloads, device settings and thermal conditions for the post-deployment measurements.

Do not confuse FIFO-driven discrete drawer toggling with continuous touch-scroll or drag performance.

### STAGE 02 — Offline regression tests

Run:

```bash
node --check pwa/nuxel-home/js/apps.js
node --check pwa/nuxel-home/js/launcher.js
node --check pwa/nuxel-home/js/search.js
node --check pwa/nuxel-home/sw.js

node tests/perf09/test_js_gtk_hotpath.js
node tests/perf08/test_touch_hotpath.js
node tests/perf02/test_lock_state.js
node tests/perf03/test_mode_startup.js
node tests/perf07/test_redundant_services.js
node tests/pwnage62000/test_drawer_gesture.js
node tests/pwnage84000/test_desktop_layout.js
```

Run the relevant existing tests under `pwa/nuxel-home/tests/`, including widget, launcher, immersive chrome, Wi-Fi, Quick Settings and status indicator tests.

Inspect any failures, determine whether they also exist on the baseline, and fix only PERF09-related regressions.

Do not weaken tests to obtain a passing outcome.

### STAGE 03 — Native GTK build

Inspect the canonical native build scripts and Meson configuration.

Compile the modified native Messages application from:

` shell/nuxel-shell/nuxel-messages/main.c `

Use the existing native GTK4, libadwaita, GIO and json-glib dependencies and the canonical build flags.

Build into a staging directory first.

Do not blindly install the entire native application suite.

Verify:

- Successful compilation and linking.
- Correct AArch64 executable architecture.
- Expected runtime library dependencies.
- No new compiler warnings attributable to PERF09.
- Existing recipient validation and SMS transport code remains intact.

Do not replace the live executable until the build passes.

### STAGE 04 — Backup and surgical deployment

Create a timestamped backup under:

`/var/backups/nuxel/perf09-predeploy-<timestamp>`

Record SHA-256 hashes, permissions and ownership.

Back up and deploy only the changed runtime files:

```text
pwa/nuxel-home/js/apps.js
pwa/nuxel-home/js/launcher.js
pwa/nuxel-home/js/search.js
pwa/nuxel-home/sw.js
pwa/nuxel-home/manifest.json
```

Also back up and replace the canonical installed Messages executable with the newly compiled binary after safely closing the existing Messages application.

Determine the authoritative executable path rather than assuming it.

The expected live PWA docroot from PERF08 is:

`/usr/share/nuxel/pwa/nuxel-home/`

Verify that this is still correct.

The new cache epoch is:

`v0918-perf09-jsgtk01`

Ensure the service worker and manifest contain the same cache epoch.

Do not clear all browser storage, user settings, launcher layouts or authentication state.

Reload Home through the existing canonical host mechanism where appropriate:

```bash
printf 'action reload-launcher\n' > /run/nuxel-pwa-host.cmd
```

Verify the new cache has activated and that the actual served content matches the installed source hashes.

### STAGE 05 — JavaScript functional verification

Verify all of the following:

- Home renders normally.
- All existing application icons appear correctly.
- App drawer opens and closes.
- Application launch and resume function correctly.
- Application searches return the correct names and descriptions.
- Search matching is case-insensitive.
- Search highlighting handles literal regular-expression characters.
- Search history and keyboard navigation work.
- Dynamic and installed applications remain discoverable.
- Widget rendering occurs only once on the optimized paths.
- Widgets update when Notes or Calendar data changes.
- Widgets remain assigned to the correct desktop.
- Desktop transitions work correctly.
- Dragging, resizing and moving widgets works.
- App dragging, folder creation and layout persistence work.
- The app drawer fallback continues to function.

Do not change the visual design.

### STAGE 06 — Native GTK Messages verification

Verify:

- Messages launches successfully.
- Existing SMS threads remain intact.
- Recipient picker opens successfully.
- Reopening the picker after a nonempty previous query clears and refreshes it correctly.
- The programmatic clear no longer causes two picker rebuilds.
- Typing a contact name continues to update the results.
- Typing a valid phone number continues to provide the appropriate selection.
- Contact selection works.
- Cancellation and reopening work.
- Send-button permission and capability gating remain intact.
- Native keyboard focus behaves normally.
- Home and Back return to the expected screens.

Do not transmit an SMS without owner authorization.

Do not bypass recipient validation or send permissions.

### STAGE 07 — Authentication regression gate

Ask the owner to physically verify the real authentication interactions.

Test:

- Locking and unlocking using the configured pattern.
- Incorrect pattern rejection.
- PIN fallback.
- Incorrect PIN rejection.
- Correct PIN acceptance.
- Repeated lock/unlock cycles.
- Screen-off and configured automatic locking delay.
- No PIN-to-pattern startup flicker.
- No false locked-state propagation into Phone, Messages or Contacts.
- No unauthorized app access while locked.

Never extract or log the owner's pattern or PIN.

Mark any unperformed owner-dependent test as NOT TESTED.

### STAGE 08 — Networking and telephony regression gate

Verify:

- Shannon CP remains online.
- SIM remains ready.
- RadioD remains healthy.
- Cellular registration remains successful.
- LTE bearer remains operational.
- Actual internet connectivity through the cellular interface.
- Actual internet connectivity through Wi-Fi.
- DNS and IPv4/IPv6 behavior remain correct.
- Bluetooth and hotspot retain their prior functionality and configuration.

Test Wi-Fi and LTE independently so Wi-Fi cannot conceal a broken cellular path. Preserve the SSH management connection and restore any temporarily changed network settings.

With owner authorization, validate an outgoing and incoming SMS and a normal voice call to an approved test number.

Verify audio, DTMF and call termination.

Do not call emergency services.

### STAGE 09 — Post-deployment performance benchmarks

Repeat exactly the workloads from STAGE 01.

Produce a before/after table containing:

- Baseline CPU time.
- PERF09 CPU time.
- Absolute difference.
- Percentage difference.
- Median latency.
- p95 latency.
- Memory allocation or RSS differences where measurable.
- Sample count.
- Test limitations.

Specifically establish whether the reduced rendering operation counts produce a meaningful performance gain on the physical phone.

Do not claim a CPU improvement merely because the source now contains fewer operations.

If a repeatable, statistically credible performance regression appears, investigate it and roll back the responsible change if it cannot be safely corrected.

### STAGE 10 — Reboot and persistence

Only reboot after all automated pre-reboot regression checks pass and recovery readiness has been established.

After reboot, verify:

- Normal Nuxel boot, not TWRP.
- Touchscreen registration.
- Home rendering.
- Pattern and PIN authentication with owner participation.
- No new failed systemd services.
- Radio registration and LTE connectivity.
- Wi-Fi connectivity.
- Native Messages functionality.
- Cache epoch persistence.
- Installed and served file hash consistency.
- Existing audio and Nuxel Amp functionality.

Do not modify boot partitions.

### STAGE 11 — Final report

Create:

`docs/performance/09-js-gtk-optimize/FINAL_REPORT.md`

Include:

- Exact baseline and deployed commits.
- Native build results.
- Changed files and deployed hashes.
- Backup location and rollback procedure.
- Before/after performance results.
- Complete regression matrix.
- Any additional PERF09-specific fixes.
- All failures and unresolved issues.
- Owner-dependent tests clearly distinguished from automated tests.
- Final deployment status.

Use one of these verdicts:

- FULLY_COMPLETE
- DEPLOYED_AND_VALIDATED_WITH_OWNER_GATES_PENDING
- PARTIALLY_COMPLETE
- ROLLED_BACK
- BLOCKED

Do not declare FULLY_COMPLETE if required hardware or authentication checks remain unperformed.

Commit verified PERF09-specific fixes and the final report to the feature branch, push them to GitHub and update PR #87.

Do not merge into main. Leave the merge decision to the owner.

### FINAL INSTRUCTION

Preserve the working Nuxel system above all else. Remove genuinely redundant work at its source, keep the patch surgical, and report real measured results rather than theoretical improvements.