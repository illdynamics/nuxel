# PWN FINGER BREAKTHROUGH — testing plan

## Negative/regression (must stay green, run this session)

- tests/pwn-finger/test_fail_closed.py (15)
- tests/pwnage110000/test_security_provider_pin_fallback.py + pin/v086/perf02 (18)
- tools/fingerprint C lifecycle + teegris-context.h fixture (tests/pwn-finger/test_context_lifecycle.c)
- A80 (jsdom keypad) + A84 + py_compile + node --check + git diff --check
- Known unrelated failure (tests/pwnage110000/test_phone_ui_fixes.py navdock) out of scope.

## New offline qualification (Route B/A, synthetic fixtures only)

- libteecl glibc port: context/session/invoke struct round-trip vs a mock
  transport; malformed/is-short replies rejected; SCM_RIGHTS fd-pass framing.
- tzdaemon port: TS_CMD_* encode, srt path construction, obj_info/obj_attr/
  data_chunk framing, JOURNAL length-prefix + SO magic, fsync, rollback.
- tzts_daemon port: TEECS_OpenSession image delivery framing, driver-TA list.
- All fixtures operate on an EMPTY isolated backing dir; NEVER the live srt.

## Live acceptance (separate owner approval, preserve srt)

- Storage readiness: secure-world "Trusted storage is not ready" -> not emitted;
  no error from prepare; driver TAs accepted. Observe via dmesg + probe only.
- Fingerprint TA session opens (G5) without enrollment.
- Then foreground Settings -> Security -> Fingerprint; owner physically enrolls;
  real progress; verify non-unlocking match; then lockscreen loop (60s owner touch).

## Negative physical / edge matrix (post-unlock)

enroll reject unenrolled finger, no-finger, cancellation, timeout, stale/replayed
result, deletion/re-enrollment, suspend/resume, backend crash + unavailable,
PIN fallback, 10 consecutive unlocks, CPU/mem/idle-power, network continuity,
no regression to other Nuxel. Reboot persistence separately approved.

## Metrics to record

RAM/CPU/startup/latency/overhead for any compatibility runtime; enrolment latency;
match latency; idle power delta. Distinguish measured vs estimated.
