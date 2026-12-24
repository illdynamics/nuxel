"""Tests for the production MEIF 0x8002 initialization envelope."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from nuxel_gnss_version import version_meif
import nuxel_meif_8002
from nuxel_meif_8002 import (
    build_full_meif_8002,
    build_inner_packet,
    build_8002_envelope,
    build_control_frame,
)


class TestMeif8002MatchesVersionOracle(unittest.TestCase):
    """The generalized envelope must reproduce the verified version_meif bytes."""

    def test_get_version_payload_byte_exact(self):
        # version_meif(0,0) is the get_version transaction: one empty Add
        # (method 0, sub 0, len 0) -> wire header 00 00 00; PacketManager
        # sequence byte 0 + StartPacket state byte 0 produce the same all-zero
        # body as the vendor 10-byte get_version packet.
        ref = version_meif(0, 0)
        gen = build_full_meif_8002(0, 0, b"\x00\x00\x00")
        self.assertEqual(gen, ref)
        self.assertTrue(gen.startswith(b"\xa5\x93"))
        self.assertTrue(gen.endswith(b"\xa5\x68"))

    def test_sequence_transform_matches_oracle(self):
        # The next_meif low-byte wrap transform must match version_meif.
        ref = version_meif(0, 0x12ff)   # low byte wraps 0xff -> 0x00
        gen = build_full_meif_8002(0, 0x12ff, b"\x00\x00\x00")
        self.assertEqual(gen, ref)


class TestInnerPacket(unittest.TestCase):
    def test_start_and_end_markers(self):
        pkt = build_inner_packet(0, b"\x00\x00\x00\x00")
        self.assertTrue(pkt.startswith(b"\xe0\x00"))
        self.assertTrue(pkt.endswith(b"\xe0\x01"))

    def test_escape_0xe0(self):
        # payload containing 0xe0 must be escaped to e0 02
        pkt = build_inner_packet(0, b"\xe0")
        self.assertIn(b"\xe0\x02", pkt)

    def test_escape_xon_xoff(self):
        pkt = build_inner_packet(0, b"\x11\x13")
        self.assertIn(b"\xe0\x03", pkt)
        self.assertIn(b"\xe0\x04", pkt)

    def test_packet_sequence_range_and_reliable_element_header(self):
        # One-byte PacketManager sequence (0..255); receiver-parameter sends
        # use SendReliableElement's [0x01, element_id] prefix captured from the
        # matched vendor executable.
        p = build_inner_packet(0x34, b"\x00")
        self.assertTrue(p.startswith(b"\xe0\x00\x34\x00"))
        with self.assertRaises(ValueError):
            build_inner_packet(0x100, b"\x00")
        p2 = build_inner_packet(0, b"ABC", element_type=1, element_id=7)
        self.assertTrue(p2.startswith(b"\xe0\x00\x00\x01\x07" + b"ABC"))

    def test_first_receiver_parameter_vendor_prefix_and_crc(self):
        # Exact first bytes / checksum recovered by executing the matched
        # DTK9 gpsd 271-record ProgramReceiverParameters + SendReliableElement
        # path under Unicorn (offline).
        from nuxel_gnss_transaction import RpcRecord, records_to_wire
        recs = [RpcRecord(4, 2, bytes.fromhex("0140301430000000")),
                RpcRecord(4, 4, bytes.fromhex("000002076e6e0200"))]
        wire = records_to_wire(recs)
        inner = build_inner_packet(0, wire, element_type=1, element_id=0)
        self.assertTrue(inner.startswith(b"\xe0\x00\x00\x01\x00\x08\x04\x02"))
        self.assertTrue(inner.endswith(b"\xe0\x01"))
        # CRC is over packet seq + reliable-element header + Add wire.  The
        # byte immediately before EOP is the CRC (even if its value is 0).
        from nuxel_bbd_tl import crc8_packet
        self.assertEqual(inner[-3], crc8_packet(bytes([0, 1, 0]) + wire))


class Test8002Envelope(unittest.TestCase):
    def test_envelope_fields(self):
        import struct
        inner = build_inner_packet(0, b"\x00\x00\x00\x00")
        env = build_8002_envelope(inner, 0)
        mid, length, seq, declared = struct.unpack("<HHHH", env[:8])
        self.assertEqual(mid, 0x8002)
        self.assertEqual(declared, len(inner))
        self.assertEqual(seq, 0x0001)  # next_meif for meif_seq=0
        # length is declared+9 rounded even
        self.assertEqual(length, (len(inner) + 9) & ~1)

    def test_checksum_is_byte_sum(self):
        import struct
        inner = build_inner_packet(0, b"\x00\x00\x00\x00")
        env = build_8002_envelope(inner, 0)
        length = struct.unpack("<H", env[2:4])[0]
        csum = struct.unpack("<H", env[length:length+2])[0]
        self.assertEqual(csum, sum(env[:length]) & 0xFFFF)

    def test_oversize_payload_refused(self):
        with self.assertRaises(ValueError):
            build_8002_envelope(b"\x00" * 0x801, 0)


class TestFullFrame(unittest.TestCase):
    def test_starts_ends_and_validates(self):
        frame = build_full_meif_8002(0, 0, b"\x11\x22\x33")
        self.assertTrue(frame.startswith(b"\xa5\x93"))
        self.assertTrue(frame.endswith(b"\xa5\x68"))
        # The 0x8002 message id appears after the 0xa5 93 frame start
        # (byte-stuffing does not affect the header since 0x80/0x02 != 0xa5)
        self.assertIn(b"\x02\x80", frame)

    def test_dac_payload_roundtrip_size(self):
        # A larger DAC stream produces a longer frame and stays under the 0x800 cap
        frame = build_full_meif_8002(0, 0, b"\x00" * 100)
        self.assertGreater(len(frame), 100)


if __name__ == "__main__":
    unittest.main()


class TestControlFrameAndMsgIdSelect(unittest.TestCase):
    def test_control_frame_matches_physical_passctrl_capture(self):
        """SendControlMsg (0x47bb6c) serialization == physical XLVI passctrl wire.

        Physical capture: a593 0300 0800 0300 0a00 1800 a568 (serial=3,
        requested state PASSTHROUGH=10, checksum 0x0018 = byte sum).
        """
        frame = build_control_frame(3, 0x0A)
        self.assertEqual(frame.hex(), "a5930300080003000a001800a568")

    def test_envelope_msg_id_is_selectable(self):
        """The data envelope carries an arbitrary MEIF message id (catalog)."""
        inner = build_inner_packet(0, b"\x00\x00\x00\x00")
        env = build_8002_envelope(inner, 1, msg_id=0x8004)
        self.assertEqual(int.from_bytes(env[:2], "little"), 0x8004)
        env2 = build_8002_envelope(inner, 1)
        self.assertEqual(int.from_bytes(env2[:2], "little"), 0x8002)
