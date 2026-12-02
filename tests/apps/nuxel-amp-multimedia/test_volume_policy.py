"""Unit tests for the extended-volume consent policy (no hardware)."""
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def load_volume_policy():
    spec = importlib.util.spec_from_file_location(
        'nuxel_volume_policy', ROOT / 'services/nuxel-sound/nuxel_volume_policy.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class VolumePolicyTests(unittest.TestCase):
    def setUp(self):
        self.mod = load_volume_policy()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, 'volume-consent.json')

    def test_default_unauthorized_clamps_to_100(self):
        p = self.mod.VolumePolicy(path=self.path)
        self.assertFalse(p.is_authorized())
        self.assertEqual(p.clamp(150), 100)
        self.assertEqual(p.clamp(200), 100)
        self.assertEqual(p.clamp(80), 80)

    def test_authorize_unlocks_200_range(self):
        p = self.mod.VolumePolicy(path=self.path)
        self.assertTrue(p.authorize()['success'])
        self.assertTrue(p.is_authorized())
        self.assertEqual(p.clamp(150), 150)
        self.assertEqual(p.clamp(200), 200)
        self.assertEqual(p.clamp(999), 200)

    def test_consent_persists_across_reload(self):
        p = self.mod.VolumePolicy(path=self.path)
        p.authorize()
        p2 = self.mod.VolumePolicy(path=self.path)
        self.assertTrue(p2.is_authorized())

    def test_revoke_clamps_and_clears(self):
        p = self.mod.VolumePolicy(path=self.path)
        p.authorize()
        self.assertTrue(p.revoke()['success'])
        self.assertFalse(p.is_authorized())
        self.assertEqual(p.clamp(200), 100)

    def test_invalid_volume_rejected(self):
        p = self.mod.VolumePolicy(path=self.path)
        p.authorize()
        self.assertEqual(p.clamp('not-a-number'), 100)


if __name__ == '__main__':
    unittest.main()
