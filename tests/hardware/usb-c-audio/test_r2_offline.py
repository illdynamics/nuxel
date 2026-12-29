"""Deterministic offline regression coverage for USBAGEDDON R2 (no hardware)."""
import importlib.machinery
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[3]


def _load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(ROOT / path))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


policy = _load('policy_r2', 'services/nuxel-sound/nuxel_audio_outputs.py')
usb = _load('usb_r2', 'services/nuxel-sound/nuxel-usb-audio')


def _manager(backend, root, **kw):
    return policy.AudioOutputManager(
        root=str(root), policy_path=str(root / 'prefs'),
        state_path=str(root / 'out'), backend=backend,
        hdmi_reader=lambda: {'available': False}, **kw)


class HotplugTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def test_rapid_replug_does_not_leak_usb_session_pin(self):
        backend = Mock(); backend.available.return_value = True
        state = {'default': policy.SPEAKER_SINK,
                 'sinks': [dict(name=policy.SPEAKER_SINK, volume={'l': {'value': 30000}})]}
        def set_volume(name, pct):
            for s in state['sinks']:
                if s['name'] == name:
                    s['volume'] = {'l': {'value': round(pct * 65536 / 100)}}
            return True
        backend.list_sinks.side_effect = lambda: state['sinks']
        backend.default_sink.side_effect = lambda: state['default']
        backend.set_default.side_effect = lambda n: state.__setitem__('default', n) or True
        backend.set_volume.side_effect = set_volume
        backend.set_muted.return_value = True
        backend.list_sink_inputs.return_value = []
        manager = _manager(backend, self.root)
        for cycle in range(5):
            state['sinks'] = [dict(name=policy.SPEAKER_SINK, volume={'l': {'value': 30000}}),
                              dict(name='alsa_output.usb-DAC-0', volume={'l': {'value': 65536}})]
            manager.reconcile()
            self.assertEqual(state['default'], 'alsa_output.usb-DAC-0', manager._last_error)
            state['sinks'] = [dict(name=policy.SPEAKER_SINK, volume={'l': {'value': 30000}})]
            state['default'] = policy.SPEAKER_SINK
            manager.reconcile()
            self.assertEqual(state['default'], policy.SPEAKER_SINK, manager._last_error)

    def test_stale_usb_error_state_is_not_selected(self):
        backend = Mock()
        backend.list_sinks.return_value = [
            dict(name=policy.SPEAKER_SINK, volume={'l': {'value': 30000}}),
            dict(name='alsa_output.usb-DAC-0', state='error',
                 volume={'l': {'value': 13107}})]
        m = _manager(backend, self.root)
        eps = m._build_endpoints(backend.list_sinks.return_value, policy.SPEAKER_SINK,
                                 {'available': False})
        self.assertEqual([e['kind'] for e in eps], ['speaker'])

    def test_duplicate_usb_nodes_collapse_to_one_endpoint(self):
        sinks = [dict(name=policy.SPEAKER_SINK, volume={'l': {'value': 30000}}),
                 dict(name='alsa_output.usb-DAC-0', volume={'l': {'value': 13107}}),
                 dict(name='alsa_output.usb-DAC-0', volume={'l': {'value': 13107}})]
        m = _manager(Mock(), self.root)
        eps = m._build_endpoints(sinks, policy.SPEAKER_SINK, {'available': False})
        self.assertEqual(sum(1 for e in eps if e['kind'] == 'usb'), 1)

    def test_volume_readback_failure_refuses_usb_route(self):
        backend = Mock(); backend.available.return_value = True
        backend.list_sinks.return_value = [
            dict(name=policy.SPEAKER_SINK, volume={'l': {'value': 30000}}),
            dict(name='alsa_output.usb-DAC-0', volume={'l': {'value': 65536}})]
        backend.default_sink.return_value = policy.SPEAKER_SINK
        backend.set_volume.return_value = False
        m = _manager(backend, self.root)
        m.reconcile()
        self.assertEqual(m._last_route.get('error'), 'USB_SAFE_VOLUME_FAILED')
        backend.set_default.assert_not_called()

    def test_deliberate_zero_volume_is_preserved(self):
        backend = Mock(); backend.available.return_value = True
        state = {'sinks': [dict(name=policy.SPEAKER_SINK, volume={'l': {'value': 30000}}),
                           dict(name='alsa_output.usb-DAC-0', volume={'l': {'value': 0}})],
                 'default': policy.SPEAKER_SINK}
        backend.list_sinks.side_effect = lambda: state['sinks']
        backend.default_sink.side_effect = lambda: state['default']
        backend.set_default.side_effect = lambda n: state.__setitem__('default', n) or True
        backend.set_volume.return_value = True
        backend.set_muted.return_value = True
        backend.list_sink_inputs.return_value = []
        m = _manager(backend, self.root)
        m.reconcile()
        self.assertEqual(state['default'], 'alsa_output.usb-DAC-0', m._last_error)
        self.assertTrue(any(c.args == ('alsa_output.usb-DAC-0', 0)
                            for c in backend.set_volume.call_args_list))

    def test_mute_persists_across_usb_session_and_restore(self):
        backend = Mock(); backend.available.return_value = True
        state = {'sinks': [dict(name=policy.SPEAKER_SINK, volume={'l': {'value': 30000}}, mute=True),
                           dict(name='alsa_output.usb-DAC-0', volume={'l': {'value': 65536}}, mute=True)],
                 'default': policy.SPEAKER_SINK}
        backend.list_sinks.side_effect = lambda: state['sinks']
        backend.default_sink.side_effect = lambda: state['default']
        backend.set_default.side_effect = lambda n: state.__setitem__('default', n) or True
        backend.set_volume.return_value = True
        backend.set_muted.return_value = True
        backend.list_sink_inputs.return_value = []
        m = _manager(backend, self.root)
        m.reconcile()
        self.assertTrue(any(c.args[0] == 'alsa_output.usb-DAC-0' and c.args[1] is True
                            for c in backend.set_muted.call_args_list))

    def test_failed_device_selection_returns_error(self):
        backend = Mock(); backend.available.return_value = True
        backend.list_sinks.return_value = [dict(name=policy.SPEAKER_SINK,
                                               volume={'l': {'value': 30000}})]
        backend.default_sink.return_value = policy.SPEAKER_SINK
        m = _manager(backend, self.root)
        m.reconcile()
        result = m.select_output('pipewire:alsa_output.usb-Gone-0')
        self.assertFalse(result['success'])
        self.assertEqual(result['error'], 'OUTPUT_UNAVAILABLE')

    def test_usb_insert_and_remove_during_active_call_do_not_re_route(self):
        backend = Mock(); backend.available.return_value = True
        state = {'sinks': [dict(name=policy.SPEAKER_SINK, volume={'l': {'value': 30000}})],
                 'default': policy.SPEAKER_SINK}
        backend.list_sinks.side_effect = lambda: state['sinks']
        backend.default_sink.side_effect = lambda: state['default']
        backend.set_default.return_value = True
        backend.set_volume.return_value = True
        backend.set_muted.return_value = True
        backend.list_sink_inputs.return_value = []
        m = _manager(backend, self.root)
        with patch.object(policy, 'call_active', return_value=True):
            state['sinks'] = state['sinks'] + [
                dict(name='alsa_output.usb-DAC-0', volume={'l': {'value': 13107}})]
            m.reconcile()
            self.assertEqual(m._last_route.get('error'), 'CALL_ACTIVE')
            state['sinks'] = [dict(name=policy.SPEAKER_SINK, volume={'l': {'value': 30000}})]
            m.reconcile()
            self.assertEqual(m._last_route.get('error'), 'CALL_ACTIVE')
        backend.set_default.assert_not_called()
        m.reconcile()
        self.assertEqual(state['default'], policy.SPEAKER_SINK, m._last_error)


class VolumeAndRestoreTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def test_previous_output_restored_after_usb_unplug(self):
        backend = Mock()
        default = ['bluez_output.headphones']
        dac = 'alsa_output.usb-DAC-0'
        sinks = [dict(name=default[0], mute=False, volume={'left': {'value': 30000}}),
                 dict(name=policy.SPEAKER_SINK, mute=False, volume={'left': {'value': 20000}}),
                 dict(name=dac, mute=False, volume={'left': {'value': 60000}})]
        backend.list_sinks.side_effect = lambda: sinks
        backend.default_sink.side_effect = lambda: default[0]
        backend.set_default.side_effect = lambda name: default.__setitem__(0, name) or True
        backend.list_sink_inputs.return_value = []
        def start():
            return policy.AudioOutputManager(root=str(self.root), backend=backend,
                policy_path=str(self.root/'prefs'), state_path=str(self.root/'out'),
                hdmi_reader=lambda: {'available': False})
        manager = start()
        manager.reconcile()
        backend.set_default.assert_not_called()
        sinks[-1] = dict(name=dac, mute=False, volume={'left': {'value': 13107}})
        manager.reconcile()
        self.assertEqual(default[0], dac, manager._last_error)
        sinks.pop()
        default[0] = policy.SPEAKER_SINK
        manager.reconcile()
        self.assertEqual(default[0], 'bluez_output.headphones', manager._last_error)

    def test_service_restart_reuses_persisted_preferences(self):
        backend = Mock(); backend.available.return_value = True
        backend.list_sinks.return_value = [
            dict(name=policy.SPEAKER_SINK, volume={'l': {'value': 30000}},
                 properties={'alsa.card': '0', 'alsa.device': '0'}),
            dict(name='bluez_output.headphones', volume={'l': {'value': 30000}})]
        backend.default_sink.return_value = policy.SPEAKER_SINK
        backend.set_default.return_value = True
        backend.set_volume.return_value = True
        backend.set_muted.return_value = True
        backend.list_sink_inputs.return_value = []
        m = _manager(backend, self.root)
        m.reconcile()
        self.assertTrue(m.select_output('pipewire:bluez_output.headphones').get('success'))
        m2 = _manager(backend, self.root)
        m2.reconcile()
        self.assertEqual(m2.prefs.mode, policy.ROUTING_MANUAL)
        self.assertEqual(m2.prefs.preferred_id, 'pipewire:bluez_output.headphones')


class HelperTests(unittest.TestCase):
    def test_module_cleanup_reports_failure_for_missing_index(self):
        with patch.object(usb, 'json_list') as jl:
            jl.side_effect = lambda k: (
                [{'index': None, 'argument': 'sink_name=alsa_output.usb-Old-0'}]
                if k == 'modules' else [])
            with patch.object(usb, 'run') as run, \
                 patch.object(usb, 'module_index_by_arg', return_value=None), \
                 patch.object(usb, 'MIC_PREF', Path('/nonexistent')):
                errors = usb.reconcile({})
        self.assertTrue(any('module cleanup failed' in e.get('error', '') for e in errors))
        run.assert_not_called()

    def test_discover_handles_multiple_pcm_directions_and_channels(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        root = Path(directory.name); card = root / 'card6'; card.mkdir()
        (card / 'id').write_text('DAC'); (card / 'usbid').write_text('04e8:a05e')
        (card / 'pcm0p').mkdir(); (card / 'pcm1p').mkdir(); (card / 'pcm0c').mkdir()
        (card / 'stream0').write_text('Playback:\n  Channels: 2\n')
        (card / 'stream1').write_text('Playback:\n  Channels: 4\n')
        devices = usb.discover(root)
        self.assertEqual(devices['alsa_output.usb-DAC-0']['channels'], 2)
        self.assertEqual(devices['alsa_output.usb-DAC-1']['channels'], 4)
        self.assertEqual(devices['alsa_input.usb-DAC-0']['kind'], 'source')

    def test_malformed_usbid_is_ignored(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        root = Path(directory.name); card = root / 'card7'; card.mkdir()
        (card / 'id').write_text('DAC'); (card / 'usbid').write_text('zzzz:0000')
        (card / 'pcm0p').mkdir()
        self.assertEqual(usb.discover(root), {})

    def test_capture_only_device_never_invents_sink(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        root = Path(directory.name); card = root / 'card5'; card.mkdir()
        (card / 'id').write_text('Mic'); (card / 'usbid').write_text('1234:5678')
        (card / 'pcm0c').mkdir()
        devices = usb.discover(root)
        self.assertEqual([v['kind'] for v in devices.values()], ['source'])


class KernelGateTests(unittest.TestCase):
    def test_usbc_native_gate_present_in_builder(self):
        script = (ROOT / 'kernel/s10plus/build-kernel.sh').read_text()
        self.assertIn('NUXEL_USBC_NATIVE', script)
        self.assertIn('SND_EXYNOS_USB_AUDIO', script)
        self.assertIn('olddefconfig', script)
        subprocess.run(['bash', '-n', str(ROOT / 'kernel/s10plus/build-kernel.sh')], check=True)

    def test_candidate_builder_requires_isolated_out_and_validates_config(self):
        script = (ROOT / 'tools/hardware/usb-c-audio/build-kernel-candidate.sh').read_text()
        self.assertIn('test ! -e "$out"', script)
        self.assertIn('SND_USB_AUDIO', script)
        self.assertIn('SND_EXYNOS_USB_AUDIO', script)
        self.assertIn('arch/arm64/boot/Image', script)
        subprocess.run(['bash', '-n', str(ROOT / 'tools/hardware/usb-c-audio/build-kernel-candidate.sh')], check=True)


if __name__ == '__main__':
    unittest.main()


class RouteScriptTests(unittest.TestCase):
    def test_external_media_sink_covers_usb_bluetooth_and_hdmi(self):
        script = (ROOT / 'services/nuxel-s10/bin/nuxel-audio-route.sh').read_text()
        block = script[script.index('external_media_sink()'):]
        block = block[:block.index('}') + 1]
        for token in ('alsa_output.usb-*', 'bluez_output.*', 'alsa_output.nuxel_hdmi'):
            self.assertIn(token, block)
        subprocess.run(['sh', '-n', str(ROOT / 'services/nuxel-s10/bin/nuxel-audio-route.sh')], check=True)
