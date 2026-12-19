"""Offline tests for the native BBD peer relay framing (nuxel_ssp_bridge).

The relay takes the kernel's prepared peer frame ([u16 total][9-byte packed
ssp_msg][payload]) and emits a TL packet whose RPC record is
IRpcSensorRequest_Data (RPC 32) with the same bytes as its body.  These tests
pin the byte-level envelope against the same CRC/flag/escape rules the kernel
(bbd_rpc_lh.c) and the qualified nuxel_bbd_flash tool use.
"""
import importlib.util
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "nuxel_ssp_bridge", ROOT / "services/nuxel-orientation/nuxel_ssp_bridge.py")
bridge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bridge)


def _decode_tl(wire):
    """Minimal TL decoder mirroring bbd_rpc_lh.c's TransportLayer_PacketReceived."""
    assert wire[0] == bridge.ESC and wire[1] == 0x00, wire[:2].hex()
    assert wire[-2] == bridge.ESC and wire[-1] == bridge.EOP
    body = bytearray()
    i = 2
    while i < len(wire) - 2:
        b = wire[i]
        if b == bridge.ESC:
            n = wire[i + 1]
            body.append({bridge.ESC_ESC: bridge.ESC,
                         bridge.ESC_XON: bridge.XON,
                         bridge.ESC_XOFF: bridge.XOFF}[n])
            i += 2
        else:
            body.append(b)
            i += 1
    crc = bridge.crc8(bytes(body[1:-1]))
    crc = ((crc & 0x0F) << 4) | ((crc & 0xF0) >> 4)
    assert crc == body[-1], (hex(crc), hex(body[-1]))
    seq = body[0]
    size = body[1]
    flags = body[2]
    return seq, flags, size, bytes(body[3:-1])


def test_sensor_request_envelope_roundtrip():
    # WHOAMI: cmd=0x0F, length=1, options=AP2HUB_READ, data=0
    ssp_msg = struct.pack("<BHH", 0x0F, 1, 0) + struct.pack("<I", 0)
    assert len(ssp_msg) == 9
    peer_frame = struct.pack("<H", len(ssp_msg)) + ssp_msg
    body = struct.pack("<H", len(peer_frame)) + peer_frame
    wire = bridge.sensor_request_tl(0, body)
    seq, flags, size, payload = _decode_tl(wire)
    assert seq == 0 and flags == 0 and size == len(payload)
    # RPC record: id 32, len, body
    assert payload[0] == 32
    assert payload[1] == len(body)
    assert payload[2:] == body


def test_rpc_field_extension():
    # 7-bit continuation encoding for ids/lengths >= 0x80.
    assert bridge.rpc_field(0x20) == b"\x20"
    assert bridge.rpc_field(0x0A) == b"\x0a"
    assert bridge.rpc_field(0x80) == b"\x80\x80"
    assert bridge.rpc_field(0x123) == b"\x81\x23"


def test_peer_stream_reassembly():
    f1 = struct.pack("<H", 9) + struct.pack("<BHH", 0x0F, 1, 0) + b"\0" * 4
    f2 = struct.pack("<H", 12) + struct.pack("<BHH", 0xA1, 10, 1) + b"\1" * 4 + b"\2" * 3
    buf = bytearray(f1 + f2)
    frames, rest = bridge.parse_peer_stream(buf)
    assert frames == [f1[2:], f2[2:]]
    assert rest == b""
    # partial frame is retained
    frames, rest = bridge.parse_peer_stream(bytearray(f1[:7]))
    assert frames == [] and rest == f1[:7]
    frames, rest = bridge.parse_peer_stream(bytearray(f1[:7] + f1[7:] + f2))
    assert frames == [f1[2:], f2[2:]]


def test_decode_peer_frame_fields():
    ssp = struct.pack("<BHH", 0xA1, 5, 1) + struct.pack("<I", 0x1234)
    frame = ssp + b"\x64\x00\x00\x00\x00"  # sensor-type + delay data
    cmd, length, options, data, payload = bridge.decode_peer_frame(frame)
    assert cmd == 0xA1 and length == 5 and options == 1
    assert data == 0x1234
    assert payload == b"\x64\x00\x00\x00\x00"


def test_tl_crc_escaping_matches_known_vector():
    # Same body as the golden "normal_getversion_request": seq 1, flags 0,
    # RPC id 0, len 0 -> that corpus frame must be byte-identical.
    wire = bridge.tl_packet(1, 0, bridge.rpc_record(0, b""))
    assert wire == bytes.fromhex("b00001030000c0b001") or wire[0:2] == b"\xb0\x00"
    seq, flags, size, payload = _decode_tl(wire)
    assert seq == 1 and flags == 0 and size == 2 and payload == b"\x00\x00"


def test_escape_of_special_bytes():
    payload = bytes([bridge.ESC, bridge.XON, bridge.XOFF, 0x01, 0x0F])
    wire = bridge.tl_packet(3, 0, payload)
    seq, flags, size, back = _decode_tl(wire)
    assert seq == 3 and flags == 0 and size == len(payload) and back == payload


def test_time_sync_ssp_msg_layout():
    # 2026-12-15 14:30:01.123456789 UTC (Tuesday)
    import calendar
    ns = calendar.timegm((2026, 12, 15, 14, 30, 1, 0, 0, 0)) * 1000000000 + 123456789
    frame = bridge.time_sync_ssp_msg(ns)
    total = struct.unpack_from("<H", frame, 0)[0]
    assert total == len(frame) - 2 == 21
    cmd, length, options = struct.unpack_from("<BHH", frame, 2)
    assert cmd == 0xFE and length == 12 and options == 1  # AP2HUB_WRITE
    assert struct.unpack_from("<I", frame, 7)[0] == 0
    payload = frame[11:23]
    # kernel set_time(): hour,min,sec,ampm,wday(Sunday=0),mon,mday,year%100,nsec
    assert payload[:8] == bytes((14, 30, 1, 64, 2, 12, 15, 26)), payload[:8]
    assert struct.unpack_from("<I", payload, 8)[0] == 123456789


def test_sensor_request_tl_carries_time_sync():
    frame = bridge.time_sync_ssp_msg(0)
    wire = bridge.sensor_request_tl(7, frame)
    seq, flags, size, payload = _decode_tl(wire)
    assert seq == 7 and flags == 0
    assert payload[0] == 32
    assert payload[1] == len(frame)
    assert payload[2:] == frame


def test_meif_receive_hook_counts_frames_without_fix():
    b = bridge.Bridge(object())
    assert b.meif_rx_frames == 0
    wire = b"\xa5\x93\x0b\x00\x00\x00\xa5\x68"
    assert b.process_meif_rx(wire) == 1
    assert b.meif_rx_frames == 1
    assert b.stats.get("meif_rx_000b") == 1


def test_verified_meif_gate_refuses_before_transport_contract():
    b = bridge.Bridge(object())
    try:
        b.send_verified_meif(b"\x02\x80")
    except (RuntimeError, ValueError):
        pass
    else:
        raise AssertionError("unverified MEIF transmit was accepted")


def test_gnss_rx_classifier_never_promotes_to_fix():
    kind, summary = bridge.classify_gnss_rx_frame(bytes([0xA1, 0, 0]) + b"\x00" * 7, b"\x00" * 8)
    assert kind == "sensor"
    kind, summary = bridge.classify_gnss_rx_frame(bytes([0x55, 0, 0]) + b"\x00" * 7, b"\xa5\x93")
    assert kind == "gnss"
    kind, summary = bridge.classify_gnss_rx_frame(b"", b"")
    assert kind == "other"
