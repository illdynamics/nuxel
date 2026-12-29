"""Production MEIF 0x8002 initialization envelope (receiver-parameter/ASIC-data).

This module produces the *complete* three-layer MEIF envelope for arbitrary
ESW RPC initialization records (receiver-parameter DAC records, multi-carrier
RF frequency plan and satellite-init), so the receiver-parameter programmer
output can be delivered through the same verified transport path that the
get_version request uses.

It is offline/hardware-denied: producing bytes never transmits.

Three layers (all byte-exact verified against the hash-matched DTK9 gpsd):

  1. INNER   GlMeSrdPacketManager 0xe0-framed packet
             ``e0 00 | escaped(body) | e0 01``
             0xe0 escape: 0xe0->e0 02, 0x11->e0 03, 0x13->e0 04
             body = packet_seq(u8) + element_type(u8, 0x01 for
             SendReliableElement) + element_id(u8) + payload + crc8(body)
  2. MIDDLE  GlMeMeifCodec::EncodeData 0x8002 envelope (0x48637c)
             +0 u16 0x8002 | +2 u16 total_len | +4 u16 next_meif | +6 u16 declared
             +8 payload | +8+len u16 checksum (byte-sum)
  3. OUTER   GlMeMeifCodec::WrapPacketAndSend 0x93a5 framing (0x485b08)
             ``a5 93 | 0xa5 byte-stuffed | a5 68``

The get_version path (nuxel_gnss_version.version_meif) is the reference oracle
for layers 1..3 with the 5-byte version body.  This module generalises the
same envelope to the receiver-parameter body while reusing the exact
byte-sum/CRC/escaping/sequence semantics already proven there.

The RPC-30 TL reliable wrapping (layer 4, out of scope here) is produced by
nuxel_gnss_transport / nuxel_bbd_tl.build_frame exactly as for get_version.
"""
from __future__ import annotations

import struct

from nuxel_bbd_tl import crc8_packet

# Inner-packet escape markers (GlMeSrdPacketManager, 0x4969c8 / 0x496a98).
INNER_SOP = b"\xe0\x00"      # packet start marker (0xe0 0x00)
INNER_EOP = b"\xe0\x01"      # packet end marker   (0xe0 0x01)
INNER_ESCAPE = 0xE0
INNER_ESC_ESCAPE = 0x02       # 0xe0        -> e0 02
INNER_ESC_STATE_A = 0x03      # state byte  -> e0 03  (0x11 for the MEIF path)
INNER_ESC_STATE_B = 0x04      # state byte  -> e0 04  (0x13 for the MEIF path)
INNER_STATE_A = 0x11          # XON (escaped as e0 03)
INNER_STATE_B = 0x13          # XOFF (escaped as e0 04)

# 0x8002 envelope constants (GlMeMeifCodec::EncodeData 0x48637c).
ENVELOPE_0x8002 = 0x8002
MAX_ENVELOPE_PAYLOAD = 0x800


def _escape_inner(body: bytes) -> bytes:
    """Apply the GlMeSrdPacketManager 0xe0 byte-stuffing to a packet body.

    Identical escape table to version_meif: 0xe0 -> e0 02, 0x11 -> e0 03,
    0x13 -> e0 04.
    """
    out = bytearray()
    for b in body:
        if b == INNER_ESCAPE:
            out += bytes((INNER_ESCAPE, INNER_ESC_ESCAPE))
        elif b == INNER_STATE_A:
            out += bytes((INNER_ESCAPE, INNER_ESC_STATE_A))
        elif b == INNER_STATE_B:
            out += bytes((INNER_ESCAPE, INNER_ESC_STATE_B))
        else:
            out.append(b)
    return bytes(out)


def build_inner_packet(packet_sequence: int, payload: bytes,
                       *, element_type: int = None,
                       element_id: int = None) -> bytes:
    """Build the GlMeSrdPacketManager 0xe0-framed inner packet.

    Matched DTK9 ``GlMeSrdPacketManager`` output is not a u16 sequence: it is
    ``e0 00 | packet_seq(u8) | payload | crc8 | e0 01``.  The full 271-record
    receiver-parameter transaction additionally uses ``SendReliableElement``
    (0x4979f4), which prepends ``element_type=0x01`` and a one-byte
    ``element_id`` (starting at 0) before the 1072-byte Add wire.  The vendor
    capture therefore begins
    ``e0 00 00 01 00 <1072-byte wire> 6e e0 01`` for the first transaction.

    A get_version request is the plain GlMeSrdTransaction path: its packet
    body is ``packet_seq(u8) + 0x00 + Add wire + crc8``.  It is all zeros for
    an empty Add, which is why the older u16 model happened to match that one
    vector.  The real 1072-byte receiver-parameter capture is decisive:
    ``e0 00 00 01 00 08 04 02 ... 6e e0 01`` and CRC-8 over the one-byte
    PacketManager sequence, the reliable-element header and Add wire is 0x6e.
    """
    if not 0 <= packet_sequence <= 0xFF:
        raise ValueError("packet sequence outside u8")
    if not isinstance(payload, bytes):
        raise TypeError("payload must be bytes")
    body_without_crc = bytes([packet_sequence & 0xFF])
    if element_type is not None or element_id is not None:
        if element_type is None or element_id is None:
            raise ValueError("reliable element requires type and id")
        if not 0 <= element_type <= 0xFF or not 0 <= element_id <= 0xFF:
            raise ValueError("reliable element type/id outside u8")
        body_without_crc += bytes([element_type, element_id])
    else:
        # Normal GlMeSrdTransaction path: StartPacket (0x4969c8) appends one
        # zero state byte between the PacketManager sequence byte and the Add
        # record stream.  GetVersion is all zeros so this byte had been
        # conflated with a second sequence byte.
        body_without_crc += b"\x00"
    body_without_crc += payload
    crc = crc8_packet(body_without_crc)
    body = body_without_crc + bytes([crc])
    return INNER_SOP + _escape_inner(body) + INNER_EOP


def build_8002_envelope(inner_packet: bytes, meif_sequence: int,
                        msg_id: int = ENVELOPE_0x8002) -> bytes:
    """Wrap an inner 0xe0 packet in a MEIF data envelope (layer 2).

    Mirrors version_meif exactly:
        +0 u16 msg_id | +2 u16 length | +4 u16 next_meif | +6 u16 declared
        +8 inner_packet | pad to length (even) | +length u16 byte-sum checksum

    ``msg_id`` defaults to 0x8002 (PASS_THRU_MODE).  The matched DTK9 message
    catalog (name mapper 0x47b180) also admits 0x000c DATA, 0x0014 ASIC_CFG,
    0x8004 DAC etc. through this same EncodeData envelope; the physical
    receiver currently answers 0x8002 with ERROR 0x1007 in RESET, so the id
    is experimentally selectable.
    """
    if not 0 <= meif_sequence <= 0xFFFF:
        raise ValueError("meif sequence outside u16")
    if not 0 <= msg_id <= 0xFFFF:
        raise ValueError("msg_id outside u16")
    if not isinstance(inner_packet, bytes) or not inner_packet:
        raise ValueError("inner packet must be non-empty bytes")
    if len(inner_packet) > MAX_ENVELOPE_PAYLOAD:
        raise ValueError("inner packet exceeds 0x800 envelope payload cap")
    next_meif = (meif_sequence & 0xFF00) | ((meif_sequence + 1) & 0xFF)
    length = (len(inner_packet) + 9) & ~1
    envelope = struct.pack("<HHHH", msg_id, length, next_meif,
                           len(inner_packet)) + inner_packet
    envelope = envelope.ljust(length, b"\x00")
    envelope += struct.pack("<H", sum(envelope) & 0xFFFF)
    return envelope


def build_full_meif_8002(packet_sequence: int, meif_sequence: int,
                         payload: bytes, *, element_type: int = None,
                         element_id: int = None,
                         msg_id: int = ENVELOPE_0x8002) -> bytes:
    """Produce the complete 3-layer MEIF 0x8002 wire frame (layers 1..3).

    ``payload`` is the ESW RPC DAC record stream (the receiver-parameter /
    RF / sat-init bytes produced by records_to_dac).  Returns the bytes that
    GlMeMeifCodec::WrapPacketAndSend would emit for this command (before the
    RPC-30 TL reliable wrapping applied by nuxel_bbd_tl.build_frame).
    """
    inner = build_inner_packet(packet_sequence, payload,
                               element_type=element_type, element_id=element_id)
    envelope = build_8002_envelope(inner, meif_sequence, msg_id=msg_id)
    # WrapPacketAndSend: a5 93 | 0xa5 byte-stuffed | a5 68
    return b"\xa5\x93" + envelope.replace(b"\xa5", b"\xa5\xa5") + b"\xa5\x68"


def build_control_frame(meif_sequence: int, target_state: int) -> bytes:
    """Build the MEIF_CONTROL_MSG wire frame requesting ``target_state``.

    Matched DTK9 ``GlPe_MeIfImpl::SendControlMsg`` (0x47bb6c, log "Pe to Me
    send control msg") does NOT use the EncodeData payload envelope.  It
    builds an eight-byte buffer directly:

        +0 u16 msg_id = 0x0003 (CONTROL)
        +2 u16 0x0008 (constant second field; total frame length minus
           checksum, i.e. id+len+serial+state = 8)
        +4 u16 serial (from GetCounters, 0x47b808)
        +6 u16 requested target state (validated < 11 against the state-name
           table at 0x2d868: RESET=0 SETUP=1 OFF=2 SLEEP=3 IDLE=4 ON=5
           POWER_SAVE=6 TEST=7 SHUTDOWN=8 ERROR=9 PASSTHROUGH=10)

    The codec then appends the u16 byte-sum checksum and WrapPacketAndSend
    applies the a5 93 / a5 68 framing.  The physical passctrl capture
    ``a593 0300 0800 0300 0a00 1800 a568`` (serial=3, state=PASSTHROUGH,
    checksum 0x0018 = byte sum) confirms this serialization exactly.
    """
    if not 0 <= meif_sequence <= 0xFFFF:
        raise ValueError("meif sequence outside u16")
    if not 0 <= target_state <= 0xFF:
        raise ValueError("target state outside u8")
    body = struct.pack("<HHHH", 0x0003, 0x0008, meif_sequence & 0xFFFF,
                       target_state & 0xFFFF)
    body += struct.pack("<H", sum(body) & 0xFFFF)
    return b"\xa5\x93" + body.replace(b"\xa5", b"\xa5\xa5") + b"\xa5\x68"


MEIF_STATE_NAMES = {
    0: "RESET", 1: "SETUP", 2: "OFF", 3: "SLEEP", 4: "IDLE", 5: "ON",
    6: "POWER_SAVE", 7: "TEST", 8: "SHUTDOWN", 9: "ERROR", 10: "PASSTHROUGH",
}


if __name__ == "__main__":
    import json
    # Reference: version_meif(0,0) == a5 93 02 80 12 00 01 00 0a 00 ...
    # get_version payload = bytes([0,0,0,0]) (the 4 zero bytes after tx seq)
    demo = build_full_meif_8002(0, 0, b"\x00\x00\x00\x00")
    ctrl = build_control_frame(3, 0x0A)
    print(json.dumps({"hex": demo.hex(), "len": len(demo),
                      "control_serial3_passthrough": ctrl.hex()}, indent=2))
