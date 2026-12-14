# Route B dependency inventory — minimal Samsung compatibility subsystem

Date: 2026-12-14. Offline analysis; no live execution.

## Objective
Reuse the ORIGINAL, version-matched Samsung normal-world storage/loader binaries
inside a minimal, isolated Bionic compatibility environment hosted by Nuxel, so
the Samsung-signed secure chain (SST/VLTKDV/GATEKEEPER/FINGERPRINT TAs) is
exercised by the legitimate author of that behavior instead of re-implementing
an undocumented storage contract.

## Component dependency closure (measured, EFUL1 = Android 11, byte-stable pair)

| component | signed | NEEDED | undefined (non-libc) | Bionic-specific |
| --------- | ------ | ------ | -------------------- | --------------- |
| tzdaemon | no | libteecl, libuuid, liblog, libc(B), libdl | TEEC_*, TEECS_GetSessionId/SetCryptoClk, uuid_parse/unparse, __android_log_* | __system_property_get/set, eventfd_read/write, __android_log_*, __errno, __sF |
| tzts_daemon | no | libteecl, libiwt, liblog, libc(B), libdl, libuuid | TEECS_OpenSession/WaitTADeathExt/GetSessionId/SetCryptoClk + TEEC_* | __android_log_*, __errno |
| libteecl.so | no | liblog, libc(B), libdl | __android_log_print | __assert2, __sF, __errno (all else POSIX) |
| libiwt.so | no | liblog, libc(B), libdl | __android_log_print | __errno (all else POSIX) |

## Dependency classification (mission R8 taxonomy)

1. Ordinary runtime/dynamic linking: Bionic linker64 + libc.so with @LIBC/@LIBC_N
   symbol versioning. This is the core gap vs glibc.
2. Logging: liblog.so (__android_log_*) -> trivial shim (stderr/syslog).
3. Process lifecycle: tzdaemon daemonizes, handles SIGTERM/SIGINT, setrlimit,
   pthread. Standard POSIX.
4. Ordinary IPC: @local.socket.tzdaemon (abstract UNIX), /dev/socket/tz,
   /dev/socket/taa, /dev/socket/dlm, /dev/socket/iwt, SCM_RIGHTS fd passing.
   POSIX sockets + the TZDEV iwsock ioctls.
5. Configuration/property: vendor.tzdaemon/vendor.tzts_daemon Ready flags,
   vendor.TEEGRIS.loaded, get_secureos_system_conf, FIPS mode, __system_property.
   Small set -> shim over files/env.
6. Kernel interfaces: /dev/tzdev, /dev/tziwsock (TZIO_* ioctls) — present & GPL.
7. Security-critical: (none in normal-world binaries) — authorization/verification
   lives in the Samsung-signed TAs + Secure World; normal-world only relays.
8. Persistent secure storage: /data/vendor/tee/srt (REE backing, created by
   tzdaemon) + /mnt/vendor/efs/tee/srt (secure EFS, already populated, ro).

## Bionic-vs-glibc symbol gap (decisive)

libteecl.so + libiwt.so undefined symbols are almost entirely POSIX. The only
Bionic-specific ones are: __assert2, __sF, __errno (errno/TLS + stdio FILE
array + assert ABI), plus version-namespace @LIBC tags. tzdaemon additionally
needs __system_property_get/set, eventfd_read/write (Linux eventfd, glibc has
eventfd(2) but Bionic wraps read/write helpers), __android_log_*.

Conclusion: a minimal shim providing (a) __errno -> errno TLS, (b) __sF ->
stdout/stderr FILE*, (c) __assert2 -> __assert, (d) __android_log_* -> stderr,
(e) __system_property_* -> env/flat-file, (f) eventfd_read/write -> read/write,
plus a Bionic-compatible libc.so+linker64, would let the ORIGINAL daemons run.
This is exactly the Halium/libhybris "Bionic in a container/router" pattern,
scoped here to the fingerprint/trusted-storage subsystem only.

## What is NOT solved by a Bionic runtime

- Secure-World signature verification of the driver TAs (Samsung's job, done in
  Secure World regardless of the REE loader).
- Trusted enrollment issuer authorization (a Secure-World/Keystore policy, not
  a normal-world property).
- The storage service must still be the FIRST thing run in the correct order
  (per the version-matched teegris_v3.rc, see
  20261214-teegris-init-order-resolution.md): tzdaemon (trusted-storage relay)
  starts and reports vendor.tzdaemon Ready FIRST, then tzts_daemon
  (secure-driver loader) starts SECOND and loads the SST/VLTKDV/Sboxdv driver
  TAs. Fingerprint TA sessions can open only after both.
- EFUL1 driver-TA UUID suffixes differ from DTK9 (SST = ...00535453540b on
  EFUL1 vs ...00535453540c/ab on DTK9): the version-matched EFUL1 vendor image
  is the correct cohort for the live G975FXXSEFUL1 bootloader.

## Live-deployment gate (owner approval required, not yet granted)

- Isolated backing dir + snapshot/rollback of /mnt/vendor/efs/tee/srt.
- Never run against the live srt without an isolated copy or a documented
  Secure-World-isolated test mode (an empty REE dir alone is NOT isolation).
- Establish kernel start, component provenance + license (Apache-2.0/LGPL for
  Bionic; vendor blobs redistribution requires owner's own image rights), and
  recovery. Network + SSH + PIN preserved. Service restored on failure.

## Files (outside Git, proprietary/Samsung-signed, do NOT commit)
- ~/x/nuxel/packs/G975FXXSEFUL1-analysis/vendor-extracted/{bin_tzdaemon,
  bin_tzts_daemon, lib64_libteecl.so, lib64_libiwt.so, driver_*SST/VLTKDV/Sboxdv/
  MSTmst, tee_*FINGE, lib64_libbauthserver.so, lib64_libbauthtzcommon.so,
  lib64_hw_fingerprint.default.so}
