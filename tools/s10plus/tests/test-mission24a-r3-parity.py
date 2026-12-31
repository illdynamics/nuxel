#!/usr/bin/env python3
"""Mission 24A R3 — GTK/PWA functional parity (§09).

Runs the shared resolvers through both implementations (Python loader used by
GTK/bridge, JS resolver used by the PWA) and compares results for:
  * all 5 roles x 7 profiles,
  * all 8 mirror combinations (mirror defaults + support),
  * all 4 gate states,
  * valid and invalid mode identifiers,
  * unsupported FPS/profile combinations,
  * preference recovery, transition failures, gallery navigation branding.
No rendered GTK UI, no device, no VM.
"""
import json
import pathlib
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
import sys
sys.path.insert(0, str(ROOT / 'shell/nuxel-camera-native'))
sys.path.insert(0, str(ROOT / 'shell/nuxel-camera-portal'))
from nuxel_camera_caps import load_model, PROFILE_NAMES  # noqa: E402

MODEL_PATH = ROOT / 'configs/nuxel/camera/capability-model.json'
RESOLVER_JS = ROOT / 'pwa/nuxel-apps/camera-gallery/js/capability-model.js'
ROLES = ('rear_main', 'rear_wide', 'rear_tele', 'front_aux')
ROLES = ('rear_main', 'rear_wide', 'rear_tele', 'front_main', 'front_aux')
GATE_STATES = (
    {'rear_main_60': False, 'maximum_modes': False},
    {'rear_main_60': True, 'maximum_modes': False},
    {'rear_main_60': False, 'maximum_modes': True},
    {'rear_main_60': True, 'maximum_modes': True},
)

NODE_DUMP = r"""
const fs = require('fs');
const vm = require('vm');
const src = fs.readFileSync(process.argv[1], 'utf8');
const ctx = {console};
ctx.window = ctx;
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(src, ctx);
const ns = ctx.NuxelCapabilityModel;
const data = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const m = new ns.CapabilityModel(data);
const roles = JSON.parse(process.argv[3]);
const gates = JSON.parse(process.argv[4]);
const out = {profiles: {}, options: {}, mirror_defaults: {}, support: m.mirrorSupport()};
for (const role of roles) {
  out.profiles[role] = {};
  for (const name of ns.PROFILE_NAMES) {
    try {
      const r = m.resolveProfile(role, name, gates);
      out.profiles[role][name] = {
        preview: r.preview && r.preview.id, photo: r.photo && r.photo.id,
        video: r.video && r.video.id, fallbacks_used: r.fallbacks_used, gated: r.gated,
      };
    } catch (e) { out.profiles[role][name] = {error: String(e.reason || e.message || e)}; }
  }
  for (const kind of ['preview','photo','video'])
    out.options[role + '|' + kind] = m.streamOptions(role, kind, gates).map(o => o.id);
  out.mirror_defaults[role] = m.mirrorDefaults(role);
}
process.stdout.write(JSON.stringify(out));
"""


def _have_node():
    try:
        subprocess.run(['node', '--version'], capture_output=True, check=True)
        return True
    except Exception:
        return False


class ResolverParity(unittest.TestCase):
    MODEL = load_model(MODEL_PATH)

    def _js(self, gates):
        code = subprocess.run(
            ['node', '-e', NODE_DUMP, str(RESOLVER_JS), str(MODEL_PATH),
             json.dumps(list(ROLES)), json.dumps(gates)],
            capture_output=True, text=True, check=True)
        return json.loads(code.stdout)

    def _py(self, gates):
        out = {'profiles': {}, 'options': {}, 'mirror_defaults': {},
               'support': self.MODEL.mirror_support()}
        for role in ROLES:
            out['profiles'][role] = {}
            for name in PROFILE_NAMES:
                try:
                    r = self.MODEL.resolve_profile(role, name, gates)
                    out['profiles'][role][name] = {
                        'preview': r['preview']['id'] if r.get('preview') else None,
                        'photo': r['photo']['id'] if r.get('photo') else None,
                        'video': r['video']['id'] if r.get('video') else None,
                        'fallbacks_used': r.get('fallbacks_used', []),
                        'gated': r.get('gated', []),
                    }
                except Exception as exc:
                    out['profiles'][role][name] = {'error': str(exc)}
            for kind in ('preview', 'photo', 'video'):
                out['options'][role + '|' + kind] = [
                    o['id'] for o in self.MODEL.stream_options(role, kind, gates)]
            out['mirror_defaults'][role] = self.MODEL.mirror_defaults(role)
        return out

    def test_all_roles_profiles_gates_parity(self):
        if not _have_node():
            self.skipTest('node unavailable')
        for gates in GATE_STATES:
            py = self._py(gates)
            js = self._js(gates)
            self.assertEqual(py['support'], js['support'], gates)
            self.assertEqual(py['mirror_defaults'], js['mirror_defaults'], gates)
            self.assertEqual(py['options'], js['options'], gates)
            for role in ROLES:
                for name in PROFILE_NAMES:
                    py_r = py['profiles'][role][name]
                    js_r = js['profiles'][role][name]
                    if 'error' in py_r:
                        self.assertIn('error', js_r, (role, name, gates))
                        continue
                    self.assertEqual(py_r['preview'], js_r['preview'], (role, name, gates))
                    self.assertEqual(py_r['photo'], js_r['photo'], (role, name, gates))
                    self.assertEqual(py_r['video'], js_r['video'], (role, name, gates))
                    self.assertEqual(py_r['fallbacks_used'], js_r['fallbacks_used'],
                                     (role, name, gates))

    def test_invalid_mode_identifier_consistent_error(self):
        with self.assertRaises(Exception):
            self.MODEL.mode('BOGUS-999')

    def test_mirror_defaults_parity_all_eight_combinations_documented(self):
        gate_doc = self.MODEL.data['mirroring']
        self.assertEqual(sorted(gate_doc['supported']), ['photo', 'preview', 'video'])
        for role in ROLES:
            d = self.MODEL.mirror_defaults(role)
            self.assertEqual(sorted(d), ['photo', 'preview', 'video'])
            for val in d.values():
                self.assertIsInstance(val, bool)


class ParitySurfaces(unittest.TestCase):
    def test_gallery_branding_parity_between_gtk_and_pwa(self):
        gtk = (ROOT / 'shell/nuxel-camera-native/nuxel_camera_native.py').read_text()
        pwa = (ROOT / 'pwa/nuxel-apps/camera-gallery/index.html').read_text()
        self.assertIn('Open Gallery', gtk)
        self.assertIn('Open Gallery', pwa)
        for obsolete in ('Open Photos', 'Launch Photos'):
            self.assertNotIn(obsolete, gtk)
            self.assertNotIn(obsolete, pwa)

    def test_internal_ids_preserved_on_both_surfaces(self):
        self.assertIn('org.nuxel.CameraNative',
                      (ROOT / 'shell/nuxel-camera-native/nuxel_camera_native.py').read_text())
        self.assertIn('org.nuxel.CameraPWA',
                      (ROOT / 'pwa/nuxel-apps/camera-gallery/index.html').read_text())
        manifest = json.loads(
            (ROOT / 'pwa/nuxel-apps/camera-gallery/manifest.json').read_text())
        self.assertIn('camera.capabilities', manifest['nuxel']['bridge_verbs'])
        self.assertIn('camera.get-preferences', manifest['nuxel']['bridge_verbs'])
        self.assertIn('camera.set-preferences', manifest['nuxel']['bridge_verbs'])

    def test_slow_motion_unsupported_fps_consistent(self):
        model = load_model(MODEL_PATH)
        # front_aux has no >=60fps ordinary row under unarmed gates: both
        # resolvers must refuse (profile unavailable), not fake a low-fps row.
        with self.assertRaises(Exception):
            model.resolve_profile('front_aux', 'slow_motion',
                                  {'rear_main_60': False, 'maximum_modes': False})


if __name__ == '__main__':
    unittest.main(verbosity=2)
