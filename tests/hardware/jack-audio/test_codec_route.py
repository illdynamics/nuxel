"""Unit tests for the CS47L93 codec route adapter (no amixer side effects)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'services' / 'nuxel-sound'))

from nuxel_analogue_audio import jack_state, HEADPHONE_ROUTE, SPEAKER_ROUTE, CodecRoute


def test_jack_state_parses_extcon(tmp_path, monkeypatch):
    node = tmp_path / 'sys' / 'class' / 'extcon' / 'extcon1'
    node.mkdir(parents=True)
    (node / 'name').write_text('madera-extcon')
    (node / 'state').write_text('MECHANICAL=1\nMICROPHONE=0\nHEADPHONE=1\n')
    doc = jack_state(root=str(tmp_path))
    assert doc['accessory_type'] == 'headphones_without_microphone'
    assert doc['headset_microphone_available'] is False


def test_routes_idempotent():
    c = CodecRoute()
    assert c.applied is None
    # apply(False) on fresh instance must not enable speaker (fail-closed boot).
    assert c.apply(False) is None
    assert c.applied is None


def test_route_controls_present():
    names = [n for n, _ in HEADPHONE_ROUTE]
    assert 'HPOUT2 Digital Switch' in names
    assert 'ABOX SPKAMP_EN' in names
    names_spk = [n for n, _ in SPEAKER_ROUTE]
    assert 'ABOX SPKAMP_EN' in names_spk
