# PWN FINGER BREAKTHROUGH — decisive storage/client ABI evidence

Date: 2026-12-14. Branch: cs/pwn-finger-breakthrough (base 7d83af16).
Read-only evidence gathering; no live storage write, no secure-state mutation,
no reboot, no flash. This supersedes the prior BLOCKED_STORAGE_ABI framing with
a substantially-explored ABI. It is still not a claimed unlock.

## What changed (vs. prior conclusion)

Prior state concluded the trusted-storage backing ABI was "undocumented" and
required an external Samsung contract. This session recovered the ABI at the
normal-world framing and wire level from three first-party sources:

1. GPL-2.0 kernel source already present on-device
   (`/root/usbc-kernel-candidate/drivers/misc/tzdev/{tee_client_api.h,
   teec/iw_messages.h, teec/types.h}`) which defines the ENTIRE GP TEEC +
   Samsung TEECS inter-world wire ABI used by tzdaemon/libteecl.
2. The recovered (non-signed, normal-world) vendor binaries tzdaemon, tzts_daemon,
   libteecl.so, libiwt.so from the official EFUL1 vendor image (byte-identical
   DTK9->EFUL1 for the normal-world service pair).
3. The live on-disk trusted-storage layout at /mnt/vendor/efs/tee/srt
   (secure EFS partition, partition /dev/sda3 mounted ro).

## Trusted-storage on-disk layout (live, read-only)

/mnt/vendor/efs/tee/srt contains per-storage-owner UUID directories:

- 00000000-0000-0000-0000-474154454b45  ("GATEKE" = GATEKEEPER proxy TA)
- 00000000-0000-0000-0000-564c544b5052  ("VLTKPR" = VLTKDV vault-key driver)

Each contains a "2147483648" (0x80000000) storage-ID subdirectory holding one
object directory per object, each with:
- obj_info   (object info; starts with SO magic at offset 0)
- obj_attr   (object attributes)
- data_chunk (data chunks)
- A sibling file "<storage-owner-uuid>-2147483648" = rollback/length-prefixed journal.

Framing constants (recovered):
- SO magic = 0xd3bdfb02. On disk little-endian bytes "02 fb bd d3".
- Journal files begin with a u32 LE length prefix equal to exact file size
  (Gatekeeper journal: 0x125=293B; VLTKDV journal: 0x48=72B), followed by the
  SO magic at offset 4.
- A u32 version field 0x00000003 appears at offset 0x24 in obj_info/chunk/journal.
- Rest is ciphertext/HMAC produced by the secure-world SST storage driver TA;
  the normal world never sees plaintext.

These are encrypted with Secure-World SST keys, so the REE daemon is a pure
relay. This confirms tzdaemon does NOT perform crypto; it forwards TS_CMD_*
requests to the SST TA (loaded by tzts_daemon) and persists opaque blobs.

## tzdaemon dependency closure (non-signed, normal-world)

NEEDED: libteecl.so, libuuid.so, liblog.so, libc.so (Bionic), libdl.so.
Undefined symbols (full):
- libteecl: TEEC_InitializeContext/FinalizeContext/AllocateSharedMemory/
  ReleaseSharedMemory/OpenSession/CloseSession/InvokeCommand, TEECS_GetSessionId,
  TEECS_SetCryptoClk, and iwd_* transport.
- libuuid: uuid_parse/uuid_unparse.
- liblog: __android_log_write/__android_log_vprint (logging only).
- libc/dl: standard POSIX (open/mkdir/fsync/mmap/ioctl/poll/pthread/dlopen...).

Storage logic strings (from tzdaemon): TS_CMD_WRITE_DATA/OVERWRITE_DATA/
READ_DATA/TRUNCATE_DATA/READ_OBJ_LIST/DELETE_OBJECT/DELETE_STORAGE/WRITE_OBJ_LIST;
CMD_WAIT_TEE_REQUEST/CMD_SEND_TEE_RESPONSE two-sided loop;
CMD_TZDAEMON_REQUEST_TUI_*; init_fb/deinit_fb; paths /data/vendor/tee/srt and
/mnt/vendor/efs/tee/srt; obj_info/obj_attr/data_chunk; "SO magic number: 0x%08X";
"Storage metadata offset is : %d"; local socket @local.socket.tzdaemon; /dev/socket/taa;
socket://startup_loader.

## tzts_daemon (secure-driver loader, non-signed)

NEEDED: libteecl.so + libiwt.so (+ liblog/libc/libdl/libuuid).
Exports used: TEECS_OpenSession (loads a signed TA image passed from REE),
TEECS_WaitTADeathExt, TEECS_GetSessionId, TEECS_SetCryptoClk, TEEC_* base.
libiwt.so exports TEECS_*_IWT_ListenerSocket / Accept_IWT_Connection (the
secure-world inter-world talk listener). tzts_daemon reads the SEC2/SEC3 driver
TA images from /vendor/tee/driver and delivers them to Secure World for
signature verification + load. This is the component that makes the SST
storage driver TA available to tzdaemon.

## libteecl.so closure

Exports full GP client API (TEEC_*) plus Samsung TEECS_OpenSession/OpenSession1/
GetSessionId/SetCryptoClk/SetCluster/Boost/Unboost/WaitTADeath(Ext)/
TADebugServiceCtl and iwd_* socket transport, uuid_*, and run_transaction/
send_shfd/recv_shfd (fd-passing over SCM_RIGHTS). NEEDED only liblog + libc
(Bionic) + libdl. Therefore libteecl itself is the only meaningful
Bionic-dependent component; its function is reimplementable in glibc against
the GPL kernel wire ABI.

## Wire ABI (GPL kernel, decisive)

drivers/misc/tzdev/teec/iw_messages.h defines the inter-world command set:
CMD_INITIALIZE_CONTEXT(1)/FINALIZE_CONTEXT(2)/SET_SHMEM_RIGHTS(3)/
PREPARE_SESSION(4)/OPEN_SESSION(5)/CLOSE_SESSION(6)/INVOKE_COMMAND(7)/
SET_CLUSTER(8)/CANCELLATION(9)/OPEN_TZDAEMON_CONNECTION(10) and replies(+11),
plus TUI 21..27. Structs (packed) for every request/reply, including
cmd_open_session/cmd_reply_open_session (session_id uuid), cmd_invoke_command
(tee_cmd_id + op + cancel time), tee_operation (param types + 4 params). This is
the exact byte-level ABI the native probe already partially validated
(INITIALIZE/FINALIZE/PREPARE_SESSION struct sizes match).

tee_client_api.h defines TEEC_* error codes, TEEC_ORIGIN_*, param types,
login methods, TEEC_UUID/Context/Session/Operation layout, and the TEECS_OpenSession
(src_ta_image, src_image_size) extension for loading signed TA images.

## Conclusion / next route

Normal-world trusted-storage service and secure-driver loader are now fully
characterized and portable (only Bionic libc/linker + liblog are Android-
specific). The secure-world SST/VLTKDV/GATEKEEPER/FINGERPRINT TAs remain
Samsung-signed and are loaded/authorized by Secure World itself.

Two viable build paths, in priority order:
- Route B (reference first): run the ORIGINAL tzdaemon/tzts_daemon/libteecl
  under a minimal isolated Bionic compatibility runtime hosted by Nuxel.
- Route A (native): reimplement libteecl + tzts_daemon + tzdaemon in glibc
  against the GPL wire ABI (probe already proves the transport works).

Neither has run yet. No biometric result claimed. Next concrete step is the
offline Bionic dependency inventory and a synthetic-fixture harness; no live
storage-affecting execution without owner-approved, isolated, rollback-safe
deployment.
