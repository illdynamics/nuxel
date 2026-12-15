# PWN GNSS — host->firmware MEIF command encoder recovered and implemented

Date: 2026-12-15 (Europe/Amsterdam)
Branch: cs/pwn-gnss-final
Artifact: vendor `gpsd` SHA-256 502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd
Release: G975FXXS9DTK9, StarFlagtail GLL 477604404_456960.

This supersedes the "host->firmware command framing (0x8183/0x8185/0x8002)" note
in PWN-GNSS-MEIF-CODEC-LISTENER-RESOLVED.md with the *exact* wire format and a
tested implementation.  Every field width, byte order, checksum byte and
additive constant below was read from machine code, not a symbol name.

## 1. Three-layer host->MCU framing (all verified)

The host builds three nested layers, outermost last:

| layer | producer | recovered address |
|---|---|---|
| command sub-frame | SendMicroNavConfig / SetHeartbeat | 0x487208 / 0x48735c |
| 0x8002 data envelope | GlMeMeifCodec::EncodeData | 0x48637c |
| 0x93a5 transport framing | GlMeMeifCodec::WrapPacketAndSend | 0x485b08 |

`SendMicroNavConfig` (0x8183) and `SetHeartbeat` (0x8185) emit TOP-LEVEL
command frames: they call `WrapPacketAndSend` directly and do NOT pass through
the 0x8002 envelope.  `EncodeData` (0x8002) is a separate general data path
for arbitrary blobs and is invoked through the codec vtable (it has no direct
`bl` caller).

### 1a. WrapPacketAndSend framing (0x485b08)

Output byte stream:

```
a5 93 | payload'(0xa5 byte-stuffed) | a5 | 68
```

- `0x93a5` is emitted with `strh` (LE16), so the on-wire bytes are `a5 93`.
  There is no `rev16`; the 16-bit constant 0x93a5 stores literally as a5 93.
- Each payload byte equal to `0xa5` is doubled (`a5` -> `a5 a5`).
- A literal `a5` terminator and a `0x68` tail byte are appended.
- The result is handed to the transport send callback at `GlPeIf` vtable slot
  offset +0x70 (112).  Nothing here is a CRC; it is start/stuff/tail framing.

### 1b. EncodeData envelope (0x48637c) — message id 0x8002

Little-endian envelope built before WrapPacketAndSend:

| offset | width | field |
|---|---|---|
| 0 | u16 | 0x8002 |
| 2 | u16 | total_len = declared_len + 8 |
| 4 | u16 | transmit sequence |
| 6 | u16 | declared_len = min(input_len, 0x800) |
| 8 | .. | payload bytes (declared_len) |
| 8+len | u16 | checksum = byte-sum of payload |

Then `WrapPacketAndSend` is called with `total_len + 2` bytes (header + payload
+ 2-byte checksum).  The length cap is 0x800.

### 1c. SendMicroNavConfig (0x8183) sub-frame — 18 bytes

| offset | width | field |
|---|---|---|
| 0 | u16 | 0x8183 |
| 2 | u16 | 0x0010 (length field = 16) |
| 4 | u16 | transmit sequence |
| 6 | u16 | zero padding |
| 8 | u32 | `j` argument |
| 12 | u16 | `t` argument |
| 14 | u16 | zero padding |
| 16 | u16 | checksum |

Checksum (byte sum, truncated to 16 bits, stored LE):

```
((seq+1)&0xff) + ((seq>>8)&0xff)
+ (j&0xff) + ((j>>8)&0xff) + ((j>>16)&0xff) + (j>>24)
+ (t&0xff) + ((t>>8)&0xff)
+ 0x114
```

### 1d. SetHeartbeat (0x8185) sub-frame — 14 bytes

| offset | width | field |
|---|---|---|
| 0 | u16 | 0x8185 |
| 2 | u16 | 0x000c (length field = 12) |
| 4 | u16 | transmit sequence |
| 6 | u16 | zero padding |
| 8 | u32 | `j` argument |
| 12 | u16 | checksum |

Checksum (byte sum):

```
((seq+1)&0xff) + ((seq>>8)&0xff)
+ (j&0xff) + ((j>>8)&0xff) + ((j>>16)&0xff) + (j>>24)
+ 0x112
```

## 2. The transmit sequence counter

The 16-bit sequence lives at codec object offset +3104 (0xc20) and is advanced
once per transmit with the exact transform:

```
seq = (seq & ~0xff) | ((seq + 1) & 0xff)
```

i.e. the low byte increments and wraps independently; the high byte is
preserved from the prior value (carry out of the low byte does not propagate
into the high byte within this open-coded increment).

## 3. Implementation and tests

- `tools/s10plus/ssp-runtime/meif_command_frame.py` — the encoder
  (`build_micro_nav_config`, `build_heartbeat`, `encode_meif_command`
  (0x8002 path), `wrap_packet_and_send`, plus `MeifCodecState`).
- `tools/s10plus/ssp-runtime/test_meif_command_frame.py` — 16 offline tests
  with fixed-byte vectors hand-derived independently of the implementation.
- Wired into `tools/s10plus/ssp-runtime/Makefile` `check`.

The encoder produces ONLY bytes.  It never opens a device or sends a frame.
An acquisition state machine must still supply the exact `j`/`t` arguments
(the MicroNav Config payload words) and the correct command ordering before
any physical acquisition is attempted.

## 4. Phase 3 answer — no general autonomous firmware PVT (verified)

`DecodePositionBlob` (0x3cf0fc) decodes a `BLOB_POSITION` (batching blob type
3) produced by the **MicroNav low-power co-processor**, NOT by the main
navigation path:

- Header word read as `GetU(16)` flags (0x3cf148), then three `GetU(32)`
  coordinate words each stored *raw* into a coordinate array via 0x30be84
  (which is simply `array[selector] = raw_u32`; there is no conversion in that
  function itself — the raw fixed-point words are converted elsewhere).
- The producer chain is `GlPeBatchMgr::ProcessBlobData` (0x3ce60c) ->
  `DecodePositionBlob` -> `GlMicroNavFixStatus`, consumed by
  `UpdateGlFixStatusFromMicroNavFixStatus` (0x3d15c8) and
  `UpdatePosInfoFromMicroNavFixStatus` (0x3d19f4).  The host then SENDS this
  back via `GlPePexHostEncoder::SendMicroNavFixStatus` (0x47dc78) and
  `SendMicroNavLto` (0x47d5c0).
- General continuous position computation is host-side: `GlPosEng` ->
  `GlPeLsq` / `GlPeKF` consume the raw MEIF measurement stream
  (`BLOB_GNSS_MEAS`, type 0).

Consequence: there is NO shortcut.  A persistent native position requires the
host-side navigation engine (Phase 5) consuming raw measurements, or the
MicroNav path is limited to batching/geofence position reports rather than
general continuous navigation.

## 5. Remaining Phase 2 work (not yet established)

- The exact `j`/`t` arguments of SendMicroNavConfig and SetHeartbeat (the
  MicroNav Config payload semantics), which require the MicroNav config struct
  layout from the state machines (GlReqSm / GlMeSrdCtrlSm / GlMeSrdAcqMgr).
- The complete minimal acquisition command ORDER (receiver parameters,
  measurement interval, acquisition start, sat aiding, etc.), which is driven
  through `GlMeSrdUpstreamMgr` / `GlMeSrdReceiverParametersProgrammer` vtable
  slots and must be traced end-to-end before any guessed command reaches build
  or hardware.
- Whether the 0x8002 envelope wraps receiver-parameter/aiding blobs (the
  EncodeData path is vtable-dispatched and its callers were not yet reduced to
  a command list).

Nothing in this module or document is a guessed command; the bytes are exact,
but the acquisition ORDER and argument values are still unverified and remain
gated.
