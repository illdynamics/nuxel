# Gatekeeper (GATEKE) TA command ABI — reverse-engineered (2026-12-14)

Target: SM-G975F beyond2lte, G975FXXSEFUL1 GATEKE TA (SEC3-wrapped ELF,
STRIPPED, inner ELF extracted after the 8-byte SEC3 header). Non-mutating
disassembly only; no key/token/credential derived.

## Entry points (dynsym, from inner ELF)

| symbol | address | role |
| ------ | ------- | ---- |
| TA_CreateEntryPoint      | 0x1448 | 8-byte stub |
| TA_DestroyEntryPoint     | 0x1450 | 4-byte stub |
| TA_OpenSessionEntryPoint | 0x1458 | gk_reg_drv + TEES_InitDriver (driver registration) |
| TA_CloseSessionEntryPoint| 0x14e0 | TEES_FiniDriver |
| TA_InvokeCommandEntryPoint| 0x1528 | 1328-byte command dispatcher |

## Open path (verified live)

TA_OpenSessionEntryPoint (0x1458) calls 0x2a88 (gk_reg_drv), then
TEES_InitDriver(gk_drv_open, ...). On success prints
"TEEGRIS H/W Gatekeeper TA version : 3.500". This registers
dev://gatekeeper_driver, which the FINGERPRINT TA opens for GetKey.

## Invoke signature

TA_InvokeCommandEntryPoint(ctx, cmd_id=w1, param_types=w2, params=x20)

- `cmd_id` w1: must be 0 or 1; anything else -> 0xffff0000.
- `params` is a 4-slot param array (GP tee_param): each slot is
  { buffer ptr @0x0, size @0x8 }. The dispatcher reads:
  - slot0: [x20+0x0] buffer ptr, [x20+0x8] size
  - slot1: [x20+0x10] buffer ptr, [x20+0x18] size
  - slot2: [x20+0x20] buffer ptr, [x20+0x28] size
  - slot3: [x20+0x30] buffer ptr, [x20+0x38] size

## Sub-command discriminator (w2)

- cmd_id==0 path: `cmp w2, #0x5557` (21847) -> enroll/verify dispatch.
- cmd_id==1 path: `cmp w2, #0x557`  (1367)  -> secondary dispatch.

Both paths then validate slot sizes against 0x410 (1040), 0x419 (1049), 0x3a
(58), 0x44 (68) and 0x45 (69).

## Output layout (verbatim stores)

The verify/enroll path writes a result struct to slot0's buffer:

- `[out+0x0]` = 8-byte value (authenticator_id / user data)
- `[out+0x8]` = w4, w3 (two uint32)
- `[out+0x10]` = uint32 from stack
- `[out+0x14]` = 1 byte (byte at [x29+0xac])
- `[out+0x15]` = 69 (0x45) at `stur w2, [x21+21]`
- `[out+0x19]` = 32-byte HMAC copied from a 0x60-byte scratch at [x23+0x15]

The `0x45 == 69` length and the 32-byte trailing HMAC + 1-byte header + 64-bit
challenge/user/authenticator fields are exactly the AOSP `hw_auth_token_t`
(69 bytes: version u8, challenge u64, user_id u64, authenticator_id u64,
authenticator_type u32, timestamp u64, hmac[32]).

## Interpretation

GATEKE implements the standard AOSP hardware gatekeeper HAL. The normal-world
client marshals the AOSP `GatekeeperRequest`/`GatekeeperResponse` message
buffer into the TEE via the 4-param invoke. cmd_id 0/1 map to the HAL's
enroll/verify/supports-options dispatch. The authoritative output is a genuine
69-byte hw_auth_token_t whose HMAC key is derived in Secure World (KEYMST +
hal_pwd_hmac + TEES_DeriveKeyKDF).

## Non-claims

Command ids and sizes are recovered from the owner's own TA image. No token was
minted, no HMAC key extracted, no PIN collected. The enroll/verify commands were
NOT issued live; only the non-mutating session open was performed.

## Correction (2026-12-14, disassembly refinement)

`w2` (the "sub-command discriminator" above) is the GP TEEC **paramTypes**
argument to `TA_InvokeCommandEntryPoint`, not a symbolic sub-command id stored
in shared memory. Verified: `cmp w2, #0x5557` (ENROLL, 4 memref params) and
`cmp w2, #0x557` (VERIFY, 3 memref params); `w1` is the actual invoke cmd_id
(0=enroll, 1=verify). See
20261214-gatekeeper-wire-format-precise.md for the byte-level decomposition,
the command-buffer sizes (enroll 0x410 / verify 0x419), params[1] validated
size 0x3a (58), and the 69-byte hw_auth_token_t response.
