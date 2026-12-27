# DARK FORCE WoNQ — one-shot readiness (2026-12-16 ~14:03 CET)

Target: SM-G975F beyond2lte / Exynos9820 / QBT2000 / TEEGris 3.1.
Worktree: cs/pwn-finger-breakthrough @ 379e7641. SSH root@10.11.12.99.

## Cooldown verification (non-mutating, no credential auth used)
- Current time 14:03 CET, past the 12:07 CET estimated expiry and 12:30 CET gate.
- GATEKE SRT store newest object mtimes = 2026-12-15 03:28 CET. NO mutation
  since. No evidence of a subsequent cooldown extension.
- No gk-tool/fp-tool process running; no stuck/leftover authentication.

## Runtime + readiness (non-mutating probes only)
- boot_id d1358eea (current boot, unchanged this session).
- nuxel-fp-ree-runtime.service active; tzdaemon + tzts_daemon + propcore all Ready.
- /dev/qbt2000_fd + /dev/qbt2000_ipc + /dev/tzdev + /dev/tziwsock present.
- EFS /dev/sda3 ro (protection intact).
- biometric-unlock.json enabled:false.
- gatekeeper-handle.bin 58B 0600 present (existing credential preserved).
- fingerprint-enrolled-state.json enrolled=true, source=secure_world_enroll_success,
  sensor QBT2000, template tee_secure_world (existing enrollment preserved).
- lock.json failures=0, locked_until=0, mode=pattern, fallback_pin_verifier present
  (PIN/pattern fallback intact).

## Live TA session probes (read-only; NOT verification)
- fp-tool --status: bauth_open origin=4, bauth_prepare origin=4 (PASS).
- fp-tool --pre-enroll: bauth_pre_enroll origin=4 status2=0 out_len=8 (PASS).
- gk-tool --status: gk_open_session origin=4 (PASS).

## Phase 1 test results (all PASS)
- Extended Blue Pulse animation fixture (Playwright/Chromium): ALL PASS
  (no-preference + reduced-motion, lifecycle + independent assertions).
- GNU-linker memory-lifetime test (native aarch64 Linux, gcc GNU ld): PASS
  (plain + UBSan).
- Single-flight guard + no-auto-retry: test_one_shot.py 7/7 PASS.
- geolocation shim: 21/21 PASS (GNSS/location intact).

## Deployment verification
Frontend + backend + tools all match worktree HEAD except:
- lockscreen-auth.js: deployed has VERSION v0.9.47-beta vs worktree v0.9.73-beta
  (cosmetic string only; logic byte-identical otherwise).
- gk-tool deployed = current source (sha match). fp-tool deployed (Dec 15) is
  behaviorally identical to current-source rebuild for --status/--pre-enroll.
Bridge env: NUXEL_FP_NATIVE_ENABLED/QUALIFIED/STORAGE_READY=1 +
NUXEL_FP_OWNER_VERIFY_WINDOW set. Production fingerprint unlock disabled.

## Next (owner-gated)
Open owner-storage-window (EFS rw for 600s) then owner performs ONE private
Gatekeeper verification via Settings > Security > Fingerprint > Verify finger.
ZERO credential verification performed this session.
