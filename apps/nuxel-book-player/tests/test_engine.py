"""Headless tests for PlaybackEngine (manual uridecodebin pipeline)."""
import unittest

try:
    import gi
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst
    Gst.init(None)
    HAVE_GST = True
except Exception:  # pragma: no cover - CI without GStreamer
    HAVE_GST = False


@unittest.skipUnless(HAVE_GST, "GStreamer element factories unavailable")
class SinkSelectionTest(unittest.TestCase):
    """The engine must prefer the native pipewiresink (the only sink verified
    to drive the RDMA1 speaker on the S10+)."""

    def test_pipewiresink_preferred(self):
        from nuxel_bookplayer.engine import PlaybackEngine, AudioSettings
        e = PlaybackEngine.__new__(PlaybackEngine)
        e.Gst = Gst
        e.settings = AudioSettings()
        e.volume_scale = 1.0
        sink = e._make_sink("pipewire:")
        if Gst.ElementFactory.find("pipewiresink") is not None:
            self.assertEqual(e._sink_factory, "pipewiresink")
        # sink must be a usable element
        self.assertIsNotNone(sink)


class ManualPositionTest(unittest.TestCase):
    """Position must advance from monotonic time because pipewiresink does not
    propagate a clock (GStreamer query_position stays 0)."""

    def test_manual_position_advances_while_playing(self):
        import time
        from nuxel_bookplayer.engine import PlaybackEngine, AudioSettings
        e = PlaybackEngine.__new__(PlaybackEngine)
        e.settings = AudioSettings(speed=1.0)
        e._pos_base_ns = 0
        e._play_mono = time.monotonic()
        time.sleep(0.15)
        pos = e._manual_position_ns()
        self.assertGreater(pos, 0)  # advanced > 0 ns

    def test_manual_position_frozen_when_paused(self):
        import time
        from nuxel_bookplayer.engine import PlaybackEngine, AudioSettings
        e = PlaybackEngine.__new__(PlaybackEngine)
        e.settings = AudioSettings(speed=1.0)
        e._pos_base_ns = 5_000_000_000
        e._play_mono = None
        self.assertEqual(e._manual_position_ns(), 5_000_000_000)


class DeferredSwitchTest(unittest.TestCase):
    def test_marker_roundtrip(self):
        import os
        import tempfile
        from nuxel_bookplayer.engine import PlaybackEngine
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("NUXEL_BOOKPLAYER_AUDIO_MODE")
            os.environ["NUXEL_BOOKPLAYER_AUDIO_MODE"] = os.path.join(tmp, "mode")
            try:
                e = PlaybackEngine.__new__(PlaybackEngine)
                e._mark_deferred_switch(True)
                self.assertTrue(PlaybackEngine._deferred_switch_requested())
                e._mark_deferred_switch(False)
                self.assertFalse(PlaybackEngine._deferred_switch_requested())
            finally:
                if old is None:
                    os.environ.pop("NUXEL_BOOKPLAYER_AUDIO_MODE", None)
                else:
                    os.environ["NUXEL_BOOKPLAYER_AUDIO_MODE"] = old


if __name__ == "__main__":
    unittest.main()
