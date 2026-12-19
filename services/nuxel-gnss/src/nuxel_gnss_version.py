"""DTK9 version request encoder and strict application field decoder.

Pure functions only. Reference qualification covers serialization, not live
receiver state, transport synchronization, lease ownership or correlation.
"""
import struct
from dataclasses import dataclass
from nuxel_bbd_tl import build_frame, build_rpc_packet, crc8_packet, FLAG_RELIABLE_PACKET


def _sequence(value, maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError('invalid sequence')
    return value


def version_meif(packet_sequence, meif_sequence):
    """Version method through SRD and MEIF; inputs are pre-send counters.

    Oracle: gpsd 0x498d70 -> real Add/Complete -> 0x494a6c -> 0x483540
    -> 0x48637c. Only get_version is supported by this encoder.
    """
    _sequence(packet_sequence, 255)
    _sequence(meif_sequence, 65535)
    body = bytes([packet_sequence, 0, 0, 0, 0])
    body += bytes([crc8_packet(body)])
    escaped = b''.join({0xe0: b'\xe0\x02', 0x11: b'\xe0\x03',
                        0x13: b'\xe0\x04'}.get(b, bytes([b])) for b in body)
    packet = b'\xe0\x00' + escaped + b'\xe0\x01'
    next_meif = (meif_sequence & 0xff00) | ((meif_sequence + 1) & 255)
    length = (len(packet) + 9) & ~1
    envelope = struct.pack('<HHHH', 0x8002, length, next_meif, len(packet)) + packet
    envelope = envelope.ljust(length, b'\0')
    envelope += struct.pack('<H', sum(envelope) & 65535)
    return b'\xa5\x93' + envelope.replace(b'\xa5', b'\xa5\xa5') + b'\xa5\x68'


def version_request(packet_sequence, meif_sequence, tl_sequence, reliable_sequence):
    """Full reliable RPC-30 request; caller must own synchronized transport.

    Oracle: lhd RpcTxNavigationEncoder::Data (0x3dbd4), reliable transaction
    (0x3ed54), RpcEngine Add/Complete, TransportLayer emission (0x3f3d8).
    """
    _sequence(tl_sequence, 255)
    _sequence(reliable_sequence, 255)
    meif = version_meif(packet_sequence, meif_sequence)
    record = build_rpc_packet(30, struct.pack('<H', len(meif)) + meif)
    return build_frame(tl_sequence, record, FLAG_RELIABLE_PACKET,
                       {FLAG_RELIABLE_PACKET: reliable_sequence})


@dataclass(frozen=True)
class VersionFields:
    flags: int
    interface_version: int
    version_byte: int
    image_version: int


def decode_version_fields(method_id, sub_id, payload):
    """Strict seven-byte application record, after outer integrity checks.

    Pike ParseMethod(0x10,2) at 0x4a2768 reads u8/u8/u8/u32 and invokes
    Misc listener slot +32. AsicInit writes argument 2 to config+21;
    GetIfcVersion (0x4ae4c0) confirms its meaning. No request ID is present
    in these fields. A decoded record alone does not establish correlation.
    """
    if (method_id, sub_id) != (0x10, 2):
        raise ValueError('not a version response method')
    if not isinstance(payload, bytes) or len(payload) != 7:
        raise ValueError('version fields require exactly seven bytes')
    return VersionFields(*struct.unpack('<BBBI', payload))
