# PWN GNSS — multi-carrier RF frequency plan recovered (Operation XXXII)

Date: 2026-12-19 (Europe/Amsterdam)
Branch: cs/pwn-gnss-final
Artifact (hash-matched): vendor `gpsd` SHA-256
502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd
(G975FXXS9DTK9, StarFlagtail GLL).  Hardware-denied offline recovery only;
nothing was transmitted and no device was opened.

## Summary

The prior sessions recovered the *single-carrier* RF frequency-plan serializer
(`CarpEswRpcGcmEncImp::esw_gcm_rpc_rf_set_frequency_plan`, 0x498d88, GCM
sub_id 1).  That is **not** the production path for the Pike/BCM47752 with
EnableGalileo/Beidou=true in gps.xml.  This session recovered the actual
production path:

  `PikeEswRpcGcmEncImp::esw_gcm_rpc_rf_set_frequency_plan_multi_carr`
  address 0x4a0d74 — **GCM method 0, sub_id 0x12** (18).

The encoder vtable slot is confirmed at runtime: the transaction/encoder chain
built by `GlMeSrdTransactionManager` resolves the Pike ESW GCM encoder whose
vtable+0x20 is 0x4a0d74 (multi-carr), not 0x498d88 (single-carrier).

## Wire format (0x4a0d74, byte-exact)

Signature (recovered from the prologue):
```
x0 = this ([this+8] -> GlMeSrdAsicConfigIfc, vtable+0x198 -> capacity)
x1 = GlMeSrdTransaction*
x2 = multi_carr_rf_init_type*     (13 x u32 + u16 + u8 + pad)
x3 = rf_rccal_type*               (11 bytes, 24-byte interleave)
w4 = h   (radio count)
x5 = rf_multi_carr_apb_type*      (stride 8)
w6 = radio_mode_type (u8)
w7 = flag (u8)
```

Serialization order:
```
multi_carr_rf_init_type: 13 x write_u32 (offsets 0,4,...,0x30)
                         write_u16 (0x38), write_u8 (0x3a), write_u8 0
rf_rccal_type: same 24-byte interleave as single-carrier
write_u8(h) ; write_u8(radio_mode) ; write_u8(flag) ; write_u8(0)
for i in 0..h-1: write_u8(b0); write_u8(0); write_u16(reg); write_u32(value)
Add(txn, method 0, sub 0x12, buf, len)
```

## Recovered RF calibration constants (evidence-backed, not guessed)

All constants were dumped from relocated-image execution of the
`GlMeSrdRfInit4755` object graph (`GetRfInit` 0x4baffc, `ProgramArRegs`
0x4bb148, `ProgramDrRegs` 0x4bb348) and from the rodata tables they read
(0xe2140 / 0xe2390), not from static guesses.

### rf_init_type (44 bytes) — constant for the Pike branch (RF version 3/4)

```
df3cc67e 8457e9c1 bc4fc452 8bec2e90 0e77f5d0 4b30e000 0eccbb127
56c8ea88 dc8f1577 002b2d00 22686300
```

(10 x u32 + u16 + u8 + pad.  u32s: 0x7ec63cdf 0xc1e95784 0x52c44fbc
0x902eec8b 0x45d7fe7 0xeb3 0x27b1cbec 0x88eac856 0x77158fdc 0x2d2b00;
u16 0x6822, u8 0x63.)

### rf_rccal_type (11 bytes) — derived from 26 MHz ref clock

```
1a 00 00 64 d0 00 00 00 00 00 00
```

- rccal[0] = 26 (= round(26_000_000 / 1_000_000), computed at 0x48d6f8)
- rccal[1..8] = 0xD0640000 little-endian (constant, `mov w8,#-0x2f9c0000;
  stur x8,[sp,#0x41]` at 0x48d98c/0x48d990)
- rccal[9..10] = 0

### rf_apb analog-radio registers (GetAnalogRadioRegisters, RF v4 / LNA on)

`GetAnalogRadioRegisters` (0x4bbf8c) calls `ProgramArRegs` (0x4bb148) and
returns `obj+0x40`.  For RF version 4 with external-LNA flag set (the 4755 EX
LNA gps.xml config) it emits one analog register:

| b0    | reg   | value |
|-------|-------|-------|
| 0xe0  | 0xef  | 0x80  |

### rf_apb digital-radio registers (GetDigitalRadioRegisters, RF v2)

`GetDigitalRadioRegisters` (0x4bbfbc) calls `ProgramDrRegs` (0x4bb348), which
appends the 18-entry digital + analog register program (RF version 2 family 3
Pike).  The 18 entries (b0=0xc0) are the complete DAGC/band register
program; the exact RF version selected at runtime is firmware/NV-gated
(`GlMeSrdAsicConfig` field +0x14, RF-subtype sentinel 0xff until NV-RAM
materialization during `GlMeSrdAsicinit::InitializeAsic`).

## What is still firmware/NV-gated

The `GlMeSrdAsicConfig` field at [+0x14] (RF init subtype, ctor default 0xff)
selects the RF version (and hence the exact rf_apb register set) and is only
written by the firmware NV-RAM bring-up path (`Bri_RequestNvRamWord7` 0x4878d8
during `InitializeAsic`), not by any software SetRfType/SetHwAsicVersion/
SetConfigParameters path in the binary.  Deterministic selection of the exact
rf_apb set on the physical handset therefore requires the genuine NV-RAM
response captured through the shared MCU owner.

## Native implementation

- `esw_rpc_stream.py`: added `MultiCarrRfInitType`, `RfMultiCarrApbType`,
  `serialize_rf_set_frequency_plan_multi_carr`,
  `expected_rf_set_frequency_plan_multi_carr_size`,
  `GCM_SUB_RF_SET_FREQUENCY_PLAN_MULTI_CARR = 0x12`.
- `test_esw_rpc_stream.py`: added `MultiCarrRfFrequencyPlanTests` (6 new
  deterministic tests pinning sub_id 0x12, the 56-byte multi-carr rf_init, the
  11-byte recovered rf_rccal, the recovered analog APB vector, and the full
  116-byte payload structure).  18/18 in that module pass; full ssp-runtime
  `make check` passes (185 tests, 1 skip).
