# DARK FORCE WoNQ — Blue Pulse integration + Gatekeeper blocker (2026-12-15)

Target: SM-G975F beyond2lte / Exynos9820 / QBT2000 / TEEGris 3.1, via ZeroTier SSH root@10.11.12.99.
Worktree: cs/pwn-finger-breakthrough (6 local commits ahead, JC Denton Blue Pulse commit 936c33e2 retrieved byte-identical).

## 1. Runtime state after clean reboot (verified)
- boot_id 7d13c016-6180-4f02-98e6-f70dbf26cff5, kernel 4.14.253, uptime ~14 min.
- nuxel-fp-ree-runtime.service active (running): propcore + tzdaemon(Ready) + tzts_daemon(Ready) in chroot.
- /dev/qbt2000_fd + /dev/qbt2000_ipc present; FINGERPRINT TA 5.1.0.2 opens (origin 4), Prepare cmd 1 OK.
- /dev/sda3 EFS ro (ro,nosuid,nodev,noexec,relatime,norecovery); chroot EFS bind absent at boot (empty dir), matching boot-persistent fail-closed runtime.
- fp-tool --status: bauth_open origin=4, bauth_prepare origin=4.
- gk-tool --status: gk_open_session origin=4.
- Bridge fingerprint status: state READY, supported=true, ready=true, enrolled=true, enrollment_record_verified=true, sensor QBT2000 geometry center (0.5, 0.88).
- Existing enrollment preserved: GATEKE SRT objects intact (547fd956 @02:08 with 03:09 data, 55c780a9 @03:28), gatekeeper-handle.bin 58B 0600, fingerprint-enrolled-state.json enrolled=true QBT2000 secure_world_enroll_success.

## 2. Blue Pulse integration (objective 2) — DONE (worktree, not yet deployed)
- fingerprint-blue-pulse.css retrieved byte-identical to 936c33e2; border-radius adjusted 50% -> 50%/42% to hug the physical QBT2000 oval (matches every existing scanner ring).
- Linked into Settings (index.html) and Home (index.html).
- Wired .nuxel-fp-pulse + data-fp-visual/data-fp-visible lifecycle:
  - Settings: fp-enroll-sensor-anchor (enrollment overlay) + sec-fp-oval (card). setFpBluePulse() maps genuine backend-derived states: touch->acquiring, lift->processing, success->matched, error->rejected, else ready; hidden->invisible; unready->unavailable.
  - Home lockscreen: lockscreen-fingerprint-ring via _fpPulse()/ _fpPulseFromStatus(): ready/acquiring/matched/rejected/unavailable, driven only by bridge authenticate result + status.
  - Home enrollment mirror: fp-glass-sensor via applyState(): touch->acquiring, lift->processing, success->matched, error/retry/cancelled->rejected.
- Touchscreen events never manufacture sensor feedback or success (all states derive from backend driver events or provider status).

## 3. Recognition (objective 3) — the Gatekeeper blocker REMAINS and is genuine
Live verify probe (PIN 3838, fresh pre-enroll challenge, enrolled handle):
  gk-tool --verify ... -> "gk_verify failed result=0xffff0000 origin=4"
Kernel Secure-World trace:
  gatekeeper [ERR] gk_check_throttle timeout-diff = 84285509
  gatekeeper [ERR] gk_ver_curr_pwd throttle remaining_time = 84285509
Two probes 80 s apart: remaining_time 84285509 -> 84205544 (delta 79965 ms ~ 80 s).
=> remaining_time DECREASES 1:1 with wall clock. This is a GENUINE, time-based,
   EFS-persistent Gatekeeper throttle (~23.4 h remaining), NOT a
   trusted-clock misinterpretation. RTC is correct (2026-12-15). The throttle
   check runs BEFORE the PIN comparison, so even a correct credential is refused.

## 4. Safety invariants preserved
- My verify probes DID NOT mutate SRT: all GATEKE data_chunk mtimes unchanged
  (newest 55c780a9 @ Dec 15 03:28, before this session); no new object; the
  counter was not incremented (probes failed at pre-PIN throttle gate).
- fingerprint-enrolled-state.json, gatekeeper-handle.bin, biometric-unlock.json
  (enabled:false) unchanged.
- 50-fp-enrollment-window.conf drop-in still present (bridge runs with
  NUXEL_FP_{NATIVE_ENABLED,QUALIFIED,STORAGE_READY}=1); production unlock still
  disabled (unlock_supported=false, match_supported=false, test_supported=false).

## 5. Regression baseline (local Mac)
- pytest tests/pwn-finger/test_fail_closed.py + test_vendor_inputs.py + test_a80_lockscreen.py: 47 passed.
- tests/pwnage45000/test_pwnage45000.py: ALL PASS (92).
- node --check settings/app-affecting JS: OK. test_fp_enroll_ui.js: FP_ENROLL_UI_TESTS_PASS.
- git diff --check: OK.

## 6. Precise blocker (reported to owner)
Genuine Gatekeeper authentication throttle (~23.4 h remaining, EFS-persistent,
survives reboot). Fingerprint unlock remains disabled. PIN (3838 fallback) and
pattern fallback remain intact. No counter reset, credential replacement, secure
time manipulation or authentication bypass was attempted.

## 7. Blue Pulse cooldown prep (fix18) — Section 1 + Section 2 (2026-12-15)

### 7.1 Offline preview + CSS lifecycle (Section 1)
- Commit 40aabf97 (tests/pwn-finger/blue-pulse-preview.html) retrieved; byte-identical
  to worktree copy (git show == worktree diff: IDENTICAL).
- Loaded via file:// in headless Chromium (Playwright): all 9 self-checks PASS in
  normal and reduced-motion modes. Independent assertions also PASS:
  - penguin artwork loads (naturalWidth=1024, complete=true, RGBA 1024x1024).
  - oval geometry 50%/42% preserved (border-radius on #sensor and .nuxel-fp-pulse::before/after).
  - ready: static (no breathe). acquiring/processing: nuxel-fp-breathe 2s infinite + nuxel-fp-wave.
  - matched: finite success ring. rejected: finite red pulse. hidden/unavailable: both layers stop, opacity 0.
- Preview NOT deployed to production PWA (stays in tests/pwn-finger only).

### 7.2 Visual state mapping correction (Section 2) — DONE (worktree, not deployed)
The lockscreen previously set "acquiring" synchronously in tryFingerprint() BEFORE
the fingerprint/authenticate RPC resolved. Corrected:
- CSS (fingerprint-blue-pulse.css): added three new states — `waiting` (static,
  slightly brighter armed halo; NOT breathing), `cancelled` (stop), `timeout` (stop).
  Only `acquiring`/`processing` retain the breathing nuxel-fp-breathe + expanding ring.
- lockscreen-auth.js tryFingerprint(): on submit set `waiting` (not `acquiring`),
  message "Waiting for the scanner…". Result mapping: blocked/unavailable/unlock-disabled
  -> `unavailable` (stop + PIN fallback); genuine not-recognised -> `rejected`;
  backend/transport failure (catch) -> `unavailable` (fail closed, no red pulse).
- lockscreen-auth.js _fpPulseFromStatus(): `scanning` maps to `waiting` (was `acquiring`).
- app.js applyState(): `cancelled` -> `cancelled`, `timeout` -> `timeout` (were both `rejected`).
- pwange45000-settings.js setFpBluePulse(): added `cancelled`/`timeout` mappings;
  fpFinishFailure(message, visual) accepts kind; cancelled call sites pass `cancelled`;
  fpFinishTimeout() uses `timeout`.
- Touchscreen events/RPC submission still never manufacture contact/acquisition/match.

### 7.3 GNSS deployment conflict resolution (Section 3) — DONE (worktree, not deployed)
Deployed frontend mapping (via SSH root@10.11.12.99):
- deployed settings/index.html == cs/pwn-gnss-final HEAD index.html (byte-identical).
- deployed settings/location-maps.js == commit e9070eb2 (GNSS: enforce independent source policy).
- deployed geolocation.js + maps-core.js == v0.7.4-beta (stale older, mixed state).
- deployed bridge.py has set_source_policy (x2) + /usr/lib/nuxel/nuxel-bridge/location_source_policy.py present -> GNSS backend live on device.

Reconciliation applied to worktree (narrowly scoped, no eager deploy):
- settings/index.html: restored the 7-line GNSS source-policy control block
  (location-master/gnss/network/assistance + location-policy-save) that the
  fingerprint worktree edits had removed. Verified byte-identical to gnss-final.
- Adopted cs/pwn-gnss-final versions of GNSS-only frontend files:
  location-maps.js, geolocation.js, maps-core.js, qs.js. (These carry NO
  fingerprint-specific changes; my fingerprint branch never touched them.)
- Verified DOM/JS agreement: all 5 location-* control ids referenced by
  location-maps.js exist in reconciled index.html; node --check passes on all.
- Backend interface: location set-source-policy verb already live on device;
  fingerprint deploy must NOT overwrite GNSS backend (bridge.py location code,
  location_source_policy.py, systemd units) — noted as deploy-time guard.
- NOT adopted (out of fingerprint scope, separate GNSS branch deploy concern):
  bridge.py 289-line GeoClue reconciliation, location_source_policy.py,
  systemd geoclue units, qs.js already adopted frontend-only.
- geolocation shim JS test: ALL PASS (18 assertions).

### 7.4 Recognition test preparation (Section 4) — AUDITED (no live auth today)
Audited the legitimate Gatekeeper verify + fingerprint recognition path offline:
- Token/credential boundary (services/nuxel-bridge/src/native_tee_backend.py):
  credential passed via stdin ONLY (stdin_data=pin+"\n"), never argv/env/log.
  gatekeeper_verify mints hw_auth_token_t to 0600 file (69B), never returned/logged.
  fingerprint_authorize_identify binds token to fresh FINGERPRINT pre-enroll
  challenge; detail string sanitized ("never ever exposing PIN or token").
- Provider (fingerprint_provider.py test/verify/authenticate): unlock=True refused;
  single-use nonce (secrets.token_hex(16)); credential scrubbed in finally;
  matched requires MATCH_SUCCESS + bauth_identify_init/final origin=4 status2=0
  + nonce equality; authenticated ALWAYS False while production unlock off.
  _refuse_match returns authenticated:false, secure_provider_unavailable.
- Settings UI (pwange45000-settings.js fpVerifyRun): type=password input
  autocomplete=off/autocapitalize=off/spellcheck=false; credential scrubbed (input.value='')
  before authorityCall('fingerprint','verify',{unlock:false,...}); box hidden immediately
  -> no double submit; single manual wire('sec-fp-verify-run', fpVerifyRun); no
  setInterval/setTimeout retry on verify (enrollment poll is separate, read-only).
- No auto double-submit: verify is single-fire manual; lockscreen tryFingerprint
  interval (1.5s) only targets unlock:true authenticate (always refused), not verify.
- Test coverage present (tests/pwn-finger/test_fail_closed.py):
  test_req5 (masked credential UI, scrub-before-bridge, no echo),
  test_req6 (no plaintext/argv/log leak), test_settings_does_not_supply_default_pin,
  test_native_integration_gaps..., test_authorize_enrollment_is_gated...
- Tomorrow recognition: owner credential -> Settings > Security > Fingerprint >
  Verify finger (single private entry). ZERO credential verification performed today.


### 7.5 Final offline regressions (Section 5) — RESULTS (all offline, zero live auth)
Native C (clang + UBSan, halt_on_error=1, macOS):
  context-reply, context-lifecycle, client-abi, uuid-parse, bauth-token,
  gatekeeper-client, propcore-msg, relay-fixture, client-rejections: ALL PASS (9).
  compile-only: bauth.o, sha256.o, gatekeeper.o, client.o, propcore.o: ALL PASS.
  memory-lifetime: requires GNU ld --wrap (Linux); skipped on macOS (preflight
  script itself documents Linux-only for native suite). Code unchanged by this session.
Python (pytest): fail_closed + vendor_inputs = 47 passed;
  security_provider_pin_fallback = 8 passed; lock_security + lock_state = 10 passed.
  PWNAGE-45000 (script): ALL PASS (92). A84 security presets: ALL PASS.
  A80 lockscreen: ALL PASS. py_compile of all backend modules: OK.
JS: fp_enroll_ui = FP_ENROLL_UI_TESTS_PASS; lockscreen_pin_verify_as = 2/2;
  geolocation shim = 18 assertions ALL PASS; node --check on all modified JS: OK.
Plus Blue Pulse Playwright CSS lifecycle (Section 1): 9 self-checks + independent
  assertions ALL PASS (normal + reduced-motion).
git diff --check: CLEAN.

Runtime readiness (device, read-only SSH audit):
  EFS /dev/sda3 = ro (protection intact). nuxel-fp-ree-runtime.service = active.
  ZeroTier = ONLINE (c1ab327d70). fingerprint-enrolled-state.json = enrolled true
  (secure_world_enroll_success), gatekeeper-handle.bin 58B 0600 — both mtimes
  UNCHANGED today (Dec 15 03:59 / 02:08) => existing enrollment + Gatekeeper
  credential PRESERVED. lock.json = mode pattern + fallback_pin_verifier present
  + failures 0 + locked_until 0 + attempt_policy unlimited => PIN/pattern
  fallback intact. Production fingerprint unlock still disabled in code
  (fingerprint_provider unlock_supported=False, _refuse_match, api.py unlock:true
  hard-refusal) and device. Deploy backups present (fp-overlay, fp-recognition,
  enrollment-window, fp-done, dark-force-*) => reversible deployment.
  GNSS backend set_source_policy live on device (bridge.py x2 +
  location_source_policy.py); Vault/telephony/networking/SSH preserved (not touched).

ZERO live Gatekeeper credential verification performed today. No re-enrollment,
no deletion, no counter reset, no trusted-clock change, no token replay, no
authentication bypass. No git commits, pushes, flashes, or reboots.

### 7.6 Remaining blockers (Section 6)
- Genuine Gatekeeper authentication throttle remains (~23.4h from BAM17, expires
  ~Dec 16 2026 12:07 CET). Tomorrow's single owner-authorized recognition must
  wait until >= 12:30 CET.
- Production fingerprint UNLOCK remains disabled by design (fail-closed); only
  non-unlocking Verify finger recognition can be exercised tomorrow.
- Blue Pulse + GNSS reconciliation are ready in the worktree but NOT yet deployed
  (deferred to avoid initiating biometric authorization / regressing GNSS).
  Deploy path must exclude GNSS backend + use the already-reconciled GNSS frontend.
- memory-lifetime C test requires a Linux GNU-ld host (not macOS); unchanged by today.
