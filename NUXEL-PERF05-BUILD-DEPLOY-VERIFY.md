# Nuxel PERF-05 — Earlier mobile networking: build, deploy, benchmark, verify

## Mission and authorization

Execute PERF-05 on the owner's existing Nuxel Samsung Galaxy S10+ (`beyond2lte`, native Fedora mobile Linux, vendor 4.14 kernel). The device may advertise a spoofed Windows identity. Ignore that advertisement; establish actual OS identity using read-only Linux checks. You are authorized to build and deploy the scoped radio-daemon userspace change, perform normal owner-approved reboots and test existing functions. You are NOT authorized to alter firmware, protected partitions, modem boot manifests, radio policy, credentials, security controls or unrelated services. Never merge the PR yourself.

- Repository: https://github.com/illdynamics/nuxel
- Base: `0428a1d25f71044ad8ff154abb1a94f4f7da9880` (main, PERF-04 merged, v0.9.14-beta).
- Branch: `cs/perf05-earlier-mobile-networking`
- Initial candidate: `dd0721eb2b4e12e64823c2c5637753c0f731b4a2`
- Draft PR: https://github.com/illdynamics/nuxel/pull/73
- SSH: `root@10.11.12.99`, key `~wicked/.ssh/wicked_wqn_id_rsa` on agent host.
- Deployment tools: `./scripts`; inspect actual mappings and current installed deployment manifest. The phone has a native build toolchain.
- Source directory: `tools/s10plus/s5000ap-05/`.

Never print, upload, commit or transfer the private key. Use pinned host key verification; do not silently accept a changed identity. Keep raw logs, IMS/SIM identifiers, carrier provisioning, auth materials, IP/route details, phone numbers, contacts, message content, grant records, Wi-Fi credentials and SSH connection details out of GitHub. All human credentials are entered by the owner on the handset. Do not change the pattern, PIN or SIM lock settings to make tests pass. No device action without a known safe recovery path.

## 1. Understand the exact candidate

The PR changes only `src/radiod.c`, adds `src/status_boot_poll.h`, a standalone test `tests/test_status_boot_poll.c` and `docs/performance/05-earlier-mobile-networking/README.md`. No systemd unit or drop-in is changed. The single runtime deployment artifact is the rebuilt `nuxel-radiod` binary; the header is compiled into it. No kernel rebuild, firmware flash or general rootfs deployment is required.

Existing 11-query read-only status sweep: 1 s between successful queries, 60 s on wrap, 5 s after a failed write. PERF-05 retains all the existing TX/CP/FMT/idle-or-unready/mobile-stop gates, query sequence, response semantics, and failure backoff. On daemon startup, only if persisted/authorized mobile data is armed and write permission is already present, allow at most three 5 s wrap delays, within a 60 s monotonic decision window. A genuine ready SIM, mobile-data disable, expiry or exhausted budget permanently disarms the fast path for that process; it never re-arms on CP flap or user action. A delay scheduled before a gate closes can still expire later; no additional fast delay may be scheduled after closure. A new process starts its own bounded window. The diagnostic event `startup_sim_recheck_scheduled` is a timing marker only, NOT proof of SIM/LTE readiness.

Idealized sweep starts (all writes successful, no competing FSM and no SIM-ready indication) are 0, 15, 30 and 45 s rather than 0 and 70 s; the 55 s reduction applies to the scheduled inter-sweep idle time, not guaranteed LTE registration time. No direct improvement is expected for the previous ~74 s total systemd time, whose critical chain is ABOX keepawake (~53.8 s). Do not alter ABOX/audio/GUI to inflate PERF-05. The known Wayland/session-bus startup ordering and production CP/NetworkManager/resolved dependencies are intentionally preserved. Do not remove an ordering edge without separately proving that every dependent service remains functional; this PR does not authorize an unmeasured CP boot reorder.

## 2. Checkout, verify scope and build offline

Preserve dirty/untracked owner files; use a clean isolated checkout or worktree. No `reset --hard`, `clean -fdx`, force push, or branch overwrite. Do not rebase silently. If newer legitimate branch commits exist, reconcile and report rather than discarding them.

```bash
git status --short
git fetch origin
git switch --track origin/cs/perf05-earlier-mobile-networking  # first checkout only
# If already present: git switch cs/perf05-earlier-mobile-networking
# Fast-forward only after checking no local work would be discarded.
git rev-parse HEAD
git merge-base HEAD origin/main
BASE=0428a1d25f71044ad8ff154abb1a94f4f7da9880
git diff --check "$BASE"..HEAD
git diff --stat "$BASE"..HEAD
git diff "$BASE"..HEAD -- tools/s10plus/s5000ap-05/src/radiod.c
```

Confirm the initial expected four-file diff; no systemd, firewall, APN, attach, D-Bus policy, Wi-Fi, GUI, lock state, media cadence, call/SMS/IMS, SIPC or kernel changes. Confirm new helper and test blob IDs `4f124040edb10fabfd0189f07ed2863e87087702` and `b0274e86fb6530fa6b2016ac3cdde21359f9adc3` respectively. The standalone policy test previously passed with strict warnings/pedantic and UBSan, but the full native daemon build was not executed in the previous environment. Repeat all checks.

```bash
d=tools/s10plus/s5000ap-05
tmp=$(mktemp -d)
cc -std=c11 -Wall -Wextra -Werror -pedantic -I"$d/src" \
   "$d/tests/test_status_boot_poll.c" -o "$tmp/test-status-boot-poll"
"$tmp/test-status-boot-poll"
cc -std=c11 -Wall -Wextra -Werror -fsanitize=undefined -I"$d/src" \
   "$d/tests/test_status_boot_poll.c" -o "$tmp/test-status-boot-poll-ubsan"
"$tmp/test-status-boot-poll-ubsan"
node tests/perf04/test_dependency_graph.js
python3 tests/perf02/test_lock_state.py
node tests/perf02/test_lock_state.js
node tests/perf03/test_mode_startup.js
python3 tests/v086/test_lock_security.py
```

Use the isolated worktree (not the live installed tree) for `tools/s10plus/s5000ap-05/build.sh`. Read its source before executing; run only its host/fixture tests, not device commands. This builds and runs the SIPC5/RFS, data/session, mobile-data, IMS registration/PDN/security/SMS/VoLTE, call, audio and fuzz tests. Re-run any required tests that are not included. Capture compiler and test return codes and distinguish pre-existing baseline failures by testing the matching base. Never weaken a test or rely on prebuilt tracked test binaries. Keep build artifacts out of Git. Run other existing networking, firewall, radio-client and lock regressions as applicable; legacy graph verifier console-ownership issue was a known pre-existing PERF-04 finding, not a reason to ignore new failures.

Build the candidate on the phone or a matching native environment using `tools/s10plus/s5000ap-05/build-radiod.sh`, in a separate clean staging directory, after confirming the deployed known-good binary's provenance. The canonical script mirrors the on-device `/root/nx-radio-build/build_tel05.sh` command; inspect both, verify source/build flags match the production binary, and preserve ALSA, Pulse, AMR NB/WB, and existing feature options. `build-radiod.sh` prints `build rc=...` but its final `ls` can mask a failed compiler; require actual gcc status 0, a newly built nonempty candidate file, correct aarch64 architecture, expected shared-library dependencies and no missing runtime libraries. A stubbed codec or missing Pulse backend is a failure, even if compilation succeeds. Do not install dependencies or upgrade packages unnecessarily. Do not use the installation script to build because it changes files, D-Bus policy and service enablement.

Build base and candidate with identical confirmed flags/toolchain in isolated directories if practical. Compare actual installed baseline to the owner-known source and prior deployment receipts, not only to a freshly rebuilt baseline hash (which may differ due to reproducibility). If the installed daemon contains untracked or newer functional fixes, stop rather than overwrite them. Reconcile only the narrow PERF-05 change onto the exact known-good source and update the feature branch with reviewable evidence if necessary. Do not deploy a stale repo daemon over a working native telecom stack.

## 3. Read-only preflight and baseline evidence

```bash
KEY=~wicked/.ssh/wicked_wqn_id_rsa
TARGET=root@10.11.12.99
test -r "$KEY" || exit 1
ssh -i "$KEY" -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 "$TARGET" \
  'uname -srmo; cat /etc/os-release; systemd --version | head -n 1; cat /proc/sys/kernel/random/boot_id; uptime'
```

Confirm correct actual OS/hardware and known-good checkpoint, charging, recovery/console and stable USB/SSH access independent of Wi-Fi/LTE, free disk space, no active calls/transfers and owner available. TWRP means FAIL, not successful boot. Do not flash BOOT, DTB, DTBO, RADIO, EFS or other partitions; do not manually boot, reset or power-cycle CP, issue raw modem commands, edit APN, routes, resolver, credentials, radio preferences or locks. Normal approved reboot is sufficient. Keep baseline service enablement and existing drop-ins untouched.

Identify exact production `nuxel-radiod.service` FragmentPath, DropInPaths, ExecStart, executable real path/hash, service account, effective command flags and dependency properties. Reconcile the separate production CP startup dependency mentioned in the tracked radiod unit comment; inspect actual installed unit/script and read-only boot logs. Do NOT infer CP ONLINE merely from node presence. Determine actual NetworkManager/ModemManager ownership (the native Shannon path may intentionally show no MM modem), resolved/CLAT/compatibility services, firewall and Wi-Fi seed. Record installed binary provenance and effective startup policy without dumping private environment variables. Any unexplained differences from expected source must block deployment until reconciled.

Useful read-only checks, run on the handset and retain privately:

```bash
systemctl is-system-running
systemctl --failed --no-pager
systemctl list-jobs --no-pager
systemctl list-units --all --no-pager
systemctl list-unit-files --no-pager
systemctl cat nuxel-radiod.service nuxel-radio-bridge.service nuxel-incoming-call-watch.service
systemctl show -p FragmentPath -p DropInPaths -p UnitFileState -p ActiveState -p SubState -p After -p Before -p Requires -p Wants -p MainPID nuxel-radiod.service
systemd-analyze time
systemd-analyze blame
systemd-analyze critical-chain multi-user.target nuxel-radiod.service nuxel-wayland.service NetworkManager.service
systemd-analyze verify nuxel-radiod.service nuxel-radio-bridge.service nuxel-incoming-call-watch.service multi-user.target
journalctl -b -u nuxel-radiod.service -o short-monotonic --no-pager
```

Record unsupported commands, expected inactive oneshots and conditions separately from failures. Inspect the complete effective target graph, boot journal ordering cycles/deleted jobs, timeouts, restart loops and device readiness. `Type=simple`/`systemctl is-active` are not readiness evidence. Do not publish raw journals, unit environment, identifiers or private addresses. Read-only use of existing approved Radio1 status clients and owner-approved test endpoints is sufficient; do not invoke modem write methods for diagnostics.

### Baseline performance

Where safe and owner-approved, capture three comparable normal cold boots before candidate installation and three after. If earlier reliable baseline boots from the exact installed version exist, label their provenance. Do not clear caches, logs, subscriber state or radio data. Keep SIM, carrier, location/signal, power, USB, Wi-Fi, mobile-data policy, lock mode and test procedure as consistent as possible. Separate bootloader-to-screen elapsed time, kernel/userspace systemd time, and time to actual functional readiness. A monotonic journal timeline is preferred; human stopwatch/video can supplement without recording credentials. Record each boot ID privately and redact final evidence.

Record from common origin (kernel boot monotonic), with a separate radiod-start-relative column:

- CP ONLINE and production boot service completion, radiod startup/first FMT/RFS readiness.
- First real SIM status response, first *genuine* SIM ready, all relevant sweep starts and `startup_sim_recheck_scheduled` events.
- PS/carrier registration, active PDP + configured native link, working LTE route + DNS + HTTPS using cellular independently of Wi-Fi.
- Authoritative IMS registration, Radio1 session/system bus and bridge readiness; Phone/Messages functional readiness; incoming-call watcher and audio path.
- First interactive correct pattern lockscreen, user unlock, Home readiness, Wi-Fi association/IP/DNS, `multi-user.target`, total boot and failed services.

Distinguish a modem indication from host bearer availability and actual internet. If SIM is ready at first query on all baseline boots, record that PERF-05 may have no measurable normal-boot effect. Do not force a SIM failure, inject fake status, reset the modem, or deliberately break live radio to prove a speedup. Negative cases may be exercised safely in host fixtures; physical absent/locked SIM checks only with owner approval and a clean reversible test plan. If live baseline is broken, document and stop unsafe comparisons rather than fixing unrelated functions.

## 4. Scoped binary deployment

**Only replace the existing production radio daemon binary after verifying baseline provenance and candidate native build.** The expected path from the tracked unit is `/usr/libexec/nuxel/nuxel-radiod`; confirm the actual effective ExecStart (drop-ins can override it). `scripts/nuxel-deploy-live.py` does not provide a general safe mapping for this daemon and can have unrelated side effects; `install.sh` and `install-native-data.sh` replace additional binaries/configs and change services. Do not run these broad installers, general deploy, `dnf upgrade`, or release/rootfs flash for this patch. No new systemd drop-in; no enable/disable, no NetworkManager/D-Bus/Wayland restart.

1. Verify actual regular non-symlink target, active executable identity, installed SHA-256, owner/group, mode, SELinux context if enabled, capabilities/ACL/xattrs if present. If symlink, package ownership or installed layout differs, reconcile safely first; never blindly overwrite. Verify existing service/CP/data-policy unit hashes and drop-in inventory. Capture an exact protected backup with `cp -a` under a unique owner-only directory, e.g. `/var/lib/nuxel/live-deploy/perf05-<UTC stamp>/`; independently preserve a private off-device copy. Verify backup SHA-256 and metadata before modification. Prepare exact reversal before writing. Do not include backup or raw data in Git.
2. Stage the trusted candidate with unique names, compare local/staged SHA-256, check architecture/dependencies/flags and exact target path. No execution of the daemon alongside the live instance (exclusive FMT/RFS ownership). Do not run the candidate against real modem endpoints before the normal reboot.
3. Install atomically on the same filesystem: create a temporary file in target directory with attributes copied from original, write candidate bytes, verify expected mode/owner/hash/context and any executable capabilities, then `mv -T` into the verified regular-file target. Ensure correct SELinux context without weakening policy. Recheck installed SHA-256 and protected unit/drop-in hashes. Do not restart the currently working radio daemon in the middle of a call or change its service activation. Since unit definitions are unchanged, `daemon-reload` is not required for this binary-only change.
4. After confirming recovery access and owner readiness, perform one normal approved reboot. Observe SSH reconnect, actual Nuxel boot, correct pattern lockscreen, existing services, CP/Radio1/IMS/data readiness. If first candidate boot fails or shows any regression, rollback immediately. Otherwise proceed with remaining comparable boots where safe.

If at any point production dependencies/source do not match or the safe backup cannot be verified, stop before altering the device. Never overwrite local unrelated fixes.

## 5. Physical acceptance gates

Every baseline-working function must remain working. Do not claim a gate passed on the basis of service status alone. Use explicit PASS / FAIL / NOT TESTED / NOT AVAILABLE and owner verification as needed.

### Cellular, Wi-Fi and security

- Native CP startup/ONLINE, FMT/RFS service and Radio1 names, truthful SIM state, registration and actual LTE data. Verify native cellular IP, route/DNS and HTTPS through the cellular interface with Wi-Fi off only when USB/console management is available and owner approves. Restore original radio and Wi-Fi state. Validate Wi-Fi independently (association, DHCP, routing, DNS, HTTP/HTTPS, reconnect, saved credentials unchanged). Preserve existing resolved, CLAT, NetworkManager/ModemManager policy and nftables/console/firewall enforcement.
- Verify mobile data OFF persists across normal boot, does not automatically attach because of PERF-05, and re-enabling via normal Settings works. Verify radio/airplane state and persistence through owner-approved normal controls. If checking OFF on a separate boot, record it separately from timing comparisons. In a fresh daemon process that starts with data disabled, no fast marker; after genuine readiness/disable or exhausted budget no additional fast marker in that process. Existing Wi-Fi/USB tethering/hotspot/Bluetooth where baseline-supported must work; avoid changing recovery route. No guessed SIM state or fabricated registration.
- Send and receive actual SMS using consenting recipient; confirm no duplication/missing notification. Incoming and outgoing calls, hangup, ring, IMS registration, full-duplex audio, speaker/earpiece/microphone and existing headset routes. Use owner-approved service number such as 1200 only if confirmed suitable; no emergency numbers. Owner verifies audio quality, no jitter/glitches/new drops. Test early postboot phone/SMS readiness and again after settling. Test call handling while genuinely locked as supported; never bypass lock policy. Verify permissions, grant deny/allow and normal user consent without exposing private data.
- Do not use raw SIPC writes, force radio activation, reset CP, alter attach parameters or bypass firewall/security to fix a test. Keep any unrelated bug as a separate report.

### Lockscreen, GUI and services

- Cold boot must remain genuinely locked and show pattern first, with no transient PIN-only panel or exposed desktop. Test wrong pattern rejected, correct pattern unlocks, explicit PIN fallback remains chosen while entering, wrong PIN rejected and correct PIN accepted. Owner enters credentials, no logging or programmatic entry. Avoid lockout. Test cancel fallback, screen off/on, power-button lock, normal repeated lock/unlock. Ensure Phone app not blocked by stale locked flag after unlock, and true locked state prevents unauthorized app launch.
- Other supported unlock methods (PIN-only/swipe/fingerprint + PIN fallback) must be tested with existing disposable fixture tests or separately authorized reversible Settings session, only if safe to restore the owner's current pattern/PIN mode. Report unavailable hardware or untested modes honestly. Do not change credentials simply to tick boxes.
- Correct native topbar/navdock, no duplicate chrome; Home, Quick Settings, app launching, Phone/Messages/Contacts, statusbar, notifications, touch, display, brightness, wake, buttons and rotation as baseline-supported. Verify Vault/Authenticator and permd/portal/bridge normal behavior without leaking data. No change to PERF-01/02/03/04 contracts.
- Compare service inventories against baseline, no newly failed units, deleted boot jobs, ordering-cycle diagnostics, unresolved dependencies, start-limit events, restart storms, SSH or console regression. Keep expected inactive/conditioned/oneshot services as such. Verify ABOX, audio timers and services unchanged and working; do not artificially alter them or broaden into PERF-06.

## 6. Rollback and stop criteria

For new failure, missing functional LTE/IMS/voice/SMS/Wi-Fi, security regression, audio defect, lockscreen or GUI problem, missing services, binary mismatch, or unsafe/unexplained behavior: stop, atomically restore the exact original binary with attributes, verify its hash and installed service/drop-in hashes, then perform an owner-approved normal reboot if needed. Confirm recovery of original functioning state. If reboot enters TWRP, count as failure, use established safe userspace recovery and stop further candidate reboot attempts. Never flash or change protected partitions, blindly reset hardware, or accept a recovery boot as a pass. If unable to safely restore, report exact blocker and use established owner recovery procedure. No repeated dangerous attempts. Reinvestigate only within scope and retest offline before any new candidate. Leave PR draft if any acceptance gate cannot be verified or a regression remains.

## 7. Evidence, performance report and GitHub

Write a redacted `docs/performance/05-earlier-mobile-networking/FINAL_REPORT.md` with exact base/head SHA, systemd/kernel versions, build/test commands and verdicts, base/candidate binary hashes and build provenance, protected file/graph checks, and acceptance table. Include all comparable timing rows, median/min/max, absolute and percentage delta for CP/SIM/PS/LTE/IMS/GUI and overall systemd time; show raw event timing as redacted relative milliseconds. Separate expected scheduled delay from actual measured result. Report fast-marker counts and whether any baseline boot actually missed initial SIM readiness. Explicitly label no measurable difference / improvement measured / not measured. State if the startup window was never used or if a competing bottleneck dominates. Do not claim theoretical 55 s as achieved LTE speedup.

Include precise blockers and baseline differences. If a safe earlier CP start is identified only through installed graph analysis, document evidence and candidate proposal separately; do not silently change its boot sequence or dependencies in this PR. No broad performance changes, no version/tag/release edits merely to make the PR look complete, no credentials or private logs committed. Commit only scoped justified source/test fixes and redacted report to `cs/perf05-earlier-mobile-networking`; push normal fast-forward and update PR #73. Mark ready for review only after successful full safe handset acceptance; the owner merges. Do not modify `main` or merge PR #73 yourself.
