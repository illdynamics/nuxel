# Non-destructive compatible runtime initialization qualification

Authorized target: SM-G975F beyond2lte / Exynos9820 / QBT2000, via ZeroTier SSH root@10.11.12.99. The target's spoofed Windows OS metadata was ignored; the kernel, device tree, firmware properties, and partition identities were used for compatibility decisions. This operation performed no reboot, flash, credential creation/deletion, enrollment, unlock, or production-provider change.

## Preconditions

- Boot identity remained `cc2d508c-447a-4f7c-9395-f2318373fed5`; kernel `4.14.253-g73727632c863-dirty #6`.
- Device model/DT: Samsung BEYOND2LTE EUR OPEN 26 / `samsung,exynos9820`; QBT2000 sensor identity `type_check=7`.
- Bootloader: `G975FXXSEFUL1`. The EFUL1 candidate vendor artifacts were selected only after verifying byte hashes against the existing official-FUS EFUL1 inventory. The running compatibility root used EFUL1 FINGERPRINT TA (`3480597` bytes, SHA-256 `01301b31...dc8e`) and EFUL1 driver TAs `SST 5bbf3b16...`, `VLTKDV 238f31a8...`, `Sboxdv ae8bc356...`, `MSTmst ec1f6515...`. `tzdaemon`, `tzts_daemon`, `libteecl`, `libiwt` matched the audited normal-world inventory. Legacy DTK9 artifacts were not substituted.
- `/dev/sda3` EFS was mounted read-only at `/mnt/vendor/efs` with `ro,nosuid,nodev,noexec,relatime,norecovery,errors=remount-ro`; a direct write attempt was denied. EFS was never remounted read-write.
- `/dev/sda26` vendor was not mounted at `/vendor`; no live vendor partition was remounted or modified. The runtime used the pre-extracted EFUL1 compatibility rootfs with its copies of the audited vendor components. The target `/vendor` mount was not created; the compatibility root was mounted read-only with a read-only bind of the host glibc loader views used only to run the corrected property helper.
- Existing protected store was not restored, reset, or changed. Before launching anything, a RO metadata snapshot of `/mnt/vendor/efs/tee/srt` was captured (names, type, mode, owner, size, mtime, inode only). Its aggregate digest was `dafea7a189f788973294ef5e30a8ce85ab3fba84a4998c5ccbea6da6461b4cbe` with 25 entries. Existing GATEKE objects and the previously documented experimental delta were left exactly as found.
- `/etc/nuxel/security/biometric-unlock.json` reported `enabled:false`; the deployed `fingerprint_provider.py` SHA-256 was `b5d22e62...fb77b`, fail-closed. No enrollment/unlock backend, credential files, or production service were touched.

## Action

After verifying the above, the already-audited runtime was initialized without any TEE credential operation:

1. Mounted the self-contained compatibility root with read-only sys/vendor runtime assets and existing `/dev/sda3` mirrored read-only; mounted tmpfs for ephemeral chroot state.
2. Started the corrected property-service compatibility helper only inside the chroot (128-byte AOSP `prop_msg`; malformed SET frames rejected).
3. Started `tzdaemon` (trusted-storage relay) first and required a successful readiness indication before proceeding.
4. Started `tzts_daemon` (signed secure-driver loader) second; its driver loop reported all four compatible drivers loaded (VaultKeeper, MST, TIMA, CryptoManager). Secure-world log confirmed `4 driver(s) were loaded`.

No fingerprint session preparation, BAuth command, Gatekeeper verify/enroll command, PIN use, or token operation was performed. The fallback PIN supplied by the owner was not needed and was not transmitted to or stored on the device.

## Integrity verification

- The EFS device identity, mount flags, and read-only write denial were checked again after initialization. EFS remained read-only.
- The post-run RO protected-store metadata snapshot matched the pre-run count (25 entries) and aggregate SHA-256 digest exactly: `dafea7a189f788973294ef5e30a8ce85ab3fba84a4998c5ccbea6da6461b4cbe`.
- The compatibility vendor-content hashes were unchanged; `/dev/sda26` was not mounted or written.
- Boot identity remained unchanged; network routes (including ZeroTier `10.11.12.99`) and SSH remained healthy.
- Production biometric configuration remained disabled; device provider remains fail closed until a separately approved secure-backend and enrollment integration exists.

## Verdict

Non-destructive runtime initialization PASSED for the isolated fingerprint TEEGris compatibility runtime. This proves only that the version-matched normal-world relay and signed driver loader initialized over the already-proven TEE client path. It does not prove physical enrollment readiness, genuine fingerprint matching, or production-safe unlock enablement. A real credential-verification/enrollment authorization path and owner approval remain required before any enrollment attempt.


## Implementation record

- Transient compatibility runtime: `propcore` sha256 `7b417c41e00575ee398c03c3a4fa9b0e607a74bc4c92fe26ece2f9340ceeb6e6`, built from the staged corrected `propcore.c` and run inside the isolated rootfs to avoid the stale host property socket.
- Relay readiness was observed verbatim in `/root/fp-ree-shim/rootfs/data/log/propcore-runtime.log`: `vendor.tzdaemon=Ready`, followed by `vendor.tzts_daemon=Ready`; `tzdaemon` reported `Session established` and `Root TA notified ACSD Ready`.
- Driver load trace: `VaultKeeper Driver V1.0.1`, `TA_MSTDRV : MST Driver registered`, `TIMA Driver registered`, `CryptoManager F/W version: 0x50210714`, then `4 driver(s) were loaded`.
- Post-check found `tzdaemon` and `tzts_daemon` alive, the production provider SHA-256 unchanged, biometric unlock still disabled, the EFS protected-store digest unchanged, and the default/ZeroTier routes intact.
- Compatibility runtime logs are local to the target at `/root/fp-ree-shim/runtime-init-20261215-success.log`; no secret payload was logged. The runtime remains an isolated reference/qualification boundary and is not a production enrollment/unlock service.

## Follow-up non-mutating qualification probes

After the runtime was healthy, the pre-existing target diagnostic tools `/root/fp-gk-build-stage/fp-tool --status` and `/root/fp-gk-build-stage/gk-tool --status` were run with only their status modes. Results:

- `bauth_open=0x00000000 origin=4`; `bauth_prepare=0x00000000 origin=4`; return code 0.
- `gk_open_session=0x00000000 origin=4`; return code 0. No enroll/verify/token/handle arguments were supplied.
- Secure-world trace confirmed `FINGERPRINT : TA_CreateEntryPoint`, `TA_OpenSessionEntryPoint`, `version://SEC_TA_VERSION:5.1.0.2//`, `FINGERPRINT commandId : 1`, `Trustlet Fingerprint::Returning 0`, and clean `TA_CloseSessionEntryPoint` / `TA_DestroyEntryPoint`.
- Post-probe protected-store digest remained `dafea7a189f788973294ef5e30a8ce85ab3fba84a4998c5ccbea6da6461b4cbe`; boot ID remained `cc2d508c-447a-4f7c-9395-f2318373fed5`; EFS remained read-only.

These are non-mutating TA reachability/session checks only. They are not a real owner authentication, fingerprint match, unlock, or enrollment authorization.
