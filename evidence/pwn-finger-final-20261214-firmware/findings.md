# Firmware recovery + storage-service deep-dive — 2026-12-14 (Mac workstation)

## Firmware inputs: RECOVERED (this workstation IS the Mac)
The "missing firmware" from the prior dextronux session was a host mismatch.
Running on /Users/wicked/x/nuxel-pwn-finger-final (the Mac):
- ~/x/nuxel/packs/SAMFW.COM_SM-G975F_TNL_G975FXXS9DTK9_fac  (stock AP/BL/CP/CSC)
- ~/x/nuxel/packs/fp-extract  (vendor.raw.img, product.raw.img, system.raw.img)
- ~/x/nuxel/packs/fp-fw      (FINGERPRINT.tlbin, vendor_dump.img, stock-tee/)
All present. No transfer required. Proprietary artifacts kept outside Git.

## Live secure-world state (PROVED_LIVE, read-only)
- Boot ID 0bf4d34f-e129-4056-8cb2-24b817592962 (unchanged from prior evidence).
- Secure OS "Samsung Secure OS 3.1.0.0 (22355051)", binary 6b39a86d, 2021-08-12.
- Kernel log: "[TEEgris:SCrypto] <INFO> SCrypto 2.4 is in FIPS approved mode".
- ZERO storage/service lines in boot log: tzdaemon/tzts_daemon NEVER RUN on Nuxel.
- Therefore "Trusted storage is not ready" (TEEC_ERROR_BUSY 0xffff000d, origin 3)
  is the expected consequence of the trusted-storage service being absent, and
  is NOT (by itself) evidence of a deeper ABI incompatibility or key gate.

## Normal-world TEE client: libteecl.so (new decisive analysis)
Extracted from the live vendor partition (/lib64/libteecl.so, 42,456 bytes):
- ELF64 AArch64 DYN, NOT a trustlet, NOT signed as a TA. Only NEEDED:
  liblog.so, libc.so (Bionic), libdl.so. Small, fully visible, stripped of
  debug symbols but symbols/PLT intact.
- Exports the standard GP TEEC Client API plus Samsung storage extensions:
  TEEC_InitializeContext/FinalizeContext/OpenSession/InvokeCommand/CloseSession/
  AllocateSharedMemory/ReleaseSharedMemory/RegisterSharedMemory/RequestCancellation,
  TEECS_OpenSession, TEECS_OpenSession1, TEECS_GetSessionId, TEECS_SetCryptoClk,
  TEECS_WaitTADeath(Ext), TEECS_Boost/Unboost, client_get_tzdev_fd,
  get_tzdev_fd_from_tzdaemon, iwd_socket/connect/listen/accept/send/recv.
- Transport strings: /dev/tzdev, /dev/tziwsock, socket://root_task_iwd_sock,
  /dev/socket/tz (tzdaemon SCM_RIGHTS fd handoff), /dev/socket/dlm (dlm-daemon),
  SOCK_SEQPACKET.
- client_get_tzdev_fd OPENs /dev/tzdev directly (O_RDWR|O_CLOEXEC); get_tzdev_fd_
  from_tzdaemon connects to a Unix SEQPACKET socket /dev/socket/tz and receives
  the fd via recv_shfd (SCM_RIGHTS). The primary transport does NOT require
  tzdaemon; tzdaemon is an fd broker + storage service, not the transport.
- The prior native glibc context-probe.c already implements the direct
  /dev/tziwsock + root_task_iwd_sock transport and got context init/finalize
  result 0x00000000 origin 3. This is the exact same transport libteecl uses.

## Trusted-storage service: tzdaemon + tzts_daemon (new decisive analysis)
Extracted live /bin/tzdaemon (59,152 B) and /bin/tzts_daemon (22,168 B). SHA
identical to prior evidence (0553e045… / c7c9349a…).
- tzdaemon imports ONLY: TEEC_*(GP API) + TEECS_GetSessionId/TEECS_SetCryptoClk,
  uuid_parse/unparse, plus ordinary libc (open/mkdir/fsync/mmap/ioctl/connect),
  liblog (Android logging), libdl. NO private/proprietary kernel ioctl, NO
  vendor-only magic beyond the TEECS storage extensions in libteecl.
- Strings: "Failed to initialize trusted storage", "init secure userland",
  "/vendor/tee", "/data/vendor/tee/srt", "/mnt/vendor/efs/tee/srt",
  "UUID of the Storage owner", "TEEC_InitializeContext", "TEEC_OpenSession",
  "TEEC_InvokeCommand(CMD_WAIT_TEE_REQUEST)", "TEEC_InvokeCommand(
  CMD_SEND_TEE_RESPONSE)", "Storage ID", "Storage metadata offset".
- teegris_v3.rc startup: mkdir /mnt/vendor/efs/tee + /dev/socket/iwt, start
  tz_service (tzdaemon) -> wait vendor.tzdaemon=Ready -> setprop
  vendor.TEEGRIS.loaded -> write /proc/iccc_ready 1 -> start tzts_service
  (tzts_daemon) -> wait vendor.tzts_daemon=Ready -> mkdir /data/vendor/tee.
- The storage driver TAs live in /vendor/tee/driver/ and are SEC2/3 signed:
  Sboxdv (53626f786476), VLTKDV (564c544b4456), SST (5353540b), MSTmst (4d53546d7374).
- Architecture: trusted storage is a TWO-SIDED service. tzdaemon (normal world)
  opens the storage-driver TA and runs a command loop where secure world issues
  CMD_WAIT_TEE_REQUEST and normal world performs backing-store I/O on
  /data/vendor/tee/srt and /mnt/vendor/efs/tee/srt, returning
  CMD_SEND_TEE_RESPONSE. tzts_daemon loads the secure drivers via libiwt.

## Conclusion (updated, still honest)
The transport, context, session-prepare, and TA-loading layers are all visible
normal-world code over /dev/tzdev + /dev/tziwsock, and are reimplementable in
native glibc. The trusted-storage service is likewise expressible in GP TEEC +
TEECS + ordinary file I/O. HOWEVER the exact storage ABI (driver-TA command
set, storage metadata layout, init/fb framing, interleaving, rollback) is
version-specific and undocumented, and the live /mnt/vendor/efs/tee/srt store
already holds the owner's secure data. Reverse-engineering it blind against
the live store is exactly the "unsupported experiment" the contract forbids
and risks corrupting existing secure storage.

Therefore the blocker is now precisely characterized as:
  BLOCKED_STORAGE_ABI — need the version-matched normal-world storage ABI/
  contract (or the official TEEgris SDK) to implement and qualify the service
  against isolated synthetic fixtures, BEFORE any live storage write.

This supersedes the earlier "Android loader impossibility" framing. libteecl is
not an Android-loader-only artifact; it is a portable normal-world library whose
full port is mechanically feasible, but whose storage semantics still require
the official contract for SAFE live use.
