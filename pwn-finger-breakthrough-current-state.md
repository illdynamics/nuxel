# PWN FINGER BREAKTHROUGH — current state

Date: 2026-12-14. Branch: cs/pwn-finger-breakthrough (base 7d83af16,
= latest cs/pwn-finger-final). No merge into main, no version bump, no release.

## Headline

Prior "BLOCKED_STORAGE_ABI is an undocumented external Samsung contract" is
REVISED. The normal-world trusted-storage service (tzdaemon), secure-driver
loader (tzts_daemon), GP client (libteecl) and inter-world transport (libiwt)
are fully characterized and portable. The secure-world TAs remain Samsung-signed
and are loaded/authorized by Secure World itself. Both a minimal-Bionic reference
(Route B) and a full glibc reimplementation (Route A) are now technically open.
Zero biometric enroll/unlock still; no secure-state mutation performed.

## Device (as observed, read-only, this session)

- boot_id cc2d508c (same as last documented reconcilation), uptime ~44min at connect.
- kernel 4.14.253-g73727632c863-dirty #6 aarch64, glibc 2.42, gcc+clang present.
- /dev/tzdev 247:0, /dev/tziwsock 246:0, /dev/qbt2000_fd/ipc 237:0/1 (root:root 0600).
- /mnt/vendor/efs (part /dev/sda3) mounted ro at /mnt/vendor/efs/tee/srt.
- srt contains GATEKEEPER + VLTKDV storage owners with obj_info/obj_attr/data_chunk.
- Load avg high (14.4) — heavy build/runtime activity present; note for tests.
- No tzdaemon/tzts_daemon running (only qbt irq/kernel threads).

## Offline code/test state (unchanged from base, all still green by prior report)

- Native probe (tools/fingerprint/teegris-context-probe.c) proven: context
  init/finalize 0x00000000 origin 3; prepare returns TEEC_ERROR_BUSY 0xffff000d
  origin 3 "Trusted storage is not ready" (expected with no storage service).
- Fail-closed provider (services/nuxel-bridge/src/fingerprint_provider.py):
  ready/enrolled/match/delete/unlock all False; PIN fallback authoritative.
- Test suites (15 pwn-finger + 18 pin/v086/perf02 + A80 + A84 + C lifecycle +
  syntax/diff) green as of last run; scheduled re-run below.

## New evidence (this session)

- Full GP TEEC + TEECS wire ABI recovered from on-device GPL kernel headers.
- tzdaemon/tzts_daemon/libteecl/libiwt dependency closure enumerated (tiny).
- On-disk srt framing decoded: SO magic 0xd3bdfb02, length-prefixed journals,
  obj_info/obj_attr/data_chunk layout, version field 0x03.
- SO magic constant confirmed in tzdaemon disassembly (movz #0xfb02; movk #0xd3bd).

## Next actions (in order)

1. Offline Bionic dependency inventory for the original daemons (libc/liblog/
   linker/bitness/glibc vs bionic symbol surface).
2. Build offline synthetic-fixture harness (no live store) for tzdaemon/tzts_daemon.
3. Local test run of all suites (confirm no regressions from branch).
4. Isolated owner-approved deploy + live storage readiness observation (G4).
5. Fingerprint TA session + enrollment issuer (G5), broker (G6), physical (G7).

## Operational constraints (preserved)

NetworkManager/ZeroTier/mobile/Wi-Fi/hotspot/default routes/SSH/lockscreen PIN all
preserved. No reboot, no flash, no storage-reset, no credential mutation, no
secrets in logs/Git. Owner PIN (3838) is fallback-only and is never hardcoded,
committed, or logged.
