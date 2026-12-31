# Samsung BAuth fingerprint TA client API — reverse-engineered reference

Reverse-engineered from the owner's own recovered firmware binaries
(`G975FXXSEFUL1-analysis/vendor-extracted/lib64_libbauthtzcommon.so` and
`lib64_libbauthserver.so`), aarch64 ELF, disassembled without patching any
Secure-World component. This documents the NORMAL-WORLD client contract so a
native reimplementation can drive the Samsung-signed FINGERPRINT TA through the
standard GP TEEC/TEECS invoke path. No Secure-World firmware is modified.

## Session / context lifecycle

The client keeps an `mc_comm_ctx` opaque context plus one global shared-memory
"TCI" buffer (`fp_tci`) and a second global `fpdr_tci`. Observed layout of the
`mc_comm_ctx` from `tlc_open` (offsets are byte offsets from the context base):

| offset | field | notes |
| ------ | ----- | ----- |
| 0x00   | TEEC_Context | passed to TEEC_InitializeContext |
| 0x08   | destination UUID ptr | passed as dst to TEEC(TEECS)_OpenSession |
| 0x18   | TEEC_Session | used by TEEC_InvokeCommand / TEECS_SetCluster |
| 0x20   | TCI shared-memory descriptor | TEEC_AllocateSharedMemory buffer |
| 0x28   | TCI size | 0x002ee00c (3,014,668 bytes) |
| 0x30   | TCI flags | 3 = TEEC_MEM_INPUT | TEEC_MEM_OUTPUT |

`tlc_open` flow:
1. TEEC_InitializeContext(ctx, name)
2. If `isDtaVerHigher` (preloaded/downgrade path) read the TA image file
   `/vendor/tee/00000000-0000-0000-0000-46494e474502` and call
   `TEECS_OpenSession(ctx, &ctx[0x8], &ctx[0x18], image, image_size, 0, NULL, NULL, NULL, origin)`;
   otherwise `TEEC_OpenSession` (TA already loaded by driver loader).
3. TEECS_SetCluster(&ctx[0x18], 0)
4. TEEC_AllocateSharedMemory(ctx, &ctx[0x20], 0x2ee00c, 3) -> the TCI buffer.

## TCI shared-memory layout (`tciMessage_t`, fp_tci base)

The single ~3 MB TCI buffer is split into an input region (low addresses) and an
output region (high addresses). Reverse-engineered offsets (byte offsets from the
TCI base):

| offset     | size | field | notes |
| ---------- | ---- | ----- | ----- |
| 0x00        | 4   | command | TZ_CMD_* (e.g. 1=Prepare, 2=Enroll_Init, 10=Cancel) |
| 0x04        | 4   | command dup | same command id |
| 0x08        | 4   | version/status | (used by some commands) |
| 0x0c        | 4   | uint32 param | e.g. user_id / quality / opcode |
| 0x10        | ... | input data | first input payload (e.g. 100-byte enroll token, store path) |
| 0x110 (272) | 4   | uint32 param2 | e.g. store-path length or mode |
| 0x114 (276) | 4   | uint32 param3 | |
| 0x118 (280) | 100 | store_path / string | NUL-terminated path/user string |
| 0xa010 (40976) | 4 | input length | length of the first input buffer |
| 0xa014       | 4 | output length | returned output payload length |
| 0x177008 (1,538,056) | 4 | output word 1 | first result word (`*out1`) |
| 0x177010            | 4 | output word 2 | second result word (`*out2`) |
| 0x177004            | 4 | status flag | checked == 1 |
| 0x177014            | ... | output data | returned payload (length = status word) |
| 0x181014            | 4 | result/data length | result word |
| 0x2ee008            | 4 | TA app status | authoritative TA return code (VERIFIED: 0=ok, 0x33/51 on bad opcode) |

The TCI is one ~3 MB shared region: the input header/payload occupies the low
addresses, the output region begins at 0x177008. The whole TCI is passed as ONE
`TEEC_MEMREF_PARTIAL_INOUT` memref (paramTypes == 0xF). The TEE writes the
application-level status to `[tci + 0x181014]` (this is what the Secure World
logs as "Trustlet Fingerprint::Returning N").

## LIVE verification (2026-12-14, native glibc client)

Verified live against the running reference runtime (tzdaemon + tzts_daemon
loaded, fingerprint TA reachable):

- `tg_open_session` -> 0x00000000, origin=4 (TG_ORIGIN_TRUSTED_APP).
- Before `CMD_SET_SHMEM_RIGHTS` grant: invoke rejected at TEE core with
  `iwshmem_mmap ... errno 13` / "Failed to decode parameters" (origin=3).
- After granting the TCI region via `CMD_SET_SHMEM_RIGHTS` (mirrors the kernel's
  `TEEC_RegisterSharedMemory`): Prepare (cmd 1) accepted by the FINGERPRINT TA
  (origin=4), TA logged `FINGERPRINT commandId : 1`, `tl_prepare_stub ...`,
  and returned an application status ("Returning 0" on the first call).
- The session-open and Prepare are non-mutating control handshakes; they are
  NOT a biometric match and must never be reported as one.

## Command IDs (invoke command id == TCI fields [0] and [4])

| id | symbol | function |
| -- | ------ | -------- |
| 1  | BAuth_Prepare | initialize / handshake the fingerprint HAL session |
| 2  | BAuth_Enroll_Init | begin enrollment (token, store path, user id) |
| 3  | BAuth_Enroll_Do | enroll acquisition step (progress/multi-pass) |
| 4  | BAuth_Enroll_Final | complete enrollment |
| 5  | BAuth_Identify_Init | begin identification (loaded auth/challenge) |
| 6  | BAuth_Identify_Do | identify acquisition step |
| 7  | BAuth_Identify_Final | produce/verify identification result |
| 8  | BAuth_Set_Password | set device password (enrollment binding) |
| 9  | BAuth_Verify_Password | verify device password |
| 10 | BAuth_Cancel | cancel outstanding operation |
| 12 | BAuth_Control_OP | control op (sensor on/off, test, etc.) |
| 13 | BAuth_Hat_OP | HAT op (hardware/Iris/finger co-ordination) |
| 14 | BAuth_Template_Migration | migrate templates |
| 16 | BAuth_Mutex_Ctl / BAuth_Type_Check | type check / mutual-exclusion control |

## Exported C symbols and (reverse-engineered) signatures

```c
int BAuth_SessionOpen(int mode);                 // 0..9, selects sensor/auth mode
int BAuth_Open(void);                            // stub (returns 0)
int BAuth_Close(void);                           // stub (returns 0)
int BAuth_SessionClose(void);

// ctx = fp_tci/mc_comm_ctx base (first uint32 = user_id/opcode)
int BAuth_Prepare(void *ctx, const void *in, uint32_t in_len,
                  void *out, void *out_len_ptr, int *out2);
int BAuth_Enroll_Init(void *ctx, const void *token, uint32_t token_len,
                      const void *store_path, uint32_t store_len,
                      const void *user_id, void *out);
int BAuth_Enroll_Do(void *ctx, const void *in, uint32_t in_len,
                    void *out, void *out_len, void *out2);
int BAuth_Enroll_Final(void *ctx, void *out, void *out_len, void *out2);
/* Vendor ABI @0x4ff0, eight arguments:
   x0 ctx, x1 challenge, w2 challenge_len, x3 user, w4 user_len,
   x5 set_id, w6 set_id_len, x7 out.

   This target's vendor wrapper passes the 69-byte Gatekeeper token as the
   challenge input. TCI[0x08] receives *(uint32_t *)out, TCI[0x0c] receives
   the first word of the x3 user argument, TCI[0x10..0x10f] receives the
   challenge bytes, TCI[0x110] receives set_id, length at TCI[0x6410c] is
   user_len (max 0x64000), TCI[0x64114] receives a second user/set-id word,
   and length at TCI[0x64118] is set_id_len (max 0x400). */
int BAuth_Identify_Init(void *ctx, const void *challenge, uint32_t clen,
                        const void *user, uint32_t ulen, const void *set_id,
                        uint32_t sid_len, void *out);
int BAuth_Identify_Do(void *ctx, const void *in, uint32_t in_len,
                      void *out, void *out_len, void *out2);
int BAuth_Identify_Final(void *ctx, void *out, void *out_len, void *out2);
int BAuth_Set_Password(void *ctx, ...);
int BAuth_Verify_Password(void *ctx, ...);
int BAuth_Cancel(void *ctx);                     // command id 10
int BAuth_Control_OP(void *ctx, const void *in, const void *in2,
                     uint32_t op, void *out, void *out_len);
int BAuth_Hat_OP(void *ctx, const void *in, const void *in2,
                 uint32_t op, void *out, void *out_len);
int BAuth_Template_Migration(void *ctx, const void *in, uint32_t in_len,
                             void *out, uint32_t *out_len, void *a, void *b, void *c);
int BAuth_Mutex_Ctl(void);                       // command id 16 (mutex)
int BAuth_Type_Check(void *ctx);                 // command id 16 (type check)
int BAuth_Get_Ta_Version(void *ctx, int *version_out);
```

Signatures marked `...` or with repeated `void *out` need exact register-level
confirmation before the corresponding command is issued. The enrollment/identify
signatures above were recovered from the caller (`libbauthserver.so`) register
setup and the callee prologues.

## Security invariants (non-negotiable)

- FINGERPRINT TA and all driver TAs remain Samsung-signed and unmodified.
- Acquisition, image buffering, template construction and matching stay inside
  the TEE; the normal-world client only supplies control parameters + a user id.
- `fp_tci` is plain shared memory: it must NEVER be read back as proof of a match.
  Only the Secure-World reply (origin == TG_ORIGIN_TRUSTED_APP) is authoritative.
- Live enroll/identify invoke is issued only behind a safe-deploy approval gate.
  Non-mutating diagnostics (Prepare / Get_Ta_Version / Control-style reads) first.

## Enrollment parameter layout (reverse-engineered, NOT yet issued live)

### BAuth_Enroll_Init TCI input (command id 2)

| TCI offset | field | notes |
| ---------- | ----- | ----- |
| 0x00 | command = 2 | Enroll_Init |
| 0x04 | command dup = 2 | |
| 0x0c | arg0 | `[ctx]` first uint32 (user id / op) |
| 0x10 | enrollment token | memcpy, up to 0x100 (256) bytes — this carries the Gatekeeper/`
`hw_auth_token` (HMAC-tagged proof of prior PIN auth) |
| 0x110 (272) | uint32 param | arg3 (partial: store-path related / fido?) |
| 0x114 (276) | uint32 param | arg4 |
| 0x118 (280) | store_path | NUL-terminated, up to 0x64 (100) chars |

Recovered caller setup (`FPBAuthService::enroll` -> BAuth_Enroll_Init):
token buffer + token length + store path + two uint32 params + an out pointer.
The `hw_auth_token_t` is issued by the Gatekeeper TA after a legitimate PIN
verify and is the **trusted enrollment authority**; it must never be fabricated.

### Trusted enrollment authority (external to libbauthtzcommon)

- `BAuth_GetK_From_KM` and `BAuth_Decap_Key` are empty stubs (return 0) in this
  library; enrollment keying/authorization is performed by the Gatekeeper and
  KeyMaster TAs (both present as storage owners in the live srt), orchestrated
  by `libbauthserver.so`/`fingerprint.default.so` (the binder HAL) rather than
  the low-level TEE client.
- Therefore a native enrollment path requires a corresponding Gatekeeper/
  KeyMaster normal-world client (to obtain a genuine `hw_auth_token_t` after the
  owner enters their PIN privately), not just the fingerprint TA invoke.
- This remains the forward gate: physical enrollment requires the owner's PIN
  (never logged/collected) to mint a legitimate token, plus safe-deploy approval
  before any storage write.

## Enrollment authorization gate — definitively characterized (2026-12-14)

The Secure-World FINGERPRINT TA image (SEC3-wrapped ELF,
`vendor-extracted/tee_00000000-0000-0000-0000-46494e474502`) is not fully
encrypted; its diagnostic/assert strings are recoverable and disclose the exact
authorization contract. The following strings (verbatim, from the owner's own
recovered firmware) are the authoritative evidence:

- `GetKey Failed to connect to gatekeeper`
- `dev://gatekeeper_driver`
- `CreateAuthToken GetKey fail : %d`
- `CreateAuthToken sid is 0`
- `CreateAuthToken authid is 0`
- `AuthToken HMAC Fail!! : %d`
- `IntegrityCheckAuthToken HMAC Fail!! : %d`
- `IntegrityCheckAuthToken memcmp not match`
- `ctx->preEnrollChallenge.challenge != hat->challenge`
- `tl_hat_op_stub IntegrityCheckAuthToken fail`
- `qfp_generate_auth_token` / `verify_auth_token`

Interpretation (non-mutating reverse-engineering only):

1. The FINGERPRINT TA binds an enrollment/authentication operation to a
   standard 69-byte AOSP `hw_auth_token_t`
   (version/challenge/user_id/authenticator_id/authenticator_type/timestamp/
   32-byte HMAC).
2. The HMAC key used to mint and verify that token is NOT held in the normal
   world. `BAuth_Hat_OP` makes the FINGERPRINT TA open `dev://gatekeeper_driver`
   inside the Secure World, call `GetKey` on the GATEKE (Gatekeeper) TA, and
   then `CreateAuthToken`/`IntegrityCheckAuthToken`.
3. `IntegrityCheckAuthToken` performs both an HMAC compare and a `memcmp`
   (challenge/SID binding); `ctx->preEnrollChallenge.challenge !=
   hat->challenge` additionally binds the token to the pre-enroll challenge
   freshly minted for this operation.

Consequence: enrollment requires a genuine, freshly-HMAC'd `hw_auth_token_t`
minted after the owner privately verifies their credential through the
Gatekeeper TA. The token cannot be fabricated in the normal world, and a token
replayed from a different challenge/SID is rejected by `memcmp`. Nuxel's
independent scrypt PIN is a separate credential with no binding to the Samsung
Gatekeeper SID/`auth_token_key`; it does not (and must not) silently stand in
for that authority.

Remaining gate (smallest actionable next step): implement the legitimate
Gatekeeper normal-world client path (libteecl-based `gatekeeperd` equivalent)
against the GATEKE TA to, after a private owner PIN verification, obtain a real
`hw_auth_token_t`, then feed it to `BAuth_Enroll_Init` exactly as the recovered
`libbauthserver.so` caller does. This is a security-sensitive implementation and
must preserve the existing Gatekeeper SID anchor
(`/mnt/vendor/efs/tee/srt/...GATEKE...2147483648`, four existing records) and be
validated offline before any live enrollment is issued.
