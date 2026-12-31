#!/usr/bin/env python3
"""Mission 24A — shared capability model regression gate.

Covers: schema v2 invariants, §39 allowlist enforcement (no undocumented
modes), production-exposure consistency, the owner-pinned rear-ultrawide
everyday configuration, deterministic seven-profile resolution with fallback
chains and the slow-motion FPS floor, per-camera independence, mirror
defaults/support, PWA bundle byte-identity, source-authorization hash binding
and GTK/PWA resolver parity via the node harness. No device access.
"""
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'shell/nuxel-camera-native'))
from nuxel_camera_caps import (CapabilityModel, CapabilityError,  # noqa: E402
                               ProfileUnavailable, ROLES, PROFILE_NAMES)

MODEL_PATH = ROOT / 'configs/nuxel/camera/capability-model.json'
PWA_COPY = ROOT / 'pwa/nuxel-apps/camera-gallery/js/capability-model.json'
FORENSIC = ROOT / 'camageddon-modes.md'
HARNESS = ROOT / 'tools/s10plus/mission24a-parity-harness.js'

GATES_OFF = {'rear_main_60': False, 'maximum_modes': False}
GATES_ON = {'rear_main_60': True, 'maximum_modes': True}


def s39_ids():
    text = FORENSIC.read_text()
    sec = re.search(r'## 39\..*?(?=\n## \d)', text, re.S).group(0)
    ids = set()
    for line in sec.splitlines():
        if not line.startswith('|'):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) == 8 and re.match(r'^\d[A-Z0-9]+-[AB]\d+$', cells[0]):
            ids.add(cells[0])
    return ids


class Mission24ACapability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = CapabilityModel.load(MODEL_PATH)

    def test_schema_and_identity(self):
        self.assertEqual(self.model.data['schema'], 2)
        self.assertEqual(len(self.model.data['modes']), 71)
        self.assertEqual(set(self.model.roles().values()), set(ROLES))
        sha = hashlib.sha256(FORENSIC.read_bytes()).hexdigest()
        self.assertEqual(self.model.source_authorization['sha256'], sha)
        self.assertIn('§39', self.model.source_authorization['controlling_section'])

    def test_allowlist_enforcement_no_undocumented_modes(self):
        documented = s39_ids()
        self.assertGreaterEqual(len(documented), 123)
        for m in self.model.data['modes']:
            self.assertIn(m['id'], documented, f'{m["id"]} not in §39 matrix')
        for b in self.model.data['blocked_rows']:
            self.assertIn(b['id'], documented)

    def test_production_exposure_consistency(self):
        # Every exposed mode is an ordinary stream; every gated row names its gate.
        for m in self.model.data['modes']:
            if m['production_exposed']:
                self.assertEqual(m['stream_state'], 'STREAM_ORDINARY', m['id'])
                self.assertIsNone(m['gated_by'], m['id'])
            elif m['enumeration_only'] is False and m['stream_state'].startswith(('ENUM_ARMED', 'STREAM_GATED')):
                self.assertIn(m['gated_by'], ('rear_main_60', 'maximum_modes'), m['id'])
        # Unarmed production set excludes every gated row.
        exposed_off = [m['id'] for m in self.model.data['modes'] if self.model.is_exposed(m['id'], GATES_OFF)]
        exposed_on = [m['id'] for m in self.model.data['modes'] if self.model.is_exposed(m['id'], GATES_ON)]
        self.assertEqual(len(exposed_off), sum(1 for m in self.model.data['modes'] if m['production_exposed']))
        self.assertGreater(len(exposed_on), len(exposed_off))

    def test_owner_ultrawide_everyday_configuration(self):
        # §08: 2304x1728 @ 60 FPS rear-ultrawide is the preserved everyday mode.
        r = self.model.resolve_profile('rear_wide', 'balanced')
        self.assertEqual(r['preview']['id'], '3P9-A10')
        self.assertEqual((r['preview']['width'], r['preview']['height']), (2304, 1728))
        self.assertAlmostEqual(r['preview']['native_sensor_fps'], 60.0, places=0)
        self.assertEqual(r['preview']['classification'], 'PHYSICALLY_VERIFIED_HISTORICAL')

    def test_profile_resolution_determinism_and_independence(self):
        for gates in (GATES_OFF, GATES_ON):
            for role in ROLES:
                a = self.model.resolve_profile(role, 'balanced', gates)
                b = self.model.resolve_profile(role, 'balanced', gates)
                self.assertEqual([a[k]['id'] if a[k] else None for k in ('preview', 'photo', 'video')],
                                 [b[k]['id'] if b[k] else None for k in ('preview', 'photo', 'video')])
        # Per-camera independence: rear_wide balanced preview is the pinned 3P9-A10;
        # resolving front_main never touches it.
        self.model.resolve_profile('front_main', 'performance', GATES_OFF)
        r = self.model.resolve_profile('rear_wide', 'balanced')
        self.assertEqual(r['preview']['id'], '3P9-A10')

    def test_slow_motion_fps_floor(self):
        # Production: rear_wide A13@112 is genuine slow motion; front_aux has no
        # >=120 fps ordinary row and must refuse, not masquerade.
        r = self.model.resolve_profile('rear_wide', 'slow_motion', GATES_OFF)
        self.assertGreaterEqual(r['preview']['native_sensor_fps'], 60.0)
        self.assertEqual(r['preview']['id'], '3P9-A13')  # genuine 112 fps high-speed row
        with self.assertRaises(ProfileUnavailable):
            self.model.resolve_profile('front_aux', 'slow_motion', GATES_OFF)
        armed = self.model.resolve_profile('front_aux', 'slow_motion', GATES_ON)
        self.assertGreaterEqual(armed['preview']['native_sensor_fps'], 120.0)

    def test_gated_rows_arm_only_with_maximum_modes(self):
        for mid in ('2L4-A12', '3M3-A08', '3J1-A09', '3J1-A10', '3J1-A11'):
            self.assertFalse(self.model.is_exposed(mid, GATES_OFF), mid)
            self.assertTrue(self.model.is_exposed(mid, GATES_ON), mid)
        # rear_main_60 gates the genuine 4032x2268@60 row independently.
        self.assertFalse(self.model.is_exposed('2L4-A01', {'rear_main_60': False, 'maximum_modes': True}))
        self.assertTrue(self.model.is_exposed('2L4-A01', GATES_ON))

    def test_mirroring_contract(self):
        sup = self.model.mirror_support()
        self.assertEqual(sup, {'preview': True, 'photo': True, 'video': True})
        for role in ('rear_main', 'rear_wide', 'rear_tele'):
            self.assertEqual(self.model.mirror_defaults(role),
                             {'preview': False, 'photo': False, 'video': False}, role)
        for role in ('front_main', 'front_aux'):
            self.assertEqual(self.model.mirror_defaults(role),
                             {'preview': True, 'photo': False, 'video': False}, role)

    def test_pwa_bundle_byte_identical(self):
        a = MODEL_PATH.read_bytes()
        b = PWA_COPY.read_bytes()
        self.assertEqual(a, b, 'PWA bundle copy drifted from the shared model')

    def test_gtk_pwa_resolver_parity(self):
        if not HARNESS.exists():
            self.skipTest('parity harness absent')
        node = subprocess.run(['node', str(HARNESS), str(MODEL_PATH)],
                              capture_output=True, text=True)
        self.assertEqual(node.returncode, 0, node.stderr)
        js = json.loads(node.stdout)
        self.assertEqual(js['modes'], len(self.model.data['modes']))
        for gates in (GATES_OFF, GATES_ON):
            key = json.dumps(gates, separators=(',', ':'))
            for role in ROLES:
                for name in PROFILE_NAMES:
                    try:
                        r = self.model.resolve_profile(role, name, gates)
                        py = {'preview': r['preview']['id'] if r['preview'] else None,
                              'photo': r['photo']['id'] if r['photo'] else None,
                              'video': r['video']['id'] if r['video'] else None,
                              'fallbacks_used': r['fallbacks_used'], 'gated': r['gated']}
                    except ProfileUnavailable as exc:
                        py = {'error': str(exc)}
                    self.assertEqual(js['profiles'][key][role][name], py,
                                     f'parity mismatch {role}/{name}/{key}')
                for kind in ('preview', 'photo', 'video'):
                    py_opts = [o['id'] for o in self.model.stream_options(role, kind, gates)]
                    self.assertEqual(js['options'][f'{key}|{role}|{kind}'], py_opts,
                                     f'options parity {role}/{kind}')
        for role in ROLES:
            self.assertEqual(js['mirror_defaults'][role], self.model.mirror_defaults(role))

    def test_model_regeneration_stable(self):
        # The generator is deterministic against the pinned inputs.
        run = subprocess.run(['python3', str(ROOT / 'scripts/mission24a-build-capability-model.py')],
                             capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(run.returncode, 0, run.stderr)
        again = json.loads(MODEL_PATH.read_text())
        self.assertEqual(again['modes'], self.model.data['modes'])


if __name__ == '__main__':
    unittest.main()
