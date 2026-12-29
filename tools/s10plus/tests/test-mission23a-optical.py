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
    def test_cli_rejects_invalid_pair(self):
        import subprocess
        pa=self.d/'a.json'; pb=self.d/'b.json'; pa.write_text(json.dumps(meta('s5k4ha'))); pb.write_text(json.dumps(meta('s5k3j1', uncropped=False)))
        r=subprocess.run(['python3', str(ROOT/'tools/s10plus/m23-optical-compare.py'),'--a',str(self.d/'wide.png'),'--meta-a',str(pa),'--b',str(self.d/'main.png'),'--meta-b',str(pb)],capture_output=True,text=True)
        self.assertEqual(r.returncode,2); self.assertIn('INVALID_PAIR',r.stdout)
if __name__ == '__main__': unittest.main()
