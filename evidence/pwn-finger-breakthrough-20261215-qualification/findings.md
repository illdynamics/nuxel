# Non-destructive TEE runtime qualification — 2026-12-15

Target: SM-G975F beyond2lte, Exynos9820, QBT2000, TEEGris 3.1.0.0.
Authorized ZeroTier SSH root@10.11.12.99, Mac workstation (the Mac, not dextronux).
Read-only / non-mutating qualification only. No enrollment, no storage write,
no credential creation/deletion, no reboot, no flash.

## Safety invariants verified (before + after probes)

1. EFS read-only protection INTACT.
   /dev/sda3 on /mnt/vendor/efs type ext4
   (ro,nosuid,nodev,noexec,relatime,seclabel,norecovery,errors=remount-ro).
   Write test: `touch` returns "Read-only file system" (blocked). GOOD.

2. Protected-state NOT modified by this session's probes.
   SRT inventory (names/sizes only) is byte-for-byte identical before and after
   the gk-tool/fp-tool --status probes: same 6 GATEKE objects, same 16428-byte
   data_chunk / 128-byte obj_info sizes, same mtimes. No new object created.

3. Production fingerprint unlocking DISABLED.
   /etc/nuxel/security/biometric-unlock.json -> {"enabled": false}. Fingerprint
   provider reports BLOCKED_SECURE_PROVIDER / ready=False. No gk-tool/fp-tool
   process left running.

## Runtime qualification results (live, current boot cc2d508c)

- GATEKE (Gatekeeper) TA session open: SUCCESS.
  gk_initialize_context result=0x00000000
  gk_open_session result=0x00000000 origin=4 (TG_ORIGIN_TRUSTED_APP)
  Non-mutating: registers dev://gatekeeper_driver in Secure World; does not
  write storage. This is the first live proof that the GATEKE TA is reachable
  via the native glibc client on this boot.

- FINGERPRINT (BAuth/QBT2000) TA session open: UNAVAILABLE.
  bauth_open result=0xffff0008 origin=3
  0xffff0008 = TG_ERROR_ITEM_NOT_FOUND; origin=3 = TG_ORIGIN_TEE (Secure World).
  The FINGERPRINT TA is NOT loaded this boot. Root cause (documented, not
  speculative): the vendor partition is UNMOUNTED (/dev/sda26 absent from
  /proc/mounts), so /tee/ trustlets are unavailable, and tzdaemon/tzts_daemon
  are NOT running (ps shows none), so the FINGERPRINT driver TA was never
  loaded by the secure-driver loader. GATEKE succeeds because it is a
  Secure-World app TA loaded by the TEE OS itself at boot and does not depend
  on the vendor mount or driver loader.

## Pre-existing secure-storage delta (NOT introduced this session)

Live GATEKE store holds 4 baseline objects (02e2c2f6, 552f6a10, 8c509781,
9a9641b9 — owned nuxel, mtimes 2020-2024 per gateke-srt-inventory-ro.md) PLUS
2 objects (d32544d1, dd70e80d — owned root, mtime 2026-12-15 00:20-00:21)
that were created by an earlier experimental gk-tool run (documented in
nuxel-bam-fix3-run.log as a FAIL). These 2 + the modified
...474154454b45-2147483648 marker (353 B) are an EXISTING delta, not caused by
this qualification session. They remain un-reconciled against an authoritative
baseline; no restore/delete was attempted (forbidden without owner approval).

## Enrollment readiness verdict

Physical fingerprint enrollment is NOT yet ready. Two environmental
prerequisites remain, both owner-approved deploy actions, neither executed:

  1. Mount the vendor partition (exposes /tee/ FINGERPRINT trustlet + the
     version-matched tzdaemon/tzts_daemon storage/driver services).
  2. Start tzdaemon (trusted-storage relay) THEN tzts_daemon (secure-driver
     loader) in the stock order (vendor.tzdaemon Ready -> TEEGRIS.loaded ->
     /proc/iccc_ready -> vendor.tzts_daemon Ready), so the FINGERPRINT TA
     becomes loadable.

Until then the FINGERPRINT TA session cannot open, and no BAuth enroll/identify
invoke is possible. GATEKE credential verify/enroll also remain gated behind
explicit owner approval + private PIN entry and MUST NOT be issued without it
(the 2 orphaned GATEKE objects are a direct consequence of an earlier
ungated run).

## Non-claims
No credential, token, key, or biometric material was read, minted, replayed,
or logged. gk-tool --status / fp-tool --status / gk-probe-new are non-mutating
session-open diagnostics only; none is an authentication or biometric result.
