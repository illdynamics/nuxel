import importlib.machinery
import importlib.util
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'services/nuxel-sound'))
import nuxel_audio_outputs as policy

def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(ROOT / path))
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod

usb = load('usb_discovery', 'services/nuxel-sound/nuxel-usb-audio')
feedback = load('feedback', 'tools/hardware/usb-c-audio/notes-feedback.py')

def endpoint(kind, name=None, available=True):
    return dict(id=name or kind, stable_id=name or kind, kind=kind, available=available)

class PolicyTests(unittest.TestCase):
    def test_auto_usb_precedes_internal_and_hdmi(self):
        e = [endpoint(k) for k in ('speaker', 'hdmi', 'usb')]
        self.assertEqual(policy.choose_output(e, 'automatic', None, 'speaker')['target']['kind'], 'usb')
    def test_manual_bluetooth_is_preserved(self):
        e = [endpoint(k) for k in ('speaker', 'bluetooth', 'usb')]
        self.assertEqual(policy.choose_output(e, 'manual', 'bluetooth', 'speaker')['target']['kind'], 'bluetooth')
    def test_disconnected_usb_not_selected(self):
        e = [endpoint('speaker'), endpoint('usb', available=False)]
        self.assertEqual(policy.choose_output(e, 'automatic', None, 'speaker')['target']['kind'], 'speaker')
    def test_multiple_usb_stable_and_current_retained(self):
        e = [endpoint('usb', 'z'), endpoint('usb', 'a')]
        self.assertEqual(policy.choose_output(e, 'automatic', None, None)['target']['id'], 'a')
        self.assertEqual(policy.choose_output(e, 'automatic', None, None, 'z')['target']['id'], 'z')
    def test_card_index_changes_do_not_change_pcm_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            card = root / 'card3'; card.mkdir()
            (card / 'id').write_text('Earphones')
            (card / 'usbid').write_text('04e8:a05e')
            (card / 'pcm0p').mkdir(); (card / 'pcm0c').mkdir()
            first = usb.discover(root)
            card.rename(root / 'card7')
            second = usb.discover(root)
            self.assertEqual(set(first), set(second))
            self.assertEqual({x['device'] for x in second.values()}, {'plughw:Earphones,0'})
            self.assertEqual({x['kind'] for x in second.values()}, {'sink', 'source'})
    def test_playback_only_has_no_invented_mic(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); card = root / 'card4'; card.mkdir()
            (card / 'id').write_text('DAC'); (card / 'usbid').write_text('1234:5678')
            (card / 'pcm0p').mkdir()
            self.assertEqual([x['kind'] for x in usb.discover(root).values()], ['sink'])
    def test_no_usb_marker_no_digital_device(self):
        with tempfile.TemporaryDirectory() as d:
            card = Path(d) / 'card0'; card.mkdir(); (card / 'id').write_text('internal')
            (card / 'pcm0p').mkdir()
            self.assertEqual(usb.discover(Path(d)), {})
    def test_exact_owner_response_only(self):
        for value in ('yes please', 'not yes', '', '*'):
            self.assertIsNone(feedback.response({'body': value}))
        self.assertEqual(feedback.response({'body': ' YES\n'}), 'yes')
        self.assertEqual(feedback.response({'body': 'NO'}), 'no')
