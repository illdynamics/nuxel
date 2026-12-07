"""Headless tests for PlaybackEngine sink lifecycle (no playback needed)."""
import unittest

try:
    import gi
    gi.require_version("Gst", "1.0")
    from gi.repository import Gst
    Gst.init(None)
    HAVE_GST = True
except Exception:  # pragma: no cover - CI without GStreamer
    HAVE_GST = False


class FakePlayer:
    """Records sink/state operations like a playbin would receive them."""

    def __init__(self):
        self.ops = []
        self.props = {}

    def set_state(self, state):
        self.ops.append(("state", state))

    def set_property(self, name, value):
        self.ops.append(("sink" if name == "audio-sink" else name, value))
        self.props[name] = value

    def get_property(self, name):
        return self.props.get(name)

    def get_bus(self):
        return None


@unittest.skipUnless(HAVE_GST, "GStreamer element factories unavailable")
class SinkLifecycleTest(unittest.TestCase):
    def setUp(self):
        from nuxel_bookplayer.engine import PlaybackEngine, AudioSettings
        self.engine = PlaybackEngine.__new__(PlaybackEngine)
        self.engine.Gst = Gst
        self.engine.settings = AudioSettings()
        self.engine._dsp_attached = False
        self.engine._audio_bin = None
        self.engine._pipe_debug = False
        self.engine.player = FakePlayer()

    def test_first_load_attaches_dsp_before_uri(self):
        self.engine._prepare_sink()
        self.assertTrue(self.engine._dsp_attached)
        self.assertIsNotNone(self.engine.dsp_bin)
        self.assertIs(self.engine.player.get_property("audio-sink"), self.engine.dsp_bin)

    def test_pipewiresink_preferred_when_available(self):
        self.engine._prepare_sink()
        have = Gst.ElementFactory.find("pipewiresink") is not None
        expected = "pipewiresink" if have else (
            "pulsesink" if Gst.ElementFactory.find("pulsesink") is not None
            else "autoaudiosink")
        self.assertEqual(self.engine._sink_factory, expected)

    def test_fallback_uses_plain_sink(self):
        self.engine.use_plain_sink()
        self.assertFalse(self.engine._dsp_attached)
        self.assertIsNone(self.engine.player.get_property("audio-sink"))

    def test_rebuild_does_not_reapply_to_live_player(self):
        """rebuild_dsp must not set audio-sink on a live pipeline."""
        self.engine.rebuild_dsp(self.engine.settings)
        self.assertFalse(any(op[0] == "sink" for op in self.engine.player.ops))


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
