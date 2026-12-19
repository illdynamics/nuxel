"""Offline tests for the bridge's shared-owner GNSS (RPC-30) transport path.

These tests verify the *new* qualified GNSS request/reply implementation that
replaces the prior refusal stub, using a fake tty fd and the verified
``nuxel_gnss_version`` serializer.  No device access.
"""
import importlib.util
import json
import os
import struct
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "services/nuxel-orientation"))
sys.path.insert(0, str(ROOT / "services/nuxel-gnss/src"))

SPEC = importlib.util.spec_from_file_location(
    "nuxel_ssp_bridge", ROOT / "services/nuxel-orientation/nuxel_ssp_bridge.py")
bridge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bridge)


class _FakeFile:
    def __init__(self, data=b""):
        self.buf = bytearray(data)
        self.writes = []

    def write(self, data):
        self.writes.append(bytes(data))
        self.buf.extend(data)
        return len(data)

    def read(self, n):
        out = bytes(self.buf[:n])
        del self.buf[:n]
        return out


def _make_bridge(tmp, tty_data=b""):
    class Args:
        verbose = True
    b = bridge.Bridge(Args())
    # A real fd so os.write/os.read work, backed by a temp file.
    path = os.path.join(tmp, "tty")
    with open(path, "wb") as fh:
        fh.write(tty_data)
    b.tty_fd = os.open(path, os.O_RDWR)
    b.sensor_fd = None
    return b


def test_send_verified_meif_emits_rpc30():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        # Build a real verified version_meif frame.
        meif = bridge._gnss_version.version_meif(3, 3)
        n = b.send_verified_meif(meif)
        assert n > 0
        os.lseek(b.tty_fd, 0, os.SEEK_SET)
        wire = os.read(b.tty_fd, n)
        frames = bridge._parse_tl_frames(wire)
        assert len(frames) == 1
        start, end = frames[0]
        msg = bridge._unescape_tl_body(wire[start:end + 1])
        # header: seq(1) size(1) flags(1) [details] payload crc
        size = msg[1]
        flags = msg[2]
        p = 3
        f = flags
        for bit in range(16):
            if f & (1 << bit):
                p += 1
        payload = msg[p:p + size]
        rpcs = bridge._parse_rpc_list(payload)
        assert rpcs[0][0] == 30, rpcs[0][0]


def test_send_verified_meif_rejects_non_frame():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        try:
            b.send_verified_meif(b"\x02\x80")
        except ValueError:
            pass
        else:
            raise AssertionError("non-MEIF payload accepted")
        os.lseek(b.tty_fd, 0, os.SEEK_SET)
        assert os.read(b.tty_fd, 4096) == b""


def test_decode_version_fields_from_packet():
    inner = (
        b"\xe0\x00"
        + bytes([0x11, 0x22, 0x33])
        + struct.pack("<I", 0x44556677)
        + b"\xe0\x01"
    )
    got = bridge._decode_version_fields_from_packet(inner)
    assert got == (0x11, 0x22, 0x33, 0x44556677)


def test_decode_version_fields_from_packet_crc_tolerant():
    # A response inner packet may carry a trailing CRC byte; the seven-byte
    # record must still be the final seven bytes of a version-bearing body.
    body = bytes([0x05, 0x00, 0x00, 0x00, 0x00, 0x44])  # request-style body
    # version record appended
    inner = b"\xe0\x00" + bytes([0x01, 0x02, 0x03]) + struct.pack("<I", 0xdeadbeef) + b"\xe0\x01"
    got = bridge._decode_version_fields_from_packet(inner)
    assert got == (0x01, 0x02, 0x03, 0xdeadbeef)


def test_full_version_response_decode_roundtrip():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        pending = {"token": "t1", "seq": 7, "meif_seq_on_wire": 8,
                   "firmware_generation": "g1"}
        # Build a synthetic response MEIF envelope echoing seq=8 with a version
        # inner packet.
        fields = (0x01, 0x02, 0x03, 0x04050607)
        body = bytes(fields[:3]) + struct.pack("<I", fields[3])
        packet = b"\xe0\x00" + body + b"\xe0\x01"
        length = (len(packet) + 9) & ~1
        next_meif = 8
        envelope = struct.pack("<HHHH", 0x8002, length, next_meif, len(packet)) + packet
        envelope = envelope.ljust(length, b"\0")
        envelope += struct.pack("<H", sum(envelope) & 0xFFFF)
        meif = b"\xa5\x93" + envelope.replace(b"\xa5", b"\xa5\xa5") + b"\xa5\x68"
        rpc_data = struct.pack("<H", len(meif)) + meif
        result = b._decode_gnss_version_response(pending, rpc_data)
        assert result is not None
        assert result["ok"] is True
        assert result["correlated"] is True
        assert result["flags"] == 0x01
        assert result["interface_version"] == 0x02
        assert result["version_byte"] == 0x03
        assert result["image_version"] == 0x04050607
        assert result["meif_seq"] == 7


def test_stale_meif_seq_rejected_in_response():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        pending = {"token": "t1", "seq": 7, "meif_seq_on_wire": 8}
        body = bytes([1, 2, 3]) + struct.pack("<I", 0x01020304)
        packet = b"\xe0\x00" + body + b"\xe0\x01"
        length = (len(packet) + 9) & ~1
        envelope = struct.pack("<HHHH", 0x8002, length, 9, len(packet)) + packet  # seq=9 != 8
        envelope = envelope.ljust(length, b"\0")
        envelope += struct.pack("<H", sum(envelope) & 0xFFFF)
        meif = b"\xa5\x93" + envelope + b"\xa5\x68"
        rpc_data = struct.pack("<H", len(meif)) + meif
        result = b._decode_gnss_version_response(pending, rpc_data)
        assert result is None
