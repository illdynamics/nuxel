# NUXEL PERF-06 — Parallel boot optimization: live reconciliation, build, deploy and acceptance

## Mission and pinned refs

Repository: https://github.com/illdynamics/nuxel
Branch: `cs/perf06-parallel-boot-optimization`
PR: https://github.com/illdynamics/nuxel/pull/74 (draft; do not merge)
Base: `93bf1c198513324fd45a40d80c66f032cf4c81dc` (main, v0.9.15-beta; PERF-05 merged)
Initial candidate: `0660ae203a7c32522260436a2b2d581070442f93`

You are the owner's authorized device-side engineering agent. Execute this mission on the actual Galaxy S10+ / beyond2lte. Preserve the working mobile Linux OS, native modem, recovery, lock and audio stack. The owner wants genuine parallelism, not faster-looking target timestamps. The existing patch removes an erroneous duplicate cinema boot trigger from the builder and live manifest; the major ABOX bottleneck is **not fixed yet**. Finish the live investigation and implement only a causally justified, surgical optimization if safe. Do not silently downgrade an acceptance gate or claim an untested result. Do not merge the PR or modify main/tags/releases.

## 0. Non-negotiable guardrails

- Use the existing owner-controlled SSH key on the host: `~wicked/.ssh/wicked_wqn_id_rsa`, target `root@10.11.12.99`. For example, from a shell where the named home resolves: `ssh -i ~wicked/.ssh/wicked_wqn_id_rsa -o BatchMode=yes -o ConnectTimeout=10 root@10.11.12.99`. Use the real path if the host shell does not expand the named home. Verify the known SSH host key; never disable host verification. Never print, copy or commit the private key. The OS may spoof a Windows identity; verify actual board/OS/kernel through independent runtime evidence, do not change spoofing.
- Confirm working USB console/SSH recovery independent of Wi-Fi and LTE before any change or reboot. Keep the known-good recovery agreement: reboot into TWRP is FAILURE. No flashing or raw partition access/writes. Do not touch BOOT, DTB, DTBO, modem firmware, EFS/NV, calibration, CP reset or bootloader. No broad installer, package upgrade, service enable-all, daemon restarts, policy changes, deletion of caches or changes to lock credentials. No permanent relaxation of firewall or access controls. No unapproved calls, SMS or SIM PIN changes.
- Do not experiment with live audio while a call is active. Never dial an emergency number for testing. Use only a consenting test endpoint (the owner's previously approved 1200 service if appropriate, plus a consenting human for real two-way audio). Owner enters their own PIN/pattern and confirms physical audio; never log credentials, SIM identifiers, subscriber numbers, SMS bodies, IPsec keys or unredacted radio logs. Store full diagnostics privately, publish only redacted findings. Stop and roll back on boot/recovery regression, lock failure, loss of a working network, telephony/audio regression or unexpected service failure.
- Preserve PERF-01 through PERF-05. Do not add a competing service, extra retry loop, masking layer, forced sleep, fake readiness marker or arbitrary dependency override. Edit the existing canonical source/owning configuration if the evidence supports it. Keep independent readiness predicates truthful.

## 1. Host checkout and offline gates

Use an isolated clean worktree; preserve the owner's other worktrees and changes. Inspect `git status`, `git fetch origin`, `git rev-parse origin/main`, `git rev-parse origin/cs/perf06-parallel-boot-optimization`, and compare the candidate to its pinned base. If the branch advanced, review every new commit and preserve it; never force push. If main advanced, report and reconcile conflicts without broad rebasing or merging unrelated changes. Read `docs/performance/06-parallel-boot/README.md`, PERF-04/05 final reports, `telephony-audio-endgame.md`, the cinema README and unit, both `nuxel-session.sh` variants, and deployment scripts in `./scripts/`.

Run from the candidate worktree, saving exit codes and baseline parity for known failures:

```sh
node tests/perf06/test_boot_ownership.js
bash -n images/s10plus/build-phone-rootfs-inside-fedora.sh
python3 tools/pwnage31000/verify-preload-cinema.py
python3 tools/s10plus/a33/verify-service-graph.py
python3 tools/s10plus/a33/tests/test-service-graph.py
python3 tests/perf02/test_lock_state.py
node tests/perf02/test_lock_state.js
node tests/perf03/test_mode_startup.js
node tests/perf04/test_dependency_graph.js
python3 tests/v086/test_lock_security.py
D=tools/s10plus/s5000ap-05
cc -std=c11 -Wall -Wextra -Werror -pedantic -I"$D/src" "$D/tests/test_status_boot_poll.c" -o /tmp/nuxel-perf06-status-test
/tmp/nuxel-perf06-status-test
```

Discover and run existing cinema runtime tests (including synthetic player/receipt tests) and any relevant boot/lock/telephony integration tests. Do not treat missing dependencies or existing baseline failures as passes. Compare identical commands on base; in particular previous console-ownership validator findings were pre-existing. Full image build is optional only for build CI; do not flash an image for this mission. The current patch changes build/manifest/test sources, no runtime binary or unit content; a live rebuild is unnecessary for the cinema symlink migration. If a later justified ABOX change modifies compiled code, build only the affected artifact on the existing native aarch64 toolchain with equivalent flags, inspect actual compiler exit and linked libraries, and deploy only that artifact.

## 2. Baseline: measure the real boot, not a cosmetic metric

Use a new private evidence directory and record boot IDs, boot type (warm reboot versus cold boot), kernel/systemd version, thermal/power conditions, SIM and persisted radio preferences (no sensitive details). Do at least three comparable baseline boots and three candidate boots if safe; do not count a reboot with different conditions as a matched sample. If a physical cold boot requires the owner, coordinate it instead of forcing power cycles. Keep recovery access and check no active calls before every reboot. Record wall-clock power-button-to-responsive-lockscreen separately from kernel monotonic timestamps.

Collect read-only evidence (root-only files, redact before committing):

```sh
systemd-analyze time
systemd-analyze blame
systemd-analyze critical-chain multi-user.target nuxel-wayland.service nuxel-wl-fb.service nuxel-http-bridge.service nuxel-radiod.service nuxel-audio-session.service nuxel-abox-keepawake.service
systemd-analyze plot > /path/to/private-evidence/boot.svg
systemctl --failed --no-pager
systemctl is-system-running
systemctl list-jobs --no-pager
systemctl list-dependencies --all --reverse nuxel-abox-keepawake.service
systemctl list-dependencies --all multi-user.target
systemctl list-dependencies --all nuxel-radiod.service
systemctl cat nuxel-abox-keepawake.service
systemctl show nuxel-abox-keepawake.service -p FragmentPath -p DropInPaths -p Type -p ExecStart -p ExecStartPre -p ExecStartPost -p Before -p After -p Wants -p Requires -p RequiredBy -p WantedBy -p BindsTo -p PartOf -p Conflicts -p DefaultDependencies -p RemainAfterExit -p TimeoutStartUSec -p TimeoutStopUSec -p ActiveEnterTimestampMonotonic -p InactiveExitTimestampMonotonic -p ExecMainStartTimestampMonotonic -p ExecMainExitTimestampMonotonic -p Result -p NRestarts
journalctl -b -o short-monotonic -u nuxel-abox-keepawake.service -u nuxel-abox-firmware-reload.service -u nuxel-audio-session.service -u nuxel-audio-route.service -u nuxel-radiod.service --no-pager
```

Replace `/path/to/private-evidence/` with an actual protected path. Do not publish raw journal/plot or unit environment. Capture `systemctl cat/show` for Wayland, display, fallback, touch, portal/permd, bridge/HTTP, radio-bridge, incoming-call-watch, radiod, actual production CP boot unit, NM, resolved, firewall, soundd, audio/mic routes, Flatpak relay, ABOX reload service/timer and keepawake; use actual names and record missing units honestly. Include target wants/requires symlinks, drop-in paths, effective orders and exact SHA-256/permissions of affected source files. For all relevant units gather `After`, `Before`, `Wants`, `Requires`, `RequiredBy`, `WantedBy`, `BindsTo`, `PartOf`, `Conflicts` and default dependencies. Build a directed prerequisite-to-consumer graph from the *installed* units, not only the repository. Distinguish activation from ordering, actual functional readiness from `Type=simple`/`Type=exec` start, and duration from exclusive critical-path time. `systemd-analyze verify` should use actual Fedora 43 systemd 258 and installed paths/drop-ins, not an imaginary default graph.

Milestones per boot: kernel + userspace total, multi-user/graphical targets, first real display frame, actual interactive lockscreen and correct configured pattern, owner-confirmed successful unlock and responsive launcher; CP ONLINE, radiod process start, first genuine SIM-ready, packet registration, active PDP and configured rmnet link, independent LTE DNS/HTTPS, independent Wi-Fi DNS/HTTPS, IMS registered, voice readiness, ABOX real firmware/route/mic/amp readiness, boot cue completion. Record median, min/max and paired deltas. If a metric lacks evidence, mark UNKNOWN. Do not infer usability from process state.

## 3. Deploy the committed cinema fix (only if needed on this device)

Root cause: the current rootfs builder and old live manifest contradict PWNAGE-36000 by attempting to start a second pre-lockscreen cinema service. The real session already starts its controller with `--early` and creates `/run/nuxel-preload-session.owner` before the launcher. Keep the existing cinematic clip, owner marker, status receipts, one-instance lock, fallback, and physical lockscreen. The older `nuxel-apply-pwnage36000.sh` already removes old multi-user and sockets-target links; the phone may already be correct. Do not run that broad helper.

1. Identify the actual installed session script (including GPU variant) and its source/hash. Verify it creates the owner marker and starts `/usr/lib/nuxel/nuxel-preload-cinema --early` exactly once before the launcher; verify the manual fallback unit, controller/config/asset and actual successful baseline receipts. Check `systemctl cat nuxel-preload-cinema.service`, `systemctl list-dependencies --all --reverse nuxel-preload-cinema.service`, and all activation links. Check no alternate dependency is needed for non-session/manual fallback mode. If ownership isn't proven, stop and investigate; do not remove anything.
2. If `/etc/systemd/system/multi-user.target.wants/nuxel-preload-cinema.service` is absent, mark ALREADY CORRECT (no live modification, no speedup claimed). If present, verify it is an exact symlink to the known installed unit, not a regular file, mask, unrelated target or dangling unknown link. Inspect `/etc/systemd/system/sockets.target.wants/` too; if present or if there are additional pull-ins, reconcile with the source and justify separately; do not blindly remove all links. Never delete or stop the controller itself.
3. If the sole stale direct link is proven, save exact link text and `cp -a --` backup in a unique root-only `/var/lib/nuxel/live-deploy/perf06-*` directory (mode 0700), plus source hashes, unit fragment/drop-in hashes, enablement and rollback receipt. Confirm the system is at a stable normal session and no active cinema or call. Remove **only** the verified stale symlink, run `systemctl daemon-reload`, inspect effective graph, run `systemd-analyze verify` and ensure no removed required edges. Do not `systemctl disable --now`, mask, delete the unit or change the clip. Verify the old link is absent (including `-L`); ensure all runtime files and ownership unchanged.
4. Reboot normally and validate all gates, including the actual early-controller receipt and normal pattern/PIN screen. A static, manually startable unit is the expected state; it need not be active after boot. This is intentionally not an omitted required service. Rollback: restore only the original symlink via a verified temporary symlink in the same directory and atomic rename, preserving original link text/metadata, then daemon-reload and normal reboot if safe. If the old link was absent, rollback is a no-op. Do not overwrite any unexpected changed destination.

## 4. Main performance opportunity: ABOX keepawake (mandatory investigation; conditional change)

Latest tracked PERF-05 report: overall 74.756 s baseline, 74.798/87.726 s candidates; multi-user 64.727/64.683/60.373 s, radiod start 62.51/62.51/62.81 s. Keepawake was 53.7–53.8 s on the reported critical path. The current Git tree does NOT contain the canonical `nuxel-abox-keepawake.service` or an executable named keepawake. The telecom report describes only a oneshot that pins ABOX data-path blocks on. The tracked `nuxel-abox-firmware-reload.service` is a different unit. Do NOT equate them, invent a unit from the name, or assume the 53.8 s is removable.

A. Recover the actual installed fragment, all drop-ins, unit enablement and the complete invoked script/commands (and sourced helpers) with hashes and provenance. Locate its original on-host canonical source in the owner's worktree/deployment history if possible; if untracked, reconcile device-only drift and record an accurate, sanitized source baseline before any edit. No secrets or proprietary binaries in Git. Trace the effective dependency path to radiod, audio-session, Wayland, multi-user and the incoming-call watcher. Establish exactly which edge(s), synchronous command(s), sleep(s) or readiness test accounts for the time, versus work actually occurring concurrently. Inspect kernel runtime-PM state via existing read-only paths; do not write raw sysfs or change pin policy for diagnostics.

B. Classify each action: mandatory hardware sequencing, real firmware/route readiness, legitimate audio/CP serialization, independent background bookkeeping or redundant delay. The ABOX reload wrapper deliberately stops only the standalone audio session to release hardware references, reloads then restores audio and Flatpak relay. Do not race keepawake with reload or make the ABOX permanently awake/off by changing its policy. Identify what consumes completion and whether the same actual readiness is guaranteed independently. Inspect whether a live override unnecessarily serializes nonaudio consumers, including radiod, and distinguish boot target ordering from genuine launch dependencies.

C. If and only if a proven safe source change exists, implement the smallest candidate on the PERF-06 branch in a separate commit. Examples of *conditional* valid changes: remove a demonstrably redundant ordering edge from the existing owning unit/drop-in after proving the consumer doesn't require that work; move only noncritical bookkeeping out of a mandatory startup wait while preserving all required firmware/route sequencing and lifetime; parallelize independent tasks inside an existing script only when their resource ownership and completion semantics are proven. Keep the service enabled as appropriate and preserve its actual work, error reporting, bounded runtime, rollback and hardware/telephony semantics. Prefer removing the unnecessary original edge to stacking another drop-in. Do not change `Type=oneshot` to `simple/exec` merely to make `systemd-analyze` stop waiting; any transition must prove both the earlier readiness contract and supervision/failure behavior for every consumer. Do not shorten hardware timeouts/dwell, alter power pinning, remove real safety checks, background a privileged script unsupervised, skip failed jobs, or start a second owner. If no proof exists, report BLOCKED / no ABOX runtime change; do not gamble to meet a target.

D. Add focused graph/behavior regressions (including a negative mutation that reintroduces the unwanted edge, readiness failure, timeout, normal ordering and single owner) and compare exact baseline/candidate. Validate candidate units on matching systemd, including reverse dependencies and effective installation. If installed unit differs from tracked source, reconcile explicitly, do not overwrite local working fixes. Backup exact affected unit/script/link including metadata/SELinux, stage and verify syntax/hash; only atomically replace the verified changed artifact. Do not restart the modem/audio/Wayland while testing boot order; use a guarded normal reboot once ready. Test the cinema fix separately from any ABOX candidate so speedups can be attributed. Roll back any regression, including functional readiness becoming later despite a faster target. Preserve CP boot ordering, all radiod drop-ins, attach/APN, firewall/DNS and native telecom logic.

## 5. Acceptance checklist (each baseline and candidate boot)

- Normal Nuxel boot (not TWRP), management SSH and independent USB recovery, no failed/newly skipped required jobs, no ordering cycles or unexpected restart loops. Verify effective `permd` -> portal -> bridge ordering; portal running, permission deny behavior unchanged. Compare enabled/active unit sets accounting for manual, conditional and oneshot semantics, not just `is-system-running`.
- Owner sees normal boot animation/cinema handoff, no flicker or duplicated topbar/navdock, single display and input owners. Correct pattern shown immediately when configured, owner can unlock with pattern, lock again, verify wrong credential rejects, owner verifies correct PIN fallback and other previously supported methods as applicable. Never enter, store, change or log credentials; if not owner-verified mark pending. Lock state propagates correctly to dialer and other apps, security is fail-closed, Home/Back/Recents and touch/buttons remain responsive.
- Wi-Fi independently associated, correct address, route, DNS, HTTPS; LTE independently actual rmnet path with source/interface-bound HTTPS and DNS (avoid routing through Wi-Fi/overlay). Keep control connection available while proving routes. CP ONLINE, SIPC/RFS health, real SIM state, PS registration, active PDP, IMS registration and voice ready. Check data/radio preferences persist; only owner-approved normal toggle tests, verify OFF does not silently re-enable, restore initial preference. Hotspot, BT tethering, firewall policy and DNS routing unchanged; verify if previously available.
- Owner-confirmed bidirectional SMS with consenting recipient; normal incoming and outgoing VoLTE, ringtone, full-duplex speech, earpiece/speaker, internal mic, USB-C and 3.5 mm audio where attached/applicable, post-call media restoration and no orphan streams. Use safe owner-guided call tests, including 1200 only if it is the approved nonemergency service; actual two-way speech requires consenting human confirmation. Verify real audio not just IMS registration. ABOX firmware MUB0, playback/capture readiness, amp route, PipeWire/WirePlumber and Flatpak relay functional; no newly periodic firmware reload, no forced hardware power policy change. If owner not available, mark NOT TESTED and keep draft.
- Check other previously working hardware/services (camera status as baseline, GNSS, NFC, BT, notifications, time, app launcher, sensors) without expanding mission into unrelated repair. No regressions in PERF-01 through PERF-05. Keep data privacy and management access.

## 6. Report, commit, and stop

Write `docs/performance/06-parallel-boot/FINAL_REPORT.md` with current base and exact candidate commit(s), actual deployed file hashes, before/after effective dependency graph, root cause evidence, status of cinema link (removed/already correct/blocked), ABOX recovered source provenance and whether a tested change was made, rollback receipts (redacted), all test exit codes, each boot ID and timing table, service and functional gates including owner-only evidence, and measured median/ranges. Use `baseline - candidate` and `(baseline-candidate)/baseline*100` for improvement; separate systemd total, lockscreen and LTE/IMS readiness. A 53.8 s job duration is not a prediction of 53.8 s savings. No improvement or a failed hypothesis is an acceptable result; never misreport. If ABOX still blocked, list exact blocker and safe next step.

Commit only intentional PERF-06 source/test/report changes to the existing feature branch, review staged diff and check whitespace, push without force, update PR #74 with evidence. Do not version-bump or trigger releases without separate owner direction. Leave draft until all required gates pass. Do not merge. No claim that anything is guaranteed to work without the device evidence.
