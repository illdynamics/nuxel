"""Offline structural reader for normal MEIF 0x000b messages.

Input is one already-separated MEIF payload, NOT AP framing or BBD transport.
The vendor handler's offsets are verified; clock/ambiguity/validity semantics
are not. Never construct solver observations from these diagnostic records.
"""
from dataclasses import dataclass
import struct
from typing import Tuple


class MeasurementLayoutError(ValueError):
    """Truncated, unsupported or structurally inconsistent message."""


@dataclass(frozen=True)
class RawSatellite:
    wire_id: int
    flags: int
    power_raw: int
    time_integer: int
    time_fraction: int
    uncertainty_raw: int
    count_raw: int
    field_18_signed: int
    field_1c_signed: int
    field_20_raw: int
    field_22_raw: int
    field_26_raw: int

    @property
    def constellation_selector(self):
        return self.wire_id >> 13

    @property
    def time_quantity_s(self):
        # Both words are unsigned (UCVTF); no resolved GPS epoch is implied.
        return (self.time_integer + self.time_fraction * 2.0**-32) / 1000.0


@dataclass(frozen=True)
class RawBlock:
    block_type: int
    wire_bytes: bytes
    satellites: Tuple[RawSatellite, ...] = ()


@dataclass(frozen=True)
class RawMeasurementMessage:
    declared_length: int
    sequence: int
    completion_word: int
    receiver_time_raw: int
    blocks: Tuple[RawBlock, ...]


def _u16(data, offset):
    return struct.unpack_from("<H", data, offset)[0]


def decode_measurement_payload(payload: bytes) -> RawMeasurementMessage:
    """Parse only the recovered structure; do not infer fix validity.

    The caller must provide an isolated payload of exact physical length.
    Preserve the outer declared-length word for comparison with real captures;
    its convention (including any trailer) is not established by this handler.
    Reject trailing bytes rather than guessing padding or another message.
    """
    if not isinstance(payload, bytes) or not 20 <= len(payload) <= 65535:
        raise MeasurementLayoutError("invalid payload type or length")
    if _u16(payload, 0) != 0x000b:
        raise MeasurementLayoutError("not a normal measurement message")
    count = _u16(payload, 16)
    if count > (len(payload) - 20) // 4:
        raise MeasurementLayoutError("impossible block count")
    pos = 20
    blocks = []
    total_sv = 0
    for _ in range(count):
        if len(payload) - pos < 4:
            raise MeasurementLayoutError("truncated block header")
        kind, size = struct.unpack_from("<HH", payload, pos)
        minimum = {0x2001: 10, 0x2002: 18, 0x2003: 8}.get(kind)
        if minimum is None or size < minimum or size > len(payload) - pos:
            raise MeasurementLayoutError("unknown, short or overrun block")
        block = payload[pos:pos + size]
        sats = []
        if kind == 0x2003:
            n = _u16(block, 6)
            total_sv += n
            if total_sv > 48 or 8 + n * 40 > size:
                raise MeasurementLayoutError("satellite count exceeds block or diagnostic bound")
            for i in range(n):
                base = 8 + i * 40
                sats.append(RawSatellite(
                    _u16(block, base),
                    struct.unpack_from("<I", block, base + 4)[0],
                    struct.unpack_from("<h", block, base + 10)[0],
                    *struct.unpack_from("<II", block, base + 12),
                    _u16(block, base + 20), _u16(block, base + 22),
                    *struct.unpack_from("<ii", block, base + 24),
                    _u16(block, base + 32), _u16(block, base + 34),
                    _u16(block, base + 38)))
        blocks.append(RawBlock(kind, block, tuple(sats)))
        pos += size
    if pos != len(payload):
        raise MeasurementLayoutError("unaccounted trailing bytes")
    return RawMeasurementMessage(_u16(payload, 2), payload[4],
                                 _u16(payload, 6),
                                 struct.unpack_from("<I", payload, 8)[0],
                                 tuple(blocks))
