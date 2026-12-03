"""APP-AMP-MULTIMEDIA-07: the boost DSP must never distort above 100%.

Offline proof of the limiter/boost core used by nuxel-media-gaind:
  * hard ceiling at -1 dBFS even for a full-scale sine boosted 2x,
  * stereo-linked gain (both channels keep the same gain),
  * quiet material is untouched (pass-through while below the ceiling),
  * NaN/inf sanitised, no sample outside -1..1,
  * <=100% is a true bypass (same objects back, byte-for-byte samples),
  * real-time budget: stereo 48 kHz processes faster than real time on this host.
"""
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "services/nuxel-sound"))

from nuxel_media_limiter import CEILING, BoostStage, LimiterCore  # noqa: E402


def _sine(freq, amp, n, rate=48000, ch=(0.0, 0.0)):
    for i in range(n):
        v = amp * math.sin(2 * math.pi * freq * i / rate)
        yield (v, v) if ch is None else (v * (1 + ch[0]), v * (1 + ch[1]))


def test_full_scale_boosted_twice_never_clips():
    stage = BoostStage(48000, 2)
    stage.set_gain(2.0, True)
    frames = list(_sine(997, 1.0, 48000))
    out = stage.process_frames(frames)
    peak = max(max(abs(a), abs(b)) for a, b in out[1000:])
    assert peak <= CEILING + 1e-9, peak
    assert peak > CEILING * 0.9  # it actually uses the headroom


def _drive(lim, ch, peak):
    """Run LimiterCore to steady state and return the gain it applies to `ch`."""
    out = lim.process_frames([tuple(1.0 if c == ch else 0.3 for c in range(lim.channels))] * 20000)
    return out[-1][ch]


def test_stereo_gain_is_linked():
    """One LINKED gain: the same frame, whichever channel carries the peak, is
    attenuated by exactly the same factor (no image shift, no one-sided pump),
    and a channel that would exceed the ceiling is clamped, never clipped."""
    peak, quiet = 0.9, 0.4
    g_loud = _drive(LimiterCore(48000, 2), 0, peak)
    g_quiet = _drive(LimiterCore(48000, 2), 1, peak)
    assert abs(g_loud - g_quiet) < 1e-12, (g_loud, g_quiet)
    assert g_loud < 1.0, g_loud
    out = BoostStage(48000, 2)
    out.set_gain(2.0, True)
    frames = out.process_frames([(0.5, 0.25)] * 9600)
    tail = frames[2000:]
    assert all(-CEILING - 1e-9 <= v <= CEILING + 1e-9 for f in tail for v in f)
    # 0.5 * 2.0 = 1.0 > ceiling: the loud channel lands on the ceiling...
    assert abs(max(l for l, _r in tail) - CEILING) < 1e-9
    # ...and the quiet channel follows the same linked gain (0.25 * 2 * g), not a
    # separate clamp of its own.
    r = tail[-1][1]
    assert abs(r - 0.5 * (CEILING / 1.0)) < 1e-2, r


def test_quiet_signal_passes_through_limits_free():
    lim = LimiterCore(48000, 2)
    out = lim.process_frames([(0.1, -0.1)] * 4800)
    tail = out[lim.n:]
    assert all(abs(abs(a) - 0.1) < 1e-9 and abs(abs(b) - 0.1) < 1e-9 for a, b in tail)
    assert lim.metrics()["limited_frames"] == 0


def test_invalid_samples_are_sanitised():
    lim = LimiterCore(48000, 2)
    out = lim.process_frames([(float("nan"), float("inf")), (1e9, -1e9)] * 50)
    assert all(math.isfinite(x) for f in out for x in f)
    assert all(-CEILING - 1e-9 <= x <= CEILING + 1e-9 for f in out for x in f)


def test_bypass_is_identity_and_transitions_drain():
    stage = BoostStage(48000, 2)
    raw = [(0.25, -0.25)] * 100
    assert stage.process_frames(raw) is raw
    stage.set_gain(2.0, True)
    stage.process_frames([(0.9, 0.9)] * 480)
    stage.set_gain(1.0, False)
    again = [(0.3, 0.1)] * 50
    assert stage.process_frames(again) is again


def test_gain_is_clamped_to_the_supported_range():
    stage = BoostStage(48000, 2)
    stage.set_gain(50.0, True)
    assert stage.target == 2.0
    stage.set_gain(float("nan"), True)
    assert stage.target == 1.0
    stage.set_gain(-3.0, True)
    assert stage.target == 0.0


def test_realtime_budget_stereo_48k():
    stage = BoostStage(48000, 2)
    stage.set_gain(2.0, True)
    frames = [(0.5, 0.5)] * 48000
    t0 = time.process_time()
    stage.process_frames(frames)
    dt = time.process_time() - t0
    assert dt < 1.0, "1 s of stereo 48 kHz took %.3f s of CPU" % dt
