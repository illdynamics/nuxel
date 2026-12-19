#!/usr/bin/env python3
"""Verify the gps.xml -> enum recovery against the matched gpsd's tables.

Offline; skips if the owner-local gpsd artifact is absent.  No hardware.
"""
import os
import unittest

GPSD = os.path.expanduser("~/nuxel-gnss-artifacts-DTK9/gpsd")


def _have():
    return os.path.exists(GPSD)


@unittest.skipUnless(_have(), "vendor gpsd absent")
class AsicConfigTableTests(unittest.TestCase):
    def test_rf_type_table_resolves_4755_ext_lna(self):
        import asic_config_tables as act
        r = act.resolve(GPSD)
        names = dict(r["rf_type_table"])
        self.assertEqual(names["GL_RF_4755_BRCM_EXT_LNA"], 0x23)
        self.assertEqual(names["GL_RF_4755_BRCM"], 0x22)
        self.assertEqual(names["GL_RF_4755_BRCM_1P3V"], 0x24)
        self.assertEqual(r["rf_type_4755_ext_lna"], 0x23)

    def test_freq_plan_table_resolves_target(self):
        import asic_config_tables as act
        r = act.resolve(GPSD)
        names = dict(r["freq_plan_table"])
        self.assertEqual(
            names["FRQ_PLAN_26MHZ_2PPM_49_152MHZ_300PPB"], 0x2F)
        self.assertEqual(names["FRQ_PLAN_26MHZ_2PPM_10MHZ_300PPB"], 0x29)
        self.assertEqual(r["freq_plan_26mhz_49_152mhz_300ppb"], 0x2F)

    def test_multi_carr_mode_table_resolves_l1(self):
        import asic_config_tables as act
        r = act.resolve(GPSD)
        names = dict(r["multi_carr_mode_table"])
        self.assertEqual(names["GL_MULTI_CARR_RF_MODE_L1"], 0x1)
        self.assertEqual(names["GL_MULTI_CARR_RF_MODE_L1_L5"], 0x2)
        self.assertEqual(r["multi_carr_rf_mode_l1"], 0x1)

    def test_rf_type_0x23_normalizes_to_0x22_pike_branch(self):
        # Session XXI: the vendor normalizes GL_RF_4755_BRCM_EXT_LNA (0x23)
        # to GL_RF_4755_BRCM (0x22) in GlDbgCodec::Read/Write(GL_RF_TYPE)
        # (0x2db148 / 0x2e75b0) and GlPeAsicCfgData::Deserialize
        # (0x3e491c..0x3e4940).  The normalized value is what
        # GlMeSrdAsicConfig::SetRfType handles (Pike family 3).
        import asic_config_tables as act
        self.assertEqual(act.normalize_rf_type_for_config(0x23), 0x22)
        # 0x22 stays 0x22; unrelated enums are untouched.
        self.assertEqual(act.normalize_rf_type_for_config(0x22), 0x22)
        self.assertEqual(act.normalize_rf_type_for_config(0x24), 0x24)
        self.assertEqual(act.normalize_rf_type_for_config(0x19), 0x19)
        # The deserialize guard is "w9 < 5" (pike_flag): a flag >= 5
        # suppresses the rewrite in the vendor code.
        self.assertEqual(
            act.normalize_rf_type_for_config(0x23, pike_flag=4), 0x22)
        self.assertEqual(
            act.normalize_rf_type_for_config(0x23, pike_flag=5), 0x23)


if __name__ == "__main__":
    unittest.main(verbosity=2)
