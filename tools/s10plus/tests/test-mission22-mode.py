#!/usr/bin/env python3
"""Offline source, container, timing and receiver contract gate for M22."""
import hashlib
import pathlib
import re
import struct
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'pwn/camera-tables-src/fimc-is-cis-2l4-setA.h'
FW = ROOT / 'pwn/s5k-firmware-out/s5k2l4.s5k'
CIS = ROOT / 'drivers/s10-camera-v4l2/s5k-cis.c'
CSIS = ROOT / 'drivers/s10-camera-v4l2/exynos9820-csis.c'

class RearMain60(unittest.TestCase):
    def test_exact_stock_table_and_container(self):
        source = SOURCE.read_text()
        match = re.search(r'const u32 sensor_2l4_setfile_A_4032x2268_60fps\[\] = \{(.*?)\};', source, re.S)
        self.assertIsNotNone(match)
        values = [int(x, 16) for x in re.findall(r'0x[0-9A-Fa-f]+', match.group(1))]
        expected = b''.join(struct.pack('<HHB', *values[i:i+3]) for i in range(0, len(values), 3))
        fw = FW.read_bytes()
        self.assertEqual(fw[:8], b'S10S5K1\0')
        self.assertEqual(struct.unpack_from('<H', fw, 14)[0], 4)
        self.assertEqual(struct.unpack_from('<I', fw, 20)[0], len(fw))
        offsets = []
        for i in range(4):
            ident, reserved, offset, count = struct.unpack_from('<HHII', fw, 24 + i*12)
            self.assertEqual((ident, reserved), (0 if i == 0 else 0xff+i, 0))
            offsets.append((offset, count))
        self.assertEqual(fw[offsets[3][0]:offsets[3][0]+offsets[3][1]*5], expected)
        self.assertEqual(hashlib.sha256(fw).hexdigest(),
                         re.search(r'S5K2L4_FW_SHA256 "([0-9a-f]+)"',
                                   (ROOT/'drivers/s10-camera-v4l2/s5k-fw-manifest.h').read_text()).group(1))

    def test_timing_and_receiver(self):
        source = SOURCE.read_text()
        self.assertIn('0x0342,\t0x0E88', source)
        self.assertIn('0x0340,\t0x12E4', source)
        fps = 4321776000 / (14880 * 4836)
        self.assertGreater(fps, 59.9)
        self.assertLess(fps, 60.2)
        self.assertLess(4032 * 2268 * 60 * 10, 4 * 2177500000)
        cis = CIS.read_text()
        csis = CSIS.read_text()
        self.assertIn('MODE_STREAM(4032, 2268, 14880, 4836, 4321776000LL, 1088750000', cis)
        self.assertIn('module_param(rear_main_60, bool, 0444)', cis)
        self.assertIn('!rear_main_60', cis)
        self.assertIn('fmt->width == 4032 && fmt->height == 2268', csis)
        self.assertIn('c->mode2l4_60 ? 566 : 378', csis)
        self.assertEqual(4032 * 2268 * 2 * 3, 54867456)

if __name__ == '__main__':
    unittest.main()
