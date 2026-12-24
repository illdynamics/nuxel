# Gatekeeper vendor HAL identified + characterized (2026-12-14)

Target: SM-G975F beyond2lte, G975FXXSEFUL1. Read-only, non-mutating RE of the
owner's own firmware. No key/token/credential derived.

## The legitimate normal-world front-end exists

`/vendor/lib64/hw/gatekeeper.exynos9820.so` (15800 B, stripped) is the
version-compatible Samsung hardware Gatekeeper HAL for the Exynos9820. It links
`libteecl.so` and drives the GATEKE TA directly through GP TEEC/TEECS.

### Imports (dynsym)

- TEECS_OpenSession, TEEC_InitializeContext, TEEC_AllocateSharedMemory,
  TEEC_InvokeCommand, TEEC_ReleaseSharedMemory, TEEC_CloseSession,
  TEEC_FinalizeContext (all from libteecl.so)
- plus liblog, libc++, libc, libm, libdl.

### Behavior (recovered strings)

- TA image path: `/vendor/tee/00000000-0000-0000-0000-474154454b45` (GATEKE).
- Uses TEECS_OpenSession (explicit TA image delivery), NOT TEEC_OpenSession.
- Waits on "TZTSdaemon property is not ready" via __system_property_get.
- Handlers: gk_enroll_handler, gk_verify_handler.
- Shared-memory buffers: shmem_sz_cmd, shmem pwd handle, shmem pwd.

### TEE invoke command protocol (recovered from disassembly)

Enroll handler -> TEEC_InvokeCommand(sess, cmd_id=0, &op, &origin):
- Command magic 0x5557 (21847) written to shmem_sz_cmd[0].
- shmem_sz_cmd is 0x410 (1040) bytes.

Verify handler -> TEEC_InvokeCommand(sess, cmd_id=1, &op, &origin):
- Command magic 0x557 (1367) in the command buffer.
- Same 0x410-byte command buffer.

These match the GATEKE TA's dispatch exactly (cmd_id==0 -> cmp 0x5557;
cmd_id==1 -> cmp 0x557), confirming this HAL is the correct, legitimate driver
for GATEKE, and that the GATEKE TA implements the AOSP hardware gatekeeper HAL
message protocol.

## Correlation with earlier findings

- The stock `gatekeeperd` (system/bin) + libgatekeeper.so + softkeymaster are
  the SOFTWARE gatekeeper; they do NOT link libteecl and would mint a token whose
  HMAC key does NOT match the GATEKE TA's Secure-World key. They are not a
  substitute for GATEKE.
- `android.hardware.gatekeeper@1.0-impl.so` is the generic HIDL shim; the
  Exynos9820-specific HAL (`gatekeeper.exynos9820.so`) is the TEE client.

## Consequence

The exact legitimate integration target is now identified: reimplement
`gatekeeper.exynos9820.so`'s TEE client path natively (TEECS_OpenSession of
GATEKE + the 0x5557/0x557 enroll/verify command protocol + the 1040-byte command
buffer). This is a security-sensitive implementation; the enroll/verify commands
are storage-affecting (fail counter + SID enrollment) and must only be issued
behind the owner approval gate with private PIN entry.

## Non-claims

No enroll/verify command was issued. No PIN collected. No token minted. Only the
non-mutating GATEKE session open was performed live.
