#!/usr/bin/env python3
"""Mission 24A R3 — transactional switching rollback semantics (§07).

Adds the R3 gaps the R2 suite did not cover:
  * fault injected *during the rollback itself* must raise RollbackError,
    leave active unpublished (no stale active mode), and not report success;
  * repeated requests (same mode twice) and conflicting roles/sessions;
  * client cancellation mid-switch (policy/session changed);
  * service-termination recovery (fresh switcher re-acquires after a crash);
  * maximum-resolution still capture followed by preview restoration.
All hardware responses are injectable doubles (mocked DMA-BUF/fences); the
physical qualification of every boundary stays with M24B.
"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'shell/nuxel-camera-native'))
sys.path.insert(0, str(ROOT / 'shell/nuxel-camera-portal'))
from nuxel_camera_caps import load_model  # noqa: E402
from nuxel_camera_switch import (BOUNDARIES, HARDWARE_BOUNDARIES,  # noqa: E402
                                 TransactionalModeSwitcher, SwitchError,
                                 HardwareFault, RollbackError, make_active_config)

MODEL = load_model(ROOT / 'configs/nuxel/camera/capability-model.json')
GATES = {'rear_main_60': False, 'maximum_modes': False}


class HW:
    def __init__(self):
        self.calls = []
        self.geom = (2016, 1512)
        self.streaming = False
        self._seq = 0
        self.fail_on = set()  # methods that must raise (once)

    def _maybe(self, name):
        if name in self.fail_on:
            self.fail_on.discard(name)
            raise RuntimeError('injected %s failure' % name)

    def dependencies_ok(self):
        return True

    def quiesce(self):
        self._maybe('quiesce')
        self.calls.append('quiesce')

    def drain_buffers(self):
        self._maybe('drain')
        self.calls.append('drain')
        return 4

    def resolve_fences_dma_buf(self):
        self._maybe('fences')
        return {'fences': 1, 'dma_bufs_released': 2}

    def stop_streaming(self):
        self._maybe('stop')
        self.streaming = False

    def apply_sensor_config(self, cfg):
        self._maybe('sensor')
        self.mode = cfg['mode_id']

    def apply_receiver_config(self, cfg):
        self._maybe('receiver')
        self.geom = (cfg['width'], cfg['height'])

    def renegotiate_buffers(self, cfg):
        self._maybe('renegotiate')
        return ['b1', 'b2']

    def restart_streaming(self):
        self._maybe('restart')
        self.streaming = True

    def capture_frame(self, timeout_s=2.0):
        self._seq += 1
        return {'seq': self._seq, 'timestamp_ns': self._seq * 33000000,
                'width': self.geom[0], 'height': self.geom[1]}

    def capture_single_frame(self, cfg):
        self.calls.append('still')
        return {'path': '/tmp/fake-still.jpg', 'geometry':
                '%dx%d' % (cfg['width'], cfg['height']), 'mode_id': cfg['mode_id']}


def other_mode(role, base):
    m = next(x for x in MODEL.modes(role)
             if x['id'] != base and not x.get('gated_by') and x['production_exposed'])
    return m['id']


def make(active_mode=None, role='rear_wide'):
    hw = HW()
    sw = TransactionalModeSwitcher(MODEL, hw=hw)
    if active_mode:
        hw.geom = (MODEL.mode(active_mode)['width'], MODEL.mode(active_mode)['height'])
        sw.switch(role, active_mode, gates=GATES)
    return sw, hw


class RollbackFailureInjection(unittest.TestCase):
    def test_fault_during_rollback_raises_rollback_error_no_stale_active(self):
        # Forward fails at stop_streaming; rollback then fails at restart.
        sw, hw = make('3P9-A10')
        target = other_mode('rear_wide', '3P9-A10')
        hw.fail_on = {'stop'}  # forward: stop_streaming fails -> rollback starts
        # Arm the rollback's own failure: restart_streaming (also used forward
        # after repair, so inject on the *second* restart via counter).
        orig_restart = hw.restart_streaming
        state = {'n': 0}

        def restart():
            state['n'] += 1
            if state['n'] >= 1:
                raise RuntimeError('injected rollback restart failure')
            orig_restart()
        hw.restart_streaming = restart
        with self.assertRaises(RollbackError) as ctx:
            sw.switch('rear_wide', target, gates=GATES)
        self.assertEqual(ctx.exception.code, 'ROLLBACK_FAILED')
        # R3: no stale active mode may be reported after a failed rollback.
        self.assertIsNone(sw.active)
        rb = [t for t in sw.trace if t['boundary'] == 'rollback']
        self.assertTrue(rb and rb[-1]['status'] == 'start')

    def test_fault_during_rollback_sensor_reapply(self):
        sw, hw = make('3P9-A10')
        target = other_mode('rear_wide', '3P9-A10')
        # Forward fails at renegotiate; rollback reapply_sensor fails.
        orig_apply = hw.apply_sensor_config
        state = {'n': 0}

        def apply(cfg):
            state['n'] += 1
            if state['n'] >= 2:  # 1st = forward, 2nd = rollback re-apply
                raise RuntimeError('injected rollback sensor failure')
            orig_apply(cfg)
        hw.apply_sensor_config = apply
        hw.fail_on = {'renegotiate'}
        with self.assertRaises(RollbackError):
            sw.switch('rear_wide', target, gates=GATES)
        self.assertIsNone(sw.active)


class RepeatedAndConflictingRequests(unittest.TestCase):
    def test_repeated_same_mode_is_idempotent(self):
        sw, hw = make('3P9-A10')
        cfg1 = sw.switch('rear_wide', '3P9-A10', gates=GATES)
        seq_after_first = hw._seq
        cfg2 = sw.switch('rear_wide', '3P9-A10', gates=GATES)
        self.assertEqual(cfg1['mode_id'], cfg2['mode_id'], 'repeated switch must stay')
        self.assertGreater(hw._seq, seq_after_first)

    def test_conflicting_role_mode_rejected(self):
        sw, hw = make('3P9-A10')
        with self.assertRaises(SwitchError) as ctx:
            sw.switch('rear_tele', '3P9-A10', gates=GATES)  # wide mode on tele
        self.assertEqual(ctx.exception.code, 'ROLE_MISMATCH')

    def test_conflicting_request_during_recording_rejected(self):
        rec = {'recording': False}
        hw = HW()
        sw = TransactionalModeSwitcher(MODEL, hw=hw,
                                       recording_state=lambda: rec)
        sw.switch('rear_wide', '3P9-A10', gates=GATES)
        rec['recording'] = True
        with self.assertRaises(SwitchError) as ctx:
            sw.switch('rear_wide', other_mode('rear_wide', '3P9-A10'), gates=GATES)
        self.assertEqual(ctx.exception.code, 'RECORDING_ACTIVE')


class ClientCancellationAndRecovery(unittest.TestCase):
    def test_permission_revoked_mid_session_cancels_switch(self):
        perm = {'granted': True}
        hw = HW()
        sw = TransactionalModeSwitcher(MODEL, hw=hw,
                                       permissions=lambda app: perm['granted'])
        sw.switch('rear_wide', '3P9-A10', gates=GATES)
        perm['granted'] = False  # client cancellation / revocation
        with self.assertRaises(SwitchError) as ctx:
            sw.switch('rear_wide', other_mode('rear_wide', '3P9-A10'), gates=GATES)
        self.assertEqual(ctx.exception.code, 'PERMISSION_DENIED')

    def test_service_termination_recovery_fresh_switcher_reacquires(self):
        # Simulate a crashed service: previous switcher had an active mode;
        # a fresh switcher must re-acquire cleanly with no stale active state.
        sw, hw = make('3P9-A10')
        self.assertEqual(sw.active['mode_id'], '3P9-A10')
        hw2 = HW()
        sw2 = TransactionalModeSwitcher(MODEL, hw=hw2)
        self.assertIsNone(sw2.active)
        cfg = sw2.switch('rear_wide', '3P9-A10', gates=GATES)
        self.assertEqual(cfg['mode_id'], '3P9-A10')
        self.assertEqual(sw2.active['mode_id'], '3P9-A10')

    def test_reacquisition_after_failed_first_switch(self):
        sw, hw = make()
        hw.fail_on = {'sensor'}  # first attempt fails; no previous config
        with self.assertRaises((SwitchError, HardwareFault)):
            sw.switch('rear_wide', '3P9-A10', gates=GATES)
        self.assertIsNone(sw.active)
        # Re-acquire after failure succeeds (fresh state, no rollback needed).
        cfg = sw.switch('rear_wide', '3P9-A10', gates=GATES)
        self.assertEqual(cfg['mode_id'], '3P9-A10')
        self.assertEqual(sw.active['mode_id'], '3P9-A10')


class MaxStillAndPreviewRestoration(unittest.TestCase):
    def _max_photo(self):
        return max((m for m in MODEL.modes('rear_wide')
                    if not m.get('gated_by') and m['production_exposed']),
                   key=lambda m: m['width'])['id']

    def test_max_resolution_still_restores_preview(self):
        sw, hw = make('3P9-A10')
        photo = self._max_photo()
        out = sw.capture_max_still('rear_wide', photo, gates=GATES)
        self.assertEqual(out['photo']['mode_id'], photo)
        self.assertEqual(out['restored_preview']['mode_id'], '3P9-A10')
        self.assertEqual(sw.active['mode_id'], '3P9-A10')
        self.assertEqual(hw.geom, (MODEL.mode('3P9-A10')['width'],
                                   MODEL.mode('3P9-A10')['height']))

    def test_still_without_previous_preview_rejected(self):
        sw, hw = make()
        with self.assertRaises(SwitchError) as ctx:
            sw.capture_max_still('rear_wide', self._max_photo(), gates=GATES)
        self.assertEqual(ctx.exception.code, 'NO_PREVIOUS_PREVIEW')


class PreferenceIntegrity(unittest.TestCase):
    """§08: profile and preference integrity across upgrade/restart/races."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / 'prefs.json'

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp.name, ignore_errors=True)

    def _store(self, path=None, model=MODEL):
        from nuxel_camera_prefs import PreferenceStore
        return PreferenceStore(path=str(path or self.path), model=model)

    def test_all_seven_profiles_persist_per_role(self):
        s = self._store()
        for name in ('balanced', 'performance', 'maximum_quality',
                     'high_resolution_video', 'slow_motion', 'low_power',
                     'pro_custom'):
            s.set_role('rear_wide', {'profile': name})
            self.assertEqual(s.get('rear_wide')['profile'], name)

    def test_obsolete_mode_id_in_stored_file_recovered_on_load(self):
        import json
        self.path.write_text(json.dumps({'schema': 1, 'cameras': {
            'rear_wide': {'profile': 'balanced', 'preview_mode': 'GONE-99',
                          'photo_mode': None, 'video_mode': None,
                          'mirror_preview': False, 'mirror_photo': False,
                          'mirror_video': False, 'controls': {}}}}))
        entry = self._store().get('rear_wide')
        self.assertIsNone(entry['preview_mode'])

    def test_blocked_mode_in_stored_file_recovered_on_load(self):
        import json
        self.path.write_text(json.dumps({'schema': 1, 'cameras': {
            'rear_main': {'profile': 'balanced', 'preview_mode': '2L4-A12',
                          'photo_mode': '2L4-A00', 'video_mode': None,
                          'mirror_preview': False, 'mirror_photo': False,
                          'mirror_video': False, 'controls': {}}}}))
        entry = self._store().get('rear_main')
        self.assertIsNone(entry['preview_mode'])
        self.assertIsNone(entry['photo_mode'])

    def test_missing_capability_model_degrades_without_crash(self):
        s = self._store(model=None)
        s.set_role('rear_wide', {'profile': 'performance'})
        self.assertEqual(s.get('rear_wide')['profile'], 'performance')

    def test_capability_change_after_upgrade_drops_newly_blocked(self):
        # model has 2L4-A12 gated: stored value is dropped on load.
        import json
        self.path.write_text(json.dumps({'schema': 1, 'cameras': {
            'rear_main': {'profile': 'balanced', 'preview_mode': '2L4-A12',
                          'photo_mode': None, 'video_mode': None,
                          'mirror_preview': False, 'mirror_photo': False,
                          'mirror_video': False, 'controls': {}}}}))
        self.assertIsNone(self._store().get('rear_main')['preview_mode'])

    def test_concurrent_writes_remain_valid_json(self):
        import threading
        errors = []

        def writer(role):
            try:
                for _ in range(10):
                    self._store().set_role(role, {'mirror_photo': True})
            except Exception as exc:
                errors.append(exc)
        threads = [threading.Thread(target=writer, args=(r,))
                   for r in ('rear_main', 'rear_wide', 'rear_tele')]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        # File must remain parseable (last-writer-wins atomic replace, no torn JSON).
        import json
        doc = json.loads(self.path.read_text())
        self.assertEqual(doc['schema'], 1)
        self.assertEqual(set(doc['cameras']),
                         {'rear_main', 'rear_wide', 'rear_tele',
                          'front_main', 'front_aux'})
        self.assertEqual(errors, [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
