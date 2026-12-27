"""Regressions for the "plays but is silent" and "launch hangs" failures.

Two independent defects produced a Book Player that looked healthy (MPRIS
PLAYING, position advancing) while the speaker got nothing, and a launch that
produced no window:

1. ``audiodynamic`` mode 1 (the soft-knee "limiter") outputs digital silence on
   the S10+ GStreamer 1.26 image.  Both engines fed every stream through it.
2. The single-instance control D-Bus name was owned *after* ``GApplication.run``
   started, so ``startup()`` registered an application whose loop was not yet
   running; ``run()`` then saw an already-started app and returned without ever
   activating (the reported "Book Player hangs"/"nothing happens").
"""
import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "nuxel_bookplayer"


def source(*parts):
    return SRC.joinpath(*parts).read_text(encoding="utf-8")


class SilentLimiterRegressionTest(unittest.TestCase):
    def test_book_player_limiter_is_not_silent_mode(self):
        src = source("engine.py")
        # mode=1 is the measured-silent setting; it must never be requested.
        code = "\n".join(line.split("#", 1)[0] for line in src.splitlines())
        # Only actual property assignments count (docstrings explain mode=1).
        self.assertNotRegex(code, r"['\"]mode['\"]\s*:\s*1\b")
        self.assertNotRegex(code, r'audiodynamic\([^)]*mode=1')
        # The verified passing compressor settings are pinned.
        self.assertIn('LIMITER_PROPS = {"mode": 0, "characteristics": 1, '
                      '"ratio": 4.0, "threshold": 0.30}', src)


class SinkRegressionTest(unittest.TestCase):
    def test_pipewiresink_is_created_with_client_name(self):
        src = source("engine.py")
        # Identifiable stream (lockscreen selection) named for the app.
        self.assertIn('"Nuxel Book Player"', src)

    def test_sink_creation_is_centralised(self):
        src = source("engine.py")
        tree = ast.parse(src)
        fn = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "_make_sink")
        body = ast.get_source_segment(src, fn)
        self.assertIn("pipewiresink", body)
        self.assertIn("self._sink_factory", body)


class PopoverParentingRegressionTest(unittest.TestCase):
    """Gtk.PopoverMenu already has a parent once attached; a manual
    ``set_parent()`` raises Gtk criticals (and 'Child name not found'
    warnings) that aborted layout during construction."""

    def test_no_manual_popover_parenting(self):
        for rel in ("ui/main_window.py", "ui/library_pane.py",
                    "ui/player_pane.py", "ui/widgets.py"):
            src = source(*rel.split("/"))
            for line in src.splitlines():
                stripped = line.strip()
                # The only allowed parenting is an explicit popup anchored to a
                # widget (not a popover created for a MenuButton, whose parent
                # relationship already exists via set_popover()).
                if ".set_parent(" in stripped and "pop" in stripped.lower() \
                        and "anchor" not in stripped:
                    self.fail("%s manually parents a popover: %s" % (rel, stripped))


class StartupPrimaryNameTest(unittest.TestCase):
    """`run()` must already own the control name when `app.run()` is entered:
    that is what makes startup() register a *running* application."""

    def test_control_name_acquired_before_run(self):
        src = source("single_instance.py")
        tree = ast.parse(src)
        fn = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "run")
        body = ast.get_source_segment(src, fn)
        # Locate the real statements (the docstring mentions app.run() too).
        lines = [l.strip() for l in body.splitlines()]
        server_i = next(i for i, l in enumerate(lines) if l.startswith("server = ControlServer("))
        run_i = next(i for i, l in enumerate(lines) if l.startswith("rc = app.run("))
        self.assertLess(server_i, run_i)

    def test_control_export_waits_for_registration(self):
        src = source("single_instance.py")
        self.assertIn("get_is_registered()", src)

    def test_startup_signal_does_not_pre_register(self):
        src = source("application.py")
        tree = ast.parse(src)
        fn = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "_on_startup_signal")
        body = ast.get_source_segment(src, fn)
        self.assertNotIn("self.register(None)", body)

    def test_forwarded_command_never_raises_synchronously(self):
        src = source("application.py")
        tree = ast.parse(src)
        fn = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "handle_forwarded_command")
        body = ast.get_source_segment(src, fn)
        # presentation + action dispatch are marshalled to the main loop: the
        # raise happens inside the dispatcher passed to GLib.idle_add(...).
        self.assertIn("def apply():", body)
        apply_body = body[body.index("def apply():"):body.index("GLib.idle_add(apply)")]
        self.assertIn("self._raise()", apply_body)
        self.assertNotIn("self._raise()", body[:body.index("def apply():")])


class MobileLayoutRegressionTest(unittest.TestCase):
    def test_transport_dock_pinned_on_construction(self):
        src = source("ui/player_pane.py")
        tree = ast.parse(src)
        fn = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "__init__")
        body = ast.get_source_segment(src, fn)
        self.assertIn('self.set_view("phone")', body)

    def test_transport_is_touch_sized(self):
        src = source("ui/player_pane.py")
        for size in ('self.btn_prev_chapter.set_size_request(48, 48)',
                     'self.btn_back.set_size_request(52, 48)',
                     'self.play_button.set_size_request(64, 64)',
                     'self.btn_fwd.set_size_request(52, 48)',
                     'self.btn_next_chapter.set_size_request(48, 48)'):
            self.assertIn(size, src)

    def test_cover_is_capped_for_short_phones(self):
        src = source("ui/player_pane.py")
        # Cover height is derived from the real width and capped so the
        # transport + seek always remain on screen.
        self.assertRegex(src, r"min\(2\d\d, int\(\(width - 24\) \* 3 / 4\)\)")

    def test_library_set_view_is_not_clobbered_with_layout_names(self):
        src = source("ui/main_window.py")
        # LibraryPane.set_view() selects list/grid; passing "phone"/"desktop"
        # replaced the saved library view.
        self.assertNotIn('self.library_pane.set_view("phone")', src)
        self.assertNotIn('self.library_pane.set_view("desktop")', src)


if __name__ == "__main__":
    unittest.main()
