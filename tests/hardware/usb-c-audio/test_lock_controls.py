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
        self.metadata = {}; self.levels = []; self.viz_set = []
    def get_object(self, *a, **k): return self
    def GetCalls(self, **k): return self.calls
    def Get(self, iface, key, **k):
        if iface.endswith('.Player') and key == 'PlaybackStatus': return 'Playing'
        if iface.endswith('.Player') and key == 'Metadata': return self.metadata
        return 'Paused'
    def GetLevels(self, **k): return self.levels
    def SetVisible(self, on, **k): self.viz_set.append(bool(on))
    def Play(self, **k): self.actions.append('play')
    def Pause(self, **k): self.actions.append('pause')
    def AnswerCall(self, **k): self.actions.append('answer'); return True
    def HangupCall(self, **k): self.actions.append('hangup'); return True
    def close(self): self.closed = True

class LockControlTests(unittest.TestCase):
    def setUp(self):
        self.bus = FakeBus()
        fake = types.SimpleNamespace(bus=types.SimpleNamespace(BusConnection=lambda _: self.bus),
            Interface=lambda obj, _: obj, DBusException=RuntimeError)
        self.patch = patch.dict(sys.modules, dbus=fake); self.patch.start(); self.addCleanup(self.patch.stop)
        spec = importlib.util.spec_from_file_location('controls', ROOT / 'services/nuxel-bridge/src/lock_controls.py')
        self.mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.mod)
    def request(self, verb, **params): return self.mod.handle('org.nuxel.Home', verb, params)
    def test_only_home_may_control(self):
        self.assertFalse(self.mod.handle('org.nuxel.Notes', 'play', {})['success'])
        self.assertEqual(self.bus.actions, [])
    def test_no_launch_uri_unlock_or_other_mpris_methods(self):
        for verb in ('Raise', 'OpenUri', 'unlock', 'dial', 'set-volume', 'Quit'):
            self.assertFalse(self.request(verb)['success'])
        self.assertEqual(self.bus.actions, [])
    def test_play_blocked_for_all_live_call_states(self):
        for state in self.mod.ACTIVE:
            self.bus.calls = [(9, state, 'private caller', True)]
            self.assertFalse(self.request('play')['success'])
        self.assertEqual(self.bus.actions, [])
    def test_pause_works_during_call(self):
        self.bus.calls = [(9, 'active', 'private', True)]
        self.assertTrue(self.request('pause')['success'])
        self.assertEqual(self.bus.actions, ['pause'])
    def test_answer_requires_current_single_incoming_call(self):
        self.bus.calls = [(9, 'incoming', 'private', True)]
        self.assertFalse(self.request('answer', call_id=8)['success'])
        self.assertTrue(self.request('answer', call_id=9)['success'])
        self.bus.calls.append((10, 'active', 'other private', False))
        self.assertFalse(self.request('hangup', call_id=9)['success'])
        self.assertEqual(self.bus.actions, ['answer'])
    def test_status_omits_caller_and_closes_bus(self):
        self.bus.calls = [(9, 'incoming', 'private caller', True)]
        result = self.request('status')
        self.assertNotIn('private', str(result))
        self.assertTrue(self.bus.closed)
    def test_ended_call_cannot_be_answered(self):
        self.bus.calls = [(9, 'ended', 'private', True)]
        self.assertFalse(self.request('answer', call_id=9)['success'])
    def test_status_returns_metadata_and_spectrum(self):
        self.bus.metadata = {'xesam:title': 'Explode', 'xesam:artist': ['Ill Dynamics'], 'xesam:album': 'WIP'}
        self.bus.levels = [0.1, 0.5, 0.0]
        result = self.request('status')
        self.assertTrue(result['success'])
        self.assertEqual(result['metadata']['title'], 'Explode')
        self.assertEqual(result['metadata']['artist'], 'Ill Dynamics')
        self.assertEqual(result['spectrum'], [0.1, 0.5, 0.0])
    def test_set_visualization_is_allowlisted(self):
        self.assertTrue(self.request('set-visualization', on=True)['success'])
        self.assertEqual(self.bus.viz_set, [True])
    def test_set_visualization_false(self):
        self.bus.calls = []
        self.assertTrue(self.request('set-visualization', on=False)['success'])
        self.assertEqual(self.bus.viz_set, [False])
