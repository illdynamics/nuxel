#!/usr/bin/env python3
"""Bounds-checked decoder for the Broadcom MEIF compact measurement stream.

This module implements the wire contract recovered through *actual*
disassembly of the vendor ``gpsd`` (SHA-256 50244738…) for the
G975FXXS9DTK9 BCM4775x StarFlagtail GLL release.  Nothing here is derived
from printf strings or symbol names alone: each field width, bit order,
scaling constant and dispatch target was read from the
``GlMeMeifCodec::meif_proprietary_compactmeas`` (0x486ca4) and
``GlPeBatchMgr::DecodeGnssBlob`` (0x3ce990) machine code.

This module only *decodes* bytes; it never touches hardware. It expects an
already type-demultiplexed, integrity-checked 0x8001 envelope; header bytes 0..5
are opaque. It does NOT validate the full outer wire protocol or produce
navigation-ready observations or fixes. A phase delta or 17-bit residual
is not an absolute pseudorange; do not feed it directly to a solver.

Reference (all addresses are virtual addresses in the matched gpsd):

* ``GlMeMeifCodec::SetInputPacket``              0x486584
* ``meif_proprietary_compactmeas`` (0x8001)      0x486ca4
* ``GlPosEng::SetBlobData`` (listener slot +0x18) 0x3e3734
* ``GlPeBatchMgr::ProcessBlobData``              0x3ce60c
* ``GlPeBatchMgr::DecodeGnssBlob``               0x3ce990
* ``GlBitBuffer::GetU`` (LSB-first)              0x34af48
* ``GlBitBuffer::GetS`` (LSB-first signed)       0x34af00
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Scaling constants (verified from the .rodata immediates read by the codec)
# ---------------------------------------------------------------------------
SPEED_OF_LIGHT_M_S = 299792448.0       # s3  @ 0xe471c  (c, m/s)
MS_TO_S = 1000.0                       # d2  @ 0xe3210
NS_TO_HZ = 1e9                         # d12 @ 0xe2a98
PR_UNITS_PER_S = 1e10                  # s14 @ 0xe4584  (pseudorange LSB = 0.1 ns)
UNCERTAINTY_SENTINEL = 0.001           # s13 @ 0xe46dc; q=31
SEC_PER_FIELD_LSB = 1e-9               # s15 @ 0xe4408  (1 ns LSB for last field)

# MEIF_BATCH_BLOB_TYPE enum (3-bit value in the compact-measurement envelope)
BLOB_GNSS_MEAS = 0x0
BLOB_WIFI_MEAS = 0x1
BLOB_NO_MOTION_MEAS = 0x2
BLOB_POSITION = 0x3
BLOB_EMPTY_MEAS = 0x4
BLOB_SENSOR_MEAS = 0x5
BLOB_HOST_MCU_TIME_DELTA = 0x6

BATCH_BLOB_TYPE_NAMES = {
    BLOB_GNSS_MEAS: "BLOB_GNSS_MEAS",
    BLOB_WIFI_MEAS: "BLOB_WIFI_MEAS",
    BLOB_NO_MOTION_MEAS: "BLOB_NO_MOTION_MEAS",
    BLOB_POSITION: "BLOB_POSITION",
    BLOB_EMPTY_MEAS: "BLOB_EMPTY_MEAS",
    BLOB_SENSOR_MEAS: "BLOB_SENSOR_MEAS",
    BLOB_HOST_MCU_TIME_DELTA: "BLOB_HOST_MCU_TIME_DELTA",
}

# MEIF_MEASUREMENT_BATCHING_REASON enum (4-bit value; <12 is valid)
BATCH_REASON_HOST_REQUESTED = 0x0
BATCH_REASON_NUM_REQUESTED = 0x1
BATCH_REASON_BUFFER_FULL = 0x2
BATCH_REASON_GEOFENCE_EVENT = 0x3
BATCH_REASON_SENSOR_DATA_PREBATCHING = 0x4
BATCH_REASON_REPORT_ON_LOCATION_FIX = 0x5
BATCH_REASON_REPORT_ON_DISTANCE = 0x6
BATCH_REASON_REPORT_INDOOR_DETECTED = 0x7
BATCH_REASON_REPORT_LOST_FIX = 0x8
BATCH_REASON_REPORT_FIRST_FIX = 0x9
BATCH_REASON_GEOFENCE_INDOOR_DETECTED = 0xA
BATCH_REASON_BUFFER_FULL_CHIP_FLUSH = 0xB
BATCH_REASON_INVALID = 0xC

BATCH_REASON_NAMES = {
    BATCH_REASON_HOST_REQUESTED: "BATCH_REASON_HOST_REQUESTED",
    BATCH_REASON_NUM_REQUESTED: "BATCH_REASON_NUM_REQUESTED",
    BATCH_REASON_BUFFER_FULL: "BATCH_REASON_BUFFER_FULL",
    BATCH_REASON_GEOFENCE_EVENT: "BATCH_REASON_GEOFENCE_EVENT",
    BATCH_REASON_SENSOR_DATA_PREBATCHING: "BATCH_REASON_SENSOR_DATA_PREBATCHING",
    BATCH_REASON_REPORT_ON_LOCATION_FIX: "BATCH_REASON_REPORT_ON_LOCATION_FIX",
    BATCH_REASON_REPORT_ON_DISTANCE: "BATCH_REASON_REPORT_ON_DISTANCE",
    BATCH_REASON_REPORT_INDOOR_DETECTED: "BATCH_REASON_REPORT_INDOOR_DETECTED",
    BATCH_REASON_REPORT_LOST_FIX: "BATCH_REASON_REPORT_LOST_FIX",
    BATCH_REASON_REPORT_FIRST_FIX: "BATCH_REASON_REPORT_FIRST_FIX",
    BATCH_REASON_GEOFENCE_INDOOR_DETECTED: "BATCH_REASON_GEOFENCE_INDOOR_DETECTED",
    BATCH_REASON_BUFFER_FULL_CHIP_FLUSH: "BATCH_REASON_BUFFER_FULL_CHIP_FLUSH",
    BATCH_REASON_INVALID: "BATCH_REASON_INVALID",
}

# MEIF message id 0x8001 = raw compact measurement envelope
MEIF_MSG_PROPRIETARY_COMPACTMEAS = 0x8001

# 0x8001 envelope layout (from meif_proprietary_compactmeas at 0x486ca4):
#   bytes 0..5   header (opaque in this decoder; msg id lives elsewhere)
#   bytes 6..7   LE16 declared payload length (ldrh [x1,#6])
#   bytes 8..    payload (bit-packed; __memcpy_chk bound is 0x74/116 = capacity)
ENVELOPE_HEADER = 8
DECLARED_LENGTH_OFFSET = 6
PAYLOAD_OFFSET = 8
MAX_PAYLOAD_CAPACITY = 0x74  # 116 bytes: destination capacity, NOT a fixed length


class MeifDecodeError(ValueError):
    """Raised when the envelope or bit payload is malformed or truncated."""


class BitBuffer:
    """LSB-first bit reader, semantically matched to ``GlBitBuffer::GetU``.

    The vendor word is u32 little-endian; bits are consumed least-significant
    bit first across the concatenated 32-bit words (verified against
    0x34af48 which does ``word >> (bitpos & 31)`` style extraction).
    """

    def __init__(self, data: bytes, max_bits: Optional[int] = None):
        self.data = data
        # Convert to an array of little-endian u32 words, zero-padded so an
        # over-read raises a clean error instead of touching out-of-range.
        nwords = (len(data) + 3) // 4
        self.words = list(struct.unpack("<%dI" % nwords, data.ljust(nwords * 4, b"\0")))
        if max_bits is not None and (type(max_bits) is not int or not 0 <= max_bits <= len(data) * 8):
            raise MeifDecodeError("max_bits exceeds actual buffer or is invalid")
        self.bit_len = max_bits if max_bits is not None else len(data) * 8
        self.bit_pos = 0

    def bits_remaining(self) -> int:
        return self.bit_len - self.bit_pos

    def get_u(self, width: int) -> int:
        """Read ``width`` (0..32) bits LSB-first; raise on bounds violation."""
        if width < 0 or width > 32:
            raise MeifDecodeError("GetU width %d out of range" % width)
        if width == 0:
            return 0
        if self.bit_pos + width > self.bit_len:
            raise MeifDecodeError(
                "GetU overrun: need %d bits at offset %d, only %d left"
                % (width, self.bit_pos, self.bit_len - self.bit_pos))
        result = 0
        pos = self.bit_pos
        # LSB-first: emulate the vendor's word >> (pos&31) extraction.
        bit_index = pos
        for i in range(width):
            word_index = bit_index >> 5
            bit_in_word = bit_index & 31
            bit = (self.words[word_index] >> bit_in_word) & 1
            result |= bit << i
            bit_index += 1
        self.bit_pos += width
        return result

    def get_s(self, width: int) -> int:
        """Read width bits and sign-extend (two's complement), like GetS."""
        val = self.get_u(width)
        if width == 0:
            return 0
        # sign bit is the most significant of the just-read bits
        sign = 1 << (width - 1)
        if val & sign:
            val -= (1 << width)
        return val


@dataclass(frozen=True)
class MeifPositionPrefix:
    """Partial diagnostic structure; NEVER a position solution.

    Widths and order are from DecodePositionBlob (0x3cf148..0x3cf1cc).
    Coordinate transforms, leading field semantics, mode, validity, time,
    accuracy and the producer are not established. Do not expose to apps.
    """
    header_raw_16: int
    coordinate_words: Tuple[int, int, int]
    selector_raw_2: int
    remaining_bits: int


@dataclass
class MeifCompactMeasurement:
    """Decoded 0x8001 compact measurement envelope."""
    message_id: int = MEIF_MSG_PROPRIETARY_COMPACTMEAS
    declared_length: int = 0
    payload: bytes = field(default_factory=bytes)
    batching_reason: int = BATCH_REASON_INVALID
    batching_reason_name: str = "BATCH_REASON_INVALID"
    count: int = 0
    blob_type: int = 0
    blob_type_name: str = "UNKNOWN"
    # GNSS measurement blob fields (when blob_type == BLOB_GNSS_MEAS)
    num_satellites: int = 0
    ref_time_ms: int = 0          # 32-bit reference/batch time (raw, ms scale)
    epoch_field_30: int = 0       # 30-bit field / 1000 -> seconds (epoch base)
    epoch_field_27: int = 0       # 27-bit field / 1000 -> seconds (epoch base)
    satellites: List[dict] = field(default_factory=list)
    position_prefix: Optional[MeifPositionPrefix] = None

    def is_gnss_meas(self) -> bool:
        return self.blob_type == BLOB_GNSS_MEAS and self.batching_reason < BATCH_REASON_INVALID


@dataclass
class MeifSatellite:
    """One DecodeGnssBlob per-satellite record (recovered field set)."""
    sv_id: int = 0                        # mapped SV id (post +1 / +0x33 mapping)
    raw_sv_code: int = 0                  # the raw 6-bit code before mapping
    meas_flags: int = 0                   # 6-bit measurement flags word
    cn0_dbhz: float = 0.0                 # signal strength (GetU(x) * 2.0)
    code_phase_delta: float = 0.0         # 24-bit signed, *3 /1e9 (+epoch base)
    doppler_or_phase2: float = 0.0        # second 24-bit signed, *3 /1e9
    uncertainty_raw: int = 0             # 5-bit quality/uncertainty code
    uncertainty_scaled: float = 0.0       # vendor numeric transform, not validated accuracy
    phase_raw_24: Optional[int] = None   # absent for SVs outside both branches
    pseudorange_raw_17: int = 0           # signed residual; NOT absolute pseudorange
    last_field_raw: int = 0
    pseudorange_units: float = 0.0        # 17-bit signed /1e10
    last_field_scaled: float = 0.0        # (4-bit +1) * 1e-9


def decode_sv_id(raw: int) -> int:
    """Mirror the SV-id mapping in DecodeGnssBlob (0x3ceac8..0x3ceae4).

    If bit5 (0x20) is set the value is a constellation-encoded id:
    ``(raw & 0x1f) + 0x33``; otherwise ``raw + 1``.
    """
    if raw & 0x20:
        return (raw & 0x1F) + 0x33
    return raw + 1


def decode_gnss_blob(buf: BitBuffer) -> Tuple[int, int, int, int, List[MeifSatellite]]:
    """Decode a BLOB_GNSS_MEAS payload faithfully to DecodeGnssBlob (0x3ce990).

    Header (read once):
        GetU(4)   num_satellites
        GetU(32)  reference/batch time (ms-scale, raw)
        GetU(30)  epoch field A (raw; /1000 -> seconds in codec)
        GetU(27)  epoch field B (raw; /1000 -> seconds in codec)

    Per-satellite loop (bit order LSB-first, one pass through the SV code):
        GetU(6)   raw SV code  -> mapped sv_id (decode_sv_id)
        GetU(6)   measurement flags (raw 6-bit)
        GetU(5)   CN0 (raw; *2.0 -> dBHz-ish float)
        if sv_id in 1..32:      GetS(24) code-phase/doppler (+epoch base)
        elif sv_id in 52..65:   GetS(24) alternate phase/doppler
        GetU(5)   uncertainty/quality (raw)
        GetS(17)  pseudorange (raw; /1e10)
        GetU(4)   last field (raw; (v+1) * 1e-9)

    The two 24-bit signed reads are *mutually exclusive* constellation paths
    (verified from the two b.hi guarded blocks at 0x3cebb4 and 0x3cec08).
    """
    num_sv = buf.get_u(4)
    t32 = 0
    t30 = 0
    t27 = 0
    sats: List[MeifSatellite] = []
    # Vendor reads all four fields before the zero-SV branch (0x3cea5c).
    t32 = buf.get_u(32)
    t30 = buf.get_u(30)
    t27 = buf.get_u(27)
    for _ in range(num_sv):
        sat = MeifSatellite()
        raw_sv = buf.get_u(6)
        sat.raw_sv_code = raw_sv
        sat.sv_id = decode_sv_id(raw_sv)
        sat.meas_flags = buf.get_u(6)
        cn0_raw = buf.get_u(5)
        sat.cn0_dbhz = float(cn0_raw) * 2.0
        sv = sat.sv_id
        if 1 <= sv <= 0x20:           # GPS range (sv-1 <= 0x1f)
            v = buf.get_s(24)
            sat.phase_raw_24 = v
            sat.code_phase_delta = (float(v) * 3.0) / NS_TO_HZ
        elif 0x34 <= sv <= 0x41:      # 52..65 (sv-0x34 <= 0xd)
            v = buf.get_s(24)
            sat.phase_raw_24 = v
            sat.doppler_or_phase2 = (float(v) * 3.0) / NS_TO_HZ
        q = buf.get_u(5)
        sat.uncertainty_raw = q
        # 0x3cec7c..0x3cecb0: 31 -> 0.001; 0..15 -> 3*q/c;
        # 16..30 -> 20*(q-13)/c. Physical semantics remain unverified.
        sat.uncertainty_scaled = (UNCERTAINTY_SENTINEL if q == 31 else
                                  (3*q if q < 16 else 20*(q-13)) / SPEED_OF_LIGHT_M_S)
        sat.pseudorange_raw_17 = buf.get_s(17)
        sat.pseudorange_units = float(sat.pseudorange_raw_17) / PR_UNITS_PER_S
        sat.last_field_raw = buf.get_u(4)
        sat.last_field_scaled = (float(sat.last_field_raw) + 1.0) * SEC_PER_FIELD_LSB
        sats.append(sat)
    return num_sv, t32, t30, t27, sats


def decode_compactmeas(packet: bytes) -> MeifCompactMeasurement:
    """Decode a single 0x8001 compact measurement envelope.

    ``packet`` is the full envelope starting at byte 0 (the packet header).
    """
    if len(packet) < PAYLOAD_OFFSET:
        raise MeifDecodeError(
            "compact-measurement packet too short: %d < %d bytes"
            % (len(packet), PAYLOAD_OFFSET))
    declared = struct.unpack_from("<H", packet, DECLARED_LENGTH_OFFSET)[0]
    if declared > MAX_PAYLOAD_CAPACITY:
        raise MeifDecodeError(
            "declared payload length %d exceeds capacity %d"
            % (declared, MAX_PAYLOAD_CAPACITY))
    if len(packet) < PAYLOAD_OFFSET + declared:
        raise MeifDecodeError(
            "declared payload length %d exceeds available %d bytes"
            % (declared, len(packet) - PAYLOAD_OFFSET))
    if len(packet) != PAYLOAD_OFFSET + declared:
        raise MeifDecodeError("expected exactly one envelope; trailing bytes")
    payload = packet[PAYLOAD_OFFSET:PAYLOAD_OFFSET + declared]
    if declared == 0:
        raise MeifDecodeError("empty compact-measurement payload")

    buf = BitBuffer(payload, max_bits=declared * 8)
    # Envelope prefix read by meif_proprietary_compactmeas:
    #   GetU(4) batching reason (compared <12), GetU(16) count, GetU(3) blob type
    reason = buf.get_u(4)
    count = buf.get_u(16)
    blob_type = buf.get_u(3)

    out = MeifCompactMeasurement(
        declared_length=declared,
        payload=payload,
        batching_reason=reason,
        batching_reason_name=BATCH_REASON_NAMES.get(reason, "UNKNOWN"),
        count=count,
        blob_type=blob_type,
        blob_type_name=BATCH_BLOB_TYPE_NAMES.get(blob_type, "UNKNOWN"),
    )

    # Preserve invalid-reason diagnostics, but never decode them as observations.
    if out.is_gnss_meas():
        (out.num_satellites, out.ref_time_ms, out.epoch_field_30,
         out.epoch_field_27, sats) = decode_gnss_blob(buf)
        out.satellites = [vars(s) for s in sats]
    elif (out.batching_reason < BATCH_REASON_INVALID and
          out.blob_type == BLOB_POSITION):
        # The remaining branch-dependent payload is deliberately opaque.
        # Nothing in this partial parser establishes a usable fix.
        header = buf.get_u(16)
        coords = (buf.get_u(32), buf.get_u(32), buf.get_u(32))
        selector = buf.get_u(2)
        out.position_prefix = MeifPositionPrefix(
            header, coords, selector, buf.bits_remaining())
    return out


def encode_envelope(reason, count, blob_type, gnss_header, sats):
    """Deterministic encoder used only by offline regression fixtures.

    This is the inverse of :func:`decode_compactmeas` and exists solely so
    tests can build valid synthetic vectors. It is never used in production
    (production bytes come from the receiver).
    """
    class BitWriter:
        def __init__(self):
            self.words = []
            self.cur = 0
            self.used = 0

        def put(self, value, width):
            value &= (1 << width) - 1 if width else 0
            for i in range(width):
                bit = (value >> i) & 1
                self.cur |= bit << self.used
                self.used += 1
                if self.used == 32:
                    self.words.append(self.cur)
                    self.cur = 0
                    self.used = 0

        def finish(self):
            if self.used:
                self.words.append(self.cur)
            return b"".join(struct.pack("<I", word) for word in self.words)

    w = BitWriter()
    w.put(reason, 4)
    w.put(count, 16)
    w.put(blob_type, 3)
    if blob_type == BLOB_GNSS_MEAS:
        num_sv, t32, t30, t27 = gnss_header
        w.put(num_sv, 4)
        w.put(t32, 32)
        w.put(t30, 30)
        w.put(t27, 27)
        for s in sats:
            w.put(s["raw_sv_code"], 6)
            w.put(s["meas_flags"], 6)
            w.put(s.get("cn0_raw", 0), 5)
            # faithful to the mutually-exclusive constellation paths
            sv = decode_sv_id(s["raw_sv_code"])
            if 1 <= sv <= 0x20:
                w.put(s.get("code_phase", 0), 24)
            elif 0x34 <= sv <= 0x41:
                w.put(s.get("phase2", 0), 24)
            w.put(s["uncertainty"], 5)
            w.put(s["pseudorange"], 17)
            w.put(s["last_field"], 4)
    payload = w.finish()
    declared = len(payload)
    # Envelope: 6 bytes opaque header (zeros for fixtures), LE16 length, payload.
    return b"\x00" * DECLARED_LENGTH_OFFSET + struct.pack("<H", declared) + payload


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        sys.stderr.write("usage: meif_codec.py <hex-packet>\n"
                         "Decode one 0x8001 MEIF compact-measurement "
                         "envelope.\n")
        sys.exit(2 if len(sys.argv) != 2 else 0)
    try:
        raw = bytes.fromhex(sys.argv[1])
    except ValueError as exc:
        sys.stderr.write("invalid hex: %s\n" % exc)
        sys.exit(2)
    try:
        result = decode_compactmeas(raw)
    except MeifDecodeError as exc:
        sys.stderr.write("invalid MEIF envelope: %s\n" % exc)
        sys.exit(2)
    print(result)
