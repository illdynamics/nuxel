# PWN FINGER BREAKTHROUGH — native migration (Route E)

Destination: smallest possible glibc-native fingerprint subsystem. Path: get a
working Route B reference first, then replace compatibility components one at a
time, preserving functionality/authorization/security, with regression tests and
rollback at each step.

## Migration order (dependency-ordered)

1. liblog shim -> native logging (replace __android_log_write/vprint with stderr
   or syslog; trivial).
2. __system_property_get/set -> native flag file/env (vendor.tzdaemon Ready,
   vendor.TEEGRIS.loaded, vendor.tzts_daemon Ready; a small set).
3. libuuid -> native libuuid (already portable; drop Bionic).
4. libteecl.so (GP TEEC + TEECS client over /dev/tzdev) -> glibc reimplementation
   against drivers/misc/tzdev GPL wire ABI. This is the core transfer; validate
   against the original for each TEEC_*/TEECS_* entry.
5. tzts_daemon -> native secure-driver loader (TEECS_OpenSession image delivery).
6. tzdaemon -> native trusted-storage relay (TS_CMD_* + srt framing + side loop).
7. Remove Bionic linker/libc entirely once 1-6 replace all imports.

## Acceptance per replacement (each must)

- Preserve functionality (same secure-world results).
- Preserve authorization (real process identity; no impersonation).
- Preserve security (no weakening, no forged results).
- Pass regression + synthetic fault-injection fixtures.
- Measured performance comparison vs the original daemon.
- Rollback: previous component (or original Bionic) restorable.

## Native probe status

tools/fingerprint/teegris-context-probe.c already implements INITIALIZE/FINALIZE/
PREPARE_SESSION transport against the same iw_messages.h ABI. It is the seed for
the glibc libteecl. Extend it to OPEN_SESSION/INVOKE_COMMAND/CLOSE_SESSION and
shared-memory (SET_SHMEM_RIGHTS + registered/temp memref) as the next step.
