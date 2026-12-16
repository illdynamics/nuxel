# BAuth TA command-id enum — byte-exact verification (2026-12-14, round 3)

Non-mutating disassembly of the owner's own libbauthtzcommon.so
(BuildID 2507849631a3332289a79b0a44ef3fdf). Confirms the numeric command IDs
passed to tlc_communicate(ctx, cmd_id, tci) (=> TEEC_InvokeCommand cmd_id) for
each BAuth_* wrapper. The command id is the 2nd arg (w1/w3) at each call site.

## Verified mapping (symbol + command id)

  BAuth_Prepare          @0x4508  -> cmd id 1  (mov w3,#0x1)   PREPARE
  BAuth_Identify_Init    @0x4ff0  -> cmd id 5  (mov w3,#0x5)   IDENTIFY_INIT
  BAuth_Control_OP       @0x60a0  -> cmd id 12 (mov w3,#0xc)   CONTROL_OP
  BAuth_Hat_OP           @0x67c0  -> cmd id 13 (mov w27,#0xd)  HAT_OP

This matches tools/fingerprint/bauth/bauth.h enum bauth_cmd:
  PREPARE=1, ENROLL_INIT=2, ENROLL_DO=3, ENROLL_FINAL=4, IDENTIFY_INIT=5,
  IDENTIFY_DO=6, IDENTIFY_FINAL=7, SET_PASSWORD=8, VERIFY_PASSWORD=9,
  CANCEL=10, CONTROL_OP=12, HAT_OP=13, TEMPLATE_MIGRATION=14, TYPE_CHECK=16
(IDs 2,3,4,6,7,8,9,10,14,16 were already recovered in the prior session from the
tlc_communicate call sites; the four above are fresh re-verification this round.)

## pre_enroll challenge path (still to be closed)

BAuthService::pre_enroll() (+0x3b088 in libbauthserver.so) does NOT map to a
single dedicated BAuth export. It logs and then calls a vtable virtual method
([x8,#328]) with w1 = 0x3e8 (1000). That virtual likely delegates to
BAuth_Control_OP (cmd 12) with a GetChallenge/pre-enroll sub-opcode, or to an
internal TEE-side init_enroll_stub ("Pre enroll rand_bytes error" string lives
in the FINGERPRINT TA). The exact sub-opcode that mints preEnrollChallenge is
NOT yet pinned and must NOT be guessed into a live invoke.

## Non-claims
Command IDs are normal-world selection constants only. Verifying them does not
authorize any enroll/identify operation, mint any challenge/token, or mutate
secure state. The fail-closed gates in bauth.c remain authoritative.
