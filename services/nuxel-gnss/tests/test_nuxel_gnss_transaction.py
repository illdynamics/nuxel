"""Tests for the verified minimum acquisition transaction assembly."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from nuxel_gnss_transaction import (
    GCM,
    JD,
    SAT,
    RpcRecord,
    _method_header,
    minimum_start_records,
    records_to_dac,
    records_to_wire,
    verified_jd_records,
)


class TestVerifiedJdRecords(unittest.TestCase):
    def test_ten_genuine_records(self):
        recs = verified_jd_records()
        self.assertEqual(len(recs), 10)
        # First is JD tm_set_all.
        self.assertEqual((recs[0].method_id, recs[0].sub_id), (JD, 0x02))
        self.assertEqual(recs[0].payload.hex(), "0140301430000000")
        # Remaining nine are JD sm_set_all.
        for r in recs[1:]:
            self.assertEqual((r.method_id, r.sub_id), (JD, 0x04))
        self.assertEqual(recs[1].payload.hex(), "000002076e6e0200")

    def test_memory_bins_110_in_first_sm_row(self):
        # 0x6e == 110 == the real GetNumMemoryBins() value (Session XX).
        recs = verified_jd_records()
        self.assertEqual(recs[1].payload[4], 0x6E)
        self.assertEqual(recs[1].payload[5], 0x6E)


class TestMinimumStart(unittest.TestCase):
    def test_rf_and_sat_optional_and_ordered(self):
        rf = bytes.fromhex("11223344")
        sat = bytes.fromhex("5566")
        recs = minimum_start_records(rf_payload=rf, sat_payload=sat)
        self.assertEqual(recs[0].sub_id, 0x02)
        self.assertEqual(recs[9].sub_id, 0x04)  # 9th sm_set_all
        self.assertEqual((recs[10].method_id, recs[10].sub_id, recs[10].payload),
                         (GCM, 0x01, rf))
        self.assertEqual((recs[11].method_id, recs[11].sub_id, recs[11].payload),
                         (SAT, 0x00, sat))

    def test_no_fabrication_when_payload_omitted(self):
        recs = minimum_start_records()
        # Only the ten verified JD records are present; no RF/sat fabricated.
        self.assertEqual(len(recs), 10)


class TestDacEncoding(unittest.TestCase):
    def test_roundtrip_layout(self):
        recs = [RpcRecord(JD, 0x02, bytes.fromhex("0140301430000000"))]
        dac = records_to_dac(recs)
        # flags=0, then len=8, method=0x04, sub=0x02, payload.
        self.assertEqual(dac[:4], b"\x00\x08\x04\x02")
        self.assertEqual(dac[4:], bytes.fromhex("0140301430000000"))

    def test_payload_too_large_rejected(self):
        with self.assertRaises(ValueError):
            records_to_dac([RpcRecord(0, 0, b"\x00" * 256)])


class TestMethodHeader(unittest.TestCase):
    def test_short_payload_header_is_identity(self):
        # For len<0x80 and method<0x20 the bit-packed header degenerates to
        # [len, method, sub] (the same bytes the u8 DAC feed would carry).
        self.assertEqual(_method_header(0x04, 0x02, 8), bytes((8, 0x04, 0x02)))

    def test_method_low_five_bits(self):
        self.assertEqual(_method_header(0x04, 0x02, 0)[1], 0x04)

    def test_length_bits_8_9_packed_into_byte1_high(self):
        # len 0x100 => bits 8..9 (=0b01) -> byte1 bits 6..7 => 0x40.
        hdr = _method_header(0x00, 0x00, 0x100)
        self.assertEqual(hdr[0], 0x00)          # len & 0xff
        self.assertEqual(hdr[1] & 0xC0, 0x40)   # (len>>2)&0xc0 == 0x40
        self.assertEqual(hdr[1] & 0x1F, 0x00)   # method 0

    def test_length_bit_10_packed_into_byte1_bit5(self):
        # len 0x400 => bit 10 set => byte1 bit 5 => 0x20.
        hdr = _method_header(0x00, 0x00, 0x400)
        self.assertEqual(hdr[1] & 0x20, 0x20)

    def test_length_range_enforced(self):
        with self.assertRaises(ValueError):
            _method_header(0x00, 0x00, 0x800)     # 2048 > 0x7ff
        with self.assertRaises(ValueError):
            _method_header(0x20, 0x00, 0)         # method > 0x1f


class TestWireEncoding(unittest.TestCase):
    def test_wire_has_no_flags_byte(self):
        recs = [RpcRecord(JD, 0x02, bytes.fromhex("0140301430000000"))]
        wire = records_to_wire(recs)
        # header(3) + 8-byte payload; no leading flags byte.
        self.assertEqual(len(wire), 3 + 8)
        self.assertEqual(wire[:3], bytes((8, JD, 0x02)))

    def test_wire_matches_add_header_for_large_payload(self):
        # A 904-byte common-params payload is representable in the 11-bit wire
        # header but NOT in the u8 DAC feed.
        recs = [RpcRecord(JD, 15, b"\x00" * 904)]
        wire = records_to_wire(recs)
        self.assertEqual(wire[:3], _method_header(JD, 15, 904))
        self.assertEqual(len(wire), 3 + 904)
        # And the DAC feed genuinely rejects it (documented limitation).
        with self.assertRaises(ValueError):
            records_to_dac(recs)


if __name__ == "__main__":
    unittest.main()
