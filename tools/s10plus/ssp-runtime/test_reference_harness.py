#!/usr/bin/env python3
"""Offline validation of our MEIF encoder against the emulated vendor gpsd.

These tests run the owner-local, hash-matched vendor `gpsd` serializer machine
code under AArch64 Unicorn (reference_harness.py) and compare the exact bytes
it hands to the transport against meif_command_frame.py.  They are skipped if
the owner-local gpsd artifact or unicorn/pyelftools are unavailable.

This is hardware-denied: no device is opened and nothing is sent.
"""
import os
import unittest

GPSD = os.path.expanduser("~/nuxel-gnss-artifacts-DTK9/gpsd")


def _have_deps():
    try:
        import unicorn  # noqa: F401
        import elftools  # noqa: F401
    except ImportError:
        return False
    return os.path.exists(GPSD)


@unittest.skipUnless(_have_deps(), "vendor gpsd or unicorn/pyelftools absent")
class VendorEncoderAgreementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import reference_harness as rh
        cls.rh = rh
        cls.h = rh.GpsdSerializerHarness(GPSD)

    def test_micro_nav_config_matches_vendor(self):
        import meif_command_frame as mcf
        for seq, j, t in [(0, 0, 0), (0x1234, 0x11223344, 0x5566),
                          (0x12FF, 0xDEADBEEF, 0xA5A5)]:
            vendor = self.h.capture_micro_nav_config(seq, j, t)
            ours = mcf.wrap_packet_and_send(mcf.build_micro_nav_config(seq, j, t))
            self.assertEqual(vendor, ours, "seq=%#x j=%#x t=%#x" % (seq, j, t))

    def test_heartbeat_matches_vendor(self):
        import meif_command_frame as mcf
        for seq, j in [(0, 0), (0x1234, 0x11223344), (0xFFFF, 0xFFFFFFFE)]:
            vendor = self.h.capture_heartbeat(seq, j)
            ours = mcf.wrap_packet_and_send(mcf.build_heartbeat(seq, j))
            self.assertEqual(vendor, ours, "seq=%#x j=%#x" % (seq, j))

    def test_encode_data_matches_vendor_including_header_checksum(self):
        import meif_command_frame as mcf
        for seq, payload in [(0x1234, bytes(range(8))),
                             (0x1, b"\xa5\xa5\x00"),
                             (0x77, b"hello-meif")]:
            vendor = self.h.capture_encode_data(seq, payload)
            ours = mcf.encode_meif_command(payload, seq)
            self.assertEqual(vendor, ours, "seq=%#x payload=%s" % (seq, payload.hex()))

    def test_sequence_advance_matches_vendor(self):
        for seq, expected in [(0, 1), (1, 2), (0x12FF, 0x1200),
                              (0xFFFF, 0xFF00)]:
            self.h.capture_heartbeat(seq, 0)
            self.assertEqual(self.h.read_seq(), expected)

    def test_encode_data_checksum_includes_envelope_header(self):
        """Regression: the old payload-only checksum was wrong vs vendor."""
        import meif_command_frame as mcf
        payload = bytes(range(8))
        frame = mcf.encode_meif_command(payload, 0x1234)
        # raw envelope after unframing: header 8 + payload 8 + checksum 2
        raw = bytearray()
        body = frame[2:-2]
        i = 0
        while i < len(body):
            b = body[i]; i += 1
            raw.append(b)
            if b == 0xA5:
                i += 1
        checksum = int.from_bytes(raw[-2:], "little")
        self.assertEqual(checksum, sum(raw[:-2]) & 0xFFFF)
        self.assertNotEqual(checksum, sum(payload) & 0xFFFF)


if __name__ == "__main__":
    unittest.main(verbosity=2)
