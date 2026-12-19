"""Hardware-denied regression for real DTK9 transaction serialization."""
import unittest
from test_reference_harness import GPSD, _have_deps
from transaction_wire_harness import TransactionWireHarness


@unittest.skipUnless(_have_deps(), 'matched artifact/emulator unavailable')
class TransactionWireTests(unittest.TestCase):
    def test_version_sequence_and_crc(self):
        harness = TransactionWireHarness(GPSD)
        self.assertEqual(harness.capture_version().hex(), 'e000000000000000e001')
        self.assertEqual(harness.capture_version().hex(), 'e0000100000000a8e001')
        self.assertEqual(harness.capture_version().hex(), 'e000020000000095e001')

    def test_sequence_wrap_and_escaping(self):
        harness = TransactionWireHarness(GPSD)
        packets = [harness.capture_version() for _ in range(257)]
        self.assertEqual(packets[0], packets[256])
        for seq, packet in enumerate(packets[:256]):
            self.assertEqual(packet[:2], b'\xe0\x00')
            self.assertEqual(packet[-2:], b'\xe0\x01')
            encoded = packet[2:-2]
            decoded = bytearray()
            index = 0
            while index < len(encoded):
                value = encoded[index]
                index += 1
                if value == 0xe0:
                    value = {2: 0xe0, 3: 0x11, 4: 0x13}[encoded[index]]
                    index += 1
                decoded.append(value)
            self.assertEqual(decoded[0], seq)
            self.assertEqual(decoded[1:-1], bytes(4))


if __name__ == '__main__':
    unittest.main()
