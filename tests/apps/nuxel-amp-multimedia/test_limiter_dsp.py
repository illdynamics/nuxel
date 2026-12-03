"""Offline DSP validation for the boost limiter (no audio is played)."""
import importlib.util
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def load_limiter():
    sys.path.insert(0, str(ROOT / 'apps/nuxel-amp'))
    spec = importlib.util.spec_from_file_location(
        'amp_limiter_test', ROOT / 'apps/nuxel-amp/nuxelamp/limiter.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class LimiterTests(unittest.TestCase):
    RATE = 48000

    def setUp(self):
        self.L = load_limiter()

    def peak(self, xs):
        return max((abs(x) for x in xs), default=0.0)

    def test_unity_when_signal_below_ceiling(self):
        src = [0.5 * math.sin(2 * math.pi * 440 * i / self.RATE) for i in range(self.RATE)]
        out, m = self.L.LimiterCore(self.RATE, 1).process(list(src))
        self.assertEqual(m['limited_frames'], 0)
        # gain_min stays 1.0, so output equals input (within delay shift)
        self.assertAlmostEqual(m['gain_min'], 1.0, places=6)
        self.assertLessEqual(self.peak(out), self.L.CEILING + 1e-9)

    def test_two_times_gain_respects_ceiling(self):
        src = []
        for i in range(self.RATE):
            x = 0.5 * math.sin(2 * math.pi * 1000 * i / self.RATE) * 2.0
            src += [x, x * 0.7]
        out, m = self.L.LimiterCore(self.RATE, 2).process(list(src))
        self.assertLessEqual(self.peak(out), self.L.CEILING + 1e-9)
        self.assertGreater(m['limited_frames'], 0)

    def test_ceiling_is_minus_1_dbfs(self):
        self.assertAlmostEqual(20 * math.log10(self.L.CEILING), -1.0, places=6)

    def test_lookahead_latency_bounded(self):
        core = self.L.LimiterCore(self.RATE, 2)
        _, m = core.process([0.0] * 10)
        # 2 ms of look-ahead @ 48 kHz = 96 frames (<= ~2.0 ms)
        self.assertEqual(m['latency_frames'], 96)

    def test_stereo_linked_keeps_ratio(self):
        src = []
        for i in range(self.RATE // 10):
            x = 0.9 * math.sin(2 * math.pi * 300 * i / self.RATE) * 2.0
            src += [x, x * 0.5]
        out, _ = self.L.LimiterCore(self.RATE, 2).process(list(src))
        for k in range(100, len(out) - 2, 2):
            if abs(out[k + 1]) > 1e-4 and abs(out[k]) > 1e-4:
                self.assertAlmostEqual(out[k] / out[k + 1], 2.0, places=3)
                break

    def test_invalid_samples_are_sanitized(self):
        bad = [float('nan'), float('inf'), -float('inf'), 1e9, -1e9] * 50
        out, _ = self.L.LimiterCore(self.RATE, 1).process(list(bad))
        self.assertTrue(all(math.isfinite(x) for x in out))
        self.assertLessEqual(self.peak(out), self.L.CEILING + 1e-9)

    def test_isolated_full_scale_transient(self):
        quiet = [0.0] * (self.RATE // 10)
        quiet[self.RATE // 20] = 0.999
        quiet[self.RATE // 20 + 1] = -0.999
        out, _ = self.L.LimiterCore(self.RATE, 1).process(quiet)
        self.assertLessEqual(self.peak(out), self.L.CEILING + 1e-9)

    def test_no_processing_at_and_below_100_percent_source(self):
        # A 0.891 (-1 dBFS) sine at unity gain should not be limited.
        src = [0.89 * math.sin(2 * math.pi * 500 * i / self.RATE) for i in range(self.RATE)]
        _, m = self.L.LimiterCore(self.RATE, 1).process(list(src))
        self.assertEqual(m['limited_frames'], 0)

    def test_deterministic(self):
        src = [0.3 * math.sin(2 * math.pi * 220 * i / self.RATE) for i in range(5000)]
        a, _ = self.L.LimiterCore(self.RATE, 1).process(list(src))
        b, _ = self.L.LimiterCore(self.RATE, 1).process(list(src))
        self.assertEqual(a, b)


class GainStageSourceTests(unittest.TestCase):
    def test_single_boost_stage_and_no_audiodynamic_expander(self):
        src = (ROOT / 'apps/nuxel-amp/nuxelamp/engine.py').read_text()
        self.assertIn('amp_limiter', src)
        self.assertIn('def logical_volume', src)
        self.assertNotIn('mode", 0)', src)  # never the expander as the "limiter"
        self.assertLessEqual(src.count('percent/100.0'), 2)
        self.assertNotIn('self.boost.set_property("volume",self._boost)\n        self.player.set_property("volume",self._normal)\n        self.boost', src)


if __name__ == '__main__':
    unittest.main()
