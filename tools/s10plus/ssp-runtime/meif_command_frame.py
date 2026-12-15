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
    (no bit 8 rollover within one session) this is ``seq + 1`` with the low
    byte wrapping only when it crosses 0xff, i.e. 0x00ff -> 0x0000 + carry
    kept in the high byte when the low byte wraps *within* the increment.
    We reproduce the exact ``(seq & ~0xff) | ((seq+1) & 0xff)`` transform.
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

    env = bytearray()
    env += ENVELOPE_PROPRIETARY.to_bytes(2, "little")   # 02 80
    env += total_len.to_bytes(2, "little")
    env += new_seq.to_bytes(2, "little")
    env += declared.to_bytes(2, "little")
    env += sub_frame[:declared]
    env += _byte_sum(sub_frame[:declared]).to_bytes(2, "little")
    return wrap_packet_and_send(bytes(env))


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
