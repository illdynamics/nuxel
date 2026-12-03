# Nuxel PERF-04 — systemd dependency graph: build, deploy, measure, verify

## Mission and authorization

Execute PERF-04 on the owner's existing Nuxel Samsung Galaxy S10+ (`beyond2lte`, native Fedora-based mobile Linux, vendor 4.14 kernel). The device may advertise a spoofed Windows identity; that is intentional and is not an OS detection failure. Confirm the actual Linux/systemd environment using read-only checks. Use the existing authorized SSH access and the existing device toolchain. This prompt authorizes the scoped userspace change and its verification, not new bootloader, firmware, radio, lock-policy, credential or unrelated service changes. Do not merge the PR yourself.

- Repository: `https://github.com/illdynamics/nuxel`
- Base: `main` at `b337154d92844e7090a8514440cf8d7f8bf359fb`, version `v0.9.13-beta`, merged PERF-03.
- Feature branch: `cs/perf04-systemd-dep-graph`
- Expected initial head: `7f2845204e9fdc2cbeb96b8a8c9c165b59cb6d49`
- Draft PR: https://github.com/illdynamics/nuxel/pull/72
- Target SSH: `root@10.11.12.99`, private key `~wicked/.ssh/wicked_wqn_id_rsa` (path on agent host, not secret contents).
- Existing deployment scripts are in `./scripts`; inspect them. Do not run a broad release deployment for this one-unit diff.

Never print, upload, commit or copy the SSH private key or its contents to the phone. Keep host key verification enabled; use the owner's existing pinned known-host entry. If the device identity/host key changes, do not accept it silently. Do not expose tokens, grant records, credential verifiers, actual PIN, pattern, SIM identifiers, contact/message data, private SSH connection details or full unredacted logs in GitHub evidence. Human enters credentials on the device. Do not automate owner secrets or change/reset credentials to make a test pass.

## 1. Understand and preserve the actual patch

The only runtime file changed in the **final PR diff** is:

```
shell/nuxel-shell/nuxel-permissions/systemd/nuxel-permd.service
```

The permission daemon starts an independent local grant-store HTTP listener. The original source has a circular ordering relationship (prerequisite -> consumer):

```
nuxel-permd.service -> nuxel-portal.service -> nuxel-bridge.service -> nuxel-permd.service
```

The final unit removes only `nuxel-bridge.service` from permd's `After=`. It retains `After=dbus.service`, `Before=nuxel-portal.service`, `Wants=nuxel-bridge.service`, all service settings, the existing owner and security policy, and the original install stanza. `Wants` pulls a unit into a transaction but does not impose ordering. `Type=simple` is not a readiness guarantee; validate actual endpoints, grant/deny behavior and consumers separately.

**Important:** The first commit explored an ABOX timer ordering change. Native `systemd-analyze verify` testing disproved the suspected standard timer/basic target cycle: on systemd 257 the timer target is pulled in, not a mandatory ordering barrier for basic.target. The follow-up commit restores both `nuxel-abox-firmware-reload.{service,timer}` exactly to base. Do not deploy the first commit or change the timer, audio route, trigger schedule, enablement or firmware. Inspect actual Fedora 258 target/drop-in ordering, but do not assume a cycle from a `Wants=` alone.

Offline evidence already obtained:

- 17 deterministic assertions on a scoped 13-unit source model; base one cycle witness, final candidate zero in the modeled scope.
- Native systemd 257.9 projected transaction fixtures (real systemd solver with harmless `/bin/true` stand-ins): original permission case rc=1 (unfixable ordering cycle), patched rc=0. Both unchanged audio timer cases rc=0.
- Exact Git blob hashes checked for 13 base units and the initial candidate blobs. No non-After directive differs in final runtime unit. Full effective target graph and performance remain unverified.

## 2. Checkout and offline acceptance

Work from a clean checkout. Preserve existing dirty/untracked user files; never use force checkout/reset, clean -fdx or force push. If the branch exists locally, use it and fast-forward only after checking no local work would be discarded.

```bash
git status --short
git fetch origin
git switch --track origin/cs/perf04-systemd-dep-graph  # first checkout only
# If already checked out locally: git switch cs/perf04-systemd-dep-graph
# Then git merge --ff-only origin/cs/perf04-systemd-dep-graph if appropriate.
git rev-parse HEAD
git merge-base HEAD origin/main
git diff --check b337154d92844e7090a8514440cf8d7f8bf359fb..HEAD
git diff --stat b337154d92844e7090a8514440cf8d7f8bf359fb..HEAD
git diff b337154d92844e7090a8514440cf8d7f8bf359fb..HEAD -- shell/nuxel-shell/nuxel-permissions/systemd/nuxel-permd.service
```

Expected final diff initially: one unit, `tests/perf04/test_dependency_graph.js`, and `docs/performance/04-systemd-dep-graph/README.md`. Prove both ABOX files are unchanged (`git diff --exit-code <base>..HEAD -- services/nuxel-s10/systemd/nuxel-abox-firmware-reload.service services/nuxel-s10/systemd/nuxel-abox-firmware-reload.timer`). If branch has newer legitimate owner commits, inspect and report rather than reverting them. Do not silently rebase on a new main; preserve the mission boundary.

```bash
node tests/perf04/test_dependency_graph.js
python3 tools/s10plus/a33/verify-service-graph.py
python3 tools/s10plus/a33/tests/test-service-graph.py
python3 tests/perf02/test_lock_state.py
node tests/perf02/test_lock_state.js
node tests/perf03/test_mode_startup.js
python3 tests/v086/test_lock_security.py
```

Run relevant existing lockscreen/pattern/fallback tests (including jsdom suites if dependencies are already available or can be installed from the project's documented lockfiles). Record exact commands and verdicts. Do not weaken existing assertions. The older service graph verifier is useful for ownership/builder rules, but its selected list omits permd and it cannot prove the full installed graph. Any baseline test already failing must be distinguished from a new failure; do not silently claim full green. No C compilation or kernel build is required for the scoped one-unit change; if the full build is required by the project's release gate, run the established build/test process locally/staged without flashing the phone or installing unrelated artifacts. Verify the unit's installation mapping from `scripts/nuxel-deploy-live.py` (`/etc/systemd/system/nuxel-permd.service`) and any current packaging/override path.

## 3. Preflight: phone identity, safety and baseline

On the agent host expand and validate the key path under the `wicked` account, using strict host verification and an existing trusted known-host file. For example in bash:

```bash
KEY=~wicked/.ssh/wicked_wqn_id_rsa
TARGET=root@10.11.12.99
test -r "$KEY" || exit 1
ssh -i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 "$TARGET" 'uname -srmo; cat /etc/os-release; systemd --version | head -n 1; cat /proc/sys/kernel/random/boot_id; uptime'
```

If the installed OS/version or phone differs from the intended known-good checkpoint, stop and investigate. Confirm charging/battery adequate, console/recovery channel available and stable USB/SSH path, backup storage available, no active call or file transfer, and owner available to test unlock and connectivity. Keep existing SIM/network credentials and current pattern + PIN fallback. Do not depend solely on Wi-Fi for recovery if testing Wi-Fi.

TWRP is a recovery path, not a passing boot. If the phone reboots into TWRP, report FAIL, restore the previous userspace state by the established recovery method if safe, and stop further candidate reboot attempts. Never flash or change BOOT/DTB/DTBO/RADIO/EFS, partition layout or firmware; do not attempt destructive recovery. Do not remove `/run/nuxel`, modify lock-state JSON, set `locked:false`, alter credentials, or restart authentication services just to get through the lockscreen.

### Effective dependency graph, not just repository files

Capture before modification (keep evidence private/redacted):

```
systemctl --failed --no-pager
systemctl is-system-running
systemctl list-units --all --no-pager
systemctl list-unit-files --no-pager
systemctl list-jobs --no-pager
systemctl list-timers --all --no-pager
systemctl get-default
systemctl cat nuxel-permd.service nuxel-portal.service nuxel-bridge.service
systemctl cat basic.target timers.target nuxel-abox-firmware-reload.timer nuxel-abox-firmware-reload.service
systemctl show -p FragmentPath -p DropInPaths -p UnitFileState -p LoadState -p ActiveState -p SubState -p After -p Before -p Wants -p Requires -p Requisite -p BindsTo -p PartOf -p Conflicts -p DefaultDependencies nuxel-permd.service nuxel-portal.service nuxel-bridge.service nuxel-http-bridge.service nuxel-web.service nuxel-wayland.service nuxel-wl-fb.service basic.target timers.target
systemctl list-dependencies --all multi-user.target
systemctl list-dependencies --reverse nuxel-permd.service
systemd-analyze time
systemd-analyze blame
systemd-analyze critical-chain multi-user.target nuxel-wayland.service nuxel-wl-fb.service nuxel-bridge.service nuxel-permd.service nuxel-http-bridge.service nuxel-radiod.service
systemd-analyze dot --order
systemd-analyze dot --require
systemd-analyze plot
```

Redirect graph/plot outputs to distinct files (DOT/SVG). If a command is unsupported, record it; use systemctl show and boot journal monotonic times as fallback. Capture actual effective unit definitions and drop-ins for all Nuxel units, plus essential package units, target/job relationships, socket/path/timer activations, masks, generator-produced units and condition results. Treat expected inactive, disabled, skipped/conditioned, timer-triggered and oneshot-completed states differently from actual failures. Do not turn optional services on for a green dashboard. Record service status across boot and after steady state. Journal logs can contain personal data; capture only relevant redacted evidence (no full raw unredacted journal committed). Search boot log for ordering cycle, deleted job, failed dependency, timeout, restart loops and start-limit events. Distinguish preexisting defects.

Run **read-only** `systemd-analyze verify` on effective unit paths including permd/portal/bridge and the intended boot target, as supported by actual version. Record output and return codes; baseline may already report unrelated failures or drop jobs. Native transaction verification on the real device is required, not just the 13-unit fixture. If baseline effective permd is already cycle-free due to a local hotfix, report the difference and do not claim a new boot-speed benefit. If installed unit differs outside the target After line/comments, do not overwrite local changes; inspect and preserve them, and reconcile a surgical source-compatible change only if justified. If absent or not part of a boot transaction, do NOT install/enable it or activate optional audio timers to manufacture a benefit. Report no demonstrated boot impact in that case.

### Baseline performance measurements

Collect ideally 3 comparable cold boots of current known-good baseline and 3 of candidate, only if owner approves reboot window and the recovery path is available. If earlier trustworthy logs from identical baseline exist, use them and clearly label their provenance. Do not run endless reboots. Keep power, cable, radio state, SIM, Wi-Fi association conditions, lock method, boot mode, cache policy and measurement window as comparable as possible; do not clear caches or logs. Record boot ID, date, git/deployment manifest, kernel/userspace timestamps, time to graphical lockscreen, first responsive lockhead, first correct pattern panel, unlock completion, native launcher readiness, HTTP bridge readiness, permission daemon/portal/bridge readiness, network registration/data readiness, multi-user.target time and settled failure list. `systemd-analyze blame` is not a critical path and `Type=simple` timestamps are not actual application readiness. Record both. Owner stopwatch/video with no credentials recorded may supplement monotonic journal markers. Report min/median/max for comparable boots, absolute and percent delta, and any variation. Never fabricate or round an unmeasured improvement into success.

If baseline physical functions are already broken, document and stop unsafe comparisons; do not silently repair unrelated stages.

## 4. Build/stage and deploy only the one unit

**No blanket deploy.** `scripts/nuxel-deploy-live.py` may alter permissions even during its nominal dry-run, and its general installer can retire legacy files, enable/start audio/firewall/permd/hotspot services or restart other components even with `--no-restart`. These are outside this mission. Do not run broad `--apply`, broad `--dry-run`, package reinstall, `dnf upgrade`, or restart D-Bus/network/audio/Wayland merely to install this unit. Use the script's verified mapping and a narrow transaction. No new drop-in layered on top of the original ordering: systemd ordering lists cannot simply be reset with a drop-in; replace the canonical source file only after comparison. If a separate existing drop-in is the actual cause, capture it and stop for review before changing local policy. Do not edit `/usr/lib/systemd/system` vendor units if the intended source path is not actually used.

1. Identify `systemctl show -p FragmentPath --value nuxel-permd.service` and drop-ins, confirm the normal mapping is `/etc/systemd/system/nuxel-permd.service` and that the file is a regular non-symlink file. If it is not, inspect actual installation mechanism and do not proceed blindly.
2. Record pre-change source/target SHA-256, mode, owner/group, SELinux context if active, ACL/xattrs if present; verify expected baseline semantics and enablement. Save original file with `cp -a` in a unique protected on-device rollback directory (e.g. `/var/lib/nuxel/live-deploy/perf04-<UTC stamp>/`); also save a second copy off-device privately. Capture actual enabled state and existing unit/drop-in paths without modifying symlinks. Prepare exact reversal steps before writing. Verify backup hash against original.
3. Prepare candidate from the exact branch file, compute local SHA-256. Transfer only candidate unit to a unique protected staging directory on phone over verified SSH (e.g. `scp` with the same key/options or pipe through ssh to a unique `mktemp` path). Verify remote hash equals local. Do not use global temp filename or overwrite existing file blindly. Run `systemd-analyze verify` with an isolated staged candidate and current dependencies as feasible; record baseline vs candidate differences.
4. Install atomically into the verified canonical path: create a temp file on the same filesystem, copy original attributes with `cp -a` then replace its contents with staged candidate, verify SHA-256 and expected attributes, and `mv -T` into place (no symlink target traversal). Retain correct SELinux context using existing supported tools if necessary; never disable SELinux. Only target this unit. Confirm no other unit file changed; preserve enablement exactly. Verify installed bytes equal candidate. Record transaction with file path, hashes, times, original mode and backup location (private).
5. Run `systemctl daemon-reload` (not daemon-reexec). This loads definitions without restarting all services. Verify effective `After/Before/Wants`, the new unit fragment and full graph, `list-jobs`, `--failed`, active service state and SSH. No `reset-failed` to hide failure. No manual restart of permd/bridge/portal while an owner action is in progress; permd uses a shared runtime directory and unnecessary stops/restarts are dangerous. If validation detects a new error, rollback before reboot.
6. With owner available, reboot normally once for first candidate boot, observe SSH reconnection, real physical display and correct lockscreen, then proceed with acceptance and remaining comparable boots if safe. Do not clear the security state manually, force unlock, or enable/disable services to get past a failing dependency. If the unit is only activated on demand, validate under its normal supported trigger rather than changing enablement.

## 5. Acceptance checklist (human verification required)

### System and dependencies

- All services that ran on baseline still run or reach the same legitimate successful/conditioned lifecycle. No new failed units, deleted boot jobs, ordering-cycle diagnostics, unresolved dependencies, restart storms, wait-online regression, missing D-Bus owner, missing sockets, broken hotplug/console or recovery. Account for legitimate oneshot `inactive (dead)`, skipped hardware conditions and owner-disabled radio/services; not everything should be active.
- Confirm permd, portal, notification hub, bridge and HTTP bridge are functional. Check `busctl`/actual local endpoints with existing authorized read-only clients. No authorization bypass or tokens in logs. Exercise normal permission request, owner consent deny, owner consent allow, persistence and revocation on a safe test app with owner consent; restore that app's original grant choice and verify unauthorized app is denied. No broadening filesystem permissions. Validate Vault and Authenticator normal functionality without exposing secrets. Confirm permd's listening state, process/account, grant store access and service status. Do not assume service-start ordering is endpoint readiness.
- Effective graph must show the reverse `After=nuxel-bridge.service` gone, the preserved portal and bridge dependencies, existing ABOX timer declarations unchanged, no newly added `After=timers.target` assumption. Check actual Fedora graph for unrelated problems; report them for later explicit missions, not silently edit. Capture graph before/after and compare.

### Lockscreen, GUI and PERF-01/02/03 regression gates

- Cold boot must start genuinely locked, never briefly show unlocked desktop or wrong PIN keypad. First visible credential panel must be pattern (owner's current method); test early lockhead gesture with bridge readiness, then normal gesture. Verify wrong pattern rejected, correct pattern unlocks, deliberate PIN fallback stays selected while entering digits even across refresh, wrong PIN rejected and correct PIN accepted. Do not consume too many attempts or trigger lockout; owner enters credentials directly, never ask agent to log them. Test cancel fallback returns to pattern, screen off/on, power-button lock, warm Home reload/navdock restart if safe and already supported, and repeated lock/unlock. Confirm no stale locked state prevents Phone app, and actual locked state prevents unauthorized app launch.
- PIN-only, swipe, fingerprint + PIN fallback: use disposable fixtures/isolated test environment or a separate owner-approved reversible Settings test with confirmed ability to restore current pattern/PIN. Do not change daily credentials or enrollment just to tick boxes. If fingerprint matching not available on this hardware, report hardware test NOT AVAILABLE and verify working PIN fallback without claiming biometric success. Leave the real phone in original pattern + PIN fallback mode.
- Check correct native topbar/navdock, icon updates, Quick Settings, Home, native/PWA/Flatpak app launches, Phone/Messages/Contacts, statusbar clock/battery, touch, rotation as baseline-supported, brightness, wake, physical buttons, notifications and consent. No duplicate chrome, no extra overlay or hide workaround. Confirm fallback framebuffer only on genuine failure; do not deliberately induce a dangerous display failure on daily device.

### Networking, telecom and audio

- Preserve Wi-Fi state and association/reconnect, DHCP, routing, DNS, HTTP/HTTPS, airplane mode behavior if owner-approved, LTE registration/data and return to normal networking. Check actual modem/radiod/NetworkManager state and real data transfers over Wi-Fi and LTE independently (avoid changing default routes by hand). Verify SMS inbound/outbound with owner-approved test recipient, outgoing/incoming call with a safe authorized number (1200 only if owner confirms suitable), speaker/microphone/earpiece audio, hangup and no new call drop/jitter vs baseline. Confirm headset/USB audio/Bluetooth/hotspot/tethering/SSH where already supported and safe, not by altering persistent radio defaults or disrupting recovery. Test device's existing boot sound/audio route at normal time, do not manually run ABOX reload. Confirm firewall/permission policy unchanged. Do not access private messages/contacts beyond minimal test metadata.
- No new crashes, missing UI, broken connectivity, audio route regressions or credential failures. Stop on any regression; rollback promptly.

## 6. Rollback and stop conditions

If `verify` or actual graph fails, service loses permission/consent capability, boot fails, UI/lockscreen breaks, network or audio regresses, restore exact original unit atomically from the protected backup, verify hash and attributes, run daemon-reload, and only if needed reboot normally with owner/recovery present. Confirm original enablement and existing drop-ins unchanged. Do not overwrite credentials or lock state, remove service files, force-enable units, edit kernel/firmware, or use blind resets. If phone is unavailable, use owner's established recovery path and report actual failure; never count a TWRP boot as success. If no justified source change or live equivalence already proven, do not force deployment. If the patch triggers an unexpected race or permission failure, investigate with logs, fix within PERF-04 scope only, retest offline first, and re-deploy only after safe rollback/preflight; otherwise stop with blocker and leave PR draft. Do not keep looping dangerous reboots.

## 7. Final evidence and branch discipline

Write a concise redacted report under `docs/performance/04-systemd-dep-graph/` (no credentials, SSH paths/addresses, personal data or raw token-bearing logs). Include exact base/head SHA, systemd version, source/installed graph discrepancies, boot IDs privately, unit hashes, before/after cycle/verify results, expected-vs-actual service inventory, functional acceptance table with PASS/FAIL/NOT TESTED/NOT AVAILABLE, rollback verification and timing table (3 comparable baseline and 3 candidate boots where safe). Explain any unsupported tests or baseline defects. Include explicit `boot improvement measured / not measured / no measurable difference`, not guessed seconds. A cleaner source graph is useful even with no measurable boot gain. If permd isn't activated on target, state no demonstrated boot impact. No changes to later PERF-05/06 scopes (modem initialization, broader parallel boot) or other features.

Commit only scoped fixes/tests and redacted acceptance report to `cs/perf04-systemd-dep-graph`, push normal fast-forward to existing remote, update PR #72 with evidence and limitations. Do not change main, release tags, version or merge; owner merges. Mark ready for review only after full safe handset acceptance. Otherwise leave draft and explain exact blockers. Do not treat syntax, fixture, `systemctl is-active` alone or lack of CI runs as proof of end-to-end success.
