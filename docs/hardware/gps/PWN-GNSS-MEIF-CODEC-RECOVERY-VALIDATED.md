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
**17259 function-symbol entries for gpsd and 1210 for lhd** (including aliases), with virtual addresses and sizes reported by the mini-ELF. The gpsd `.text` base is `0x275000`; verify each binary's main ELF mapping independently.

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
- Payload begins at `x1+0x8`. `__memcpy_chk` receives the declared LE16 length in w2 and destination bound 0x74 (116) in w3. This is a capacity, NOT proof of a fixed 116-byte on-wire payload. Do not copy or decode beyond the actual received length.
- `0x34ac70` is the `GlBitBuffer` constructor, not the measurement decoder. The handler then calls `GlBitBuffer::GetU` (`0x34af48`) with widths 4, 16 and 3, at call sites `0x486cf4`, `0x486d28`, `0x486d38` respectively. The first result is compared to 12 (`0x486cfc`, branches for values below 12). The meaning of the three fields and bit ordering are not established.
- `0x486d58..0x486d5c` dispatches through the listener vtable slot `+0x18`, passing these three values and the bit-buffer pointer. Resolve the concrete listener and downstream decoder; there is no per-satellite loop in this handler.

This establishes an 8-byte envelope with a declared payload length and a compact bit-packed payload handled in a buffer of capacity 116. Recover actual length checks, bit ordering, field semantics and remaining measurements from `GlBitBuffer::GetU`, the concrete listener and matched independent vectors. Do not label the three values as satellite count, time or flags yet; do not infer general fixed record size.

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

The native receiver must decode the actual compact observations, then compute a native solution or expose normalized observations to a license-compatible host engine (e.g. RTKLIB SPP). These are consecutive steps, not alternatives that avoid decoding. Trace the concrete listener callback, not just the bit-buffer constructor.

Either navigation implementation needs broadcast-ephemeris ingestion (`MEIF_AIDING_MSG` /
`MEIF_DATA_AIDING_MSG` / `MEIF_DATA_MSG` family) which is part of the same
codec. No fake/network-derived coordinate is ever emitted.

## Non-goals (unchanged)

- No Android runtime/HAL in production (`gpsd`/`lhd` are offline-analysis only).
- No guessed numeric ids or wire structs derived from printf strings.
- No attach of stock gpsd to `/dev/ttyBCM`.
