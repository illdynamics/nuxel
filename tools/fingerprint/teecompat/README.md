# TEEGris Bionic compatibility runtime (reference path)

## Purpose

Run the original, version-matched Samsung TEEGris 3.1 normal-world daemons
(`tzdaemon` trusted-storage relay, `tzts_daemon` secure-driver loader) inside an
isolated Bionic (Android 11 / API 30) chroot on native aarch64 glibc Linux. This
is Phase B of the reference implementation: the secure world keeps all its own
verification and policy; the normal world only relays.

## Verified results (2026-12-14, live target SM-G975F / G975FXXSEFUL1)

| gate | result |
| ---- | ------ |
| Bionic linker64 + libc/libdl/libm/libc++/liblog/libuuid resolve | PASS (exit 0 on `tzdaemon --help`) |
| Property service (`propcore`) satisfies `__system_property_set` | PASS |
| `tzdaemon` trusted-storage init | PASS — log `Tzdaemon property is Ready`, `Root TA notified ACSD Ready` |
| Secure-world session established | PASS — `Session established: session_id:58690c9c-...` |
| `tzts_daemon` driver load | PASS — `!@4 driver(s) were loaded` (SST/VLTKDV/Sboxdv/MST) |
| Fingerprint TA reachable | PASS — probe `prepare_fingerprint result=0x00000000` (was 0xffff000d BUSY before storage ready) |
| Secure-world fingerprint TA init | PASS — dmesg `FINGERPRINT : TA_CreateEntryPoint` |

The prior blocker "Trusted storage is not ready" (TEEC_ERROR_BUSY 0xffff000d) is
resolved by running the original `tzdaemon` under this compatibility runtime.

## Critical detail: client UUID derivation

The kernel (`tzdev/tz_cred.c`) derives each TEE client's identity UUID as
SHA1(`d_path(process exe_file)`) formatted as UUID v5. The secure world rejects
`CMD_OPEN_TZDAEMON_CONNECTION` unless the UUID matches the authorized
`/vendor/bin/tzdaemon` path. Therefore the binary MUST be executed directly so
its ELF interpreter (`/system/bin/linker64`) is used (exe_file = the daemon),
NOT by invoking the linker as the program (`linker64 /vendor/bin/tzdaemon`
would derive the UUID from `/apex/com.android.runtime/bin/linker64` and be
rejected as Unlawfully).

Observed: wrong UUID `143be506...` = SHA1(`/apex/com.android.runtime/bin/linker64`);
correct UUID `47116238...` = SHA1(`/vendor/bin/tzdaemon`).

## Components (open-source, in-repo)

- `propcore.c` — minimal `/dev/socket/property_service` responder.

## Components (proprietary Samsung, NOT in repo)

Copied from the owner's own extracted firmware (`~/x/nuxel/packs/...`) — do not
commit: `bin_tzdaemon`, `bin_tzts_daemon`, `lib64_libteecl.so`, `lib64_libiwt.so`,
`lib64_libbauthserver.so`, `lib64_libbauthtzcommon.so`,
`lib64_hw_fingerprint.default.so`, driver/tee TA blobs (`SEC2`/`SEC3` signed).

Bionic runtime extracted from the owner's `system.raw.img` (API 30): `linker64`,
`libc.so`, `libdl.so`, `libm.so`, `libc++.so`, `liblog.so`, `libuuid.so`,
`tzdata`.

## Chroot layout (on-device, under /root/fp-ree-shim/rootfs)

```
/apex/com.android.runtime/bin/linker64                 (bionic linker)
/apex/com.android.runtime/lib64/bionic/{libc,libdl,libm}.so
/apex/com.android.runtime/lib64/libc++.so
/system/bin/linker64 -> /apex/.../linker64            (PT_INTERP target)
/system/lib64/{liblog,libuuid,libc++,libc,libdl,libm}.so
/system/build.prop, /vendor/build.prop, /default.prop (property seeds)
/system/usr/share/zoneinfo/tzdata (+ apex runtime etc/tz/tzdata)
/vendor/bin/{tzdaemon,tzts_daemon}
/vendor/lib64/{libteecl,libiwt,libbauthserver,libbauthtzcommon}.so
/vendor/lib64/hw/fingerprint.default.so
/vendor/tee/00000000-0000-0000-0000-46494e474502      (FINGE fingerprint TA)
/vendor/tee/driver/00000000-...-{00535453540b,4d53546d7374,53626f786476,564c544b4456}
/data/vendor/tee/srt                                   (REE backing)
/mnt/vendor/efs                                         (bind-mounted secure EFS, ro)
```

Bind-mount into chroot: `/dev`, `/proc`, `/sys`, `/tmp`, `/usr`, `/lib64`,
`/lib`, `/etc`, and `/mnt/vendor/efs` (read-only secure EFS). `/data/vendor/tee`
is created inside the chroot as the REE backing store.

## Service order (per teegris_v3.rc — do not invert)

1. `propcore` (property service)
2. `tzdaemon` (trusted storage) — wait for "Tzdaemon property is Ready"
3. `tzts_daemon` (secure driver loader) — wait for "driver(s) were loaded"

## Safety

This is isolated diagnostic infrastructure. It must NOT be run against live
secure EFS write paths until the owner approves the safe-deploy + rollback
procedure. The secure EFS is mounted read-only in the chroot. No credentials,
keys, or enrollment tokens are modified by this runtime alone.
