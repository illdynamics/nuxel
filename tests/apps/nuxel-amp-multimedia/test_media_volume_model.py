"""APP-AMP-MULTIMEDIA-07: the >100% gain model must be safe and non-distorting.

Pinned properties (rev 2 - sink-volume boost):
  * one gain stage only (the PipeWire sink volume carries 0-250%),
  * <=100% is the codec path with software gain exactly 1.0 (bit-transparent),
  * >100% is the digital path: sink volume = percent/100 (up to 2.5),
  * no separate software/DSP gain, so nothing is ever amplified twice,
  * the codec's proven unity value is never pushed past by this feature.
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "services/nuxel-sound"))

import media_volume_model as m  # noqa: E402


def test_limits_and_steps():
    assert m.MAX_VOLUME == 250 and m.NORMAL_MAX == 100 and m.STEP == 5


def test_normalise_rejects_junk_and_clamps():
    assert m.normalize("105") == 105
    assert m.normalize(" 105% ") == 105
    assert m.normalize(True) is None
    assert m.normalize(float("nan")) is None
    assert m.normalize(float("inf")) is None
    assert m.normalize("loud") is None
    assert m.normalize(-5) == 0
    assert m.normalize(10_000) == 250


def test_codec_path_is_bit_transparent():
    for pct in (0, 1, 30, 50, 95, 100):
        s = m.split(pct, authorized=True)
        assert s["class"] == "codec", s
        assert s["app_gain"] == 1.0, s
        assert s["sink_gain"] == pct / 100.0, s
        assert s["limiter"] is False, s


def test_digital_path_is_single_stage_and_limited():
    for pct in (105, 110, 150, 195, 200, 250):
        s = m.split(pct, authorized=True)
        assert s["class"] == "digital", s
        assert s["sink_gain"] == pct / 100.0, s   # the sink carries the whole boost
        assert s["app_gain"] == 1.0, s            # no separate software gain
        assert s["total_gain"] == s["sink_gain"] * s["app_gain"]
        assert abs(s["total_gain"] - pct / 100.0) < 1e-12
        assert s["limiter"] is False, s           # sink volume needs no limiter


def test_no_double_amplification_anywhere():
    for pct in range(0, 251, 5):
        s = m.split(pct, authorized=True)
        assert math.isclose(s["sink_gain"] * s["app_gain"], pct / 100.0, rel_tol=1e-12)


def test_boost_is_capped_at_plus_8_db():
    s = m.split(250, True)
    assert abs(s["gain_db"] - 20 * math.log10(2.5)) < 1e-9
    assert 7.95 <= s["gain_db"] <= 7.96


def test_consent_gates_the_band():
    assert m.split(200, authorized=False)["effective"] == 100
    assert m.split(105, authorized=False)["class"] == "codec"


def test_authorizes_only_real_requests():
    assert m.authorizes_boost(105) is True
    assert m.authorizes_boost(100) is False
    assert m.authorizes_boost(True) is False
    assert m.authorizes_boost("nope") is False


def test_codec_amp_never_exceeds_proven_unity():
    assert m.codec_amp_value(m.EVIDENCE_CODEC_UNITY, 100) == m.EVIDENCE_CODEC_UNITY
    assert m.codec_amp_value(m.EVIDENCE_CODEC_UNITY, 95) == 11
    assert m.codec_amp_value(m.EVIDENCE_CODEC_UNITY, 50) == 6
    assert m.codec_amp_value(m.EVIDENCE_CODEC_UNITY, 0) == 0
    # the boost path must not move the codec at all
    assert m.codec_amp_value(m.EVIDENCE_CODEC_UNITY, 120) is None
    assert m.EVIDENCE_CODEC_SILENT > m.EVIDENCE_CODEC_UNITY
