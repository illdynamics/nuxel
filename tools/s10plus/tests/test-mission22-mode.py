#!/usr/bin/env python3
"""Offline source, container, timing and receiver contract gate for M22."""
import hashlib
import pathlib
import re
import struct
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'pwn/camera-tables-src/fimc-is-cis-2l4-setA.h'
FW = ROOT / 'pwn/s5k-firmware-out/s5k2l4.s5k'
CIS = ROOT / 'drivers/s10-camera-v4l2/s5k-cis.c'
CSIS = ROOT / 'drivers/s10-camera-v4l2/exynos9820-csis.c'

class RearMain60(unittest.TestCase):
    def test_kernel_container_validator(self):
        code = '''#include <stdio.h>
#include <stdlib.h>
#include "s5k-fw.h"
int main(int argc, char **argv) {
 FILE *f; long size; unsigned char *p; struct s5k_fw_view v;
 if (argc != 6) return 2;
 f=fopen(argv[1],"rb"); if (!f) return 3;
 if (fseek(f,0,SEEK_END)) return 4; size=ftell(f); rewind(f);
 p=malloc(size); if (!p || fread(p,1,size,f)!=(size_t)size) return 5;
 return !!s5k_fw_validate(p,size,strtol(argv[2],0,0),strtol(argv[3],0,0),
                          strtol(argv[4],0,0),strtol(argv[5],0,0),&v);
}'''
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)
            (path/'check.c').write_text(code)
            subprocess.run(['cc','-std=c11','-Wall','-Werror','-I',str(ROOT/'drivers/s10-camera-v4l2'),
                            str(path/'check.c'),'-o',str(path/'check')],check=True)
            for name,model,revision,modes,master in (('2l4','0x20c4','0xa102','3','0'),
                                                       ('3p9','0x3109','0xa101','2','1')):
                subprocess.run([str(path/'check'),str(ROOT/f'pwn/s5k-firmware-out/s5k{name}.s5k'),
                                model,revision,modes,master],check=True)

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
        self.assertIn('c->mode2l4_60 ? 566', csis)
        self.assertEqual(4032 * 2268 * 2 * 3, 54867456)

    def test_ultrawide_full_resolution_table(self):
        source=(ROOT/'pwn/camera-tables-src/fimc-is-cis-3p9-setA.h').read_text()
        match=re.search(r'const u32 sensor_3p9_setfile_A_4608x3456_30fps\[\] = \{(.*?)\};',source,re.S)
        self.assertIsNotNone(match)
        values=[int(x,16) for x in re.findall(r'0x[0-9A-Fa-f]+',match.group(1))]
        expected=b''.join(struct.pack('<HHB',*values[i:i+3]) for i in range(0,len(values),3))
        fw=(ROOT/'pwn/s5k-firmware-out/s5k3p9.s5k').read_bytes()
        self.assertEqual(struct.unpack_from('<H',fw,14)[0],4)
        self.assertEqual(struct.unpack_from('<I',fw,20)[0],len(fw))
        ident,_,offset,count=struct.unpack_from('<HHII',fw,24+2*12)
        self.assertEqual((ident,count),(257,len(values)//3))
        self.assertEqual(fw[offset:offset+count*5],expected)
        self.assertAlmostEqual(559619048/(5088*3666),30.0,places=1)
        self.assertIn('MODE_STREAM(4608, 3456, 5088, 3666',CIS.read_text())
        self.assertIn('fmt->width == 4608 && fmt->height == 3456',CSIS.read_text())

    def test_other_sensor_candidate_contracts(self):
        cis=CIS.read_text(); csis=CSIS.read_text()
        for geometry in ('4032, 3024, 4712, 3400',
                         '3648, 2736, 9384, 2864',
                         '768, 576, 3688, 628'):
            self.assertIn('MODE_STREAM('+geometry,cis)
        self.assertIn('modes[0].stream_mode = maximum_modes',cis)
        self.assertIn('modes[6].stream_mode = maximum_modes',cis)
        self.assertIn('c->mode3j1_full ? 684',csis)
        self.assertIn('fmt->width == 768 && fmt->height == 576',csis)

if __name__ == '__main__':
    unittest.main()
