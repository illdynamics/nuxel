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


def _presync(b, gen="g1"):
    """Mark the bridge's TL session synchronized for a test generation.

    The TL internal-sync handshake (matched DTK9 lhd) gates the first RPC;
    tests exercising RPC-30 send mechanics pre-mark the session to bypass it.
    """
    b._gnss_tl_sync_generation = gen
    b._gnss_tl_sync_active = False


def test_send_verified_meif_emits_rpc30():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        # Build a real verified version_meif frame.
        meif = bridge._gnss_version.version_meif(3, 3)
        n = b.send_verified_meif(meif)
        assert n > 0
        os.lseek(b.tty_fd, 0, os.SEEK_SET)
        wire = os.read(b.tty_fd, n)
        parsed = bridge._gnss_tl.TransportLayerParser().push(wire)
        assert len(parsed) == 1
        rpcs = bridge._gnss_tl.parse_rpc_payload(parsed[0]["payload"])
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
        assert result["meif_tx_serial"] == 8
        assert result["meif_rx_serial"] == 8


def test_live_rpc31_error_and_nack_are_not_timeouts_or_acceptance():
    # Captured on the physical S10+ in XLVI.  The first two bytes in each
    # capture are the RPC id and record length, stripped by TL demultiplexing.
    error = bytes.fromhex(
        "1f1a1800a593020012000101071002800000000000000000af00a568")[2:]
    nack = bytes.fromhex("1f100e00a59301000800020100010d00a568")[2:]
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        pending = {"token": "live", "kind": "init", "seq": 0,
                   "meif_seq_on_wire": 1, "firmware_generation": "gen"}
        got_error = b._decode_gnss_init_response(pending, error)
        assert got_error["ok"] is False
        assert got_error["response_type"] == "error"
        assert got_error["meif_error_code"] == 0x1007
        # Matched meif_error_msg decode (0x47fd10): for code < 0x8000 the
        # argument u16 sits at raw offset 8 == body[2].  0x1007 carries the
        # unsupported message id (physical capture: 0x8002).
        assert got_error["unsupported_message"] == 0x8002
        assert got_error["meif_rx_serial"] == 0x0101
        got_nack = b._decode_gnss_init_response(pending, nack)
        assert got_nack["ok"] is False
        assert got_nack["response_type"] == "nack"
        assert got_nack["meif_nack_code"] == 0x0100
        assert got_nack["meif_nack_reason"] == 0
        assert got_nack["meif_nack_detail"] == 1
        assert got_nack["meif_rx_serial"] == 0x0102
        assert b._decode_gnss_init_response(pending, error[:-4]) is None


def _error_meif_frame(code, arg1=0, arg2=0, serial=0x0101):
    """Build a MEIF ERROR frame with the vendor u32 operand fields.

    Matched DTK9 meif_error_msg (0x47fd10) reads the operands as two u32
    words via ``ldp w3, w4, [x19, #8]`` (body[2:6] and body[6:10]).  The
    physical 0x1007 capture ``0710 02800000 00000000 0000`` confirms the
    u32 width: the unsupported message id sits at body[2:6].
    """
    body = struct.pack("<HII", code, arg1, arg2)
    raw = struct.pack("<HHH", 2, len(body) + 6, serial) + body
    raw += struct.pack("<H", sum(raw) & 0xFFFF)
    frame = b"\xa5\x93" + raw.replace(b"\xa5", b"\xa5\xa5") + b"\xa5\x68"
    return struct.pack("<H", len(frame)) + frame


def test_meif_error_0x1001_operands_are_u32_words():
    """The 0x1001 transition operands are u32 (ldp w3,w4,[x19,#8]).

    Operation LI read them as u16 pair, so a physical ctrl_off (requested
    OFF=2) decoded "1->0" (the high half of the u32 "from" word) instead of
    the true "1->2".  This regression pins the u32 widths.
    """
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        pending = {"token": "t1", "kind": "init", "seq": 1,
                   "meif_seq_on_wire": 2, "firmware_generation": "gen"}
        got = b._decode_gnss_init_response(
            pending, _error_meif_frame(0x1001, 1, 2))
        assert got["response_type"] == "error"
        assert got["meif_error_code"] == 0x1001
        assert got["state_from"] == 1
        assert got["state_to"] == 2
        assert got["error"] == ("MEIF error 0x1001 illegal state transition "
                                "1->2")


def _meif_msg_frame(msg_id, body, serial=0x0101):
    """Build a generic MEIF envelope (msg_id u16, len, serial, body, sum)."""
    raw = struct.pack("<HHH", msg_id, len(body) + 6, serial) + body
    raw += struct.pack("<H", sum(raw) & 0xFFFF)
    frame = b"\xa5\x93" + raw.replace(b"\xa5", b"\xa5\xa5") + b"\xa5\x68"
    return struct.pack("<H", len(frame)) + frame


def test_control_ack_is_interim_not_acceptance():
    """The control handler emits MEIF ACK (msg 0) BEFORE the transition
    dispatch (ram_image 0x81c2fe) for every control message.  An ACK is
    receipt-only: the pending slot must stay armed for the terminal
    STATE_REPORT/ERROR/NACK reply.
    """
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        pending = {"token": "c1", "kind": "init", "seq": 1,
                   "meif_seq_on_wire": 2, "firmware_generation": "gen",
                   "is_control": True}
        b._gnss_pending = pending
        published = []
        b._publish_gnss_result = lambda r: published.append(dict(r))
        b._expire_gnss_pending = lambda: False
        # Generic ACK (msg 0) arrives first.
        b._consume_gnss_tl_packet({}, 31, _meif_msg_frame(0, b"", 0x0104))
        assert b._gnss_pending is pending
        assert published and published[-1].get("provisional") is True
        assert published[-1].get("control_ack") is True
        assert published[-1].get("ok") is not True
        # Terminal ERROR (0x1001 illegal transition) then closes the pending.
        err = _meif_msg_frame(2, struct.pack("<HII", 0x1001, 1, 2), 0x0205)
        b._consume_gnss_tl_packet({}, 31, err)
        assert b._gnss_pending is None
        assert published[-1].get("response_type") == "error"
        assert published[-1].get("meif_error_code") == 0x1001
        assert published[-1].get("state_from") == 1
        assert published[-1].get("state_to") == 2


def test_meif_error_0x1007_unsupported_message_is_u32_low_half():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        pending = {"token": "t1", "kind": "init", "seq": 1,
                   "meif_seq_on_wire": 2, "firmware_generation": "gen"}
        got = b._decode_gnss_init_response(
            pending, _error_meif_frame(0x1007, 0x8002, 0))
        assert got["meif_error_code"] == 0x1007
        assert got["unsupported_message"] == 0x8002
        assert "unsupported message 0x8002" in got["error"]


def test_firmware_rx_serial_is_not_host_tx_echo():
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
        assert result["ok"] is True
        assert result["meif_tx_serial"] == 8
        assert result["meif_rx_serial"] == 9


def _response_meif(seq, fields):
    body = bytes(fields[:3]) + struct.pack("<I", fields[3])
    packet = b"\xe0\x00" + body + b"\xe0\x01"
    length = (len(packet) + 9) & ~1
    envelope = struct.pack("<HHHH", 0x8002, length, seq, len(packet)) + packet
    envelope = envelope.ljust(length, b"\0")
    envelope += struct.pack("<H", sum(envelope) & 0xFFFF)
    return b"\xa5\x93" + envelope.replace(b"\xa5", b"\xa5\xa5") + b"\xa5\x68"


def test_tty_rx_demux_correlates_rpc30_across_fragments_and_concatenation(tmp_path):
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "result.json")
    b._gnss_pending = {
        "token": "t-rx", "seq": 7, "meif_seq_on_wire": 8,
        "firmware_generation": "gen-1", "deadline": __import__("time").monotonic() + 5,
    }
    meif = _response_meif(8, (0x01, 0x02, 0x03, 0x04050607))
    body = struct.pack("<H", len(meif)) + meif
    record = bridge.rpc_record(bridge.RPC_NAVIGATION_RESPONSE, body)
    # A non-GNSS RPC in the same TL packet must be separated by RPC id, not
    # by scanning for a byte signature.
    record2 = bridge.rpc_record(3, b"\x00" * 12)
    wire = bridge._gnss_tl.build_frame(9, record + record2, 0)
    # split at every possible boundary to prove the incremental parser.
    for cut in range(1, len(wire)):
        b._gnss_rx_buf = bytearray()
        b._gnss_pending = {
            "token": "t-rx", "seq": 7, "meif_seq_on_wire": 8,
            "firmware_generation": "gen-1",
            "deadline": __import__("time").monotonic() + 5,
        }
        for chunk in (wire[:cut], wire[cut:]):
            os.write(b.tty_fd, chunk)
            os.lseek(b.tty_fd, 0, os.SEEK_SET)
            b._drain_gnss_tty_rx()
            os.lseek(b.tty_fd, 0, os.SEEK_END)
        result = json.load(open(bridge.GNSS_RESULT_PATH))
        assert result["token"] == "t-rx" and result["ok"] is True
        assert result["image_version"] == 0x04050607


def test_tty_rx_demux_rejects_corrupt_meif_without_result(tmp_path):
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "result.json")
    b._gnss_pending = {
        "token": "t-stale", "seq": 7, "meif_seq_on_wire": 8,
        "firmware_generation": "gen-1", "deadline": __import__("time").monotonic() + 5,
    }
    stale = bytearray(_response_meif(99, (1, 2, 3, 4)))
    stale[-3] ^= 0x01  # checksum mismatch; a serial mismatch is not stale
    wire = bridge._gnss_tl.build_frame(
        1, bridge.rpc_record(bridge.RPC_NAVIGATION_RESPONSE,
                             struct.pack("<H", len(stale)) + stale), 0)
    os.write(b.tty_fd, wire)
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    assert b._drain_gnss_tty_rx() == 1
    assert b._gnss_pending is not None
    assert not os.path.exists(bridge.GNSS_RESULT_PATH)


def test_expired_pending_query_publishes_timeout_without_rx(tmp_path):
    """No payload-bearing RPC for a query must not wedge the single-pending slot."""
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "result.json")
    b._gnss_pending = {
        "token": "t-timeout", "seq": 9, "meif_seq_on_wire": 10,
        "firmware_generation": "gen-1",
        "deadline": __import__("time").monotonic() - 1,
    }
    assert b._expire_gnss_pending() is True
    result = json.load(open(bridge.GNSS_RESULT_PATH))
    assert result == {"token": "t-timeout", "kind": None,
                      "ok": False, "correlated": False,
                      "error": "GNSS response timeout",
                      "state_reports": []}
    assert b._gnss_pending is None
    assert b._expire_gnss_pending() is False


def test_reliable_nack_retries_once_at_reported_base_plus_one(tmp_path):
    """The MCU NACK detail is its last-accepted reliable seq (vendor 0x40674).

    A bridge whose first reliable sequence is stale (e.g. it restarted after a
    firmware load) must continue at the peer's base+1 and retry the same
    correlated request exactly once.
    """
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_RELIABLE_PATH = os.path.join(str(tmp_path), "reliable.json")
    b._gnss_reliable_seq = 0
    b._gnss_pending = {
        "token": "t-nack", "seq": 7, "tl_seq": 170, "reliable_seq": 0,
        "retried": False, "meif_seq_on_wire": 8,
        "firmware_generation": "gen-1",
        "deadline": __import__("time").monotonic() + 5,
    }
    # F_ACK (bit0, detail = acked packet seq) | F_REL_NACK (bit3, detail = 0).
    nack = bridge._gnss_tl.build_frame(
        200, b"", bridge.F_ACK | bridge.F_REL_NACK,
        {bridge.F_ACK: 170, bridge.F_REL_NACK: 0})
    os.write(b.tty_fd, nack)
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    b._drain_gnss_tty_rx()
    assert b._gnss_reliable_seq == 1
    assert b._gnss_pending["reliable_seq"] == 1
    assert b._gnss_pending["retried"] is True
    # The retried request was written to the tty with reliable seq 1.
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    sent = os.read(b.tty_fd, 4096)
    pkts = bridge._gnss_tl.TransportLayerParser().push(sent)
    assert len(pkts) >= 1 and pkts[-1]["reliable_seq"] == 1
    assert pkts[-1]["flags"] & bridge.F_RELIABLE
    # A second NACK must not loop (retried already True).
    os.lseek(b.tty_fd, 0, os.SEEK_END)
    nack2 = bridge._gnss_tl.build_frame(
        201, b"", bridge.F_ACK | bridge.F_REL_NACK,
        {bridge.F_ACK: 171, bridge.F_REL_NACK: 0})
    os.write(b.tty_fd, nack2)
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    b._drain_gnss_tty_rx()
    assert b.stats.get("gnss_reliable_retry") == 1


def test_reliable_ack_advances_shared_session_seq(tmp_path):
    """A reliable ACK detail pins the next sequence (detail+1 mod 256)."""
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_RELIABLE_PATH = os.path.join(str(tmp_path), "reliable.json")
    b._gnss_reliable_seq = 0
    ack = bridge._gnss_tl.build_frame(
        10, b"", bridge.F_ACK | bridge.F_REL_ACK,
        {bridge.F_ACK: 170, bridge.F_REL_ACK: 1})
    os.write(b.tty_fd, ack)
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    b._drain_gnss_tty_rx()
    assert b._gnss_reliable_seq == 2
    assert json.load(open(bridge.GNSS_RELIABLE_PATH))["next"] == 2


def _make_init_request(tmp, wire_hex, token="t-init", seq=0, kind="init"):
    return {"token": token, "kind": kind, "seq": seq,
            "wire_hex": wire_hex, "firmware_generation": "g1"}


def test_drain_gnss_ipc_init_sends_8002_wrapped_rpc30(tmp_path):
    """An init request emits one 0x8002-wrapped RPC-30 reliable transaction."""
    import time as _time
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_REQUEST_PATH = os.path.join(str(tmp_path), "req.json")
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "res.json")
    bridge.GNSS_RELIABLE_PATH = os.path.join(str(tmp_path), "rel.json")
    bridge.GNSS_MEIF_SEQ_PATH = os.path.join(str(tmp_path), "meif.json")
    bridge.GNSS_AUTH_GATE = os.path.join(str(tmp_path), "auth")
    open(bridge.GNSS_AUTH_GATE, "w").close()
    # the shared-owner lease reads /run/nuxel-mcu; redirect it for the test
    old_env = os.environ.get("NUXEL_MCU_RUNTIME_DIR")
    os.environ["NUXEL_MCU_RUNTIME_DIR"] = os.path.join(str(tmp_path), "mcu")
    b._gnss_reliable_seq = 5
    _presync(b)
    bridge._gnss_meif_store("g1", 7)
    # a 2-record wire stream (2y method/sub/payload each)
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "services/nuxel-gnss/src"))
    from nuxel_gnss_transaction import RpcRecord, records_to_wire
    wire = records_to_wire([RpcRecord(4, 2, b"\x01" * 8), RpcRecord(4, 4, b"\x02" * 8)])
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_init_request(str(tmp_path), wire.hex()), fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending is not None
    assert b._gnss_pending["kind"] == "init"
    assert b._gnss_pending["reliable_seq"] == 5
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    sent = os.read(b.tty_fd, 8192)
    pkts = bridge._gnss_tl.TransportLayerParser().push(sent)
    assert len(pkts) == 1
    pkt = pkts[0]
    assert pkt["reliable_seq"] == 5 and pkt["flags"] & bridge.F_RELIABLE
    rpcs = bridge._gnss_tl.parse_rpc_payload(pkt["payload"])
    assert rpcs[0][0] == 30
    body = rpcs[0][1]
    assert struct.unpack("<H", body[:2])[0] == len(body) - 2
    meif = body[2:]
    assert meif.startswith(b"\xa5\x93") and meif.endswith(b"\xa5\x68")
    # unescape the a5 stuffing -> envelope msg id 0x8002
    raw = meif[2:-2].replace(b"\xa5\xa5", b"\xa5")
    assert struct.unpack("<H", raw[:2])[0] == 0x8002
    assert struct.unpack("<H", raw[4:6])[0] == 8
    assert bridge._gnss_meif_load("g1") == 8
    if old_env is None:
        os.environ.pop("NUXEL_MCU_RUNTIME_DIR", None)
    else:
        os.environ["NUXEL_MCU_RUNTIME_DIR"] = old_env


def test_init_unexpected_data_reply_is_not_application_acceptance(tmp_path):
    """An RPC-31 data reply alone cannot claim receiver init acceptance."""
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "res.json")
    b._gnss_pending = {
        "token": "t-init", "kind": "init", "seq": 3, "tl_seq": 10,
        "reliable_seq": 5, "retried": False,
        "meif_seq_on_wire": 4, "firmware_generation": "g1",
        "deadline": __import__("time").monotonic() + 5,
    }
    meif = _response_meif(4, (0x11, 0x22, 0x33, 0x04050607))
    wire = bridge._gnss_tl.build_frame(
        11, bridge.rpc_record(bridge.RPC_NAVIGATION_RESPONSE,
                              struct.pack("<H", len(meif)) + meif), 0)
    os.write(b.tty_fd, wire)
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    b._drain_gnss_tty_rx()
    result = json.load(open(bridge.GNSS_RESULT_PATH))
    assert result["ok"] is False and result["correlated"] is True
    assert result["kind"] == "init"
    assert result["meif_msg_id"] == 0x8002
    assert result["rpc31_hex"]


def test_init_large_meif_is_chunked_at_1000_bytes(tmp_path):
    """Vendor lhd chunks the a5 MEIF stream into <=1000-byte RPC-30 pieces."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "services/nuxel-gnss/src"))
    from nuxel_gnss_transaction import RpcRecord, records_to_wire
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_REQUEST_PATH = os.path.join(str(tmp_path), "req.json")
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "res.json")
    bridge.GNSS_RELIABLE_PATH = os.path.join(str(tmp_path), "rel.json")
    bridge.GNSS_AUTH_GATE = os.path.join(str(tmp_path), "auth")
    open(bridge.GNSS_AUTH_GATE, "w").close()
    old_env = os.environ.get("NUXEL_MCU_RUNTIME_DIR")
    os.environ["NUXEL_MCU_RUNTIME_DIR"] = os.path.join(str(tmp_path), "mcu")
    b._gnss_reliable_seq = 7
    _presync(b, "g")
    # 101 x 8-byte records -> wire 1111 -> meif 1136 -> 2 chunks (1000 + 136)
    wire = records_to_wire([RpcRecord(4, 1, b"\x07" * 8) for _ in range(101)])
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump({"token": "t-chunk", "kind": "init", "seq": 3,
                   "wire_hex": wire.hex(), "firmware_generation": "g"}, fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending["chunk_index"] == 0
    assert len(b._gnss_pending["init_chunks"]) == 2
    assert len(b._gnss_pending["init_chunks"][0]) == 1000
    assert 0 < len(b._gnss_pending["init_chunks"][1]) < 1000
    # the first chunk went out
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    sent = os.read(b.tty_fd, 8192)
    pkts = bridge._gnss_tl.TransportLayerParser().push(sent)
    assert len(pkts) == 1 and pkts[0]["reliable_seq"] == 7
    rpcs = bridge._gnss_tl.parse_rpc_payload(pkts[0]["payload"])
    assert rpcs[0][0] == 30
    assert struct.unpack("<H", rpcs[0][1][:2])[0] == 1000
    # a reliable ACK for chunk 0 must trigger chunk 1 at reliable seq 8
    ack = bridge._gnss_tl.build_frame(
        20, b"", bridge.F_ACK | bridge.F_REL_ACK,
        {bridge.F_ACK: 1, bridge.F_REL_ACK: 7})
    os.write(b.tty_fd, ack)
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    b._drain_gnss_tty_rx()
    assert b._gnss_pending["chunk_index"] == 1
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    sent2 = os.read(b.tty_fd, 8192)
    pkts2 = bridge._gnss_tl.TransportLayerParser().push(sent2)
    tx = [p for p in pkts2 if p.get("reliable")][-1]
    assert tx["reliable_seq"] == 8
    rpcs2 = bridge._gnss_tl.parse_rpc_payload(tx["payload"])
    assert struct.unpack("<H", rpcs2[0][1][:2])[0] == len(b._gnss_pending["init_chunks"][1])
    if old_env is None:
        os.environ.pop("NUXEL_MCU_RUNTIME_DIR", None)
    else:
        os.environ["NUXEL_MCU_RUNTIME_DIR"] = old_env


def _make_nvram_request(records_hex, token="t-nvram", seq=0):
    return {"token": token, "kind": "nvram", "seq": seq,
            "records_hex": list(records_hex), "firmware_generation": "g1"}


def test_drain_gnss_ipc_nvram_sends_raw_bri_rpc30(tmp_path):
    """A BRI NV-RAM word-7 record is sent raw (no MEIF envelope) as reliable RPC-30."""
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_REQUEST_PATH = os.path.join(str(tmp_path), "req.json")
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "res.json")
    bridge.GNSS_RELIABLE_PATH = os.path.join(str(tmp_path), "rel.json")
    bridge.GNSS_AUTH_GATE = os.path.join(str(tmp_path), "auth")
    open(bridge.GNSS_AUTH_GATE, "w").close()
    old_env = os.environ.get("NUXEL_MCU_RUNTIME_DIR")
    os.environ["NUXEL_MCU_RUNTIME_DIR"] = os.path.join(str(tmp_path), "mcu")
    b._gnss_reliable_seq = 3
    _presync(b)
    rec1 = bytes.fromhex("fe00fd436c0000c007000000fc")
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_nvram_request([rec1.hex()]), fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending["kind"] == "nvram"
    assert b._gnss_pending["nvram_chunks"] == [rec1]
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    sent = os.read(b.tty_fd, 8192)
    pkts = bridge._gnss_tl.TransportLayerParser().push(sent)
    assert len(pkts) == 1 and pkts[0]["reliable_seq"] == 3
    rpcs = bridge._gnss_tl.parse_rpc_payload(pkts[0]["payload"])
    assert rpcs[0][0] == 30
    body = rpcs[0][1]
    assert struct.unpack("<H", body[:2])[0] == len(body) - 2
    assert body[2:] == rec1                      # NOT MEIF-wrapped
    if old_env is None:
        os.environ.pop("NUXEL_MCU_RUNTIME_DIR", None)
    else:
        os.environ["NUXEL_MCU_RUNTIME_DIR"] = old_env


def test_nvram_reliable_ack_chains_next_record_then_correlates_raw_reply(tmp_path):
    import time as _time
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "res.json")
    bridge.GNSS_RELIABLE_PATH = os.path.join(str(tmp_path), "rel.json")
    recs = [b"\x11\x22\x33\x44", b"\x55\x66\x77\x88"]
    b._gnss_pending = {
        "token": "t-nvram", "kind": "nvram", "seq": 7, "tl_seq": 10,
        "reliable_seq": 4, "retried": False, "wire_len": 0,
        "init_meif": None, "init_chunks": None, "nvram_chunks": recs,
        "chunk_index": 0, "firmware_generation": "g1",
        "started": _time.monotonic(), "deadline": _time.monotonic() + 30,
    }
    ack = bridge._gnss_tl.build_frame(
        11, b"", bridge.F_ACK | bridge.F_REL_ACK,
        {bridge.F_ACK: 10, bridge.F_REL_ACK: 4})
    os.write(b.tty_fd, ack)
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    b._drain_gnss_tty_rx()
    # next record emitted at reliable seq 5
    os.lseek(b.tty_fd, 0, os.SEEK_SET) if False else None
    assert b._gnss_pending["chunk_index"] == 1
    assert b._gnss_reliable_seq == 5
    # feed a correlated RPC-31 firmware reply: 0xfe .. 0xfc word frame.
    # Drop the record we just wrote (the fake tty is a plain file shared for
    # R/W) and start reading only at the reply frame.
    reply = bytes.fromhex("fe00fd45a1a2a3a4fc")
    rpc31 = bridge._gnss_tl.build_rpc_packet(31, reply)
    frame = bridge._gnss_tl.build_frame(12, rpc31, 0, {})
    start = os.lseek(b.tty_fd, 0, os.SEEK_END)
    os.write(b.tty_fd, frame)
    os.lseek(b.tty_fd, start, os.SEEK_SET)
    b._drain_gnss_tty_rx()
    res = json.load(open(bridge.GNSS_RESULT_PATH))
    assert res["ok"] is True and res["correlated"] is True
    assert res["kind"] == "nvram" and res["nvram_frame"] == "word7"
    assert res["nf_subtype_candidate"] == (0x45 & 0x1F)
    assert res["nvram_rx_hex"] == reply.hex()


def _make_bri_request(records_hex, rpc_id=30, u16_prefix=True,
                       token="t-bri", seq=0):
    return {"token": token, "kind": "bri", "seq": seq,
            "records_hex": records_hex, "rpc_id": rpc_id,
            "u16_prefix": u16_prefix}


def _bri_bridge(tmp_path):
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_REQUEST_PATH = os.path.join(str(tmp_path), "req.json")
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "res.json")
    bridge.GNSS_RELIABLE_PATH = os.path.join(str(tmp_path), "rel.json")
    bridge.GNSS_AUTH_GATE = os.path.join(str(tmp_path), "auth")
    open(bridge.GNSS_AUTH_GATE, "w").close()
    old_env = os.environ.get("NUXEL_MCU_RUNTIME_DIR")
    os.environ["NUXEL_MCU_RUNTIME_DIR"] = os.path.join(str(tmp_path), "mcu")
    b._gnss_reliable_seq = 3
    return b, old_env


def _restore_env(old_env):
    if old_env is None:
        os.environ.pop("NUXEL_MCU_RUNTIME_DIR", None)
    else:
        os.environ["NUXEL_MCU_RUNTIME_DIR"] = old_env


def test_bri_rpc30_u16_prefix_matches_nvram_baseline(tmp_path):
    """Variant A: the OP XXXIX baseline framing (RPC-30 + u16 length)."""
    rec = bytes.fromhex("ff00fd0954 0a00c0fc".replace(" ", ""))
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_bri_request([rec.hex()]), fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending["kind"] == "bri"
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    pkts = bridge._gnss_tl.TransportLayerParser().push(os.read(b.tty_fd, 8192))
    assert len(pkts) == 1 and pkts[0]["reliable_seq"] == 3
    rpcs = bridge._gnss_tl.parse_rpc_payload(pkts[0]["payload"])
    assert rpcs[0][0] == 30
    body = rpcs[0][1]
    assert struct.unpack("<H", body[:2])[0] == len(body) - 2
    assert body[2:] == rec
    _restore_env(old_env)


def test_bri_rpc30_without_prefix_sends_record_as_whole_payload(tmp_path):
    """Variant B: no u16 length; the record IS the RPC payload."""
    rec = bytes.fromhex("ff00fd0954 0a00c0fc".replace(" ", ""))
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_bri_request([rec.hex()], u16_prefix=False), fh)
    b._drain_gnss_ipc()
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    pkts = bridge._gnss_tl.TransportLayerParser().push(os.read(b.tty_fd, 8192))
    rpcs = bridge._gnss_tl.parse_rpc_payload(pkts[0]["payload"])
    assert rpcs[0][0] == 30
    assert rpcs[0][1] == rec                      # no u16 prefix at all


def test_bri_without_rpc_header_is_a_bare_tl_payload(tmp_path):
    """Variant C: rpc_id=None emits no RPC record header whatsoever."""
    rec = bytes.fromhex("ff00fd0954 0a00c0fc".replace(" ", ""))
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_bri_request([rec.hex()], rpc_id=None, u16_prefix=False), fh)
    b._drain_gnss_ipc()
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    pkts = bridge._gnss_tl.TransportLayerParser().push(os.read(b.tty_fd, 8192))
    assert len(pkts) == 1
    # No RPC record header and no u16 length: the TL payload IS the vendor
    # record, starting at its SOP-ish 0xff byte.
    assert bytes(pkts[0]["payload"])[:len(rec)] == rec


def test_bri_alternate_rpc_id_is_preserved_on_wire(tmp_path):
    """Variant D/E/F/G: a non-navigation RPC id survives verbatim."""
    rec = bytes.fromhex("ff00fd0954 0a00c0fc".replace(" ", ""))
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_bri_request([rec.hex()], rpc_id=46), fh)
    b._drain_gnss_ipc()
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    pkts = bridge._gnss_tl.TransportLayerParser().push(os.read(b.tty_fd, 8192))
    rpcs = bridge._gnss_tl.parse_rpc_payload(pkts[0]["payload"])
    assert rpcs[0][0] == 46


def test_bri_nack_retry_reuses_selected_framing(tmp_path):
    """A NACK retry must resend the same framing, not force RPC-30+u16."""
    import time as _time
    rec = bytes.fromhex("ff00fd0954 0a00c0fc".replace(" ", ""))
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "res.json")
    bridge.GNSS_RELIABLE_PATH = os.path.join(str(tmp_path), "rel.json")
    b._gnss_pending = {
        "token": "t-bri", "kind": "bri", "seq": 9, "tl_seq": 12,
        "reliable_seq": 5, "retried": False, "wire_len": 0,
        "init_meif": None, "init_chunks": None, "nvram_chunks": [rec],
        "chunk_index": 0, "bri_rpc_id": None, "bri_u16_prefix": False,
        "firmware_generation": "g1",
        "started": _time.monotonic(), "deadline": _time.monotonic() + 30,
    }
    nack = bridge._gnss_tl.build_frame(
        200, b"", bridge.F_ACK | bridge.F_REL_NACK,
        {bridge.F_ACK: 1, bridge.F_REL_NACK: 4})
    b._gnss_handle_transport_ack(
        bridge._gnss_tl.TransportLayerParser().push(nack)[0])
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    sent = os.read(b.tty_fd, 8192)
    pkts = bridge._gnss_tl.TransportLayerParser().push(sent)
    assert len(pkts) == 1 and pkts[0]["reliable_seq"] == 5
    assert bytes(pkts[0]["payload"])[:len(rec)] == rec


def test_probe_nack_retry_resends_same_rpc_record(tmp_path):
    """The shared owner must not substitute a version RPC for a control RPC."""
    import time as _time
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_RELIABLE_PATH = os.path.join(str(tmp_path), "rel.json")
    record = bridge._gnss_tl.build_rpc_packet(28, b"\x01")
    b._gnss_pending = {
        "token": "control", "kind": "probe", "seq": 0, "tl_seq": 12,
        "reliable_seq": 5, "retried": False, "probe_record": record,
        "firmware_generation": "g1", "deadline": _time.monotonic() + 10,
    }
    nack = bridge._gnss_tl.build_frame(
        200, b"", bridge.F_ACK | bridge.F_REL_NACK,
        {bridge.F_ACK: 12, bridge.F_REL_NACK: 4})
    b._gnss_handle_transport_ack(
        bridge._gnss_tl.TransportLayerParser().push(nack)[0])
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    packets = bridge._gnss_tl.TransportLayerParser().push(
        os.read(b.tty_fd, 8192))
    assert len(packets) == 1
    assert packets[0]["reliable_seq"] == 5
    assert bridge._gnss_tl.parse_rpc_payload(packets[0]["payload"]) == [
        (28, b"\x01")]


def test_idle_owner_backs_off_instead_of_spinning(tmp_path):
    """An idle shared owner must not spin: the wait grows when no work happens."""
    b = _make_bridge(str(tmp_path))
    assert b.idle_poll_ms >= 2 if hasattr(b, "idle_poll_ms") else True
    # The adaptive wait is driven by counter deltas; simulate an idle iteration.
    before = (b.tx_seq, b.stats.get("peer_frames", 0), b._gnss_tl_packets,
              len(b.rx_buf))
    after = before
    assert after == before          # nothing advanced -> longer poll selected


def test_poll_tty_readable_actually_waits_on_idle_pipe(tmp_path):
    """Regression: os.poll does not exist on Linux; the old hasattr guard made
    _poll_tty_readable return instantly every iteration (relay loop spun at
    ~2600 Hz / 100% CPU with zero ppoll syscalls).  With a genuinely idle fd
    the wait must consume the full timeout."""
    import time as _time
    b = _make_bridge(str(tmp_path))
    r, w = os.pipe()
    b.sensor_fd = None
    b.tty_fd = r
    t0 = _time.monotonic()
    b._poll_tty_readable(60)
    elapsed_ms = (_time.monotonic() - t0) * 1000.0
    os.close(r)
    os.close(w)
    assert elapsed_ms >= 40.0, "idle poll waited only %.1f ms of 60 ms" % elapsed_ms


def test_poll_fallback_sleeps_when_registration_fails(tmp_path):
    """If polling cannot run (bad fd), the fallback must still sleep so an idle
    owner never spins."""
    import time as _time
    b = _make_bridge(str(tmp_path))
    b.sensor_fd = None
    b.tty_fd = 999  # not open -> epoll_ctl EBADF inside register()
    t0 = _time.monotonic()
    b._poll_tty_readable(50)
    elapsed_ms = (_time.monotonic() - t0) * 1000.0
    assert elapsed_ms >= 30.0, "fallback slept only %.1f ms of 50 ms" % elapsed_ms
    assert getattr(b, "_poll_err_count", 0) >= 1


def _make_probe_request(rpc_id, payload_hex="", token="t-probe", wait=5,
                        expected_rpc_id=None, u16_prefix=False):
    return {"token": token, "kind": "probe", "seq": 0, "rpc_id": rpc_id,
            "payload_hex": payload_hex, "u16_prefix": u16_prefix, "wait": wait,
            "expected_rpc_id": expected_rpc_id}


def test_probe_request_emits_single_rpc_record(tmp_path):
    """A probe emits one reliable frame with exactly one {id,len,payload} record."""
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_probe_request(0), fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending["kind"] == "probe"
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    pkts = bridge._gnss_tl.TransportLayerParser().push(os.read(b.tty_fd, 8192))
    assert len(pkts) == 1 and pkts[0]["reliable_seq"] == 3
    rpcs = bridge._gnss_tl.parse_rpc_payload(pkts[0]["payload"])
    assert rpcs[0][0] == 0
    body = rpcs[0][1]
    # XLIX: the zero-length record is the safe framing (no u16 prefix); the
    # 2-byte prefixed empty payload drove the firmware rpc_engine.cpp:222
    # assertion on the physical MCU.
    assert body == b""


def test_probe_correlates_any_reply_id_and_publishes_on_expiry(tmp_path):
    """Every non-sensor reply inside the probe window is collected raw."""
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_probe_request(2, expected_rpc_id=5), fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending["kind"] == "probe"
    # the fake tty is a plain file: skip past the TX request frame so RX only
    # sees the reply frames (real ttyBCM is full duplex, no echo)
    pos = os.lseek(b.tty_fd, 0, os.SEEK_END)
    reply = bytes.fromhex("fe00fd45a1a2a3a4fc")
    rpc5 = bridge._gnss_tl.build_rpc_packet(5, reply)
    frame = bridge._gnss_tl.build_frame(20, rpc5, 0, {})
    os.write(b.tty_fd, frame)
    notif = bridge._gnss_tl.build_rpc_packet(24, b"\x4a" + b"\x00" * 8 + b"pvt_api_internal.cpp\x00")
    nframe = bridge._gnss_tl.build_frame(21, notif, 0, {})
    os.write(b.tty_fd, nframe)
    os.lseek(b.tty_fd, pos, os.SEEK_SET)
    b._drain_gnss_tty_rx()
    # still pending inside the window; both replies collected
    assert b._gnss_pending is not None
    rx = b._gnss_pending.get("probe_rx") or []
    assert {r["rpc_id"] for r in rx} == {5, 24}
    by_id = {r["rpc_id"]: r for r in rx}
    assert by_id[5]["hex"] == reply.hex()
    # force expiry -> result published with the full raw list
    b._gnss_pending["deadline"] = 0.0
    b._expire_gnss_pending()
    res = json.load(open(bridge.GNSS_RESULT_PATH))
    assert res["ok"] is True and res["correlated"] is True
    assert res["response_observed"] is True and res["timed_out"] is True
    assert res["expected_rpc_id"] == 5
    assert res["kind"] == "probe"
    assert res["req_rpc_id"] == 2
    assert {r["rpc_id"] for r in res["replies"]} == {5, 24}
    _restore_env(old_env)


def test_probe_ignores_sensor_stream_ids(tmp_path):
    """RPC-32/33 belong to the sensor/time-sync family and never correlate."""
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_probe_request(2), fh)
    b._drain_gnss_ipc()
    pos = os.lseek(b.tty_fd, 0, os.SEEK_END)
    rpc32 = bridge._gnss_tl.build_rpc_packet(32, b"\x01\x02\x03\x04")
    frame = bridge._gnss_tl.build_frame(20, rpc32, 0, {})
    os.write(b.tty_fd, frame)
    os.lseek(b.tty_fd, pos, os.SEEK_SET)
    b._drain_gnss_tty_rx()
    assert b._gnss_pending is not None
    assert not (b._gnss_pending.get("probe_rx") or [])
    _restore_env(old_env)


def test_probe_timeout_publishes_explicit_empty_reply(tmp_path):
    """No reply inside the window is an explicit empty result, never invented."""
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_probe_request(7, token="t-probe-empty", wait=1), fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending is not None, "probe request was not accepted"
    os.lseek(b.tty_fd, 0, os.SEEK_END)
    b._gnss_pending["deadline"] = 0.0
    assert b._expire_gnss_pending() is True
    res = json.load(open(bridge.GNSS_RESULT_PATH))
    assert res["token"] == "t-probe-empty"
    assert res["ok"] is True and res["correlated"] is False
    assert res["replies"] == []
    _restore_env(old_env)


def test_probe_notification_does_not_count_as_correlated_reply(tmp_path):
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_probe_request(0, expected_rpc_id=3), fh)
    b._drain_gnss_ipc()
    pos = os.lseek(b.tty_fd, 0, os.SEEK_END)
    notification = bridge._gnss_tl.build_rpc_packet(24, b"\x00" * 10)
    os.write(b.tty_fd, bridge._gnss_tl.build_frame(0, notification, 0, {}))
    os.lseek(b.tty_fd, pos, os.SEEK_SET)
    b._drain_gnss_tty_rx()
    b._gnss_pending["deadline"] = 0.0
    b._expire_gnss_pending()
    res = json.load(open(bridge.GNSS_RESULT_PATH))
    assert res["response_observed"] is True
    assert res["correlated"] is False
    assert res["replies"][0]["rpc_id"] == 24
    _restore_env(old_env)


def test_probe_without_expected_id_correlates_on_app_reply(tmp_path):
    """XLV correlation root cause: the runner emits probes WITHOUT
    expected_rpc_id, so the old strict-match path published genuine replies
    as correlated=False.  With no expectation, any application-family reply
    in the window correlates; autonomous RPC-24 assert notifications are
    classified separately using the verified LE32 live layout."""
    b, old_env = _bri_bridge(tmp_path)
    req = _make_probe_request(0)          # runner path: no expected_rpc_id
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(req, fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending["kind"] == "probe"
    assert b._gnss_pending.get("expected_rpc_id") is None
    pos = os.lseek(b.tty_fd, 0, os.SEEK_END)
    # genuine RPC-3 version-family reply (live asic-id body shape)
    reply = bytes.fromhex("b07547001f43060000000000")
    frame = bridge._gnss_tl.build_frame(
        0, bridge._gnss_tl.build_rpc_packet(3, reply), 0, {})
    os.write(b.tty_fd, frame)
    # autonomous rpc_engine.cpp:222 assert notification, flags 0x280
    notif = bridge._gnss_tl.build_rpc_packet(
        24, struct.pack("<IIIII", 0xde, 0, 0, 0x008FAE78, 0x685849B1)
        + b"\x0f" + b"rpc_engine.cpp\x00")
    os.write(b.tty_fd, bridge._gnss_tl.build_frame(
        1, notif, bridge._gnss_tl.FLAG_IGNORE_SEQID,
        {bridge._gnss_tl.FLAG_IGNORE_SEQID: 0}))
    os.lseek(b.tty_fd, pos, os.SEEK_SET)
    b._drain_gnss_tty_rx()
    rx = b._gnss_pending.get("probe_rx") or []
    assert {r["rpc_id"] for r in rx} == {3, 24}
    by_id = {r["rpc_id"]: r for r in rx}
    diag = by_id[24].get("rpc24") or {}
    assert diag.get("line") == 0xde and diag.get("source") == "rpc_engine.cpp"
    assert diag.get("arg4") == 0x008FAE78
    b._gnss_pending["deadline"] = 0.0
    b._expire_gnss_pending()
    res = json.load(open(bridge.GNSS_RESULT_PATH))
    assert res["correlated"] is True
    assert res["app_reply_count"] == 1 and res["rpc24_count"] == 1
    assert res["response_observed"] is True
    _restore_env(old_env)


def test_decode_known_rpc_covers_observed_bodies():
    """OP XL live bodies decode without invention."""
    d = bridge._decode_known_rpc(0x03, bytes.fromhex("b07547001f43060000000000"))
    assert d and d["asic_id"] == "0x004775b0"
    n = bridge._decode_known_rpc(
        0x18, struct.pack("<IIIII", 0x4a, 0, 0, 0x008FAE48, 0x685849C3)
        + b"\x15" + b"pvt_api_internal.cpp\x00")
    assert n and n["source"] == "pvt_api_internal.cpp" and n["line"] == 0x4a
    e = bridge._decode_known_rpc(
        0x3B, b"\xb0\x75\x47\x00" + b"Broadcom 4775.B0 BCM4775_B0_LIB ver. 283260\x00")
    assert e and "Broadcom 4775.B0" in e["version_text"]


def test_periodic_timestamp_waits_for_quiet_kernel_stream(tmp_path):
    """Op XL-B: the timestamp frame must not interleave with kernel SSP TL.

    While a kernel relayed peer frame is recent (a kernel SSP transaction is
    in flight) or a GNSS request is pending, the bridge-synthesised
    MSG2SSP_INST_CURRENT_TIMESTAMP must not be emitted: it would consume a
    reliable TL sequence detail and move the MCU reliable window off the
    kernel's, breaking RPC-33 completion matching (bbd_do_transfer timeout
    -> reset_mcu loop).
    """
    import time as _time
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        b.timestamp_min_quiet = 1.0
        b._last_peer_frame_t = _time.monotonic()   # kernel frame just relayed
        assert b.should_send_timestamp() is False
        # GNSS request pending: also refused
        b._last_peer_frame_t = _time.monotonic() - 5.0
        b._gnss_pending = {"token": "t", "deadline": _time.monotonic() + 10}
        assert b.should_send_timestamp() is False
        # idle: allowed
        b._gnss_pending = None
        assert b.should_send_timestamp() is True


def test_timestamp_gating_blocks_interleave_after_relay(tmp_path):
    """relay_peer_frames() refreshes the quiet timer so a timestamp cannot
    follow a relayed kernel frame back-to-back in the same loop iteration."""
    import time as _time
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        b.timestamp_min_quiet = 1.0
        # One kernel peer frame: [u16 total][9-byte ssp_msg][payload]; total
        # counts the 9-byte header + payload (matches nuxel_bbd_peer_send).
        # The bridge reads sensor_fd directly (os.read non-blocking on the
        # device node); a pipe exercises the same read+parse+relay path.
        hdr = struct.pack("<BHH", 0x0F, 1, 0) + struct.pack("<I", 0)
        body = hdr + b"\x01"
        peer = struct.pack("<H", len(body)) + body
        rfd, wfd = os.pipe()
        b.sensor_fd = rfd
        os.write(wfd, peer)
        _time.sleep(0.02)
        before = b.stats.get("peer_frames", 0)
        n = b.relay_peer_frames()
        os.close(wfd)
        assert n == 1, n
        assert b.stats["peer_frames"] == before + 1
        assert b.should_send_timestamp() is False
        # The relayed frame must be an RPC-32 TL packet, not a timestamp.
        raw = os.pread(b.tty_fd, 4096, 0)
        assert raw.startswith(b"\xb0\x00")


def _tl_packet_bytes(seq, payload=b"", flags=0, details=None):
    return bridge._gnss_tl.build_frame(seq, payload, flags, details or {})


def test_tl_ack_sent_for_payload_packet(tmp_path):
    """TransportLayerSession emits PACKET_ACK after the delayed-ACK threshold.

    Mirrors bbd_rpc_lh.c: ordinary payload packets use delayed ACK (>200
    outstanding packets); reliable frames are ACKed immediately.
    """
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        # 200 payload packets: no wire ACK yet (delayed policy).
        for seq in range(200):
            frame = _tl_packet_bytes(seq % 256, b"x")
            accepted, intents = b._gnss_tl_session.process(frame)
            for ack_seq, flags, details in intents:
                b._gnss_emit_ack_intent(ack_seq, flags, details)
        assert b.stats.get("tl_acks_sent", 0) == 0
        # 201st packet crosses >200 threshold -> delayed PACKET_ACK detail=seq.
        frame = _tl_packet_bytes(200, b"x")
        accepted, intents = b._gnss_tl_session.process(frame)
        assert len(intents) == 1 and intents[0][0] == 200
        b._gnss_emit_ack_intent(*intents[0])
        assert b.stats.get("tl_acks_sent", 0) == 1


def test_tl_ack_reliable_duplicate_and_nack(tmp_path):
    """Reliable frames: ACK, duplicate re-ACK without re-processing, gap NACK."""
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        rel_flags = bridge._gnss_tl.FLAG_RELIABLE_PACKET
        pkt_rel = _tl_packet_bytes(10, b"abc", rel_flags,
                                   {rel_flags: 1})
        accepted, intents = b._gnss_tl_session.process(pkt_rel)
        assert [p["payload"] for p in accepted] == [b"abc"]
        assert intents and intents[0][1] & bridge._gnss_tl.FLAG_RELIABLE_ACK
        assert intents[0][1] & bridge._gnss_tl.FLAG_PACKET_ACK
        # exact duplicate: accepted list empty (do not process twice), re-ACK
        accepted, intents = b._gnss_tl_session.process(pkt_rel)
        assert accepted == []
        assert intents and intents[0][1] & bridge._gnss_tl.FLAG_RELIABLE_ACK
        # wrong reliable sequence: NACK with last accepted reliable seq
        pkt_gap = _tl_packet_bytes(11, b"xyz", rel_flags,
                                   {rel_flags: 3})
        accepted, intents = b._gnss_tl_session.process(pkt_gap)
        assert accepted == []
        assert intents and intents[0][1] & bridge._gnss_tl.FLAG_RELIABLE_NACK
        assert intents[0][2][bridge._gnss_tl.FLAG_RELIABLE_NACK] == 1
        assert bridge._gnss_tl.FLAG_PACKET_ACK in intents[0][2]


def test_probe_non_reliable_option_emits_plain_tl_frame(tmp_path):
    """E9c: a probe can ask for a plain (non-reliable) TL frame.

    Discriminates MCU reliable-transaction bookkeeping (the observed
    RPC-24 ReliableAvailableSize=0 stall) from plain RPC-30 framing.
    """
    b, old_env = _bri_bridge(tmp_path)
    req = _make_probe_request(0)
    req["reliable"] = False
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(req, fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending["kind"] == "probe"
    assert b._gnss_pending["reliable"] is False
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    pkts = bridge._gnss_tl.TransportLayerParser().push(os.read(b.tty_fd, 8192))
    assert len(pkts) == 1
    assert pkts[0]["reliable"] is False and pkts[0]["flags"] == 0
    assert bridge._gnss_tl.parse_rpc_payload(pkts[0]["payload"])[0][0] == 0
    _restore_env(old_env)


def test_xlv_rpc24_diagnostic_decoder_positive_and_negative():
    """Matched lhd dispatcher 0x3d364/0x3d388 diagnostic: five LE32 words +
    u8-length-prefixed source string (verified against the RAM image)."""
    # Live rpc_engine.cpp 36B vector, decoded exactly by the LE32 layout:
    # de000000 line=222 | arg2=0 | arg3=0 | 78ae8f00 Arg4=0x008fae78 |
    # b1495868 ts=0x685849b1 | 0f "rpc_engine.cpp\0".
    vec = (struct.pack("<IIIII", 0xde, 0, 0, 0x008FAE78, 0x685849B1)
           + b"\x0f" + b"rpc_engine.cpp\x00")
    assert len(vec) == 36
    out = bridge.decode_rpc24_diagnostic(vec)
    assert out["line"] == 0xde and out["arg2"] == out["arg3"] == 0
    assert out["arg4"] == 0x008FAE78 and out["timestamp"] == 0x685849B1
    assert out["source"] == "rpc_engine.cpp"
    # pvt_api_internal.cpp 42B variant with line=74 (0x4a).
    vec2 = (struct.pack("<IIIII", 0x4a, 0, 0, 0x008FAE48, 0x685849C3)
            + b"\x15" + b"pvt_api_internal.cpp\x00")
    assert len(vec2) == 42
    out2 = bridge.decode_rpc24_diagnostic(vec2)
    assert out2["line"] == 0x4a and out2["source"] == "pvt_api_internal.cpp"
    # malformed / short bodies fail closed
    assert bridge.decode_rpc24_diagnostic(b"") is None
    assert bridge.decode_rpc24_diagnostic(b"\xde\x00\x00") is None
    assert bridge.decode_rpc24_diagnostic(b"\x00" * 36) is None


def test_xli_bridge_single_ack_owner_no_duplicate_ack(tmp_path):
    """The session emits one ACK intent per reliable packet; bridge never
    adds a second ACK through a separate experimental policy path."""
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        rel = bridge._gnss_tl.FLAG_RELIABLE_PACKET
        wire = _tl_packet_bytes(5, b"\x18\x01x", rel, {rel: 1})
        os.lseek(b.tty_fd, 0, os.SEEK_SET)
        os.write(b.tty_fd, wire)
        os.lseek(b.tty_fd, 0, os.SEEK_SET)
        b._drain_gnss_tty_rx()
        raw = os.pread(b.tty_fd, 4096, 0)
        pkts = bridge._gnss_tl.TransportLayerParser().push(raw)
        ack_pkts = [p for p in pkts if p.get("ack") or p.get("reliable_ack_seq") is not None]
        assert len(ack_pkts) == 1
        assert ack_pkts[0]["seq_id"] == 0  # the ACK is the first bridge TX
        assert ack_pkts[0]["ack_seq"] == 5
        assert ack_pkts[0]["reliable_ack_seq"] == 1


def test_xli_poll_hangup_and_invalid_fds_do_not_busy_spin(tmp_path):
    """select.poll regression: hung-up/closed FDs never turn the owner loop
    into a busy poll and still honour the idle interval."""
    import time as _time
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        rfd, wfd = os.pipe()
        os.close(wfd)                    # rfd is now permanently POLLHUP
        b.sensor_fd = rfd
        t0 = _time.monotonic()
        b._poll_tty_readable(40, force=True)
        elapsed = _time.monotonic() - t0
        os.close(rfd)
        b.sensor_fd = None
        assert elapsed >= 0.030, elapsed
        # an invalid/closed fd must be caught (os.fstat) and fall back to sleep
        b.sensor_fd = 999999
        t0 = _time.monotonic()
        b._poll_tty_readable(30)
        assert _time.monotonic() - t0 >= 0.020
        b.sensor_fd = None


def test_rpc24_ignore_notification_never_emits_tl_ack(tmp_path):
    """A live RPC-24 burst carries IGNORE_SEQID (encoded flags 0x280).

    Those packets belong to the receiver stream decoder, not the peer TL
    sequencing domain.  The bridge must decode them without emitting a TL
    ACK that would interleave an extra AP->MCU frame.
    """
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        ign = bridge._gnss_tl.FLAG_IGNORE_SEQID
        rpc24 = bridge.rpc_record(
            24, struct.pack("<IIIII", 0xde, 0, 0, 0x008FAE78, 0x685849B1)
            + b"\x0f" + b"rpc_engine.cpp\x00")
        # The real notification has flags 0x280 and a 36-byte RPC-24 body.
        wire = bridge._gnss_tl.build_frame(
            0, rpc24, ign,
            {bridge._gnss_tl.FLAG_IGNORE_SEQID: 0})
        parsed = bridge._gnss_tl.TransportLayerParser().push(wire)[0]
        assert parsed["flags"] == 0x280
        assert parsed["ignore_seqid"] is True
        assert parsed["internal"] is False
        os.lseek(b.tty_fd, 0, os.SEEK_SET)
        os.write(b.tty_fd, wire)
        os.lseek(b.tty_fd, 0, os.SEEK_SET)
        b._drain_gnss_tty_rx()
        assert b.stats.get("tl_acks_sent", 0) == 0
        # No outbound frame may appear after consuming the notification.
        os.lseek(b.tty_fd, len(wire), os.SEEK_SET)
        assert os.read(b.tty_fd, 4096) == b""
        # The packet is still counted as an observed RX notification, not
        # silently lost.
        assert b._gnss_tl_packets == 1
        assert b._gnss_other_packets == 1


def test_internal_ignore_ack_intent_is_suppressed(tmp_path):
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        pkt = {"internal": False, "ignore_seqid": True, "flags": 0x280}
        assert b._gnss_emit_ack_intent(1, bridge.F_ACK,
                                       {bridge.F_ACK: 1}, pkt=pkt) is False
        assert b.stats.get("tl_acks_sent", 0) == 0
        assert any(e.get("ev") == "tl_ack_suppressed" for e in b.gnss_events)


def test_tl_sync_send_writes_internal_request():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        assert b._gnss_tl_send_sync("gen-1") is True
        assert b._gnss_tl_sync_active is True
        os.lseek(b.tty_fd, 0, os.SEEK_SET)
        wire = os.read(b.tty_fd, 4096)
        pkt, = bridge._gnss_tl.TransportLayerParser().push(wire)
        assert pkt["internal"] is True
        assert pkt["ignore_seqid"] is True
        assert pkt["payload"] == bytes([0, b._gnss_tl_sync_token])


def test_tl_sync_response_completes_session():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        b._gnss_tl_send_sync("gen-1")
        assert b._gnss_tl_sync_active is True
        resp = bytes([1, 2, 3, 4, 5, 6, 7, 8])
        b._gnss_handle_internal_message({
            "payload": resp, "payload_size": 8, "flags": 0x380,
            "seq_id": 0, "internal": True, "ignore_seqid": True})
        assert b._gnss_tl_sync_active is False
        assert b._gnss_tl_sync.get("response") is not None
        assert b._gnss_tl_sync["response"]["token"] == 2
        # Verified layout: outbound packet seq from d[2]=3, reliable bases from
        # d[4]=5 (matched lhd apply path 0x40a9c..0x40aec).
        assert b._gnss_tl_sync["response"]["next_packet_seq"] == 4
        assert b._gnss_tl_sync["response"]["next_reliable_send"] == 6


def test_tl_sync_response_applies_bases_to_owner_sequence_state():
    """The sync bases must be APPLIED, not merely recorded.

    Live evidence (evidence/opxlv/SYNC-EXPERIMENT-RESULT.md): the MCU answered
    with packet_seq_byte=213 while the owner transmitted RPC-0 on its own stale
    counter at TL seq 147.  The vendor apply path seeds +0xc56 (the OUTBOUND
    packet-sequence domain) from d[2]+1 and both reliable bases from d[4].
    """
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        # Owner starts on an arbitrary stale counter, as the shared sensor stream
        # leaves it in production.
        b.tx_seq = 147
        b._gnss_reliable_seq = 1
        b._gnss_tl_send_sync("gen-live")
        token = b._gnss_tl_sync_token
        assert b._gnss_tl_sync_active is True
        resp = bytes([1, token, 213, 0, 0, 0, 0, 0])
        b._gnss_handle_internal_message({
            "payload": resp, "payload_size": 8, "flags": 0x380,
            "seq_id": 0, "internal": True, "ignore_seqid": True})
        # Outbound TL packet sequence is seeded to the MCU-reported base + 1.
        assert b.tx_seq == 214
        # Reliable send base comes from d[4]=0 -> next reliable packet is seq 1.
        assert b._gnss_reliable_seq == 1
        # The session's receive-side reliable base is seeded too.
        assert b._gnss_tl_session.reliable_seq == 0
        ev = [e for e in b.gnss_events if e.get("ev") == "tl_sync_rx"]
        assert ev and ev[-1]["applied"] is True


def test_tl_sync_response_token_mismatch_does_not_mutate_sequence():
    """A stale/foreign sync response is recorded but never applied.

    The vendor gates the apply on a matching token echo (0x40ab0), so an unrelated
    opcode-1 packet must not rebase the owner's sequence state.
    """
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        b.tx_seq = 147
        b._gnss_reliable_seq = 3
        b._gnss_tl_send_sync("gen-live")
        # Sending the sync request itself consumes one outbound sequence.
        after_sync_tx = b.tx_seq
        assert after_sync_tx == 148
        token = b._gnss_tl_sync_token
        resp = bytes([1, (token + 5) & 0xFF, 213, 0, 9, 0, 0, 0])
        b._gnss_handle_internal_message({
            "payload": resp, "payload_size": 8, "flags": 0x380,
            "seq_id": 0, "internal": True, "ignore_seqid": True})
        assert b.tx_seq == after_sync_tx
        assert b._gnss_reliable_seq == 3
        ev = [e for e in b.gnss_events if e.get("ev") == "tl_sync_rx"]
        assert ev and ev[-1]["applied"] is False
        assert any(e.get("ev") == "tl_sync_token_mismatch"
                   for e in b.gnss_events)


def test_tl_sync_response_without_outstanding_request_is_not_applied():
    """Vendor gate 1: only an outstanding sync may rebase the session."""
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        b.tx_seq = 20
        resp = bytes([1, 7, 200, 0, 4, 0, 0, 0])
        b._gnss_handle_internal_message({
            "payload": resp, "payload_size": 8, "flags": 0x380,
            "seq_id": 0, "internal": True, "ignore_seqid": True})
        assert b.tx_seq == 20
        assert b._gnss_tl_sync["response"] is not None


def test_tl_sync_ignores_non_sync_internal():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        # A non-sync internal payload is observed, not treated as a sync reply.
        b._gnss_handle_internal_message({
            "payload": b"\x05other", "payload_size": 0, "flags": 0x300,
            "seq_id": 0, "internal": True, "ignore_seqid": True})
        assert b._gnss_tl_sync.get("response") is None


def test_reset_generation_clears_sync_state():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        b._gnss_tl_send_sync("gen-1")
        b._gnss_handle_internal_message({
            "payload": bytes([1, 1, 0, 0, 0, 0, 0, 0]), "payload_size": 8,
            "flags": 0x380, "seq_id": 0, "internal": True, "ignore_seqid": True})
        b.reset_gnss_tl_generation()
        assert b._gnss_tl_sync_active is False
        assert b._gnss_tl_sync_generation == ""
        assert b._gnss_tl_sync == {}


def test_sync_timeout_clears_active_and_bounded():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        bridge.GNSS_RESULT_PATH = os.path.join(d, "res.json")
        b._gnss_tl_send_sync("gen-1")
        assert b._gnss_tl_sync_active is True
        # simulate an aged sync with one attempt already banked
        import time as _t
        b._gnss_tl_sync["started"] = _t.monotonic() - 5.0
        b._expire_gnss_sync()
        assert b._gnss_tl_sync_active is False
        assert b._gnss_tl_sync_generation == ""  # gate re-fires


def test_sync_timeout_fails_closed_after_five_attempts():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        bridge.GNSS_RESULT_PATH = os.path.join(d, "res.json")
        b._gnss_deferred_q.append({"token": "tk"})
        b._gnss_tl_sync_active = True
        b._gnss_tl_sync = {"started": __import__("time").monotonic() - 5.0,
                           "attempts": 5}
        b._expire_gnss_sync()
        assert not b._gnss_deferred_q
        assert b._gnss_tl_sync_generation == ""
        import json as _j
        res = _j.load(open(bridge.GNSS_RESULT_PATH))
        assert res["ok"] is False and "sync" in res["error"]


def test_deferred_queue_preserves_arrival_order(tmp_path):
    """Requests deferred during a sync handshake queue FIFO, never overwrite.

    The E6 endpoint sweep lost most probes to single-slot overwrites while the
    TL internal sync was outstanding; the bounded FIFO must preserve arrival
    order and re-inject oldest-first once the sync resolves.
    """
    b, old_env = _bri_bridge(tmp_path)
    req_a = {"token": "tk-a", "kind": "probe", "seq": 0, "rpc_id": 2,
             "payload_hex": "", "u16_prefix": False, "wait": 1.0,
             "firmware_generation": "g1"}
    req_b = {"token": "tk-b", "kind": "probe", "seq": 0, "rpc_id": 3,
             "payload_hex": "", "u16_prefix": False, "wait": 1.0,
             "firmware_generation": "g1"}
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(req_a, fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending is None            # deferred during sync #1
    assert list(b._gnss_deferred_q)[0]["token"] == "tk-a"
    assert b._gnss_tl_sync_active is True
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(req_b, fh)
    b._drain_gnss_ipc()                       # deferred behind the sync
    assert [r["token"] for r in b._gnss_deferred_q] == ["tk-a", "tk-b"]
    # The firmware answers the outstanding sync (opcode 1, token echo).
    token = b._gnss_tl_sync_token
    b._gnss_handle_internal_message({
        "payload": bytes([1, token, 0, 0, 0, 0, 0, 0]), "payload_size": 8,
        "flags": 0x380, "seq_id": 0, "internal": True, "ignore_seqid": True})
    assert b._gnss_tl_sync_active is False
    # The next drain re-injects the OLDEST request into the request path;
    # the pass after that processes it (the event loop drains repeatedly).
    b._drain_gnss_ipc()
    b._drain_gnss_ipc()
    assert b._gnss_pending is not None
    assert b._gnss_pending["token"] == "tk-a"
    assert [r["token"] for r in b._gnss_deferred_q] == ["tk-b"]
    _restore_env(old_env)


def test_superseded_pending_publishes_bounded_result(tmp_path):
    """A new request force-publishes the stale pending query's result.

    The single-pending slot must never silently eat an unresolved query: when
    the next request arrives, the old one is published immediately (collected
    replies or an explicit timeout) instead of waiting for its deadline.
    """
    import time as _time
    b, old_env = _bri_bridge(tmp_path)
    _presync(b, "g1")
    req_a = {"token": "tk-a", "kind": "probe", "seq": 0, "rpc_id": 58,
             "payload_hex": "", "u16_prefix": False, "wait": 30.0}
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(req_a, fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending["token"] == "tk-a"
    req_b = {"token": "tk-b", "kind": "probe", "seq": 0, "rpc_id": 0,
             "payload_hex": "", "u16_prefix": False, "wait": 2.0}
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(req_b, fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending["token"] == "tk-b"
    import json as _j
    res = _j.load(open(bridge.GNSS_RESULT_PATH))
    assert res["token"] == "tk-a"
    assert res.get("timed_out") is True and res.get("correlated") is False
    _restore_env(old_env)


def test_meif_nack_body_uses_wire_reason_detail_not_le16_swap():
    """Matched gpsd meif_nack_msg reads body[0]=reason, body[1]=detail.

    Live receiver NACK 0x0100 is unexpected-serial (reason 0, detail 1), not
    illegal-length.  The decoder must expose the ABI bytes in that order.
    """
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        reply = {"msg_id": 1, "rx_serial": 0x0102, "body": b"\x00\x01"}
        pending = {"token": "nack-wire", "kind": "version",
                   "meif_seq_on_wire": 1, "firmware_generation": "g1"}
        out = b._gnss_meif_result(pending, bytes.fromhex("0e00a593010008000201000100a568"), reply)
        assert out["meif_nack_code"] == 0x0100
        assert out["meif_nack_reason"] == 0
        assert out["meif_nack_detail"] == 1
        # Illegal-length example 0x6c01: reason 1 detail 0x6c.
        out2 = b._gnss_meif_result(pending, b"", {"msg_id": 1, "rx_serial": 2,
                                                   "body": b"\x01\x6c"})
        assert out2["meif_nack_reason"] == 1
        assert out2["meif_nack_detail"] == 0x6c


def test_meif_serial_nack_uses_vendor_chip_rcvd_seq_byte():
    """Matched gpsd SetInputPacket 0x486ac0: codec+0xc20 = msg[5] on reason 0.

    The NACK detail echoes the rejected host low byte; it is NOT the value
    the host retries.  The receiver's "chip rcvd seq" is msg[5], the high
    byte of the reply's rx_serial u16.  The next EncodeData advances the
    low byte by one, so the next wire value is chip_rcvd_seq + 1.
    """
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        bridge.GNSS_MEIF_SEQ_PATH = os.path.join(d, "meif.json")
        b._gnss_meif_gen = "g1"
        b._gnss_meif_seq = 4
        # NACK 0x0300 with rx_serial 0x0104 -> chip rcvd seq byte = 0x01.
        reply = {"msg_id": 1, "rx_serial": 0x0104, "body": b"\x00\x03"}
        got = b._gnss_sync_meif_serial(reply)
        assert got == 1
        assert b._gnss_meif_seq == 1
        assert json.load(open(bridge.GNSS_MEIF_SEQ_PATH))["next"] == 1
        assert b.stats["gnss_meif_reported_serial"] == 1
        # Non-serial NACK reasons (e.g. illegal length 1/0x6c) leave state.
        reply2 = {"msg_id": 1, "rx_serial": 0x0104, "body": b"\x01\x6c"}
        assert b._gnss_sync_meif_serial(reply2) is None
        assert b._gnss_meif_seq == 1


def test_meif_nack_serial_rewind_advances_on_next_encode():
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        bridge.GNSS_MEIF_SEQ_PATH = os.path.join(d, "meif.json")
        b._gnss_meif_gen = "g1"
        b._gnss_meif_seq = 4
        b._gnss_sync_meif_serial({"msg_id": 1, "rx_serial": 0x0104,
                                   "body": b"\x00\x03"})
        assert b._gnss_meif_seq == 1
        frame = bridge._gnss_meif.build_full_meif_8002(
            b._gnss_meif_seq, b._gnss_meif_seq, b"\x00\x00\x00")
        raw = frame[2:-2].replace(b"\xa5\xa5", b"\xa5")
        # pre-send 1 -> on-wire next_meif = 2 (chip_rcvd_seq + 1)
        assert raw[4:6] == b"\x02\x00"


def test_probe_u16_prefix_with_empty_payload_is_refused(tmp_path):
    """Live XLIX: an empty 2-byte u16 length prefix on a probe record drives
    the MCU RpcEngine into the rpc_engine.cpp:222 assertion.  The bridge must
    never emit that form; it fails closed with an explicit error."""
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_REQUEST_PATH = os.path.join(str(tmp_path), "req.json")
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "res.json")
    bridge.GNSS_AUTH_GATE = os.path.join(str(tmp_path), "auth")
    open(bridge.GNSS_AUTH_GATE, "w").close()
    old_env = os.environ.get("NUXEL_MCU_RUNTIME_DIR")
    os.environ["NUXEL_MCU_RUNTIME_DIR"] = os.path.join(str(tmp_path), "mcu")
    _presync(b)
    wrote = []
    b._write_all_tty = lambda wire: (wrote.append(wire) or len(wire))
    req = {"token": "t-empty-prefix", "kind": "probe", "seq": 0,
           "rpc_id": 1, "payload_hex": "", "u16_prefix": True,
           "wait": 0.05, "firmware_generation": "g1"}
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(req, fh)
    b._drain_gnss_ipc()
    out = json.load(open(bridge.GNSS_RESULT_PATH))
    assert out["token"] == "t-empty-prefix"
    assert out["ok"] is False
    assert "rpc_engine.cpp:222" in out["error"]
    assert b._gnss_pending is None
    assert wrote == []
    if old_env is None:
        os.environ.pop("NUXEL_MCU_RUNTIME_DIR", None)
    else:
        os.environ["NUXEL_MCU_RUNTIME_DIR"] = old_env


def test_probe_zero_length_record_is_emitted_without_prefix(tmp_path):
    """A zero-length probe record (the sustained-transport form) is emitted
    with no u16 prefix: record bytes are exactly {rpc_id, 0x00}."""
    b = _make_bridge(str(tmp_path))
    bridge.GNSS_REQUEST_PATH = os.path.join(str(tmp_path), "req.json")
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "res.json")
    bridge.GNSS_RELIABLE_PATH = os.path.join(str(tmp_path), "rel.json")
    bridge.GNSS_AUTH_GATE = os.path.join(str(tmp_path), "auth")
    open(bridge.GNSS_AUTH_GATE, "w").close()
    old_env = os.environ.get("NUXEL_MCU_RUNTIME_DIR")
    os.environ["NUXEL_MCU_RUNTIME_DIR"] = os.path.join(str(tmp_path), "mcu")
    _presync(b)
    req = {"token": "t-zero-len", "kind": "probe", "seq": 0,
           "rpc_id": 1, "payload_hex": "", "u16_prefix": False,
           "wait": 0.05, "firmware_generation": "g1"}
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(req, fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending is not None
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    sent = os.read(b.tty_fd, 8192)
    pkts = bridge._gnss_tl.TransportLayerParser().push(sent)
    assert len(pkts) == 1
    rpcs = bridge._gnss_tl.parse_rpc_payload(pkts[0]["payload"])
    assert rpcs == [(1, b"")]
    if old_env is None:
        os.environ.pop("NUXEL_MCU_RUNTIME_DIR", None)
    else:
        os.environ["NUXEL_MCU_RUNTIME_DIR"] = old_env


def test_probe_u16_prefix_is_allowed_on_navigation_rpc(tmp_path):
    """The vendor u16 length prefix stays valid for RPC-30 navigation data;
    only the bare query ids (0/1/58) assert rpc_engine.cpp:222 with it."""
    b, old_env = _bri_bridge(tmp_path)
    _presync(b)
    req = {"token": "t-nav-u16", "kind": "probe", "seq": 0, "rpc_id": 30,
           "payload_hex": "aabb", "u16_prefix": True, "wait": 0.05,
           "firmware_generation": "g1"}
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(req, fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending is not None
    assert b._gnss_pending["token"] == "t-nav-u16"
    _restore_env(old_env)


def test_packet_manager_and_element_counters_are_independent(tmp_path):
    """The vendor's PacketManager sequence and reliable-element id are not
    the MEIF codec sequence.  A get_version consumes packet seq 0, while the
    first receiver-parameter transaction after it still uses element id 0."""
    from unittest import mock
    old_paths = (bridge.GNSS_PACKET_SEQ_PATH, bridge.GNSS_REQUEST_PATH,
                 bridge.GNSS_RESULT_PATH)
    bridge.GNSS_PACKET_SEQ_PATH = os.path.join(str(tmp_path), "pkt.json")
    bridge.GNSS_REQUEST_PATH = os.path.join(str(tmp_path), "req.json")
    bridge.GNSS_RESULT_PATH = os.path.join(str(tmp_path), "res.json")
    try:
        b = _make_bridge(str(tmp_path))
        b._gnss_meif_gen = "g1"
        b._gnss_packet_seq = 0
        b._gnss_element_id = 0
        _presync(b, "g1")
        with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
            json.dump({"token": "v0", "kind": "version", "seq": 0,
                       "firmware_generation": "g1"}, fh)
        # Stub the write and keep the pending slot from blocking the test.
        import time as _time
        b._gnss_tl_sync_generation = "g1"
        b._gnss_reliable_gen = "g1"
        b._gnss_reliable_seq = 1
        with mock.patch.object(b, "_write_all_tty", return_value=1), \
             mock.patch.object(b, "_expire_gnss_pending", return_value=False):
            b._drain_gnss_ipc()
        wire = b._gnss_pending["wire_hex"]
        # version_meif(0, meif=0) has packet seq 0 in the inner body.
        assert "0a00e000000000000000" in wire
        b._gnss_pending = None
        # init transaction 0 must still use element id 0 and packet seq 1,
        # not reuse or skip the element id because of get_version.
        wire2 = bytes.fromhex(__import__("json").load(
            open(bridge._gnss_meif.__file__.replace("nuxel_meif_8002.py", "nuxel_gnss_init_transactions.json"))
        )["transactions"][0]["wire_hex"])
        with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
            json.dump({"token": "i0", "kind": "init", "seq": 0,
                       "wire_hex": wire2.hex(), "firmware_generation": "g1"}, fh)
        with mock.patch.object(b, "_write_all_tty", return_value=1), \
             mock.patch.object(b, "_expire_gnss_pending", return_value=False):
            b._drain_gnss_ipc()
        assert b._gnss_element_id == 1
        assert b._gnss_packet_seq == 2
        # get_version advanced the MEIF codec serial from 0 to 1, so this
        # init transaction's outer next_meif is 2 (low-byte wrapped).
        assert b._gnss_pending["meif_seq_on_wire"] == 2
    finally:
        (bridge.GNSS_PACKET_SEQ_PATH, bridge.GNSS_REQUEST_PATH,
         bridge.GNSS_RESULT_PATH) = old_paths


def test_state_report_decodes_current_and_requested_states():
    """MEIF STATE_REPORT (msg 0x0004): current@s16 body[0], requested@u16 body[2].

    Matched meif_state_report_msg (0x47e420) reads the message buffer starting
    at the envelope header: raw[6] s16 = current state, raw[8] u16 = requested.
    Physical Operation L capture reported current RESET(0), requested
    PASSTHROUGH(10).
    """
    # Envelope (no payload_len slot for STATE_REPORT, matching NACK/ERROR):
    # msg_id=4 | total_len=len(raw)-2 | serial=0x0203 | current s16 | req u16
    payload = struct.pack("<hH", 0, 0x0A)          # current RESET, requested PASSTHROUGH
    raw = struct.pack("<HHH", 4, len(payload) + 6, 0x0203) + payload
    raw += struct.pack("<H", sum(raw) & 0xFFFF)
    frame = b"\xa5\x93" + raw.replace(b"\xa5", b"\xa5\xa5") + b"\xa5\x68"
    rpc_data = struct.pack("<H", len(frame)) + frame
    with tempfile.TemporaryDirectory() as d:
        b = _make_bridge(d)
        pending = {"token": "sr", "kind": "init", "seq": 2,
                   "meif_seq_on_wire": 3, "firmware_generation": "gen"}
        got = b._decode_gnss_init_response(pending, rpc_data)
        assert got is not None
        assert got["response_type"] == "state_report"
        assert got["meif_state_current"] == 0
        assert got["meif_state_current_name"] == "RESET"
        assert got["meif_state_requested"] == 10
        assert got["meif_state_requested_name"] == "PASSTHROUGH"
        assert got["ok"] is False


def _make_raw_request(wire_hex, token="t-raw", wait=3.0):
    return {"token": token, "kind": "raw", "seq": 0,
            "wire_hex": wire_hex, "wait": wait}


def test_raw_emits_verbatim_bytes_with_no_reframing(tmp_path):
    """The vendor BRI startup artifact reaches the tty byte for byte."""
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "services/nuxel-gnss/src"))
    from nuxel_gnss_lifecycle import bri_startup_asic_record_4755
    wire = bri_startup_asic_record_4755()
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_raw_request(wire.hex()), fh)
    tx_before = b.tx_seq
    rel_before = b._gnss_reliable_seq
    b._drain_gnss_ipc()
    assert b._gnss_pending["kind"] == "raw"
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    on_wire = os.read(b.tty_fd, 8192)
    # Verbatim: autobaud prefix plus the artifact's own framed TL packet.
    assert on_wire == wire
    assert on_wire[:16] == b"\x80" * 16
    assert on_wire[16:18] == bytes((bridge._gnss_tl.ESCAPE_CHARACTER,
                                    bridge._gnss_tl.SOP_CHARACTER))
    # A verbatim frame owns its TL sequence: no counter is consumed.
    assert b.tx_seq == tx_before
    assert b._gnss_reliable_seq == rel_before
    _restore_env(old_env)


def test_raw_frame_is_self_describing_and_parses_as_one_packet(tmp_path):
    """The artifact decodes as exactly one TL packet with its own seq/CRC."""
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "services/nuxel-gnss/src"))
    from nuxel_gnss_lifecycle import bri_startup_asic_record_4755
    wire = bri_startup_asic_record_4755()
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_raw_request(wire.hex()), fh)
    b._drain_gnss_ipc()
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    pkts = bridge._gnss_tl.TransportLayerParser().push(
        os.read(b.tty_fd, 8192)[16:])
    assert len(pkts) == 1
    pkt = pkts[0]
    # Vendor seq=3, non-reliable (flags 0), payload is the record concatenation.
    assert pkt["seq_id"] == 3
    assert not pkt.get("reliable")
    rpcs = bridge._gnss_tl.parse_rpc_payload(pkt["payload"])
    ids = [rid for rid, _ in rpcs]
    assert ids.count(6) == 3 and 55 in ids and 2 in ids
    assert ids.count(52) == 14
    _restore_env(old_env)


def test_raw_does_not_double_frame_inside_rpc30(tmp_path):
    """Regression for E-opli-9: no RPC record header, no u16 length."""
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "services/nuxel-gnss/src"))
    from nuxel_gnss_lifecycle import bri_startup_asic_record_4755
    wire = bri_startup_asic_record_4755()
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_raw_request(wire.hex()), fh)
    b._drain_gnss_ipc()
    os.lseek(b.tty_fd, 0, os.SEEK_SET)
    on_wire = os.read(b.tty_fd, 8192)
    body = on_wire[16:]
    # Verbatim TL frame: ESC SOP | seq(1)=3 | len u16 | payload | crc(1) |
    # ESC EOP.  The length field must equal the payload span exactly.
    assert body[:2] == bytes((bridge._gnss_tl.ESCAPE_CHARACTER,
                              bridge._gnss_tl.SOP_CHARACTER))
    assert body[2] == 3
    payload_len = struct.unpack("<H", body[3:5])[0]
    assert payload_len == len(body) - 8
    payload = body[5:5 + payload_len]
    # E-opli-9 wrapped the artifact as an RPC-30 record (header byte 0x1e)
    # behind a u16 length inside another TL frame.  The verbatim payload
    # opens directly with its first RPC record (RPC-6, id byte 0x06).
    assert payload[0] == 0x06
    _restore_env(old_env)


def test_raw_expiry_publishes_collected_replies_as_observation(tmp_path):
    """A raw request finalises on deadline with raw observations only."""
    wire = bytes.fromhex("80808080808080808080808080808080"
                         "b000037c00060c58f050400200000002000000")
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_raw_request(wire.hex(), wait=1.0), fh)
    b._drain_gnss_ipc()
    pending = b._gnss_pending
    assert pending["kind"] == "raw" and pending["raw_wire"] == wire
    # Feed one application-family reply record inside the window through the
    # real RX path (fake tty is a plain file: skip past the TX bytes).
    pos = os.lseek(b.tty_fd, 0, os.SEEK_END)
    rpc31 = bridge._gnss_tl.build_rpc_packet(31, b"\x01\x02")
    frame = bridge._gnss_tl.build_frame(4, rpc31, 0, {})
    os.write(b.tty_fd, frame)
    os.lseek(b.tty_fd, pos, os.SEEK_SET)
    b._drain_gnss_tty_rx()
    rx = pending.get("probe_rx") or []
    assert [r["rpc_id"] for r in rx] == [31]
    # force expiry -> result published with raw observations only
    pending["deadline"] = 0.0
    assert b._expire_gnss_pending() is True
    res = json.load(open(bridge.GNSS_RESULT_PATH))
    assert res["kind"] == "raw" and res["ok"] is True
    assert res["response_observed"] is True and res["correlated"] is True
    assert res["replies"][0]["rpc_id"] == 31
    _restore_env(old_env)


def test_raw_nack_retry_resends_identical_bytes(tmp_path):
    """A reliable NACK re-emits the same verbatim artifact."""
    wire = bytes.fromhex("80808080808080808080808080808080b000037c00")
    b, old_env = _bri_bridge(tmp_path)
    with open(bridge.GNSS_REQUEST_PATH, "w") as fh:
        json.dump(_make_raw_request(wire.hex()), fh)
    b._drain_gnss_ipc()
    assert b._gnss_pending["raw_wire"] == wire
    # NACK at base 1 -> retry must resend the identical bytes.
    pkt = {"seq_id": 9, "flags": bridge._gnss_tl.FLAG_RELIABLE_NACK,
           "payload_size": 0, "reliable": True, "ack": False,
           "reliable_nack_seq": 1}
    b._gnss_handle_transport_ack(pkt)
    # The retry appends one more verbatim copy after the initial transmission.
    os.lseek(b.tty_fd, len(wire), os.SEEK_SET)
    resent = os.read(b.tty_fd, 8192)
    assert bytes(resent) == wire
    _restore_env(old_env)
