import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('trust', Path(__file__).resolve().parents[3] / 'configs/nftables/nuxel-zerotier-trust.py')
trust = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trust)

class TrustTests(unittest.TestCase):
    def test_membership_authority(self):
        rows = [dict(status='OK', type='PRIVATE', portDeviceName='ztvalid'),
                dict(status='ACCESS_DENIED', type='PRIVATE', portDeviceName='ztdenied'),
                dict(status='OK', type='PUBLIC', portDeviceName='ztpublic'),
                dict(status='OK', type='PRIVATE', portDeviceName='zt*')]
        self.assertEqual(trust.authorized(rows), ['ztvalid'])

    def test_scoped_replacement_and_no_transit(self):
        objects = [{'chain':dict(family='inet',table='nuxel_app_firewall',name=x,hook=x)} for x in ('input','output','forward')]
        objects += [{'chain':dict(family='inet',table='foreign',name='input',hook='input')},
                    {'rule':dict(family='inet',table='nuxel_ifaces',chain='input',handle=7,comment=trust.TAG)}]
        plan = trust.plan(objects,['ztvalid'])
        self.assertIn('delete rule inet nuxel_ifaces input handle 7',plan)
        self.assertIn('input iifname "ztvalid"',plan)
        self.assertIn('output oifname "ztvalid"',plan)
        self.assertNotIn('foreign',plan)
        self.assertNotIn('forward',plan)
        self.assertNotIn('zt*',plan)

if __name__ == '__main__': unittest.main()
