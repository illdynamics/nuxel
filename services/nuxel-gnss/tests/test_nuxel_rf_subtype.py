"""Tests for the NV-RAM RF subtype query (Bri_RequestNvRamWord7)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from nuxel_rf_subtype import (
    NV_RAM_WORD7_PIKE_RECORDS,
    NV_RAM_WORD7_SINGLE_RECORD,
    NV_RAM_WORD_SELECTOR_80,
    NvRamQueryPlan,
    RfSubtypeQuery,
    RfSubtypeState,
    serialize_nvram_word_request,
)


class TestRecoveredRecords(unittest.TestCase):
    def test_pike_records_are_byte_exact(self):
        self.assertEqual(
            NV_RAM_WORD7_PIKE_RECORDS,
            (bytes.fromhex("fe00fd436c0000c007000000fc"),
             bytes.fromhex("ff00fd096c0000c0fc"),
             bytes.fromhex("ff00fd09680000c0fc")))

    def test_single_record_byte_exact(self):
        self.assertEqual(NV_RAM_WORD7_SINGLE_RECORD,
                         bytes.fromhex("fe00fd001b07000000fc"))


class TestSerialization(unittest.TestCase):
    def test_escape_0xe0(self):
        out = serialize_nvram_word_request(b"\xe0")
        self.assertEqual(out, b"\xe0\x02")

    def test_escape_xon_xoff(self):
        out = serialize_nvram_word_request(b"\x11\x13")
        self.assertEqual(out, b"\xe0\x03\xe0\x04")

    def test_empty_record_refused(self):
        with self.assertRaises(ValueError):
            serialize_nvram_word_request(b"")


class TestQuery(unittest.TestCase):
    def test_pike_plan_has_three_records(self):
        plan = NvRamQueryPlan.pike()
        self.assertEqual(len(plan.records), 3)
        self.assertEqual(len(plan.serialize()), 3)

    def test_pike_full_plan_includes_80_selector(self):
        plan = NvRamQueryPlan.pike_full()
        self.assertEqual(plan.records[1], NV_RAM_WORD_SELECTOR_80)
        self.assertEqual(len(plan.records), 4)

    def test_80_selector_is_all_80(self):
        self.assertEqual(NV_RAM_WORD_SELECTOR_80, bytes([0x80] * 16))

    def test_issue_dry_run_never_sends(self):
        q = RfSubtypeQuery()
        sent = []
        q.issue(NvRamQueryPlan.pike())   # no send callback -> no transmit
        self.assertEqual(sent, [])
        self.assertEqual(q.state, RfSubtypeState.QUERY_ISSUED)

    def test_issue_live_sends_all_records(self):
        q = RfSubtypeQuery()
        sent = []
        q.issue(NvRamQueryPlan.pike(), sent.append)
        self.assertEqual(len(sent), 3)
        self.assertEqual(q.state, RfSubtypeState.QUERY_ISSUED)

    def test_genuine_response_resolves_subtype(self):
        q = RfSubtypeQuery()
        q.issue(NvRamQueryPlan.pike())
        q.on_response(0x14)  # a genuine firmware-provided subtype
        self.assertEqual(q.subtype, 0x14)
        self.assertEqual(q.state, RfSubtypeState.RESPONSE_RECEIVED)

    def test_sentinel_is_rejected(self):
        q = RfSubtypeQuery()
        q.issue(NvRamQueryPlan.pike())
        with self.assertRaises(ValueError):
            q.on_response(0xFF)

    def test_out_of_range_rejected(self):
        q = RfSubtypeQuery()
        q.issue(NvRamQueryPlan.pike())
        with self.assertRaises(ValueError):
            q.on_response(0x20)


if __name__ == "__main__":
    unittest.main()
