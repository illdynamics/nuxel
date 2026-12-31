#!/usr/bin/env python3
"""Mission 24A — PWA Camera Freedom regression gate (§16, §17, §13).

Host-side offline coverage: index.html wiring (shared resolver loaded before
camera.js, config controls, Gallery branding), camera.js preference/mirror
wiring through the bridge verbs, service-worker asset parity, bundled model
byte-identity with the authoritative document, node-driven functional checks
of the JS resolver against concrete expected values, and the bridge verb
contract. No device access; rendered verification remains pending M24B.
"""
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
APP = ROOT / 'pwa/nuxel-apps/camera-gallery'
INDEX = APP / 'index.html'
CAMERA_JS = APP / 'js/camera.js'
RESOLVER_JS = APP / 'js/capability-model.js'
BUNDLED_MODEL = APP / 'js/capability-model.json'
AUTHORITATIVE_MODEL = ROOT / 'configs/nuxel/camera/capability-model.json'
HARNESS = ROOT / 'tools/s10plus/mission24a-parity-harness.js'
BRIDGE_PY = ROOT / 'services/nuxel-bridge/src/bridge.py'
API_PY = ROOT / 'services/nuxel-bridge/src/api.py'


def read(path):
    return path.read_text(encoding='utf-8')


class PwaWiring(unittest.TestCase):
    def test_index_loads_shared_resolver_before_camera_js(self):
        html = read(INDEX)
        i_model = html.find('js/capability-model.js')
        i_camera = html.find('js/camera.js')
        self.assertGreater(i_model, -1, 'capability-model.js script tag missing')
        self.assertGreater(i_camera, -1, 'camera.js script tag missing')
        self.assertLess(i_model, i_camera,
                        'shared resolver must load before camera.js')

    def test_index_config_controls_present(self):
        html = read(INDEX)
        for el in ('profile-select', 'preview-mode', 'photo-mode', 'video-mode',
                   'mirror-preview', 'mirror-photo', 'mirror-video',
                   'reset-defaults', 'camera-config'):
            self.assertIn('id="%s"' % el, html, 'missing config control #%s' % el)

    def test_gallery_branding_in_pwa_bundle(self):
        html = read(INDEX)
        js = read(CAMERA_JS)
        self.assertIn('aria-label="Open Gallery"', html)
        for obsolete in ('Open Photos', 'Launch Photos', 'View in Photos'):
            self.assertNotIn(obsolete, html, 'obsolete branding %r in index.html' % obsolete)
            self.assertNotIn(obsolete, js, 'obsolete branding %r in camera.js' % obsolete)
        # Trusted Gallery navigation keeps the package identity (compat risk).
        self.assertIn("b.openApp('org.nuxel.Photos')", js)
        self.assertIn("registry.launchApp('org.nuxel.Photos')", js)
        self.assertNotIn("window.location.href = '/pwa/nuxel-apps/photos/", js)
        registry = json.loads(read(ROOT / 'pwa/nuxel-common/app-registry.json'))
        urls = [app['url'] for app in registry['apps'] if app['id'] == 'org.nuxel.Photos']
        self.assertEqual(urls, ['/pwa/nuxel-apps/photos/index.html'])

    def test_camera_js_uses_shared_contract_not_private_inventory(self):
        js = read(CAMERA_JS)
        self.assertIn("'camera', 'capabilities'", js)
        self.assertIn("'camera', 'get-preferences'", js)
        self.assertIn("'camera', 'set-preferences'", js)
        self.assertIn('window.NuxelCapabilityModel', js)
        # PWA has no gate arming: gated rows stay hidden, profiles fall back.
        self.assertIn('var GATES = { rear_main_60: false, maximum_modes: false };', js)

    def test_preview_mirror_is_preference_driven_not_unconditional(self):
        js = read(CAMERA_JS)
        self.assertNotIn("video.classList.remove('mirrored');", js,
                         'unconditional Mission 12 mirror removal must be gone')
        self.assertIn('function applyPreviewMirror()', js)
        self.assertIn('function previewMirrorFlip()', js)
        # Canonical front mounting correction vs user mirroring separation.
        self.assertIn("state.role.indexOf('front') === 0", js)
        # Both transports (getUserMedia video + MJPEG img) get the mirror class.
        self.assertIn("'video-preview', 'preview-stream'", js)

    @unittest.skipUnless(shutil.which('node'), 'node unavailable on host')
    def test_photo_and_preview_use_independent_transforms(self):
        # Exercise only geometry, without starting a stream or requesting access.
        script = """
        const fs = require('fs'), assert = require('assert/strict');
        const js = fs.readFileSync(process.argv[1], 'utf8');
        const state = {};
        const prefs = js.slice(js.indexOf('function currentEntry('), js.indexOf('function modeOptionLabel('));
        const flip = js.slice(js.indexOf('function previewMirrorFlip('), js.indexOf('function applyPreviewMirror('));
        const photo = js.slice(js.indexOf('async function capturePhoto('));
        const transform = photo.slice(photo.indexOf("var ctx = canvas.getContext("), photo.indexOf('ctx.drawImage('));
        const read = new Function('state', 'canvas', prefs + flip + transform + 'return previewMirrorFlip();');
        for (const role of ['front_main', 'front_aux', 'rear_main', 'rear_wide', 'rear_tele']) {
            for (const preview of [true, false]) for (const photo of [true, false]) {
                state.role = role;
                state.prefs = {[role]: {mirror_preview: preview, mirror_photo: photo}};
                const calls = [];
                const canvas = {width: 1080, getContext: () => ({setTransform: (...m) => calls.push(m)})};
                assert.equal(read(state, canvas), preview);
                assert.deepEqual(calls, photo ? [[-1, 0, 0, 1, 1080, 0]] : []);
            }
        }
        """
        subprocess.run(['node', '-e', script, str(CAMERA_JS)], check=True)

    @unittest.skipUnless(shutil.which('node'), 'node unavailable on host')
    def test_mode_change_keeps_live_mjpeg_and_avoids_duplicate_restarts(self):
        script = """
        const assert = require('assert/strict');
        const js = require('fs').readFileSync(process.argv[1], 'utf8');
        const body = js.slice(js.indexOf("var sm = $('switch-mode')"),
                              js.indexOf("var gb = $('gallery-btn')"));
        let click, calls = [];
        const state = {mode: 'photo', mjpeg: {alive: true}};
        const bind = new Function('$', 'state', 'stopRecording', 'updateModeUI',
                                  'stopStream', 'startCamera', body);
        bind(() => ({addEventListener: (_, fn) => click = fn}), state,
             () => calls.push('finish'), () => {}, () => calls.push('stop'),
             () => calls.push('start'));
        click();
        assert.equal(state.mode, 'video');
        assert.deepEqual(calls, []);
        state.recording = true;
        click();
        assert.deepEqual(calls, ['finish']);
        state.recording = false;
        state.mjpeg = null;
        click();
        assert.deepEqual(calls, ['finish', 'stop', 'start']);
        """
        subprocess.run(['node', '-e', script, str(CAMERA_JS)], check=True)

    def test_select_role_reloads_per_camera_preferences(self):
        js = read(CAMERA_JS)
        # The selectRole finally block must reload this role's config (§13/§16).
        fin = js.find('setCaptureDisabled(!state.captureVerified);')
        self.assertGreater(fin, -1)
        tail = js[fin:fin + 400]
        self.assertIn('await loadConfig();', tail,
                      'selectRole must reload per-role preferences after switching')

    def test_init_loads_config_before_preview(self):
        js = read(CAMERA_JS)
        i_cfg = js.find('await loadConfig(); // Mission 24A')
        i_start = js.rfind('await startCamera();')
        self.assertGreater(i_cfg, -1, 'init() must load the shared config')
        self.assertGreater(i_start, i_cfg, 'config must load before preview starts')

    def test_reset_defaults_uses_model_mirror_defaults(self):
        js = read(CAMERA_JS)
        self.assertIn('state.model.mirrorDefaults(state.role)', js)
        self.assertIn("profile: 'balanced'", js)


class BundledModelParity(unittest.TestCase):
    def test_bundled_copy_byte_identical_to_authoritative_model(self):
        self.assertEqual(BUNDLED_MODEL.read_bytes(), AUTHORITATIVE_MODEL.read_bytes(),
                         'PWA bundle copy drifted from configs/nuxel/camera model')

    @unittest.skipUnless(shutil.which('node'), 'node unavailable on host')
    def test_js_resolver_functional_expectations(self):
        script = (
            "const fs=require('fs');"
            "eval(fs.readFileSync(%r,'utf8'));"
            "const data=JSON.parse(fs.readFileSync(%r,'utf8'));"
            "const m=new NuxelCapabilityModel.CapabilityModel(data);"
            "const G={rear_main_60:false,maximum_modes:false};"
            "const out={};"
            "out.front_balanced=m.resolveProfile('front_main','balanced',G).preview.id;"
            "out.rear_wide_options=m.streamOptions('rear_wide','preview',G).map(o=>o.id);"
            "out.pinned=m.mode('3P9-A10');"
            "out.mirror_front=m.mirrorDefaults('front_main');"
            "out.mirror_rear=m.mirrorDefaults('rear_main');"
            "process.stdout.write(JSON.stringify(out));"
            % (str(RESOLVER_JS), str(BUNDLED_MODEL))
        )
        run = subprocess.run(['node', '-e', script], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        out = json.loads(run.stdout)
        self.assertEqual(out['front_balanced'], '3J1-A14')
        self.assertIn('3P9-A10', out['rear_wide_options'])
        pinned = out['pinned']
        self.assertEqual((pinned['width'], pinned['height']), (2304, 1728))
        # Owner-pinned everyday config: native readout is 60.04 fps (exact
        # source-backed pixel-rate math); processed output runs at 60.
        self.assertAlmostEqual(pinned['native_sensor_fps'], 60.04, places=2)
        self.assertTrue(out['mirror_front']['preview'])
        self.assertFalse(out['mirror_front']['photo'])
        self.assertFalse(out['mirror_rear']['preview'])

    @unittest.skipUnless(shutil.which('node'), 'node unavailable on host')
    def test_harness_runs_against_bundled_copy(self):
        run = subprocess.run(['node', str(HARNESS), str(BUNDLED_MODEL)],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        js = json.loads(run.stdout)
        self.assertEqual(js['modes'], len(json.loads(
            AUTHORITATIVE_MODEL.read_text())['modes']))


class ServiceWorkerParity(unittest.TestCase):
    def test_sw_caches_shared_resolver_assets(self):
        sw = read(APP / 'sw.js')
        self.assertIn('./js/capability-model.js', sw)
        self.assertIn('./js/capability-model.json', sw)
        self.assertIn('nuxel-camera-v7-m23a-wide-gate', sw,
                      'cache version must be bumped so old JS cannot persist')


class BridgeContract(unittest.TestCase):
    def test_bridge_verbs_and_app_ids(self):
        bridge = read(BRIDGE_PY)
        api = read(API_PY)
        self.assertIn('def CameraGetPreferences(self, app_id):', bridge)
        self.assertIn('def CameraSetPreferences(self, app_id, role, patch_json):', bridge)
        self.assertIn("CAMERA_APP_IDS = ('nuxel-camera', 'org.nuxel.CameraPWA')", bridge)
        self.assertIn('("camera", "get-preferences"): "CameraGetPreferences"', api)
        self.assertIn('("camera", "set-preferences"): "CameraSetPreferences"', api)
        # The bridge serves the shared model verbatim — no JS-side inventory.
        self.assertIn('def CameraCapabilities(self, app_id):', bridge)

    def test_prefs_store_schema_and_migration_reachable_from_bridge(self):
        bridge = read(BRIDGE_PY)
        self.assertIn('from nuxel_camera_prefs import PreferenceStore', bridge)
        self.assertIn('NUXEL_CAMERA_REPO', bridge)


class TestPhotoVideoMirrorWiring(unittest.TestCase):
    """R3: photo/video mirror preferences must reach the actual saved media."""

    def test_capture_photo_applies_saved_photo_mirror_pixels(self):
        js = read(CAMERA_JS)
        self.assertIn("if (mirrorFlip('mirror_photo')) ctx.setTransform(-1, 0, 0, 1, canvas.width, 0);", js)
        self.assertIn("typeof entry[preference] === 'boolean'", js)
        # The photo mirror must use the photo preference, not preview mirror.
        cap = js[js.index('async function capturePhoto'):]
        cap = cap[:cap.index('function flashShutter')]
        self.assertIn('mirror_photo', cap)
        self.assertNotIn('mirror_preview', cap)

    def test_video_mirror_preference_reaches_bridge_recorder(self):
        api = read(API_PY)
        helper = read(ROOT / 'services/nuxel-bridge/src/camera_preview_stream.py')
        self.assertIn('wanted = row.get("mirror_video")', api)
        self.assertIn('if not isinstance(wanted, bool):', api)
        self.assertIn('flip_record = self._camera_record_flip(app_id, spec["role"])', api)
        self.assertIn('(["--flip-record"] if flip_record else [])', api)
        self.assertIn('ap.add_argument("--flip-record", action="store_true"', helper)
        self.assertIn('videoflip method=horizontal-flip', helper)
        # The video mirror is on the encoded branch only, not the preview branch.
        enc_idx = helper.index('vp8enc')
        flip_idx = helper.index('videoflip method=horizontal-flip')
        self.assertLess(flip_idx, enc_idx)


class TestPwaPhotoModePreference(unittest.TestCase):
    def test_photo_mode_select_has_selected_value_helper(self):
        js = read(CAMERA_JS)
        self.assertIn("['photo-mode', 'photo_mode']", js)
        self.assertIn("fillModeSelect($('photo-mode'), role, 'photo', entry && entry.photo_mode);", js)


if __name__ == '__main__':
    unittest.main(verbosity=2)
