# Final reconciliation session — 2026-12-14 (night)

Branch cs/pwn-finger-breakthrough, base ba70e230. No merge to main, no version
bump, no release. Four commits pushed (1c27922f..31dd89f4).

## Runtime preservation (verified at connect + at end)

- boot_id cc2d508c-447a-4f7c-9395-f2318373fed5 (unchanged from prior session).
- tzdaemon (`/vendor/bin/tzdaemon --log=file --verbose=dbg`), tzts_daemon
  (`/vendor/bin/tzts_daemon`) and propcore (`/tmp/propcore`) all still running.
- Secure EFS `/dev/sda3` read-only at /mnt/vendor/efs and the compatibility
  chroot; Gatekeeper SID anchor (`...GATEKE.../2147483648`) observed read-only
  (names/sizes only).
- ZeroTier c1ab327d70 ONLINE; SSH functional. RAM ~5.6 GiB available.
- Deployed fingerprint_provider still fail-closed (sha256 b5d22e62…), bridge
  active, PIN fallback state intact. No runtime restart performed.

## What this session changed (implementation, offline + on-device Linux)

1. Fixed propcore.c property-service framing: removed a spurious 4-byte `serial`
   field that shifted every SET name/value by four bytes ("or.tzdaemon" vs the
   correct "vendor.tzdaemon"). prop_msg now matches the AOSP wire ABI (cmd +
   name[32] + value[92] = 128 bytes, `_Static_assert`-locked) and SET frames are
   validated (cmd/name/value bounds + NUL-termination); malformed frames get an
   error reply instead of an unconditional ack. NOT redeployed to the running
   runtime (owner-gated safe restart).
2. Completed the BAuth backend surface: packed 69-byte `hw_auth_token_t`,
   `bauth_token_is_valid`, and fail-closed `bauth_enroll_init/do/final`,
   `bauth_identify_init/do/final`, `bauth_cancel` over the verified TCI framing.
   Invalid tokens are refused before any transport; TA app status != 0 maps to
   ACCESS_DENIED. No biometric result is produced in normal world.
3. Added offline regressions: test_propcore_msg.c, test_bauth_token.c; hooked
   into offline-preflight.sh and release-preflight CI.

## Regression results

- Python 33 PASS (pwn-finger + pin/v086/perf02 + A80 + A84).
- Native C on-device aarch64 glibc 2.42: 9/9 PASS + UBSan PASS. ASan unavailable
  on this device (fixed-shadow mmap limitation documented).

## Decisive blocker (evidence-backed)

Physical enrollment requires a genuine 69-byte `hw_auth_token_t` minted by the
GATEKE (Gatekeeper) TA after private owner PIN verification (verbatim TA
strings: `dev://gatekeeper_driver`, `GetKey`, `CreateAuthToken`,
`IntegrityCheckAuthToken HMAC Fail!!`, `challenge != hat->challenge`). Nuxel's
scrypt PIN is a separate credential and is not a substitute. See
20261214-enrollment-authorization-gate.md.
