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
    minimum_start_records,
    records_to_dac,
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


if __name__ == "__main__":
    unittest.main()
