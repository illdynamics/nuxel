# Bionic compatibility runtime — LIVE qualification (2026-12-14)

Target: SM-G975F beyond2lte, Exynos9820, QBT2000, TEEGris 3.1.0.0, native
aarch64 glibc 2.42 (Nuxel/Fedora userspace). Authorized ZeroTier SSH.

## Summary

The original Samsung `tzdaemon` (trusted-storage relay) and `tzts_daemon`
(secure-driver loader) now RUN on the live device under an isolated Bionic
(API 30) chroot, and the secure world accepts the full chain. The longstanding
blocker "Trusted storage is not ready" (TEEC_ERROR_BUSY 0xffff000d) is resolved.

## What was done (not another inventory)

1. Extracted Bionic runtime (`linker64`, `libc/libdl/libm/libc++/liblog/libuuid`,
   `tzdata`) from the owner's own `system.raw.img` (API 30, G975FXXSEFUL1).
2. Built an isolated chroot at `/root/fp-ree-shim/rootfs` reproducing the
   Android apex/system/vendor layout required by the Bionic linker.
3. Diagnosed and fixed two real blockers, not assumptions:
   - Bionic needed `/dev/null`, `/sys/fs/selinux` (bind-mounted `/dev`,`/sys`).
   - `__system_property_set` needed `/dev/socket/property_service`; wrote
     `propcore.c` (in repo) to serve it.
   - `__bionic_open_tzdata` needed the Android `tzdata` archive.
4. Determined the kernel derives the TEE client UUID from
   SHA1(d_path(exe_file)); the daemons must be exec'd directly (their
   `/system/bin/linker64` PT_INTERP), not via `linker64 <binary>`, otherwise
   the secure world rejects CMD_OPEN_TZDAEMON_CONNECTION as "Unlawfully".

## Live results (verbatim)

tzdaemon (trusted storage):
```
INF[ts] +++ Session established: session_id:58690c9c-0000-0000-0200-0010589ef019 ++++
INF[ts] Tzdaemon property is Ready
INF[ts] Root TA notified ACSD Ready
```

tzts_daemon (secure driver loader) — secure world dmesg:
```
SW> VaultKeeper DRV :: TEEgris VaultKeeper Driver V1.0.1
SW> TA_MSTDRV : MST Driver registered
SW> TIMA Driver registered
SW> [CM] DRV: CryptoManager F/W version: 0x50210714
!@4 driver(s) were loaded [run_driver_ta_loader:226]
```

Fingerprint TA probe (native context-probe against live /dev/tziwsock):
```
stage=prepare_fingerprint result=0x00000000 origin=3 fingerprint_ready=false
```
(Previously `result=0xffff000d` = BUSY = "Trusted storage is not ready".)

Secure-world fingerprint TA init (dmesg):
```
SW> FINGERPRINT : TA_CreateEntryPoint
SW> FINGERPRINT : TA_CreateEntryPoint GPIO_CONTROL(POWEROFF)
```

## Status

PHASE B/C/D groundwork is now REAL and LIVE (not offline): trusted storage
ready, driver TAs loaded and verified by the secure world, fingerprint TA
session preparation succeeds. Remaining: fingerprint TA full session + invoke
command contract, trusted enrollment authorization, Nuxel backend integration,
then owner physical enrollment/authentication.

## Safety

Secure EFS (`/mnt/vendor/efs`) is bind-mounted READ-ONLY in the chroot.
`/data/vendor/tee` (REE backing) is created inside the chroot. No credential,
key, enrollment token, or secure EFS write was performed. All drivers/TAs are
the owner's own Samsung-signed blobs preserved unchanged. Do not enable live
fingerprint enrollment until a safe-deploy + rollback procedure is approved.
