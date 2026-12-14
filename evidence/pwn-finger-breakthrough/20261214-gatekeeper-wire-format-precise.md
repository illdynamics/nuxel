# GATEKE wire format — precise (2026-12-14)

Target: SM-G975F beyond2lte, G975FXXSEFUL1. Non-mutating reverse-engineering of
the owner's own firmware. Sources of truth (byte-level, authoritative):

1. `gatekeeper.exynos9820.so` (vendor HAL, /vendor/lib64/hw, 19520 B, aarch64,
   stripped, links libteecl.so) — recovered via read-only debugfs from
   /dev/sda26 (vendor partition) this session.
2. GATEKE TA inner ELF (`00000000-0000-0000-0000-474154454b45`, SEC3-wrapped,
   inner ELF at file offset 8) — disassembled this session.

No enroll/verify was issued live. No PIN/token/key/credential was derived.

## Correction to prior evidence

The earlier note "command magic 0x5557 / 0x557" conflated the GP TEEC invoke
**paramTypes** argument with a command magic in the shared buffer. Byte-level
disassembly of `TA_InvokeCommandEntryPoint` resolves this:

`TA_InvokeCommandEntryPoint(ctx, cmd_id=w1, param_types=w2, params=x3)`

- `cbz w1` -> cmd_id == 0 is the ENROLL path; `cmp w1, #1` -> cmd_id == 1 is
  the VERIFY path; anything else returns 0xffff0000.
- ENROLL path then requires `param_types(w2) == 0x5557`.
- VERIFY path then requires `param_types(w2) == 0x557`.

0x5557 and 0x557 are therefore GP TEEC **param types** (the 4-nibble field),
NOT a magic value stored in the command buffer. Decomposed (low nibble =
param 0):

- ENROLL paramTypes 0x5557 = params [TEMP_INOUT(7), TEMP_INPUT(5),
  TEMP_INPUT(5), TEMP_INPUT(5)] — four memory references.
- VERIFY paramTypes 0x0557 = params [TEMP_INOUT(7), TEMP_INPUT(5),
  TEMP_INPUT(5), NONE(0)] — three memory references.

## Invoke parameters (TEE-side tee_param array, 16 B each: ptr@+0, size@+8)

### Enroll (cmd_id 0, paramTypes 0x5557)
| param | role                 | validated size |
|-------|----------------------|----------------|
| 0     | command buffer       | 0x410 (1040)   |
| 1     | (sized buffer)       | 0x3a (58)      |
| 2     | (optional)           | 0 allowed      |
| 3     | (optional)           | 0 allowed      |

### Verify (cmd_id 1, paramTypes 0x557)
| param | role                 | validated size |
|-------|----------------------|----------------|
| 0     | command buffer       | 0x419 (1049)   |
| 1     | (sized buffer)       | 0x3a (58)      |
| 2     | (input, optional)    |                |

## Vendor HAL shared-memory sizes (.rodata, byte-exact)

- shmem_sz_cmd        @0xb40 = 0x438 (1080)
- shmem_sz_pwd_handle @0xb48 = 0x040 (64)
- shmem_sz_pwd        @0xb50 = 0x080 (128)

The HAL allocates these three via TEEC_AllocateSharedMemory and passes the
command buffer as params[0] with an explicit size of 0x410 (enroll) / 0x419
(verify); the password handle / password are copied into the pwd_handle /
pwd shared buffers and referenced from the command buffer.

## Command buffer header (enroll, decoded from gk_enroll_handler 0x21e0)

- cmd[0..4]   = uid (uint32, little-endian)   (`str w24,[sp,#32]` == user id)
- cmd[4..12]  = 0x00000400FFFFFFFF (8-byte constant loaded from .rodata+0xb28)
  — the AOSP serialized "no existing password handle" header
  (size 0xFFFFFFFF = -1 => absent handle) followed by a sizing/version word.
- cmd[12..1040] = zeroed staging (`memset(sp+0x2c, 0, 1028)`); the SizedBuffer
  payloads are copied into the separately-marshalled pwd_handle/pwd shared
  buffers, referenced by the request header.

## Response (authoritative, TEE-written)

Both handlers read a status word from the reply:
- status == 0 : success.
- status == 2 : ERROR_RETRY timeout (retry value at a fixed reply offset).

### Verify response = hw_auth_token_t (69 bytes)
`stur w2(#0x45=69), [cmd+21]` then a 32-byte HMAC copied from a Secure-World
scratch at +0x15; this is exactly the AOSP `hw_auth_token_t`
(version u8 + challenge u64 + user_id u64 + authenticator_id u64 +
authenticator_type u32 + timestamp u64 + hmac[32] == 69 B).

### Enroll response = enrolled password handle
The TA returns an enrolled credential handle whose length is read from a reply
offset and validated < 0x401 (1025); the handle bytes are copied back into the
caller's out buffer.

## Security invariants (unchanged, non-negotiable)

- Enroll/verify are storage-affecting (SID + fail counter + persistent objects)
  and must be issued only behind explicit owner approval + private PIN entry.
- The 69-byte hw_auth_token_t is minted by GATEKE in Secure World; its HMAC key
  (KEYMST + hal_pwd_hmac + TEES_DeriveKeyKDF) never leaves Secure World.
- The provider stays fail-closed; the replay/challenge/SID binding is enforced
  by the FINGERPRINT TA's IntegrityCheckAuthToken (HMAC + memcmp).

## Remaining gap (must NOT be guessed)

The exact byte-serialization of the AOSP SizedBuffer request fields for the
password handle / password within the 0x410/0x419 command buffer is still being
traced against the AOSP gatekeeper serialization contract. Until this is
byte-exact, live enroll/verify is NOT issued; the client framing remains
structural + fail-closed only.

## AOSP serialization reference (authoritative, for reconciliation)

The upstream AOSP hardware gatekeeper serialization
(system/gatekeeper/gatekeeper_messages.cpp, android11-release) is:

- serial_header_t (packed 8 B): { uint32 error; uint32 user_id; }
- SizedBuffer: { uint32 length; uint8 data[length]; } with length==0 => null,
  serialized as length (uint32 LE) followed by data IFF length != 0.
- EnrollRequest: password_handle + enrolled_password + provided_password
  (three SizedBuffers after the header).
- VerifyRequest: challenge (uint64) + password_handle (SizedBuffer) +
  provided_password (SizedBuffer).
- VerifyResponse: auth_token (SizedBuffer, 69-byte hw_auth_token_t) +
  request_reenroll (bool).

Samsung's GATEKE HAL (this device, byte-level disassembly) diverges: it writes
user_id at command-buffer offset 0 (not 4) followed by a fixed
0x00000400FFFFFFFF word, and carries the SizedBuffer payloads as the
dedicated TEEC params (params[1..3]) rather than serializing them inline into
the command buffer. This is a Samsung-tzdev-specific framing, so the upstream
AOSP buffer layout is a reference only and is NOT substituted for the
device-specific disassembly. No live enroll/verify is issued until the exact
Samsung framing is byte-confirmed.
