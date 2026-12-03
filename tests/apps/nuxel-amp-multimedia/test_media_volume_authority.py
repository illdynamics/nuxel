"""Canonical 0-200% media volume authority + consent state machine (offline)."""
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class MediaVolumeAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.mod = load('nuxel_media_volume', 'services/nuxel-sound/nuxel_media_volume.py')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state = os.path.join(self.tmp.name, 'media-volume.json')
        self.consent = os.path.join(self.tmp.name, 'volume-consent.json')
        self.mv = self.mod.MediaVolume(path=self.state, consent_path=self.consent)

    def test_normal_range_0_100(self):
        for pct in (0, 25, 50, 75, 100):
            snap = self.mv.request(pct)
            self.assertTrue(snap['success'])
            self.assertEqual(snap['effective_percent'], pct)
            self.assertFalse(snap['extended_volume_authorized'])
            self.assertEqual(snap['max_media_volume'], 100)
            self.assertAlmostEqual(snap['sink_fraction'], pct / 100.0, places=6)
            self.assertEqual(snap['app_gain'], 1.0)

    def test_boost_requires_consent_and_holds_at_100(self):
        snap = self.mv.request(150)
        self.assertEqual(snap['effective_percent'], 100)
        self.assertEqual(snap['volume_percent'], 150)  # requested, not applied
        self.assertTrue(snap['consent_required'])
        self.assertFalse(snap['extended_volume_authorized'])

    def test_approval_applies_one_step_not_200(self):
        before = self.mv.request(100)['effective_percent']
        self.assertEqual(before, 100)
        # volume-up at 100%: refused, request raised but consent missing
        attempted = self.mv.request(105)
        self.assertEqual(attempted['effective_percent'], 100)
        self.assertTrue(attempted['consent_required'])
        approved = self.mv.authorize()
        self.assertTrue(approved['success'])
        self.assertTrue(approved['extended_volume_authorized'])
        # one normal step, not a jump to 200%
        step = self.mv.step('up')
        self.assertEqual(step['effective_percent'], 110)

    def test_cancel_keeps_100_and_no_consent(self):
        self.mv.request(120)
        self.assertFalse(self.mv.policy.is_authorized())
        self.assertEqual(self.mv.snapshot()['effective_percent'], 100)

    def test_authorised_range_up_to_200(self):
        self.mv.authorize()
        for pct in (100, 105, 110, 125, 150, 175, 195, 200):
            snap = self.mv.request(pct)
            self.assertEqual(snap['effective_percent'], pct)
            self.assertEqual(snap['max_media_volume'], 200)
            self.assertAlmostEqual(snap['app_gain'], pct / 100.0 if pct > 100 else 1.0, places=6)
        self.assertEqual(self.mv.request(999)['effective_percent'], 200)

    def test_clamp_and_invalid(self):
        self.mv.authorize()
        self.assertEqual(self.mv.request(-40)['effective_percent'], 0)
        for bad in (float('nan'), float('inf'), '150', True, None):
            out = self.mv.request(bad)
            self.assertFalse(out['success'])
            self.assertEqual(out['error'], 'invalid_volume')

    def test_gain_mapping_200_is_6_02_db(self):
        self.assertAlmostEqual(self.mod.gain_db(200), 6.0206, places=3)
        self.assertEqual(self.mod.app_gain(100), 1.0)
        self.assertEqual(self.mod.app_gain(200), 2.0)
        self.assertEqual(self.mod.sink_fraction(200), 1.0)  # no sink double-amp

    def test_consent_persists_across_restart(self):
        self.mv.authorize()
        self.mv.request(160)
        again = self.mod.MediaVolume(path=self.state, consent_path=self.consent)
        self.assertTrue(again.policy.is_authorized())
        self.assertEqual(again.snapshot()['effective_percent'], 160)

    def test_revoke_clamps_to_100(self):
        self.mv.authorize()
        self.mv.request(180)
        snap = self.mv.revoke()
        self.assertFalse(snap['extended_volume_authorized'])
        self.assertEqual(snap['effective_percent'], 100)
        self.assertEqual(snap['volume_percent'], 100)


class AmpGainStagingTests(unittest.TestCase):
    def setUp(self):
        self.mod = load('amp_media_volume', 'apps/nuxel-amp/nuxelamp/media_volume.py')

    def test_split_matches_engine_mapping(self):
        # The engine splits logical volume into (playbin 0..1, software 1..2).
        # These are the exact numbers the tests for engine.split() assert.
        expected = {80: (0.8, 1.0), 100: (1.0, 1.0), 150: (1.0, 1.5), 200: (1.0, 2.0)}
        for pct, (sink, gain) in expected.items():
            self.assertAlmostEqual(self.mod.sink_fraction(pct), sink, places=6)
            self.assertAlmostEqual(self.mod.app_gain(pct), gain, places=6)

    def test_no_double_amplification(self):
        # product of sink fraction and software gain must equal logical/100 once
        for pct in (50, 100, 125, 200):
            total = self.mod.sink_fraction(pct) * self.mod.app_gain(pct)
            self.assertAlmostEqual(total, pct / 100.0, places=6)


if __name__ == '__main__':
    unittest.main()
