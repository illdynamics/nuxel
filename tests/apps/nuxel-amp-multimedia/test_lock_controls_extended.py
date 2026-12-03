"""Regression tests for the extended lock-controls (visualization/media) verbs."""
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]


class FakeBus:
    def __init__(self):
        self.calls = []; self.actions = []; self.closed = False
        self.props = {
            'org.mpris.MediaPlayer2.Player': {'PlaybackStatus': 'Playing'},
            'org.nuxel.Amp.Media1': {'ShowQuickSettingsPlayer': True},
        }
        self.metadata = {}
        self.frame = (True, 3, [0] * 24, [128] * 128)
        self.can_next = True; self.can_prev = True
    def get_object(self, *a, **k): return self
    def GetCalls(self, **k): return []
    def Get(self, iface, prop, **k):
        if prop == 'Metadata': return self.metadata
        if prop == 'CanGoNext': return self.can_next
        if prop == 'CanGoPrevious': return self.can_prev
        return self.props.get(iface, {}).get(prop, 'Paused')
    def Play(self, **k): self.actions.append('play')
    def Pause(self, **k): self.actions.append('pause')
    def PlayPause(self, **k): self.actions.append('play-pause')
    def Next(self, **k): self.actions.append('next')
    def Previous(self, **k): self.actions.append('previous')
    def GetFrame(self, **k): return self.frame
    def close(self): self.closed = True


class ExtendedLockControlsTests(unittest.TestCase):
    def setUp(self):
        self.bus = FakeBus()
        fake = types.SimpleNamespace(
            bus=types.SimpleNamespace(BusConnection=lambda _: self.bus),
            Interface=lambda obj, _: obj, DBusException=RuntimeError,
            Dictionary=dict, String=str, Array=list)
        self.patch = patch.dict(sys.modules, dbus=fake); self.patch.start(); self.addCleanup(self.patch.stop)
        spec = importlib.util.spec_from_file_location('controls', ROOT / 'services/nuxel-bridge/src/lock_controls.py')
        self.mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.mod)
    def request(self, verb, **params): return self.mod.handle('org.nuxel.Home', verb, params)
    def test_status_returns_metadata_and_flags(self):
        r = self.request('status')
        self.assertTrue(r['success'])
        self.assertIn('persistent_card_enabled', r)
        self.assertIn('metadata', r)
        self.assertIn('can_go_next', r)
    def test_frame_returns_validated_payload(self):
        r = self.request('frame')
        self.assertTrue(r['success'])
        f = r['frame']
        self.assertIn('available', f)
        self.assertIn('levels', f)
        self.assertIn('wave', f)
    def test_next_previous_capability(self):
        self.request('next'); self.request('previous')
        self.assertEqual(self.bus.actions, ['next', 'previous'])
    def test_play_pause_verbs(self):
        self.request('play-pause')
        self.assertEqual(self.bus.actions, ['play-pause'])


if __name__ == '__main__':
    unittest.main()
