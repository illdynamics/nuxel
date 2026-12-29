"""Tests for the native GNSS init orchestration state machine."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from nuxel_gnss_init import (
    AsicParams, InitPlan, InitMachine, InitStage,
)
from nuxel_gnss_transaction import GCM, JD, SAT


def _dummy_payload():
    return b"\x00" * 8


class TestAsicParams(unittest.TestCase):
    def test_production_values(self):
        p = AsicParams()
        d = p.as_dict()
        self.assertEqual(d["ref_clock_hz"], 26_000_000)
        self.assertEqual(d["cntin_clock_hz"], 49_152_000)
        self.assertEqual(d["ref_clock_coeff_ppm"], 2000)
        self.assertEqual(d["cntin_mi_length_ms"], 1000)


class TestInitPlan(unittest.TestCase):
    def test_requires_rf_and_sat_payload(self):
        with self.assertRaises(ValueError):
            InitPlan(AsicParams(), rf_payload=None, sat_payload=b"\x01")
        with self.assertRaises(ValueError):
            InitPlan(AsicParams(), rf_payload=b"\x01", sat_payload=None)

    def test_all_records_includes_verified_jd_prefix(self):
        plan = InitPlan(AsicParams(), rf_payload=_dummy_payload(),
                        sat_payload=b"\x02")
        recs = plan.all_records()
        # verified JD prefix is 10 records (1 tm_set_all + 9 sm_set_all)
        self.assertEqual(len(recs), 10 + 3)
        # RF, DR and SAT remain three independent logical records.
        self.assertEqual((recs[-3].method_id, recs[-3].sub_id), (GCM, 0x12))
        self.assertEqual((recs[-2].method_id, recs[-2].sub_id), (GCM, 0x14))
        self.assertEqual(recs[-2].payload, b"\x00\x00\x00\x00")
        self.assertEqual((recs[-1].method_id, recs[-1].sub_id), (SAT, 0x06))

    def test_to_dac_encoding(self):
        plan = InitPlan(AsicParams(), rf_payload=_dummy_payload(),
                        sat_payload=b"\x02")
        dac = plan.to_dac()
        # first byte is the flags/type byte (0)
        self.assertEqual(dac[0], 0)
        # the DAC is a sequence of len,method,sub,payload records
        self.assertGreater(len(dac), 20)


class TestInitMachine(unittest.TestCase):
    def test_dr_init_artifact_matches(self):
        import hashlib, json
        doc = json.load(open(Path(__file__).resolve().parents[1] / "src" /
                             "nuxel_gnss_dr_transaction.json"))
        wire = bytes.fromhex("04001400000000")
        self.assertEqual(bytes.fromhex(doc["wire_hex"]), wire)
        self.assertEqual(doc["wire_sha256"], hashlib.sha256(wire).hexdigest())
        self.assertEqual(doc["payload_sha256"],
                         hashlib.sha256(b"\x00\x00\x00\x00").hexdigest())

    def test_dr_init_payload_is_vendor_exact(self):
        from nuxel_gnss_transaction import (production_dr_init_payload,
                                             production_dr_init_transaction)
        self.assertEqual(production_dr_init_payload(), b"\x00\x00\x00\x00")
        self.assertEqual(production_dr_init_transaction(),
                         bytes.fromhex("04001400000000"))

    def test_dry_run_never_transmits(self):
        sent = []
        m = InitMachine(sent.append, dry_run=True, authed=True)
        plan = InitPlan(AsicParams(), rf_payload=_dummy_payload(),
                        sat_payload=b"\x02")
        m.run_asoc_params(AsicParams())
        m.emit_init_records(plan)
        self.assertEqual(sent, [])
        self.assertEqual(m.stage, InitStage.SET_ASIC_PARAMS)

    def test_transport_ack_is_not_application_ready(self):
        m = InitMachine(dry_run=True)
        m.on_transport_ack()
        self.assertNotEqual(m.stage, InitStage.APPLICATION_READY)
        self.assertEqual(m.stage, InitStage.ERROR)

    def test_application_response_advances(self):
        m = InitMachine(dry_run=True)
        m.on_application_response()
        self.assertEqual(m.stage, InitStage.APPLICATION_READY)

    def test_live_requires_auth(self):
        m = InitMachine(lambda b: None, authed=False)
        plan = InitPlan(AsicParams(), rf_payload=_dummy_payload(),
                        sat_payload=b"\x02")
        with self.assertRaises(RuntimeError):
            m.emit_init_records(plan)

    def test_emit_wraps_dac_in_0x8002_envelope(self):
        sent = []
        m = InitMachine(sent.append, authed=True)
        plan = InitPlan(AsicParams(), rf_payload=_dummy_payload(),
                        sat_payload=b"\x02")
        m.emit_init_records(plan, packet_sequence=0, meif_sequence=0)
        # One vendor Complete per logical transaction: parameters, RF, DR, SAT.
        self.assertEqual(len(sent), 4)
        for frame in sent:
            self.assertTrue(frame.startswith(b"\xa5\x93"))
            self.assertTrue(frame.endswith(b"\xa5\x68"))
            self.assertIn(b"\x02\x80", frame)   # 0x8002 message id (LE)

    def test_nvram_query_dry_run_never_transmits(self):
        sent = []
        m = InitMachine(sent.append, dry_run=True, authed=True)
        m.query_nvram_subtype("pike")
        self.assertEqual(sent, [])
        self.assertEqual(m.stage, InitStage.NVRAM_SUBTYPE)

    def test_nvram_query_live_sends_records(self):
        sent = []
        m = InitMachine(sent.append, authed=True)
        m.query_nvram_subtype("pike")
        self.assertEqual(len(sent), 3)
        self.assertEqual(m.stage, InitStage.NVRAM_SUBTYPE)

    def test_nvram_query_requires_auth(self):
        m = InitMachine(lambda b: None, authed=False)
        with self.assertRaises(RuntimeError):
            m.query_nvram_subtype("pike")

    def test_nvram_subtype_resolution_advances(self):
        m = InitMachine(dry_run=True)
        m.on_nvram_subtype(0x14)
        self.assertEqual(m.stage, InitStage.SUBTYPE_RESOLVED)

    def test_nvram_subtype_rejects_sentinel(self):
        m = InitMachine(dry_run=True)
        with self.assertRaises(ValueError):
            m.on_nvram_subtype(0xFF)


if __name__ == "__main__":
    unittest.main()


class TestInitTransactionsArtifact(unittest.TestCase):
    """The 7 vendor GlMeSrdTransaction chunks (Complete boundaries) pinned."""

    @classmethod
    def setUpClass(cls):
        import json
        p = Path(__file__).resolve().parents[1] / "src" / "nuxel_gnss_init_transactions.json"
        cls.doc = json.load(open(p))

    def _parse_wire(self, w):
        out = []
        i = 0
        while i < len(w):
            b0, b1, b2 = w[i], w[i + 1], w[i + 2]
            ln = b0 | ((b1 >> 6) << 8) | (((b1 >> 5) & 1) << 10)
            m = b1 & 0x1F
            out.append((m, b2, w[i + 3:i + 3 + ln], ln))
            i += 3 + ln
        return out

    def test_seven_transactions_match_vendor_walk_digest(self):
        import hashlib
        import struct
        recs = []
        for t in self.doc["transactions"]:
            recs += self._parse_wire(bytes.fromhex(t["wire_hex"]))
        self.assertEqual(len(recs), 271)
        self.assertEqual([t["n"] for t in self.doc["transactions"]],
                         [12, 29, 29, 29, 27, 101, 44])
        digest = hashlib.sha256(b"".join(
            struct.pack("<III", m, s, n) + p for m, s, p, n in recs)).hexdigest()
        # pinned in test_acquisition_driver_harness.py (the real walk)
        self.assertEqual(digest,
            "b5d6ddfed6d3c9dcd41c2806e3ebd31bc10cfaf5a663f4f9f661b637d41153cb")

    def test_each_transaction_wire_matches_records_to_wire(self):
        from nuxel_gnss_transaction import RpcRecord, records_to_wire
        for t in self.doc["transactions"]:
            w = bytes.fromhex(t["wire_hex"])
            recs = self._parse_wire(w)
            rebuilt = records_to_wire([RpcRecord(m, s, p) for m, s, p, _ in recs])
            self.assertEqual(rebuilt, w)
            self.assertEqual(len(w), t["wire_len"])
