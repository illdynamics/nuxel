# Native build validation on target (aarch64 glibc 2.42)

Date: 2026-12-14. Non-mutating validation only; no secure-world operation, no
storage write, no live TA load.

## Result
The new native client (teegris-client.c/.h) and secure-driver loader
(tzts-loader.c) were compiled ON the target device (SM-G975F, aarch64, glibc
2.42, gcc present) and both ABI conformance tests passed natively:

- cc -std=c11 -O2 -Wall -Wextra -Werror -c teegris-client.c  -> client.o OK
- tzts-loader.c + teegris-client.c -> tzts-loader.native OK
  - file: ELF 64-bit LSB executable, ARM aarch64, interpreter /lib/ld-linux-aarch64.so.1, GNU/Linux 3.7.0
  - readelf NEEDED: libc.so.6 ONLY (zero Android/Bionic dependencies)
- test_teegris_client_abi.c -> PASS (native aarch64)
- test_tzts_uuid_parse.c -> PASS (native aarch64)

## Meaning
- The wire ABI structs (iw_messages.h / tz_common.h / tee_client_api.h) are
  byte-exact on the real 64-bit glibc target, confirming the offline static
  asserts and the non-uniform reply-enum fix.
- The glibc client is a true "native Linux only" dependency closure, satisfying
  the Route A zero-Android-userspace requirement at the library level.

## Not yet done (still requires owner approval + isolated deploy)
- Running tzts-loader against the live /vendor/tee/driver (vendor partition is
  currently unmounted; a live load is a Secure-World-mutating operation).
- Running a trusted-storage service (native tzdaemon port or original Bionic
  tzdaemon) against /mnt/vendor/efs/tee/srt.
- Any fingerprint TA session, enrollment, or unlock.

No biometric result claimed. Provider stays fail-closed.
