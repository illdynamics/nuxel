#!/usr/bin/env python3
"""Byte-exact verification of the ESW RPC stream-writer model.

The model (esw_rpc_stream.py) is checked against the real vendor machine code
executed under Unicorn (reference_harness.TransactionRpcSlice) for
`esw_gcm_rpc_rf_set_frequency_plan` (0x498d88).  Synthetic struct inputs are
used only to exercise the serializer; the byte stream is vendor-emitted, not
invented.  No device is opened.
"""
import unittest

from esw_rpc_stream import (
    RfInitType, RfRccalType, RfApbType,
    serialize_rf_set_frequency_plan,
    expected_rf_set_frequency_plan_size,
    StreamWriter,
)
from reference_harness import TransactionRpcSlice, HarnessError

GPSD = "/Users/wicked/nuxel-gnss-artifacts-DTK9/gpsd"


class StreamWriterTests(unittest.TestCase):
    def test_little_endian_writes(self):
        w = StreamWriter.init(32, big_endian=False)
        w.write_u8(0xAB)
        w.write_u16(0x1234)
        w.write_u32(0x11223344)
        self.assertEqual(w.bytes(), bytes.fromhex("ab341244332211"))
        self.assertEqual(w.finalize(), 7)

    def test_big_endian_writes(self):
        w = StreamWriter.init(32, big_endian=True)
        w.write_u8(0xAB)
        w.write_u16(0x1234)
        w.write_u32(0x11223344)
        self.assertEqual(w.bytes(), bytes.fromhex("ab123411223344"))
        self.assertEqual(w.finalize(), 7)

    def test_capacity_guard(self):
        w = StreamWriter.init(1, big_endian=False)
        w.write_u8(1)
        with self.assertRaises(ValueError):
            w.write_u8(2)

    def test_rf_init_serialized_size(self):
        w = StreamWriter.init(1200, False)
        RfInitType().serialize(w)
        self.assertEqual(len(w.bytes()), 44)

    def test_rccal_serialized_size(self):
        w = StreamWriter.init(1200, False)
        RfRccalType().serialize(w)
        self.assertEqual(len(w.bytes()), 24)

    def test_expected_size(self):
        self.assertEqual(expected_rf_set_frequency_plan_size(0), 72)
        self.assertEqual(expected_rf_set_frequency_plan_size(2), 88)


@unittest.skipUnless(__import__("os").path.exists(GPSD),
                     "hash-matched gpsd artifact not present")
class RfSetFrequencyPlanMachineCodeTests(unittest.TestCase):
    """Vendor machine code vs model, byte-for-byte."""

    RF_INIT = [0x11111111, 0x22222222, 0x33333333, 0x44444444, 0x55555555,
               0x66666666, 0x77777777, 0x88888888, 0x99999999, 0xAAAAAAAA,
               0xBBCC, 0xDD]
    RCCAL = [0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B]
    APBS = [[0x11, 0x22, 0x33445566], [0x77, 0x88, 0x99AABBCC]]

    @classmethod
    def setUpClass(cls):
        try:
            cls.harness = TransactionRpcSlice(GPSD)
        except HarnessError as exc:
            raise unittest.SkipTest(str(exc))

    def _vendor_payload(self, apbs, rf_init=None, rccal=None):
        calls = self.harness.capture_rf_set_frequency_plan(
            rf_init or self.RF_INIT, rccal or self.RCCAL, apbs)
        return calls[0]

    def test_two_apb_entries_match_model(self):
        mid, sub, payload, ln = self._vendor_payload(self.APBS)
        self.assertEqual((mid, sub), (0x0, 0x1))
        model = serialize_rf_set_frequency_plan(
            RfInitType(u32s=self.RF_INIT[:10], u16=self.RF_INIT[10],
                       u8=self.RF_INIT[11]),
            RfRccalType(bytes_=self.RCCAL),
            [RfApbType(b0=a[0], b1=a[1], u32=a[2]) for a in self.APBS])
        self.assertEqual(payload, model)
        self.assertEqual(ln, 88)

    def test_zero_apb_entries_match_model(self):
        mid, sub, payload, ln = self._vendor_payload([])
        self.assertEqual((mid, sub), (0x0, 0x1))
        model = serialize_rf_set_frequency_plan(
            RfInitType(u32s=self.RF_INIT[:10], u16=self.RF_INIT[10],
                       u8=self.RF_INIT[11]),
            RfRccalType(bytes_=self.RCCAL), [])
        self.assertEqual(payload, model)
        self.assertEqual(ln, 72)

    def test_distinct_values_still_match(self):
        # A second independent value set to rule out symmetric-value blind spots.
        rf = [0x00010203, 0x04050607, 0x08090A0B, 0x0C0D0E0F, 0x10111213,
              0x14151617, 0x18191A1B, 0x1C1D1E1F, 0x20212223, 0x24252627,
              0xA1B2, 0xC3]
        rc = [0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1A]
        apbs = [[0x01, 0x02, 0x01020304]]
        _, _, payload, _ = self._vendor_payload(apbs, rf_init=rf, rccal=rc)
        model = serialize_rf_set_frequency_plan(
            RfInitType(u32s=rf[:10], u16=rf[10], u8=rf[11]),
            RfRccalType(bytes_=rc),
            [RfApbType(b0=0x01, b1=0x02, u32=0x01020304)])
        self.assertEqual(payload, model)


if __name__ == "__main__":
    unittest.main()
