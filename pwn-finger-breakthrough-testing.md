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

## Client defect fixes (this session, Priority zero)

- tg_register_shared_memory: reject double registration (imp already set) with
  TG_ERROR_BAD_STATE; validate page-aligned size BEFORE device I/O and guard
  the +offset round-up against uint64 overflow.
- tg_allocate_shared_memory: reject sizes >= SIZE_MAX/2 before mmap.
- test_teegris_client_rejections.c extended to lock in both guards; the
  conn_data marshalling was verified to exactly mirror the Samsung kernel
  tzdev_teec_prepare_connection_data() (GROUP/GROUP_APPLICATION copy 4 bytes,
  all other methods ignore) — no change needed there.
- All strict builds (-std=c11 -O2 -Wall -Wextra -Werror) and ASan/UBSan pass;
  native aarch64 glibc 2.42 build re-verified (NEEDED libc.so.6 only).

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

## Update — 2026-12-14 (night)

### New offline tests added this session

- `tests/pwn-finger/test_propcore_msg.c` — Bionic property-service SET-frame ABI
  (prop_msg == 128 bytes, no serial field) + semantic validation; locks in the
  fix for the 4-byte-shifted property names.
- `tests/pwn-finger/test_bauth_token.c` — `hw_auth_token_t` is exactly 69 packed
  bytes; `bauth_token_is_valid()` rejects NULL/zeroed/wrong-version/zero-HMAC
  tokens; `bauth_enroll_init()` fails closed (BAD_PARAMETERS / ACCESS_DENIED)
  without invoking transport.
- Both hooked into offline-preflight.sh and release-preflight CI (plain + UBSan).

### Re-run results (this session, verbatim)

- Python: 15 (tests/pwn-finger) + 18 (pin/v086/perf02) + A80 + A84 all PASS.
- Native C (on-device aarch64 glibc 2.42): 9/9 PASS (context-reply/lifecycle,
  client-abi, uuid-parse, propcore-msg, relay-fixture, client-rejections,
  memory-lifetime, bauth-token) + UBSan all PASS. ASan remains unavailable
  (fixed-shadow mmap limitation on this aarch64 device; UBSan covers the suite).
- Live reference runtime preserved: tzdaemon/tzts_daemon/propcore remain running,
  boot_id cc2d508c unchanged, ZeroTier ONLINE; provider still fail-closed
  (sha256 b5d22e62…), PIN fallback intact.


## Gatekeeper connectivity handoff — 2026-12-14

Baseline `43dd6d95`: the original Samsung GATEKE application is reachable
(session-open result 0, trusted-application origin 4, firmware banner 3.500).
The prior agent reported 10 native C tests in plain and UBSan modes and 34
Python tests on macOS, with A80/A84 and JavaScript checks. The reported numbers
are historical, not CI results for a new revision. ASan remains unqualified
on the target. No owner credential verification, enrollment authorization,
physical acquisition, match or unlock has been demonstrated.

### Regression evidence before owner interaction

Run the offline-only preflight on an appropriate Linux host from the exact
revision under test. Record its exit status and final PREFLIGHT_RESULT line.
A successful compiler invocation or filtered log is not a successful suite.
If capturing output with tee, use Bash pipefail and preserve the actual
runner status; do not record a PASS unless the runner returned zero and the
final marker identifies the tested revision. Use the independent UBSan mode;
do not infer ASan coverage. Record a dirty tree as such. Never execute the
diagnostic/loader binaries as part of this offline suite.

### Readiness and owner-facing sequence

- Gate A: reconcile running component provenance, boot identity and health.
- Gate B: confirm isolation, authorized service identity and recovery. The
  property-service fix was not deployed in the last documented session;
  read-only EFS and a chroot are not proof of secure-state isolation.
- Gate C: partial only. Session opening and version reporting succeeded;
  the supported vendor interface and its failure/cancellation behavior must
  be qualified. The experimental client is not a working credential verifier.
- Gate D: pending. Require supported owner authentication with private
  on-device credential entry, specific approval for protected-state effects,
  and legitimate secure authorization. Do not equate the independent Nuxel
  PIN with the Samsung credential, modify credential state as a shortcut,
  or export authentication material. Keep the provider fail-closed.
- Gate E: only after A–D, present Settings > Security > Fingerprint on the
  actual device and ask the owner to follow the legitimate on-screen
  instructions. No simulated touches or progress.
- Gates F–G: genuine non-unlocking match and negative checks precede normal
  lockscreen testing. Use independent private PIN recovery on failure.
- Gates H–J: repeatability, recovery, sustained operation and separately
  approved reboot persistence. Record explicit PASS/FAIL/PENDING for each;
  do not infer acceptance from the absence of an error in a diagnostic log.

Preserve existing credentials, network/SSH, the independent PIN path and
the fail-closed provider. Do not record secrets or raw biometric/authentication
material. No release, main merge, flash or routine reboot.
