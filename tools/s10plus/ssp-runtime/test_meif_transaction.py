#!/usr/bin/env python3
"""Deterministic fixtures for the machine-code-verified transaction model.

These are offline references built from the hash-matched DTK9 gpsd
disassembly.  Nothing touches hardware.  The RPC-encoder fixtures run the
vendor machine code under Unicorn (skipped when artifacts/unicorn absent).
"""
import os
import unittest

import meif_transaction as mt

GPSD = os.path.expanduser("~/nuxel-gnss-artifacts-DTK9/gpsd")


def _have_deps():
    try:
        import unicorn  # noqa: F401
        import elftools  # noqa: F401
    except ImportError:
        return False
    return os.path.exists(GPSD)


class MethodHeaderTests(unittest.TestCase):
    """The 3-byte method header written by GlMeSrdTransaction::Add (0x49541c)."""

    def test_get_version_header(self):
        # get_version: method=0 sub=0 len=0
        self.assertEqual(mt._method_header(0, 0, 0), b"\x00\x00\x00")

    def test_standby_header(self):
        # standby: method=0 sub=0xd len=0
        self.assertEqual(mt._method_header(0, 0x0D, 0), b"\x00\x00\x0D")

    def test_length_low_byte_is_first(self):
        # Add stores strb w4 (len) at header byte 0.
        self.assertEqual(mt._method_header(0, 0, 0x42), b"\x42\x00\x00")

    def test_method_id_folds_into_byte1(self):
        # byte1 = ((len>>2)&0xc0) + method_id + ((len>>5)&0x20)
        self.assertEqual(mt._method_header(0x05, 0, 0), b"\x00\x05\x00")

    def test_length_high_bits_fold_into_byte1(self):
        # len=0x80: (0x80>>2)&0xc0 = 0x00, (0x80>>5)&0x20 = 0x00 -> byte1=method
        # len=0x100: (0x100>>2)&0xc0 = 0x40, (0x100>>5)&0x20 = 0x00
        self.assertEqual(mt._method_header(0, 0, 0x100), b"\x00\x40\x00")

    def test_sub_id_is_byte2(self):
        self.assertEqual(mt._method_header(0, 0xAB, 0), b"\x00\x00\xAB")


class DacDataTests(unittest.TestCase):
    """GlMeSrdTransactionManager::SetDacData (0x494c3c) record format."""

    def test_single_empty_method(self):
        # record := payload_len method_id sub_id payload
        buf = bytes([0x00, 0x00, 0x00, 0x0D])
        flags, recs = mt.parse_dac_data(buf)
        self.assertEqual(flags, 0)
        self.assertEqual(recs, [mt.MethodRecord(0, 0x0D, b"")])

    def test_get_version_record(self):
        buf = bytes([0x00, 0x00, 0x00, 0x00])
        flags, recs = mt.parse_dac_data(buf)
        self.assertEqual(recs, [mt.MethodRecord(0, 0, b"")])

    def test_method_with_payload(self):
        # payload_len=3, method=1, sub=0, payload bytes 1,2,3
        buf = bytes([0x00, 0x03, 0x01, 0x00, 0x01, 0x02, 0x03])
        flags, recs = mt.parse_dac_data(buf)
        self.assertEqual(recs, [mt.MethodRecord(1, 0, b"\x01\x02\x03")])

    def test_two_methods(self):
        buf = bytes([0x00,
                     0x00, 0x00, 0x00,       # get_version (len=0,method=0,sub=0)
                     0x01, 0x00, 0x02, 0xAA])  # (len=1,method=0,sub=2,payload=AA)
        flags, recs = mt.parse_dac_data(buf)
        self.assertEqual(len(recs), 2)
        self.assertEqual(recs[0], mt.MethodRecord(0, 0, b""))
        self.assertEqual(recs[1], mt.MethodRecord(0, 2, b"\xAA"))

    def test_roundtrip(self):
        recs = [
            mt.MethodRecord(0, 0, b""),
            mt.MethodRecord(0, 0x0D, b""),
            mt.MethodRecord(1, 0, b"\x01\x02\x03"),
        ]
        buf = mt.encode_dac_data(3, recs)
        self.assertEqual(mt.parse_dac_data(buf), (3, recs))

    def test_truncated_header_rejected(self):
        with self.assertRaises(ValueError):
            mt.parse_dac_data(bytes([0x00, 0x03]))

    def test_payload_overrun_rejected(self):
        with self.assertRaises(ValueError):
            mt.parse_dac_data(bytes([0x00, 0x05, 0x00, 0x00, 0x01]))

    def test_trailing_bytes_rejected(self):
        with self.assertRaises(ValueError):
            mt.parse_dac_data(bytes([0x00, 0x00, 0x00, 0x00, 0xFF]))


@unittest.skipUnless(_have_deps(), "vendor gpsd or unicorn/pyelftools absent")
class TransactionRpcSliceTests(unittest.TestCase):
    """Execute real vendor RPC encoders and capture their Add() sequences."""

    @classmethod
    def setUpClass(cls):
        import reference_harness as rh
        cls.rh = rh
        cls.h = rh.TransactionRpcSlice(GPSD)

    def test_get_version_is_method_0_sub_0(self):
        adds = self.h.capture_get_version()
        self.assertEqual(adds, [(0, 0, b"", 0)])

    def test_standby_is_method_0_sub_0xd(self):
        adds = self.h.capture_standby()
        self.assertEqual(adds, [(0, 0x0D, b"", 0)])



class RpcCatalogTests(unittest.TestCase):
    """The ESW RPC (method_id, sub_id) catalog recovered from immediates."""

    def test_gnss_search_track_family(self):
        self.assertEqual(mt.rpc_name(0x6, 0x0), "sat_init")
        self.assertEqual(mt.rpc_name(0x6, 0x2), "sat_set_aiding_control")
        self.assertEqual(mt.rpc_name(0x6, 0x5), "sat_kill")

    def test_rm_family(self):
        self.assertEqual(mt.rpc_name(0x5, 0x1), "rm_set_limits")
        self.assertEqual(mt.rpc_name(0x5, 0x4), "rm_set_search_pivot")

    def test_gcm_family(self):
        self.assertEqual(mt.rpc_name(0x0, 0x0), "gcm_get_version")
        self.assertEqual(mt.rpc_name(0x0, 0x1), "gcm_rf_set_frequency_plan")
        self.assertEqual(mt.rpc_name(0x0, 0xD), "gcm_standby")

    def test_tim_family(self):
        self.assertEqual(mt.rpc_name(0x3, 0x7), "tim_adjust_measurement_interval")

    def test_unknown_is_not_guessed(self):
        self.assertNotIn(mt.rpc_name(0xEE, 0xEE), ("", None))
        self.assertTrue(mt.rpc_name(0xEE, 0xEE).startswith("unknown"))


class StrictTransactionTests(unittest.TestCase):
    def test_header_full_inverse_fixed_vectors(self):
        for method, sub, length, expected in (
            (7, 0xAB, 0x100, b"\x00\x47\xab"),
            (3, 0x01, 0x400, b"\x00\x23\x01"),
            (0x1F, 0xFF, 0x7FF, b"\xff\xff\xff"),
        ):
            self.assertEqual(mt._method_header(method, sub, length), expected)
            self.assertEqual(mt.decode_method_header_full(expected),
                             (method, sub, length))

    def test_header_rejects_overlapping_or_wrapped_fields(self):
        for args in ((32, 0, 0), (0, 256, 0), (0, 0, 2048),
                     (-1, 0, 0), (0, -1, 0), (0, 0, -1), (True, 0, 0)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                mt._method_header(*args)

    def test_dac_rejects_wrapped_flags_and_fields(self):
        for flags in (-1, 256, True, 1.5):
            with self.assertRaises(ValueError):
                mt.encode_dac_data(flags, [])
        for method, sub in ((-1, 0), (0, -1), (256, 0), (0, 256)):
            with self.assertRaises(ValueError):
                mt.MethodRecord(method, sub, b"")
        with self.assertRaises(ValueError):
            mt.encode_dac_data(0, [mt.MethodRecord(0, 0, bytes(256))])
        r = mt.MethodRecord(0, 0, b"")
        r.method_id = -1
        with self.assertRaises(ValueError):
            mt.encode_dac_data(0, [r])

    def test_rejects_non_byte_payload(self):
        for payload in (3, [0, 1], "abc"):
            with self.assertRaises(ValueError):
                mt.MethodRecord(0, 0, payload)
            with self.assertRaises(ValueError):
                mt.parse_dac_data(payload)

    def test_dac_preserves_unknown_u8_record_and_flags(self):
        raw = bytes.fromhex("ff 01 ee ab 42")
        flags, records = mt.parse_dac_data(raw)
        self.assertEqual(mt.encode_dac_data(flags, records), raw)
        with self.assertRaises(ValueError):
            records[0].header()


if __name__ == "__main__":
    unittest.main()
