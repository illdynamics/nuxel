# NUXEL PERF-01 — finish, build, deploy and verify on the real handset

## Assignment and authority

You are the principal Nuxel engineer responsible for completing PERF-01 of the 18-stage performance mission. The existing pull request is a **partial implementation, not a merge-ready or deploy-ready result**. Do not mistake its fixture results for full device verification. Continue actual implementation, compilation, tests and deployment; do not generate another plan instead of executing.

Repository: https://github.com/illdynamics/nuxel

- Branch: `cs/perf01-remove-legacy-topbar`
- Draft PR: https://github.com/illdynamics/nuxel/pull/67
- Original main baseline: `8cd918805803eb496fcface218b6ad9a3d3edf39` (v0.9.8-beta, newer than the v0.9.5-beta mentioned in the original specification).
- Reviewed partial branch head at handoff: `3e717bbe44eab60580b9b654db6375764f867f6e`.
- Preserve all owner changes and the known-good checkpoint. Do not force-push, reset, merge main yourself, tag, or release. Update the existing PR only after testing. Do not create PERF-02 until PERF-01 is accepted and merged into main by the owner.

## Target access

Device: Samsung Galaxy S10+ / beyond2lte, custom native Linux OS (Fedora-based). It may present a spoofed Windows identity; this does not change its Linux deployment environment. Verify actual hardware, OS, architecture, rootfs and systemd rather than trusting its advertised identity. The build toolchain is installed on the handset. Use the existing deployment scripts under `./scripts` and source build scripts; inspect their actual contents before using them.

SSH (run on the owner's trusted agent machine):

```sh
ssh -o BatchMode=yes -i ~wicked/.ssh/wicked_wqn_id_rsa root@10.11.12.99
```

Keep the key on the trusted machine. Do not read, print, copy or upload key material; do not disable SSH host-key verification. This private connection information must not be committed to the repository or published in PR logs. If a host key mismatch occurs, stop and verify with the owner rather than bypassing it.

## 0. Check out the exact work and establish recovery

```sh
git status --short
git fetch origin main cs/perf01-remove-legacy-topbar
git rev-parse origin/main
git rev-parse origin/cs/perf01-remove-legacy-topbar
git log --oneline origin/main..origin/cs/perf01-remove-legacy-topbar
git diff --stat origin/main...origin/cs/perf01-remove-legacy-topbar
```

If the branch has advanced beyond the handoff, inspect and preserve the new work. Use a dedicated clean worktree for the feature branch when the owner's existing tree is dirty; do not reset it. If main advanced, preserve the current work and review any reconciliation before updating the branch. Never cherry-pick unrelated commits just to make tests pass.

Capture current installed binaries and frontend hashes, versions, modes and ownership, active services/cgroups, real renderer process identities, current chrome surfaces, lock state status (not private content), screenshots and resource baseline. Identify the actual installed artifact paths, both session startup paths, active GPU/software profiles and all deploy entry points. Locate and validate a rollback set before changing anything. Do not assume that a source file is active just because it exists.

## 1. Complete outstanding implementation BEFORE deployment

Read `docs/performance/01-shell-chrome/` and the complete original specification in the appendix. The initial commits removed the handset DOM nav fallback/polling, isolated browser navigation, added flock-based supervisor and renderer ownership, and introduced fixture tests. Audit these changes for regressions as part of completion, including the host capability being present before HTML parsing, desktop/VM compatibility, native keyboard behavior, and the behavior of older cached assets.

The correct current Home topbar is the authoritative *visual reference*. Do not simply suppress it and expose the existing simplified native statusbar. Port its exact icon registry, spacing, fonts, colors, safe zones, signal stages, battery/charging, notification, location, NFC if present, sound, USB, Bluetooth, sharing/hotspot/tether and configuration behavior to the native implementation. Retain the current native navdock artwork and behavior unchanged. Separate model publication from DOM rendering, clock calculation and icon nodes; make the native bar the only handset system topbar when parity is established. Browser/VM compatibility remains isolated. Remove or exclude legacy production markup/rendering, not just CSS-hide it. Do not touch the Home application shortcut dock or authorized lockscreen indicator row.

Complete remaining root causes: canonical foreground and visibility policy, one geometry/safe-area contract, single active supervisor startup across ordinary and GPU session paths, retirement/delegation of historical deployment scripts, actual renderer PID diagnostics, safe restart and unexpected supervisor death/orphan handling, lock watcher singleton, clean migration from old binaries and cache namespaces. Preserve fail-closed authoritative lock state. Audit native GTK windows for embedded imitation system bars without removing legitimate app controls. Prove Quick Settings is controlled by one authoritative controller, including first/second pull, expanded/extended panels, dismissals and return to foreground app. Do not add a competing daemon or renderer.

The two current session scripts still have direct navdock fallback and the old `deploy-uifix-20261130b.sh` contains broad kill/owner-removal behavior. Do not execute that historical script blindly. If GPU release assets change, regenerate their integrity manifest through the proper build process; never bypass verification. Preserve all working network and telecom functionality, jack audio, system audio, authentication, user data and unrelated settings.

## 2. Offline validation gates

Run baseline and candidate tests in comparable environments. Run at minimum:

```sh
node tests/performance/01-shell-chrome/test_navigation.js
sh -n tools/s10plus/a45/nuxel-shell-chrome.sh
# ONLY on a disposable Linux build host without a real running Nuxel session:
python3 tests/performance/01-shell-chrome/test_supervisor.py
```

The supervisor fixture intentionally uses native process names. Never run it on the live handset. The JavaScript and shell fixture checks already passed in isolation, but rerun them in a real checkout and after all modifications. Inspect and run every applicable existing regression suite listed in the original specification, plus new tests for real native singleton, fail-closed locking, foreground policy, geometry, icon/QS/model parity, stale assets and renderer crash recovery. Update obsolete source-contract assertions only where legitimately superseded, preserving security assertions. Do not skip tests to obtain a pass.

Build both native renderers and affected GTK apps using the actual project build scripts and the target's available toolchain. Generate `navdock-art.h` with the supported generator. Validate target aarch64 architecture, dependencies, executable modes, manifests and complete coherent artifact set. Use `node --check` on changed JS, `sh -n`/appropriate shell checks, and existing security regressions. Confirm actual fresh rootfs/GPU packaging and live-upgrade compatibility. No partial binaries, no ignored build failures. Do not flash any partitions or rebuild/modify the kernel for this mission.

If any mandatory build or regression test fails, fix the root cause, rebuild and rerun. Do not deploy until the complete implementation is offline-ready. If local full target build is unavailable, use an isolated staging build on the handset without replacing active files, then validate artifacts first.

## 3. Controlled live deployment

Inspect `./scripts/nuxel-deploy-live.py` (if present) and every invoked helper, and implement or correct the mission-specific `tools/performance/01-shell-chrome/deploy.sh`, `rollback.sh`, `verify.sh` as necessary. Do not blindly run old scripts or use broad `pkill`. Validate target hardware, architecture, exact branch head, installation paths, dependencies and SHA-256 manifest. Record old running process executable identities and preserve all original files, permissions and ownership with a coherent rollback manifest. Keep backups off the path used by the live runtime.

Use supported session/cgroup lifecycle to stop only affected chrome components and ensure all relevant old processes and wrappers actually terminate. Do not remove a flock inode while anyone may hold it. Do not start a second supervisor or directly spawn competing bars. Handle old pre-PERF-01 binaries during upgrade. Verify new files before atomic/coherent replacement; use targeted frontend version/cache migration, not deleting the WebKit profile. Preserve credentials, application data, settings, network configuration and notifications. Restart the authoritative lifecycle once. Do not restart the modem/audio stack or unrelated services. Verify real running executable identities, process counts and actual mapped surfaces, not just self-reported state.

If SSH or GUI access is lost, a lock/security regression occurs, missing icons/QS or networking regresses, old renderers resurrect, or the owner rejects the visual result, stop and restore the complete previous artifact set using the verified rollback procedure. No BOOT/DTB/DTBO/modem partition writes, no kernel changes, no destructive Git commands. Do not guess security state or force unlock. An unexpected return to TWRP is failure; recovery should use the existing owner-approved recovery procedure.

## 4. Live acceptance matrix

Compare baseline and candidate screenshots side-by-side (same display orientation/scale, theme, expected icon state). Capture Home, Phone, Messages, Contacts, Settings, representative PWA/native app, Quick Settings and lockscreen. Correct topbar must be visually identical to the existing correct desktop/Home bar across foreground applications; navdock artwork, short/long actions and edge gestures must remain intact. Verify no duplicate bars, clock, blank bands, lost touch regions, or legacy fallback even during controlled renderer crash/restart. Confirm native and browser/VM behavior separately.

Test all expected indicators and Quick Settings states, real Wi-Fi, LTE/data, hotspot, USB/Bluetooth tether where connected and supported, SMS, calls and audio, notifications, lockscreen privacy, keyboard, launch/recents, and app controls. Do not alter unrelated network/audio providers. Use approved test calls/SMS and do not send private content or publish telephone numbers. Verify jack output and speaker paths as applicable with owner assistance. Owner provides physical visual/audio acceptance; never fabricate confirmation or bypass authentication.

Perform at least 100 app transitions, 20 genuine authenticated lock/unlock cycles with owner participation, portrait/landscape where supported, display-off/on, deliberate process-specific renderer recovery and duplicate start tests, and an authorized normal reboot. Confirm no unexpected recovery/TWRP boot. For unsupported tests, record BLOCKED or NOT_RUN; do not report PASS. Capture before/after CPU/PSS, wakeups, status updates, helper executions, surface churn and latency under identical workloads. Report measured values and limitations, never invented percentages.

## 5. Finish the PR and report

Update all requested mission documents and changelog, record root cause disposition and actual test commands/results, artifact hashes, rollback evidence, device screenshots and final gate-based scores. Commit only scoped PERF-01 files to the existing branch, then push without force and update PR #67. Do not merge main; do not mark ready for review until actual required tests and owner acceptance pass. If any gate is still open, keep draft and report the exact blocker. The only acceptable FULLY_COMPLETE status is after all required gates pass. Do not start the next mission from an unmerged feature branch.

## Appendix — original PERF-01 specification

The original specification follows verbatim. Where its baseline differs, use the v0.9.8-beta current-main baseline above. Its implementation and acceptance gates remain in force.

# NUXEL PERFORMANCE ENGINEERING — MISSION 01
## Permanent elimination of legacy topbar and navdock implementations

**Project:** Nuxel Native Mobile Linux OS  
**Baseline:** v0.9.5-beta  
**Primary device:** Samsung Galaxy S10+ / beyond2lte  
**Mission:** PERF-01 — Shell Chrome Consolidation  
**Execution mode:** Autonomous investigation, implementation, compilation, regression testing, deployment preparation and final device verification.

---

# 1. PRIMARY DIRECTIVE

You are acting as the principal Linux mobile operating system engineer responsible for consolidating Nuxel's shell architecture and eliminating accumulated technical debt.

During the first months of Nuxel development, functionality was prioritized over architectural cleanliness and performance. Multiple temporary implementations, compatibility layers, fallback mechanisms, duplicated rendering paths and historical deployment workarounds accumulated as a result.

We are now entering a dedicated performance engineering phase.

Your first mission is to permanently remove all redundant, obsolete and competing topbar and navigation dock implementations from the production handset environment.

The owner has already confirmed that the current native `nuxel-navdock` is the correct navigation implementation and must be retained.

The owner has repeatedly experienced an incorrect or alternative topbar and navigation interface, particularly when opening:

- Phone
- Messages
- Contacts
- Other native GTK applications

Previous attempts to address these issues have not sufficiently eliminated their underlying architectural causes.

**Do not merely hide the wrong bar with another CSS rule. Do not introduce another fallback implementation. Do not implement another synchronization workaround between competing renderers.**

Investigate, fix, consolidate and simplify the actual architecture.

This is an implementation assignment. An investigation-only report is not an acceptable final result.

---

# 2. NON-NEGOTIABLE TARGET ARCHITECTURE

The production Nuxel handset shall have:

- Exactly one authoritative shell chrome lifecycle owner.
- Exactly one system topbar rendering implementation.
- Exactly one system navigation dock rendering implementation.
- Exactly one authoritative session lock-state provider.
- Exactly one coherent foreground application state contract.
- Exactly one system chrome geometry and safe-area contract.
- No competing legacy system chrome surfaces.
- No app-specific imitation of system chrome.
- No runtime resurrection of legacy shell bars.

The preferred production rendering architecture is:

```text
Nuxel Wayland / Phoc session
│
└── Authoritative shell chrome supervisor
    │
    ├── nuxel-statusbar
    │   └── Sole handset topbar renderer
    │
    ├── nuxel-navdock
    │   └── Sole handset navigation renderer
    │
    └── nuxel-foreign-toplevel watch-lock
        └── Existing lock/foreground enforcement
```

Supporting state and control flow:

```text
Existing system providers
          │
          ▼
Canonical status model
          │
          ▼
Native nuxel-statusbar

Authoritative security provider
          │
          ▼
Canonical lock-state document
          │
          ├── Native topbar
          ├── Native navdock
          ├── Home
          └── Foreground enforcement

Foreground and app lifecycle information
          │
          ▼
Shared chrome visibility policy
          │
          ├── Topbar
          └── Navdock
```

Retain the existing Nuxel Home design and user interaction conventions.

The native topbar must reproduce the correct Home topbar, not force the owner to accept the current simplified or incorrect native approximation.

The native navdock must retain its established appearance, assets and functionality.

Do not create a new programming framework, introduce Electron, add Android dependencies or replace Phoc.

Do not create another permanent daemon unless a demonstrated architectural requirement makes this unavoidable. Prefer existing providers and processes.

---

# 3. SCOPE AND SAFETY GUARDRAILS

This mission is limited to shell chrome consolidation, directly related rendering, state consumption, lifecycle handling, geometry, packaging and regression testing.

Do not use this assignment as an excuse to rewrite the entire operating system.

Preserve:

- Working LTE and mobile networking.
- SMS functionality.
- Telephony and incoming calls.
- Current telephony audio work.
- Audio routing and sound effects.
- Contacts storage.
- Security and vault functionality.
- Existing lockscreen authentication.
- Boot animation and preload protections.
- Notification handling.
- Quick Settings.
- Native keyboard integration.
- Haptics.
- Graphics profiles.
- Application launch and task management.
- Recovery and rollback mechanisms.

The following belong to subsequent performance missions:

- Full lock-state propagation repair.
- PIN-to-pattern boot transition repair.
- Global systemd dependency optimization.
- Modem startup optimization.
- Global JavaScript performance tuning.
- Telephony jitter-buffer optimization.
- Graphics acceleration implementation.

You may correct directly related shell chrome consumers and lifecycle defects, but do not independently change authentication semantics or weaken security.

Never:

- Force the device into an unlocked state.
- Fabricate lock-state information.
- Disable lock enforcement to make navigation work.
- Flash BOOT, DTB, DTBO, modem firmware or other partitions.
- Modify kernel configuration for this mission.
- Perform destructive repository resets.
- Remove unrelated owner changes.
- Delete historical evidence or recovery artifacts.
- Expose credentials, SMS contents, phone numbers or private notification contents in diagnostic reports.

If physical testing requires a reboot, preserve the current recovery agreement: returning to TWRP unexpectedly constitutes failure, not success.

---

# 4. PHASE 00 — ESTABLISH THE BASELINE

Before modifying anything:

1. Record the current repository revision, branch, version and working-tree status.
2. Identify existing uncommitted changes and preserve them.
3. Create a mission-specific checkpoint using a non-destructive method.
4. Identify all build, installation, deployment and runtime entry points relevant to shell chrome.
5. Record existing test results before modification.
6. Establish the exact active production handset configuration.
7. Distinguish current source files from historical stage copies, generated artifacts, recovery assets and archived evidence.
8. Inspect recent documentation and evidence for previously observed chrome behavior.
9. Record the correct visual appearance of the Home topbar and native navigation dock as reference baselines.

Create:

```text
docs/performance/01-shell-chrome/BASELINE.md
docs/performance/01-shell-chrome/INVENTORY.md
docs/performance/01-shell-chrome/ARCHITECTURE.md
```

Do not stop after creating these documents. Immediately proceed to implementation.

---

# 5. PHASE 01 — REPOSITORY-WIDE IMPLEMENTATION INVENTORY

Perform a recursive source and configuration audit.

At minimum, investigate these verified repository paths:

## Native shell components

```text
tools/s10plus/a45/nuxel-statusbar.c
tools/s10plus/a45/nuxel-navdock.c
tools/s10plus/a45/nuxel-shell-chrome.sh
tools/s10plus/a45/nuxel-pwa-host.c
tools/s10plus/a45/nuxel-session.sh
tools/s10plus/a45/build-a45.sh
tools/s10plus/a45/gen-navdock-art.py
tools/s10plus/a45/nuxel-security-state-rpc
tools/s10plus/a45/nuxel-security-lock-rpc
tools/s10plus/a59/nuxel-foreign-toplevel.c
tools/s10plus/a68/nuxel-foreign-toplevel.c
```

## Home and WebKit presentation

```text
pwa/nuxel-home/index.html
pwa/nuxel-home/js/app.js
pwa/nuxel-home/js/navigation.js
pwa/nuxel-home/js/status-bar.js
pwa/nuxel-home/js/topbar-machine.js
pwa/nuxel-home/js/immersive.js
pwa/nuxel-home/js/qs.js
pwa/nuxel-home/js/lockscreen.js
pwa/nuxel-home/js/edge-panel-gesture.js
pwa/nuxel-home/css/style.css
pwa/nuxel-home/css/status-bar.css
pwa/nuxel-home/css/lockscreen.css
pwa/nuxel-home/sw.js
pwa/nuxel-common/statusbar-icons.js
```

## Native GTK applications

```text
shell/nuxel-shell/nuxel-dialer/main.c
shell/nuxel-shell/nuxel-messages/main.c
shell/nuxel-shell/nuxel-contacts/main.c
shell/nuxel-shell/nuxel-settings/main.c
shell/nuxel-shell/meson.build
shell/nuxel-shell/build-native-apps.sh
shell/nuxel-home-native/
shell/nuxel-browser-native/
shell/nuxel-camera-native/
```

## Build, packaging and deployment

```text
images/s10plus/build-phone-rootfs-inside-fedora.sh
release/s10plus/gpu/nuxel-session.sh
release/s10plus/gpu/
scripts/nuxel-deploy-live.py
tools/s10plus/a43/package-live.py
tools/s10plus/a45/deploy-phonefix-20261130.sh
tools/s10plus/a45/deploy-uifix-20261130b.sh
tools/pwnage62000/
tools/pwnage90000/
tools/pwnage94000/
tools/s10plus/a67/
services/nuxel-s10/systemd/
services/nuxel-s10/bin/
shell/config/systemd-user/
```

## Configuration and providers

```text
configs/nuxel/statusbar-safezones.json
configs/nuxel/display/statusbar-icons.json
services/nuxel-bridge/src/security_provider.py
```

Search the complete repository for:

```text
nuxel-navdock
nuxel-statusbar
nuxel-shell-chrome
system-navigation
native-nav-present
native-nav-pending
nav-fallback-safe
native-osk
status-bar
statusbar-model
statusbar-json
navdock-state
navdock-json
foreground.state
launcher-app.json
shellbar
GtkHeaderBar
AdwHeaderBar
gtk_window_set_decorated
gtk_window_fullscreen
zwlr_layer_shell_v1_get_layer_surface
set_exclusive_zone
nav-show
nav-hide
```

Identify every component capable of:

- Starting a system bar.
- Drawing a system bar.
- Mapping a Wayland layer surface.
- Creating an alternative navigation strip.
- Reserving top or bottom screen space.
- Handling system navigation.
- Revealing or dismissing Quick Settings.
- Restarting or replacing a chrome process.
- Changing shell visibility.
- Providing a fallback implementation.

Classify every discovered implementation as:

```text
KEEP
CONSOLIDATE
REMOVE_FROM_PRODUCTION
REMOVE_COMPLETELY
DESKTOP_VM_ONLY
HISTORICAL_ONLY
```

Do not assume that a source file is active simply because it exists.

Prove the chain from source to compiled binary to installed path to actual startup entry point.

---

# 6. PHASE 02 — FIX THE KNOWN ROOT CAUSES

The following issues have already been identified through offline inspection of the v0.9.5-beta repository.

Treat them as verified investigation starting points, not an exhaustive list.

## ROOT CAUSE 01 — Two different topbar renderers

The repository currently implements:

```text
Home:
pwa/nuxel-home/js/status-bar.js
pwa/nuxel-home/css/status-bar.css
pwa/nuxel-home/index.html

Native foreground applications:
tools/s10plus/a45/nuxel-statusbar.c
```

The native renderer describes itself as a presentation adapter for the canonical status model generated by Home.

However, sharing a status model does not make two rendering implementations identical.

The native implementation performs its own:

- Cairo rendering.
- Pango font positioning.
- Icon placement.
- Battery rendering.
- Wi-Fi rendering.
- Cellular signal rendering.
- Location rendering.
- Sharing-link rendering.
- Gesture handling.
- Foreground detection.
- Visibility transitions.

It also reads some hardware or provider state independently of the Home model.

Consequently, visual differences, inconsistent icon behavior, stale state and handover timing problems remain possible.

### Required fix

Make `nuxel-statusbar` the sole production handset topbar renderer.

Retain the correct Home visual design.

Separate the Home status data/controller responsibilities from its DOM rendering responsibilities.

The Home controller may continue collecting and publishing canonical status data, but production handset Home must not instantiate a competing visible system bar.

Preserve browser/VM rendering only where explicitly required by those environments.

The handset must use the same actual renderer when Home, Phone, Messages and Contacts are foreground.

## ROOT CAUSE 02 — Legacy DOM navigation fallback

In:

```text
pwa/nuxel-home/js/navigation.js
```

`_resolveNativeDock()` currently reads `navdock-state`, interprets historical readiness and visibility markers, updates CSS ownership classes and schedules a recurring 10-second synchronization interval.

Relevant markers include:

```text
NAV_DOCK_READY
NAV_DOCK_HIDE
native-nav-present
native-nav-pending
nav-fallback-safe
```

In:

```text
pwa/nuxel-home/css/style.css
```

Additional rules suppress the DOM navigation row through the `native-osk` body class.

The existence of a separate suppression rule does not eliminate the redundant ownership mechanism.

There is still code that treats native dock invisibility or a failed status read as a reason to consider the DOM fallback.

### Required fix

Remove runtime ownership switching between native and DOM navigation on the handset.

Production handset mode must be established through an explicit, reliable host capability or session contract.

It must not depend on:

- Asynchronous readiness polling.
- Historical log markers.
- Whether the keyboard is native.
- Whether the native dock is intentionally hidden.
- Temporary FIFO availability.
- Whether the native dock is restarting.

Remove the production handset's DOM navigation synchronization timer.

Where practical, do not instantiate the legacy DOM navigation component at all on handset mode.

A native dock crash must trigger supervised recovery of the native dock, not creation of another navigation implementation.

Explicit desktop/VM compatibility may retain its own browser-only navigation path.

## ROOT CAUSE 03 — Supervisor singleton race

In:

```text
tools/s10plus/a45/nuxel-shell-chrome.sh
```

The supervisor currently uses:

```text
/run/nuxel/shell-chrome.owner
```

The existing approach checks whether a PID file exists, checks the recorded process and then writes its own PID.

This is not an atomic ownership acquisition.

Two concurrent startup attempts could both pass the check before either writes its PID.

### Required fix

Implement genuine atomic singleton ownership.

Prefer a lifetime-held file lock or an equivalently robust mechanism compatible with the target Fedora environment.

Requirements:

- Concurrent supervisor launches cannot both become owners.
- PID reuse cannot grant false ownership.
- Stale PID files cannot permanently block recovery.
- Ownership must be released automatically after process termination.
- Restarting a session must not leave an orphaned supervisor.
- Lock ownership must not be accidentally inherited by children in a way that prevents recovery.
- Diagnostic state must report the actual owner.

Implement equivalent process-level protection in native renderers if needed to guarantee that direct or accidental duplicate starts cannot map duplicate surfaces.

Do not rely exclusively on process-name checks.

## ROOT CAUSE 04 — Duplicate process prevention expires

The current supervisor contains bounded loops resembling:

```sh
for _ in 1 2 3 4 5; do
    pgrep -x nuxel-navdock >/dev/null 2>&1 || break
    sleep 2
done
```

Equivalent logic exists for the statusbar.

After the bounded loop expires, the executable is started anyway.

Therefore this is a delay, not a guaranteed singleton mechanism.

### Required fix

Never start a competing renderer while the current owner remains active.

A timeout must produce a safe recovery action, explicit failure state or continued bounded retry.

It must not authorize duplicate mapping.

Supervision must track the actual renderer process, not merely the background shell function running its restart loop.

Verify parent/child relationships, process groups, shutdown order, ownership, restart behavior and process reaping.

## ROOT CAUSE 05 — Multiple active session startup sources

The repository contains both:

```text
tools/s10plus/a45/nuxel-session.sh
release/s10plus/gpu/nuxel-session.sh
```

These are not identical.

The rootfs builder can install the first session script and subsequently replace it with a GPU release version under certain build conditions.

Both session scripts also contain a degraded direct navdock startup path when the shell chrome supervisor is unavailable.

### Required fix

Establish one authoritative production chrome startup implementation.

Remove duplicated startup logic from active build paths.

If the GPU release session remains separately necessary, it must delegate chrome startup to the same canonical lifecycle implementation.

Do not remove GPU functionality.

Eliminate direct unsupervised renderer startup from the normal production path.

Missing mandatory chrome components must be detected during build and packaging, rather than silently producing incomplete images.

Maintain an explicit and safe runtime degradation policy without introducing duplicate rendering.

## ROOT CAUSE 06 — Deployment can resurrect competing processes

Investigate:

```text
tools/s10plus/a45/deploy-uifix-20261130b.sh
tools/s10plus/a45/deploy-phonefix-20261130.sh
scripts/nuxel-deploy-live.py
```

The UI fix deployment script independently kills chrome binaries and the supervisor, removes the owner file and starts a new supervisor.

This can conflict with existing restart loops and process ownership.

### Required fix

Establish one supported chrome deployment and restart procedure.

Use controlled lifecycle shutdown, verified process termination, artifact replacement and one authoritative restart.

Never remove an ownership file while a legitimate owner may still exist.

Do not indiscriminately kill unrelated processes.

Historical deployment scripts must either delegate to the corrected mechanism or be explicitly classified as unsupported historical tooling and excluded from production upgrade paths.

## ROOT CAUSE 07 — Foreground detection ambiguity

The native statusbar uses:

```text
/run/nuxel/foreground.state
```

It also contains a fallback that invokes:

```text
nuxel-foreign-toplevel list
```

and performs string-based application and window-title matching.

Some decisions are cached for approximately two seconds.

The native navdock independently consumes:

```text
/run/nuxel/foreground.state
/run/nuxel/launcher-app.json
```

The Home application also issues explicit dock show/hide commands.

This produces multiple sources of visibility decisions.

### Required fix

Define one documented foreground interpretation contract.

Distinguish:

- Home.
- Home-hosted PWA application.
- Native application.
- App launching.
- App closing.
- Overview/recents.
- Lock screen.
- Preload.
- Display off.
- Unknown or stale foreground.

Use actual application identity and compositor state rather than fragile title substring matching wherever feasible.

Eliminate competing visibility decisions.

An intentionally hidden renderer must never be treated as an absent renderer.

Do not add another permanent high-frequency polling loop.

## ROOT CAUSE 08 — Inconsistent geometry and visibility policy

The native dialer contains:

```c
#define NUXEL_SHELL_BAR_INSET 44
#define NUXEL_SHELL_DOCK_INSET 68
```

Equivalent safe-area handling exists in related GTK applications.

Meanwhile:

```text
Native statusbar logical height: 36 px
Native navdock logical height: 62 px
Native top gesture strip: 12 px
Native bottom gesture strip: 14 px
```

The gesture input bands are larger than their visible strips.

The native statusbar can reserve an exclusive zone when the compact bar is shown.

The native navdock reserves an exclusive zone when the full dock is shown.

Home additionally uses CSS geometry reservations.

Existing comments do not always match the actual implementation: some GTK application comments describe persistent bars while the current native renderers implement immersive strip behavior.

### Required fix

Establish one chrome geometry contract.

Explicitly define:

- Logical dimensions.
- Visible dimensions.
- Touch input dimensions.
- Compositor exclusive zones.
- Content insets.
- Fullscreen handling.
- Portrait and landscape behavior.
- Scaling behavior.
- Camera cutout safe zones.
- Keyboard interaction.
- Temporary reveal behavior.

Ensure that the same band is not reserved twice.

Do not allow transparent or invisible input surfaces to consume unrelated application touch events.

Replace duplicated hardcoded application insets with shared geometry definitions or a documented common consumer mechanism.

No unnecessary blank bands may remain when immersive chrome is collapsed.

---

# 7. PHASE 03 — CANONICAL TOPBAR IMPLEMENTATION

Consolidate production rendering into:

```text
tools/s10plus/a45/nuxel-statusbar.c
```

Preserve or migrate all existing supported functionality from the correct Home statusbar.

Audit and preserve, where applicable:

- Clock.
- Battery percentage.
- Battery charging state.
- Wi-Fi connection and signal quality.
- Cellular registration and signal quality.
- Mobile data indicators.
- Bluetooth.
- Location.
- Sound mode.
- Notifications.
- USB indicators.
- Hotspot indicators.
- USB tethering.
- Bluetooth tethering.
- Existing privacy and security indicators.
- User-configurable icon visibility.
- Statusbar safe zones.
- Existing fonts.
- Existing Nuxel styling.
- Existing connected, disconnected and unavailable state conventions.

Do not assume the native renderer already covers every Home status icon.

Compare the complete current DOM icon registry against native rendering capability.

Preserve the existing four-stage Wi-Fi and cellular signal behavior.

Preserve the established connected/disconnected colors, including green signal steps and red disconnected crosses where currently specified.

Preserve blue and green sharing-link state conventions.

Use the actual current Home design tokens rather than inventing a replacement theme.

The owner must not see the statusbar change style merely because a different application opens.

## Canonical status model

Investigate the existing contract:

```text
/run/nuxel/statusbar-model.json
```

published through:

```text
NuxelHost.configSet('statusbar-model', ...)
```

Separate model publication from DOM element existence.

For example, the current status model obtains its clock value from the DOM time element. Removing the DOM renderer must not cause the clock value to disappear.

Implement a robust and versioned model contract supporting:

- Validated data types.
- Explicit unknown/unavailable values.
- Atomic publication.
- Coherent snapshots.
- Change detection.
- Appropriate freshness rules.
- Controlled startup behavior.
- Safe handling of invalid or incomplete documents.

Avoid reading and reparsing the entire model separately for every individual icon.

Prefer parsing a coherent snapshot once and reusing it for rendering.

Do not create contradictory independent versions of radio, battery or notification state.

A missing or stale model must not produce falsely connected status indicators.

Avoid repeated writes of unchanged data.

Do not stop required model updates merely because the Home DOM is hidden or a native application is foreground.

If WebKit background throttling prevents reliable status publication, investigate reusing existing native providers rather than adding a second polling stack.

## Quick Settings

Preserve the existing authoritative Quick Settings controller.

Do not create an independent native Quick Settings policy implementation.

The native topbar may forward gesture requests to the existing controller.

Verify:

- First downward pull.
- Compact bar reveal.
- Second downward pull.
- Expanded Quick Settings.
- Extended Quick Settings.
- Upward dismissal.
- Outside dismissal.
- Auto-hide.
- Notification panel behavior.
- Touch ownership.
- Return to the previously active application.

A Quick Settings panel must not be accompanied by a second visible system topbar.

---

# 8. PHASE 04 — PRESERVE THE CORRECT NATIVE NAVDOCK

The authoritative navigation implementation is:

```text
tools/s10plus/a45/nuxel-navdock.c
```

Preserve its existing visual assets and established behavior.

Do not redesign the navigation buttons.

Maintain:

- Back.
- Penguin Home.
- Tabs/Recents.
- Existing short-press behavior.
- Existing long-press behavior.
- Haptic feedback.
- Bottom-edge gesture reveal.
- Auto-retraction.
- Keyboard dismissal gestures.
- Native application navigation.
- PWA application navigation.
- Home restoration.

Remove competing navigation mechanisms from the production handset.

Audit the current reconciliation behavior in:

```text
dock_resolve_startup()
home_foreground()
pwa_app_foreground()
dock_tick()
dock_gesture_reveal()
```

Ensure that stale or contradictory commands cannot produce endless SHOW/STRIP oscillations.

Avoid unnecessary layer-surface destruction and recreation when the desired state has not changed.

Ensure a single button press produces one corresponding navigation action and one intended haptic event.

Maintain the distinction between the Home application shortcut dock and system navigation.

The Home shortcut dock is not the obsolete system navdock and must not be removed accidentally.

---

# 9. PHASE 05 — AUTHORITATIVE VISIBILITY POLICY

Implement and document a deterministic state machine.

Use the following production policy as the target:

| Session state | Native topbar | Native navdock | Legacy system chrome |
|---|---|---|---|
| Boot/preload | Hidden | Hidden | None |
| Locked | Hidden | Hidden | None |
| Lock state unknown | Hidden | Hidden | None |
| Display off | Hidden | Hidden | None |
| Unlocked Home | Standard | Full | None |
| Phone | Same standard topbar | Existing native navigation policy | None |
| Messages | Same standard topbar | Existing native navigation policy | None |
| Contacts | Same standard topbar | Existing native navigation policy | None |
| Ordinary application | Defined per-app policy | Defined per-app policy | None |
| Immersive application | Native gesture strip | Native gesture strip | None |
| Immersive reveal | Native revealed bar | Native revealed dock when requested | None |
| Quick Settings | Native shell-controlled presentation | Context appropriate | None |
| Renderer restarting | Supervised recovery | Supervised recovery | None |

Phone, Messages and Contacts must use the same recognizable system topbar as Home.

Preserve established application-specific immersive exceptions where necessary.

Do not globally disable immersive mode.

Treat locked, unknown, invalid and unavailable security state as fail-closed.

Do not substitute guessed lock values.

Retain dedicated lockscreen indicators when permitted by the existing lockscreen privacy policy.

A lockscreen indicator row is not automatically an obsolete topbar; classify it correctly.

Visibility and readiness must be different concepts.

Process running, surface mapped, first frame committed, visible standard bar and intentionally collapsed strip are distinct states.

---

# 10. PHASE 06 — NATIVE GTK APPLICATION CLEANUP

Investigate the dialer, messages and contacts applications in detail.

The current source already attempts to remove embedded system bars and server-side decorations.

Do not blindly repeat previous changes that are already present.

Verify that the actual compiled and installed applications correspond to current source.

The following obsolete system chrome elements must never return:

```text
nuxel_shell_bar_new
nuxel_messages_shell_bar
nuxel_contacts_shell_bar
shell_clock
shell_wifi
shell_cell
.shellbar
```

Search for equivalent renamed implementations.

Inspect all window construction paths, including:

- Main application windows.
- Secondary windows.
- Incoming call UI.
- Active call UI.
- Dialogs.
- Recents.
- Contact editors.
- Conversation windows.
- Search windows.
- Application reopen paths.

Remove app-level imitations of system chrome.

Retain legitimate application-specific controls, action rows, search fields, conversation headers, call controls and accessibility functionality.

Verify GTK window decorations and fullscreen behavior.

The correct solution is not to remove every GTK header bar across the entire operating system.

Only remove system chrome duplication and unwanted foreign window decoration from affected production application paths.

Preserve ordinary third-party application functionality.

---

# 11. PHASE 07 — PERFORMANCE IMPROVEMENTS DIRECTLY RELATED TO CHROME

This mission is part of Nuxel's performance optimization program.

Architectural simplification must also reduce unnecessary work.

Investigate and eliminate:

- Duplicate chrome rendering.
- Hidden DOM renderer updates.
- Redundant DOM navigation ownership polling.
- Repeated unchanged model publications.
- Repeated model file parsing.
- Unnecessary subprocess creation.
- Redundant foreground queries.
- Repeated layout recalculation.
- Unnecessary surface recreation.
- Excessive render calls.
- Duplicate event subscriptions.
- Duplicate haptic requests.
- Repeated log messages for unchanged state.
- Busy loops caused by FIFO hangup conditions.
- Restart storms.
- Orphaned processes.
- Repeated security-state refresh requests caused solely by competing chrome implementations.

Prefer event-driven updates where existing architecture supports them.

When polling remains necessary, document:

- Why it remains necessary.
- Its interval.
- Its cost.
- Its cancellation behavior.
- Its behavior while locked.
- Its behavior while the display is off.

Separate fast security enforcement from ordinary low-frequency visual updates.

Do not slow down lock enforcement merely to reduce CPU usage.

Do not introduce a high-frequency timer to replace an existing lower-frequency timer without evidence.

Measure idle CPU usage, wakeups and responsiveness rather than assuming improvement.

Do not claim significant performance improvements without measurements.

---

# 12. PHASE 08 — BUILD AND PACKAGING CONSOLIDATION

Trace every production artifact from source through installation.

Verify the correct artifacts are installed at:

```text
/usr/lib/nuxel/nuxel-statusbar
/usr/lib/nuxel/nuxel-navdock
/usr/lib/nuxel/nuxel-shell-chrome.sh
/usr/lib/nuxel/nuxel-session.sh
/usr/lib/nuxel/nuxel-pwa-host
```

Verify the actual foreign-toplevel helper installed by the rootfs builder.

The current rootfs builder references the a59 C implementation; do not accidentally modify only an unused historical a68 implementation.

Audit:

- Fresh rootfs builds.
- GPU-enabled builds.
- Software-rendering fallback builds.
- Development builds.
- Live updates.
- Existing-device upgrades.
- Rollback paths.
- Release manifests.
- Generated binaries.
- File ownership.
- Executable permissions.
- Version markers.
- SHA-256 manifests.

The GPU release directory contains integrity verification requirements. If an authoritative release asset changes, update its integrity manifest through the proper build process.

Never bypass integrity checking.

Generate `navdock-art.h` through its supported generator instead of assuming it already exists in the source checkout.

Both native renderers must compile successfully.

Missing build dependencies must result in explicit failures.

Do not silently skip `nuxel-statusbar` compilation.

Compile the modified native GTK applications where applicable.

Perform target architecture checks.

Verify that deployment does not leave old running processes executing replaced binary inodes.

---

# 13. PHASE 09 — ELIMINATE STALE FRONTEND ASSETS

Inspect:

```text
pwa/nuxel-home/sw.js
pwa/nuxel-home/index.html
pwa/nuxel-home/js/status-bar.js
```

The repository already uses versioned frontend assets and service-worker cache namespaces.

Correctly update the necessary version contracts.

Verify that:

- Old JavaScript is not served after upgrading.
- Old HTML does not recreate legacy navigation.
- Old CSS does not restore obsolete chrome.
- New and old frontend components are not mixed incompatibly.
- Browser cache behavior cannot override handset ownership.
- The active WebKit session receives the new assets.
- The installed source hashes match the deployed manifest.

Do not indiscriminately delete the entire WebKit profile.

Preserve user settings, stored data, security state and unrelated application caches.

Use targeted and version-aware cache invalidation.

---

# 14. PHASE 10 — DIAGNOSTICS AND PROVABLE OWNERSHIP

Implement a lightweight, read-only shell chrome diagnostic command.

Suggested name:

```text
nuxel-chrome-status
```

Integrate with existing diagnostic tooling where possible.

It must report:

- Session mode.
- Supervisor identity.
- Actual topbar PID.
- Actual navdock PID.
- Actual lock watcher PID.
- Number of active instances.
- Renderer version and executable identity.
- Foreground application identity.
- Authoritative lock-state status.
- Topbar presentation mode.
- Navdock presentation mode.
- Mapped surface state.
- Canonical model freshness.
- Chrome geometry.
- Legacy DOM topbar activation status.
- Legacy DOM navigation activation status.
- Last state transition.
- Current error or degraded state.

Consume or improve existing runtime state contracts:

```text
/run/nuxel/shell-chrome.json
/run/nuxel/shell-chrome.owner
/run/nuxel/statusbar-model.json
/run/nuxel-statusbar.state
/run/nuxel-navdock.json
/run/nuxel-navdock.state
/run/nuxel/foreground.state
/run/nuxel/launcher-app.json
/run/nuxel/security/lock-state.json
```

Distinguish wrapper PIDs from actual renderer PIDs.

Support human-readable and JSON output.

Example expected logical result:

```json
{
  "session_mode": "handset",
  "topbar_instances": 1,
  "navdock_instances": 1,
  "supervisor_instances": 1,
  "lock_watch_instances": 1,
  "legacy_dom_topbar_active": false,
  "legacy_dom_navdock_active": false,
  "foreground": "org.nuxel.Phone",
  "lock_state": "unlocked",
  "topbar_mode": "standard",
  "ownership_conflict": false
}
```

This is an illustrative schema, not a fabricated live result.

The diagnostic must derive its result from real observable state.

It must not report PASS simply because an expected executable exists.

Where compositor introspection is available, corroborate mapped surface counts independently of self-reported state files.

---

# 15. PHASE 11 — MANDATORY REGRESSION TESTING

Inspect and run the relevant existing tests, including:

```text
tests/pwnage62000/test_shell_chrome.py
tests/pwnage94000/test_pwnage94000.py
tests/pwnage96000/test_pwnage96000.py
tests/pwnage49000/test_pwnage49000.py
tests/pwnage90000/test_pwnage90000.py
tests/pwnage52000/test_lockscreen_privacy.py
tests/pwnage52000/test_statusbar_icons.py
tests/pwnage52000/test_qs_privacy.py
tests/pwnage110000/test_phone_ui_fixes.py
tests/pwnage110002/test_link_icons.py
pwa/nuxel-home/tests/test-immersive-chrome.js
pwa/nuxel-home/tests/test-status-indicators.js
pwa/nuxel-home/tests/test-qs-indicators.js
pwa/nuxel-home/tests/test-qs-wifi-state.js
pwa/nuxel-home/tests/test-theme-haptics.js
tools/s10plus/a45/test-lockscreen-layout.js
tools/s10plus/a45/test-lockscreen-unlock.js
```

Existing source-contract tests may explicitly require historical implementation details that this mission deliberately supersedes.

Do not preserve defective architecture just to satisfy outdated assertions.

Update affected tests to verify the new architectural contract.

Document every changed expectation.

Never weaken, skip or delete a legitimate security regression test to obtain a passing result.

Create dedicated behavioral tests under:

```text
tests/performance/01-shell-chrome/
```

At minimum implement:

### Ownership tests

- Simultaneous supervisor startup attempts.
- Simultaneous renderer startup attempts.
- Stale owner PID.
- PID reuse.
- Unexpected supervisor termination.
- Unexpected native renderer termination.
- Renderer replacement during upgrade.
- Session restart.
- No orphaned child processes.
- No duplicate Wayland system chrome surfaces.

### State-machine tests

- Initial boot.
- Preloading.
- Locked session.
- Missing lock-state document.
- Invalid lock-state document.
- Authenticated unlock.
- Home foreground.
- Native application foreground.
- PWA application foreground.
- Application switching.
- Overview/recents.
- Immersive reveal.
- Display off/on.
- Keyboard appearance/disappearance.

### Model tests

- Valid canonical status snapshot.
- Missing snapshot.
- Invalid snapshot.
- Stale snapshot.
- Unknown battery level.
- Wi-Fi connected/disconnected.
- Cellular registered/unregistered.
- Signal strength changes.
- Notification changes.
- User icon visibility preferences.
- Sharing-link state changes.
- Unchanged model deduplication.

### Frontend tests

- No legacy DOM navigation instantiation in handset mode.
- No visible legacy DOM topbar in handset mode.
- No legacy navigation ownership polling in handset mode.
- Desktop/VM fallback remains isolated.
- Temporary native renderer absence does not activate legacy chrome.
- Old cached assets cannot restore legacy rendering.

### Geometry tests

- Portrait.
- Landscape.
- Display scaling.
- Safe zones.
- Fullscreen applications.
- Dock revealed.
- Dock collapsed.
- Topbar revealed.
- Topbar collapsed.
- Quick Settings expanded.
- Keyboard visible.
- No duplicate content insets.

### Integration tests

- Phone application opening and closing.
- Messages application opening and closing.
- Contacts application opening and closing.
- Rapid application switching.
- Native and PWA application switching.
- Navigation button actions.
- Haptic event deduplication.
- Quick Settings reveal and dismissal.
- Lockscreen privacy.
- Application crash recovery.
- Chrome crash recovery.

Where possible, use a nested or headless Wayland test environment supporting the required layer-shell protocol.

Tests must exercise behavior, not merely search source files for expected strings.

Record unsupported integration tests separately rather than pretending they passed.

---

# 16. PHASE 12 — OFFLINE PERFORMANCE VALIDATION

Create a reproducible measurement procedure.

Measure the original and modified implementations under equivalent conditions.

Collect where supported:

- Chrome process count.
- Aggregate chrome CPU usage.
- Idle CPU usage.
- Memory usage/PSS.
- Process wakeups.
- Status model updates per minute.
- Foreground helper executions per minute.
- Chrome render operations.
- Surface creation/destruction count.
- Navigation ownership polling frequency.
- Log growth.
- Home-to-application transition latency.
- Application-to-Home transition latency.
- Chrome restart recovery latency.

Use available tooling such as:

```text
ps
pidstat
/proc/<pid>/status
/proc/<pid>/smaps_rollup
perf stat
systemd-cgtop
journalctl
```

Do not install heavyweight monitoring services on the handset.

Diagnostic instrumentation must be lightweight and disabled or appropriately restricted during ordinary operation.

The following structural improvement targets are mandatory:

- Zero legacy handset topbar rendering paths.
- Zero legacy handset navigation rendering paths.
- Zero DOM navigation ownership polling on the handset.
- Zero duplicate chrome processes during stress tests.
- Zero unnecessary renderer restarts during normal application switching.
- Zero persistent competing chrome visibility loops.
- Zero duplicate system navigation actions for one user input.

Secondary performance targets:

- Reduce shell chrome CPU time.
- Reduce redundant wakeups.
- Reduce avoidable filesystem reads.
- Reduce repeated model parsing.
- Reduce unnecessary frontend layout activity.
- Reduce chrome-related log traffic.

Do not invent numerical improvement percentages.

Report measured before/after differences and limitations.

---

# 17. PHASE 13 — SAFE DEPLOYMENT PREPARATION

Prepare an idempotent, mission-specific deployment procedure.

Suggested location:

```text
tools/performance/01-shell-chrome/deploy.sh
tools/performance/01-shell-chrome/rollback.sh
tools/performance/01-shell-chrome/verify.sh
```

The deploy procedure must:

1. Validate the target device.
2. Validate target architecture.
3. Check required binaries and dependencies.
4. Verify artifact hashes.
5. Preserve original affected files.
6. Preserve modes and ownership.
7. Record existing runtime state.
8. Stop chrome through its authoritative lifecycle mechanism.
9. Verify old instances have terminated.
10. Install the complete coherent artifact set.
11. Apply targeted frontend cache migration.
12. Restart the authoritative shell lifecycle.
13. Verify security state.
14. Verify native chrome process uniqueness.
15. Verify successful startup.
16. Produce an installation manifest and verification result.

Use existing supported deployment transport and device access mechanisms.

Do not open new remote access paths.

Do not introduce hardcoded passwords or weaken SSH settings.

Do not restart the modem, audio stack or unrelated services.

Rollback must restore the previous coherent artifact set, not just individual binaries.

Rollback must not modify user data.

If the physical device is unavailable, complete deployment preparation and all possible offline validation.

Do not report deployment success unless deployment actually occurred.

---

# 18. PHASE 14 — PHYSICAL DEVICE VERIFICATION

Once the Samsung Galaxy S10+ is available and deployment is authorized, perform the final validation.

## Test A — Home

Verify:

- Correct Nuxel topbar.
- Correct existing native navdock.
- All expected status icons.
- No duplicate clock.
- No second navigation row.
- No unexpected gaps.
- Correct touch behavior.

## Test B — Phone

Open the Phone application.

Verify:

- The exact same system topbar renderer is used as on Home.
- No alternative clock or status strip.
- No unexpected GTK title strip.
- No duplicate navigation.
- Dial pad remains responsive.
- Phone navigation remains functional.
- Existing telephony functionality is not regressed.

## Test C — Messages

Open Messages.

Verify:

- Identical system topbar appearance.
- No alternative system bar.
- No overlapping controls.
- Correct keyboard behavior.
- Correct navigation.
- Existing SMS functionality remains intact.

## Test D — Contacts

Open Contacts.

Verify:

- Identical system topbar appearance.
- No duplicated navigation.
- Contact action controls remain functional.
- Correct geometry.
- Existing contact functionality remains intact.

## Test E — Application switching stress test

Perform at least 100 transitions across:

```text
Home
Phone
Messages
Contacts
Settings
PWA application
Native application
Recents
Home
```

Collect chrome ownership diagnostics throughout.

There must be no duplicate surfaces, competing processes, incorrect bars or persistent geometry changes.

## Test F — Lock and unlock

Perform at least 20 lock/unlock cycles using the configured authentication method.

Verify:

- No system chrome leakage over the lockscreen.
- No unauthorized navigation.
- Correct restoration after authenticated unlock.
- No legacy fallback activation.
- No regression of existing authentication behavior.

Do not artificially manipulate the authoritative security state.

## Test G — Renderer recovery

Under controlled, authorized conditions:

- Terminate the native statusbar.
- Observe supervised recovery.
- Terminate the native navdock.
- Observe supervised recovery.
- Test accidental duplicate startup.
- Test supervisor recovery.

The old implementation must never return.

Test recovery using safe process-specific signals.

Do not terminate unrelated processes.

## Test H — Reboot

Perform authorized reboot verification.

Confirm:

- Successful normal boot.
- No unexpected recovery/TWRP boot.
- Correct preload behavior.
- No legacy system chrome flash.
- Correct lockscreen.
- Correct topbar and dock after unlock.
- Correct runtime ownership.
- No duplicate processes.

## Test I — Performance

Compare before/after shell chrome resource measurements under identical screen, network and workload conditions.

Record actual device measurements.

## Owner visual acceptance

Present comparable screenshots of:

```text
Home
Phone
Messages
Contacts
Quick Settings
Lockscreen
```

The owner must be able to confirm that the correct native navdock remains unchanged and that the previously observed alternative topbar is gone.

If the owner identifies any remaining wrong bar, duplicate row, incorrect appearance or navigation regression, treat it as a failed acceptance test.

Reinvestigate, fix, rebuild and retest.

Do not declare completion based solely on source inspection when the owner can still reproduce the problem.

---

# 19. DEFINITION OF DONE

Every applicable requirement must pass.

## Architecture gates

- One production handset topbar renderer.
- One production handset navdock renderer.
- One authoritative chrome supervisor.
- Atomic lifecycle ownership.
- No competing direct startup paths.
- No production handset legacy DOM system navigation.
- No production handset legacy DOM topbar.
- No app-specific system bar imitation.
- No uncontrolled runtime fallback.
- No stale deployment path capable of reactivating obsolete chrome.
- Desktop/VM compatibility isolated.
- Shared geometry contract.
- Documented state ownership.

## Functionality gates

- Correct topbar on Home.
- Correct topbar on Phone.
- Correct topbar on Messages.
- Correct topbar on Contacts.
- Correct native navdock.
- Back/Home/Tabs functional.
- Correct gesture behavior.
- Quick Settings functional.
- Notifications functional.
- Correct icon behavior.
- Keyboard functional.
- Lock enforcement preserved.
- Boot functionality preserved.
- LTE, SMS and telephony functionality preserved.

## Engineering gates

- Modified C sources compile.
- Modified GTK applications compile.
- Target architecture verified.
- JavaScript syntax validation passes.
- Shell script syntax validation passes.
- Relevant behavioral tests pass.
- Existing security regressions pass.
- Rootfs packaging validated.
- Upgrade path validated.
- Rollback prepared.
- Diagnostics functional.
- No fabricated evidence.
- All limitations documented.

## Performance gates

- No duplicate chrome rendering.
- No redundant handset DOM ownership polling.
- No duplicate process instances under concurrency testing.
- No renderer restart storms.
- No visibility reconciliation oscillation.
- No avoidable persistent CPU busy loops.
- Measured resource differences reported.

Do not mark a gate PASS without evidence.

---

# 20. REQUIRED DELIVERABLES

Implement the actual source changes in the repository.

Produce:

```text
docs/performance/01-shell-chrome/
├── BASELINE.md
├── INVENTORY.md
├── ARCHITECTURE.md
├── ROOT_CAUSES.md
├── IMPLEMENTATION.md
├── PERFORMANCE.md
├── TEST_RESULTS.md
├── DEVICE_VERIFICATION.md
├── ROLLBACK.md
└── FINAL_REPORT.md
```

Additional deliverables:

```text
tests/performance/01-shell-chrome/
tools/performance/01-shell-chrome/
```

Include:

- Actual implementation changes.
- Complete list of removed legacy components.
- List of retained components and justification.
- Updated build integration.
- Updated deployment integration.
- Regression tests.
- Artifact hashes.
- Before/after architecture.
- Before/after performance evidence.
- Test execution commands.
- Rollback instructions.
- Known remaining limitations.

Update the existing changelog appropriately.

Do not independently create a public release or push changes unless authorized.

---

# 21. FINAL REPORT FORMAT

The final report must include:

## Executive summary

Explain exactly what was wrong and what has changed.

## Root cause disposition

For every identified issue report:

```text
Root cause:
Affected files:
Previous behavior:
Implemented correction:
Validation evidence:
Status:
```

## Removed technical debt

Report:

```text
Legacy renderers removed:
Legacy runtime paths removed:
Polling loops removed:
Redundant launch mechanisms removed:
Duplicated geometry definitions removed:
Obsolete deployment mechanisms retired:
```

## Performance results

Provide a before/after comparison containing actual measurements and clearly identified unavailable measurements.

## Regression results

List every relevant test suite, result and command.

Separate:

```text
PASS
FAIL
BLOCKED
NOT_RUN
```

## Remaining issues

List anything not fixed.

Explain why it remains, whether it requires physical hardware and what action is necessary.

## Final scores

Report separately:

```text
Architectural consolidation: 0–100%
Implementation completion: 0–100%
Offline verification: 0–100%
Physical verification: 0–100%
Performance validation: 0–100%
Regression confidence: 0–100%
Overall mission completion: 0–100%
```

Base scores on documented gates, not intuition.

Do not use a high offline score to conceal missing physical verification.

## Mission status

Use exactly one:

```text
BLOCKED
IMPLEMENTATION_INCOMPLETE
OFFLINE_COMPLETE_DEVICE_VERIFICATION_PENDING
DEVICE_VERIFICATION_FAILED
FULLY_COMPLETE
```

Only use `FULLY_COMPLETE` when required implementation, build, runtime, regression and physical acceptance gates have passed.

---

# 22. AUTONOMOUS EXECUTION REQUIREMENT

You are not being asked to propose a fix.

You are not being asked to generate another implementation plan.

You are being instructed to execute this mission.

Operate according to the following iterative engineering cycle:

```text
Investigate
    ↓
Identify actual root causes
    ↓
Implement corrections
    ↓
Compile
    ↓
Run behavioral tests
    ↓
Identify remaining failures
    ↓
Correct failures
    ↓
Rebuild
    ↓
Retest
    ↓
Prepare coherent deployment
    ↓
Perform authorized device verification
    ↓
Resolve device-specific regressions
    ↓
Final acceptance
```

Continue until all achievable gates pass.

Do not stop after fixing the first duplicate implementation.

Do not stop after adding a CSS suppression rule.

Do not stop because an existing source-contract test passes.

Do not conceal an architectural problem behind another workaround.

Do not mark a task complete when a required build fails.

When blocked by genuinely unavailable hardware, permissions or dependencies, complete every independent offline task before reporting the remaining blocker.

Preserve owner changes throughout the mission.

The desired end result is a cleaner, faster, more deterministic Nuxel shell, not another layer of accumulated technical debt.

**ONE SHELL. ONE TOPBAR. ONE NAVDOCK. ZERO LEGACY COMPETITION.**

Begin implementation immediately.

# END OF MISSION PERF-01
