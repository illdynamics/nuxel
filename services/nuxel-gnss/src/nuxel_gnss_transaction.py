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
    gcm_rf_set_frequency_plan (method 0x00, sub 0x01)
    esw_sat_rpc_init         (method 0x06, sub 0x00)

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

GCM_RF_SET_FREQUENCY_PLAN = (GCM, 0x01)
JD_TM_SET_ALL = (JD, 0x02)
JD_SM_SET_ALL = (JD, 0x04)
SAT_INIT = (SAT, 0x00)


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
