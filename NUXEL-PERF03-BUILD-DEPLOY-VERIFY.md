# NUXEL PERF-03 — Eliminate PIN-to-pattern boot flicker

## Autonomous implementation completion, build, live deploy, acceptance and rollback mission

You are the local Nuxel engineering agent working on the owner's existing Nuxel repository and physical Galaxy S10+ running native Linux. Continue the **existing** PERF-03 branch; the offline implementation has already been committed and pushed. This is a surgical userspace task, not a request to rebuild the whole OS or start PERF-04. The owner performs the final merge.

### Mission identity

- Repository: `https://github.com/illdynamics/nuxel`
- Feature branch: `cs/perf03-fix-pin2pattern`
- Existing draft PR: `https://github.com/illdynamics/nuxel/pull/71`
- Base: main `c2f81b11ba3a0a4e9662e112617ac99f821cb82c`, v0.9.12-beta (PERF-02 merge).
- Offline implementation commits: `9e1c5099d204ea3738ce202e76053b77cc713dc4` and `c51a33da5709019a5eb001e979cbfb87c627e9a2`.
- Physical target: Nuxel phone `root@10.11.12.99` via key `~wicked/.ssh/wicked_wqn_id_rsa`. Verify the key path locally and the pinned device host key; never disable host verification. Do not copy or print the private key. Use the existing trusted SSH configuration or the verified pin in `configs/nuxel/security/ssh/known_hosts` as appropriate for the actual endpoint.
- The target has a full toolchain. It is a custom Linux mobile OS, currently spoofing Windows identity in some layers; ignore the spoof and verify real `uname`, architecture, rootfs and Nuxel process layout. Do not modify the spoof.
- Deploy scripts live under `./scripts/`, including `nuxel-deploy-live.py`, `nuxel-live-install.py`, `rollback-restore-nuxel.sh`, and `nuxel-find-device.sh`. Inspect them, do not blindly run broad deployment paths.

## Non-negotiable acceptance contract

The active configured method is pattern, with a working existing PIN fallback. After a cold boot, the lockhead/lockscreen is visible and the first credential panel the owner sees must be the configured nine-dot pattern. **No transient PIN keypad before the provider confirms the mode.** The configured PIN fallback must still work when explicitly selected. PIN-only, swipe, fingerprint where genuinely supported, and fallback routes must remain functional. No authentication bypass, no fabricated status, no credentials reset, no extra overlay or CSS disguise. Do not reintroduce the old guessed PIN fallback or direct swipe when the mode is unknown.

Do not change the credential provider, hashes, salts, credential store, lock policy, biometric enrollment, Vault/keyring, native shell chrome, topbar, navdock, networking, Wi-Fi, LTE, modem, telephony/SMS, audio, kernel, BOOT/DTB/DTBO/RADIO/CP/EFS, partition table, firewall, permissions or unrelated services. Do not manipulate `/run/nuxel/security/lock-state.json` or `/var/lib/nuxel/security/lock.json` to make any test pass. Never programmatically inject a real owner PIN/pattern or reveal it. A genuine unlock must still be verified through the existing provider. Do not switch to swipe or change active credentials merely to demonstrate a pass. If other modes cannot be safely exercised on the live owner configuration, report the offline fixture coverage and physical NOT TESTED explicitly. The owner must retain the functioning pattern/PIN combination.

A return to TWRP, loss of a known-good boot, loss of SSH with no verified recovery route, failure of either currently configured unlock method, desktop exposure without verification, failure of existing LTE/Wi-Fi/GUI or new persistent PIN-to-pattern flicker is a deployment failure. Restore the exact previous userspace files using the prepared rollback; do not flash anything.

## 0. Branch and baseline preflight

From the repository root:

```bash
git status --short
git fetch origin
git switch cs/perf03-fix-pin2pattern  # if already local
# Otherwise: git switch --track origin/cs/perf03-fix-pin2pattern
git pull --ff-only origin cs/perf03-fix-pin2pattern
git rev-parse HEAD
git log -4 --oneline
git diff --stat c2f81b11ba3a0a4e9662e112617ac99f821cb82c...HEAD
```

Stop on dirty unrelated working-tree changes; preserve them rather than overwrite or reset. If current branch differs from the stated commits, inspect the newer history and ensure you are on the intended feature branch, not main or an unrelated branch. Do not force push or merge other work. If main advanced, report the divergence; do not blindly cherry-pick or rebase. Record actual base/head and device installed release, without treating spoofed OS identity as truth.

Preflight SSH using existing host trust:

```bash
KEY=~wicked/.ssh/wicked_wqn_id_rsa
test -r "$KEY" || exit 1
ssh -i "$KEY" -o BatchMode=yes -o StrictHostKeyChecking=yes root@10.11.12.99 'uname -m; uname -r; id -u; uptime; df -h / /var /run; systemctl is-system-running || true'
```

If SSH host-key validation fails, use the repository's existing verified pin procedure and owner-confirmed fingerprint; never set StrictHostKeyChecking=no. Confirm the device is the intended Nuxel Linux phone, not recovery. Ensure stable power, working independent SSH path, and an owner available for real unlock interactions before live apply/reboot. Capture read-only baseline: active service states, relevant process identities, installed Home asset hashes, the redacted security status fields (configured mode, locked boolean, fallback configured boolean; **no secret material**), network interface/link/routing/registration states, Wi-Fi/LTE reachability and topbar/navdock behavior. Do not log IMSI/ICCID, tokens, phone numbers, credential fields or full sensitive status documents. Confirm the owner can currently unlock with pattern and fallback. If baseline itself is broken, distinguish pre-existing issues before making changes.

## 1. Understand and review the existing fix

Read `docs/performance/03-pin2pattern/README.md` and the branch diff before editing. The old `lockscreen-auth.js` manufactured a PIN surface after a failed or delayed status; a later 3-second reconciliation switched to pattern, and the same reconciliation could erase a deliberately chosen fallback. `lockscreen.js` had separate status re-interpretation and refresh paths. The current branch replaces these with one reducer: unknown mode is neutral, early tap/swipe queues a credential-panel open, status is confirmed by the real security client, late replies from old lifecycles are ignored, same-mode refresh preserves input, explicit fallback persists, and hide cancels the observation. Confirmed swipe requires a fresh deliberate swipe. The existing lockhead and existing markup are used. The mode read has a 12-second deadline and abort support; no credential write/verification has that deadline. Polling is skipped with display off when mode is known. A genuine provider outage must remain neutral and locked, then recover without guessed credentials once provider responds.

Review actual use of `_active`, `_modeEpoch`, `_modeFlight`, `_cancelModeRead`, `_openRequested`, `_explicitPinFallback`, `_onModeChange`, `_onPanelMode`, `show`, `hide`, `reconcileMode`, `refreshAuthMode`, and `NuxelSecurityLock.call`. In particular ensure async status does not cancel an in-progress pattern, credential submission, or intentionally selected fallback. Make sure the new cancellation option is used only for the read-only status call and the ordinary security verification code continues unchanged. Validate abort behavior in actual WebKit. Investigate any regression locally and fix the root cause only in scope. No timeout hacks that synthesize a mode, no sleeps to hide the symptom, no duplicate lockscreen or overlay.

Expected changed runtime files (six, exact target mapping):

| Repository path | Target path |
|---|---|
| `pwa/nuxel-home/js/lockscreen-auth.js` | `/usr/share/nuxel/pwa/nuxel-home/js/lockscreen-auth.js` |
| `pwa/nuxel-home/js/lockscreen.js` | `/usr/share/nuxel/pwa/nuxel-home/js/lockscreen.js` |
| `pwa/nuxel-home/js/security-lock.js` | `/usr/share/nuxel/pwa/nuxel-home/js/security-lock.js` |
| `pwa/nuxel-home/index.html` | `/usr/share/nuxel/pwa/nuxel-home/index.html` |
| `pwa/nuxel-home/sw.js` | `/usr/share/nuxel/pwa/nuxel-home/sw.js` |
| `pwa/nuxel-home/manifest.json` | `/usr/share/nuxel/pwa/nuxel-home/manifest.json` |

Confirm mapping against the actual installed Home web root and deployment scripts. Cache version `v0912-perf03`, script URL suffix `perf03-mode`. Preserve the existing release version unless owner explicitly requests a normal version bump. Do not deploy README or tests into runtime directories. This is a PWA JS/HTML/manifest patch, not a native binary or firmware build. Build/check the affected artifacts and normal packaging as appropriate; no reason to rebuild modem or kernel.

## 2. Run offline regression gates BEFORE installation

```bash
node --check pwa/nuxel-home/js/lockscreen-auth.js
node --check pwa/nuxel-home/js/lockscreen.js
node --check pwa/nuxel-home/js/security-lock.js
node --check pwa/nuxel-home/sw.js
python3 -m json.tool pwa/nuxel-home/manifest.json >/dev/null
node tests/perf03/test_mode_startup.js
node tests/perf02/test_lock_state.js
python3 tests/perf02/test_lock_state.py
python3 tests/v086/test_lock_security.py
node --test tests/pwnage110000/test_lockscreen_mode_reconcile.js
node --test tests/pwnage110000/test_lockscreen_pin_verify_as.js
node tools/s10plus/a45/test-lockscreen-unlock.js
node tools/s10plus/a45/test-lockscreen-layout.js
node tests/pwnage_a84/lockscreen_modes.js
node tests/v086/lockscreen.js
```

Check harness usage and declared dependencies before executing. Run jsdom suites with existing project/dev dependencies or install the matching declared version in an isolated test directory (do not change production package locks or install npm packages on the phone unnecessarily). If an existing harness fails, run the same harness on the exact base commit in a temporary worktree to separate pre-existing failures from changes; do not delete, weaken, skip or rewrite assertions merely to pass. If an old fixture assumed a fabricated PIN or swipe on unknown status, update only that obsolete premise with explicit successful authoritative status and prove the new fail-closed behavior separately. Existing unlock tests must keep their actual coverage. Add focused regression cases for any bug you fix. Run any discovered security, Home cache and native chrome regression suites relevant to PERF-01/02; record commands, exit codes, failed cases, and whether each is a fixture or real integration. The chat-side fixture had 23 assertions passing against actual candidate JS; this does not prove a real WebKit session or credentials.

Build/package the intended userspace artifacts using repo tooling only after inspecting its effects. If packaging produces a broad release bundle, do not install that bundle for PERF-03. Check there are exactly six intended runtime targets (or additional explicitly justified in-scope files if you find and fix another issue). Record SHA-256 for each and verify source paths, cache version, file permissions and installed copy. If target Node isn't installed, test the exact bytes on host; do not install unrelated runtime dependencies on device. No service changes are needed for a JS-only fix.

## 3. Surgical staging and rollback plan (must be prepared and verified before applying)

**Important repository-specific caution:** `scripts/nuxel-deploy-live.py` default payload spans the whole userspace; even its dry-run invokes `ensure_permd_state_acl` before exiting. `scripts/nuxel-live-install.py` has legacy removal and unrelated audio, permission, firewall and hotspot service side effects even with `--no-restart`. These are unsuitable for a minimal six-file phone update unless you verify a new narrowly scoped safe path. Read both scripts and use their canonical mapping/hash/backup principles, but DO NOT run the broad script's live dry-run or apply blindly. Do not use global rollback scripts that restore partitions or whole rootfs for this fix. Prefer an exact six-file staged transaction with preserved file metadata and a verified exact-file rollback. No service restarts except the minimal existing Home reload if required. The bridge provider and native compositor binaries are unchanged.

Prepare a timestamped staging directory (root-owned, mode 0700) outside the web root and a timestamped backup directory on persistent local storage, e.g. `/var/backups/nuxel/perf03-<UTC stamp>/` root-owned mode 0700. Do not upload secrets, credentials or runtime lock-state. Use a fixed whitelist of the six paths, no glob expansion over unrelated trees. Store source/target relative path, byte count, SHA-256, owner/group, mode, SELinux context if applicable. Validate all source and target paths, existing files, no symlinks or unexpected target mapping, disk space, host key and backup readability. Transfer only the six artifacts and checksum manifest using trusted SSH/SCP. Validate remote staging hashes before modifying anything. Verify backup hashes match preflight installed bytes; retain original permissions and metadata (e.g. `cp -a` or equivalent). Test the rollback method in a scratch directory with the actual staged files first. Prepare the exact rollback command and communicate the persistent backup location before install. The rollback must restore every touched file, its metadata and the previous service worker/index/manifest as a coherent bundle. Do not rely on a reboot to restore files.

Use a same-directory temporary file and atomic rename per target, preserving owner/group/mode/labels; do not directly truncate a live JS file. Stop or defer Home reload until all six files are verified; complete cache migration as one coherent bundle (scripts first, index and service worker last). If any file fails verification, restore all touched files immediately, verify hashes and return the known-good Home. No system-wide daemon reload or unrelated restarts. Do not clear browser cookies, localStorage, credentials, application data or the whole WebKit profile. Use the existing service worker cache version migration; verify the new bundle actually loads (current URLs, installed hashes, actual runtime behavior). If WebKit retains stale assets, diagnose the exact Home cache namespace and use the smallest supported cache invalidation; preserve unrelated caches and storage. Use the existing Home reload action, not an arbitrary kill-all. Check PERF-02 warm reload does not re-lock an unlocked session; do not assume reload or cache bump is proof of runtime update.

## 4. Physical acceptance matrix (owner interaction)

Perform checks on the real device. Record PASS/FAIL/NOT TESTED individually; **never mark fixture results as physical success**. Before any reboot, confirm owner, SSH, recovery path, stable power, backups and no active call or file transfer. The owner enters credentials privately on the glass. Never automate credential entry through console, type real secrets into commands, read live credential contents, log pattern sequence, capture keypad entry, or record the secret. For observation use the safe subset of lockscreen diagnostic state: `locked`, `visible`, `mode`, `panelOpen`, `authEffective`, `busy` (not the full `describe()` because it includes drawn sequence), along with DOM hidden flags and mode event times. Screenshot/video only blank neutral screen, first rendered pattern grid before entry, and non-sensitive UI with permission. Record timings without asserting speedup unless measured baseline/after.

### 4A. Cold boot and no-flicker proof

1. Record baseline behavior if safely reproducible before apply. With existing pattern mode and configured PIN fallback, reboot normally after installing and verifying hashes. No flash or recovery boot. Confirm Linux session comes up locked.
2. From first lockscreen frame, observe the existing penguin lockhead and neutral method hint until authoritative status. Never see a PIN keypad before a confirmed PIN method or a user-selected fallback. The pattern mode must remain configured.
3. Swipe/tap lockhead early (as soon as interactive, including during delayed bridge startup if reproducible). Expected: pending open, no credential panel guessed, confirmed pattern opens on its own once valid status returns. If provider is already ready, pattern opens on first gesture. No second PIN screen, no second unlock prompt, no blank/dead lockhead. Never unlock just because an unknown-mode gesture was queued.
4. Observe for at least 2-3 reconciliation cycles, no PIN-to-pattern transition without an actual Settings change or explicit fallback. Verify no topbar/navdock visible over locked screen except intended lockscreen indicators; test clock/charging/connectivity indicators remain correct.
5. Repeat at least three cold boots if owner can participate safely. Record first credential surface, provider response timing and time to usable pattern. If a repeat fails, stop and diagnose the actual data path, fix surgically, rerun offline gates and repeat. If cannot recover safely, rollback and report blocker.

### 4B. Pattern, PIN fallback, lock/relock and refresh

- Wrong pattern must remain locked (owner may use a deliberately wrong pattern only within the configured attempt policy, never risk lockout). Correct existing pattern must unlock to Home exactly once. Verify actual provider locked flag, visible overlay and navdock agree. Phone/Messages/Contacts open normally after unlock; do not relax PERF-02 launch gates.
- Lock manually and wake; repeat with screen off/on. Select PIN using existing PIN fallback button on pattern panel, wait more than two reconcile intervals, enter part of the PIN privately, wait again, then complete it. The PIN panel must stay selected and digits must not reset or be logged. Correct PIN unlocks through existing provider. Incorrect PIN must not unlock if safe under attempt policy. Cancel returns to configured pattern when reopened. Repeated lock/wake resets the fallback selection for a new lock, without changing persistent method. Pattern remains primary after reboot.
- Test warm Home reload unlocked; no false re-lock or stale credential overlay. Test reload while locked; no desktop exposure and no guessed PIN. Verify old replies do not repaint a hidden overlay. Test at least 5 lock/unlock cycles and no duplicate timers/renderers. If checking bridge restart/slow responses on device, do so only in a maintenance window with independent verified SSH and owner recovery; do not restart networking/audio/modem. Prefer deterministic fixture-induced delays for outages; do not deliberately cause a lockout. Verify the 12-second read-only timeout permits recovery from lost status when safe; no credential submission should be aborted by it.
- Other methods: prove PIN-only and swipe in offline/isolated fixtures. Live mode switching only if the owner chooses and can securely restore the original mode with all stored credentials intact; never change persistent credentials as part of automatic testing. For swipe, unknown early gesture must not unlock, a fresh gesture in confirmed swipe mode must work. For fingerprint, verify fallback when the secure provider is unavailable. Test actual biometric matcher only if the device has a genuine ready/enrolled provider and owner authorizes; otherwise NOT TESTED. Do not fake biometric success. Verify accessibility keypad/pattern input, touch and orientation.

### 4C. GUI and networking regression

Check baseline and after (report actual comparison, not invented numbers):
- Home/topbar/navdock, Wi-Fi/cellular/battery/clock indicators, swipe-down Quick Settings, Home/Back/Recents, launcher app drawer, screen orientation, keyboard, touch responsiveness, notification indicators, lockscreen limited connection controls and safe lock privacy.
- Phone/Messages/Contacts and representative native GTK and PWA apps after unlocking. No app launch refusal due to stale locked state, no extra bar, no stale overlay, no duplicate native shell renderer.
- Wi-Fi association and real internet connectivity; LTE registration, real cellular internet via intended interface, DNS and routing; owner-approved switch between Wi-Fi/LTE if needed, restore prior state. Preserve tethering/hotspot/BT configuration; no unsolicited enablement. Keep SSH path available. Confirm no unrelated service/config changes. SMS send/receive and voice call using owner-approved safe test contact/service only (no emergency/premium numbers), speaker/mic and call audio basic sanity. If test cannot be run, mark NOT TESTED. Do not expose numbers or message contents. Verify known-good networking/telephony baseline vs after.
- Confirm no service crash-loop, no new lockscreen JS exception, no UI deadlock, no unnecessary status poll while display off with known mode, no leaked interval on unlock. Count mode status calls during startup if traceable without sensitive logs. This is a correctness-first performance stage; do not claim a percentage speedup without measurements.

## 5. Failure and rollback

Any authentication regression, missing pattern, PIN fallback refusal, incorrect credential acceptance, wrong mode flash, unreachable UI, duplicate bar, new networking/telephony regression, cache inconsistency, or device/SSH recovery issue is a fail. Do not keep applying changes on top of a broken phone. Use the prepared exact-file rollback, verify restored pre-deploy hashes and permissions, restore the coherent previous Home cache/version using the supported migration/reload path, and recheck existing pattern/PIN and network. Keep all evidence redacted. If device returns to TWRP or SSH unavailable, use previously established safe recovery workflow and owner involvement, never invent a flash/partition operation. If baseline was already broken, state that separately. No writes to credential/state files to recover; use legitimate provider/owner workflow.

## 6. Final deliverables and PR

Write a short report under `docs/performance/03-pin2pattern/` with actual checked-out commit, build/test commands and counts, device preflight, exact runtime file mapping/hash verification, rollback directory reference (no secret/private key or sensitive data), baseline vs after timings if measured, per-case results with PASS/FAIL/NOT TESTED, residual risk and whether physically verified. Never commit device private IP/key path, logs containing credential material, owner-identifying data, screenshots of input, or secrets. Keep private connection details in this local prompt only.

If fixes were required, review `git diff`, run all relevant tests again, stage **only** PERF-03 changes and redacted report, commit descriptive messages and push to `origin cs/perf03-fix-pin2pattern`. Do not add a new branch or PR. Update existing PR #71 with actual test evidence and residual issues. Only mark ready for review after all mandatory physical checks pass; otherwise leave draft and clearly say what is blocked. Do not merge main; owner does that. Do not start PERF-04.

Final report must include: fixed root cause, files changed, offline tests, real device results, actual no-PIN-flash proof, preserved pattern/PIN fallback evidence, Wi-Fi/LTE/telephony/GUI regression evidence, rollback test/backup, current commit and PR link. Do not report a PASS merely because deployment succeeded or the new UI shows up.
