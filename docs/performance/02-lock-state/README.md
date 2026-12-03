# PERF-02 — authoritative lock-state propagation

Base: main 0b875f0a19b27e3fb96844959d204df051c3b44f (v0.9.10-beta, PERF-01 merge).

## Causal path
- The shell-chrome supervisor calls nuxel-security-state-rpc before starting chrome, and after navdock exits. The previous ensure_state() always wrote locked=true. A dock crash/restart or repeated initialization could re-lock an authenticated session while Home was visible.
- app.js::_initLockscreen() also explicitly called lock('boot') on a warm WebView reload.
- The provider status, native dock/statusbar and bridge native launch gate observe the same provider-owned state file. Fix its producer rather than using chrome visibility or a stale UI cache as authentication authority.

## Changes and invariants
- Valid provider-owned schema-1 boolean state is retained without touching its bytes. Missing/malformed state is fail-closed in all modes; ensure-state initializes it locked. A real reboot clears /run and starts locked. Explicit lock/unlock RPCs still own transitions.
- Home uses ensure-state on init; local reconciliation discards results that predate newer lock/unlock transitions. A requested local lock cannot be canceled by an unlocked observation while its write is pending. A confirmed locked result settles a missing Home lock reply.
- Home asset/cache metadata bumped. No PIN, pattern, biometric, KDF, keyring, telephony, radio, native chrome or kernel logic changed.
- No bypass of native lock guards. No credential changes or fallback changes. No persistent state migration.

## Offline evidence
- Patched security_provider.py Git blob 615b68b7a83d6309a97cebf25c20c0d643a15812 and tests/perf02/test_lock_state.py blob 8b1d78bd9ea91a8f289dc33a46658b9dac95041f both reproduced locally, verified with git hash-object.
- python3 -m py_compile: PASS.
- python3 tests/perf02/test_lock_state.py: PASS, 4 tests; all four cold-boot modes, invalid data, repeated init, pattern and PIN fallback.
- python3 tests/v086/test_lock_security.py: PASS, 6 tests; existing lifecycle and fake biometric-provider coverage.
- JavaScript parser: app.js and sw.js PASS; manifest JSON parsed.
- Isolated JavaScript prototype fixture: 8 assertions PASS, using actual branch candidate code. Run node tests/perf02/test_lock_state.js on the full checkout.

## Device gate
Still requires actual native Home, screen off/on, pattern + fallback, swipe/PIN if safely testable, biometric only if genuinely supported, dock and bridge restart, foreground native apps, radio, audio and GUI regression tests. No real device or compositor exercised in chat. Do not mark the PR ready until physical verification. For a failed lock RPC with no authoritative locked confirmation, the local pending gate remains fail-closed; diagnose the native helper and transport instead of clearing it or fabricating an unlock. Existing native lock helper authentication and display grace logic must be verified on device; no changes to those paths here. Never remove credentials or reset the lock method to make a test pass.

## Native lock helper authentication (device-verified)

`nuxel-security-lock-rpc` (invoked by `nuxel-pwa-host.c` when a GTK/Flatpak
window covers Home) previously posted `security/lock` with no bearer token. On
the shipped image (`HTTP_MODE != dev`) the bridge's `_verify_auth()` answers
`401 unauthorized` for every token-less RPC, so the authoritative lock was
silently dropped and the provider stayed unlocked while a native window hid
Home. Confirmed live on the S10+ (`HTTP_STATUS=401`).

The helper now mints a Home-scoped token through the device launcher secret
(`POST /api/v1/auth/app-token` with `X-Nuxel-Launcher-Secret`, then
`Authorization: Bearer`), the identical authenticated path already used by
`nuxel-security-state-rpc`. A loopback origin is never treated as identity; a
mint failure leaves the request unauthenticated and the helper reports the lock
as not persisted rather than inventing one. The success check is tightened to
`success is True and locked is True` (the provider `lock()` answer), never
`success is not False`. Covered by `tests/perf02/test_lock_rpc_auth.py`.
