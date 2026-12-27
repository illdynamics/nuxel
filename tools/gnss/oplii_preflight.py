"""Offline Operation LII checks. No transport, phone access or state changes."""
import argparse
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services/nuxel-gnss/src'))
from nuxel_meif_8002 import build_control_frame

# Operation LI final log, RAM image base 0x800000. Thumb TBB uses unsigned bytes.
WINDOW = bytes.fromhex("df e8 00 f0 04 0b 12 98 74 6d 4e")
IMAGE = None


class Offline(unittest.TestCase):
    def test_idle_dispatch(self):
        window = WINDOW
        if IMAGE:
            with IMAGE.open('rb') as image:
                image.seek(0x1c464)
                window = image.read(len(WINDOW))
            self.assertEqual(window, WINDOW, 'image layout differs, re-establish mapping')
        targets = [0x81c468 + 2 * entry for entry in window[4:]]
        self.assertEqual(targets, [0x81c470, 0x81c47e, 0x81c48c, 0x81c598,
                                   0x81c550, 0x81c542, 0x81c504])
        asm = (ROOT / '.tmp-xlv-re/ctrl_handler.asm').read_text()
        for addr in targets:
            self.assertIn(f'{addr:08x}:', asm)
        self.assertRegex(asm, r'0081c464:\s+tbb\s+\[pc, r0\]')

    def test_control_vectors(self):
        # Only the last vector is the historical passctrl capture.
        # The others check serialization, never a serial recommendation.
        for seq, state, body in [(1, 1, '010001000d00'), (1, 4, '010004001000'),
                                 (2, 4, '020004001100'), (3, 10, '03000a001800')]:
            self.assertEqual(build_control_frame(seq, state).hex(),
                             'a59303000800' + body + 'a568')

    def test_control_escaping(self):
        self.assertEqual(build_control_frame(0xa5, 4).hex(),
                         'a59303000800a5a5000400b400a568')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, help='matched local ram_image.bin')
    IMAGE = parser.parse_args().image
    print('Offline only. Table source:', IMAGE or 'LI captured bytes')
    unittest.main(argv=[sys.argv[0]], verbosity=2)
