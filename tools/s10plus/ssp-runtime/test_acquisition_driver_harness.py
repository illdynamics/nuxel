#!/usr/bin/env python3
"""Verify the real-config accessor capture for the beyond2lte config object.

Offline; skips when the owner-local gpsd artifact or analysis deps are absent.
Nothing here opens a device or transmits.
"""
import os
import unittest

GPSD = os.path.expanduser("~/nuxel-gnss-artifacts-DTK9/gpsd")
GPS_XML = os.environ.get("GPS_XML", "/tmp/gps.xml")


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

    def test_firmware_gated_limits_stay_zero_without_firmware(self):
        # These limits are populated by the firmware capability report
        # (bri_wait4asic_ready), not by offline construction; they must NOT be
        # fabricated.  Asserting zero here pins the honest boundary.
        acc = self.h.capture_config_accessors()
        self.assertEqual(acc["GetMaxNumSats"], 0)
        self.assertEqual(acc["GetMaxNumCarriers"], 0)
        self.assertEqual(acc["GetClockFrequencyHz"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
