"""Mobile layout regressions for Nuxel Amp (static-source checks, no GTK).

The live S10+ logical viewport is 360 dp wide (720x1520 physical at scale 2).
The Amp window previously defaulted to 550x820 (desktop sizing), which overflowed
the phone panel and clipped the transport/options rows.  These checks pin the
source so a desktop-sized default or a monolinear options row cannot regress.
"""
import ast
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "nuxelamp" / "app.py"
if not SRC.is_file():
    # On-device sync of the worktree only copies the package; fall back to the
    # package that is importable from PYTHONPATH.
    import nuxelamp
    SRC = Path(nuxelamp.__file__).resolve().parent / "app.py"


def source():
    return SRC.read_text(encoding="utf-8")


class MobileWindowSizeTest(unittest.TestCase):
    def test_default_size_fits_phone_viewport(self):
        src = source()
        tree = ast.parse(src)
        fn = next(n for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name == "build")
        body = ast.get_source_segment(src, fn)
        # Must not default wider than the 360 dp panel.
        self.assertNotIn("set_default_size(550", body)
        self.assertIn("set_default_size(360,760)", body)

    def test_options_use_wrapping_flow(self):
        # A single horizontal box clipped SHUFFLE/REPEAT/EQ/MENU/VIS off-screen.
        src = source()
        # The options container must be a FlowBox (wrapping), not a plain box().
        self.assertIn("opts=Gtk.FlowBox()", src)

    def test_sliders_never_underflow(self):
        # The seek/volume/balance sliders must carry an explicit 1 px floor so
        # GTK never measures a negative minimum width on a 360 dp window.
        src = source()
        self.assertIn('self.seekbar.set_size_request(1,-1)', src)
        self.assertIn('self.vol.set_size_request(1,-1)', src)
        self.assertIn('self.balance.set_size_request(1,-1)', src)


if __name__ == "__main__":
    unittest.main()
