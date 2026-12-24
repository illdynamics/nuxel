# PWN GNSS — transaction serializer and ESW RPC method catalog recovered

Date: 2026-12-16 (Europe/Amsterdam)
Branch: cs/pwn-gnss-final
Artifact: vendor `gpsd` SHA-256 502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd
Release: G975FXXS9DTK9, StarFlagtail GLL 477604404_456960.

Every fact below is read from the matched `gpsd` AArch64 machine code (addresses
are virtual addresses in that binary), not from symbol names alone. Offline
static/emulated recovery only: nothing was sent to hardware.

## 1. Transaction object and builder

Recovered function boundaries (`.gnu_debugdata` symbol table):

| function | address | size |
|---|---|---|
| `GlMeSrdTransactionManager::SetDacData` | 0x494c3c | 0x138 |
| `GlMeSrdTransactionManager::SetAsicData` | 0x494bd4 | 8 |
| `GlMeSrdTransactionManager::SendDacReliableAck` | 0x494bdc | 0x60 |
| `GlMeSrdTransactionBuilder` ctor | 0x495318 | 0x20 |
| `GlMeSrdTransactionBuilder::StartTransaction` | 0x495338 | 0x10 |
| `GlMeSrdTransactionBuilder::AppendData` | 0x495348 | 0x20 |
| `GlMeSrdTransactionBuilder::SendTransaction` | 0x495368 | 0x24 |
| `GlMeSrdTransaction::Add` | 0x49541c | 0x94 |
| `GlMeSrdTransaction::AddMethodHeader` | 0x4954b0 | 0x46 |
| `GlMeSrdTransaction::AddMethodData` | 0x495520 | 0x154 |
| `GlMeSrdTransaction::Complete` | 0x495674 | 0x94 |
| `GlMeSrdTransaction::IsBigEndian` | 0x495708 | 0x10 |
| `GlMeSrdTransaction::\~GlMeSrdTransaction` | 0x495718 | 0x28 |
| `GlMeSrdNormalTransaction` ctor | 0x49538c | 0x28 |
| `GlMeSrdReliableTransaction` ctor | 0x4953e8 | 0x34 |
| `GlMeSrdPacketManager` ctor | 0x495740 | 0x334 |

### 1a. `GlMeSrdTransaction` object layout (ctor 0x4953e8 / 0x49538c)

| offset | width | field |
|---|---|---|
| +0 | ptr | saved_1 (reliable ctor stores x2; normal clears) |
| +8 | ptr | saved_2 (reliable ctor stores x3; normal clears) |
| +16 | u8 | mode flag (ctor arg w4; reliable stores 1 at +16/+17) |
| +17 | u8 | endian flag fed to the bit-buffer (sturh 0x0001) |
| +18 | u8 | completion guard (checked by AddMethodData/Complete) |
| +24 | ptr | builder/bit-buffer ifc (ctor arg x1) |
| +32 | u16 | write counter A |
| +34 | u16 | write counter B |
| +36 | u16 | bit accumulator |

### 1b. `GlMeSrdTransactionBuilder` object layout (ctor 0x495318)

| offset | width | field |
|---|---|---|
| +0 | ptr | vtable (`.data.rel.ro` 0x7ab7c8) |
| +8 | ptr | `GlMeSrdPacketManager*` |
| +16 | ptr | `EswRpcEncIf*` |
| +24 | ptr | `GlMeSrdAsicConfigIfc const*` |
| +32 | u8 | big-endian flag (`w4 & 1`) |

`StartTransaction`/`AppendData`/`SendTransaction` dispatch on the big-endian
flag to the packet manager (`[+8]`) tail-jump targets (0x4969c8/0x497628 etc.).

## 2. Method-record wire layout ("DAC data")

`GlMeSrdTransactionManager::SetDacData(this, buf, len)` (0x494c3c) is the entry
that receives the serialized acquisition command buffer. Layout:

```
byte 0            : flags/type (bit 0 selects the reliable transaction)
then, repeated    : record := payload_len(u8) method_id(u8) sub_id(u8) payload(payload_len)
```

The loop (0x494cd0..0x494d0c) loads, verbatim from machine code:

```
w4 = buf[off]        -> payload_len
w1 = buf[off+1]      -> method_id
w2 = buf[off+2]      -> sub_id
x3 = buf + off + 3   -> payload pointer
next_off = off + 3 + payload_len
Add(this, method_id, sub_id, payload, payload_len)
```

Records are consumed while `next_off <= total_len`. The transaction is then
completed (`Complete` 0x495674) and destroyed (0x495718).

### 2a. `Add` builds a 3-byte method header (0x49541c)

```
header[0] = payload_len & 0xff
header[1] = (((payload_len>>2) & 0xc0) + (method_id & 0xff)
             + ((payload_len>>5) & 0x20)) & 0xff
header[2] = sub_id & 0xff
```

`AddMethodData(header, 3)` then `AddMethodData(payload, payload_len)` bit-pack
the bytes into the transaction bit-buffer (vtable slots +24/+32/+56/+352).
`Complete` flushes the bit-buffer through vtable slot +32.

## 3. ESW RPC method catalog

Each `EswRpc*` encoder calls `Add(this, method_id, sub_id, payload, len)`.
`method_id` selects the ESW family, `sub_id` the method. Every pair below was
read from the immediate operands immediately preceding the Add/AddMethodHeader
call (see `tools/s10plus/ssp-runtime/extract_rpc_methods.py`).

| family | method_id | methods (sub_id = name) |
|---|---|---|
| GCM (general control) | 0x0 | 0=get_version, 1=rf_set_frequency_plan, 2=apb_masked_set_registers, 3=rf_set_nco_inc, 4=gpio_configure, 5=gpio_set, 6=gpio_get, 7=set_burst_mode, 8=set_gllrpc_priorities, 9=set_nvram, a=get_nvram, b=set_blanking, c=enable_external_LNA_control, d=standby, e=mem_dump_request, 0x11=set_glo_code_fft_table |
| STM (stream/test) | 0x1 | 0=echo, 1=iq_dump_request |
| HRM (hardware recovery) | 0x2 | 1=set, 4=get_next, 5=set_next, 6=set_masked, 7=set_next_masked |
| TIM (timing) | 0x3 | 0=time_capture_arm, 1=time_capture_disarm, 2=frequency_capture_arm, 3=frequency_capture_disarm, 4=pps_setup, 5=pps_program, 7=adjust_measurement_interval, 8=set_duty_cycling, 9=set_ext_suspend_mode |
| JD (jamming detection) | 0x4 | 1=bs_set_all, 2=tm_set_all, 3=tm_set_suspend_limits, 4=sm_set_all, 5=tp_set_all, 6=gs_set_all, 7=aid_set_all, 8=mc_gp_set_all, 9=move_sats_to_bs, a=sm_set_limits, b=move_sats_from_sniff_to_bs, c=tm_set_single_svid |
| RM (receiver manager) | 0x5 | 0=query_resources, 1=set_limits, 2=query_loading, 3=get_usage, 4=set_search_pivot |
| SAT (satellite) | 0x6 | 0=init, 1=set_aid_id, 2=set_aiding_control, 3=set_control_flag, 4=set_track_priority, 5=kill |
| GEOMGR (geofence) | 0x7 | 1=set_areas, 2=unset_areas, 3=set_geo_sv_info, 4=unset_geo_sv_info, 5=set_satposmodel, 6=unset_satposmodel, 7=set_mode, 8=dump_fixes, 9=request_state, a=send_areas_state, b=send_set_of_msmsts |

This catalog is the complete ESW RPC command surface. The standalone
acquisition sequence crosses GCM (RF/general config), TIM (timing/measurement
interval), JD (aiding), RM (receiver resource/search), and SAT (satellite
init/search/track/kill).

## 4. Relationship to the prior 0x81xx catalog

The 0x81xx ids recorded earlier (PWN-GNSS-MEIF-COMMAND-ENCODER.md §6d) are the
*MEIF envelope* ids emitted by `GlMeSrdReceiverParametersProgrammer`'s
serialization walk (0x74acd0..0x74b1c0). The (method_id, sub_id) pairs here are
the *ESW RPC* addressing serialized by `GlMeSrdTransaction::Add`. They are two
distinct layers: the RPC method is the semantic command; the MEIF envelope wraps
it for transport. The exact relationship (which 0x81xx id wraps which RPC
method, and whether the RPC layer is itself enveloped by 0x8002) is still being
traced and is not asserted here.

## 5. What remains unrecovered

- The exact `GlMeSrdTransactionBuilderIfc` bit-buffer vtable method semantics
  (vtable +24/+32/+56/+352) — the final byte-level bit-packing, so the full
  serialized byte stream is not yet reconstructed byte-for-byte from Add().
- The per-command payload struct layouts (rf_init_type, sv_param_type,
  aiding_param_type, etc.) that the stream serializers (0x49e6f0/0x49ea0c/
  0x49ed88/0x49e70c) consume.
- The exact ORder of `Add` calls across the `GlReqSm`/`GlMeSrdCtrlSm` state
  machine (the transactions are built per-DAC-data; the high-level CreateMeJob
  order is already recorded in PWN-GNSS-MEIF-COMMAND-ENCODER.md §6e).

No acquisition command has been sent to the physical receiver. The solver,
encoder, and decoder remain gated pending the recovery of the exact ordering
and payload semantics above plus an owner-approved supervised hardware trial.

## 6. Payload serializer type (ESW RPC vs LBS ASN.1)

The ESW RPC payloads are built by stream serializers at 0x49e6f0 (init),
0x49e70c (length/finalize), 0x49ea0c and 0x49ed88 (field writers). These manage
a plain cursor/buffer:

| offset | width | field |
|---|---|---|
| +0 | u32 | write position |
| +8 | ptr | buffer |
| +16 | u32 | capacity |
| +20 | u8 | endian flag |
| +24 | ptr | (context pointer) |
| +28 | u32 | (secondary length) |

This is a fixed-width little-endian struct writer, NOT ASN.1. In contrast, the
LBS/assistance path (`LbsAsnCodec::encode`, `asn1PD_CLBS_*`, `OSCTXT`) is ASN.1
PER/OER and is a different subsystem. Do not conflate the two: the standalone
acquisition commands use the ESW RPC struct writer + GlMeSrdTransaction, while
assistance (A-GNSS/LTO/cell) uses LbsAsnCodec.

## 7. ProgramCommonParameters walkthrough boundary (session XIV follow-up)

The harness now implements the GlDbgMath and GlMath floating-point wrappers
(acos/asin/atan/atan2/cos/exp/log/log10/pow/sin/tan/ceil/floor/fmod/sqrt at
0x2fa168..0x2fb9f4) with Python math, so the real vendor `ProgramCommonParameters`
(0x54b2c8) machine code can be walked past its frequency/CN0 arithmetic. It
reaches the `GlMeSrdAsicConfigIfc` accessor chain (~0x54c834+), where the
accessors return pointers to a nested config object graph.

The remaining blocker is exact: the config accessor return values are a nested
object graph backed by the receiver's NV memory and `gps.xml`, not zero. A
zero-filled synthetic object graph would serialize an all-zero config — NOT a
verified standalone acquisition transaction — so it is deliberately NOT passed
off as recovered bytes. The correct next step is either (a) model the actual
`GlMeSrdAsicConfig` object (NV + gps.xml values) so the serialized bytes are the
real vendor config, or (b) reconstitute the acquisition sequence from the
recovered RPC catalog + the `gps.xml` values (`FrqPlan=FRQ_PLAN_26MHZ_2PPM_49_
152MHZ_300PPB`, `RfType=GL_RF_4755_BRCM_EXT_LNA`, `LPmode=false`,
`EnableBeidou/Galileo=true`, `WarmStandbyTimeout1Seconds=10`) fed through the
Program* serializers, verified independently before any hardware command.

## 8. Offline boundary hardening — 2026-12-16

SetDacData input records and the Add() temporary header are different representations; neither is the verified final transaction bitstream. The arithmetic in the Python model is addition, not OR; these are equivalent only for non-overlapping fields. The constrained diagnostic header rejects method IDs outside five bits, lengths outside eleven bits, and invalid sub IDs rather than wrapping. In that constrained model length bits 8–9 reside in header byte 1 bits 6–7, and bit 10 resides in bit 5. The full inverse is an arithmetic check, not evidence that these lengths are accepted by the receiver. DAC records preserve unknown u8 IDs/flags for analysis, but the encoder rejects out-of-range fields and non-byte payloads. Five new synthetic tests, not vendor captures; not executed in this review. Do not send DAC records directly to hardware or treat stubbed configuration pointers as real settings.

Next gates: resolve concrete builder vtable and capture complete byte output; recover actual matched stock config/NV provenance and standalone start/stop sequence; recover normal measurement clock and ephemeris semantics; integrate bounded GNSS IPC through the shared sensor owner before supervised sky acquisition. Latest agent log reports 137 runtime tests passing, but ends during diagnostic parser review without a fix. It also shows a successful 50.7s RAM firmware load after prior failures recorded in the attached state, with a different installed kernel build than the prior checkpoint. Investigate actual reboot causes and reconcile deployed hashes before claiming persistence. Finish native provider, GeoClue/portal, GPS Quick Settings, independent source preferences, real Nuxel Maps and GNOME Maps, Weather, internet-free positioning, three reboot modes and regressions. No guessed hardware commands, second transport owner, boot flash, main merge or release in this review.
=======

## 9. Session XV — ESW RPC struct stream writer + two command serializers byte-exact verified

The remaining "unrecovered" item from §5 — the exact byte-level bit-packing —
is now resolved for the two highest-priority acquisition commands, verified
byte-for-byte against the real vendor machine code running under Unicorn.

### 8a. Stream writer (0x49e6f0 family)

| fn | address | semantics |
|---|---|---|
| stream_init | 0x49e6f0 | (writer, buffer, capacity u32, endian flag u8); pos=0 |
| finalize | 0x49e70c | returns u32 byte count |
| write_u8 | 0x49ea0c | 1 byte |
| write_u16 | 0x49eab8 | little: lo,hi; big: hi,lo |
| write_u32 | 0x49eba0 | little: b0,b1,b2,b3; big: b3,b2,b1,b0 |
| write_bits | 0x49f71c | (writer, value, nbits, width); MSB-first within byte; bit0 -> MSB |

Writer layout: +0 u32 pos, +8 ptr buffer, +16 u32 capacity, +20 u8 endian flag,
+24 ptr context, +28 u32 secondary len. Endianness = IsBigEndian (builder ifc
vtable +40); observed little-endian on the G975FDTK9 L1 path.

### 8b. gcm_rf_set_frequency_plan (0x498d88; method 0x00, sub 0x01)

Emitted payload = rf_init(44B) + rf_rccal(24B) + u32 h + h * rf_apb(8B):

- rf_init_type: 10 x u32 (off 0..36), u16 (40), u8 (42), pad (43).
- rf_rccal_type: 24-byte interleave `r0,0,0,0, r1,r2,0,0, r3,r4,0,0, r5,r6,0,0,
  r7,r8,0,0, r9,r10,0,0` (NOT 11 x 4-byte padding — recovered from the machine
  code, this subtle interleave was initially mis-decoded and caught by the
  byte-exact harness).
- rf_apb_type (stride 8): u8, u8, 2 pad, u32.

### 8c. esw_sat_rpc_init (0x49c11c; method 0x06, sub 0x00)

Emitted payload = u8 count + sv_param(8B) + u8 flagA + control_byte(1B) + 3 pad
+ u8 flagB + u8 flagC + u8 flagD:

- The first u8 is a single selector field, NOT an array count: the basic
  (non-multi-carr) serializer emits exactly one sv_param_type.
- sv_param_type (stride 12): u8 sv_id (GlSignalId remapped), u8 [4], 2 pad,
  u16 [8], u8 [10], u8 [11] -> 8 bytes on the wire.
- control_param_type: u16 [0] holds 8 single-bit flags; packed MSB-first so
  flag bit0 -> bit7 (MSB) of the emitted control byte.
- Expected message length = 17 bytes for one SV (0x49c40c returns 0x11).

Both serializers are byte-exact verified by `test_esw_rpc_stream.py`
(6 machine-code assertions total) using the hash-matched `gpsd` under Unicorn.
Still open: the gps.xml FrqPlan/RfType -> rf_init_type/rf_rccal_type field-value
mapping and the remaining Program*/RM/TIM/JD serializers, plus the
cross-GlReqSm ordering. No command has been sent to hardware.

---

## 10. Session XX — real object-graph walk emits real Add() calls

The prior "zero Add()" blocker was never actually exercised: the Session XIX
`run_receiver_parameters()` harness crashed on an unimported register
(`NameError: UC_ARM64_REG_X3`) and, after that, the hand-encoded ARM64 stub for
`iface->vtable[+0x48]` used the wrong `movk` opcode (0xF2A00000 = 32-bit w0
instead of 0xF2800000 = x0), truncating the returned builder pointer to 0x140.
Fixed.  Even so, the synthetic builder had empty vtable slots.

The real product uses a `GlMeSrdTransactionManager` (ctor 0x494a98) which
constructs the real GlMeSrdTransactionBuilder (+0x20), GlMeSrdPacketManager
(+0x48), EswRpcEnc (+0x3ba0) and GllRpcDec (+0x3c40) with the relocated
vtables (manager primary vtable 0x79e450, slot +0x48 = GetTransactionBuilderIfc
0x495310; builder vtable 0x79e530) and a real
`GlMeSrdReceiverParametersProgrammer` (ctor 0x5497d4).  `acquisition_driver_harness.py`
now builds both and drives the real 0x54ade8 walk.

With the Pike asic family (SetRfType 0x22/0x24, family 3) it emits 10 genuine
`GlMeSrdTransaction::Add` calls before the next real dependency:

```
method 0x4 (JD) sub 0x2 (tm_set_all)  payload 01 40 30 14 30 00 00 00
method 0x4 (JD) sub 0x4 (sm_set_all)  00 00 02 07 6e 6e 02 00      (0x6e=110 memory bins)
                                      01 00 01 06 32 32 00 00
                                      02 00 01 05 2d 2d 01 00
                                      03 00 01 04 55 55 00 00
                                      04 00 00 03 6e 6e 00 00
                                      05 00 00 02 69 69 01 00
                                      06 00 00 01 6e 6e 02 00
                                      07 00 00 00 00 00 00 00
                                      08 00 00 00 00 00 01
```

`Add` builds the 3-byte header (§2a) with `header[0]=len&0xff`; the first
record has length 8 and method 4, sub 2.

It then stops in `ProgramCommonParameters` (0x54b2c8) at 0x54b330 calling
`[GlMeReceiverParametersIfc vtable+0x78]` — the receiver-parameters/NV object
graph.  That is the next required object to construct.

Separately, `SetRfType(0x23)` (the gps.xml EXT_LNA literal) leaves the asic
family at 0 and the EswRpc encoder unbuilt, so the same walk emits zero Add().
The EXT_LNA -> Pike normalization is an open resolution point.

---

## 11. Session XXI — RF 0x23 → 0x22 vendor normalization (the Pike unlock)

The beyond2lte gps.xml literal `GL_RF_4755_BRCM_EXT_LNA` (0x23) is normalized to
`GL_RF_4755_BRCM` (0x22) by the vendor itself at the settings/asic-config codec
boundary:

| Site | Address | Evidence |
|---|---|---|
| `GlDbgCodec::Write(GL_RF_TYPE const&)` | 0x2e74f8 @ 0x2e75b0 | `cmp w8,#0x23; mov w8,#0x22; str` |
| `GlDbgCodec::Read(GL_RF_TYPE&)` | 0x2db0dc @ 0x2db148 | same rewrite |
| `GlPeAsicCfgData::Deserialize` | 0x3e47b0 @ 0x3e491c..0x3e4940 | `ldrb w9,[x20,#12]; cmp w9,#5; ccmp w8,#0x23,#0,cc; csel w8,w11(0x22),w8,eq` |

Hence the production branch is the 0x22 Pike branch (family 3, 70 sats,
3 carriers); `GlSettingsImpl::ExternalLna()` (0x3890f8) gets the LNA mask
(`MultiCarrLnaMask = L1_EXT_ON`) only on 0x22 (`ldrb [x0,#68] & 3`).
`asic_config_tables.normalize_rf_type_for_config(0x23) == 0x22`, and the
acquisition harness `chip_type="production"` drives the normalized path.

The receiver-parameters boundary remains after the 10 genuine Add() calls:
`GlMeSrdReceiverParameters` vtable 0x79dfb0, `+0x78` = `GetAllCnstlTrkParams`
(0x4837f0) → `rRxIfc` (0x475924) builds the inline `GlMeRxParam4755Imp` from
the static default blob 0x7916f0 → `GlMeRxParamStd` vtable 0x791580.

---

## 12. Session XXII — receiver-parameter object graph boundary pinned

The Session XX/XXI "receiver-parameter object graph" is now reduced to an
exact mechanical description; it is no longer an unknown dispatch.

`ProgramCommonParameters` (0x54b2c8) reaches the receiver-parameters interface
at `[this+8]` (0x54b324) and calls its vtable slot `+0x78` (0x54b338), then
reads the u16 at `+0x18` of the returned record (0x54b33c `ldr h14,[x0,#0x18]`).

`GlMeSrdReceiverParameters` vtable 0x79dfb0 slot `+0x78` = 0x4837f0, a forwarder
that calls `rRxIfc()` (0x475924) then dispatches the returned adapter's own
vtable slot `+0x78`.  `rRxIfc()` returns `[this+8]`, lazily building the inline
`GlMeRxParam4755Imp` adapter from the static default blob 0x7916f0 (a flat
packed parameter block, not the `GlMeRxParams` layout).

The `GlMeRxParamStd` adapter (vtable 0x791580) slot `+0x78` = 0x476da8 is the
actual `GetAllCnstlTrkParams`:

```
rx_type      = [this+8][0]                    ; must be < 5
dataobj      = [this+0x10]                     ; the GlMeRxParams data object
array_base   = dataobj[+0x30]                  ; per-constellation trk array
return array_base + 0x38 + (constellation * 0xc8)   ; 0xc8 = 200-byte stride
```

So the `+0x18` halfword read at 0x54b33c is one field of a 200-byte
per-constellation tracking-parameter record.  The remaining gap is therefore a
*payload value* reconstruction (populating `dataobj[+0x30]` from the static
default blob 0x7916f0 and gps.xml), not a missing object or an unknown vtable
dispatch.  No such bytes were fabricated this session; the verified surface
remains the ten genuine JD `Add` records and the byte-exact
`rf_set_frequency_plan` / `sat_init` serializers, now assembled by
`services/nuxel-gnss/src/nuxel_gnss_transaction.py`.


## Session XXIII correction and checkpoint (2026-12-18)

See `docs/hardware/gps/PWN-GNSS-TOTAL-BLOQQAHGEDDON-FINAL-ACCEPTANCE.md`
for the current acceptance ledger. The real receiver adapter address point is
0x791570; +0x78 is 0x476cdc (array-base accessor), not 0x476da8.
Fixing the overly broad math hook and executing rRxIfc lets the bounded
receiver-parameter slice complete with 271 Add records. Native search/binning
serializers match all 259 reference outputs; the ten-record native prefix now
also matches after fixing a missing byte. This does NOT verify full production
initialization, CNTIN, RF calibration, acquisition ordering or tracking needs.
The outdoor runner was preparation-only and has no acquisition loop; it now
fails explicitly even with authorization. No genuine measurements, navigation
data, absolute pseudoranges, handset fix, app acceptance or reboot qualification
were obtained. Earlier readiness and completion estimates are superseded by
these explicit gates. Next: initialized RF subtype/reference-clock and CNTIN
caller values, common serializers, full start/stop ordering and owner IPC loop.


## Session XXIV — common serializers and timing caller recovery (2026-12-18)

Reconciled local and remote HEAD at d7912fbd; preserved the pre-existing
frequency-plan test edit and owner-local mission/log files. Owner confirmed
exclusive hardware coordination. Read-only handset baseline: boot
f33e7f18-8c34-4953-a52c-cbfb8e909cff, kernel build #16, firmware loaded/serial 2,
sole ttyBCM and bbd_sensor owner PID 12827, fresh accel/gyro, orientation active,
no failed units, diagnostic authorization absent.

Implemented native Pike common (JD 4/15, 904 wire bytes from 876 ABI bytes)
and band-noise (JD 4/14, 52 bytes) serializers. Field order, widths, unsigned
bit patterns, endian selection and zero padding follow reference functions
0x4a0458 and 0x4a0a6c plus helpers 0x49add8/0x49ae44. Both match real input/output
from the bounded receiver walk. Sixteen additional differential cases execute
the actual encoders with original/zero/all-ones/seeded-random structs in both
byte orders. These synthetic cases test encoding, NOT production values.
No vendor payload buffers or tables were committed.

Timing correction: completed the actual GlSettingsImpl constructor 0x386e6c
by modelling bounded __strncpy_chk2, then executed SetFrequencyPlan 0x387300
with plan 0x2f. Settings +0x50=26000000, +0x58=2e-6,
+0x60=49152000, +0x68=300e-9, +0x70=1, +0x72=1000.
Bounded execution of GlReqSm::SetAsicParams 0x3a460c..0x3a46d0 and
0x3a482c..0x3a4870 captures real caller arguments:
- SetRefClockParams 0x4814d4: (26000000, 2000, 300).
- SetCntInClockParams 0x48157c: (49152000, 300, 1000).
The receiver interface is a capture boundary; full engine initialization is
not claimed. Earlier setter/getter tests passing 49152000 to SetClockFrequency
were NOT propagation evidence: GetClockFrequencyHz reads the reference-clock
field, which this caller supplies as 26 MHz. Preserve both clocks distinctly.
CNTIN wire encoding, overrides, and mandatory acquisition placement remain open.

Remaining blocking gates: full production configuration (including RF subtype,
calibration inputs and tracking requirements), CNTIN wire serialization,
complete start/stop ordering and owner IPC acquisition loop. The common
serializer gap is closed; the complete production-parameter gate is not.
No acquisition ACK, satellite/navdata, absolute pseudoranges, genuine fix,
provider/Maps/UI acceptance or reboot qualification exists. No BAM gate emitted.
An exact-device stock startup capture/runtime-config backup was requested as
additional evidence; offline caller recovery continued without waiting for it.


## Session XXXIII insight — PacketManager output buffer confirmed (2026-12-19)

The GlMeSrdTransactionManager ctor (0x494a98) embeds the builder at mgr+0x20
(vtable 0x79e530) and the PacketManager at mgr+0x48 (vtable 0x79e580, builder's
[+8]). The PacketManager's flushed output buffer starts at pm+0x10aa
(0x300050048+0x10aa = 0x3000510f2 in the harness) and the write-end cursor is
stored at pm+0x1690. SendTransaction (0x496c64 little-endian) uses
x20 = this+0x10aa as the buffer base and [this+0x1690] as the end cursor; it
appends the 0xe0/0x01 EOP marker then emits via the transport vtable slot +24.

The existing acquisition_driver_harness short-circuits GlMeSrdTransaction::Complete
(0x495674) with a stop hook, so the 271 Add() records are captured but the final
bit-packed flush (Complete -> SendTransaction -> PacketManager buffer) is not
executed during the walk. To capture the exact receiver-parameter inner packet
bytes, Complete must be allowed to execute with a stubbed transport send
(vtable +24 on [pm+152]) so the real bit-packer writes the 0xe0-framed body.

---

## 12. Session XXXIII-2 — bit-buffer vtable + transport-send chain recovered byte-exact

2026-12-20 (Operation XXXIII, session 2).  This section resolves §5's first
"unrecovered" bullet (the vtable +24/+32/+56/+352 semantics) and recovers the
complete transport-send object chain from disassembly.

### 12a. Builder vtable 0x79e530 (all slots, relocated values)

Read from `.rela.dyn` (R_AARCH64_RELATIVE) applied at 0x79e530:

| slot | addr | relocated target | role |
|---|---|---|---|
| +0 | 0x79e530 | 0x275050 | RTTI (typeinfo terminator) |
| +8 | 0x79e538 | 0x275050 | RTTI |
| +16 | 0x79e540 | 0x495338 | StartTransaction |
| +24 | 0x79e548 | 0x495348 | AppendData |
| +32 | 0x79e550 | 0x495368 | SendTransaction (Complete calls this) |
| +40 | 0x79e558 | 0x495384 | IsBigEndian (`ldrb [x0,#32]; ret`) |
| +48 | 0x79e560 | 0x285910 | (unused in walk) |
| +56 | 0x79e568 | 0x285948 | accessor: `ldr x0,[x0,#24]; ret` => [builder+24] |

The four dispatch slots (+16/+24/+32/+40) are THIN FORWARDERS: each does
`ldr x0,[x0,#8]` (load `[builder+8]` = GlMeSrdPacketManager*) then tail-jumps
to the packet-manager implementation (0x4969c8/0x497628 start, 0x496a98/
0x497674 append, 0x496c64/0x4977a8 send), selected by `tbz w1,#0` (the reliable
transport flag).  `builder+24` (reachable via slot +56) is the
GlMeSrdAsicConfigIfc const*.

The builder object itself is `mgr+0x20` (vtable 0x79e530), constructed by
builder-ctor 0x495318 called from the transaction-manager ctor 0x494a98.

### 12b. Complete → SendTransaction → PacketManager → transport send chain

`Complete` (0x495674) for the already-started transaction:

```
4956d8: ldr x0,[x19,#24]      ; [txn+24] = builder
4956e8: ldr x8,[x0]           ; builder vtable
4956ec: ldr x8,[x8,#32]       ; slot +32 = SendTransaction (0x495368)
4956f0: blr x8
```

`SendTransaction` (0x495368) is itself a forwarder: `ldr x0,[x0,#8]` = pm, then
bit0=0 -> 0x496c64, bit0=1 -> 0x4977a8.  The 0x496c64 path ends with:

```
496dec: ldr x0,[x19,#152]     ; [pm+152] = forwarder (== mgr+0x10)
496df0: mov x1,x20             ; buffer = pm + 0x10aa
496df4: mov w2,w22             ; length = [pm+0x1690] - (pm+0x10aa)
496df8: ldr x8,[x0]            ; forwarder vtable
496dfc: ldr x8,[x8,#24]        ; slot +24 = send
496e00: blr x8
```

The forwarder (`[pm+152]` == `mgr+0x10`, vtable at `.rela.dyn` 0x7ab7a8 ->
0x79e418) slot +24 = 0x494a6c:

```
494a6c: ldr x8,[x0,#8]          ; [forwarder+8] == [mgr+0x18] == mgr (self)
494a74: ldr x0,[x8,#15176]      ; [mgr+0x3b48] = cb_obj (the real transport cb)
494a78: ldr x8,[x0]             ; cb_obj vtable
494a7c: ldr x3,[x8,#24]         ; slot +24 = real transport send
494a80: br x3                   ; tail-call cb_obj.send(buf, len)
```

`[mgr+0x3b48] = cb_obj` is written by the manager ctor at 0x494b44
(`str x21,[x22,#15176]`, x21 = the ctor's x1 = GlMeSrdTransportCallbackIf&).
So the ENTIRE send chain is: PacketManager.flush -> forwarder(mgr+0x10) ->
mgr+0x3b48 (cb_obj) -> cb_obj.vtable[+24](buffer, length).

### 12c. AddMethodData bit-level packing (0x495520)

`Add` (0x49541c) builds the 3-byte header §2a and calls
`AddMethodData(txn, header, 3)` then `AddMethodData(txn, payload, len)`.
`AddMethodData` (0x495520) is a genuine BIT packer, not a byte copy:

- A 16-bit accumulator lives at `[txn+36]` (`strh`).
- The first header byte's length high-bits are folded in:
  `and w10,w8,#0xc0; and w8,w8,#0x20; lsr w10,w10,#6; lsl w8,w8,#5;
   bfi w8,w10,#8,#2; add w8,w8,w9; strh w8,[txn,#36]` (0x4955c0..0x4955d8).
- Dispatch through the builder ifc vtable:
  - slot +56 (0x285948) `ldr x0,[x0,#24]; ret` -> resolves [builder+24]
  - slot +352 (0x498d50 region) `add x0,x0,#0x48; ret` -> sub-object accessor
    (returns the bit-buffer writer one level deeper)
  - slot +24 (0x495348) final tail `br x4` (AppendData)
- The method id is masked to 5 bits (`and w23,w9,#0x1f` at 0x4955e8) before the
  +352 dispatch.

This confirms §2a's header model: `len` occupies bits 0..7 in byte 0 and bits
8..9 (via `>>2 &0xc0`) plus bit 10 (via `>>5 &0x20`) in byte 1's high bits;
`method_id` occupies byte 1's low 5 bits; `sub_id` is byte 2.  Wire length
range is 0..0x7ff (2047).

### 12d. SetDacData consumes `flags | [len(u8) method(u8) sub(u8) payload]`

`SetDacData` (0x494c3c) loop reads `buf[off]=len, buf[off+1]=method,
buf[off+2]=sub`, payload at `off+3`, then `Add(...)` and `next=off+3+len`.
This is exactly `records_to_dac` in `nuxel_gnss_transaction.py`.  The DAC FEED
length field is a single byte (255 max); the WIRE header (§12c) supports 11-bit
lengths (2047).  **Open**: a single `serialize_common_parameters` record is
904 bytes (JD 4/15), which exceeds the u8 DAC-feed length — the 271-record walk
must either split such records or route them outside the u8 DAC path; not yet
determined from machine code.

### 12e. Harness transport-capture gap (root cause)

`run_receiver_parameters_capture_transport` (in acquisition_driver_harness.py)
creates the real ctor graph correctly — builder vtable 0x79e530 and
`[mgr+0x3b48]=cb_obj` are both verified present — but it passes a ZEROED
`cb_obj` (its vtable at [cb_obj] is 0), and the transport-flush path also
reaches the PacketManager chunk-queue ctor (0x3e16fc / 0x3e1710) whose nested
callback is unwired, so the walk faults with `unreviewed execution at heap
0x300052fb8` after 12 Add records.  The proven minimal pattern that DOES flush
is `transaction_wire_harness.py` (synthetic builder + `_stub_send` at callback
vtable+24).  Fixing the acquisition harness requires wiring `cb_obj.vtable+24`
to a capture stub AND stubbing the chunk/event ctors (0x3e16fc, 0x39bb84) the
way transaction_wire_harness does.

Follow-up (same session): the faulting region is actually libc++
`std::vector` growth (`_ZNSt3__16vector...__push_back_slow_path`, the
0x3e16fc..0x3e18xx cluster) reached while the PacketManager grows its chunk
arena during the 271-record flush — a harness heap-layout issue, not a protocol
question.  The wire format itself is fully determined by the Add disassembly
(§12c) and is implemented + cross-verified in `records_to_wire`.  The remaining
byte-exact 271-record capture is confirmation only, not a blocker for the
wire-format correction.

---

## 13. Session XXXIII-2 — NV-RAM query transport channel resolved

`Bri_RequestNvRamWord7` (0x4878d8) selects the record set from `[this+152]` ->
`[+8]` (the ASIC/RF word at cfg+8): value 2/3/4 -> Pike 3 records (13B+9B+9B),
value 1 -> single-radio 10B record.  Each record is passed to the serializer
0x48e330 for 0xe0 byte-stuffing, then sent via:

```
48e458: ldr x0, [x19, #136]   ; [this+136] = the NV-RAM/lower-layer transport
48e45c: mov x1, x21            ; stuffed buffer
48e460: mov w2, w20            ; length
48e46c: ldr x8, [x0]           ; transport vtable
48e470: ldr x8, [x8, #40]      ; vtable slot +40
48e474: blr x8                 ; send(buffer, len)
```

So the NV-RAM subtype query uses a **distinct transport** — `[this+136]` vtable
slot +40 — NOT the MEIF 0x8002/RPC-30 channel (which is codec -> forwarder ->
cb_obj.vtable[+24], §12b).  This resolves the checkpoint's "exact firmware RPC
channel" question: the NV-RAM query is a lower-layer transport write
(`[this+136].vtable[+40]`), while gcm_get_nvram (ESW method 0x00/sub 0x0A) is
the post-app NV read.  The native `serialize_nvram_word_request` (0xe0 stuffing)
matches the 0x48e330 escape table; the remaining live step is routing the
stuffed request through the shared owner's lower-layer transport object, not the
MEIF envelope.
