# GATEKE wire format — FULLY RESOLVED (2026-12-14, round 2)

Target: SM-G975F beyond2lte, G975FXXSEFUL1, GATEKE TA (474154454b45) +
gatekeeper.exynos9820.so + android.hardware.gatekeeper@1.0-impl.so.
Non-mutating reverse-engineering of the owner's own recovered firmware.
No key/token/PIN/credential was derived or minted.

This document REPLACES the "remaining gap (must NOT be guessed)" note in
20261214-gatekeeper-wire-format-precise.md. That gap is now CLOSED by
byte-level disassembly of BOTH the caller (vendor HAL + HIDL shim) and the
callee (GATEKE TA), plus the GPL kernel wire ABI. Nothing below is guessed:
every field is traced from a register store to a fixed rodata constant or a
validated argument.

## Sources of truth (all owner-recovered, byte-exact)

1. GATEKE TA inner ELF (SEC3-wrapped, inner ELF @ file offset 8), stripped.
   Entry points from dynsym:
     TA_OpenSessionEntryPoint  0x1458  (gk_reg_drv + TEES_InitDriver)
     TA_InvokeCommandEntryPoint 0x1528  (1328-byte dispatcher)
2. gatekeeper.exynos9820.so (vendor HAL). .gnu_debugdata (XZ) gives the
   authoritative function symbols:
     gk_device_open  0x2020
     gk_device_close 0x2130
     gk_enroll_handler 0x21e0 (0x36c)
     gk_verify_handler 0x2550 (0x2a0)
3. android.hardware.gatekeeper@1.0-impl.so (gk-impl, the HIDL shim), with
   mangled symbols _Z..Gatekeeper6enroll.. (0x23d8) and ..Gatekeeper6verify..
   (0x24f0) which show the EXACT hidl_vec -> HAL argument marshalling.
4. GPL kernel ABI on-device: drivers/misc/tzdev/teec/iw_messages.h
   (struct tee_operation = {uint32 tee_param_types; entry_point_params
   tee_params[4]} where each param is shared_buffer_description
   {offset,size,id} u32 x3 => 52-byte wire op) and
   include/tzdev/tee_client_api.h (TEEC_Operation: started u32, paramTypes
   u32, TEEC_Parameter params[4] (24-byte union), imp*).

## Invoke ABI (callee, TA_InvokeCommandEntryPoint 0x1528)

  TA_InvokeCommandEntryPoint(ctx, w1=cmd_id, w2=param_types, x3=params)

- w1 == 0 -> ENROLL  path, requires w2 == 0x5557.
- w1 == 1 -> VERIFY  path, requires w2 == 0x557.
- anything else -> 0xffff0000 (TG_ERROR_GENERIC).

w2 (0x5557 / 0x557) is the GP TEEC paramTypes, NOT a command-buffer magic.
The TA reads each param slot as TEE_Param = {void* buffer @+0, size @+8},
stride 16 bytes.

ENROLL param-size validation:
  params[0].size MUST == 0x410 (1040).
  params[1].size in [0x3a, 0x400]  ( `sub size,#0x3a; cmp #0x3c6` ).
  params[2] / params[3] optional (0 allowed).

VERIFY param-size validation:
  params[0].size MUST == 0x419 (1049).
  params[1].size MUST == 0x3a (58).
  params[2] optional.

## Command buffer layout (params[0], recovered from HAL stores)

### ENROLL (1040 bytes, params[0] of 0x5557)
  cmd[ 0.. 4] = uid            (uint32 LE)  (`str w24,[sp,#32]`)
  cmd[ 4.. 8] = 0xffffffff     (uint32 LE, "no existing handle" sentinel)
  cmd[ 8..12] = 0x00000400     (uint32 LE)  (rodata @0xb28, 8-byte const
                                              {0xffffffff,0x400} `ldr d0`)
  cmd[12..1040] = zeroed       (`memset 1028` at +12)

  params[1] = password_handle  (SizedBuffer: existing handle data, may be
                                length 0 => empty)
  params[2] = provided_password (SizedBuffer: current password, may be empty)
  params[3] = desired_password  (SizedBuffer: new password)
  (param argument order recovered from gk-impl Gatekeeper::enroll: x2=current
   handle ptr, w3=handle len, x4=current pwd ptr, w5=current len, x6=desired
   pwd ptr, w7=desired len; HAL malloc-copies each into its own buffer and
   passes them as op.params[1..3].)

### VERIFY (1049 bytes, params[0] of 0x0557)
  cmd[ 0.. 8] = challenge      (uint64 LE)  (`str x2,[x28]`)
  cmd[ 8..12] = uid            (uint32 LE)
  cmd[12..16] = 0xffffffff     (uint32 LE)  (`stp w1,w9,[x28,#8]`)
  cmd[16..20] = (5 zero bytes, untouched)
  cmd[21..25] = 0x00000400     (uint32 LE)  (`stur w9,[x28,#21]`, w9=0x400)
  cmd[25..1049] = zeroed

  params[1] = enrolled_password_handle (SizedBuffer, in pwd_handle shmem,
                len = enrolled handle size, validated <= 0x40)
  params[2] = provided_password (SizedBuffer, in pwd shmem, len <= 0x80)
  (param order recovered from gk-impl Gatekeeper::verify: w1=uid, x2=challenge,
   x3=enrolled handle ptr, w4=handle len, x5=provided pwd ptr, w6=pwd len.)

## TEEC_Operation (caller side, stock libteecl)

  op.started    = 0     (TEEC_OPERATION_STARTED mask not required)
  op.paramTypes = 0x5557 (enroll) | 0x0557 (verify)
  Enroll  params: [0]=cmd(0x410) [1]=handle [2]=current pwd [3]=desired pwd
  Verify  params: [0]=cmd(0x419) [1]=enrolled handle [2]=provided pwd [3]=NONE

  Wire param types decompose (low nibble = param 0):
    0x5557 = [7 TEMP_INOUT, 5 TEMP_INPUT, 5 TEMP_INPUT, 5 TEMP_INPUT]
    0x0557 = [7 TEMP_INOUT, 5 TEMP_INPUT, 5 TEMP_INPUT, 0 NONE]

## Response (TEE-written into params[0] cmd buffer)

VERIFY success (recovered from gk_verify_handler 0x2738-0x27d0):
  cmd[0x0c=12] = status word (0 = success, 2 = ERROR_RETRY).
  cmd[0x14=20] = 1-byte "request re-enroll" flag.
  cmd[0x15=21] = token length (0x45 = 69).
  cmd[0x19=25] = the 69-byte hw_auth_token_t (version u8, challenge u64,
                 user_id u64, authenticator_id u64, authenticator_type u32,
                 timestamp u64, hmac[32]).
  The HAL then does: `ldur w0,[x28,#21]` (len), `ldrb w8,[x28,#20]` (flag),
  and memcpy(69 bytes) from `x28+0x19` into the out token. The token minter
  (TA fn 0x2698, hal_pwd_hmac family) builds the packed token with
  authenticator_id==0 (SID, populated by post_enroll) and
  authenticator_type==0x1000000 (HW_AUTH_PASSWORD<<24).
ENROLL success: enrolled password handle copied back; length word validated
  < 0x401. HAL gates on status==0 then reads length and copies the handle
  bytes from the cmd buffer (handle payload @ cmd+0x10).
ERROR_RETRY (status==2): retry timeout word at a fixed reply offset.

## Native client plan (teegris-client.c already correct)

The existing tg_invoke_command + tg_operation/tg_param/tg_regmemref client
already matches the GPL wire ABI (52-byte wire op; 12-byte shared_buffer_desc
{offset,size,id}; partial memrefs normalized to TEMP and encoded as
{offset,size,id} of the registered parent shmem). The gatekeeper layer only
needs to marshal the cmd buffer bytes above and set the three/four registered
shmem params. No new transport work is required.

## Non-claims / security invariants (unchanged)

- Enroll/verify are STORAGE-AFFECTING (SID + fail counter + persistent
  objects in Secure World). They are only issued behind explicit owner
  approval + private PIN entry. The fail-closed gate stays.
- The 69-byte hw_auth_token_t HMAC key (KEYMST + hal_pwd_hmac +
  TEES_DeriveKeyKDF) never leaves Secure World. Not extracted/forged/replayed.
- Owner PIN is never collected/logged/hardcoded/transmitted.
