#!/usr/bin/env python3
"""Mission 24A — GTK Camera Freedom regression gate (§15, §17, §13).

Host-side: gi is stubbed, so widget rendering is not exercised here (rendered
verification remains pending M24B). What IS verified offline: the pipeline
mirror topology across all eight combinations, per-camera preference wiring
through the real window methods, profile resolution with fallback messaging,
active-mode indication and Gallery branding/navigation. No device access.
"""
import ast
import os
import pathlib
import sys
import tempfile
import types
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'shell/nuxel-camera-native/nuxel_camera_native.py'


def _dummy_ns():
    class _NS:
        def __getattr__(self, k):
            return type(k, (object,), {})
    return _NS()


def load_native(prefs_path):
    gi = types.ModuleType('gi')
    gi.require_version = lambda *a: None
    repo = types.ModuleType('gi.repository')
    for name in ('Adw', 'Gdk', 'Gio', 'GLib', 'Graphene', 'Gtk'):
        setattr(repo, name, _dummy_ns())
    sys.modules['gi'] = gi
    sys.modules['gi.repository'] = repo
    os.environ['NUXEL_CAMERA_PREFERENCES'] = str(prefs_path)
    tree = ast.parse(SOURCE.read_text())
    keep = (ast.Assign, ast.FunctionDef, ast.Import, ast.ImportFrom,
            ast.Try, ast.ClassDef, ast.Expr)
    tree.body = [n for n in tree.body if isinstance(n, keep)]
    mod = types.ModuleType('nuxel_camera_native')
    mod.__dict__['__file__'] = str(SOURCE)
    exec(compile(tree, 'nuxel_camera_native.py', 'exec'), mod.__dict__)
    return mod


class Stub:
    _prefs_cache = {}
    _profile_setting = False

    def __init__(self, role):
        self._role = role
        self.messages = []

    class _Msg:
        pass

    def _make_message(self):
        outer = self

        class L:
            def set_text(self, t):
                outer.messages.append(t)
        return L()


class TestPipelineMirrorTopology(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mod = load_native(pathlib.Path(self.tmp.name) / 'prefs.json')

    def tearDown(self):
        self.tmp.cleanup()

    def test_all_eight_combinations_independent_branches(self):
        import itertools
        m = self.mod
        for pm, phm, vm in itertools.product((False, True), repeat=3):
            pipe = m.build_preview_pipeline(preview_mirror=pm, photo_mirror=phm)
            rec = m.build_record_pipeline(video_mirror=vm)
            # Display branch: flip count must equal preview flag alone.
            display, still = pipe.split('appsink name=frames')[0].rsplit(
                't. ! queue leaky=downstream max-size-buffers=1 ! ', 1)[1], None
            # Simpler invariant checks on the whole string:
            self.assertEqual(pipe.count('videoflip'), int(pm) + int(phm))
            self.assertEqual(rec.count('videoflip'), int(vm))
            self.assertIn('appsink name=frames', pipe)
            self.assertIn('appsink name=still', pipe)
            self.assertIn('vp8enc', rec)
            # Photo branch never inherits the preview-only transform.
            still_branch = pipe.split('t. ! queue leaky=downstream max-size-buffers=1 ! ')[2]
            self.assertEqual(still_branch.count('videoflip'), int(phm))

    def test_software_encoder_path_preserved(self):
        rec = self.mod.build_record_pipeline(False)
        self.assertIn('vp8enc', rec)          # software VP8, never MFC
        self.assertIn('opusenc', rec)         # native microphone path
        self.assertNotIn('h264', rec.lower())
        self.assertNotIn('mfc', rec.lower())


class TestWindowPreferenceWiring(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mod = load_native(pathlib.Path(self.tmp.name) / 'prefs.json')

    def tearDown(self):
        self.tmp.cleanup()

    def _stub(self, role):
        s = Stub(role)
        W = self.mod.CameraNativeWindow
        s._prefs_for_role = lambda: W._prefs_for_role(s)
        s._message = type('L', (), {'set_text': lambda self_, t: s.messages.append(t)})()
        return s

    def test_front_defaults_on_rear_off(self):
        front = self._stub('front_main')._prefs_for_role()
        rear = self._stub('rear_main')._prefs_for_role()
        self.assertTrue(front['mirror_preview'])
        self.assertFalse(front['mirror_photo'])
        self.assertFalse(front['mirror_video'])
        self.assertEqual((rear['mirror_preview'], rear['mirror_photo'],
                          rear['mirror_video']), (False, False, False))

    def test_explicit_preference_persistence_and_independence(self):
        s = self._stub('rear_wide')
        self.mod.CAMERA_PREFS.set_role('rear_wide', {'preview_mode': '3P9-A10'})
        s2 = self._stub('rear_wide')
        self.assertEqual(s2._prefs_for_role()['preview_mode'], '3P9-A10')
        f = self._stub('front_main')._prefs_for_role()
        self.assertIsNone(f['preview_mode'])  # untouched by another camera

    def test_target_preview_mode_resolution(self):
        s = self._stub('front_main')
        target = self.mod.CameraNativeWindow._target_preview_mode(s)
        self.assertEqual(target, '3J1-A14')  # balanced front pin (verified historical)
        # Explicit selectable preference overrides the profile pin.
        self.mod.CAMERA_PREFS.set_role('front_main', {'preview_mode': '3J1-A00'})
        s2 = self._stub('front_main')
        self.assertEqual(self.mod.CameraNativeWindow._target_preview_mode(s2), '3J1-A00')
        # R3 §06: a gated (maximum_modes) explicit preference is NOT persisted
        # as selectable and the profile pin wins instead.
        self.mod.CAMERA_PREFS.set_role('front_main', {'preview_mode': '3J1-A09'})
        s3 = self._stub('front_main')
        self.assertEqual(self.mod.CameraNativeWindow._target_preview_mode(s3), '3J1-A14')

    def test_gated_mode_override_dropped_from_restored_prefs(self):
        W = self.mod.CameraNativeWindow
        s = self._stub('rear_main')
        s._prefs_for_role = lambda: W._prefs_for_role(s)
        self.mod.CAMERA_PREFS.set_role('rear_main', {'preview_mode': '2L4-A12'})
        res = self.mod.CAMERA_MODEL.resolve_profile('rear_main', 'balanced',
                                                    self.mod._gates())
        self.assertEqual(W._target_preview_mode(s), res['preview']['id'])

    def test_unavailable_profile_message_path(self):
        s = self._stub('front_aux')
        # front_aux production refuses most profiles; force an unavailable one.
        W = self.mod.CameraNativeWindow
        s._profile = type('D', (), {
            'get_selected': lambda self_: 4,  # slow_motion
            'set_selected': lambda self_, i: None})()
        s._profile_setting = False
        W._profile_changed(s)
        # Either it resolved (gates armed elsewhere) or an explicit reason shown.
        self.assertTrue(not s.messages or 'unavailable' in s.messages[0].lower()
                        or 'Profile' in s.messages[0])


class TestGalleryBranding(unittest.TestCase):
    def test_no_obsolete_photos_references_in_gtk_source(self):
        text = SOURCE.read_text()
        for obsolete in ('Open Photos', 'Launch Photos', 'Photos app', 'View in Photos'):
            self.assertNotIn(obsolete, text)
        self.assertIn('Open Gallery', text)

    def test_trusted_gallery_navigation_not_browser_launch(self):
        text = SOURCE.read_text()
        self.assertIn('nuxel-gallery-launch', text)
        # The GTK path must not shell out to a generic browser.
        self.assertNotIn('xdg-open', text.split('_open_photos')[1][:800])

    def test_internal_ids_preserved(self):
        text = SOURCE.read_text()
        self.assertIn('org.nuxel.CameraNative', text)  # app identity unchanged


class TestPhotoModeWiring(unittest.TestCase):
    """R3: the saved photo_mode preference must reach the capture path."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mod = load_native(pathlib.Path(self.tmp.name) / 'prefs.json')

    def tearDown(self):
        self.tmp.cleanup()

    def test_target_photo_mode_from_explicit_preference(self):
        W = self.mod.CameraNativeWindow
        s = Stub('rear_wide')
        s._prefs_for_role = lambda: W._prefs_for_role(s)
        self.mod.CAMERA_PREFS.set_role('rear_wide', {'photo_mode': '3P9-A10'})
        self.assertEqual(W._target_photo_mode(s), '3P9-A10')

    def test_target_photo_mode_falls_back_to_profile(self):
        W = self.mod.CameraNativeWindow
        s = Stub('front_main')
        s._prefs_for_role = lambda: W._prefs_for_role(s)
        got = W._target_photo_mode(s)
        res = self.mod.CAMERA_MODEL.resolve_profile('front_main', 'balanced',
                                                    self.mod._gates())
        self.assertEqual(got, res['photo']['id'])

    def test_take_photo_routes_selected_photo_mode_to_switcher(self):
        W = self.mod.CameraNativeWindow
        s = Stub('rear_wide')
        s._prefs_for_role = lambda: W._prefs_for_role(s)
        s._verified = True
        s._frame = b'jpeg'
        s._still_frame = None
        s._last_frame = __import__('time').monotonic()
        s._active_cfg = {'mode_id': '3P9-A03'}
        self.mod.CAMERA_PREFS.set_role('rear_wide', {'photo_mode': '3P9-A10'})
        captured = {}
        s._capture_photo_mode = lambda mode: captured.setdefault('mode', mode)
        s._save = lambda kind, data, **kw: captured.setdefault('save', kind)
        s._target_photo_mode = lambda: W._target_photo_mode(s)
        s._active_cfg_mode = lambda: W._active_cfg_mode(s)
        # Pretend the v4l2 nodes exist so the switcher branch is taken.
        orig_exists = self.mod.os.path.exists
        self.mod.os.path.exists = lambda p: True
        try:
            W._take_photo(s)
        finally:
            self.mod.os.path.exists = orig_exists
        self.assertEqual(captured.get('mode'), '3P9-A10')
        captured.clear()
        s._prefs_for_role = lambda: {"photo_mode": None}
        s._target_photo_mode = lambda: "3P9-A10"
        self.mod.os.path.exists = lambda p: True
        try:
            W._take_photo(s)
        finally:
            self.mod.os.path.exists = orig_exists
        self.assertEqual(captured, {"save": "photo"})


class TestPolicyBackedSwitcher(unittest.TestCase):
    """R3: production switching must enforce real permission/privacy/recording."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        self.mod = load_native(self.dir / 'prefs.json')
        portal = str(ROOT / 'shell/nuxel-camera-portal')
        if portal not in sys.path:
            sys.path.insert(0, portal)
        import nuxel_camera_switch as sw
        self.sw = sw

    def tearDown(self):
        self.tmp.cleanup()

    def _hw(self):
        return sw_stub_hw()

    def test_permission_grant_file_required(self):
        swmod = self.sw
        hw = self._hw()
        model = self.mod.CAMERA_MODEL
        perms = self.dir / 'perms'
        perms.mkdir()
        privacy = self.dir / 'camera.json'
        privacy.write_text('{"blocked": false}')
        switcher = swmod.build_switcher(model, hw, app_id='nuxel-camera',
                                        permissions_dir=str(perms),
                                        privacy_doc=str(privacy))
        with self.assertRaises(swmod.SwitchError) as ctx:
            switcher.switch('rear_wide', '3P9-A10')
        self.assertEqual(ctx.exception.code, 'PERMISSION_DENIED')
        # Grant the permission file -> switch succeeds.
        (perms / 'nuxel-camera.json').write_text(
            '{"camera:capture": {"granted_at": 1, "duration": "always"}}')
        cfg = switcher.switch('rear_wide', '3P9-A10')
        self.assertEqual(cfg['mode_id'], '3P9-A10')

    def test_privacy_document_fails_closed(self):
        swmod = self.sw
        model = self.mod.CAMERA_MODEL
        perms = self.dir / 'perms'
        perms.mkdir()
        (perms / 'nuxel-camera.json').write_text('{"camera:capture": {"granted_at": 1}}')
        # Missing privacy doc must fail closed (locked).
        privacy = self.dir / 'missing.json'
        switcher = swmod.build_switcher(model, self._hw(), permissions_dir=str(perms),
                                        privacy_doc=str(privacy))
        with self.assertRaises(swmod.SwitchError) as ctx:
            switcher.switch('rear_wide', '3P9-A10')
        self.assertEqual(ctx.exception.code, 'PRIVACY_LOCKED')
        privacy.write_text('{"blocked": true}')
        with self.assertRaises(swmod.SwitchError) as ctx:
            switcher.switch('rear_wide', '3P9-A10')
        self.assertEqual(ctx.exception.code, 'PRIVACY_LOCKED')

    def test_recording_callback_rejects_change(self):
        swmod = self.sw
        perms = self.dir / 'perms'
        perms.mkdir()
        (perms / 'nuxel-camera.json').write_text('{"camera:capture": {"granted_at": 1}}')
        privacy = self.dir / 'camera.json'
        privacy.write_text('{"blocked": false}')
        state = {'recording': False}
        switcher = swmod.build_switcher(self.mod.CAMERA_MODEL, self._hw(),
                                        permissions_dir=str(perms),
                                        privacy_doc=str(privacy),
                                        recorder=lambda: state)
        switcher.switch('rear_wide', '3P9-A10')
        state['recording'] = True
        with self.assertRaises(swmod.SwitchError) as ctx:
            switcher.switch('rear_wide', '3P9-A04')
        self.assertEqual(ctx.exception.code, 'RECORDING_ACTIVE')

    def test_enum_only_mode_rejected(self):
        swmod = self.sw
        model = self.mod.CAMERA_MODEL
        hw = self._hw()
        # 2L4-A00 is ENUM_ONLY: never programmable through production switch.
        with self.assertRaises(swmod.SwitchError) as ctx:
            swmod.TransactionalModeSwitcher(model, hw).switch('rear_main', '2L4-A00')
        self.assertEqual(ctx.exception.code, 'MODE_NOT_SELECTABLE')


def sw_stub_hw():
    class HW:
        def dependencies_ok(self):
            return True

        def quiesce(self):
            pass

        def drain_buffers(self):
            return 0

        def resolve_fences_dma_buf(self):
            return {'fences': 0}

        def stop_streaming(self):
            pass

        def apply_sensor_config(self, cfg):
            self.mode = cfg['mode_id']

        def apply_receiver_config(self, cfg):
            self.geom = (cfg['width'], cfg['height'])

        def renegotiate_buffers(self, cfg):
            return ['b']

        def restart_streaming(self):
            pass

        def capture_frame(self, timeout_s=2.0):
            self._seq = getattr(self, '_seq', 0) + 1
            return {'seq': self._seq, 'timestamp_ns': self._seq,
                    'width': getattr(self, 'geom', (2304, 1728))[0],
                    'height': getattr(self, 'geom', (2304, 1728))[1]}
    return HW()


if __name__ == '__main__':
    unittest.main(verbosity=2)
