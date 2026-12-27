"""Mobile layout regressions (no display needed).

On the S10+ the GTK logical panel is 360 dp wide.  The 1.0.1 window could not
shrink below 617 dp because:
  * an Adw.HeaderBar measured its packed button cluster into the minimum,
  * Gtk.MenuButton templates (popover menus) were measured into the minimum,
  * label buttons (filter tabs, seek-mode switch) reported their natural text
    width (e.g. "STARTED" ~= 109 dp) as a minimum,
  * Gtk.ProgressBar text imposed a 152 dp minimum.
These are static-source checks so they run in CI without GTK.
"""
import ast
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "nuxel_bookplayer"


def source(name):
    return (SRC / name).read_text(encoding="utf-8")


class HeaderAndMenuTest(unittest.TestCase):
    def test_menu_buttons_use_explicit_popovers(self):
        for name in ("ui/main_window.py", "ui/library_pane.py", "ui/player_pane.py"):
            src = source(name)
            self.assertNotIn(".set_menu_model(", src, f"{name}: menu model widens the minimum")

    def test_phone_header_keeps_no_packed_button_cluster(self):
        src = source("ui/main_window.py")
        tree = ast.parse(src)
        fn = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "_build_phone_header")
        body = ast.get_source_segment(src, fn)
        self.assertNotIn("hb.pack_start(", body)
        self.assertNotIn("hb.pack_end(", body)

    def test_wide_layout_is_built_lazily(self):
        src = source("ui/main_window.py")
        self.assertIn("def _build_wide_shell", src)
        tree = ast.parse(src)
        build_ui = next(n for n in ast.walk(tree)
                        if isinstance(n, ast.FunctionDef) and n.name == "_build_ui")
        body = ast.get_source_segment(src, build_ui)
        self.assertNotIn("Adw.HeaderBar()\n        self.wide_header", body)
        self.assertIn("self.wide_box = None", body)


class ShrinkableRowsTest(unittest.TestCase):
    def test_progress_bars_have_no_intrinsic_width(self):
        src = source("ui/widgets.py")
        self.assertIn("def shrinkbar(bar)", src)
        tree = ast.parse(src)
        fn = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "shrinkbar")
        body = ast.get_source_segment(src, fn)
        self.assertIn("set_show_text(False)", body)
        self.assertIn("set_size_request(0, -1)", body)

    def test_tabs_and_seek_modes_use_fixed_overlays(self):
        lib = source("ui/library_pane.py")
        self.assertIn("Gtk.Fixed()", lib)
        self.assertIn("_layout_tabs", lib)
        ply = source("ui/player_pane.py")
        self.assertIn("_layout_mode_row", ply)
        # Slim 28 dp seek-mode strip (the 40 dp row wasted vertical space on
        # the 360 dp phone) still laid out from the real overlay width.
        self.assertIn("set_size_request(seg - 4, 26)", ply)

    def test_titles_are_shaped_to_available_space(self):
        ply = source("ui/player_pane.py")
        self.assertIn("self.title_label.set_width_chars(1)", ply)
        self.assertIn("self.chapter_label.set_width_chars(1)", ply)
        wid = source("ui/widgets.py")
        self.assertIn("title.set_max_width_chars(1)", wid)


class MobileSizingTest(unittest.TestCase):
    def test_phone_pins_the_panel_size(self):
        src = source("application.py")
        self.assertIn("def _pin_mobile_size", src)
        tree = ast.parse(src)
        fn = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "_pin_mobile_size")
        body = ast.get_source_segment(src, fn)
        self.assertIn("set_size_request(w, h)", body)

    def test_bottom_navigation_and_pinned_transport(self):
        src = source("ui/main_window.py")
        self.assertIn("nbp-mobile-nav", src)
        ply = source("ui/player_pane.py")
        self.assertIn("transport_dock", ply)


if __name__ == "__main__":
    unittest.main()
