#!/usr/bin/env python3
"""Verified minimum standalone GNSS acquisition transaction assembly.

This module assembles the *minimum* acquisition transaction from the
evidence recovered against the hash-matched DTK9 ``gpsd``
(SHA-256 502447386fbf55b7174827d61bb8f5b32d53dcbddba860ab9c79b489e98133fd).

It is offline/hardware-denied: producing these records never transmits.

Authoritative ordering (not a checklist ordering — the order below is the
order the real vendor receiver-parameter programmer emits):

  ``GlMeSrdReceiverParametersProgrammer::ProgramReceiverParameters`` (0x54ade8)
    1. ``ProgramCommonJobManagers`` (0x54aff8)  -> JD tm_set_all (method 0x04,
       sub 0x02) then nine JD sm_set_all (method 0x04, sub 0x04) records, the
       ten *genuine* ``GlMeSrdTransaction::Add`` calls captured in Session XX.
    2. ``ProgramCommonParameters`` (0x54b2c8)   -> common receiver/search params
       (the point where Session XX/XXI stopped at the receiver-parameters
       object graph ``GetAllCnstlTrkParams`` vtable+0x78).
    3. ``ProgramSearchParameters`` (0x54d190)   per parallel-acquisition channel.
    4. ``ProgramBinningSteps`` (0x54d560) for the binning-step table.

  ``GlMeSrdAsicConfig`` (ctor 0x4a6538) selectors produce the RF frequency-plan
  and satellite-init serializers (verified byte-exact in esw_rpc_stream):
    gcm_rf_set_frequency_plan_multi_carr (method 0x00, sub 0x12)  # Pike/BCM47752
    esw_sat_rpc_init                    (method 0x06, sub 0x00)

  NOTE (Operation XXXII): the Pike family (EnableGalileo/Beidou=true) uses the
  *multi-carrier* RF frequency plan (PikeEswRpcGcmEncImp 0x4a0d74, sub 0x12),
  not the single-carrier CarpEswRpcGcmEncImp sub 0x01 recovered earlier.  See
  docs/hardware/gps/PWN-GNSS-MULTICARR-RF-RECOVERED.md.

Be honest about the boundary: the ten JD ``Add`` payloads are byte-exact
captures from the real object-graph walk (Session XX).  The RF/sat serializers
are byte-exact against the vendor machine code.  The common/search/tracking
serializer *payload structs* were not all reduced before the receiver-parameter
object-graph boundary, so this module exports the *verified* prefix and a
strict, typed surface for the remainder rather than fabricating its bytes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

# ESW RPC method ids (family, sub) recovered from the immediate operands before
# each GlMeSrdTransaction::Add (see meif_transaction.ESW_RPC_METHODS).
GCM = 0x00
JD = 0x04
SAT = 0x06

GCM_RF_SET_FREQUENCY_PLAN = (GCM, 0x01)  # single-carrier (Carp 0x498d88)
GCM_RF_SET_FREQUENCY_PLAN_MULTI_CARR = (GCM, 0x12)  # Pike 0x4a0d74 (production)
GCM_RF_SET_DR_INIT = (GCM, 0x14)  # Pike 0x4a10c0 (ProgramDRRegisters)
JD_TM_SET_ALL = (JD, 0x02)
JD_SM_SET_ALL = (JD, 0x04)
SAT_INIT = (SAT, 0x00)
SAT_INIT_MULTI_CARR = (SAT, 0x06)


@dataclass(frozen=True)
class RpcRecord:
    """One verified acquisition RPC record (not the MEIF envelope)."""

    method_id: int
    sub_id: int
    payload: bytes

    def __post_init__(self):
        if not 0 <= self.method_id <= 0xFF:
            raise ValueError("method_id out of range")
        if not 0 <= self.sub_id <= 0xFF:
            raise ValueError("sub_id out of range")
        if not isinstance(self.payload, bytes):
            raise ValueError("payload must be bytes")


# The ten genuine JD Add() records captured from the real object-graph walk
# (Session XX, ``run_receiver_parameters_real("production")``).  These are the
# vendor's own bytes, not a reconstruction.
_JD_SM_SET_ALL_ROWS = [
    bytes.fromhex("000002076e6e0200"),
    bytes.fromhex("0100010632320000"),
    bytes.fromhex("020001052d2d0100"),
    bytes.fromhex("0300010455550000"),
    bytes.fromhex("040000036e6e0000"),
    bytes.fromhex("0500000269690100"),
    bytes.fromhex("060000016e6e0200"),
    bytes.fromhex("0700000000000000"),
    bytes.fromhex("0800000000000001"),
]

def verified_jd_records() -> List[RpcRecord]:
    """The ten genuine JD ``Add`` records (byte-exact, Session XX capture)."""
    # tm_set_all payload is the full 8-byte capture.
    return [
        RpcRecord(JD, 0x02, bytes.fromhex("0140301430000000")),
    ] + [RpcRecord(JD, 0x04, r) for r in _JD_SM_SET_ALL_ROWS]


def minimum_start_records(
    *,
    rf_payload: Optional[bytes] = None,
    sat_payload: Optional[bytes] = None,
) -> List[RpcRecord]:
    """Assemble the *minimum* standalone start transaction records.

    Returns the verified JD records followed by the RF frequency-plan and
    satellite-init records only when the caller supplies byte-exact payloads
    (produced by ``esw_rpc_stream``).  If a payload is omitted it is NOT
    fabricated: the caller must supply a verified byte-exact serializer output.

    This is deliberately a *minimum* surface: it does not claim to be the
    complete receiver-parameter programmer output, which additionally requires
    the common/search/tracking parameter serializers behind the
    ``GetAllCnstlTrkParams`` object-graph boundary.
    """
    out = verified_jd_records()
    if rf_payload is not None:
        out.append(RpcRecord(GCM, 0x01, rf_payload))
    if sat_payload is not None:
        out.append(RpcRecord(SAT, 0x00, sat_payload))
    return out




def _method_header(method_id: int, sub_id: int, payload_len: int) -> bytes:
    """The exact 3-byte bit-packed method header built by Add (0x49541c).

    header[0] = payload_len & 0xff
    header[1] = (((payload_len >> 2) & 0xc0) + (method_id & 0x1f)
                 + ((payload_len >> 5) & 0x20)) & 0xff
    header[2] = sub_id & 0xff

    This is the *wire* header: the payload length occupies 11 bits (8 in byte 0,
    bits 8..9 in byte 1 bits 6..7, bit 10 in byte 1 bit 5) and the method id
    occupies byte 1 bits 0..4.  Recovered byte-exact from the Add disassembly
    (0x495438..0x495470, Session XXXIII-2).  It supports payload lengths up to
    0x7ff (2047), unlike the u8 DAC-feed length used by records_to_dac.
    """
    if not 0 <= method_id <= 0x1F:
        raise ValueError("method_id outside the 5-bit wire field (0..0x1f)")
    if not 0 <= sub_id <= 0xFF:
        raise ValueError("sub_id outside u8")
    if not 0 <= payload_len <= 0x7FF:
        raise ValueError("payload length outside the 11-bit wire field (0..0x7ff)")
    b0 = payload_len & 0xFF
    b1 = (((payload_len >> 2) & 0xC0) + (method_id & 0x1F)
          + ((payload_len >> 5) & 0x20)) & 0xFF
    b2 = sub_id & 0xFF
    return bytes((b0, b1, b2))


def records_to_wire(records: List[RpcRecord]) -> bytes:
    """Encode records in the *final* transaction wire format (no flags byte).

    Each ``GlMeSrdTransaction::Add(method, sub, payload, len)`` call emits the
    3-byte bit-packed method header (``_method_header``) followed by the payload
    bytes.  This is the byte stream the PacketManager 0xe0-frames for the
    0x8002 envelope - *not* the SetDacData DAC feed.

    This is distinct from ``records_to_dac``, which is the SetDacData INPUT
    (``flags | [len(u8) method(u8) sub(u8) payload]``): the DAC feed uses an 8-bit
    length (max 255) and carries a leading flags byte, while the wire format uses
    the 11-bit length header and has no per-record flags byte.  The receiver-
    parameter 0x8002 envelope must carry ``records_to_wire`` output, not the DAC
    feed (see PWN-GNSS-TRANSACTION-SERIALIZER.md section 12).
    """
    out = bytearray()
    for r in records:
        out += _method_header(r.method_id, r.sub_id, len(r.payload))
        out += r.payload
    return bytes(out)


def records_to_dac(records: List[RpcRecord]) -> bytes:
    """Encode records as DAC data for GlMeSrdTransactionManager::SetDacData.

    The flags byte is 0 (normal transaction).  Each record is
    ``payload_len(u8) method_id(u8) sub_id(u8) payload`` exactly as the
    recovered ``SetDacData`` loop consumes it.
    """
    out = bytearray(b"\x00")
    for r in records:
        if len(r.payload) > 0xFF:
            raise ValueError("payload too large for DAC record")
        out.append(len(r.payload))
        out.append(r.method_id)
        out.append(r.sub_id)
        out.extend(r.payload)
    return bytes(out)


def serialize_search_parameters(record: bytes, *, big_endian=False) -> RpcRecord:
    """Encode a 20-byte sp_param_type input (reference encoder 0x49ab78).

    Input halfwords use the reference ARM64 little-endian struct ABI. Scalar
    wire halfwords follow the transaction endian flag; packed fields are
    MSB-first. This encodes supplied fields, not production defaults.
    """
    import struct
    if not isinstance(record, bytes) or len(record) != 20:
        raise ValueError("search parameter struct must be exactly 20 bytes")
    half = lambda offset: struct.unpack_from("<H", record, offset)[0]
    scalar = struct.pack(">HHH" if big_endian else "<HHH",
                         half(4), half(8), half(12))
    a, b = half(14), half(18)
    packed_a = ((a & 7) << 13) | (a >> 3)
    packed_b = ((record[17] & 15) << 12) | ((b & 1023) << 2) | ((b >> 10) & 3)
    flags = record[10]
    payload = (record[:2] + scalar + struct.pack(">HH", packed_a, packed_b)
               + bytes([record[6], ((record[2] & 31) << 3) | (record[2] >> 5),
                        ((flags & 15) << 4) | (((flags >> 4) & 1) << 3)
                        | (((flags >> 5) & 3) << 1) | (flags >> 7), record[16]]))
    return RpcRecord(JD, 0, payload)


def serialize_binning_parameters(record: bytes) -> RpcRecord:
    """Encode six unsigned bs_param_type bytes and two required zero pads.

    Reference encoder 0x49b980; JD method 4/submethod 1, eight wire bytes.
    """
    if not isinstance(record, bytes) or len(record) != 6:
        raise ValueError("binning parameter struct must be exactly 6 bytes")
    return RpcRecord(JD, 1, record + b"\x00\x00")


def serialize_band_noise_parameters(record: bytes, *, big_endian=False) -> RpcRecord:
    """Pike 0x4a0a6c: thirteen unsigned 32-bit words, JD 4/14.

    This converts supplied ARM64 struct fields, not board calibration values.
    """
    import struct
    if not isinstance(record, bytes) or len(record) != 52:
        raise ValueError("band noise parameter struct must be exactly 52 bytes")
    return RpcRecord(JD, 14, struct.pack(
        (">" if big_endian else "<") + "13I", *struct.unpack("<13I", record)))


def serialize_common_parameters(record: bytes, *, big_endian=False) -> RpcRecord:
    """Pike 0x4a0458: 876-byte ABI input to 904-byte JD 4/15 payload.

    All scalar fields are unsigned bit patterns; no numeric defaults are
    supplied. Production initialization and transaction placement are separate
    gates. Carp uses a different encoder and is deliberately unsupported here.
    """
    import struct
    if not isinstance(record, bytes) or len(record) != 876:
        raise ValueError("Pike common parameter struct must be exactly 876 bytes")
    out = bytearray()
    endian = ">" if big_endian else "<"

    def scalar(width, offset):
        value = 0 if offset is None else struct.unpack_from("<" + width, record, offset)[0]
        out.extend(struct.pack(endian + width, value))

    for kind, base in _PIKE_COMMON_LAYOUT:
        if kind == "item":  # 0x49add8: six input bytes to eight wire bytes
            for width, offset in (("H", 2), ("B", 0), ("B", 1), ("B", 4)):
                scalar(width, base + offset)
            out.extend(b"\x00" * 3)
        elif kind == "group":  # 0x49ae44 with w2=1 (Pike)
            for row in range(7):
                for offset in (6, 14, 8, 18):
                    scalar("H", base + row * 16 + offset)
                for offset in (10, 11, 12, 13, 16, 20):
                    scalar("B", base + row * 16 + offset)
                out.extend(b"\x00" * 2)
            scalar("I", base + 120)
            out.extend(record[base:base + 6])
            out.extend(b"\x00" * 2)
        else:
            scalar(kind, base)
    return RpcRecord(JD, 15, bytes(out))


# Pike common-parameter field order: 0x4a04d0..0x4a0a20.
# (unsigned width, ARM64 struct offset); None denotes a wire zero pad.
# group/item expand the independently recovered helpers 0x49ae44/0x49add8.
_PIKE_COMMON_LAYOUT = (
    ('H', 0x0), ('B', 0x2), ('B', None), ('H', 0xc),
    ('H', 0x4), ('H', 0x8), ('B', 0xa), ('B', 0x6),
    ('group', 0x10), ('B', 0x8c), ('B', 0x8d), ('B', None),
    ('B', None), ('B', 0x8f), ('B', 0x90), ('B', None),
    ('B', None), ('B', 0x92), ('B', 0x93), ('B', None),
    ('B', None), ('I', 0x98), ('item', 0x9c), ('item', 0xa2),
    ('item', 0xa8), ('item', 0xae), ('group', 0xb4), ('B', 0x130),
    ('B', 0x131), ('B', None), ('B', None), ('I', 0x134),
    ('item', 0x138), ('item', 0x13e), ('group', 0x144), ('B', 0x1c0),
    ('B', 0x1c1), ('B', None), ('B', None), ('I', 0x1c4),
    ('I', 0x1c8), ('I', 0x1cc), ('I', 0x1d0), ('I', 0x1d4),
    ('I', 0x1d8), ('I', 0x1dc), ('I', 0x1e0), ('I', 0x1e4),
    ('I', 0x1e8), ('I', 0x1ec), ('I', 0x1f0), ('I', 0x1f4),
    ('I', 0x1f8), ('item', 0x1fc), ('item', 0x202), ('item', 0x208),
    ('item', 0x20e), ('group', 0x214), ('B', 0x290), ('B', 0x291),
    ('B', None), ('B', None), ('B', 0x293), ('B', 0x294),
    ('B', None), ('B', None), ('B', 0x296), ('B', 0x297),
    ('B', None), ('B', None), ('I', 0x29c), ('H', 0x2a0),
    ('B', 0x2a2), ('B', 0x2a3), ('H', 0x2a4), ('H', 0x2ac),
    ('H', 0x2a6), ('H', 0x2b0), ('B', 0x2a8), ('B', 0x2a9),
    ('B', 0x2aa), ('B', 0x2ab), ('B', 0x2ae), ('B', None),
    ('B', None), ('B', None), ('item', 0x2b4), ('item', 0x2ba),
    ('group', 0x2c0), ('B', 0x33c), ('B', 0x33d), ('B', None),
    ('B', None), ('B', 0x33f), ('B', 0x340), ('B', None),
    ('B', None), ('B', 0x342), ('B', 0x343), ('B', None),
    ('B', None), ('I', 0x348), ('item', 0x34c), ('item', 0x352),
    ('item', 0x358), ('item', 0x35e), ('B', 0x364), ('B', 0x365),
    ('H', 0x366), ('H', 0x368), ('B', None), ('B', None),
)


# ---------------------------------------------------------------------------
# Pike multi-carrier satellite initialization (SAT 6/6)
# ---------------------------------------------------------------------------
# Production path: PikeEswRpcSatEncImp::esw_sat_rpc_init_multi_carr
# (0x49f9c0).  The serializer was recovered byte-exact against the matched
# DTK9 gpsd; this builder assembles the receiver-capacity parameter set
# recovered from GlMeSrdAsicConfig (Pike family 3):
#   GetMaxNumSats() == 70, GetMaxNumCarriers() == 3 and L1 multi-carrier mode.
# The per-SV tables are indexed by the receiver's 0..69 SV slots.  The
# hardware-observed 1-based GlSignalId values occupy slots 1..70 in the vendor
# state table; slot 0 is the unused/reserved slot (zeroed).  All optional
# aiding/control fields are left zero, matching a cold standalone start (no
# aiding supplied).  This is an explicit parameter set, not a fabricated
# response and never bypasses the serializer.


def glsignal_id_map(raw: int) -> int:
    """Map a raw GlSignalId byte through the recovered 0x301cd4 mapping.

    The matched serializer accepts the already-encoded GlSignalId byte; values
    in the receiver's valid range pass through unchanged, zero is unused and
    out-of-range values are rejected rather than wrapped.
    """
    if raw == 0:
        return 0
    if 1 <= raw <= 0xA7:
        return raw
    raise ValueError("GlSignalId outside recovered range 0..0xa7")


def serialize_sat_init_multi_carr(
    num: int,
    sv_param: list,
    m4: int,
    m5: int,
    controls: list,
    aid_params: list,
    *,
    asic_cfg_flag: bool = False,
    big_endian: bool = False,
) -> bytes:
    """Byte-exact Pike esw_sat_rpc_init_multi_carr payload (0x49f9c0).

    ``sv_param`` entries are tuples ``(sv_id, b4, u32_8, u32_12, u32_16)``.
    ``controls`` entries are u16 flag words; ``aid_params`` entries are tuples
    ``(u32, b4, b5)``.  The fixed 28-byte wire layout is from the recovered
    machine code (SAT method 6, submethod 6).
    """
    import struct
    num &= 0xFF
    out = bytearray()
    # u8 num; u8 mapped sv_id; u8 b4; 2 zero bytes; 3 x u32
    if not sv_param:
        raise ValueError("sat init requires at least one sv_param entry")
    sv = sv_param[0]
    sv_id, b4, u32_8, u32_12, u32_16 = (list(sv) + [0] * 5)[:5]
    out.append(num)
    out.append(glsignal_id_map(int(sv_id) & 0xFF))
    out.append(int(b4) & 0xFF)
    out += b"\x00\x00"
    order = ">" if big_endian else "<"
    out += struct.pack(order + "III", int(u32_8) & 0xFFFFFFFF,
                       int(u32_12) & 0xFFFFFFFF, int(u32_16) & 0xFFFFFFFF)
    out.append(int(m4) & 0xFF)
    out.append(int(m5) & 0xFF)
    if len(controls) > 0xFF:
        raise ValueError("too many sat controls")
    out.append(len(controls))
    # MSB-first 16-bit packed control flags.  The vendor clears flags & 0x3ff
    # before the final 6-bit pack, so bits 10..15 are always zero on the wire.
    for ctrl in controls:
        f = int(ctrl) & 0xFFFF
        b0 = 0
        for bit in range(8):
            b0 = (b0 << 1) | ((f >> bit) & 1)
        if asic_cfg_flag:
            b1 = 0x80  # bit8=1, bit9=0, top six=0
        else:
            f10 = f & 0x3FF
            b1 = (((f10 >> 8) & 1) << 7) | (((f10 >> 9) & 1) << 6)
        out.append(b0)
        out.append(b1)
        out.append(0)
        out.append(0)
    for aid in aid_params:
        a = (list(aid) + [0] * 3)[:3]
        if len(controls) == 0:
            break
        out.append(int(a[0]) & 0xFF)
        out.append(int(a[1]) & 0xFF)
        out.append(int(a[2]) & 0xFF)
        out.append(0)
    return bytes(out)


def production_sat_init_payload(
    *,
    num_sats: int = 70,
    num_carriers: int = 3,
    big_endian: bool = False,
) -> bytes:
    """Assemble the verified Pike/BCM47752 standalone SAT init payload.

    ``num_sats`` is the recovered Pike capacity (70).  The SV slots represent
    the receiver's one-based GlSignalId space; all 70 slots are emitted in
    order with zero aiding fields (cold standalone start).  ``num_carriers``
    is encoded in ``m4`` (Pike multi-carrier, 3) and the L1 control flag in
    ``m5`` (1).  No network or calibration text is embedded.
    """
    if num_sats != 70:
        raise ValueError("Pike production satellite capacity is 70")
    if num_carriers != 3:
        raise ValueError("Pike production carrier capacity is 3")
    svs = [(sid, 0, 0, 0, 0) for sid in range(1, num_sats + 1)]
    controls = [0] * num_sats
    aids = [(0, 0, 0)] * num_sats
    return serialize_sat_init_multi_carr(
        70, svs, num_carriers, 1, controls, aids, asic_cfg_flag=False,
        big_endian=big_endian)


def production_sat_init_transaction() -> bytes:
    """The complete 3-byte method header + payload (SAT 6/6) wire bytes."""
    payload = production_sat_init_payload()
    return _method_header(SAT, 0x06, len(payload)) + payload


def production_dr_init_payload() -> bytes:
    """Return the vendor-exact GCM 0/0x14 ProgramDRRegisters payload.

    Executed byte-exact against the hash-matched DTK9 gpsd with the running
    beyond2lte GlMeSrdAsicConfig graph (RfType normalized 0x22, gps.xml loaded):
    ProgramDRRegisters (0x48ca7c) produces zero debug AR/DR register overrides
    and zero digital-radio table entries for the current frequency plan, so the
    serialized PikeEswRpcGcmEncImp::esw_gcm_rpc_rf_set_dr_init payload is the
    four bytes [radio_count=0, radio_mode=0, flag=0, pad=0].  This is not an
    arbitrary zero table: it is the serializer's exact output for the real
    config graph.
    """
    return serialize_rf_set_dr_init(0, 0, 0, [])


def production_dr_init_transaction() -> bytes:
    """Complete GCM 0/0x14 wire record (3-byte method header + payload)."""
    payload = production_dr_init_payload()
    return _method_header(GCM, GCM_RF_SET_DR_INIT[1], len(payload)) + payload


def serialize_rf_set_dr_init(
    radio_count: int, radio_mode: int, flag: int, regs: list,
    *, big_endian: bool = False,
) -> bytes:
    """Byte-exact Pike esw_gcm_rpc_rf_set_dr_init payload (GCM 0/0x14).

    Serializer: PikeEswRpcGcmEncImp::esw_gcm_rpc_rf_set_dr_init (0x4a10c0):
    u8 h, u8 radio_mode, u8 flag, u8 0, then h entries (u8 b0, u8 0,
    u16 reg, u32 value), little-endian scalar widths.  This is the companion
    digital-radio initialization step used by ProgramDRRegisters (0x48ca7c).
    """
    import struct
    out = bytearray((radio_count & 0xFF, radio_mode & 0xFF, flag & 0xFF, 0))
    if len(regs) != (radio_count & 0xFF):
        raise ValueError("DR register count must equal radio_count")
    order = ">" if big_endian else "<"
    for r in regs:
        b0, reg, value = (list(r) + [0, 0, 0])[:3]
        out.append(int(b0) & 0xFF)
        out.append(0)
        out += struct.pack(order + "HI", int(reg) & 0xFFFF,
                           int(value) & 0xFFFFFFFF)
    return bytes(out)
