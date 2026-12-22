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
    # Matched PacketManager normal-transaction body: one-byte sequence,
    # StartPacket's zero state byte, the 3-byte empty-Add wire (00 00 00), and
    # CRC8.  This coincidentally equals six zero bytes at sequence 0.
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


# ---------------------------------------------------------------------------
# Firmware GetVersion (RPC-0 -> RPC-3) — the genuine runtime version envelope.
#
# This is the CORRECT BCM47752 firmware version query, distinct from the GNSS
# application ``gcm_get_version`` (RPC-30, family 0x00 sub 0x00) above.  The
# latter requires the GNSS core to be booted (GPSD:CORE_ON + GNSS firmware
# download) and is used for acquisition; the former is answered by the
# sensor-hub firmware and is the "genuine version response" the transport
# milestone requires.
#
# Recovered from the matched lhd/gpsd (see nuxel_bbd_flash.c) and captured
# GENUINELY on the BCM47752 in this session (hardware, correlated via sync
# token + reliable ACK):
#
#   request : reliable TL packet, RPC id 0, EMPTY body
#             (autobaud 32 x 0x80 + internal sync {0x00,token} first)
#   response: RPC id 3, payload = 3 x LE32
#             ROM  phase: b0 75 47 00 7c 52 04 00 00 00 00 00
#                         w0=0x004775b0 w1=0x0004527c w2=0x00000000
#             app  phase: b0 75 47 00 1f 43 06 00 00 00 00 00
#                         w0=0x004775b0 w1=0x0006431f w2=0x00000000
# ---------------------------------------------------------------------------

RPC_GET_VERSION = 0           # firmware GetVersion request (empty body)
RPC_GET_VERSION_RESPONSE = 3  # firmware GetVersion response (3 x LE32)

EXPECTED_ASIC_VERSION = 0x004775B0


def firmware_get_version_request(tl_sequence, reliable_sequence):
    """Build the reliable RPC-0 GetVersion request (autobaud+sync preceded)."""
    _sequence(tl_sequence, 255)
    _sequence(reliable_sequence, 255)
    record = build_rpc_packet(RPC_GET_VERSION, b"")
    return build_frame(tl_sequence, record, FLAG_RELIABLE_PACKET,
                       {FLAG_RELIABLE_PACKET: reliable_sequence})


@dataclass(frozen=True)
class FirmwareVersion:
    """A genuine BCM47752 firmware GetVersion response (RPC id 3).

    ``asic`` is the ASIC word (0x004775b0 for the BCM47752), ``image`` is the
    firmware/ROM image version word, and ``original`` is the reserved word.
    """

    asic: int
    image: int
    original: int


def decode_firmware_version(rpc_id, payload):
    """Decode an RPC-3 GetVersion response payload (3 x LE32), fail closed.

    Strict: only RPC id 3 with an exactly-12-byte payload is a valid version
    response.  Anything else raises ValueError; a decoded record alone does not
    establish correlation (the transport supplies that via sync + reliable ACK).
    """
    if rpc_id != RPC_GET_VERSION_RESPONSE:
        raise ValueError("not a firmware GetVersion response")
    if not isinstance(payload, bytes) or len(payload) != 12:
        raise ValueError("GetVersion response requires exactly 12 bytes")
    w0, w1, w2 = struct.unpack("<III", payload)
    return FirmwareVersion(asic=w0, image=w1, original=w2)
