# NUXEL PERF-02 — FIX LOCKED-STATE PROPAGATION
## Agent mission: complete verification, surgical deployment, physical acceptance, PR handoff

Repository: `https://github.com/illdynamics/nuxel`
Branch: `cs/perf02-fix-locked-state`
Base: `0b875f0a19b27e3fb96844959d204df051c3b44f` (main, v0.9.10-beta, merged PERF-01)
Starting head: `6faef93f1e8559ff08a8f3b8c12d4eb65cb23904`
Existing draft PR: https://github.com/illdynamics/nuxel/pull/70

You are continuing an existing implementation, not starting over. Your goal is to prove that a genuinely authenticated Nuxel session remains unlocked across ordinary launcher/chrome recovery, and that actual locks always require the existing configured authentication. Preserve the current pattern lock with PIN fallback and all other supported lock modes. Fix the bug where Phone or other native apps falsely claim the device is locked after a successful unlock. Do not mask failures with CSS, false state, dummy responses, disabled guards, forced unlocks, duplicated services or arbitrary delays.

## 0. Branch discipline and scope

```sh
git status --short
git fetch origin
git switch --track origin/cs/perf02-fix-locked-state
# If the branch already exists locally, use git switch cs/perf02-fix-locked-state instead.
git pull --ff-only
git log -3 --oneline
git diff --stat origin/main...HEAD
```

Require clean worktree or preserve unrelated changes explicitly; never discard user work. Confirm the branch includes the starting head (or a legitimate newer descendant), and review any new changes. Do not re-create the branch, merge to main, force-push, or include later PERF stages. Do not stack another implementation on top of the existing one. Keep changes strictly in lock-state lifecycle, tests and documented deploy files. Do not alter auth verification, hashes, security policy, fallback PIN, mode selection UI, hardware, modem, networking, DNS, firewall, audio, kernel, BOOT/DTB/DTBO/RADIO/EFS, or PERF-01 chrome. No new release or global version bump is required for this stage; preserve the cache version migration or deliberately update it if further Home code changes.

The chat implementation is in two commits, `763e8ed` and `6faef93`. Read `docs/performance/02-lock-state/README.md` and the full diff. Root cause: the existing supervisor calls `nuxel-security-state-rpc` at startup and after navdock exits. Its provider's `ensure_state()` used to overwrite a valid unlocked state. Home initialization also explicitly requested a lock on every reload. Those paths are now idempotent and distinguish initialization from a real lock. `/run/nuxel/security/lock-state.json` remains the root security provider's authority, not the dock status, the DOM, cached JavaScript, or a successful-looking gesture. State is schema-1, owner `security_provider`, boolean `locked`. No valid state: fail closed; cold boot starts locked in all modes. State initialization must never release the lock.

## 1. Offline regression and code review

Run in the checkout (do not skip failures):

```sh
python3 -m py_compile services/nuxel-bridge/src/security_provider.py tools/s10plus/a45/nuxel-security-state-rpc
python3 tests/perf02/test_lock_state.py -v
python3 tests/v086/test_lock_security.py -v
node --check pwa/nuxel-home/js/app.js
node --check pwa/nuxel-home/sw.js
node tests/perf02/test_lock_state.js
python3 -m json.tool pwa/nuxel-home/manifest.json >/dev/null
git diff --check origin/main...HEAD
```

Read and run appropriate existing tests under `tools/s10plus/a45/`, `tests/pwnage110000/`, `tests/pwnage_a84/`, `tests/v086/`, `tests/hardware/usb-c-audio/`, and PERF-01 regression tests (inspect entry points/requirements; do not invoke hardware-writing scripts as tests). In particular exercise `test-lockscreen-unlock.js`, `test_lockscreen_mode_reconcile.js`, `test_lockscreen_pin_verify_as.js`, `test_phone_ui_fixes.py` and prior chrome tests if applicable. Compare failures against exact main in an isolated worktree; record baseline vs new. Review each lock-state reader, writer and consumer, including native navdock, native statusbar, foreign-toplevel watch-lock, Home app.js/security-lock.js/lockscreen.js, native host, app launch/activation guards, root bridge provider and session startup. Never patch a consumer to ignore a real lock. Verify no app path can turn an unknown or failed status into an authenticated unlock. Check that the existing `nuxel-security-lock-rpc` native helper actually authenticates under the G0 app-token boundary (its current source appears to omit the token); if it is refused on the real device, fix the root-owned helper using the existing authenticated launcher-token mechanism, not a localhost bypass, and add tests. Verify existing display-off grace logic and actual re-lock within seconds of unlock, including stale credential completion racing a new lock. Confirm generation checks, pending lock recovery, and no new busy wait or redundant polling. If a pending lock is unconfirmed and the provider still says unlocked, diagnose/retry the authorized lock path; do not clear pending or simulate an authenticated unlock. Keep the patch surgical. No claim that biometric works on unsupported hardware.

The chat tests passed 4 provider + 6 existing credential tests and 8 isolated launcher fixture assertions. The exact provider and new Python test blobs were reproduced and verified locally. Full native/Wayland/phone testing was not possible there. Treat this as a candidate, not an already accepted release.

## 2. Device connection and preflight — read-only first

Target: owner-authorized Samsung Galaxy S10+ running custom native Nuxel Linux (aarch64). The system may spoof its identity as Windows; ignore that presentation, identify by kernel, architecture, rootfs and known hardware. Target SSH:

```sh
KEY=~wicked/.ssh/wicked_wqn_id_rsa
HOST=root@10.11.12.99
ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 "$HOST" 'uname -m; uname -r; cat /etc/os-release; id; df -h / /var /run; systemctl is-active nuxel-http-bridge'
```

Use the already verified SSH host key; if host identity changed, verify it with the owner rather than disabling host verification. Do not print or copy the SSH private key or launcher secret, tokens, credentials, contacts, messages, numbers or other private data. If SSH fails, investigate known safe connectivity, report blocker, and do not touch recovery partitions. Confirm stable power, no active calls and that the owner can physically unlock. Record current deploy version, actual runtime paths, package/service owners, hashes, file modes, the active native renderer/host processes and their systemd units. Read-only inspect `/run/nuxel/security/lock-state.json`, `/run/nuxel-navdock.json`, `/run/nuxel-statusbar.state`, `/run/nuxel/foreground.state` and relevant journal logs; log only state/schema/owner and redacted reason. Read credential status through the existing authenticated status route only; do not dump persistent credential documents. Preserve current pattern and PIN fallback without asking the owner to send secrets in chat or SSH. Owner enters credentials on the device.

Baseline: owner authenticates once. Show that provider state and native state agree, open Phone/Messages/Contacts and record outcomes. Capture sanitized journal/latency and state hashes, Wi-Fi/LTE status and live GUI. If baseline already differs from branch/main, determine why before deployment. No live experiment until you can restore exactly what is running.

## 3. Build and scoped deployment

Inspect `./scripts/nuxel-deploy-live.py`, `./scripts/nuxel-live-install.py`, `./scripts/rollback-restore-nuxel.sh`, and the a45 build/deploy scripts. The first accepts `--host`, `--user`, `--key`, `--payload`, `--dry-run`, `--apply`, `--restart`, `--no-restart`; its default restart set includes unrelated sound/clock services. Read the actual implementation and payload manifest first. Do not run broad deployment defaults or historical deploy scripts which install unrelated assets or overwrite PERF-01. Prefer the existing transactional scoped payload mechanism if it supports exactly the changed files. Build/stage on the target using the already installed toolchain. This candidate changes Python, JavaScript, HTML, service worker/manifest and an executable Python helper; it does not require rebuilding native binaries unless further necessary verified changes justify that. Validate Python and JS syntax and test fixtures on target in an isolated staging directory, using disposable temporary state paths, not live credential files. No tests may mutate production credential state. If additional native code is changed, use the actual repository build recipe and target dependencies; stage and verify ELF architecture before install.

Expected changed runtime sources (confirm installed paths and source-to-target mapping; do not assume):

| Repo path | Expected installed target |
|---|---|
| `services/nuxel-bridge/src/security_provider.py` | `/usr/lib/nuxel/nuxel-bridge/security_provider.py` |
| `tools/s10plus/a45/nuxel-security-state-rpc` | `/usr/lib/nuxel/nuxel-security-state-rpc` |
| `pwa/nuxel-home/js/app.js` | `/usr/share/nuxel/pwa/nuxel-home/js/app.js` |
| `pwa/nuxel-home/index.html` | `/usr/share/nuxel/pwa/nuxel-home/index.html` |
| `pwa/nuxel-home/sw.js` | `/usr/share/nuxel/pwa/nuxel-home/sw.js` |
| `pwa/nuxel-home/manifest.json` | `/usr/share/nuxel/pwa/nuxel-home/manifest.json` |

Tests/docs are not runtime payload. Preserve root ownership, executable mode of helper, file permissions, SELinux context if applicable. Use unique timestamped backup directory on device with a manifest containing exact paths, original hashes, modes/owners and existence; backup every replaced file, including any additional scoped files. Preserve the owner's existing credentials and keyring; do not alter them, make credential exports, delete /run state, reset lock mode, disable a guard or force unlocked. Use atomic staged replacement, no half-deployed PWA/bridge. Have a tested explicit rollback command/procedure from that backup before applying. If using the transaction script, dry-run with explicit scope and verify no unrelated files/services included; apply only if the manifest matches. Otherwise use a minimal equivalent transaction with the same backup/verify semantics. Verify on-disk hashes match the branch after install. Only restart the necessary bridge service and reload Home through the existing safe launcher lifecycle. Do not restart the radio, Wi-Fi, soundd, clockd, compositor or kernel unnecessarily. A bridge restart may affect in-flight calls; ensure idle and test afterward. Verify service-worker/cache migration `v0910-perf02` and new app.js URL `?v=perf02-lockstate`, actual loaded source, provider status and no stale mixed assets. Do not clear the whole browser profile or delete local user data to refresh the launcher.

## 4. Live acceptance matrix (owner physically present)

Use the owner to validate visible behavior, record PASS/FAIL/BLOCKED with timestamps and redacted evidence. A successful RPC or a screenshot alone is not sufficient. In particular do not test lock by artificially writing `lock-state.json` or setting DOM/local flags.

1. Current pattern lock: normal power/lock -> screen off -> wake -> correct pattern first try -> Home. Wrong pattern stays locked; PIN fallback wrong value stays locked and correct configured PIN releases normally. Do not change credential or policy. Verify provider, navdock, statusbar, Home and bridge launch results agree before and after each transition.
2. Lock immediately after unlock, repeat several cycles; real lock while desktop/native app visible must stay locked and hide chrome, including lock requests arriving during/after asynchronous unlock or reload. Verify no stuck local pending lock, no stale unlock replay, no second prompt and no unlock by tapping chrome. Verify native lock helper authentication and correct handling of any missing/rejected RPC. Do not force a failure by killing a critical service while locked without rollback.
3. While authenticated, warm Home/WebView reload; verify it returns to the desktop and no new locked state is written by startup initialization. Inspect state metadata/hash before/after. Legitimate screen-off/explicit lock must still require credentials. Repeat ensure-state through installed authenticated helper while unlocked and while locked; confirm state file bytes unchanged. No credential content in evidence.
4. Restart navdock alone using its supervised path while authenticated (do not kill compositor or whole session). Confirm renderer respawns, no duplicate PIDs, provider stays unlocked, correct Home and native topbar/dock/Quick Settings still work, Phone launches. Verify the same behavior for a controlled bridge restart, if safe, and no spontaneous relock on recovery. Compare sanitized timestamps and hash. Verify lock and unlock again afterward.
5. From unlocked Home open Phone, Messages, Contacts, Settings, representative GTK and PWA apps; repeat with previously running/minimized native app, Back/Home/Recents, drawer, notifications, Quick Settings and keyboard. No false "unlock the device" message, no wrong topbar, no duplicate chrome; touch and navigation work. From genuine lock, app launch is blocked under existing policy, including attempted activation/resume of existing windows. Preserve authorized incoming/emergency call behavior; do not alter emergency policy or make emergency test calls.
6. Wi-Fi and LTE: existing connection unchanged, DNS and approved ordinary data request succeed; verify current toggles/icons and Quick Settings. With owner consent validate normal non-emergency test call (e.g. owner-approved 1200 service), audio on currently configured path, and SMS if owner authorizes a recipient. No unintended calls or messages. Confirm no network daemon/kernel/modem changes. Test any existing incoming-call lock behavior with owner-approved controlled call. Record only outcomes, not contents/numbers.
7. Optional modes: offline fixtures already cover swipe/PIN/fingerprint logic; physically verify swipe-only and PIN-only only with owner consent, known recovery and documented reversible settings transition. Restore original pattern + PIN fallback; never delete existing credentials or force swipe mode. Fingerprint only if actual provider is supported and enrolled; otherwise report BLOCKED/unsupported, not PASS. Do not conflate tests with PERF-03 mode rendering/flicker work.
8. Reboot only after the above passes, confirmed safe recovery and owner present; fresh /run state must be locked in configured pattern mode, wrong credential fails, correct pattern and PIN fallback work, Phone opens, correct native chrome and LTE/Wi-Fi return. Do not flash or edit boot artifacts. Reboot to TWRP, boot loop, lost SSH, missing UI or unlock regression is failure, not success. Stop and use documented safe rollback/recovery; avoid repeated blind reboots.
9. Measure baseline vs candidate startup/reconcile latency and app launch latency if practical; report raw measurements and method, don't invent percentages or call behavioral fixes performance speedups.

## 5. Failure and rollback gate

If lock bypass, false locked state, inability to unlock, bad PIN fallback, app launch refusal, chrome duplication, unstable system, degraded networking/call/audio, credential loss or missing recovery occurs: stop acceptance, restore the exact backed-up runtime files and required service state using recorded rollback. Re-verify known-good baseline with owner. Diagnose logs and source, patch on the same feature branch and re-run all tests before redeploying. No deleting credentials/state to manufacture success. If no owner is available for physical verification, leave PR draft and report tests BLOCKED. If original lock failure persists after fix, capture provider vs native vs local states and trace writer; do not conclude success from tests alone.

## 6. Commit, push, and PR report

After tests and authorized live deployment, update `docs/performance/02-lock-state/README.md` or add sanitized `DEVICE-ACCEPTANCE.md` with original/new head, deployed file hashes, baseline and after state, test results, regressions, rollback location reference (no secrets), any blockers, and whether a further fix is needed. No private IP/key path or raw secrets in GitHub evidence. Commit only scoped files, `git diff --check`, review `git status` and `git diff origin/main...HEAD`, push to `origin cs/perf02-fix-locked-state` without force. Update existing draft PR #70 with exact results; do not create a duplicate PR. Mark ready only when all mandatory gates pass and owner can review. Leave merge to the owner. If unavailable, keep draft and be explicit. The final agent report must include commit SHA, PR URL, deployment/rollback details, test matrix, exact remaining problems, and next-step recommendation. Do not start PERF-03 on top of this branch.
