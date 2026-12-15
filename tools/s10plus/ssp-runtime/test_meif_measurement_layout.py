"""Fixed synthetic layout fixtures, not captured hardware measurements."""
import unittest
from meif_measurement_layout import decode_measurement_payload, MeasurementLayoutError


# 20-byte header; 10-byte 0x2001; 18-byte 0x2002; 48-byte 0x2003.
HEADER = bytes.fromhex("0b00600012000100785634120000000003000000")
TIME1 = bytes.fromhex("01200a00feffffff3412")
TIME2 = bytes.fromhex("022012007856341201000200030004000500")
SV = bytes.fromhex(
    "23410000 efcdab89 0000 f0ff 01000080 00000080 "
    "ffff 0100 feffffff 03000080 3412 7856 0000 bc9a")
SV_BLOCK = bytes.fromhex("0320300000000100") + SV
PACKET = HEADER + TIME1 + TIME2 + SV_BLOCK


class MeasurementLayoutTests(unittest.TestCase):
    def test_fixed_fields(self):
        self.assertEqual(len(SV), 40)
        msg = decode_measurement_payload(PACKET)
        self.assertEqual(msg.receiver_time_raw, 0x12345678)
        self.assertEqual(msg.completion_word, 1)
        self.assertEqual(msg.sequence, 0x12)
        self.assertEqual([b.block_type for b in msg.blocks], [0x2001, 0x2002, 0x2003])
        self.assertEqual(msg.blocks[1].wire_bytes, TIME2)
        sat = msg.blocks[2].satellites[0]
        self.assertEqual(sat.wire_id, 0x4123)
        self.assertEqual(sat.constellation_selector, 2)
        self.assertEqual(sat.flags, 0x89abcdef)
        self.assertEqual(sat.power_raw, -16)
        self.assertEqual(sat.time_integer, 0x80000001)
        self.assertEqual(sat.time_fraction, 0x80000000)
        self.assertAlmostEqual(sat.time_quantity_s, 2147483.6495)
        self.assertEqual(sat.field_18_signed, -2)
        self.assertEqual(sat.field_1c_signed, -2147483645)
        self.assertEqual(sat.field_26_raw, 0x9abc)

    def test_every_truncation(self):
        for size in range(len(PACKET)):
            with self.subTest(size=size), self.assertRaises(MeasurementLayoutError):
                decode_measurement_payload(PACKET[:size])

    def test_trailing_and_bad_block_lengths(self):
        for packet in (PACKET + b"\x00",
                       PACKET[:22] + b"\x00\x00" + PACKET[24:],
                       PACKET[:22] + b"\xff\xff" + PACKET[24:],
                       PACKET[:20] + b"\xff\xff" + PACKET[22:]):
            with self.assertRaises(MeasurementLayoutError):
                decode_measurement_payload(packet)

    def test_impossible_satellite_count(self):
        pos = len(HEADER + TIME1 + TIME2) + 6
        for n in (2, 49, 65535):
            with self.assertRaises(MeasurementLayoutError):
                decode_measurement_payload(PACKET[:pos] + n.to_bytes(2, "little") + PACKET[pos+2:])


if __name__ == "__main__":
    unittest.main()
