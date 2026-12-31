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
    def get_object(self, *a, **k): return self
    def GetCalls(self, **k): return self.calls
    def Get(self, *a, **k): return 'Paused'
    def Play(self, **k): self.actions.append('play')
    def Pause(self, **k): self.actions.append('pause')
    def AnswerCallById(self, call_id, **k): self.actions.append(("answer", call_id)); return True
    def HangupCallById(self, call_id, **k): self.actions.append(("hangup", call_id)); return True
    def close(self): self.closed = True

class LockControlTests(unittest.TestCase):
    def setUp(self):
        self.bus = FakeBus()
        fake = types.SimpleNamespace(bus=types.SimpleNamespace(BusConnection=lambda _: self.bus),
            UInt32=int, Interface=lambda obj, _: obj, DBusException=RuntimeError)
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
    def test_only_the_requested_live_leg_is_controlled(self):
        self.bus.calls = [(9, 'incoming', 'private', True)]
        self.assertFalse(self.request('answer', call_id=8)['success'])
        self.assertTrue(self.request('answer', call_id=9)['success'])
        self.bus.calls.append((10, 'active', 'other private', False))
        self.assertFalse(self.request('hangup', call_id=8)['success'])
        self.assertTrue(self.request('hangup', call_id=9)['success'])
        self.assertEqual(self.bus.actions, [("answer", 9), ("hangup", 9)])
    def test_status_omits_caller_and_closes_bus(self):
        self.bus.calls = [(9, 'incoming', 'private caller', True)]
        result = self.request('status')
        self.assertNotIn('private', str(result))
        self.assertTrue(self.bus.closed)
    def test_ended_call_cannot_be_answered(self):
        self.bus.calls = [(9, 'ended', 'private', True)]
        self.assertFalse(self.request('answer', call_id=9)['success'])
