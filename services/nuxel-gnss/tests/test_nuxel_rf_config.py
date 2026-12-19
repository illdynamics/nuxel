"""Deterministic pinning of the recovered Pike/BCM47752 RF calibration constants.

These vectors were recovered from relocated-image execution of the hash-matched
DTK9 gpsd (Operation XXXII); the test pins them so a future accidental edit of
the native constants is caught offline.  No hardware is touched.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from nuxel_rf_config import (
    RF_INIT_TYPE_BYTES, RF_INIT_U32S, RF_INIT_U16, RF_INIT_U8,
    RF_REF_CLOCK_HZ, RF_RCCAL_BYTES,
    RF_REF_CLOCK_COEFF_PPM, RF_REF_CLOCK_COEFF_PPB,
    CNTIN_CLOCK_HZ, CNTIN_COEFF_300, CNTIN_MI_LENGTH_MS,
    RF_APB_ANALOG_ENTRIES,
)


class RfConfigConstantsTests(unittest.TestCase):
    def test_rf_init_type_bytes(self):
        self.assertEqual(len(RF_INIT_TYPE_BYTES), 44)
        self.assertEqual(RF_INIT_TYPE_BYTES.hex(),
            "df3cc67e8457e9c1bc4fc4528bec2e90"
            "e77f5d04b30e0000"
            "eccbb12756c8ea88dc8f1577002b2d00"
            "22686300")

    def test_rf_init_u32s(self):
        self.assertEqual(RF_INIT_U32S, (
            0x7EC63CDF, 0xC1E95784, 0x52C44FBC, 0x902EEC8B, 0x045D7FE7,
            0x00000EB3, 0x27B1CBEC, 0x88EAC856, 0x77158FDC, 0x002B2D00))
        self.assertEqual(RF_INIT_U16, 0x6822)
        self.assertEqual(RF_INIT_U8, 0x63)

    def test_rf_rccal_bytes(self):
        self.assertEqual(len(RF_RCCAL_BYTES), 11)
        self.assertEqual(RF_RCCAL_BYTES.hex(), "1a000064d0000000000000")
        self.assertEqual(RF_RCCAL_BYTES[0], 26)  # round(26e6/1e6)

    def test_clock_values(self):
        self.assertEqual(RF_REF_CLOCK_HZ, 26_000_000)
        self.assertEqual(RF_REF_CLOCK_COEFF_PPM, 2000)
        self.assertEqual(RF_REF_CLOCK_COEFF_PPB, 300)
        self.assertEqual(CNTIN_CLOCK_HZ, 49_152_000)
        self.assertEqual(CNTIN_COEFF_300, 300)
        self.assertEqual(CNTIN_MI_LENGTH_MS, 1000)

    def test_analog_apb_entry(self):
        self.assertEqual(RF_APB_ANALOG_ENTRIES, ((0xE0, 0x00EF, 0x00000080),))


if __name__ == "__main__":
    unittest.main()
