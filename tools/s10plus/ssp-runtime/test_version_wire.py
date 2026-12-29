"""Independent vendor-execution comparisons; every response fixture is synthetic."""
import dataclasses
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'services/nuxel-gnss/src'))
from nuxel_gnss_version import version_meif, version_request, decode_version_fields
from transaction_wire_harness import TransactionWireHarness
from navigation_wire_harness import NavigationWireHarness
from test_reference_harness import GPSD, _have_deps


@unittest.skipUnless(_have_deps(), 'matched artifact/emulator unavailable')
class VersionWireTests(unittest.TestCase):
    def test_all_packet_and_meif_sequences(self):
        h = TransactionWireHarness(GPSD)
        h.enable_meif_transport()
        for seq in range(257):
            self.assertEqual(h.capture_version(), version_meif(seq & 255, seq & 255))

    def test_full_reliable_request(self):
        lhd = Path(GPSD).with_name('lhd')
        if not lhd.exists():
            self.skipTest('matched lhd unavailable')
        gps = TransactionWireHarness(GPSD)
        gps.enable_meif_transport()
        # A fresh lhd transport per vector avoids fabricating ACKs to clear
        # its reliable queue. Seed counters explicitly, exercising escaping.
        for seq in (0, 1, 17, 19, 165, 176, 224, 255):
            h = NavigationWireHarness(lhd)
            from replay_lhd_response import RPC
            h.uc.mem_write(RPC + 24 + 3158, bytes([seq]))
            h.uc.mem_write(RPC + 24 + 13552, bytes([seq]))
            h.uc.mem_write(RPC + 24 + 13553, bytes([(seq - 1) & 255]))
            frame = version_meif(seq, seq)
            self.assertEqual(h.capture_navigation(frame), version_request(seq, seq, seq, seq))

    def test_reference_application_dispatch(self):
        h = TransactionWireHarness(GPSD)
        for payload in (bytes(7), bytes.fromhex('01234512345678'), b'\xff' * 7):
            fields = dataclasses.astuple(decode_version_fields(0x10, 2, payload))
            self.assertEqual(h.decode_version_fields(payload), [fields, fields])

    def test_reject_invalid_inputs(self):
        for seq in (-1, 256, True, 1.0):
            with self.assertRaises(ValueError):
                version_request(seq, 0, 0, 0)
        for payload in (b'', bytes(6), bytes(8), bytearray(7)):
            with self.assertRaises(ValueError):
                decode_version_fields(0x10, 2, payload)
        with self.assertRaises(ValueError):
            decode_version_fields(0, 0, bytes(7))


if __name__ == '__main__':
    unittest.main()
