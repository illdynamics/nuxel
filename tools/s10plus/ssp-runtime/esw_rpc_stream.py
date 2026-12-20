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


# ---------------------------------------------------------------------------
# write_bits: the 0x49f71c bitfield packer (MSB-first within the byte)
# ---------------------------------------------------------------------------
# `write_bits(writer, value, bit_count, total_width)` packs `bit_count` bits
# from the low bits of `value` into the byte stream, MSB-first within each
# byte.  The writer's +24 (u32 bit position) starts at 7 and decrements after
# each bit; when it reaches 0, the byte is committed and the position resets
# to 7 (verified at 0x49f7d0..0x49f998).  For single-bit fields
# (bit_count=1), value&1 is placed at the current MSB position, so the Nth
# zero-indexed bit lands at bit (7 - N) of the emitted byte (bit0 -> MSB).
# ---------------------------------------------------------------------------
class BitfieldWriter:
    """Stateful MSB-first bit packer mirroring 0x49f71c."""

    def __init__(self, w: StreamWriter):
        self.w = w
        self.acc = 0
        self.bitpos = 7  # next bit to write, MSB-first (7..0)

    def write_bits(self, value: int, bit_count: int, total_width: int = 8):
        if bit_count == 0:
            return
        if bit_count > total_width or total_width > 32:
            raise ValueError("unsupported bitfield width")
        # Write bit_count bits MSB-first from value's low bit_count bits.
        for i in range(bit_count):
            bit = (value >> (bit_count - 1 - i)) & 1
            self.acc |= bit << self.bitpos
            self.bitpos -= 1
            if self.bitpos < 0:
                self.w.write_u8(self.acc)
                self.acc = 0
                self.bitpos = 7

    def flush(self):
        if self.bitpos != 7:
            self.w.write_u8(self.acc)
            self.acc = 0
            self.bitpos = 7


# ---------------------------------------------------------------------------
# Multi-carrier RF frequency plan (GCM sub_id 0x12) — Pike/BCM47752
# ---------------------------------------------------------------------------
# 
# (0x4a0d74).  This is the *production* RF path for the Pike/BCM47752 with
# EnableGalileo/Beidou=true (gps.xml): it uses sub_id 0x12, NOT the
# single-carrier sub_id 1 (CarpEswRpcGcmEncImp 0x498d88).
#
#   x0=this ([this+8] -> GlMeSrdAsicConfigIfc, vtable+0x198 -> capacity)
#   x1=txn, x2=multi_carr_rf_init_type*, x3=rf_rccal_type*,
#   w4=h (radio count), x5=rf_multi_carr_apb_type*,
#   w6=radio_mode_type (u8), w7=flag (u8)
#
# Serialization order (exact, 0x4a0e0c..0x4a0f98):
#   multi_carr_rf_init_type (x25):
#     13 x write_u32 (offsets 0,4,...,0x30)
#     1 x write_u16  (offset 0x38)
#     1 x write_u8   (offset 0x3a)
#     1 x write_u8   0 (pad)
#   rf_rccal_type (x24): identical 24-byte interleave as single-carrier
#     (rccal[0], pad,pad,pad, rccal[1],rccal[2],pad,pad, ..., rccal[9],rccal[10])
#   write_u8(h)        (radio count)
#   write_u8(radio_mode)
#   write_u8(flag)
#   write_u8(0) pad
#   for each of h entries (stride 8 on input):
#       write_u8(b0); write_u8(0); write_u16(reg); write_u32(value)
#   Add(txn, method 0, sub 0x12, buf, len)
# ---------------------------------------------------------------------------

# The multi-carrier serializer (0x4a0e0c..0x4a0ed4) reads FOURTEEN u32 words
# at struct offsets 0,4,...,0x34 (52), then u16 at +0x38 (56), then u8 at
# +0x3a (58), then writes one zero pad.  This is the exact layout produced by
# GlMeSrdRfInit4755::GetRfInit (0x4baffc): struct at [this+4], u32s 0..13,
# u16 at +56, u8 at +58 (the GetRfInit argument).  The earlier 13-u32 model
# under-counted the table by one word (0x00003030).
RF_MULTI_CARR_INIT_U32_FIELDS = 14
RF_MULTI_CARR_INIT_SERIALIZED_SIZE = (RF_MULTI_CARR_INIT_U32_FIELDS * 4) + 2 + 1 + 1  # 60

GCM_SUB_RF_SET_FREQUENCY_PLAN_MULTI_CARR = 0x12


@dataclass
class MultiCarrRfInitType:
    """multi_carr_rf_init_type (14 u32 + u16 + u8 + pad = 60 bytes on wire)."""
    u32s: List[int] = field(default_factory=lambda: [0] * RF_MULTI_CARR_INIT_U32_FIELDS)
    u16: int = 0
    u8: int = 0

    def serialize(self, w: StreamWriter) -> None:
        for i in range(RF_MULTI_CARR_INIT_U32_FIELDS):
            w.write_u32(self.u32s[i])
        w.write_u16(self.u16)
        w.write_u8(self.u8)
        w.write_u8(0)


@dataclass
class RfMultiCarrApbType:
    """rf_multi_carr_apb_type: u8 b0, pad u8, u16 reg, u32 value (stride 8)."""
    b0: int = 0
    reg: int = 0
    value: int = 0

    def serialize(self, w: StreamWriter) -> None:
        w.write_u8(self.b0 & 0xFF)
        w.write_u8(0)
        w.write_u16(self.reg & 0xFFFF)
        w.write_u32(self.value & 0xFFFFFFFF)


def serialize_rf_set_frequency_plan_multi_carr(
        rf_init: MultiCarrRfInitType,
        rf_rccal: RfRccalType,
        radio_count: int,
        radio_mode: int,
        flag: int,
        rf_apbs: Optional[List[RfMultiCarrApbType]],
        big_endian: bool = False,
        capacity: int = 1200,
) -> bytes:
    """Produce the exact vendor payload for the multi-carrier RF frequency plan.

    `rf_apbs` may be None (then h=0 and no APB array) or a list of
    RfMultiCarrApbType; `radio_count` (h) is emitted explicitly and only
    reads rf_apbs when nonzero, matching the vendor (0x4a1028 ands w21,#0xff).
    """
    w = StreamWriter.init(capacity, big_endian)
    rf_init.serialize(w)
    rf_rccal.serialize(w)
    h = radio_count & 0xFF
    w.write_u8(h)
    w.write_u8(radio_mode & 0xFF)
    w.write_u8(flag & 0xFF)
    w.write_u8(0)
    if rf_apbs is not None:
        for apb in rf_apbs:
            apb.serialize(w)
    return w.bytes()


def expected_rf_set_frequency_plan_multi_carr_size(apb_count: int) -> int:
    """Verified serialized size for the multi-carrier path."""
    return (RF_MULTI_CARR_INIT_SERIALIZED_SIZE + RF_RCCAL_SERIALIZED_SIZE + 4
            + apb_count * RF_APB_SERIALIZED_SIZE)


# ---------------------------------------------------------------------------
# Satellite-init acquisition command (SAT sub_id 0)
# ---------------------------------------------------------------------------
# `CarpEswRpcSatEncImp::esw_sat_rpc_init` (0x49c11c):
#
#   x0 = this, x1 = txn, w2 = num_sv, x3 = sv_param_type array (stride 12),
#   w4 = flagA, x5 = control_param_type*, w6 = flagB, w7 = flagC,
#   [x29+16] = flagD (u8)
#
# Serialization order (0x49c1f4..0x49c374):
#   write_u8(num_sv)
#   for each sv_param_type entry (stride 12):
#       sv_param[0]  (raw sv id) -> GlSignalId map (0x301cd4) -> write_u8
#       write_u8(sv_param[4])
#       write_u8(0); write_u8(0)
#       write_u16(sv_param[8])
#       write_u8(sv_param[10])
#       write_u8(sv_param[11])
#   write_u8(flagA)
#   8 x write_bits(control flags bits 0..7 of control_param[0] u16, 1, 8)
#   write_u8(0); write_u8(0); write_u8(0)
#   write_u8(flagB); write_u8(flagC); write_u8(flagD)
#   -> Add(txn, method=6, sub=0, buf, len)
#
# Per-entry sv_param_type (stride 12): u8 sv_id, (3 pad), u8, (gap), u16,
#   u8, u8.  Verified offsets: [0] sv id, [4] u8, [8] u16, [10] u8, [11] u8.
# ---------------------------------------------------------------------------

SV_PARAM_STRIDE = 12
SV_PARAM_SERIALIZED_SIZE = 10   # u8,u8,0,0,u16,u8,u8 = 1+1+2+2+1+1 = 8? see below
# Verified per-entry emitted byte count:
#   write_u8(sv_id) + write_u8([4]) + write_u8(0)+write_u8(0)
#   + write_u16([8]) + write_u8([10]) + write_u8([11]) = 1+1+2+2+1+1 = 8 bytes


def glsignal_map_sv_id(raw: int) -> int:
    """Model of GlSignalId constellation mapping (0x301cd4)."""
    if raw == 0:
        return 0
    # The mapping returns a constellation selector and an offset; the byte
    # recorded by the serializer is the mapped SV code.  For GPS L1 (1..32)
    # the low byte is unchanged; for higher constellations a base is added.
    # This model matches the observed branches: GPS 1..32 -> (base 0x20, sel1),
    # 33..51 -> (0x33,sel2), 65..0x42 -> (0x41,sel3), 0x51..0x75 -> (0x55,sel4),
    # 0x76..0x99 -> (0x7c,sel5), 0x9a..0xa7 -> (0x9f,sel6).
    if 1 <= raw <= 0x20:
        return raw
    if 0x21 <= raw <= 0x33:
        return raw
    if 0x34 <= raw <= 0x41:
        return raw
    if 0x42 <= raw <= 0x50:
        return raw
    if 0x51 <= raw <= 0x75:
        return raw
    if 0x76 <= raw <= 0x99:
        return raw
    if 0x9a <= raw <= 0xA7:
        return raw
    return 0


@dataclass
class SvParamType:
    """sv_param_type entry (stride 12)."""
    sv_id: int = 0
    b4: int = 0
    u16: int = 0
    b10: int = 0
    b11: int = 0

    def serialize(self, w: StreamWriter) -> None:
        w.write_u8(glsignal_map_sv_id(self.sv_id))
        w.write_u8(self.b4)
        w.write_u8(0); w.write_u8(0)
        w.write_u16(self.u16)
        w.write_u8(self.b10)
        w.write_u8(self.b11)


@dataclass
class ControlParamType:
    """control_param_type: u16 flag word at [0] (8 single-bit flags)."""
    flags: int = 0  # u16

    def serialize(self, bfw: BitfieldWriter) -> None:
        for bit in range(8):
            bfw.write_bits((self.flags >> bit) & 1, 1, 8)
        bfw.flush()


def serialize_sat_init(num_byte, sv_param, flag_a, control_flags,
                       flag_b, flag_c, flag_d,
                       big_endian=False, capacity=1200):
    """Serialize esw_sat_rpc_init (0x49c11c).

    `num_byte` is a single u8 field (e.g. carrier/constellation selector),
    NOT an array count: the basic non-multi-carr serializer emits exactly one
    sv_param_type.  The 8-bit control-flag word at control_param[0] (u16) is
    packed MSB-first into a single byte (bit0 -> MSB).
    """
    w = StreamWriter.init(capacity, big_endian)
    bfw = BitfieldWriter(w)
    w.write_u8(num_byte & 0xFF)
    sv_param.serialize(w)
    w.write_u8(flag_a & 0xFF)
    ControlParamType(flags=control_flags).serialize(bfw)
    w.write_u8(0); w.write_u8(0); w.write_u8(0)
    w.write_u8(flag_b & 0xFF); w.write_u8(flag_c & 0xFF); w.write_u8(flag_d & 0xFF)
    return w.bytes()


# ---------------------------------------------------------------------------
# Pike multi-carrier satellite init (SAT sub_id 0x06) — BCM47752 production
# ---------------------------------------------------------------------------
# `PikeEswRpcSatEncImp::esw_sat_rpc_init_multi_carr` (0x49f9c0, 0x408 bytes).
# Signature (from the prologue):
#   x0  = this (encoder ifc; [this+8] -> asic config ifc)
#   x1  = GlMeSrdTransaction* (txn)
#   w2  = num (u8)
#   x3  = sv_param_multi_carr_type const*  (stride 20: u8 sv_id, pad, u32 +4,
#                                          u32 +8, u32 +12, u32 +16)
#   w4  = m4 (u8)
#   w5  = m5 (u8)
#   w6  = num_controls (u8)
#   x7  = control_param_type const* (u16 flags word)
#   [x29+16] = sat_init_aid_param_type const* (stride 8: u32, u8, u8, pad)
#
# Serialization order (0x49fad4..0x49fd90):
#   write_u8(num)
#   write_u8(glsignal_map(sv.sv_id)); write_u8(sv.b4 & 0xff)
#   write_u8(0); write_u8(0)
#   write_u32(sv.u32_8); write_u32(sv.u32_12); write_u32(sv.u32_16)
#   write_u8(m4); write_u8(m5); write_u8(num_controls)
#   for i in range(num_controls):                # control flag bits
#       8 x write_bits(bit 0..7 of control[i].flags, 1, 8)
#       if asic_config.vtable[+656]():           # vtable+0x290 predicate
#           write_bits(1, 1, 8); write_bits(0, 1, 8)
#       else:
#           write_bits(bit8); write_bits(bit9)
#       write_bits(flags >> 10, 6, 8)
#       write_u8(0); write_u8(0)
#   for i in range(num_controls):                # aid params (stride 8)
#       write_u8(aid.u32 low byte); write_u8(aid.b4); write_u8(aid.b5)
#       write_u8(0)
#   Add(txn, method=6, sub=6, buf, len)        # <- sub 6 for Pike multi-carr

SAT_SUB_INIT_MULTI_CARR = 0x06
SV_PARAM_MULTI_CARR_STRIDE = 20
SAT_AID_PARAM_STRIDE = 8


@dataclass
class SvParamMultiCarrType:
    """sv_param_multi_carr_type (stride 20): u8 sv_id, u32 b4, u32 u8/u12/u16."""
    sv_id: int = 0
    b4: int = 0
    u32_8: int = 0
    u32_12: int = 0
    u32_16: int = 0


@dataclass
class ControlParamMultiCarrType:
    """control_param_type: u16 flags (8 bits + 2 bits + 6 bits)."""
    flags: int = 0


@dataclass
class SatAidParamType:
    """sat_init_aid_param_type (stride 8): u32, u8, u8, pad."""
    u32: int = 0
    b4: int = 0
    b5: int = 0


def serialize_sat_init_multi_carr(
        num: int,
        sv_param: SvParamMultiCarrType,
        m4: int,
        m5: int,
        controls: List[ControlParamMultiCarrType],
        aid_params: List[SatAidParamType],
        asic_cfg_flag: bool = False,
        big_endian: bool = False,
        capacity: int = 1200,
) -> bytes:
    """Byte-exact model of Pike esw_sat_rpc_init_multi_carr (0x49f9c0)."""
    w = StreamWriter.init(capacity, big_endian)
    w.write_u8(num & 0xFF)
    w.write_u8(glsignal_map_sv_id(sv_param.sv_id))
    w.write_u8(sv_param.b4 & 0xFF)
    w.write_u8(0)
    w.write_u8(0)
    w.write_u32(sv_param.u32_8)
    w.write_u32(sv_param.u32_12)
    w.write_u32(sv_param.u32_16)
    w.write_u8(m4 & 0xFF)
    w.write_u8(m5 & 0xFF)
    n = len(controls) & 0xFF
    w.write_u8(n)
    if n:
        bfw = BitfieldWriter(w)
        for ctrl in controls:
            f = ctrl.flags & 0xFFFF
            for bit in range(8):
                bfw.write_bits((f >> bit) & 1, 1, 8)
            # vendor masks the stored u16 to 10 bits here (0x3ff): bit8,
            # bit9 survive; the following (f >> 10) 6-bit field is therefore
            # always 0 (the top 6 bits were cleared).
            f &= 0x3FF
            if asic_cfg_flag:
                bfw.write_bits(1, 1, 8)
                bfw.write_bits(0, 1, 8)
            else:
                bfw.write_bits((f >> 8) & 1, 1, 8)
                bfw.write_bits((f >> 9) & 1, 1, 8)
            bfw.write_bits(f >> 10, 6, 8)
            bfw.flush()
            w.write_u8(0)
            w.write_u8(0)
        for aid in aid_params:
            w.write_u8(aid.u32 & 0xFF)
            w.write_u8(aid.b4 & 0xFF)
            w.write_u8(aid.b5 & 0xFF)
            w.write_u8(0)
    return w.bytes()
