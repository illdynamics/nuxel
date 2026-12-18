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


if __name__ == "__main__":
    unittest.main(verbosity=2)
