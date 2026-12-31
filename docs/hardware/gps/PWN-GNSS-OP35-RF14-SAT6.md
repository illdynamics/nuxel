# Operation XXXV — complete 14-u32 multi-carrier rf_init + Pike sat-init format (2026-12-20)

Branch cs/pwn-gnss-final.  All values recovered from the hash-matched DTK9
`gpsd` (SHA-256 502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd)
by executing the real functions under Unicorn; nothing was guessed.

## 1. The multi-carrier rf_init struct has FOURTEEN u32 words, not 13

The `PikeEswRpcGcmEncImp::esw_gcm_rpc_rf_set_frequency_plan_multi_carr`
serializer (0x4a0d74, 0x4a0e0c..0x4a0ed4) loads `ldr w1,[x25,#off]` at
offsets 0,4,...,52 — **14 loads** — then `ldrh [x25,#56]`, `ldrb [x25,#58]`,
then writes a zero pad.  `GlMeSrdRfInit4755::GetRfInit` (0x4baffc) stores
exactly that 59-byte struct at `[this+4]`: 14 u32 (56B) + u16 + u8 (+pad).
The previous 13-u32 model dropped the trailing word `0x00003030`.

Production `GetRfInit(3)` (the caller's w1 arg = 3; stored at +58) with the
26 MHz reference clock (RF version 3 or 4 — the branch taken by
`ProgramRfFrequencyPlanPike` 0x48d3e8..0x48d430 for `GetClockFrequencyHz() ==
26 000 000` and RF subtype 1..3):

```
u32[0..13] = 0x7ec63cdf 0xc1e95784 0x52c44fbc 0x902eec8b 0x045d7fe7 0x00000eb3
             0x27b1cbec 0x88eac856 0x77158fdc 0x002d2b00 0x00636822 0x01070108
             0x00010002 0x00003030
u16 @56    = 0x21a1
u8  @58    = 3          (the GetRfInit(3) argument)
```
Note u32[9] is `0x002D2B00` (the bytes are `00 2b 2d 00`); the earlier
constant `0x002B2D00` was a byte-order typo, fixed together in RF_INIT_U32S.

`GlMeSrdRfInit4755::GetESWRadioMode(GL_MULTI_CARR_RF_MODE_L1)` (0x4bcd48)
returns 0; `[asic_config+553]` (from the gps.xml parser) is 1; the debug
poke AR/DR register list (GlMeSrdAsicConfig::GetDebugPokeArDrRegs 0x4abe0c)
is empty in production (h = 0).  The 88-byte GCM 0/0x12 payload from the
native serializer now matches the vendor execution byte-exact:

```
df3cc67e8457e9c1bc4fc4528bec2e90e77f5d04b30e0000eccbb12756c8ea88
dc8f1577002b2d0022686300080107010200010030300000a12103
001a0000000000000064d00000000000000000000000000000
00000100
```

## 2. Pike satellite init is SAT 6/6, not 6/0

`PikeEswRpcSatEncImp::esw_sat_rpc_init_multi_carr` (0x49f9c0) is the BCM47752
satellite-init path.  The Carp single-carrier `esw_sat_rpc_init` (0x49c11c,
6/0) is not used by the Pike family.  Wire format (verified byte-exact under
Unicorn against a synthetic input, 28B output):
u8 num; u8 GlSignalId(sv_id); u8 b4; 00 00; 3 x u32 (sv +8,+12,+16);
u8 m4; u8 m5; u8 num_controls; per control: 8 flag bits MSB-first, then
bit8 + bit9 (after masking flags & 0x3ff), then a 6-bit (masked >> 10) field
which is always 0; then write_u8(0), write_u8(0); then per aid (stride 8):
u8 u32-low, u8 b4, u8 b5, u8 0; `Add(txn, method=6, sub=6, ...)`.

## 3. Live state (2026-12-20, boot 10b94685, kernel #17)

Handset rebooted once (boot 6d9d40be -> 10b94685).  The bridge came back
active and firmware reloaded (fresh, serial 2).  Deployed the corrected
`nuxel_gnss_runner.py`/`nuxel_rf_config.py`/`nuxel_gnss_rf_transaction.json`
and created the owner-authorization marker (owner authorization granted for
this mission).  `--init-send --with-rf` transmitted all 7 receiver-parameter
transactions plus the new 91-byte RF frequency-plan transaction (reliable
seq 1..10) — all reliably ACKed.  Still **gnss_rx_rpcs = 0**: no RPC-31
application payload.  The satellite-init transaction and the remaining
production parameters for it were not yet sent; acquisition, fix, provider,
Settings/QS, Maps/Weather and reboot gates remain open.
