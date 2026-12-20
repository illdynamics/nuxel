"""Offline regression tests for the recovered Pike SAT 6/6 builder."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nuxel_gnss_transaction import (
    production_sat_init_payload, production_sat_init_transaction,
    serialize_sat_init_multi_carr, SAT, _method_header,
)


class PikeSatBuilderTests(unittest.TestCase):
    def test_byte_exact_synthetic_vector(self):
        sv = (5, 0x11, 0x22222222, 0x33333333, 0x44444444)
        out = serialize_sat_init_multi_carr(
            1, [sv], 2, 3, [0x23A5], [(0xAABBCCDD, 0x11, 0x22)])
        self.assertEqual(
            out.hex(),
            "0105110000222222223333333344444444020301a5c00000dd112200")

    def test_production_capacity_and_artifact(self):
        payload = production_sat_init_payload()
        wire = production_sat_init_transaction()
        self.assertEqual(len(payload), 580)
        self.assertEqual(wire[:3], _method_header(SAT, 6, 580))
        self.assertEqual(wire[:3], bytes.fromhex("448606"))
        self.assertEqual(len(wire), 583)
        self.assertEqual(payload[0], 70)  # Pike GetMaxNumSats
        self.assertEqual(payload[17:20], bytes([3, 1, 70]))  # carriers, L1, controls
        self.assertEqual(payload[:5], bytes.fromhex("4601000000"))
        doc = json.load(open(Path(__file__).resolve().parents[1] / "src" /
                             "nuxel_gnss_sat_transaction.json"))
        self.assertEqual(bytes.fromhex(doc["wire_hex"]), wire)
        self.assertEqual(doc["wire_sha256"], hashlib.sha256(wire).hexdigest())


if __name__ == "__main__":
    unittest.main()
