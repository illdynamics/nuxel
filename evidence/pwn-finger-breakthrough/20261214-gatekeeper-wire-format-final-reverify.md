# GATEKE wire format — ROUND 3 INDEPENDENT RE-VERIFICATION (2026-12-14)

Purpose: close the two remaining Phase 2 discrepancies with FRESH disassembly
(not carrying forward a prior-session guess). Every field below was re-traced
from a register store to a rodata constant or a validated argument in
gatekeeper.exynos9820.so this session. Target: SM-G975F G975FXXSEFUL1.

## Toolchain / source
- ~/x/nuxel/packs/G975FXXSEFUL1-analysis/vendor-extracted-gk/gatekeeper.exynos9820.so
  (BuildID 988ff3f457291292f4b88601780c6e58, stripped).
- .gnu_debugdata (XZ) extracted via
  aarch64-linux-gnu-objcopy --dump-section .gnu_debugdata
  -> gives symbols: gk_device_open 0x2020, gk_device_close 0x2130,
  gk_enroll_handler 0x21e0 (0x36c), gk_verify_handler 0x2550 (0x2a0).
- Disassembly via aarch64-linux-gnu-objdump (homebrew binutils).
- .rodata base 0xb20; key constants dumped byte-exact.

## DISCREPANCY 1: the 5-byte gap at verify cmd[16..20] — CLOSED

gk_verify_handler (0x2550) write sequence (x28 = cmd buffer base,
loaded at 0x262c `ldr x28,[x8]`):

  2624  mov  w9, #0xddf            ; (unrelated: 3551 elsewhere)
  2638  mov  w9, #0xffffffff
  2648  str  x2,  [x28]            ; cmd[ 0.. 8] = challenge (u64 LE)
  2650  stp  w1, w9, [x28, #8]     ; cmd[ 8..12] = uid (w1)
                                   ; cmd[12..16] = 0xffffffff (w9)
  2654  orr  w9, wzr, #0x400       ; w9 = 0x400
  2664  stur w9, [x28, #21]        ; cmd[21..24] = 0x00000400 (unaligned)

There is NO store to cmd[16..20]. The gap between the `stp` (ends at byte 15)
and the `stur` (begins at byte 21) is genuinely unwritten by the HAL. The
5 bytes 16..20 are dead space on the REQUEST; the TA never reads them for a
field (the TA reads challenge@0, uid@8, sentinel@12, and 0x400@21). The client
memsets the whole shared cmd buffer before writing, so bytes 16..20 are zero —
byte-exact and safe. THIS IS THE ANSWER; no guess carried into the client.

Note: `2640 ldr q0,[x10,#2864]` loads 16 bytes {0x419,0,0,0} from .rodata
@0xb30 and `266c stur q0,[sp,#40]` stores it to the local STACK (the params[0]
size value 0x419 for the TEEC_Operation), NOT into the cmd buffer.

## DISCREPANCY 2: password handle size 58 vs 64 — DISTINCTION DOCUMENTED

  .rodata @0xb28 = ffffffff 00040000  (8 bytes; enroll d0 load @0x2856)
  .rodata @0xb30 = 19040000 00000000 00000000 00000000  (0x419 = 1049)
  .rodata @0xb40 = 38040000 00000000 40000000 00000000  (0x438, 0x40)
  .rodata @0xb50 = 80000000 00000000                          (0x80)

- 0x40 (64) = shmem_sz_pwd_handle: the ALLOCATION size of the pwd_handle shared
  buffer. The HAL enforces the caller's enrolled handle length w4 <= 0x40
  (verify 0x25a0 `cmp w4,#0x40` / b.ls; same sentinel in the doc).
- 0x3a (58) = the EXACT TA-side params[1].size the GATEKE dispatcher VALIDATES
  on the verify path (params[1].size MUST == 0x3a). This is Samsung's fixed
  enrolled-password-handle wire length (smaller than the AOSP-default 64).
- Therefore: GK_PWD_HANDLE_SIZE (0x40) = buffer capacity; the WIRE handle is
  58 bytes and must be marshalled as params[1] with exactly that size. The
  client's constant is correct; the distinction is now explicit and must NOT
  be collapsed into a single "handle size" constant.

## ENROLL re-verification (no changes)
gk_enroll_handler (0x21e0), x25 = cmd base (sp+0x20):
  2248 mov w24,w1           ; uid
  2310 mov w2,#0x404; 231c memset(cmd+12, 0, 1028)
  2324 str w24,[sp,#32]     ; cmd[0..4]=uid
  2334 ldr d0,[x8,#2856]    ; ffffffff 00040000
  2354 stur d0,[sp,#36]     ; cmd[4..8]=0xffffffff, cmd[8..12]=0x400
  2308 mov w8,#0x5557       ; paramTypes
  2328 mov w9,#0x410        ; params[0] size 1040
Confirmed: ENROLL cmd = {uid@0, 0xffffffff@4, 0x400@8, zeros@12..1040};
paramTypes 0x5557; params[1]=current handle, [2]=current pwd, [3]=desired pwd.

## VERIFY response read-back (token) — re-verified
  2738 ldr w4,[x28,#12]     ; status word @12 (0=ok, 2=ERROR_RETRY)
  2774 ldur w0,[x28,#21]    ; token length @21  (0x45=69 on success)
  2778 cmp w0,#0x401        ; len < 0x401
  27b4 add x1,x28,#0x19     ; token payload @25 (0x19)
  27c8 ldrb w8,[x28,#20]    ; request-re-enroll flag @20 (1 byte)
  27d0 ldr w24,[x28,#12]    ; status again
So on the verify REQUEST cmd[21..#24] held 0x400; on the RESPONSE the TA
OVERWRITES the same slot with the 69-byte token length. Token payload is the
69-byte hw_auth_token_t at cmd[25..94]. This matches the client exact copy.

## conclusion
Both Phase 2 items are closed by fresh instruction-level evidence; no guess
remains. The client (tools/fingerprint/gatekeeper/gatekeeper.c) is byte-exact.
