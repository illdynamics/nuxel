#!/usr/bin/env python3
"""Mission 24A — transactional switching (§10), still capture (§12) and the
shared preference contract (§14) regression gate.

All hardware responses below are synthetic doubles: mocked frame progression,
geometry and buffer lifecycle prove orchestration logic only. Physical
qualification of every boundary remains pending M24B. No device access.
"""
import itertools
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'shell/nuxel-camera-native'))
sys.path.insert(0, str(ROOT / 'shell/nuxel-camera-portal'))
from nuxel_camera_caps import load_model, ROLES  # noqa: E402
from nuxel_camera_prefs import (PreferenceStore, PreferenceError, migrate,  # noqa: E402
                                SCHEMA_VERSION)
from nuxel_camera_switch import (BOUNDARIES, HARDWARE_BOUNDARIES,  # noqa: E402
                                 TransactionalModeSwitcher, FaultInjectionInterface,
                                 SwitchError, HardwareFault, RollbackError,
                                 make_active_config)

MODEL = load_model(ROOT / 'configs/nuxel/camera/capability-model.json')
GATES_OFF = {'rear_main_60': False, 'maximum_modes': False}
GATES_ON = {'rear_main_60': True, 'maximum_modes': True}


class FakeHardware:
    """Synthetic V4L2 double. Records every call in order."""

    def __init__(self):
        self.calls = []
        self.gen_stack = [[('buf', i) for i in range(8)]]
        self.streaming = False
        self.geom = (2016, 1512)
        self._seq = 0
        self.frozen = False
        self.deps_ok = True

    def dependencies_ok(self):
        self.calls.append('dependencies_ok')
        return self.deps_ok

    def quiesce(self):
        self.calls.append('quiesce')

    def drain_buffers(self):
        self.calls.append('drain')
        released = 0
        if len(self.gen_stack) > 1:
            released = len(self.gen_stack.pop())
        return released

    def resolve_fences_dma_buf(self):
        self.calls.append('fences')
        return {'fences': 2, 'dma_bufs_released': 8}

    def stop_streaming(self):
        self.calls.append('stop')
        self.streaming = False

    def apply_sensor_config(self, cfg):
        self.calls.append(('sensor', cfg['mode_id']))
        self.sensor_mode = cfg['mode_id']

    def apply_receiver_config(self, cfg):
        self.calls.append(('receiver', cfg['width'], cfg['height']))

    def renegotiate_buffers(self, cfg):
        self.calls.append(('renegotiate', cfg['width'], cfg['height']))
        self.gen_stack.append([('buf2', i) for i in range(8)])
        self.geom = (cfg['width'], cfg['height'])
        return list(self.gen_stack[-1])

    def restart_streaming(self):
        self.calls.append('restart')
        self.streaming = True

    def capture_frame(self, timeout_s=2.0):
        self.calls.append('frame')
        if self.frozen:
            return {'seq': 7, 'timestamp_ns': 7 * 33_000_000,
                    'width': self.geom[0], 'height': self.geom[1]}
        self._seq += 1
        return {'seq': self._seq, 'timestamp_ns': self._seq * 33_000_000,
                'width': self.geom[0], 'height': self.geom[1]}

    def capture_single_frame(self, cfg):
        self.calls.append(('still', cfg['mode_id']))
        return {'path': '/tmp/nuxel-fake-still.jpg',
                'geometry': '%dx%d' % (cfg['width'], cfg['height']),
                'mode_id': cfg['mode_id']}


def make_switcher(hw=None, **kw):
    hw = hw or FakeHardware()
    return TransactionalModeSwitcher(MODEL, hw=hw, **kw), hw


class TestHappyPath(unittest.TestCase):
    def test_all_17_boundaries_in_order(self):
        sw, hw = make_switcher()
        cfg = sw.switch('rear_wide', '3P9-A10')
        first17 = [t['boundary'] for t in sw.trace[:len(BOUNDARIES)]]
        self.assertEqual(first17, list(BOUNDARIES))
        self.assertEqual(cfg['mode_id'], '3P9-A10')
        self.assertEqual((cfg['width'], cfg['height']), (2304, 1728))
        self.assertAlmostEqual(cfg['sensor_fps'], 60.04, places=1)
        self.assertTrue(hw.streaming)
        self.assertEqual(sw.active['mode_id'], '3P9-A10')

    def test_second_switch_rolls_forward_and_publishes(self):
        sw, hw = make_switcher()
        sw.switch('rear_wide', '3P9-A10')
        tele_mode = next(m['id'] for m in MODEL.modes('rear_tele')
                         if m.get('stream_state') == 'STREAM_ORDINARY'
                         and not m.get('gated_by'))
        cfg = sw.switch('rear_tele', tele_mode)
        self.assertEqual(cfg['mode_id'], tele_mode)
        self.assertEqual(hw.geom, (cfg['width'], cfg['height']))
        # Previous generation buffers drained during the transition.
        self.assertIn('drain', hw.calls)

    def test_publish_only_after_success(self):
        sw, hw = make_switcher()
        hw.frozen = True  # verify_runtime_output will reject frozen frames
        with self.assertRaises(SwitchError) as ctx:
            sw.switch('rear_wide', '3P9-A10')
        self.assertEqual(ctx.exception.code, 'FROZEN_OUTPUT')
        self.assertIsNone(sw.active)  # nothing published on first switch


class TestFaultInjectionEveryBoundary(unittest.TestCase):
    def _prev(self):
        sw, hw = make_switcher()
        sw.switch('rear_wide', '3P9-A10')
        return sw, hw

    def test_validation_boundaries_reject_without_hardware_touch(self):
        for boundary in BOUNDARIES[:7]:
            sw, hw = make_switcher()
            with self.assertRaises((SwitchError, HardwareFault)):
                sw.switch('rear_wide', '3P9-A10', fault_at=boundary)
            self.assertIsNone(sw.active)
            # No hardware mutation past validation.
            for c in ('quiesce', 'stop', 'restart'):
                self.assertNotIn(c, hw.calls)

    def test_hardware_boundaries_rollback_deterministically(self):
        for boundary in HARDWARE_BOUNDARIES:
            sw, hw = self._prev()
            prev_cfg = dict(sw.active)
            target = next(m['id'] for m in MODEL.modes('rear_wide')
                          if m['id'] != '3P9-A10' and not m.get('gated_by'))
            with self.assertRaises((SwitchError, HardwareFault, RollbackError)):
                sw.switch('rear_wide', target, fault_at=boundary)
            # Previous working configuration is restored and published.
            self.assertEqual(sw.active['mode_id'], prev_cfg['mode_id'])
            self.assertEqual(hw.geom, (prev_cfg['width'], prev_cfg['height']))
            self.assertTrue(hw.streaming, 'streaming must resume after rollback')
            rb = [t for t in sw.trace if t['boundary'] == 'rollback']
            self.assertTrue(rb and rb[-1]['status'] == 'complete',
                            '%s: rollback not complete' % boundary)

    def test_fault_injection_interface_wrapper(self):
        sw, hw = make_switcher()
        sw.switch('rear_wide', '3P9-A10')
        prev = dict(sw.active)
        wrapped = FaultInjectionInterface(hw, fail_at='apply_sensor_config')
        sw2 = TransactionalModeSwitcher(MODEL, hw=wrapped)
        sw2.active = prev
        target = next(m['id'] for m in MODEL.modes('rear_wide')
                      if m['id'] != '3P9-A10' and not m.get('gated_by'))
        with self.assertRaises(HardwareFault):
            sw2.switch('rear_wide', target)
        self.assertEqual(sw2.active['mode_id'], prev['mode_id'])
        self.assertTrue(wrapped.base.streaming)


class TestPolicyBoundaries(unittest.TestCase):
    def test_recording_rejects_mode_change(self):
        state = {'recording': False}
        sw, hw = make_switcher(recording_state=lambda: state)
        sw.switch('rear_wide', '3P9-A10')
        state['recording'] = True
        target = next(m['id'] for m in MODEL.modes('rear_wide')
                      if m['id'] != '3P9-A10' and not m.get('gated_by'))
        with self.assertRaises(SwitchError) as ctx:
            sw.switch('rear_wide', target)
        self.assertEqual(ctx.exception.code, 'RECORDING_ACTIVE')

    def test_recording_allows_same_mode(self):
        sw, hw = make_switcher(recording_state=lambda: {'recording': True})
        cfg = sw.switch('rear_wide', '3P9-A10')  # no previous config -> allowed
        self.assertEqual(cfg['mode_id'], '3P9-A10')

    def test_privacy_lock_rejects(self):
        sw, _ = make_switcher(privacy_state=lambda: {'locked': True, 'reason': 'shutter'})
        with self.assertRaises(SwitchError) as ctx:
            sw.switch('rear_wide', '3P9-A10')
        self.assertEqual(ctx.exception.code, 'PRIVACY_LOCKED')

    def test_permission_denied_rejects(self):
        sw, _ = make_switcher(permissions=lambda app: False)
        with self.assertRaises(SwitchError) as ctx:
            sw.switch('rear_wide', '3P9-A10')
        self.assertEqual(ctx.exception.code, 'PERMISSION_DENIED')

    def test_ownership_conflict_rejects(self):
        sw, _ = make_switcher(owner=lambda: 'other-app')
        with self.assertRaises(SwitchError) as ctx:
            sw.switch('rear_wide', '3P9-A10')
        self.assertEqual(ctx.exception.code, 'OWNERSHIP_CONFLICT')

    def test_dependency_missing_rejects(self):
        sw, hw = make_switcher()
        hw.deps_ok = False
        with self.assertRaises(SwitchError) as ctx:
            sw.switch('rear_wide', '3P9-A10')
        self.assertEqual(ctx.exception.code, 'DEPENDENCY_MISSING')


class TestAllowlistAndGates(unittest.TestCase):
    def test_undocumented_mode_rejected(self):
        sw, _ = make_switcher()
        with self.assertRaises(SwitchError) as ctx:
            sw.switch('rear_wide', '9P9-Z99')
        self.assertEqual(ctx.exception.code, 'UNKNOWN_MODE')

    def test_role_mismatch_rejected(self):
        sw, _ = make_switcher()
        with self.assertRaises(SwitchError) as ctx:
            sw.switch('rear_wide', '2L4-A05')  # rear-main mode on wide role
        self.assertEqual(ctx.exception.code, 'ROLE_MISMATCH')

    def test_gated_mode_requires_gate(self):
        gated = next(m for m in MODEL.modes('rear_main') if m.get('gated_by'))
        sw, hw = make_switcher()
        with self.assertRaises(SwitchError) as ctx:
            sw.switch('rear_main', gated['id'], gates=GATES_OFF)
        self.assertEqual(ctx.exception.code, 'GATE_NOT_ARMED')
        cfg = sw.switch('rear_main', gated['id'], gates=GATES_ON)
        self.assertEqual(cfg['mode_id'], gated['id'])

    def test_owner_pinned_ultrawide_config(self):
        cfg = make_active_config(MODEL, 'rear_wide', '3P9-A10')
        self.assertEqual((cfg['width'], cfg['height']), (2304, 1728))
        self.assertGreaterEqual(cfg['sensor_fps'], 60.0)


class TestMaxStillCapture(unittest.TestCase):
    def _photo_mode(self):
        cands = [m for m in MODEL.modes('rear_wide')
                 if not m.get('gated_by') and m['width'] > 2304]
        return max(cands, key=lambda m: m['width'])['id']

    def test_preview_restored_after_still(self):
        sw, hw = make_switcher()
        sw.switch('rear_wide', '3P9-A10')
        prev = dict(sw.active)
        photo = self._photo_mode()
        result = sw.capture_max_still('rear_wide', photo)
        self.assertIn('path', result['photo'])
        self.assertEqual(result['restored_preview']['mode_id'], '3P9-A10')
        self.assertEqual(sw.active['mode_id'], '3P9-A10')
        self.assertEqual(hw.geom, (2304, 1728))
        self.assertIn(('still', photo), hw.calls)

    def test_preview_restored_even_when_capture_fails(self):
        sw, hw = make_switcher()
        sw.switch('rear_wide', '3P9-A10')
        prev_mode = sw.active['mode_id']

        class FailStill(FakeHardware):
            def capture_single_frame(self, cfg):
                self.calls.append(('still-fail', cfg['mode_id']))
                raise SwitchError('CAPTURE_IO', 'sensor readback failed')

        hw2 = FailStill()
        sw.hw = hw2
        photo = self._photo_mode()
        with self.assertRaises(SwitchError) as ctx:
            sw.capture_max_still('rear_wide', photo)
        self.assertEqual(ctx.exception.code, 'CAPTURE_IO')
        # Preview configuration restored despite mid-capture failure.
        self.assertEqual(sw.active['mode_id'], prev_mode)

    def test_still_rejected_while_recording(self):
        sw, _ = make_switcher(recording_state=lambda: {'recording': True})
        with self.assertRaises(SwitchError) as ctx:
            sw.capture_max_still('rear_wide', '3P9-A10')
        self.assertEqual(ctx.exception.code, 'RECORDING_ACTIVE')


class TestPreferenceContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / 'prefs.json'

    def tearDown(self):
        self.tmp.cleanup()

    def _store(self):
        return PreferenceStore(path=str(self.path), model=MODEL)

    def test_roundtrip_across_restart(self):
        store = self._store()
        store.set_role('rear_wide', {'profile': 'performance',
                                     'preview_mode': '3P9-A10'})
        # Simulate app restart: fresh store instance, same path.
        reopened = PreferenceStore(path=str(self.path), model=MODEL)
        entry = reopened.get('rear_wide')
        self.assertEqual(entry['profile'], 'performance')
        self.assertEqual(entry['preview_mode'], '3P9-A10')

    def test_atomic_write_no_tmp_leftovers(self):
        store = self._store()
        store.set_role('front_main', {'mirror_photo': True})
        leftovers = [p.name for p in self.path.parent.iterdir() if '.tmp-' in p.name]
        self.assertEqual(leftovers, [])

    def test_per_camera_independence(self):
        store = self._store()
        store.set_role('rear_main', {'profile': 'maximum_quality'})
        store.set_role('front_main', {'mirror_preview': False})
        self.assertEqual(store.get('rear_main')['profile'], 'maximum_quality')
        self.assertEqual(store.get('front_main')['profile'], 'balanced')
        self.assertFalse(store.get('front_main')['mirror_preview'])

    def test_all_eight_mirror_combos_five_cameras(self):
        store = self._store()
        for role in ROLES:
            for combo in itertools.product((False, True), repeat=3):
                store.set_role(role, {'mirror_preview': combo[0],
                                      'mirror_photo': combo[1],
                                      'mirror_video': combo[2]})
                entry = store.get(role)
                self.assertEqual((entry['mirror_preview'], entry['mirror_photo'],
                                  entry['mirror_video']), combo)

    def test_model_derived_mirror_defaults(self):
        store = self._store()
        d = store.load()
        for role in ('rear_main', 'rear_wide', 'rear_tele'):
            self.assertFalse(d['cameras'][role]['mirror_preview'])
        for role in ('front_main', 'front_aux'):
            self.assertTrue(d['cameras'][role]['mirror_preview'])

    def test_v0_flat_migration_with_legacy_mirrors(self):
        self.path.write_text(json.dumps({
            'rear_main': {'profile': 'performance', 'mirrors': {'preview': True}},
        }))
        store = self._store()
        d = store.load()
        self.assertEqual(d['schema'], SCHEMA_VERSION)
        self.assertTrue(d['cameras']['rear_main']['mirror_preview'])
        self.assertEqual(d['cameras']['rear_main']['profile'], 'performance')

    def test_corruption_recovery(self):
        self.path.write_text('{not json')
        store = self._store()
        d = store.load()
        self.assertEqual(d['schema'], SCHEMA_VERSION)
        self.assertEqual(len(d['cameras']), len(ROLES))
        backups = [p.name for p in self.path.parent.iterdir() if '.corrupt-' in p.name]
        self.assertEqual(len(backups), 1)

    def test_invalid_schema_recovery(self):
        self.path.write_text(json.dumps({'schema': 99, 'cameras': {}}))
        store = self._store()
        d = store.load()
        self.assertEqual(d['schema'], SCHEMA_VERSION)
        backups = [p.name for p in self.path.parent.iterdir() if '.invalid-' in p.name]
        self.assertEqual(len(backups), 1)

    def test_unknown_profile_fails_closed(self):
        store = self._store()
        with self.assertRaises(PreferenceError):
            store.set_role('rear_wide', {'profile': 'turbo'})

    def test_unknown_key_fails_closed(self):
        store = self._store()
        with self.assertRaises(PreferenceError):
            store.set_role('rear_wide', {'telepathy': True})

    def test_reset_single_and_all(self):
        store = self._store()
        store.set_role('front_main', {'mirror_photo': True, 'profile': 'slow_motion'})
        entry = store.reset('front_main')
        self.assertEqual(entry['profile'], 'balanced')
        self.assertFalse(entry['mirror_photo'])
        all_defaults = store.reset()
        for role in ROLES:
            self.assertEqual(all_defaults[role]['profile'], 'balanced')

    def test_obsolete_mode_recovery(self):
        store = self._store()
        store.set_role('rear_tele', {'photo_mode': 'ZZZ-99'})
        entry = store.obsolete_mode_recovery('rear_tele')
        self.assertIsNone(entry['photo_mode'])
        store.set_role('rear_wide', {'video_mode': '3P9-A10'})
        entry = store.obsolete_mode_recovery('rear_wide')
        self.assertEqual(entry['video_mode'], '3P9-A10')

    def test_preserves_existing_explicit_preferences_on_migration(self):
        self.path.write_text(json.dumps({
            'schema': 1,
            'cameras': {'front_main': {
                'profile': 'low_power', 'preview_mode': None, 'photo_mode': None,
                'video_mode': None, 'mirror_preview': False, 'mirror_photo': True,
                'mirror_video': False, 'controls': {'exposure': 120}}},
        }))
        store = self._store()
        d = store.load()
        e = d['cameras']['front_main']
        self.assertEqual(e['profile'], 'low_power')
        self.assertTrue(e['mirror_photo'])
        self.assertFalse(e['mirror_preview'])  # explicit False preserved over default True
        self.assertEqual(e['controls']['exposure'], 120)


if __name__ == '__main__':
    unittest.main(verbosity=2)
