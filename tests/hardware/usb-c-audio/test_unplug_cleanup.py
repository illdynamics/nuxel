import importlib.machinery
import importlib.util
from pathlib import Path
import subprocess
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
loader = importlib.machinery.SourceFileLoader('usb_unplug', str(ROOT / 'services/nuxel-sound/nuxel-usb-audio'))
spec = importlib.util.spec_from_loader(loader.name, loader)
usb = importlib.util.module_from_spec(spec)
loader.exec_module(usb)

def test_pause_uses_user_bus_and_failure_does_not_block_cleanup():
    with patch.object(usb.subprocess, 'run', side_effect=subprocess.TimeoutExpired('busctl', 3)) as run:
        usb.pause_amp()
        assert '--address=unix:path=/run/user/1000/bus' in run.call_args.args[0]

def test_exact_module_name_does_not_match_prefix():
    result = subprocess.CompletedProcess([], 0, stdout='7\tmodule-alsa-sink\tsink_name=alsa_output.usb-Earphones-01\n0\tmodule-alsa-sink\tsink_name=alsa_output.usb-Earphones-0\n', stderr='')
    with patch.object(usb, 'run', return_value=result):
        assert usb.module_index_by_arg('sink_name=alsa_output.usb-Earphones-0') == 0
        assert usb.module_index_by_arg('sink_name=alsa_output.usb-Earphones') is None

def test_zero_module_index_is_not_lost():
    def lists(kind):
        return [{'index': 0, 'argument': 'sink_name=alsa_output.usb-Earphones-0'}] if kind == 'modules' else []
    with patch.object(usb, 'json_list', side_effect=lists), patch.object(usb, 'run') as run:
        usb.reconcile({})
        run.assert_any_call('unload-module', '0')
