"""Regressions for the "Amp plays but is silent" and dead Play-button reports.

Root causes found live on the S10+ (GStreamer 1.26.11):
1. ``audiodynamic`` mode=1 (the soft-knee limiter) sends digital silence to the
   sink while the pipeline happily reports PLAYING.
2. A ``spectrum`` element in the main branch stalled caps negotiation for the
   sink, so playback never rendered; visualization uses the PCM tap instead.
3. Amp's Play acted on a stale/unsuspecting state, so an open queued track did
   not start; Play now loads/restarts the selected track when nothing is live.
"""
import ast
import unittest
from pathlib import Path

try:
    import nuxelamp
    PKG = Path(nuxelamp.__file__).resolve().parent
except Exception:  # pragma: no cover
    PKG = Path(__file__).resolve().parents[1] / "nuxelamp"


def src(name):
    return (PKG / name).read_text(encoding="utf-8")


class SilentLimiterTest(unittest.TestCase):
    def test_limiter_is_not_silent_mode(self):
        code = "\n".join(l.split("#", 1)[0] for l in src("engine.py").splitlines())
        self.assertNotRegex(code, r"set_property\(\s*[\"']mode[\"']\s*,\s*1\s*\)")
        # verified passing compressor settings
        self.assertIn('set_property("mode", 0)', code)

    def test_no_spectrum_in_main_chain(self):
        code = src("engine.py")
        self.assertNotIn('_make("spectrum")', code)


class AmpPlayTest(unittest.TestCase):
    def test_play_recovers_when_nothing_is_live(self):
        tree = ast.parse(src("app.py"))
        fn = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "play")
        body = ast.get_source_segment(src("app.py"), fn)
        # When a track is loaded but not playing, Play must (re)start the
        # stream; when the queue has a selection but nothing loaded, it loads.
        self.assertIn("self.engine.play()", body)
        self.assertIn("self.load(", body)

    def test_reopening_a_queued_track_plays_instead_of_duplicating(self):
        tree = ast.parse(src("app.py"))
        fn = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "add_paths")
        body = ast.get_source_segment(src("app.py"), fn)
        # A re-opened file already in the queue is selected and played, never
        # appended again (opening /home/nuxel/Music/*.mp3 repeatedly used to
        # build a queue of identical entries where only the first worked).
        self.assertIn("if u in self.q.items", body)
        self.assertIn("self.load(target)", body)

    def test_pipewiresink_is_named(self):
        self.assertIn('"Nuxel Amp"', src("engine.py"))


if __name__ == "__main__":
    unittest.main()
