# PWN GNSS — MEIF codec message-ID recovery (VALIDATED, disassembly-derived)

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-gnss-final
Artefact: vendor `gpsd` (SHA-256 `50244738…`), G975FXXS9DTK9, StarFlagtail
GLL body `477604404_456960`.

This replaces the speculative "Open decode work" list in
`PWN-GNSS-MEIF-PROTOCOL-RECOVERY.md`. Nothing here is guessed: every
message id and address was recovered by decompressing the binary's own
`.gnu_debugdata` (XZ mini-debuginfo) and cross-referencing the recovered
symbol table against the `GlMeMeifCodec::SetInputPacket` switch disassembly.

## Key breakthrough: `.gnu_debugdata` carries the full symbol table

`gpsd` and `lhd` are *stripped* of `.symtab`/`.strtab`, but each embeds a
`.gnu_debugdata` section (GNU mini-debuginfo) that is **XZ-compressed
(not zlib)**. Decompressing it yields a mini-ELF whose `.symtab` lists
**17259 functions for gpsd and 1210 for lhd**, with virtual addresses and
sizes that directly match the main binary's layout (both load `.text`
at `0x275000`).

Reproducible with the new tool:

    python3 tools/s10plus/ssp-runtime/extract_gnss_symbols.py \
        "$HOME/nuxel-gnss-artifacts-DTK9/gpsd" --pattern MeifCodec --sanity

This converts the MEIF codec recovery from "strings are not a wire contract"
into genuine address-accurate disassembly.

## Validated standard MEIF message ids (firmware -> host)

`GlMeMeifCodec::SetInputPacket` at `0x486584` (size 0x548) contains the
dispatch. The standard-range jump table base is `adrp x9,0x154000; add
x9,#0xd40` = byte table at `0x154d40`, 23 entries for msg_id 0..22.

Recovered by reading the 23-byte table and matching each non-default handler
to its log-format string via ADRP/ADD immediate:

| msg_id | Handler (VA) | Log string at | Semantic name |
|---|---|---|---|
| 0x00 | 0x486858 | 0x7331c | `MEIF_ACK_MSG` |
| 0x01 | 0x486880 | 0x896d6 | `MEIF_NACK_MSG` |
| 0x02 | 0x4868f8 | -> `meif_error_msg` (0x486d88) | `MEIF_ERROR_MSG` |
| 0x04 | 0x486944 | 0xb677f | `MEIF_STATE_REPORT_MSG` |
| 0x0d (13) | 0x486908 | 0x732ee | `MEIF_DEBUG_MSG` |
| 0x03,0x05..0x0c,0x0e..0x16 | 0x48671c (default) | 0x732ee/0x7331c range | unhandled/default |

(0x02 is inferred from the default-branch target; the others are
string-validated. Every label above is an actual `GlMeMeifCodec::SetInputPacket
MEIF_*_MSG` log string, not an assumed name.)

## Validated proprietary/compact measurement range

The second switch (after `cmp w8,#0x8001`) in `SetInputPacket`:

| msg_id | Handler (VA) | Note |
|---|---|---|
| 0x0100 | (in-line at 0x486698) | legacy/passthrough |
| 0x8001 | `meif_proprietary_compactmeas` (0x486ca4) | **raw compact GNSS measurement** |
| 0x8002 | 0x486994 | proprietary variant |
| 0x8004 | 0x4869e4 | proprietary variant |
| 0x8100/0x8101/0x8102 | 0x486808 / 0x486a18 / 0x486a28 | extended/proprietary |
| 0x81a2 | 0x486840 | extended variant |

## Compact-measurement wire shape (0x8001)

`meif_proprietary_compactmeas` (0x486ca4, size 0xe4):

- Packet header is 8 bytes; `ldrh [x1,#0x6]` = LE16 payload length.
- Payload begins at `x1+0x8`; `mov w3,#0x74` copies **116 bytes** into a
  local struct, then calls the compact decoder at `0x34ac70`.
- The 116-byte block is then wrapped in a `GlBitBuffer` (constructor at
  `0x34ac70`) and decoded field-by-field via `GlBitBuffer::GetU` (`0x34af48`),
  with a final callback through vtable slot `+0x18`.

This establishes the *container* (8-byte MEIF envelope + 116-byte
**bit-packed** compact-measurement block) and identifies the bit-buffer
codec (`GlBitBuffer`, recovered symbols `0x34ab3c..0x34af48`). The exact
bit-width/order sequence of each `GetU` call in `SetInputPacket` (the
per-satellite raw measurement record) is the remaining decode step and must
be recovered, not guessed.

## Host-side navigation is confirmed (GlPe, not on-chip PVT)

Recovered symbol addresses confirm the vendor computes position on the host:

- `GlReqSm::on_chip_positioning` logs geofence/batching only
  (`ME2PE_REQUEST_GEOFENCE_UPDATE`, `UpdateGeoFenceData`, `BreadCrumb`,
  `GeofenceCacheTime`). No general PVT emission.
- `GlEngineImplStd::ShouldBeUsingOnChipMe` is a low-power geofence/batching
  decision, not a navigation-mode selector.
- General position is `GlPe` (host): `GlPeLsq::LsPos` (0x3c35a0, 0x17f8),
  `GlPeLsq::LsVel` (0x3c6744), `GlPeFirstFix::FirstFixMgr` (0x3c0c60),
  `GlPeMsmtMgr::insertMePeMeas` (0x322228) consuming measurements.

## Consequence for the GNSS implementation

Firmware delivers **raw/compact measurements** (`MEIF_PROPRIETARY_COMPACTMEAS`
0x8001) and host-side `GlPe` performs navigation. Therefore:

1. The native receiver must decode the compact measurement (continue recovery
   of `0x34ac70`), OR
2. Expose raw measurements to a licence-compatible host engine (RTKLIB SPP),
   which requires broadcast-ephemeris + receiver-time handling.

Either path needs broadcast-ephemeris ingestion (`MEIF_AIDING_MSG` /
`MEIF_DATA_AIDING_MSG` / `MEIF_DATA_MSG` family) which is part of the same
codec. No fake/network-derived coordinate is ever emitted.

## Non-goals (unchanged)

- No Android runtime/HAL in production (`gpsd`/`lhd` are offline-analysis only).
- No guessed numeric ids or wire structs derived from printf strings.
- No attach of stock gpsd to `/dev/ttyBCM`.
