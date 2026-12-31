#!/usr/bin/env python3
"""Protect evidence reuse and unique-mode accounting for the R8 RAW runner."""
import importlib.machinery
from pathlib import Path
import tempfile
import unittest
from unittest import mock

TOOLS = Path(__file__).resolve().parents[1]
raw = importlib.machinery.SourceFileLoader('mission22_raw_test', str(TOOLS / 'mission22-raw-matrix.py')).load_module()
status = importlib.machinery.SourceFileLoader('mission22_status_test', str(TOOLS / 'mission22-matrix-status.py')).load_module()


class MatrixEvidence(unittest.TestCase):
    def test_rawcap_preflight_rejects_missing_uniqueness_contract(self):
        with tempfile.TemporaryDirectory() as temp:
            binary = Path(temp) / 'rawcap'
            binary.write_bytes(b'RESULT sampled=%d')
            binary.chmod(0o755)
            self.assertFalse(raw.rawcap_supports_unique_samples(binary))
            binary.write_bytes(b'RESULT sampled=%d distinct_first64=%d')
            self.assertTrue(raw.rawcap_supports_unique_samples(binary))

    def test_reserved_cma_pool_enforces_buffer_headroom_and_cleanup(self):
        state = {'cma': {'CmaFree': '0 kB'},
                 'cma_pool': {'count': 65536, 'used': 29499, 'maxchunk': 35375},
                 'thermal': {'thermal_zone0': '40000'}}
        frame_bytes = 3104 * 2326 * 2
        self.assertTrue(raw.safe_resources(state, frame_bytes)[0])
        self.assertFalse(raw.safe_resources({**state, 'cma_pool':
                         {'count': 65536, 'used': 60000, 'maxchunk': 5536}}, frame_bytes)[0])
        self.assertFalse(raw.safe_resources({**state, 'cma_pool': None}, frame_bytes)[0])
        self.assertTrue(raw.cma_recovered(state, {**state, 'cma_pool':
                        {'count': 65536, 'used': 30499, 'maxchunk': 34375}}))
        self.assertFalse(raw.cma_recovered(state, {**state, 'cma_pool':
                         {'count': 65536, 'used': 31000, 'maxchunk': 33875}}))

    def test_exact_mode_select_and_restoration(self):
        front = next(m for m in raw.json.loads(raw.MATRIX.read_text())["modes"]
                     if m["id"] == "3J1-A20")
        values = [0]
        calls = []

        def fake_control(_fd, request, value=0):
            calls.append((request, value))
            if request == raw.VIDIOC_S_CTRL:
                values[0] = value
            return values[0]

        with mock.patch.object(raw.os, "open", return_value=7), \
             mock.patch.object(raw.os, "close"), \
             mock.patch.object(raw, "control", side_effect=fake_control):
            with raw.selected_mode("/dev/v4l-subdev7", front) as selected:
                self.assertEqual(selected, 18)
                self.assertEqual(values[0], 18)
            self.assertEqual(values[0], 0)
        self.assertIn((raw.VIDIOC_S_CTRL, 18), calls)
        self.assertEqual(calls[-2], (raw.VIDIOC_S_CTRL, 0))

    def test_receiver_counters_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / '17030000.camera-csis/regs'
            path.parent.mkdir()
            path.write_text('running=0 fatal=0 reason=0 dma_errors=0 receiver_errors=0\n')
            self.assertEqual(raw.receiver_state('rear_main', Path(temp))['dma_errors'], 0)
            path.write_text('running=0 fatal=0 reason=0 dma_errors=1 receiver_errors=0\n')
            self.assertEqual(raw.receiver_state('rear_main', Path(temp))['dma_errors'], 1)
            path.write_text('incomplete\n')
            with self.assertRaisesRegex(ValueError, 'unavailable'):
                raw.receiver_state('rear_main', Path(temp))

    def test_node_cleanup_excludes_only_runner_control_fd(self):
        response = raw.subprocess.CompletedProcess([], 0, stdout="123 456\n", stderr="")
        with mock.patch.object(raw.subprocess, "run", return_value=response):
            self.assertEqual(raw.camera_nodes_idle(("/dev/video2",), allowed=(123,)),
                             (False, {123, 456}))
            self.assertEqual(raw.camera_nodes_idle(("/dev/video2",), allowed=(123, 456)),
                             (True, {123, 456}))

    def test_role_nodes_reject_stale_subdevice_number(self):
        with tempfile.TemporaryDirectory() as temp:
            sysfs = Path(temp)
            bus = sysfs / '17030000.camera-csis'
            bus.mkdir()
            for name, value in (('v4l-subdev1', 's5k2l4 0-0010'),
                                ('v4l-subdev5', 's5k4ha 6-0010'),
                                ('v4l-subdev0', 'csis-17030000.camera-csis')):
                path = sysfs / name
                path.mkdir()
                (path / 'name').write_text(value)
            (sysfs / 'video0').mkdir()
            (sysfs / 'video0/device').symlink_to(bus)
            self.assertTrue(raw.live_nodes_match('rear_main', '/dev/video0',
                                                 '/dev/v4l-subdev1', '/dev/v4l-subdev0', sysfs)[0])
            self.assertFalse(raw.live_nodes_match('rear_main', '/dev/video0',
                                                  '/dev/v4l-subdev5', '/dev/v4l-subdev0', sysfs)[0])

    def test_historical_gates_preserve_clean_r5_reruns(self):
        rows = raw.history()
        self.assertEqual(len(rows), 61)
        self.assertEqual(sum(r['raw_set_claimed'] for r in rows.values()), 59)
        for mode in ('3P9-A13', '3J1-A20', '4HA-A06'):
            self.assertIn('sustain_60s', rows[mode]['raw_gates_claimed'])
        self.assertIn('sustain_600s', rows['2L4-A01']['raw_gates_claimed'])
        self.assertEqual(rows['3M3-A06']['raw_gates_claimed'], [])
        self.assertEqual(rows['2L4-A00']['raw_gates_claimed'], [])

    def test_unique_candidate_dispositions_and_remaining_work(self):
        manifest = status.build()
        self.assertEqual((manifest['total_unique_modes'], manifest['baselines'], manifest['candidates']),
                         (61, 5, 56))
        self.assertEqual(manifest['candidate_counts'],
                         {'PASS_R5': 0, 'PARTIAL': 55, 'FAIL': 0, 'SOURCE_GATED': 1})
        self.assertEqual(manifest['historical_raw_subtests_conditional'], 422)
        self.assertEqual(manifest['raw_subtests_remaining_after_identity_match'], 35)
        a06 = next(m for m in manifest['modes'] if m['id'] == '3M3-A06')
        self.assertTrue(a06['historical_failed_subtest'])
        self.assertEqual(a06['raw_gates_remaining_after_identity_match'], ['cycles_10', 'sustain_60s'])

    def test_live_manifest_counts_only_matching_physical_records(self):
        artifacts = {'/lib/modules/s5k-cis.ko': raw.R5_RAW_HASHES['s5k-cis'],
                     '/lib/modules/exynos9820-csis.ko': raw.R5_RAW_HASHES['exynos9820-csis']}
        artifacts.update({'/lib/firmware/samsung/s10/' + name: digest
                          for name, digest in raw.R5_FIRMWARE_HASHES.items()})
        live = {'boot_id': 'boot-a', 'kernel': 'kernel-a', 'artifacts': artifacts}
        good = {'mode': '3P9-A10', 'gate': 'lens_transitions', 'pass': True, 'identity': live}
        stale = {'mode': '3P9-A10', 'gate': 'cycles_20', 'pass': True,
                 'identity': {**live, 'kernel': 'older-kernel'}}
        with mock.patch.object(status.matrix, 'loaded_modules_match_files', return_value=True), \
             mock.patch.object(status.matrix, 'gate_armed', return_value=True), \
             mock.patch.object(status.matrix, 'records', return_value=[good, stale]):
            manifest = status.build(live, Path('/unused'))
        row = next(m for m in manifest['modes'] if m['id'] == '3P9-A10')
        self.assertIn('lens_transitions', row['raw_gates_physical_pass'])
        self.assertNotIn('lens_transitions', row['raw_gates_missing_live'])
        self.assertIn('cycles_20', row['raw_gates_missing_live'])
        self.assertEqual(manifest['raw_subtests_missing_live'], 39)

    def test_transition_controls_are_source_backed_same_sensor_30fps(self):
        modes = {m['id']: m for m in raw.json.loads(raw.MATRIX.read_text())['modes']}
        self.assertEqual(len(raw.TRANSITION_30), 9)
        self.assertEqual(raw.TRANSITION_30['3J1-A19'], '3J1-A14')
        for high, control in raw.TRANSITION_30.items():
            self.assertEqual(modes[high]['role'], modes[control]['role'])
            self.assertGreaterEqual(modes[high]['nominal_fps'], 59.5)
            self.assertGreaterEqual(modes[control]['nominal_fps'], 29.5)
            self.assertLess(modes[control]['nominal_fps'], 31)


if __name__ == '__main__':
    unittest.main()
