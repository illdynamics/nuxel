# NUXEL — Final Mobile Stack Acceptance (Stage 06/07)

Date: 2026-12-08. Branch: cs/mobile-stage06-speaker-endgame (PR #109).
Concise, truthful ledger. Companion JSON: FINAL_MOBILE_STACK_ACCEPTANCE.json.

## Completed this mission
- Live reconciliation of the native LTE/IMS stack (SIM, LTE data-bearer, IPv6,
  DNS, IMS SIP registration, VoLTE availability) — all healthy on the live device.
- Fixed `GetCapabilities` hardcoded `volte=false`/`voice=call-control-only`.
- Fixed call-manager default-route drift vs `NUXEL_CALL_DEFAULT_ROUTE`.
- Root-caused and fixed the inbound "could not answer" regression (test-harness
  ACK timing race; production FSM was correct).
- Added `cancel-in` and `hangup-conn` inbound lifecycle regression scenarios.
- Verified radiod.c / call_manager.c compile clean on-device (syntax-only).

## NOT completed (blocked / owner-required)
- Physical reboot acceptance (REBOOT_PERSISTENCE) — PENDING_WEBKIT_BUILD_PROTECTION.
- Owner-present outbound 1200 acoustic acceptance — NOT RUN (owner absent).
- Two-way voice / built-in mic uplink OWNER_CONFIRMED_PASS — PENDING (owner absent).
- SMP TX/RX live test, mobile-data toggle transitions — PENDING owner/authorization.

## Deferred (never marked PASS)
EARPIECE/JACK/USB-C/BLUETOOTH call audio = DEFERRED.
EMERGENCY_CALLING = NOT_QUALIFIED.

## Hard safety ledger
Emergency calls placed: 0. Unauthorized calls placed: 0. Autonomous dials:
only the literal 1200 (none executed this session). SMS sent: 0. Reboots: 0.
Production route/mixer writes: 0 (source-level changes only, not yet deployed).
