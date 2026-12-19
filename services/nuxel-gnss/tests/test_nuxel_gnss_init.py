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
        self.assertEqual(len(recs), 10 + 2)
        # RF record uses the multi-carrier sub_id 0x12
        self.assertEqual(recs[-2].method_id, GCM)
        self.assertEqual(recs[-2].sub_id, 0x12)
        # SAT record
        self.assertEqual(recs[-1].method_id, SAT)
        self.assertEqual(recs[-1].sub_id, 0x00)

    def test_to_dac_encoding(self):
        plan = InitPlan(AsicParams(), rf_payload=_dummy_payload(),
                        sat_payload=b"\x02")
        dac = plan.to_dac()
        # first byte is the flags/type byte (0)
        self.assertEqual(dac[0], 0)
        # the DAC is a sequence of len,method,sub,payload records
        self.assertGreater(len(dac), 20)


class TestInitMachine(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
