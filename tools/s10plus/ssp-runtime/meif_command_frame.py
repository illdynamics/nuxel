#!/usr/bin/env python3
"""Verified host->firmware MEIF command encoder (Broadcom BCM4775x GLL).

This module implements the host->MCU MEIF command framing recovered by direct
disassembly of the matched vendor ``gpsd`` (SHA-256 50244738…) for the
G975FXXS9DTK9 StarFlagtail GLL release.  It is the inverse of the receive-side
``meif_codec.py`` decoder and covers the *control* direction (AP -> firmware):

  SendMicroNavConfig  0x8183   (GlMeMeifCodec::SendMicroNavConfig 0x487208)
  SetHeartbeat        0x8185   (GlMeMeifCodec::SetHeartbeat       0x48735c)
  EncodeData          0x8002   (GlMeMeifCodec::EncodeData         0x48637c)
  WrapPacketAndSend    framing (GlMeMeifCodec::WrapPacketAndSend  0x485b08)

Every field width, byte order, checksum byte and additive constant below was
read from the machine code, not inferred from symbol names.  Nothing is
guessed.  This module produces the exact wire bytes ``WrapPacketAndSend``
would emit; it never opens hardware and never sends a byte itself.

Reference virtual addresses (matched gpsd):
  WrapPacketAndSend  0x485b08  (frame start 0x93a5, byte-stuff 0xa5, tail a5/0x68)
  EncodeData         0x48637c  (0x8002 envelope, seq, byte-sum checksum)
  SendMicroNavConfig 0x487208  (0x8183, 18-byte sub-frame, +0x114 checksum)
  SetHeartbeat       0x48735c  (0x8185, 14-byte sub-frame, +0x112 checksum)
"""

from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Framing constants (GlMeMeifCodec::WrapPacketAndSend, 0x485b08)
# ---------------------------------------------------------------------------
FRAME_START = 0x93A5          # 16-bit frame-start; emitted as LE16 bytes a5 93
BYTE_STUFF = 0xA5             # byte-stuffing marker (payload 0xa5 -> 0xa5 0xa5)
FRAME_TAIL = 0x68             # trailing terminator byte appended after the 0xa5 tail
MAX_FRAME_PAYLOAD = 0x800     # EncodeData caps the copied sub-frame at 0x800 bytes

# ---------------------------------------------------------------------------
# Command ids (sub-frame message ids)
# ---------------------------------------------------------------------------
CMD_MICRO_NAV_CONFIG = 0x8183   # SendMicroNavConfig
CMD_HEARTBEAT = 0x8185           # SetHeartbeat
ENVELOPE_PROPRIETARY = 0x8002    # EncodeData general data envelope


@dataclass
class MeifCodecState:
    """Per-codec transmit sequence.  The vendor stores the 16-bit sequence at
    codec object offset +3104 (0xc20) and increments it once per transmit.

    Note on the increment: the stored field is ``(seq & ~0xff) | ((seq+1) & 0xff)``
    (the 0xbfxil / and / or sequence in the senders).  For a plain ``seq``
    (within the valid u16 range), the low byte wraps independently:
    0x00ff -> 0x0000 and 0x12ff -> 0x1200. No carry propagates.
    This is the recovered transform, not an ordinary u16 increment.
    """
    seq: int = 0

    def next_seq(self) -> int:
        return (self.seq & ~0xFF) | ((self.seq + 1) & 0xFF)

    def advance(self) -> None:
        self.seq = self.next_seq()


def _write_u16_le(buf: bytearray, off: int, value: int) -> None:
    buf[off] = value & 0xFF
    buf[off + 1] = (value >> 8) & 0xFF


def _byte_sum(data: bytes, start: int = 0, end: int | None = None) -> int:
    """Sum bytes data[start:end] modulo 2^16 (matching the vendor u16 result)."""
    return sum(data[start:end]) & 0xFFFF


# (checksums are open-coded in the two helpers below; no generic wrapper)
def _micro_nav_config_checksum(seq: int, param_j: int, param_t: int) -> int:
    """Byte-sum checksum for SendMicroNavConfig (0x487208), +0x114.

    Recovered sum (after constant-folding the memset-zero padding bytes):
        (seq+1 & 0xff) + (seq>>8 & 0xff)
      + (j & 0xff) + (j>>8 & 0xff) + (j>>16 & 0xff) + (j>>24)
      + (t & 0xff) + (t>>8 & 0xff)
      + 0x114
    """
    s = 0
    s += (seq + 1) & 0xFF
    s += (seq >> 8) & 0xFF
    s += (param_j >> 0) & 0xFF
    s += (param_j >> 8) & 0xFF
    s += (param_j >> 16) & 0xFF
    s += (param_j >> 24) & 0xFF
    s += (param_t >> 0) & 0xFF
    s += (param_t >> 8) & 0xFF
    s += 0x114
    return s & 0xFFFF


def _heartbeat_checksum(seq: int, param_j: int) -> int:
    """Byte-sum checksum for SetHeartbeat (0x48735c), +0x112."""
    s = 0
    s += (seq + 1) & 0xFF
    s += (seq >> 8) & 0xFF
    s += (param_j >> 0) & 0xFF
    s += (param_j >> 8) & 0xFF
    s += (param_j >> 16) & 0xFF
    s += (param_j >> 24) & 0xFF
    s += 0x112
    return s & 0xFFFF


def build_micro_nav_config(seq: int, param_j: int, param_t: int) -> bytes:
    """Build the 18-byte SendMicroNavConfig sub-frame (0x8183).

    Layout (all little-endian), recovered from 0x487208:
      +0  u16  0x8183        command id
      +2  u16  0x0010        length field (16)
      +4  u16  seq           transmit sequence
      +8  u32  param_j       j argument
      +12 u16  param_t       t argument
      +14 u16  (zero padding)
      +16 u16  checksum      byte-sum (see _micro_nav_config_checksum)
    """
    new_seq = (seq & ~0xFF) | ((seq + 1) & 0xFF)
    buf = bytearray(18)
    _write_u16_le(buf, 0, CMD_MICRO_NAV_CONFIG)
    _write_u16_le(buf, 2, 0x0010)
    _write_u16_le(buf, 4, new_seq)
    buf[8:12] = (param_j & 0xFFFFFFFF).to_bytes(4, "little")
    _write_u16_le(buf, 12, param_t & 0xFFFF)
    # bytes 14,15 stay zero (memset-zeroed padding in the vendor)
    _write_u16_le(buf, 16, _micro_nav_config_checksum(seq, param_j, param_t))
    return bytes(buf)


def build_heartbeat(seq: int, param_j: int) -> bytes:
    """Build the 14-byte SetHeartbeat sub-frame (0x8185).

    Layout (all little-endian), recovered from 0x48735c:
      +0  u16  0x8185        command id
      +2  u16  0x000c        length field (12)
      +4  u16  seq           transmit sequence
      +8  u32  param_j       j argument
      +12 u16  checksum      byte-sum (see _heartbeat_checksum)
    """
    new_seq = (seq & ~0xFF) | ((seq + 1) & 0xFF)
    buf = bytearray(14)
    _write_u16_le(buf, 0, CMD_HEARTBEAT)
    _write_u16_le(buf, 2, 0x000C)
    _write_u16_le(buf, 4, new_seq)
    buf[8:12] = (param_j & 0xFFFFFFFF).to_bytes(4, "little")
    _write_u16_le(buf, 12, _heartbeat_checksum(seq, param_j))
    return bytes(buf)


def wrap_packet_and_send(payload: bytes) -> bytes:
    """Apply the WrapPacketAndSend framing (0x485b08).

    Output = [0x93a5 as LE16] + [payload with 0xa5 -> 0xa5 0xa5 stuffing]
             + [0xa5] + [0x68].

    The frame-start word 0x93a5 is emitted with ``strh`` (LE16), so the wire
    bytes are ``a5 93``.  Each 0xa5 byte in the payload is doubled (byte
    stuffing), and the frame is terminated by a literal ``a5`` followed by
    the constant ``0x68`` tail byte.

    This reproduces the AP->firmware transport framing; the actual transport
    send (vtable slot +0x70 on the GlPe interface) is deliberately not
    performed here — only the bytes are produced.
    """
    out = bytearray()
    out += FRAME_START.to_bytes(2, "little")   # a5 93
    for b in payload:
        out.append(b)
        if b == BYTE_STUFF:
            out.append(BYTE_STUFF)
    out.append(BYTE_STUFF)   # terminator a5
    out.append(FRAME_TAIL)   # 0x68
    return bytes(out)


def encode_meif_command(sub_frame: bytes, seq: int) -> bytes:
    """Wrap a command sub-frame via EncodeData (0x8002) + framing.

    EncodeData builds an 0x8002 envelope and then calls WrapPacketAndSend:

      0x8002 envelope (before framing), all little-endian:
        +0  u16  0x8002        message id
        +2  u16  total_len     = declared_len + 8
        +4  u16  seq           transmit sequence
        +6  u16  declared_len  = min(len, 0x800)
        +8  ..    payload      (declared_len bytes)
        +8+len u16  checksum   = byte-sum of payload bytes (see below)

    The vendor caps the copied length at 0x800 and emits the byte-sum checksum
    immediately after the payload (the sum is the vectorized 8-bit add at
    0x4864d8..0x48651c).  Then WrapPacketAndSend is called with
    ``total_len + 2`` bytes (envelope header + payload + 2-byte checksum).

    Returns the fully framed bytes that would reach the transport.
    """
    declared = len(sub_frame)
    if declared > MAX_FRAME_PAYLOAD:
        declared = MAX_FRAME_PAYLOAD
    new_seq = (seq & ~0xFF) | ((seq + 1) & 0xFF)
    total_len = declared + 8
    # Vendor EncodeData makes the total-length field EVEN: at 0x486440 it does
    # `tbz w8,#0` (skip if already even) else `add w8,w8,#1; strh`.  Verified by
    # emulating the vendor serializer (see test_reference_harness.py).
    if total_len & 1:
        total_len += 1

    env = bytearray()
    env += ENVELOPE_PROPRIETARY.to_bytes(2, "little")   # 02 80
    env += total_len.to_bytes(2, "little")
    env += new_seq.to_bytes(2, "little")
    env += declared.to_bytes(2, "little")
    env += sub_frame[:declared]
    # Pad the payload region to total_len (0 or 1 zero byte; the vendor
    # memset-zeros the 0x1018-byte envelope buffer and writes the checksum AT
    # index total_len: disassembly 0x486514 `add x8,x27,x8` where x8=total_len-1
    # then `add x8,x8,#1` = offset total_len).  So header+payload+pad = total_len.
    while len(env) < total_len:
        env.append(0)
    # The vendor EncodeData (0x4864a8..0x48651c) sums the whole envelope header
    # PLUS the payload (+ pad) up to total_len bytes, not just the payload.
    # Verified against the emulated vendor machine code (test_reference_harness).
    env += _byte_sum(bytes(env)).to_bytes(2, "little")
    return wrap_packet_and_send(bytes(env))


class MeifCommandValidationError(ValueError):
    """Malformed or unsupported AP-to-firmware reference frame."""


@dataclass(frozen=True)
class ValidatedCommand:
    message_id: int
    sequence: int
    payload: bytes


def validate_ap_command(frame: bytes) -> ValidatedCommand:
    """Strict single-frame inspector for the three recovered AP encodings.

    This validates against the current disassembly-derived encoder contract,
    NOT receiver acceptance, receive-side framing, acquisition semantics, or
    permission to send. Unknown command types are deliberately unsupported.
    Use on isolated reference traces before integrating with the shared owner.
    """
    cap = MAX_FRAME_PAYLOAD + 10
    if len(frame) < 4 or len(frame) > 2 * cap + 4:
        raise MeifCommandValidationError("invalid wire length")
    if frame[:2] != b"\xa5\x93" or frame[-2:] != b"\xa5\x68":
        raise MeifCommandValidationError("invalid start or tail")
    raw = bytearray()
    i, end = 2, len(frame) - 2
    while i < end:
        b = frame[i]
        i += 1
        if b == BYTE_STUFF:
            if i >= end or frame[i] != BYTE_STUFF:
                raise MeifCommandValidationError("unescaped marker")
            i += 1
        raw.append(b)
        if len(raw) > cap:
            raise MeifCommandValidationError("unescaped length exceeds cap")
    if len(raw) < 10:
        raise MeifCommandValidationError("short command")
    mid = int.from_bytes(raw[:2], "little")
    length = int.from_bytes(raw[2:4], "little")
    seq = int.from_bytes(raw[4:6], "little")
    if length != len(raw) - 2:
        raise MeifCommandValidationError("length mismatch")
    checksum = int.from_bytes(raw[-2:], "little")
    if mid == CMD_MICRO_NAV_CONFIG:
        if len(raw) != 18 or raw[6:8] != b"\0\0" or raw[14:16] != b"\0\0":
            raise MeifCommandValidationError("invalid config layout")
        expected = 0x114 + sum(raw[4:6]) + sum(raw[8:14])
        payload = bytes(raw[8:14])
    elif mid == CMD_HEARTBEAT:
        if len(raw) != 14 or raw[6:8] != b"\0\0":
            raise MeifCommandValidationError("invalid heartbeat layout")
        expected = 0x112 + sum(raw[4:6]) + sum(raw[8:12])
        payload = bytes(raw[8:12])
    elif mid == ENVELOPE_PROPRIETARY:
        declared = int.from_bytes(raw[6:8], "little")
        if declared > MAX_FRAME_PAYLOAD:
            raise MeifCommandValidationError("invalid envelope payload length")
        # total_len is declared+8 rounded up to even (vendor 0x486440..0x486448)
        expected_total = declared + 8
        if expected_total & 1:
            expected_total += 1
        if length != expected_total:
            raise MeifCommandValidationError("invalid envelope total length")
        # header(8) + payload(declared) + zero pad to total_len + checksum(2)
        if len(raw) != expected_total + 2:
            raise MeifCommandValidationError("invalid envelope length")
        pad = raw[8 + declared:expected_total]
        if any(pad):
            raise MeifCommandValidationError("non-zero envelope padding")
        payload = bytes(raw[8:8 + declared])
        # Sum over the envelope header + payload + pad (raw[:-2]).
        expected = sum(raw[:-2])
    else:
        raise MeifCommandValidationError("unsupported command id")
    if checksum != expected & 0xffff:
        raise MeifCommandValidationError("checksum mismatch")
    return ValidatedCommand(mid, seq, payload)


def encode_meif_command_strict(sub_frame: bytes, seq: int) -> bytes:
    """No silent truncation for a future native caller.

    Keep encode_meif_command's vendor-cap emulation for reference replay.
    This entry point rejects oversize blobs instead of sending a partial
    command. Still offline-only; it does not authorize or send commands.
    """
    if not isinstance(sub_frame, bytes):
        raise TypeError("sub_frame must be bytes")
    if len(sub_frame) > MAX_FRAME_PAYLOAD:
        raise MeifCommandValidationError("oversized command would be truncated")
    if type(seq) is not int or not 0 <= seq <= 0xffff:
        raise MeifCommandValidationError("sequence outside u16")
    frame = encode_meif_command(sub_frame, seq)
    validate_ap_command(frame)
    return frame


if __name__ == "__main__":
    import sys
    import json

    def demo():
        seq = 0
        mnc = build_micro_nav_config(seq, 0, 0)
        hb = build_heartbeat(seq, 0)
        enc = encode_meif_command(b"\x83\x81\x10\x00\x01\x00\x00\x00\x00\x00", seq)
        out = {
            "micro_nav_config_hex": mnc.hex(),
            "micro_nav_config_len": len(mnc),
            "heartbeat_hex": hb.hex(),
            "heartbeat_len": len(hb),
            "encode_data_wrapped_hex": enc.hex(),
            "frame_start_expected": "a593",
        }
        print(json.dumps(out, indent=2))

    demo()
