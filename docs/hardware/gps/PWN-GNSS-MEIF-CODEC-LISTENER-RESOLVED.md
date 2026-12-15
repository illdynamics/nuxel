# PWN GNSS — MEIF compact-measurement listener resolved (VALIDATED, disassembly-derived)

Date: 2026-12-15 (Europe/Amsterdam)
Branch: `cs/pwn-gnss-final`
Artifact: vendor `gpsd` SHA-256 `502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd`
Release: G975FXXS9DTK9, StarFlagtail GLL `477604404_456960`.

This supersedes the "resolve the concrete downstream listener" open item in
`PWN-GNSS-MEIF-CODEC-RECOVERY-VALIDATED.md`. Every address, field width,
bit order, scaling constant and enum below was read directly from the
matched binary's machine code; nothing is inferred from printf strings.

## 1. The listener is resolved: not a listener at all, it is GlPe

`meif_proprietary_compactmeas` (0x486ca4) loads `x19+0xc28`.  The codec
constructor `GlMeMeifCodec::GlMeMeifCodec` (0x486108) stores its *third*
argument (`GlPe<If>&`) at `[this + 0xc28]`, not a listener.  So the
indirect call through slot `+0x18` is a **`GlPeIf` virtual call**, and its
arguments are:

| arg | value | content |
|---|---|---|
| x0 | `GlPeIf*` | the host position engine object |
| w1 | GetU(4) | `MEIF_MEASUREMENT_BATCHING_REASON` |
| w2 | GetU(16) | unsigned count |
| w3 | GetU(3) | `MEIF_BATCH_BLOB_TYPE` |
| x4 | `GlBitBuffer*` | remaining bit-packed payload |

## 2. Concrete object and vtable slot

- `GlMeIf::Instance` (0x48074c) allocates `0x540f0` bytes and constructs a
  `GlDineCtrl` (0x48088c).
- `GlDineCtrl` stores the `GlPeIf*` it receives at `+0x8`, then passes it as
  the first argument to `GlMeSrdCtrlSm` (0x4ff8a8), which passes it as the
  third argument (`GlPe<If>&`) to `GlMeMeifCodec`.
- The concrete `GlPeIf` implementation is **`GlPosEng`** (vtable symbol at
  VA `0x78e218`, resolved through GOT `0x7ab1d0`).
- The called slot is `GlPosEng` vtable `+0x28` = `GlPosEng::SetBlobData`
  (0x3e3734), which forwards to `GlPeBatchMgr::ProcessBlobData` (0x3ce60c).

`GlPosEng::SetBlobData` (0x3e3734) is a 16-byte thunk (`this += 0x42e68`,
tail-call to 0x3ce604). `GlPeBatchMgr::SetBlobData` (0x3ce604) stores the
`BATCH_BLOB_TYPE` (w2) and tail-calls the real `ProcessBlobData` (0x3ce60c).

## 3. Bit ordering is LSB-first

`GlBitBuffer::GetU` (0x34af48) reads a little-endian u32 word at
`data[bit_ofs >> 5]`, right-shifts it by `bit_ofs & 31`, and accumulates the
requested width of least-significant bits first. The wire is therefore
**bit-packed LSB-first across concatenated little-endian u32 words**.
`GetS` (0x34af00) is `GetU` followed by two's-complement sign extension.

## 4. Envelope (0x8001) shape

- 8-byte header; declared payload length is LE16 at envelope offset 6.
- Payload begins at offset 8; destination capacity is 0x74 (116) bytes, which
  is a capacity bound, NOT a fixed on-wire length.
- Prefix within the payload: `GetU(4)` reason, `GetU(16)` count, `GetU(3)`
  blob type.

## 5. Enumerations (recovered from relocated string tables)

`MEIF_BATCH_BLOB_TYPE` (3 bits, table @ 0x78e0e8):

| idx | name |
|---|---|
| 0 | BLOB_GNSS_MEAS |
| 1 | BLOB_WIFI_MEAS |
| 2 | BLOB_NO_MOTION_MEAS |
| 3 | BLOB_POSITION |
| 4 | BLOB_EMPTY_MEAS |
| 5 | BLOB_SENSOR_MEAS |
| 6 | BLOB_HOST_MCU_TIME_DELTA |

`MEIF_MEASUREMENT_BATCHING_REASON` (4 bits, table @ 0x78e120):

| idx | name |
|---|---|
| 0 | BATCH_REASON_HOST_REQUESTED |
| 1 | BATCH_REASON_NUM_REQUESTED |
| 2 | BATCH_REASON_BUFFER_FULL |
| 3 | BATCH_REASON_GEOFENCE_EVENT |
| 4 | BATCH_REASON_SENSOR_DATA_PREBATCHING |
| 5 | BATCH_REASON_REPORT_ON_LOCATION_FIX |
| 6 | BATCH_REASON_REPORT_ON_DISTANCE |
| 7 | BATCH_REASON_REPORT_INDOOR_DETECTED |
| 8 | BATCH_REASON_REPORT_LOST_FIX |
| 9 | BATCH_REASON_REPORT_FIRST_FIX |
| 10 | BATCH_REASON_GEOFENCE_INDOOR_DETECTED |
| 11 | BATCH_REASON_BUFFER_FULL_CHIP_FLUSH |
| 12 | BATCH_REASON_INVALID |

`ProcessBlobData` byte jump-table @ 0x131ea8 maps blob type -> handler:

| blob type | handler | decoder |
|---|---|---|
| 0 | 0x3ce718 | DecodeGnssBlob (0x3ce990) |
| 1 | 0x3ce804 | error (WiFi unsupported) |
| 2 | 0x3ce7bc | DecodeNoMotionBlob (0x3cef14) |
| 3 | 0x3ce7ec | DecodePositionBlob (0x3cf0fc) |
| 4 | 0x3ce738 | empty |
| 5 | 0x3ce82c | DecodeSensorBlob (0x3cede4) |
| 6 | 0x3ce844 | host/MCU time delta |

## 6. DecodeGnssBlob wire format (0x3ce990) — the GNSS measurement blob

Scaling constants verified from `.rodata`:

| symbol | value | meaning |
|---|---|---|
| d2 @ 0xe3210 | 1000.0 | ms -> s |
| d12 @ 0xe2a98 | 1e9 | ns -> s (Hz) |
| s14 @ 0xe4584 | 1e10 | pseudorange LSB = 0.1 ns |
| s3 @ 0xe471c | 299792448.0 | speed of light m/s |
| s13 @ 0xe46dc | 0.001 | ms |
| s15 @ 0xe4408 | 1e-9 | last-field LSB scale |

Header (read once):

| order | op | width | field |
|---|---|---|---|
| 1 | GetU | 4 | number of satellites |
| 2 | GetU | 32 | reference/batch time (ms-scale, raw) |
| 3 | GetU | 30 | epoch field A (raw; /1000 -> seconds) |
| 4 | GetU | 27 | epoch field B (raw; /1000 -> seconds) |

Per-satellite loop (index loop):

| order | op | width | field | transform |
|---|---|---|---|---|
| 1 | GetU | 6 | raw SV code | bit5 set -> `(v&0x1f)+0x33`, else `v+1` |
| 2 | GetU | 6 | measurement flags | raw 6-bit + flag-word masking |
| 3 | GetU | 5 | CN0 / signal strength | `v * 2.0` (float) |
| 4 | GetS | 24 | code-phase / doppler | `v * 3.0 / 1e9` (GPS SV 1..32 only) |
| 4' | GetS | 24 | alternate phase/doppler | `v * 3.0 / 1e9` (SV 52..65 only) |
| 5 | GetU | 5 | uncertainty / quality | raw |
| 6 | GetS | 17 | pseudorange | `v / 1e10` |
| 7 | GetU | 4 | final field | `(v+1) * 1e-9` |

Notes on the conditional reads: the two `GetS(24)` reads are guarded by two
mutually-exclusive `b.hi` checks (0x3cebb4 for `sv-1 <= 0x1f`, i.e. SV 1..32,
and 0x3cec08 for `sv-0x34 <= 0xd`, i.e. SV 52..65).  A satellite in neither
range reads no 24-bit field.  This is the constellation-dependent
measurement path, not two sequential fields.

## 7. DecodePositionBlob header (0x3cf0fc) — position output

- `GetU(16)` flags
- `GetU(32)` latitude -> converter (0x30be84)
- `GetU(32)` longitude -> converter
- `GetU(32)` altitude -> converter
- then a dense run of 1-2 bit validity/type flags

This confirms host-side PVT assembly from the measurement stream.

## 8. Implementation

Recovered contract is implemented, bounds-checked, LSB-first, with
constellation-conditional reads and the exact scaling constants in:

- `tools/s10plus/ssp-runtime/meif_codec.py`
- `tools/s10plus/ssp-runtime/test_meif_codec.py` (18 offline regression tests)

Still not established (requires genuine vectors, not synthetic fixtures):
exact numeric semantics of the 32/30/27-bit header time fields and the exact
flag-word bit meanings; both are marked raw/explicit in the decoder and must
be validated against captured packets before any physical position is claimed.

## 9. Host -> firmware command framing (validated)

The codec also owns the host->firmware send path. Recovered from
`GlMeMeifCodec::EncodeData` (0x48637c), `WrapPacketAndSend` (0x485b08),
`SendMicroNavConfig` (0x487208) and `SetHeartbeat` (0x48735c):

- `WrapPacketAndSend` is a byte-stuffed framing encoder:
  - 2-byte frame-start marker `0x93a5`
  - payload bytes copied verbatim with `0xa5` byte-stuffing (a byte equal
    to the `0xa5` marker receives an additional marker byte; exact escape
    direction still being traced, recorded as byte-stuffing on `0xa5`)
  - final payload delivered through the transport send callback
    (`GlPe`/transport vtable slot `+0x70`).
- `EncodeData` builds the inner proprietary message:
  - message-id `0x8002` (LE16 at payload+0)
  - length (LE16 at payload+2, value-capped at 0x800)
  - then a sub-frame copied over memcpy.
- Command builders share a common 18/14-byte envelope:
  - `0x8183` = SetMicroNavConfig (`SendMicroNavConfig`)
  - `0x8185` = SetHeartbeat (`SetHeartbeat`)
  - sequence field stored at codec `+0xc20`, incremented per transmit
  - a byte-sum checksum field with a fixed `+0x114` additive constant.

These are host->firmware control frames, distinct from the firmware->host
0x8001 measurement envelope. The full acquisition start/stop *sequence*
(state-machine driven through GlReqSm / GlMeSrdCtrlSm / GlMeSrdAcqMgr) is
not yet reduced to a single command list and remains open.

## 10. Review against session 8 disassembly — corrected decoder boundaries

The four header reads at 0x3ce9e8/0x3ce9f8/0x3cea08/0x3cea18 are unconditional; only then does the zero-SV branch at 0x3cea5c skip the per-SV loop. A zero-SV epoch still requires all time fields. The five-bit value at 0x3cec78 is not the final scaled uncertainty: q<16 => 3*q/c; 16<=q<=30 => 20*(q-13)/c; q=31 => 0.001, from the branches at 0x3cec84..0x3cecb0. Numeric mapping is source-derived; physical meaning and validity still need independent vectors. Keep raw values. The conditional 24-bit values may be added to epoch bases depending on downstream flag state (0x3cebe0..0x3cebec, 0x3cec2c..0x3cec6c); current decoder exposes residuals, not reconstructed time-of-transmission. The 17-bit signed field divided by 1e10 is not a full absolute pseudorange. Never feed these directly to RTKLIB or publish a fix. The strict single-envelope diagnostic parser now rejects trailing bytes and impossible explicit bit limits, and invalid batching reason cannot be treated as GNSS observations. Outer framing/message type must be verified by the caller; opaque header is not a type check.

Prioritize the normal acquisition measurement path as well as batching: inspect DecodePositionBlob (type 3), its caller and producer, coordinate transforms, validity, timestamp, provenance and whether ordinary autonomous navigation can request such a receiver-produced PVT. Its presence does NOT establish general on-chip PVT, but also cannot be dismissed as proof that all navigation must be host-side. If genuine general PVT is unavailable, recover normal full measurements, ephemeris and receiver-time and implement a licensed native navigation adapter; no guessed units. Test a genuine captured frame or independent reference decoder before declaring the codec complete. No new hardware trial or flash performed in this review.
