# Pre-enroll Control_OP live qualification (2026-12-15)

Non-storage probe: `fp-tool --pre-enroll` = Prepare(op 1) then Control_OP(43).

Recovered from libbauthtzcommon.so disassembly (byte-exact):
- Control_OP TCI: TCI[0x0c]=op; reply tag TCI[0x177004] must == 12;
  reply length word TCI[0x271014]; reply data TCI[0x177014].
- Enroll_Init TCI: TCI[0x0c]=op/state, TCI[0x10]=token(len at 0xa010),
  TCI[0x110]=0, TCI[0x114]=7, TCI[0x118]=store_path, reply tag == 2.
- Enroll_Do: reply tag == 3, data 0x177024, length 0x1db024.
- Enroll_Final: reply tag == 4.
- Prepare: reply tag == 1, data 0x177014, length 0x181014.

Live result (TA trace):
  FINGERPRINT commandId : 12 ; do_extra_control opcode : 43 ;
  *out_data_len < BAUTH_CHALLENGE_LEN  -> failed 51  (when TCI[0x271014]=0)
  -> after setting TCI[0x271014]=0x64000: do_extra_control returns 0
  pre_enroll challenge raw=... swapped=...
  bauth_pre_enroll result=0x00000000 origin=4 status2=0x00000000 out_len=8

The challenge returned must be bound into the Gatekeeper hw_auth_token_t
(`ctx->preEnrollChallenge.challenge == hat->challenge`).

EFS stayed read-only; the SRT metadata digest was unchanged before/after.
