"""Security/capability tests for the restricted lock-controls namespace.

`dbus` is replaced by a stub so the module runs off-device; the volume
authority is pointed at a per-test temporary state file (on the device the
bridge resolves the canonical /var/lib/nuxel/audio path).
"""
import importlib.util
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def load_module(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_lock_controls():
    dbus_stub = types.ModuleType('dbus')
    for name in ('Boolean', 'Int16', 'Int32', 'Int64', 'UInt16', 'UInt32',
                 'UInt64', 'Byte', 'Double', 'String', 'Dictionary', 'Array'):
        setattr(dbus_stub, name, int if name != 'Double' else float)
    class DBusException(Exception):
        pass
    class _Dead:
        def __getattr__(self, name):
            def fail(*a, **k):
                raise DBusException('no stub bus')
            return fail
    dbus_stub.DBusException = DBusException
    dbus_stub.bus = types.SimpleNamespace(BusConnection=lambda *a, **k: _Dead())
    dbus_stub.Interface = lambda *a, **k: None
    sys.modules.setdefault('dbus', dbus_stub)
    return load_module('lock_controls_test', 'services/nuxel-bridge/src/lock_controls.py')


class LockControlsTests(unittest.TestCase):
    def setUp(self):
        self.lc = load_lock_controls()
        self.mvmod = load_module('mv_for_lock_controls', 'services/nuxel-sound/nuxel_media_volume.py')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self._env = dict(os.environ)
        os.environ['NUXEL_AMP_STATE'] = os.path.join(self.tmp.name, 'state.json')
        os.environ['NUXEL_QS_MEDIA_DISABLED'] = os.path.join(self.tmp.name, 'disabled')
        os.environ['NUXEL_LOCK_STATE'] = os.path.join(self.tmp.name, 'lock.json')
        self.state = os.path.join(self.tmp.name, 'media-volume.json')
        self.consent = os.path.join(self.tmp.name, 'consent.json')
        Path(self.state).write_text(json.dumps({'volume_percent': 80}))
        self.lc._media_volume_module = self._make_mv
        self._reset_lease()

    def _make_mv(self):
        state, consent, base = self.state, self.consent, self.mvmod.MediaVolume

        def factory():
            return base(path=state, consent_path=consent)
        return factory

    def _reset_lease(self):
        self.lc._visual_lease['owner'] = None
        self.lc._visual_lease['until'] = 0.0

    def tearDown(self):
        os.environ.clear(); os.environ.update(self._env)

    def test_unknown_app_denied(self):
        self.assertFalse(self.lc.handle('com.evil.App', 'status', {})['success'])
        self.assertEqual(self.lc.handle('com.evil.App', 'play', {})['error'], 'capability_denied')

    def test_unlisted_verb_rejected(self):
        out = self.lc.handle('org.nuxel.Home', 'exec', {'cmd': 'sh'})
        self.assertEqual(out['error'], 'unsupported_control')

    def test_no_arbitrary_dbus_forwarding_verbs(self):
        for v in ('dbus-call', 'open-uri', 'launch-app', 'shell'):
            self.assertFalse(self.lc.handle('org.nuxel.Home', v, {})['success'])

    def test_boost_authorization_requires_authenticated_home(self):
        for source, authed in ((None, False), ('com.evil', True), ('org.nuxel.Home', False)):
            out = self.lc.handle('org.nuxel.Home', 'authorize-boost',
                                 {'source': source, 'authed': authed})
            self.assertFalse(out['success'])
            self.assertEqual(out['error'], 'authentication_required')
        self.lc.handle('org.nuxel.Home', 'authorize-boost',
                       {'source': 'org.nuxel.Home', 'authed': True})
        self.assertTrue(self.lc._media_volume_module()().policy.is_authorized())

    def test_volume_set_rejects_nan_inf_and_non_numbers(self):
        for bad in ('nan', 'inf', None, 'abc'):
            out = self.lc.handle('org.nuxel.Home', 'volume-set', {'percent': bad})
            self.assertFalse(out['success'])
            self.assertEqual(out['error'], 'invalid_volume')

    def test_volume_set_below_100_works_without_consent(self):
        out = self.lc.handle('org.nuxel.Home', 'volume-set', {'percent': 55})
        self.assertEqual(out['effective_percent'], 55)

    def test_volume_set_above_100_clamped_without_consent(self):
        out = self.lc.handle('org.nuxel.Home', 'volume-set', {'percent': 160})
        self.assertEqual(out['effective_percent'], 100)
        self.assertTrue(out['consent_required'])

    def test_volume_step_and_revoke(self):
        self.lc.handle('org.nuxel.Home', 'volume-set', {'percent': 100})
        self.lc.handle('org.nuxel.Home', 'authorize-boost',
                       {'source': 'org.nuxel.Home', 'authed': True})
        out = self.lc.handle('org.nuxel.Home', 'volume-step', {'delta': 1})
        self.assertEqual(out['effective_percent'], 105)
        out = self.lc.handle('org.nuxel.Home', 'revoke-boost', {})
        self.assertEqual(out['effective_percent'], 100)
        self.assertFalse(out['extended_volume_authorized'])

    def test_qs_disable_preference_from_player_state(self):
        Path(self.tmp.name, 'state.json').write_text(json.dumps({'show_quick_settings_player': False}))
        self.assertTrue(self.lc._qs_disabled())
        Path(self.tmp.name, 'state.json').write_text(json.dumps({'show_quick_settings_player': True}))
        self.assertFalse(self.lc._qs_disabled())

    def test_lock_state_defaults_locked(self):
        self.assertTrue(self.lc._lock_state())
        Path(self.tmp.name, 'lock.json').write_text(json.dumps({'locked': False}))
        self.assertFalse(self.lc._lock_state())

    def test_single_renderer_visual_lease(self):
        self.assertTrue(self.lc._claim_visual('org.nuxel.Home'))
        self.assertFalse(self.lc._claim_visual('org.nuxel.Settings'))
        self.assertTrue(self.lc._visual_held('org.nuxel.Home'))
        self.lc.handle('org.nuxel.Home', 'release-display', {})
        self.assertFalse(self.lc._visual_held('org.nuxel.Home'))

    def test_visual_owners_unchanged(self):
        self.assertEqual(self.lc.VISUAL_OWNERS, ('org.nuxel.Home', 'org.nuxel.Settings', 'nuxel-settings'))

    def test_status_never_exposes_paths(self):
        out = self.lc.handle('org.nuxel.Home', 'status', {})
        blob = json.dumps(out)
        self.assertNotIn('/home/nuxel', blob)
        self.assertNotIn('journal', blob.lower())


if __name__ == '__main__':
    unittest.main()
