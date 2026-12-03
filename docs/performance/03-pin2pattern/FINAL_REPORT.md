# PERF-03 — Eliminate PIN-to-pattern boot flicker — Final Report

Branch: `cs/perf03-fix-pin2pattern`
PR: https://github.com/illdynamics/nuxel/pull/71
Base: `c2f81b11ba3a0a4e9662e112617ac99f821cb82c` (main, v0.9.12-beta, PERF-02 merged)
Offline implementation commits:
- `9e1c5099d204ea3738ce202e76053b77cc713dc4` — render confirmed unlock method without guessed PIN
- `c51a33da5709019a5eb001e979cbfb87c627e9a2` — bound mode reads and test lockhead lifecycle

## Root cause (fixed)

On transport failure the old lock surface fabricated a PIN presentation, then a
3-second reconciler repainted the configured pattern (the visible "PIN → pattern"
flicker on a cold boot while the bridge was still warming). The same reconciler
unconditionally reverted a deliberate PIN-fallback selection, and multiple
status paths (`show`, `refresh`, periodic reconciliation) could race and reset
the open panel. `lockscreen.js` additionally re-interpreted late status replies
independently of the auth surface, re-deriving a "swipe" or "PIN" handle over a
live credential panel.

The fix replaces these with a single reducer: unknown mode is neutral (existing
lockhead, no credential panel, no direct-swipe), a tap/swipe before status is
known only queues a panel open, status is confirmed by the real security client
(`NuxelSecurityLock.call`), late replies from older lockscreen lifecycles are
ignored, same-mode refresh preserves input, an explicit PIN fallback persists,
and hide cancels the read-only observation. Cancellation/abort is scoped to the
`security/status` read only — credential submission, lock, unlock, enrollment and
policy writes are untouched. A 12-second deadline bounds the read-only status
call; no credential RPC is subject to it.

## Files changed

Six runtime files (plus a deterministic fixture and this report). Runtime mapping:

| Repository path | Target path | Installed SHA-256 |
|---|---|---|
| `pwa/nuxel-home/js/lockscreen-auth.js` | `/usr/share/nuxel/pwa/nuxel-home/js/lockscreen-auth.js` | `07944d2a602b7b44b3b552ab15cbe3a2ff67ced0187168a65498b0965c5b6ef7` |
| `pwa/nuxel-home/js/lockscreen.js` | `/usr/share/nuxel/pwa/nuxel-home/js/lockscreen.js` | `e81042abde679f7048bcca8a447197b8b7f593062e6c8a8cebb17e46fdae07db` |
| `pwa/nuxel-home/js/security-lock.js` | `/usr/share/nuxel/pwa/nuxel-home/js/security-lock.js` | `821674f5c025f9d43e0bdf15eed07c507486c895c36022fc934a092c28b70b9a` |
| `pwa/nuxel-home/index.html` | `/usr/share/nuxel/pwa/nuxel-home/index.html` | `effc7e316db93f045c5ed07b11f9b89d8b11555ef1aeca88c0f5a1897ecc14d7` |
| `pwa/nuxel-home/sw.js` | `/usr/share/nuxel/pwa/nuxel-home/sw.js` | `8bf515ca5a378a4f8088583b268a3e51a48bfa470e057720be38a7a2eb46a8ac` |
| `pwa/nuxel-home/manifest.json` | `/usr/share/nuxel/pwa/nuxel-home/manifest.json` | `c4e9934e13808dcb905d1abbd546824fe2d0c2238df095ecca67fd5b9ae3cbb2` |

Cache version `v0912-perf03`, script URL suffix `perf03-mode`. Release version is
preserved (`0.9.12-beta`) in this change; the separate v0.9.13-beta release bump
is a metadata-only follow-up.

## Offline tests

All gates run **before** install. Syntax/parse/manifest checks pass; the
deterministic `tests/perf03/test_mode_startup.js` reports **23/23 PASS**.
Existing suites pass. One test harness (`tools/s10plus/a45/test-lockscreen-unlock.js`
3 failures and `tests/pwnage_a84/lockscreen_modes.js` 1 failure) shows failures
that reproduce **identically on the base commit** in a temporary worktree — they
are pre-existing stale cache-busting regex assertions and a pre-existing
display-off re-lock case, not regressions from this change.

Commands and results:

```
node --check lockscreen-auth.js lockscreen.js security-lock.js sw.js   # PASS
python3 -m json.tool manifest.json                                     # PASS
node tests/perf03/test_mode_startup.js                                 # 23 PASS
node tests/perf02/test_lock_state.js                                   # PASS
python3 tests/perf02/test_lock_state.py                                # 4 OK
python3 tests/v086/test_lock_security.py                               # 6 OK
node --test tests/pwnage110000/test_lockscreen_mode_reconcile.js       # 8 pass (jsdom)
node --test tests/pwnage110000/test_lockscreen_pin_verify_as.js        # 2 pass (jsdom)
node tools/s10plus/a45/test-lockscreen-layout.js                       # ALL PASS
node tests/pwnage_a84/lockscreen_modes.js                              # 48/49 (1 pre-existing)
node tests/v086/lockscreen.js                                          # PASS
```

jsdom suites run with `jsdom@24` installed in an isolated `/tmp/jsdomtest`
directory (no production package-lock changes, no npm on the phone).

## Device preflight

Physical target verified as the intended Nuxel Linux phone, **not** recovery:
`aarch64`, kernel `4.14.253-gf7194c1d15ed-dirty`, uid 0, systemd `running`,
phoc Wayland compositor + `nuxel-pwa-host` (WebKitGTK 4.1) + `nuxel-bridge`.
The `os-release` "Windows 10 Enterprise" identity is the existing spoof layer and
was not modified. SSH via trusted key `~wicked/.ssh/wicked_wqn_id_rsa` with
`StrictHostKeyChecking=yes` (ed25519 pin present); the endpoint is
`10.11.12.99` (ZeroTier overlay). Redacted security baseline: configured
`mode=pattern`, `fallback_pin_set=True` (PIN fallback configured), `locked=false`
at first contact. Verified independent SSH path, stable power, and backup space
(44G free). Deployed files on first contact matched the **base** v0.9.12-beta
bytes — the PERF-03 fix had been committed but not yet installed.

## Deploy + rollback

Surgical six-file transaction (the broad `nuxel-deploy-live.py` /
`nuxel-live-install.py` paths were inspected and deliberately **not** run).
Timestamped root-owned mode-0700 staging and backup dirs on the device:
- staging `/var/backups/nuxel/perf03-stage-20261203T120615Z`
- backup `/var/backups/nuxel/perf03-20261203T120615Z` (pre-deploy bytes + owner/mode)

Source→target mapping confirmed against the web server docroot `/usr/share/nuxel`
(`NUXEL_WEBROOT`). Staged hashes re-verified on-device (`sha256sum -c`);
backup verified to match preflight installed bytes. Each target installed via
same-directory temp file + atomic `mv` preserving `root:root 0644`; SELinux
context `system_u:object_r:usr_t:s0` (enforcement `Permissive`). Rollback method
(`cp -a` backup → atomic install) tested in a scratch dir. Cache migration
completed via the existing `action reload-launcher` host action (not a kill-all);
warm reload left the unlocked session unlocked (no false re-lock).

## Real-device results

| Case | Result | Evidence |
|---|---|---|
| Cold boot: neutral lockhead, no PIN keypad before provider confirms mode | **PASS** | `mode=unknown panel=0 direct=0` at boot → `auth-mode unknown->pattern`; **0** `pinpad`/`data-pin` events in the entire boot log |
| First credential panel is the configured nine-dot pattern | **PASS** | `PANEL-CALL true pattern`; `panel=open mode=pattern` |
| Genuine pattern unlock through provider | **PASS** | `auth-submit via=pattern seq=9` → `auth-result success=true unlocked=true` → `reason=credential-verified` |
| Provider outage / bridge warm-up stays neutral (no fabricated PIN) | **PASS** | early-boot `Bridge not connected, using mock fallback` warnings produced `unknown`, never a PIN |
| Warm reload (unlocked) does not re-lock | **PASS** | reload → `locked=false` retained |
| Lock / relock | **PASS** | `action lock` → `locked=true reason=host`; subsequent pattern unlock restored `credential-verified` |
| PIN fallback (explicit owner selection) | **NOT TESTED** | requires owner to tap the PIN-fallback button and enter PIN; covered offline (`explicit PIN fallback … survive poll and wake`) |
| PIN-only / swipe / fingerprint | **NOT TESTED** | offline fixtures only (`pin`, `swipe`, `fingerprint` surfaces); live mode switching not performed to avoid touching the owner's stored credentials |
| Wi-Fi / LTE link after reboot | **PASS** | `wlan0` connected to the intended SSID; `rmnet0`/`rmnet1`/`nuxclat` UP |
| GUI (statusbar/navdock/Home) after reboot | **PASS** | statusbar icons `time/signal/wifi/hotspot`, dock+grid restored, `home:backend converged=1` |
| Voice/SMS/audio (real call/send) | **NOT TESTED** | no owner-approved safe test contact exercised in this run |
| JS exceptions / crash-loop | **PASS** | 0 `JS-error`/crash entries post-boot |

### No-PIN-flash proof (cold boot, measured)

Boot produced, in order:
1. `mode=unknown panel=0 direct=0` (neutral lockhead, no credential surface)
2. ~18 s later (bridge confirmed): `auth-mode unknown->pattern` (never any `pin`)
3. owner swipe: `PANEL-CALL true pattern`
4. `auth-submit via=pattern seq=9` → `success=true`

Zero PIN keypad renderings across the whole boot.

## Residual risk

PIN-only, swipe, and biometric surfaces, and live PIN-fallback entry were not
physically exercised (would require a Settings mode switch or owner PIN entry on
the glass) and are covered by offline fixtures only. Real voice/SMS/audio paths
were not re-verified in this run. The three pre-existing harness assertions noted
above are outside this change's scope.

## Rollback

Exact-file rollback: restore from `/var/backups/nuxel/perf03-20261203T120615Z`
(the pre-deploy six files + metadata) via `cp -a`, then re-trigger the Home
reload. Verified backup hashes match preflight installed bytes.
