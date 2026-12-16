#!/usr/bin/env python3
"""Machine-code-verified model of the vendor ESW RPC struct stream writer.

This recovers the exact byte-level serialization performed by the hash-matched
DTK9 `gpsd` (SHA-256 502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd)
for the standalone acquisition commands.

Every write below was read from the AArch64 machine code, not from symbol names
alone.  This is an *offline reference*: it never opens a device and never sends
anything.

Recovered stream-writer boundaries (virtual addresses in gpsd):
  stream_init    0x49e6f0  (x0=writer, x1=buffer, w2=capacity, w3=endian flag)
  stream_finalize 0x49e70c  (returns u32 byte count)
  write_u8        0x49ea0c  (w1 = value)
  write_u16       0x49eab8  (w1 = value)
  write_u32       0x49eba0  (w1 = value)
  (write_s16      0x49e7e4, write_s24/other not needed by the acquisition path)

Stream-writer object layout (verified from the machine code):
    +0   u32  write position
    +8   ptr  buffer
    +16  u32  capacity
    +20  u8   big-endian flag (0 = little-endian)
    +24  ptr  context pointer (unused by these serializers)
    +28  u32  secondary length (unused by these serializers)

The endianness flag is fed from `GlMeSrdTransactionBuilderIfc::IsBigEndian`
(vtable slot +40 on the builder interface); on the observed G975FDTK9
StarFlagtail L1 path it is little-endian.  Both byte orders are modelled so
the harness remains correct if a big-endian path is ever exercised.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import List, Optional, Tuple


class StreamWriter:
    """Exact model of the 0x49e6f0 cursor writer (with capacity guard)."""

    __slots__ = ("buf", "pos", "capacity", "big_endian")

    def __init__(self, capacity: int, big_endian: bool = False, buf=None):
        self.capacity = capacity
        self.big_endian = bool(big_endian)
        self.buf = bytearray(buf) if buf is not None else bytearray()
        self.pos = len(self.buf)

    @classmethod
    def init(cls, capacity: int, big_endian: bool = False):
        """Mirror stream_init: a fresh writer with pos=0."""
        w = cls(capacity, big_endian)
        w.pos = 0
        return w

    def _need(self, n: int):
        if self.pos + n > self.capacity:
            raise ValueError(
                "stream writer overflow: need %d at pos %d, capacity %d"
                % (n, self.pos, self.capacity))

    def write_u8(self, value: int):
        self._need(1)
        self.buf.append(value & 0xFF)
        self.pos += 1

    def write_u16(self, value: int):
        v = value & 0xFFFF
        if self.big_endian:
            self.write_u8((v >> 8) & 0xFF)
            self.write_u8(v & 0xFF)
        else:
            self.write_u8(v & 0xFF)
            self.write_u8((v >> 8) & 0xFF)

    def write_u32(self, value: int):
        v = value & 0xFFFFFFFF
        if self.big_endian:
            self.write_u8((v >> 24) & 0xFF)
            self.write_u8((v >> 16) & 0xFF)
            self.write_u8((v >> 8) & 0xFF)
            self.write_u8(v & 0xFF)
        else:
            self.write_u8(v & 0xFF)
            self.write_u8((v >> 8) & 0xFF)
            self.write_u8((v >> 16) & 0xFF)
            self.write_u8((v >> 24) & 0xFF)

    def finalize(self) -> int:
        return self.pos

    def bytes(self) -> bytes:
        return bytes(self.buf)


# ---------------------------------------------------------------------------
# The RF frequency-plan acquisition command (GCM sub_id 1)
# ---------------------------------------------------------------------------
#
# `CarpEswRpcGcmEncImp::esw_gcm_rpc_rf_set_frequency_plan` (0x498d88)
# signature (from the prologue register saves / loads):
#
#   x0 = this (dereferences [this+8] -> GlMeSrdAsicConfigIfc)
#   x1 = GlMeSrdTransaction* (txn)
#   x2 = rf_init_type*            (x23)
#   x3 = rf_rccal_type*           (x22; bytes rccal)
#   w4 = h                        (radio count selector)
#   x5 = rf_apb_type*             (x20; array of `h` entries, stride 0x8)
#
# Serialization order (exact, from the bl sequence 0x498e14..0x499048):
#   rf_init_type (x23):
#     10 x write_u32: offsets 0,4,8,12,16,20,24,28,32,36
#     1 x write_u16:  offset 40
#     1 x write_u8:   offset 42
#     1 x write_u8:   0 (pad)
#   rf_rccal_type (x22):
#     write_u8 [0], write_u8 0, write_u8 0, write_u8 0,
#     write_u8 [1], write_u8 [2], write_u8 0, write_u8 0,
#     write_u8 [3], write_u8 [4], write_u8 0, write_u8 0,
#     write_u8 [5], write_u8 [6], write_u8 0, write_u8 0,
#     write_u8 [7], write_u8 [8], write_u8 0, write_u8 0,
#     write_u8 [9], write_u8 [10], write_u8 0, write_u8 0
#     (24 bytes total; rccal bytes [0..10] with zero padding)
#   write_u32: h (radio count, `and w21, w21, #0xff`)
#   if h != 0: for each of `h` rf_apb_type entries (stride 8 bytes):
#       write_u8 [0], write_u8 [1], write_u8 0, write_u8 0,
#       write_u32 [4]
#   then Add(txn, method_id=0, sub_id=1, payload=buf, len=written)
# ---------------------------------------------------------------------------

RF_INIT_U32_FIELDS = 10          # offsets 0,4,...,36
RF_INIT_U16_OFFSET = 40
RF_INIT_U8_OFFSET = 42
RF_INIT_SERIALIZED_SIZE = (RF_INIT_U32_FIELDS * 4) + 2 + 1 + 1  # 10*4+2+1+1=44

RF_RCCAL_BYTES = 11              # rccal bytes [0..10]
# Verified 24-byte interleave (from 0x498eb0..0x498fc4):
#   r0,  u8 0, u8 0, u8 0,
#   r1, r2,    u8 0, u8 0,
#   r3, r4,    u8 0, u8 0,
#   r5, r6,    u8 0, u8 0,
#   r7, r8,    u8 0, u8 0,
#   r9, r10,   u8 0, u8 0
RF_RCCAL_SERIALIZED_SIZE = 24

RF_APB_STRIDE = 8                # each rf_apb_type entry is 8 bytes on the wire input
RF_APB_SERIALIZED_SIZE = 8       # [0]u8, [1]u8, 0, 0, [4]u32


@dataclass
class RfInitType:
    """rf_init_type payload struct (field offsets verified from 0x498e14..)."""
    u32s: List[int] = field(default_factory=lambda: [0] * RF_INIT_U32_FIELDS)
    u16: int = 0
    u8: int = 0

    def serialize(self, w: StreamWriter) -> None:
        for i in range(RF_INIT_U32_FIELDS):
            w.write_u32(self.u32s[i])
        w.write_u16(self.u16)
        w.write_u8(self.u8)
        w.write_u8(0)  # pad


@dataclass
class RfRccalType:
    """rf_rccal_type: 11 byte fields serialized with 3-byte zero pad each."""
    bytes_: List[int] = field(default_factory=lambda: [0] * RF_RCCAL_BYTES)

    def serialize(self, w: StreamWriter) -> None:
        b = self.bytes_
        w.write_u8(b[0])
        w.write_u8(0); w.write_u8(0); w.write_u8(0)
        for pair in ((1, 2), (3, 4), (5, 6), (7, 8), (9, 10)):
            w.write_u8(b[pair[0]])
            w.write_u8(b[pair[1]])
            w.write_u8(0); w.write_u8(0)


@dataclass
class RfApbType:
    """rf_apb_type: u8, u8, 2 pad bytes, u32 (stride 8 on input)."""
    b0: int = 0
    b1: int = 0
    u32: int = 0

    def serialize(self, w: StreamWriter) -> None:
        w.write_u8(self.b0)
        w.write_u8(self.b1)
        w.write_u8(0)
        w.write_u8(0)
        w.write_u32(self.u32)


def serialize_rf_set_frequency_plan(
        rf_init: RfInitType,
        rf_rccal: RfRccalType,
        rf_apbs: Optional[List[RfApbType]],
        big_endian: bool = False,
        capacity: int = 1200,
) -> bytes:
    """Produce the exact vendor payload for gcm_rf_set_frequency_plan.

    `rf_apbs` may be None (then h=0 and no APB array is emitted) or a list of
    `RfApbType` (then h=len(list) is emitted and each is serialized).  The
    vendor passes `w4` (h) explicitly and only reads rf_apbs when h != 0; the
    input stride is 8 bytes per entry.
    """
    w = StreamWriter.init(capacity, big_endian)
    rf_init.serialize(w)
    rf_rccal.serialize(w)
    h = len(rf_apbs) if rf_apbs is not None else 0
    w.write_u32(h)
    if rf_apbs is not None:
        for apb in rf_apbs:
            apb.serialize(w)
    return w.bytes()


def expected_rf_set_frequency_plan_size(apb_count: int) -> int:
    """The verified serialized size (capacity 1200 in the vendor code)."""
    return (RF_INIT_SERIALIZED_SIZE + RF_RCCAL_SERIALIZED_SIZE + 4
            + apb_count * RF_APB_SERIALIZED_SIZE)
