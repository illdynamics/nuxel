"""Unit tests for analogue endpoint classification + output priority."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'services' / 'nuxel-sound'))

from nuxel_audio_outputs import (
    classify_sink, stable_id_for, endpoint_from_sink, choose_output,
    KIND_SPEAKER, KIND_ANALOGUE, KIND_USB, KIND_HDMI,
    SPEAKER_ID, ANALOGUE_ID, SPEAKER_SINK,
)


def _sink(name=SPEAKER_SINK, kind=KIND_SPEAKER):
    return {"name": name, "description": "S10+ speaker", "state": "RUNNING",
            "volume": {}, "mute": False, "properties": {}}


def test_classify_speaker_vs_analogue():
    assert classify_sink(_sink(), headphones_plugged=False) == KIND_SPEAKER
    assert classify_sink(_sink(), headphones_plugged=True) == KIND_ANALOGUE


def test_stable_id_switches():
    assert stable_id_for(_sink(), headphones_plugged=False) == SPEAKER_ID
    assert stable_id_for(_sink(), headphones_plugged=True) == ANALOGUE_ID


def test_analogue_preferred_over_speaker():
    endpoints = [
        endpoint_from_sink(_sink(), None, None, headphones_plugged=True, jack_accessory="headphones_without_microphone"),
        endpoint_from_sink(_sink(), None, None, headphones_plugged=False),
    ]
    # speaker endpoint (second) filtered by dedup not applied here; both present.
    speakers = [e for e in endpoints if e["kind"] == KIND_SPEAKER]
    analogues = [e for e in endpoints if e["kind"] == KIND_ANALOGUE]
    assert len(analogues) == 1 and analogues[0]["description"] == "3.5 mm headphones"
    r = choose_output(endpoints, "automatic", None, SPEAKER_ID)
    assert r["reason_code"] == "automatic-analogue"


def test_usb_beats_analogue():
    usb = {"stable_id": "pipewire:alsa_output.usb-Earphones-0", "id": "x",
           "kind": KIND_USB, "description": "USB-C earphones", "available": True}
    analogue = {"stable_id": ANALOGUE_ID, "id": ANALOGUE_ID, "kind": KIND_ANALOGUE,
                "description": "3.5 mm headphones", "available": True}
    r = choose_output([analogue, usb], "automatic", None, SPEAKER_ID)
    assert r["reason_code"] == "automatic-usb"
