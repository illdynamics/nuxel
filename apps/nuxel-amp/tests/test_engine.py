"""Regression tests for the Nuxel Amp engine (headless, no GStreamer required
for the pure-logic checks; GStreamer checks guarded)."""
import unittest

try:
    import gi
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst
    Gst.init(None)
    HAVE_GST = True
except Exception:
    HAVE_GST = False


class LimiterSelectionTest(unittest.TestCase):
    """The native audiodynamic limiter must be the default on Linux; the custom
    amp_limiter fails BaseTransform caps negotiation for 44.1 kHz F32LE and was
    the 'Internal data stream error' root cause."""

    def test_default_limiter_is_audiodynamic(self):
        import nuxelamp.engine as eng
        # force the module to load without the env override
        import os
        os.environ.pop("NUXEL_AMP_USE_PY_LIMITER", None)
        # Reload to clear any cached state
        import importlib
        importlib.reload(eng)
        self.assertEqual(eng.LIMITER_ELEMENT, "audiodynamic")

    def test_py_limiter_only_with_env(self):
        import os
        os.environ["NUXEL_AMP_USE_PY_LIMITER"] = "1"
        import nuxelamp.engine as eng
        import importlib
        importlib.reload(eng)
        try:
            self.assertEqual(eng.LIMITER_ELEMENT, "amp_limiter")
        finally:
            os.environ.pop("NUXEL_AMP_USE_PY_LIMITER", None)


class VolumeSplitTest(unittest.TestCase):
    def test_split_saturates_at_100(self):
        from nuxelamp.engine import Engine
        normal, boost = Engine.split(250)
        self.assertEqual(normal, 1.0)
        self.assertEqual(boost, 1.0)

    def test_split_below_100(self):
        from nuxelamp.engine import Engine
        normal, boost = Engine.split(80)
        self.assertAlmostEqual(normal, 0.8)
        self.assertEqual(boost, 1.0)


if __name__ == "__main__":
    unittest.main()
