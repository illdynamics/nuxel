# PWN GNSS — MEIF receive-direction catalog and the normal measurement message

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-gnss-final
Artifact: vendor `gpsd` SHA-256 502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd
Release: G975FXXS9DTK9 (StarFlagtail GLL 477604404_456960).

All facts below are read from the matched `gpsd` machine code (addresses are
virtual addresses in that binary). Nothing here is from symbol names alone or
guessed. This is offline static recovery: no device was sent anything.

## 1. Receive-direction MEIF message-id dispatch

`GlPe_MeIfImpl::ProcessData` (0x47aaf8) is the MEIF message dispatcher. It
takes `(this, payload, length)`; the message id is the u16 at `payload[0]`.
The dispatch is a two-level jump table:

- ids `0x00..0x16` at table `0x154bbc`, branch base `0x47ae28`;
- ids `0x8000..0x8004` are separate branches (`0x8001` is the compact
  batching envelope already decoded by `meif_codec.py`).

The id name strings come from `GlPe_MeIfImpl::MeIfMsgId2Str` (0x47b180), whose
small-id name table is `0x154bd8` (base `0x47b1ec`). Recovered names/handlers:

| id | name | handler |
|---|---|---|
| 0x00 | MEIF_ACK_MSG | 0x47eca4 `meif_ack_msg` |
| 0x01 | MEIF_NACK_MSG | 0x47ed7c `meif_nack_msg` |
| 0x02 | MEIF_ERROR_MSG | 0x47fd10 `meif_error_msg` |
| 0x03 | MEIF_CONTROL_MSG | (generic branch) |
| 0x04 | MEIF_STATE_REPORT_MSG | 0x47e420 `meif_state_report_msg` |
| 0x05 | MEIF_EVENT_REPORT_MSG | 0x47fc10 `meif_event_report_msg` |
| 0x08 | MEIF_CONFIG_VALUES_MSG | 0x47ec44 `meif_config_values_msg` |
| **0x0b** | **MEIF_MEASUREMENT_MSG** | **0x47ee28 `meif_measurement_message`** |
| 0x0c | MEIF_DATA_MSG | 0x47f6d0 `meif_data_message` |
| 0x0d | MEIF_DEBUG_MSG | 0x47ffe4 `meif_debug_msg` |
| 0x14 | MEIF_ASIC_CFG_MSG | 0x47e934 `meif_asic_cfg_msg` |
| 0x15 | MEIF_ASIC_MSG | 0x47f604 `meif_asic_message` |
| 0x16 | MEIF_PLATF_STATS_MSG | 0x47ead4 `meif_platf_stats_msg` |

The full table (including ids whose branch targets the generic/unsupported
handler) is encoded in `tools/s10plus/ssp-runtime/meif_message_catalog.py`
(`RX_MESSAGE_HANDLERS`).

## 2. `meif_measurement_message` (0x47ee28) — structure

This is the **normal continuous measurement** path (not the compact batching
blob). Recovered layout of the payload (`x1` = payload pointer):

Header (before the blocks):

| offset | width | meaning |
|---|---|---|
| +0 | u16 | message id (0x000b) |
| +2 | u16 | message length (bytes; used by the outer transport) |
| +4 | u8  | transmit sequence (checked against `this+0x28`; counted/report) |
| +6 | u16 | ? |
| +8 | u32 | **receiver time** (stored to `this+0x678` = last measurement time, and `this+0x660`) |
| +0x10 | u16 | **number of measurement blocks** |
| +0x14 | .. | blocks |

Block framing: each block starts at `x27` and is advanced by the u16 at
`[x27+2]` (block total size). `[x27]` is the block type:

| block type | handler region | fields (verified offsets) |
|---|---|---|
| 0x2001 | 0x47f4dc | time/navigation check + listener callback (`this+0x640` vtable +0x88). `[+8]u16*0.125` is compared against `d2+3e-8` where `d2` is the current GPS time (`this+0x650`->+0x68); `[+4]s32` scaled `-2^-34`?/c passed to the listener. |
| 0x2002 | 0x47f484 | per-constellation time block: `[+0xe]u16`->`+0x67c`, `[+0xc]u16`->`+0x67e`, `[+0x10]u16`->`+0x680`, `[+0xa]u16`->`+0x682`, `[+0x8]u16`->`+0x686`, `[+4]u32 * 2^-16` -> `+0x688` (float). |
| 0x2003 | 0x47ef94 | **per-satellite measurement block**: `[+6]u16` = number of SV entries; first record starts at `x27+8`; `x28=x27+0x18` is an interior pointer (SV id at `x28-0x10`), stride 0x28 (40 bytes); max 0x30 (48) slots. |

Per-SV entry (base `x28`, stride 0x28; loads verified from disassembly):

| offset from `x28` | load | decoded use (machine code) |
|---|---|---|
| -0x10 | `ldurh` u16 | SV id; top 3 bits (`>>13`) = constellation selector (jump table 0x154ca7); low 13 bits mapped to SV number (1..0xa7). |
| -0xc | `ldur` u32 | **status/validity flags**: bit0→flag 2, bit1→4, bit2→8, bit4→0x10, bit5→0x20, bit6→0x40, bit8→0x400, bit0xe→0x8000, bit0xf→0x10000, bit0x10→0x40000, bit7→0x80; bits10-11 → `+0x20`/`+0x24` (accuracy class). |
| -6 | `ldursh` s16 | `* 0.0625` (2^-4) → float at `+0x74`. |
| -4 and +0 | `ldp s0,s1` followed by unsigned UCVTF (two u32) | 64-bit fixed point → `(low + high*2^-32) / 1000` (seconds) → double at `+0x30` (received satellite time / code phase). |
| +4 | `ldrh` u16 | `0xffff` sentinel → 100.0; else `((low 11 bits) * 2^(high>>11 - 0x1e)) / 1000.0` → float at `+0x50`. |
| +6 | `ldrh` u16 | bool/count → flag 0x100 and `+0x28`/`+0x2c`. |
| +8 | `ldr s0` followed by SSHLL/SCVTF (s32) | `* 2^-13` → double at `+0x58`. |
| +0xc | `ldr s0` followed by SSHLL/SCVTF (s32) | `* 2^-16 / 299792448.0` → float at `+0x64`. |
| +0x10 | `ldr h0` (u16) | `* 2^-16` → float at `+0x60`. |
| +0x12 | `ldrh` u16 | `((low 11 bits) * 2^(high>>11 - 0x10)) / 299792448.0` → float at `+0x68`. |
| +0x16 | `ldrh` u16 | stored at `+0x6c` (flags). |

Scaling constants read from `.rodata` (exact doubles): 299792458.0 (0xe3fe8),
3e-8 (0xe2ce8), 1e9 (0xe2a98), 1000.0 (0xe3210), 2^-32 (0x3df0..), 2^-31
(0x3f20..), 2^-16 (0x3ef0..), 0.0625 (0x3fb0..), 299792448.0 (0xe4068).

Interpretation note: `+0x30` is the *received satellite time* (a 64-bit
fixed-point quantity in seconds) — NOT an absolute pseudorange by itself. The
absolute pseudorange must be reconstructed with the receiver clock/week
(`+8` u32) and the integer ambiguity, exactly as the adapter in
`gnss_observation_adapter.py` requires. The 17-bit compact residual from
`meif_codec.py` remains NOT a range. Semantics of several fields (`+4`, `+8`,
`+0x64`) are inferred from the scaling and downstream use; they are not yet
confirmed against a live vendor capture.

## 3. What is still needed

- A real `MEIF_MEASUREMENT_MSG` capture through the single shared MCU owner to
  confirm the field semantics and unit reconstruction against the compact
  blob and the vendor's GlPe position engine.
- The ephemeris/navigation-message source (the 0x2001 block listener and the
  `GlPeEphemerisMgr` path) is not reduced to a wire layout yet.
- Acquisition command payload semantics (receiver parameters + ordering)
  remain unrecovered; the serializer boundaries are verified by the Unicorn
  harness (`reference_harness.py`), but the higher-level state machine
  (`GlMeSrdCtrlSm`/`GlMeSrdAcqMgrSm` + transactional send) has not been
  emulated end to end.

## 4. Review correction and diagnostic parser

The wire record begins eight bytes into 0x2003; the vendor uses an interior pointer at +0x18. At 0x47f2a8–0x47f2d0 both time words are converted unsigned, at 0x47f3b0–0x47f3d0 the signed integer is scaled by 2^-13 (0x3f20000000000000), and at 0x47f3f8–0x47f418 the second signed integer is scaled by 2^-16/c. At 0x47f4ac–0x47f4c8 the 0x2002 word is converted unsigned and scaled by 2^-16, not 2^-32. At 0x47f580 the header +6 word is checked for 1 before the listener callback; its full semantics are still unknown. These are arithmetic and control-flow facts, not proof of units or GPS time provenance.

`meif_measurement_layout.py` now extracts the raw structure from an isolated MEIF payload, with block/count/record bounds and no guessed padding. It deliberately does not resolve a pseudorange, map constellation selectors to PRNs, interpret validity, or produce a solver observation. The header length convention remains to be verified against actual captures; the parser preserves it and requires the externally delimited bytes to be fully consumed by the blocks. Synthetic fixtures are not handset captures. Do not deploy this as a GNSS provider.

## 5. Session XX status (2026-12-18)

No new measurement-codec work this session: the measurement/absolute-pseudorange
blocker is unchanged and still requires real receiver observations.  The
session's acquisition-transaction deliverable is blocked upstream (see
`PWN-GNSS-SESSION-XX-OUTDOOR-READINESS.md`): the real object-graph walk emits
10 Add() calls with a Pike config then needs the GlMeReceiverParametersIfc
graph, and the gps.xml EXT_LNA RF type (0x23) is not handled by SetRfType.
No fabricated observations, no invented time fields, no network coordinates.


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


## Session XXIV (2026-12-18)

Native 904-byte common and 52-byte band-noise serializers now match the
reference walk and differential encoder tests. Real settings construction and
bounded SetAsicParams execution distinguish 26 MHz reference clock from
49.152 MHz CNTIN; the former 49.152 MHz SetClockFrequency round trip was not
production propagation evidence. Full production RF/CNTIN wire/transaction
and live acquisition remain blocked. No new measurement, navigation, provider,
Maps, UI or reboot acceptance. See the Session XXIV section in
`docs/hardware/gps/PWN-GNSS-TOTAL-BLOQQAHGEDDON-FINAL-ACCEPTANCE.md`.
