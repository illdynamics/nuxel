"""Unit tests for madera-extcon accessory classification."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'services' / 'nuxel-sound'))

from nuxel_audio_outputs import parse_jack_state, _read_extcon_jack


def test_headphones_without_microphone():
    doc = parse_jack_state("MECHANICAL=1\nMICROPHONE=0\nHEADPHONE=1\n")
    assert doc["accessory_type"] == "headphones_without_microphone"
    assert doc["available"] is True
    assert doc["jack_inserted"] is True
    assert doc["headphone_available"] is True
    assert doc["headset_microphone_available"] is False


def test_headset_with_microphone():
    doc = parse_jack_state("MECHANICAL=1\nMICROPHONE=1\nHEADPHONE=1\n")
    assert doc["accessory_type"] == "headset_with_microphone"
    assert doc["headset_microphone_available"] is True


def test_none():
    doc = parse_jack_state("MECHANICAL=0\nMICROPHONE=0\nHEADPHONE=0\n")
    assert doc["accessory_type"] == "none"
    assert doc["available"] is False


def test_unavailable():
    doc = parse_jack_state(None)
    assert doc["accessory_type"] == "unknown"
    assert doc["available"] is False
    assert doc.get("reason") == "jack state is unavailable"


def test_partial_unknown():
    # Mechanical present but no headphone flag => unknown, not falsely headphone.
    doc = parse_jack_state("MECHANICAL=1\nMICROPHONE=0\nHEADPHONE=0\n")
    assert doc["accessory_type"] == "unknown"
    assert doc["available"] is False
