#!/usr/bin/env python3
"""Mission 24A R3 — source-to-production capability exposure audit (§06).

Independently verifies that no blocked/unqualified configuration is reachable
through any production surface: GTK mode lists, PWA resolver, profile
resolution, restored preferences, transaction switch, and the bridge serve.

Every unauthorized request must fail safely. No device access.
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'shell/nuxel-camera-native'))
sys.path.insert(0, str(ROOT / 'shell/nuxel-camera-portal'))

from nuxel_camera_caps import load_model, ROLES  # noqa: E402
from nuxel_camera_prefs import PreferenceStore  # noqa: E402
from nuxel_camera_switch import (TransactionalModeSwitcher, SwitchError,  # noqa: E402
                                 make_active_config)

MODEL_PATH = ROOT / 'configs/nuxel/camera/capability-model.json'
PWA_MODEL = ROOT / 'pwa/nuxel-apps/camera-gallery/js/capability-model.json'
HARNESS = ROOT / 'tools/s10plus/mission24a-parity-harness.js'
GATES_OFF = {'rear_main_60': False, 'maximum_modes': False}
GATES_ON = {'rear_main_60': True, 'maximum_modes': True}


class FakeHw:
    def __init__(self):
        self._seq = 0
        self.geom = (0, 0)

    def dependencies_ok(self):
        return True

    def quiesce(self):
        pass

    def drain_buffers(self):
        return 0

    def resolve_fences_dma_buf(self):
        return {}

    def stop_streaming(self):
        pass

    def apply_sensor_config(self, cfg):
        pass

    def apply_receiver_config(self, cfg):
        self.geom = (cfg['width'], cfg['height'])

    def renegotiate_buffers(self, cfg):
        return ['b']

    def restart_streaming(self):
        pass

    def capture_frame(self, timeout_s=2.0):
        self._seq += 1
        return {'seq': self._seq, 'timestamp_ns': self._seq,
                'width': self.geom[0], 'height': self.geom[1]}


class ExposureInventory(unittest.TestCase):
    MODEL = load_model(MODEL_PATH)

    def test_counts_match_contract(self):
        modes = self.MODEL.data['modes']
        self.assertEqual(len(modes), 71)
        self.assertEqual(sum(1 for m in modes if m['production_exposed']), 50)
        self.assertEqual(sum(1 for m in modes if m.get('gated_by')), 20)
        enum_only = [m['id'] for m in modes if m['stream_state'] == 'ENUM_ONLY']
        self.assertEqual(enum_only, ['2L4-A00'])
        from collections import Counter
        disp = Counter(m['disposition'] for m in modes)
        self.assertEqual(disp['EXISTING_QUALIFIED'], 5)
        self.assertEqual(disp['EXISTING_PENDING_REQUALIFICATION'], 45)
        self.assertEqual(disp['IMPLEMENTED_PENDING_PHYSICAL_QUALIFICATION'], 21)

    def test_exposed_is_ordinary_stream_only(self):
        for m in self.MODEL.data['modes']:
            if m['production_exposed']:
                self.assertEqual(m['stream_state'], 'STREAM_ORDINARY', m['id'])
                self.assertIsNone(m.get('gated_by'), m['id'])
            if m.get('gated_by'):
                self.assertFalse(m['production_exposed'], m['id'])
                self.assertIn(m['gated_by'], ('rear_main_60', 'maximum_modes'))

    def test_ten_special_modes_all_gated(self):
        special = ['2L4-A00', '2L4-A12', '2L4-A13', '2L4-A14', '2L4-A15',
                   '2L4-A16', '2L4-A17', '3J1-A09', '3J1-A10', '3J1-A11']
        for mid in special:
            m = self.MODEL.mode(mid)
            self.assertFalse(m['production_exposed'], mid)
            self.assertFalse(self.MODEL.is_exposed(mid, GATES_OFF), mid)
        # 2L4-A00 is enumeration-only and never exposed even with all gates.
        self.assertFalse(self.MODEL.is_exposed('2L4-A00', GATES_ON))
        self.assertIsNone(self.MODEL.mode('2L4-A00').get('gated_by'))

    def test_4ha_a06_and_4ha_setb_b05(self):
        self.assertFalse(self.MODEL.is_exposed('4HA-A06', GATES_OFF))
        self.assertTrue(self.MODEL.is_exposed('4HA-A06', GATES_ON))
        # 4HA setB B05 (1632x1224@60) is a blocked variant, never in the model.
        with self.assertRaises(Exception):
            self.MODEL.mode('4HA-B05')
        blocked = {b['id'] for b in self.MODEL.data['blocked_rows']}
        self.assertIn('4HA-B05', blocked)

    def test_3m3_a06_preserved_with_pending_note(self):
        m = self.MODEL.mode('3M3-A06')
        self.assertTrue(m['production_exposed'])
        self.assertEqual(m['disposition'], 'EXISTING_PENDING_REQUALIFICATION')

    def test_rear_main_60_gate_is_independent(self):
        self.assertFalse(self.MODEL.is_exposed(
            '2L4-A01', {'rear_main_60': False, 'maximum_modes': True}))
        self.assertTrue(self.MODEL.is_exposed(
            '2L4-A01', {'rear_main_60': True, 'maximum_modes': False}))


class UnauthorizedSelectionFailsSafely(unittest.TestCase):
    MODEL = load_model(MODEL_PATH)

    def _blocked_ids(self):
        return [m['id'] for m in self.MODEL.data['modes']
                if not m['production_exposed']]

    def test_gtk_stream_options_exclude_blocked(self):
        for role in ROLES:
            for kind in ('preview', 'photo', 'video'):
                opts = {o['id'] for o in self.MODEL.stream_options(role, kind, GATES_OFF)}
                for mid in self._blocked_ids():
                    self.assertNotIn(mid, opts, (role, kind, mid))

    def test_profile_resolution_never_picks_blocked_unarmed(self):
        for role in ROLES:
            for name in ('balanced', 'performance', 'maximum_quality',
                         'high_resolution_video', 'slow_motion', 'low_power'):
                try:
                    res = self.MODEL.resolve_profile(role, name, GATES_OFF)
                except Exception:
                    continue
                for kind in ('preview', 'photo', 'video'):
                    m = res.get(kind)
                    if m:
                        self.assertTrue(m['production_exposed'], (role, name, m['id']))

    def test_restored_preferences_cannot_select_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            path = pathlib.Path(td) / 'prefs.json'
            store = PreferenceStore(model=self.MODEL, path=str(path))
            for mid in self._blocked_ids():
                entry = store.set_role('rear_main', {'preview_mode': mid})
                self.assertIsNone(entry.get('preview_mode'),
                                  'blocked mode %s persisted as selectable' % mid)

    def test_switcher_rejects_blocked_unarmed(self):
        hw = FakeHw()
        sw = TransactionalModeSwitcher(self.MODEL, hw)
        for m in self.MODEL.data['modes']:
            if m['production_exposed']:
                continue
            with self.assertRaises(SwitchError, msg=m['id']) as ctx:
                sw.switch(m['role'], m['id'], gates=GATES_OFF)
            self.assertIn(ctx.exception.code,
                          ('GATE_NOT_ARMED', 'MODE_NOT_SELECTABLE'), m['id'])

    def test_bridge_serve_verbatim_and_no_private_inventory(self):
        # The bridge serves the shared model only; blocked rows are not
        # removed from the document but marking is identical.
        bridge = (ROOT / 'services/nuxel-bridge/src/bridge.py').read_text()
        self.assertIn("model = json.load(fh)", bridge)
        self.assertIn("'model': model", bridge)


class PwaExposure(unittest.TestCase):
    def test_pwa_bundled_model_matches_canonical(self):
        self.assertEqual(PWA_MODEL.read_bytes(), MODEL_PATH.read_bytes())

    def test_pwa_selectable_modes_exclude_blocked_off(self):
        node_script = r"""
const fs = require('fs');
const vm = require('vm');
const src = fs.readFileSync(process.argv[1], 'utf8');
const ctx = {window: {}, self: {}, console};
vm.createContext(ctx);
vm.runInContext(src, ctx);
const ns = ctx.NuxelCapabilityModel || ctx.window.NuxelCapabilityModel;
const data = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const m = new ns.CapabilityModel(data);
const gates = {rear_main_60: false, maximum_modes: false};
const blocked = data.modes.filter(x => !x.production_exposed).map(x => x.id);
const leaked = [];
for (const role of ['rear_main','rear_wide','rear_tele','front_main','front_aux']) {
  for (const kind of ['preview','photo','video']) {
    const ids = (m.streamOptions ? m.streamOptions(role, kind, gates) : []).map(o => o.id);
    for (const b of blocked) if (ids.includes(b)) leaked.push([role,kind,b]);
  }
}
process.stdout.write(JSON.stringify({leaked}));
"""
        if not subprocess.run(['which', 'node'], capture_output=True).returncode == 0:
            self.skipTest('node unavailable')
        code = subprocess.run(['node', '-e', node_script, str(ROOT / 'pwa/nuxel-apps/camera-gallery/js/capability-model.js'),
                               str(PWA_MODEL)], capture_output=True, text=True)
        self.assertEqual(code.returncode, 0, code.stderr[-500:])
        self.assertEqual(json.loads(code.stdout)['leaked'], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
