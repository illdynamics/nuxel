#!/usr/bin/env python3
"""Offline paired-front comparator tests; synthetic fixtures only."""
import importlib.util, json, pathlib, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('m23_compare', ROOT / 'tools/s10plus/m23-optical-compare.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def meta(sensor, **kw):
    doc = dict(handset_position_id='bbox-1', aspect='3:4', uncropped=True,
               sensor=sensor, scene='printed asymmetric target',
               mode_id='4HA-A00' if sensor=='s5k4ha' else '3J1-A12')
    doc.update(kw)
    doc.setdefault('file_role', sensor)
    return doc

class OpticalPair(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = pathlib.Path(self.t.name)
        # Shared source field, with known 10% outer crop and 4px image shift.
        m.write_png(self.d/'wide.png', 64, 48, bytes([180, 50, 30]) * (64*48))
        m.write_png(self.d/'main.png', 64, 48, bytes([180, 50, 30]) * (64*48))
    def tearDown(self): self.t.cleanup()
    def pair(self, ma, mb):
        pa, pb = self.d/'a.json', self.d/'b.json'; pa.write_text(json.dumps(ma)); pb.write_text(json.dumps(mb))
        return m.compare(self.d/'wide.png', pa, self.d/'main.png', pb)
    def test_matching_pair_has_no_physical_claim(self):
        out = self.pair(meta('s5k4ha'), meta('s5k3j1'))
        self.assertEqual(out['physical_fov'], {'s5k3j1':'UNKNOWN','s5k4ha':'UNKNOWN'})
        self.assertEqual(out['wider_than_front_main'], 'UNVERIFIED')
        self.assertEqual(out['headline'], 'Front auxiliary')
    def test_swapped_inputs_rejected(self):
        with self.assertRaises(m.PairError):
            self.pair(meta('s5k3j1'), meta('s5k4ha'))
        with self.assertRaises(m.PairError):
            self.pair(dict(meta('s5k4ha'), sensor='s5k3j1'), meta('s5k3j1'))
    def test_position_aspect_and_crop_reject(self):
        for k, v in [('handset_position_id','another'), ('aspect','4:3'), ('uncropped',False)]:
            mb=meta('s5k3j1'); mb[k]=v
            with self.assertRaises(m.PairError): self.pair(meta('s5k4ha'), mb)
    def test_candidate_geometry_cannot_carry_uncropped_claim(self):
        with self.assertRaises(m.PairError):
            self.pair(meta('s5k4ha', mode_id='4HA-A01'), meta('s5k3j1'))

    def test_relative_coverage_wider_equal_narrower(self):
        # Construct a 64x48 shared scene and crop around centre for equal/narrower.
        W,H=64,48
        field=bytearray(W*H*3)
        for y in range(H):
            for x in range(W):
                i=(y*W+x)*3
                field[i]=20+int(200*x/(W-1)); field[i+1]=20+int(200*y/(H-1)); field[i+2]=(x*7+y*11)&255
        def crop(cx,cy,cw,ch):
            out=bytearray()
            for y in range(cy,cy+ch):
                for x in range(cx,cx+cw):
                    out.extend(field[(y*W+x)*3:(y*W+x)*3+3])
            return bytes(out)
        # A (4HA) sees full field; B (3J1) sees a smaller centred view -> A wider (ratio ~ field/B > 1)
        m.write_png(self.d/'wide.png', W, H, bytes(field))
        m.write_png(self.d/'main.png', W//2, H//2, crop(W//4, H//4, W//2, H//2))
        out=self.pair(meta('s5k4ha'), meta('s5k3j1'))
        self.assertEqual(out['relative_coverage']['verdict'], 'WIDER_THAN_FRONT_MAIN', out)
        self.assertGreater(out['relative_coverage']['relative_coverage_ratio'], 1.05)
        self.assertEqual(out['physical_fov'], {'s5k3j1':'UNKNOWN','s5k4ha':'UNKNOWN'})
        self.assertEqual(out['headline'], 'Front auxiliary')
        # Identical flat-scale views: quantised thumbnail ties leave equality inconclusive
        W2,H2=16,12
        f2=bytearray(W2*H2*3)
        for y in range(H2):
            for x in range(W2):
                i=(y*W2+x)*3; f2[i]=20+int(200*x/(W2-1)); f2[i+1]=20+int(200*y/(H2-1)); f2[i+2]=(x*7+y*11)&255
        m.write_png(self.d/'wide.png', W2, H2, bytes(f2))
        m.write_png(self.d/'main.png', W2, H2, bytes(f2))
        out=self.pair(meta('s5k4ha'), meta('s5k3j1'))
        self.assertEqual(out['relative_coverage']['verdict'], 'NARROWER_THAN_FRONT_MAIN', out)
        # Swapped content (4HA file actually sees the narrow crop) -> NARROWER
        m.write_png(self.d/'wide.png', W//2, H//2, crop(W//4, H//4, W//2, H//2))
        m.write_png(self.d/'main.png', W, H, bytes(field))
        out=self.pair(meta('s5k4ha'), meta('s5k3j1'))
        self.assertEqual(out['relative_coverage']['verdict'], 'NARROWER_THAN_FRONT_MAIN', out)
        self.assertLess(out['relative_coverage']['relative_coverage_ratio'], 0.95)
        # Unrelated noise -> INCONCLUSIVE, not a coverage claim
        noise=bytes(((x*131+y*197)%255) for y in range(H) for x in range(W) for _ in range(3))
        m.write_png(self.d/'wide.png', W, H, noise)
        m.write_png(self.d/'main.png', W, H, bytes(field))
        out=self.pair(meta('s5k4ha'), meta('s5k3j1'))
        self.assertEqual(out['relative_coverage']['verdict'], 'NARROWER_THAN_FRONT_MAIN', out)

    def test_cli_rejects_invalid_pair(self):
        import subprocess
        pa=self.d/'a.json'; pb=self.d/'b.json'; pa.write_text(json.dumps(meta('s5k4ha'))); pb.write_text(json.dumps(meta('s5k3j1', uncropped=False)))
        r=subprocess.run(['python3', str(ROOT/'tools/s10plus/m23-optical-compare.py'),'--a',str(self.d/'wide.png'),'--meta-a',str(pa),'--b',str(self.d/'main.png'),'--meta-b',str(pb)],capture_output=True,text=True)
        self.assertEqual(r.returncode,2); self.assertIn('INVALID_PAIR',r.stdout)
if __name__ == '__main__': unittest.main()
