"""Offline UAC tests. No host audio device, D-Bus or live kernel needed."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
from test_policy import ROOT, policy, usb


class NativeTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_build_gates(self):
        for path in ('kernel/s10plus/build-kernel.sh',
                     'tools/hardware/usb-c-audio/build-kernel-candidate.sh'):
            subprocess.run(['bash', '-n', ROOT / path], check=True)
            script = (ROOT / path).read_text()
            start = script.index("grep -qx 'CONFIG_SND_USB_AUDIO=y'")
            end = script.index("exit 1", script.index("if grep -Eq '^CONFIG_SND_EXYNOS", start))
            gate = script[start:script.index("fi", end)+2]
            baseline = ''.join(f'CONFIG_{key}=y\n' for key in
                               'USB USB_XHCI_HCD USB_XHCI_PLATFORM USB_DWC3 USB_DWC3_DUAL_ROLE USB_GADGET'.split())
            (self.root / '.config').write_text('CONFIG_SND_USB_AUDIO=y\n')
            env = dict(os.environ, KOUT=str(self.root))
            self.assertNotEqual(subprocess.run(['bash','-ec',gate], cwd=self.root, env=env,
                                               capture_output=True).returncode, 0)
            for cfg, valid in [('CONFIG_SND_USB_AUDIO=y\n', True), ('', False),
                               ('CONFIG_SND_USB_AUDIO=m\n', False),
                               *[('CONFIG_SND_USB_AUDIO=y\nCONFIG_SND_EXYNOS_USB_AUDIO='+v, False)
                                 for v in ('y', 'm')]]:
                (self.root / '.config').write_text(baseline + cfg)
                result = subprocess.run(['bash', '-ec', gate], cwd=self.root,
                                        env=dict(os.environ, KOUT=str(self.root)), capture_output=True)
                self.assertEqual(result.returncode == 0, valid, (path, cfg, result.stderr))

    def test_bluetooth_after_usb(self):
        def endpoint(kind):
            return dict(kind=kind, id=kind, stable_id=kind, available=True)
        endpoints = [endpoint(k) for k in ('speaker', 'bluetooth', 'usb')]
        for expected in ('usb', 'bluetooth', 'speaker'):
            decision = policy.choose_output(endpoints, 'automatic', None, 'speaker')
            self.assertEqual(decision['target']['kind'], expected)
            endpoints.pop()
        backend = Mock()
        manager = policy.AudioOutputManager(root=str(self.root), backend=backend)
        manager._last_sinks = [dict(name='prior', volume={'mono': {'value': 65536}})]
        for kind in ('usb', 'bluetooth'):
            manager._copy_volume_and_mute('prior', dict(kind=kind, node_name=kind, volume_percent=0))
            backend.set_volume.assert_called_with(kind, 0)

    def test_marker(self):
        path = self.root / 'state'
        self.assertFalse(policy._active_marker(path))
        path.write_text(f'active=1\npid={os.getpid()}\n')
        self.assertTrue(policy._active_marker(path))
        with patch.object(os, 'kill', side_effect=ProcessLookupError):
            self.assertFalse(policy._active_marker(path))

    def test_deferral(self):
        with patch.object(usb, 'call_active', return_value=True), patch.object(usb, 'run') as run:
            self.assertTrue(usb.reconcile({}))
            run.assert_not_called()
        with patch.object(policy, 'call_active', return_value=True):
            manager = policy.AudioOutputManager(root=str(self.root), backend=Mock())
            manager.reconcile()
            manager.backend.available.assert_not_called()

    def test_pcm_identity_and_restart(self):
        card = self.root / 'card2'
        card.mkdir()
        (card / 'id').write_text('DAC')
        (card / 'usbid').write_text('broken')
        for pcm in ('pcm0p', 'pcm1p', 'pcm0c'):
            (card / pcm).mkdir()
        self.assertFalse(usb.discover(self.root))
        (card / 'usbid').write_text('1234:abcd')
        devices = usb.discover(self.root)
        items = {'sinks': [{'name': 'custom', 'properties': {'alsa.card': '2', 'alsa.device': '0'}}],
                 'sources': [{'name': 'custom.monitor', 'properties': {'alsa.card': '2'}}]}
        with patch.object(usb, 'json_list', side_effect=lambda k: items.get(k, [])), \
             patch.object(usb, 'run', return_value=Mock(returncode=0)) as run, \
             patch.object(usb, 'MIC_PREF', self.root / 'missing'):
            self.assertFalse(usb.reconcile(devices))
            self.assertEqual(run.call_count, 2)
            items.clear()
            run.reset_mock()
            self.assertFalse(usb.reconcile(devices))
            self.assertEqual(run.call_count, 3)

    def test_mic_opt_in(self):
        pref = self.root / 'pref'
        name = 'alsa_input.usb-DAC-0'
        inputs = [{'name': name, 'index': 3}, {'name': 'internal', 'index': 0}]
        rows = {'sources': inputs, 'source-outputs': [{'index': 7, 'source': 0}, {'index': 8, 'source': 2}]}
        with patch.object(usb, 'json_list', side_effect=lambda k: rows.get(k, [])), \
             patch.object(usb, 'MIC_PREF', pref), patch.object(usb, 'run') as run:
            for raw in ('[]', '{', '{"source_name":[]}', '{}'):
                pref.write_text(raw)
                usb.reconcile({})
            run.assert_not_called()
            pref.write_text(json.dumps({'source_name': name, 'muted': True, 'volume_percent': 'bad'}))
            run.side_effect = [Mock(returncode=0, stdout=x) for x in ('', 'internal', '', name, '')]
            self.assertEqual(usb.reconcile({}), [])
            run.assert_any_call('set-source-mute', name, '1')
            run.assert_called_with('move-source-output', '7', name)

    def test_restore_and_readback(self):
        backend = Mock()
        default = ['bluez_output.headphones']
        dac = 'alsa_output.usb-DAC-0'
        def sink(name, level):
            return dict(name=name, mute=False, volume={'left': {'value': level}})
        sinks = [sink(default[0], 30000), sink(policy.SPEAKER_SINK, 20000), sink(dac, 60000)]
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
        backend.set_muted.assert_called_with(dac, True)
        sinks[-1] = sink(dac, 13107)
        manager.reconcile()
        self.assertEqual(default[0], dac, manager._last_error)
        manager = start()
        manager.reconcile()
        sinks.pop()
        default[0] = policy.SPEAKER_SINK
        manager.reconcile()
        self.assertEqual(default[0], 'bluez_output.headphones', manager._last_error)
