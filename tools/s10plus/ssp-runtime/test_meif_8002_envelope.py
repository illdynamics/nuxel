"""Differential: native 0x8002 envelope vs the real EncodeData machine code.

This runs the vendor GlMeMeifCodec::EncodeData (0x48637c) under Unicorn and
compares its output against the native envelope encoder in
services/nuxel-gnss/src/nuxel_meif_8002.py for arbitrary payloads (including a
realistic DAC receiver-parameter stream), proving the 0x8002 envelope is
byte-exact for receiver-parameter/ASIC-data — not just the get_version body.
"""
import os
import sys
import unittest
from pathlib import Path

RUNTIME = str(Path(__file__).resolve().parent)
SRC = str(Path(__file__).resolve().parents[3] / "services" / "nuxel-gnss" / "src")
sys.path.insert(0, RUNTIME)
sys.path.insert(0, SRC)

from reference_harness import GpsdSerializerHarness  # noqa: E402
from nuxel_meif_8002 import build_8002_envelope, build_inner_packet, build_full_meif_8002  # noqa: E402
from nuxel_gnss_transaction import (  # noqa: E402
    GCM, SAT, records_to_dac, RpcRecord, verified_jd_records,
)

GPSD = os.path.expanduser("~/nuxel-gnss-artifacts-DTK9/gpsd")


def _envelope_to_frame(envelope: bytes) -> bytes:
    return b"\xa5\x93" + envelope.replace(b"\xa5", b"\xa5\xa5") + b"\xa5\x68"


@unittest.skipUnless(os.path.exists(GPSD), "DTK9 gpsd not present")
class TestMeif8002Differential(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness = GpsdSerializerHarness(GPSD)

    def _dac_payload(self) -> bytes:
        recs = verified_jd_records()
        recs.append(RpcRecord(GCM, 0x12, b"\x00" * 56))
        recs.append(RpcRecord(SAT, 0x00, b"\x11" * 17))
        return records_to_dac(recs)

    def test_envelope_bytes_exact_for_dac_stream(self):
        dac = self._dac_payload()
        for seq in (0, 1, 0xFF, 0x1200):
            ref = self.harness.capture_encode_data(seq, dac)
            gen = _envelope_to_frame(build_8002_envelope(dac, seq))
            self.assertEqual(gen, ref, "0x8002 envelope mismatch at seq %#x" % seq)

    def test_envelope_bytes_exact_for_inner_packet(self):
        inner = build_inner_packet(0, b"\x00\x00\x00\x00")
        for seq in (0, 1):
            ref = self.harness.capture_encode_data(seq, inner)
            gen = _envelope_to_frame(build_8002_envelope(inner, seq))
            self.assertEqual(gen, ref)

    def test_envelope_bytes_exact_for_zeros(self):
        for n in (1, 200, 512):
            payload = b"\x00" * n
            for seq in (0, 0xFF):
                ref = self.harness.capture_encode_data(seq, payload)
                gen = _envelope_to_frame(build_8002_envelope(payload, seq))
                self.assertEqual(gen, ref, "n=%d seq=%#x" % (n, seq))


@unittest.skipUnless(os.path.exists(GPSD), "DTK9 gpsd not present")
class TestReceiverParameterPacketManagerDifferential(unittest.TestCase):
    """Vendor ProgramReceiverParameters + SendReliableElement vs native."""

    def test_all_seven_transactions_inner_packet_bytes_exact(self):
        import json
        from acquisition_driver_harness import AcquisitionDriverHarness
        from nuxel_meif_8002 import build_inner_packet
        h = AcquisitionDriverHarness(GPSD)
        adds, completed, err, family, sends = (
            h.run_receiver_parameters_capture_transport(count=80000000))
        self.assertIsNone(err)
        self.assertTrue(completed)
        self.assertEqual(len(adds), 271)
        self.assertEqual(len(sends), 7)
        with open(Path(__file__).resolve().parents[3] / "services" /
                  "nuxel-gnss" / "src" /
                  "nuxel_gnss_init_transactions.json") as fh:
            txns = json.load(fh)["transactions"]
        for i, (_ptr, _length, vendor_inner) in enumerate(sends):
            wire = bytes.fromhex(txns[i]["wire_hex"])
            native_inner = build_inner_packet(
                i, wire, element_type=1, element_id=i)
            self.assertEqual(
                native_inner, vendor_inner,
                "receiver-parameter transaction %d inner packet mismatch" % i)


if __name__ == "__main__":
    unittest.main()
