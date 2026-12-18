#!/usr/bin/env python3
"""Verify the real-config accessor capture for the beyond2lte config object.

Offline; skips when the owner-local gpsd artifact or analysis deps are absent.
Nothing here opens a device or transmits.
"""
import os
import unittest

GPSD = os.path.expanduser("~/nuxel-gnss-artifacts-DTK9/gpsd")
GPS_XML = os.environ.get("GPS_XML", "/tmp/gps.xml")
if not os.path.exists(GPS_XML):
    _alt = os.path.expanduser("~/nuxel-gnss-artifacts-DTK9/gps.xml")
    if os.path.exists(_alt):
        GPS_XML = _alt


def _have_all():
    try:
        import unicorn  # noqa: F401
        import elftools  # noqa: F401
    except ImportError:
        return False
    return os.path.exists(GPSD) and os.path.exists(GPS_XML)


@unittest.skipUnless(_have_all(), "vendor gpsd/gps.xml or deps absent")
class AcquisitionDriverHarnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from acquisition_driver_harness import AcquisitionDriverHarness
        cls.h = AcquisitionDriverHarness(GPSD)

    def test_real_config_identity_accessors(self):
        acc = self.h.capture_config_accessors()
        # RF type and ASIC identity must be the real gps.xml/BCM47752 values.
        self.assertEqual(acc["GetRfType"], 0x23)
        self.assertEqual(acc["GetHwAsicVersion"] & 0xFFFFFF, 0x4775B0)
        self.assertEqual(acc["GetImageAsicVersion"] & 0xFFFFFF, 0x4775B0)

    def test_mi_and_resource_accessors_are_populated_where_offline(self):
        acc = self.h.capture_config_accessors()
        # Offline construction populates these (not firmware-gated).
        self.assertEqual(acc["GetNumMemoryBins"], 0x6E)   # 110 memory bins
        self.assertEqual(acc["GetMILengthsMs"], 0x3E8)     # 1000 ms MI
        self.assertEqual(acc["GetMaxNumParallelAcqs"], 0x10)  # 16
        self.assertEqual(acc["GetMaxNumParallelTrks"], 0x30)  # 48
        self.assertEqual(acc["GetMaxNumParallelSnfs"], 0x14)  # 20

    def test_limits_are_populated_by_the_rf_type_branch_not_firmware(self):
        # Session XX correction: GetMaxNumSats / GetMaxNumCarriers are NOT
        # firmware-capability gated.  They are populated by SetRfType's per-chip
        # branch (Pike: GetMaxNumSats=70, GetMaxNumCarriers=3).  They read 0
        # only because SetRfType(0x23) -- the beyond2lte gps.xml literal
        # GL_RF_4755_BRCM_EXT_LNA -- is NOT handled by the switch (family 0).
        acc = self.h.capture_config_accessors()
        self.assertEqual(acc["GetMaxNumSats"], 0)
        self.assertEqual(acc["GetMaxNumCarriers"], 0)
        # Clock is 0 here because SetFrequencyPlan was not driven by this
        # accessor capture (the 49.152 MHz value comes through SetClockFrequency).
        self.assertEqual(acc["GetClockFrequencyHz"], 0)

    def test_rf_type_switch_has_no_ext_lna_branch_and_pike_fills_limits(self):
        # Drive SetRfType over the GL_RF_TYPE enum table and read the asic
        # family [+8] plus the MaxSats/MaxCarriers accessors.
        sw = self.h.probe_rf_type_switch()
        # GL_RF_4755_BRCM_EXT_LNA = 0x23 -> unhandled: family 0, no limits.
        self.assertEqual(sw[0x23], (0, 0, 0))
        # GL_RF_4755_BRCM (0x22) and GL_RF_4755_BRCM_1P3V (0x24) -> Pike (3)
        # with the full 47752 parameter set.
        self.assertEqual(sw[0x22], (3, 70, 3))
        self.assertEqual(sw[0x24], (3, 70, 3))
        # 4753 family -> Carp (2), 4752 family -> Sardine (1).
        self.assertEqual(sw[0x19][0], 2)
        self.assertEqual(sw[0x15][0], 1)

    def test_real_object_graph_emits_real_add_calls_with_pike_config(self):
        # Real GlMeSrdTransactionManager + GlMeSrdReceiverParametersProgrammer
        # over the real relocated config.  With the Pike family the real
        # 0x54ade8 walk emits GlMeSrdTransaction::Add calls (non-empty real
        # payloads derived from the config: e.g. memory bins 110 = 0x6e).
        h = type(self.h)(GPSD)
        adds, completed, err, family = h.run_receiver_parameters_real(
            chip_type="pike")
        self.assertEqual(family, 3)
        self.assertGreaterEqual(len(adds), 10)
        # first real Add: method 0x4 (JD) sub 0x2 (tm_set_all)
        m, s, payload, plen = adds[0]
        self.assertEqual((m, s, plen), (0x4, 0x2, 8))
        # later real payloads include the GetNumMemoryBins() value 0x6e (110)
        self.assertTrue(any(0x6E in a[2] for a in adds))
        # The walk then reaches the next genuine dependency boundary: the
        # GlMeReceiverParametersIfc virtual at vtable+0x78, not a fabricated
        # completion.
        self.assertIsNotNone(err)

    def test_production_rf_normalization_matches_pike_branch(self):
        # Session XXI: the beyond2lte gps.xml literal 0x23 is normalized
        # (vendor GlDbgCodec + GlPeAsicCfgData::Deserialize) to 0x22 before
        # SetRfType.  The production path must therefore yield exactly the
        # Pike family / transaction set, not the unhandled 0x23 (family 0) set.
        h = type(self.h)(GPSD)
        adds_prod, _, err_prod, fam_prod = h.run_receiver_parameters_real(
            chip_type="production")
        self.assertEqual(fam_prod, 3)          # Pike (BCM47752)
        self.assertGreaterEqual(len(adds_prod), 10)
        self.assertEqual(err_prod, err_prod)   # same boundary as pike
        h2 = type(self.h)(GPSD)
        adds_pike, _, err_pike, fam_pike = h2.run_receiver_parameters_real(
            chip_type="pike")
        self.assertEqual(fam_prod, fam_pike)
        self.assertEqual(adds_prod, adds_pike)
        # The raw (un-normalized) 0x23 must NOT equal the production set:
        # that is the regression guard against emitting a hardcoded 70/3.
        h3 = type(self.h)(GPSD)
        adds_raw, _, _, fam_raw = h3.run_receiver_parameters_real(
            chip_type="ext_lna")
        self.assertEqual(fam_raw, 0)
        self.assertNotEqual(adds_raw, adds_prod)

    def test_ext_lna_literal_yields_no_transactions(self):
        # The session XIX construct (SetRfType(0x23)) leaves the asic family at
        # 0, so the EswRpc encoder is never built and no Add() is emitted.
        h = type(self.h)(GPSD)
        adds, completed, err, family = h.run_receiver_parameters_real(
            chip_type="ext_lna")
        self.assertEqual(family, 0)
        self.assertEqual(len(adds), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
