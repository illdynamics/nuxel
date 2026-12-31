#!/usr/bin/env python3
"""Dry-run and mock are never physical; strict record counter rollback/no fakes."""
import importlib.util, pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('h',ROOT/'tools/s10plus/m23-physical-harness.py'); h=importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
class Harness(unittest.TestCase):
    def test_dry_and_mock_never_become_device_results(self):
        d=h.status_rows([], 'dry_run'); m=h.status_rows([{'kind':k,'synthetic':True} for k,_,_ in h.PLAN],'mock')
        self.assertTrue(all(x['status']=='DRY_RUN' for x in d)); self.assertTrue(all(x['status']=='MOCK_ONLY' for x in m))
    def test_record_counters_reject_incomplete_synthetic_and_concatenated(self):
        rec=[]
        for kind,n,_ in h.PLAN:
            for i in range(n):
                r={'kind':kind,'plan_id':i,'verified':True,'cleanup':True,'sensor':'s5k4ha','sha256':('%064x'%i),
                   'from':'front_main' if kind=='front_front_switches' and i%2==0 else 'front_aux',
                   'to':'front_aux' if kind=='front_front_switches' and i%2==0 else 'front_main',
                   'role':'front_aux','mode_id':'4HA-A00','duration_s':600,'natural_audio':True,
                   'single_continuous':True,'concatenated':False}
                if kind=='front_rear_switches':
                    rear=('rear_main','rear_wide','rear_tele')[i%3]
                    r['from'],r['to']=(('front_aux',rear) if i%2==0 else (rear,'front_aux'))
                rec.append(r)
        # incomplete plan (no rows) is not PASS; any synthetic row poisons that gate
        self.assertTrue(all(x['status']=='INCOMPLETE' for x in h.status_rows([], 'physical')))
        r=h.status_rows(rec,'physical')
        self.assertEqual(r[-1]['status'],'PASS')
        self.assertEqual(h.status_rows(rec[:-1],'physical')[-1]['status'],'INCOMPLETE')
        rec[-1]['concatenated']=True; self.assertEqual(h.status_rows(rec,'physical')[-1]['status'],'INCOMPLETE')
if __name__=='__main__': unittest.main()
