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
    SvParamMultiCarrType, ControlParamMultiCarrType, SatAidParamType,
    SAT_SUB_INIT_MULTI_CARR, serialize_sat_init_multi_carr,
    RfInitType, RfRccalType, RfApbType,
    MultiCarrRfInitType, RfMultiCarrApbType,
    serialize_rf_set_frequency_plan,
    expected_rf_set_frequency_plan_size,
    serialize_rf_set_frequency_plan_multi_carr,
    expected_rf_set_frequency_plan_multi_carr_size,
    GCM_SUB_RF_SET_FREQUENCY_PLAN_MULTI_CARR,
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


class MultiCarrRfFrequencyPlanTests(unittest.TestCase):
    """Deterministic byte-exact model tests for the multi-carrier path.

    The Pike/BCM47752 (EnableGalileo/Beidou) RF frequency plan uses sub_id 0x12
    (PikeEswRpcGcmEncImp 0x4a0d74), recovered from the machine code.  These
    tests pin the recovered wire format and the recovered RF calibration
    constant vectors (rf_rccal and the analog-radio APB regs) so any regression
    in the native serializer or the recovered constants is caught offline.
    """

    def test_multi_carr_sub_id(self):
        self.assertEqual(GCM_SUB_RF_SET_FREQUENCY_PLAN_MULTI_CARR, 0x12)

    def test_multi_carr_init_serialized_size(self):
        # 14 u32 (56B) + u16 (2B) + u8 (1B) + pad (1B) = 60B (vendor 0x4a0e0c).
        w = StreamWriter.init(1200, False)
        MultiCarrRfInitType().serialize(w)
        self.assertEqual(len(w.bytes()), 60)

    def test_expected_multi_carr_size(self):
        self.assertEqual(expected_rf_set_frequency_plan_multi_carr_size(0), 88)
        self.assertEqual(expected_rf_set_frequency_plan_multi_carr_size(4), 120)

    def test_recovered_rccal_vector(self):
        # rccal[0] = round(26 MHz / 1e6) = 26 = 0x1a; the 0xD0640000 constant
        # (stur x8 at [sp,#0x41]) follows in little-endian.
        rcc = RfRccalType(bytes_=[0x1A, 0x00, 0x00, 0x64, 0xD0, 0x00,
                                   0x00, 0x00, 0x00, 0x00, 0x00])
        w = StreamWriter.init(1200, False)
        rcc.serialize(w)
        self.assertEqual(w.bytes(), bytes.fromhex('1a0000000000000064d00000000000000000000000000000'))

    def test_recovered_analog_apb_vector(self):
        # GetAnalogRadioRegisters recovered entries (b0=0xe0).
        apbs = [RfMultiCarrApbType(0xE0, 0x004A, 0x00000000),
                RfMultiCarrApbType(0xE0, 0x004D, 0x00000000),
                RfMultiCarrApbType(0xE0, 0x004F, 0x00000000),
                RfMultiCarrApbType(0xE0, 0x004E, 0x00000001)]
        w = StreamWriter.init(1200, False)
        for a in apbs:
            a.serialize(w)
        self.assertEqual(w.bytes(), bytes.fromhex(
            "e0004a00" "00000000"
            "e0004d00" "00000000"
            "e0004f00" "00000000"
            "e0004e00" "01000000"))

    def test_recovered_production_multi_carr_payload(self):
        # Byte-exact vendor capture: running PikeEswRpcGcmEncImp::
        # esw_gcm_rpc_rf_set_frequency_plan_multi_carr (0x4a0d74) under
        # Unicorn with the recovered production values produces this exact
        # 88-byte payload (method 0, sub 0x12).  The rf_init is 14 u32
        # (GetRfInit v3/4) + u16 0x21a1 + u8 3, the rccal interleave from the
        # 26 MHz ref clock, h=0 (no debug AR/DR pokes), radio_mode=0
        # (GetESWRadioMode(GL_MULTI_CARR_RF_MODE_L1)), flag=1.
        import os as _os, sys as _sys
        _svc = _os.path.join(_os.path.dirname(__file__), "..", "..", "..",
                             "services", "nuxel-gnss", "src")
        if _os.path.isdir(_svc) and _svc not in _sys.path:
            _sys.path.insert(0, _svc)
        from nuxel_rf_config import (
            RF_MULTI_CARR_INIT_U32S, RF_MULTI_CARR_INIT_U16,
            RF_MULTI_CARR_INIT_U8, RF_RCCAL_BYTES,
            RF_MULTI_CARR_RADIO_MODE_L1, RF_MULTI_CARR_FLAG,
        )
        ri = MultiCarrRfInitType(
            u32s=list(RF_MULTI_CARR_INIT_U32S),
            u16=RF_MULTI_CARR_INIT_U16, u8=RF_MULTI_CARR_INIT_U8)
        rcc = RfRccalType(bytes_=list(RF_RCCAL_BYTES))
        out = serialize_rf_set_frequency_plan_multi_carr(
            ri, rcc, 0, RF_MULTI_CARR_RADIO_MODE_L1, RF_MULTI_CARR_FLAG, None)
        self.assertEqual(out.hex(),
            "df3cc67e8457e9c1bc4fc4528bec2e90"
            "e77f5d04b30e0000eccbb12756c8ea88"
            "dc8f1577002b2d002268630008010701"
            "0200010030300000a12103"
            "001a0000000000000064d0000000000000000000000000000000000100")

    def test_multi_carr_full_payload_structure(self):
        ri = MultiCarrRfInitType()
        rcc = RfRccalType(bytes_=[0x1A, 0, 0, 0x64, 0xD0, 0, 0, 0, 0, 0, 0])
        apbs = [RfMultiCarrApbType(0xE0, 0x004A, 0),
                RfMultiCarrApbType(0xE0, 0x004D, 0),
                RfMultiCarrApbType(0xE0, 0x004F, 0),
                RfMultiCarrApbType(0xE0, 0x004E, 1)]
        out = serialize_rf_set_frequency_plan_multi_carr(
            ri, rcc, 4, 0, 1, apbs)
        self.assertEqual(len(out), 120)
        # metadata word: count=4, mode=0, flag=1, pad=0 (after 60B rf_init + 24B rccal)
        self.assertEqual(out[84:88], bytes.fromhex("04000100"))
        self.assertEqual(out[60:84], bytes.fromhex('1a0000000000000064d00000000000000000000000000000'))



class PikeSatInitMultiCarrTests(unittest.TestCase):
    """Byte-exact model of PikeEswRpcSatEncImp::esw_sat_rpc_init_multi_carr
    (0x49f9c0): method 6, sub 6 (NOT the Carp single-carrier 6/0)."""

    def test_sub_id_is_6(self):
        self.assertEqual(SAT_SUB_INIT_MULTI_CARR, 0x06)

    def test_vendor_capture_exact(self):
        # Captured by executing 0x49f9c0 under Unicorn (method 6 sub 6, 28B):
        #   num=1, sv_id=5 b4=0x11 u32=0x22222222/0x33333333/0x44444444,
        #   m4=2, m5=3, one control flags=0x23A5, aid u32=0xAABBCCDD b4=0x11 b5=0x22
        sv = SvParamMultiCarrType(sv_id=5, b4=0x11, u32_8=0x22222222,
                                  u32_12=0x33333333, u32_16=0x44444444)
        ctl = [ControlParamMultiCarrType(flags=0x23A5)]
        aid = [SatAidParamType(u32=0xAABBCCDD, b4=0x11, b5=0x22)]
        out = serialize_sat_init_multi_carr(1, sv, 2, 3, ctl, aid)
        self.assertEqual(out.hex(),
            "0105110000" "22222222" "33333333" "44444444" "020301"
            "a5c00000" "dd112200")

if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(__import__("os").path.exists(GPSD),
                     "hash-matched gpsd artifact not present")
class SatInitMachineCodeTests(unittest.TestCase):
    """Vendor machine code vs model for esw_sat_rpc_init (0x49c11c)."""

    SV = [0x05, 0x11, 0x2233, 0x44, 0x55]

    @classmethod
    def setUpClass(cls):
        try:
            cls.harness = TransactionRpcSlice(GPSD)
        except HarnessError as exc:
            raise unittest.SkipTest(str(exc))

    def test_sat_init_matches_model(self):
        from esw_rpc_stream import SvParamType, serialize_sat_init
        calls = self.harness.capture_sat_init(
            2, [self.SV], 0xAA, 0x2A55, 0xBB, 0xCC, 0xDD)
        mid, sub, payload, ln = calls[0]
        self.assertEqual((mid, sub), (0x6, 0x0))
        model = serialize_sat_init(
            2, SvParamType(sv_id=self.SV[0], b4=self.SV[1], u16=self.SV[2],
                           b10=self.SV[3], b11=self.SV[4]),
            0xAA, 0x2A55, 0xBB, 0xCC, 0xDD)
        self.assertEqual(payload, model)
        self.assertEqual(ln, 17)

    def test_control_flag_bit_order(self):
        # bit0 of the control word must land at the MSB of the emitted byte.
        from esw_rpc_stream import SvParamType, serialize_sat_init
        # control_flags = 0x01 -> only bit0 set -> byte must be 0x80 (MSB)
        calls = self.harness.capture_sat_init(
            1, [self.SV], 0x00, 0x0001, 0x00, 0x00, 0x00)
        payload = calls[0][2]
        # layout: [num][sv 8][flagA][control 1][3 pad][flagB flagC flagD]
        self.assertEqual(payload[9], 0x00)  # flagA = 0
        self.assertEqual(payload[10], 0x80)  # control: bit0 at MSB -> 0x80

    def test_distinct_control_flags(self):
        from esw_rpc_stream import SvParamType, serialize_sat_init
        flags = 0xA5  # 10100101
        calls = self.harness.capture_sat_init(
            1, [[0x01, 0x00, 0x0000, 0x00, 0x00]], 0x00, flags, 0x00, 0x00, 0x00)
        model = serialize_sat_init(
            1, SvParamType(sv_id=1, b4=0, u16=0, b10=0, b11=0),
            0x00, flags, 0x00, 0x00, 0x00)
        self.assertEqual(calls[0][2], model)

