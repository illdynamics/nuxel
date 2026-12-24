# BAuth fingerprint-TA invoke — LIVE qualification (2026-12-14)

Target: SM-G975F beyond2lte, Exynos9820, QBT2000, TEEGris 3.1.0.0, native
aarch64 glibc. Authorized ZeroTier SSH. Reference runtime (tzdaemon + tzts_daemon
+ propcore) remained healthy and untouched; secure EFS mounted read-only.

## What changed (native glibc client, not the Bionic reference runtime)

1. `teegris-client.{c,h}` now marshals registered PARTIAL/WHOLE memory
   references into the wire `shared_buffer_description {offset,size,id}`,
   normalizing PARTIAL_* to TEMP_* exactly as `drivers/misc/tzdev/teec/session.c`
   does. A raw temp memref (no registered parent) still fails closed as
   `TG_ERROR_NOT_SUPPORTED`.
2. New `tg_grant_shared_memory_rights()` sends `CMD_SET_SHMEM_RIGHTS` over the
   context socket, mirroring the kernel's `TEEC_RegisterSharedMemory()`. This
   was the missing piece: without it the Secure World rejected the invoke with
   `iwshmem_mmap ... errno 13` ("Failed to decode parameters").
3. New `bauth/` layer implements the reverse-engineered `tciMessage_t` framing
   and a non-mutating Prepare diagnostic.

## Live results (verbatim)

Without `CMD_SET_SHMEM_RIGHTS` (secure world):
```
SW> ERR: UNKNOWN iwshmem_mmap() pid=20: fail to open iwshmem, errno 13
SW> ERR: UNKNOWN operation_to_tee_params() pid=20: failed to get memory
SW> ERR: UNKNOWN invoke_command_handler() pid=20: Failed to decode parameters.
```

With the grant (`CMD_SET_SHMEM_RIGHTS`) + full TCI:
```
bauth_open result=0x00000000 origin=4          (TG_ORIGIN_TRUSTED_APP)
bauth_prepare(opcode=0x1) result=0x00000000 origin=4
BAUTH TA status=0x00000000 out1=0x00000008 out2=0x00000000 status2=0x00000000
```
Secure world trace:
```
SW> FINGERPRINT : TA_CreateEntryPoint
SW> FINGERPRINT : TA_OpenSessionEntryPoint
SW> FINGERPRINT : version://SEC_TA_VERSION:5.1.0.2//
SW> FINGERPRINT commandId : 1
SW> tl_prepare_stub op_flag == BAUTH_OP_CODE_FIRST_CALL || in_data_len == 0
SW> Trustlet Fingerprint::Returning 0
```

## Verified deductions

- The TCI is ONE ~3 MB shared region passed as a single
  `TEEC_MEMREF_PARTIAL_INOUT` memref (paramTypes 0xF), split: input header/
  payload at low addresses, output region at offset 0x177008.
- The authoritative TA application status is `[tci + 0x2ee008]` (0 on success).
- `bauth_open` + Prepare opcode 1 (`BAUTH_OP_CODE_FIRST_CALL`) is ACCEPTED by
  the FINGERPRINT TA (status 0, out1==8). Opcodes 0/3/4 return status 0x33 (51).
- `BAUTH_OP_CODE_FIRST_CALL == 1` is now VERIFIED live.

## Status / non-claims

This is a non-mutating CONTROL handshake (Prepare). It is NOT enrollment,
identification, a match, an unlock, or any biometric result. The full opcode
enum (SEND_STOREPATH, GET_AUTH_ID, ...) and the enroll/identify parameter
contracts are NOT yet verified and must be confirmed before any enroll/identify
invoke. No protected storage was written; secure EFS stayed read-only. Production
`fingerprint_provider.py` remains fail-closed.
