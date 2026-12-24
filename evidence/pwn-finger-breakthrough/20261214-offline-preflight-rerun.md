# Offline preflight re-run — live results (2026-12-14, f9504b84)

Branch cs/pwn-finger-breakthrough HEAD f9504b84 (matches origin). Re-ran the
offline-only, CI-parity regression against the CURRENT branch (not a prior
commit). No TEE hardware, service, loader, or live biometric operation was run
as a side effect; all outputs are synthetic/mock only.

## Native C (on-device, aarch64 glibc 2.42, genuine Linux compile+run)

Compile flags: -std=c11 -O2 -Wall -Wextra -Werror -Itools/fingerprint.

Build-only (compiled, NOT executed):
- teegris-context-probe.c          PASS (compile)
- teegris-client.c (.o)            PASS (compile)
- tzts-loader + teegris-client     PASS (compile+link)
- bauth.c                          PASS (compile)
- bauth-probe.c                    PASS (compile)

Runtime tests (compiled + executed) — all PASS in BOTH plain and UBSan builds:
- context-reply                    PASS / UBSan PASS
- context-lifecycle                PASS / UBSan PASS
- client-abi                       PASS / UBSan PASS
- uuid-parse                       PASS / UBSan PASS
- relay-fixture                    PASS / UBSan PASS
- client-rejections                PASS / UBSan PASS (links real client)
- memory-lifetime                  PASS / UBSan PASS (links real client, wrapped)

UBSan: -fsanitize=undefined -fno-omit-frame-pointer, UBSAN_OPTIONS=halt_on_error=1.

ASan: intentionally NOT exercised on this aarch64 device — the fixed
0x040000000000 shadow-memory mapping fails at load (known device-specific
limitation). UBSan coverage is recorded separately; a compatible host ASan run
remains for a suitable environment. No UBSan pass is reported as ASan coverage.

## Mac (Darwin) Python/JS regression

- py_compile (fingerprint_provider/security_provider/api/a80 fingerprint-enroll)
  PASS
- node --check settings (pwange45000-settings.js)          PASS
- node --check lockscreen-auth.js                          PASS
- pytest (fail_closed, vendor_inputs, pin_fallback, lock_security,
  lock_state)                                             33 passed
- A80 lockscreen                                           ALL PASS
- A84 security presets                                     ALL PASS
- JS pin verify (tape)                                     # fail 0

## git diff --check
PASS (no whitespace errors). Working tree has no tracked modifications.

## Non-claims
All rows are diagnostic/synthetic. No enrollment, match, unlock, readiness, or
deployment is established by any of the above. The production provider remains
fail-closed; synthetic fixtures are isolated from deployed authentication
services.
