"""Jack pause/resume contract (APP-AMP-MULTIMEDIA-07).

The shipped 0.3.0 RPM predated jackwatch.py, so removing the 3.5 mm plug did
not pause the player.  These checks pin the state machine and the wiring:
unplug pauses only a streaming player, re-plug resumes only after a jack-caused
pause, and the resumed stream re-asserts the canonical sink level.
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
APP = ROOT / "apps/nuxel-amp/nuxelamp/app.py"
JW = ROOT / "apps/nuxel-amp/nuxelamp/jackwatch.py"
MV = ROOT / "apps/nuxel-amp/nuxelamp/media_volume.py"


def _jack_state():
    src = APP.read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "jack_state":
            lines = src.splitlines()
            return "\n".join(lines[node.lineno - 1:node.end_lineno]).replace("\n    ", "\n")
    raise AssertionError("jack_state not found")


def test_unplug_pauses_and_replug_resumes_and_reasserts_sink():
    import types
    code = "def jack_state(self, plugged):\n" + _jack_state().split("):", 1)[1][1:]
    ns = {}
    exec(code, ns)
    log = []

    class Fake:
        def __init__(self):
            self._jack_plugged = None
            self._jack_was_playing = False
            self.interruption = types.SimpleNamespace(active=False)
            self.engine = types.SimpleNamespace(pause=lambda: log.append("pause"),
                                                play=lambda: log.append("play"))
            self.q = types.SimpleNamespace(current="track")
            self.media_volume = types.SimpleNamespace(refresh_sink=lambda: log.append("sink"))
            self.wants_play = True
            self.status = "Playing"

        def notice(self, _s):
            log.append("notice")

        def visibility(self):
            pass

        def changed(self):
            pass

        def update_background(self):
            pass

    f = Fake()
    ns["jack_state"](f, True)
    log.clear()
    ns["jack_state"](f, False)
    assert "pause" in log and f._jack_was_playing
    log.clear()
    ns["jack_state"](f, True)
    assert log[:2] == ["sink", "play"], log


def test_jackwatch_polls_the_madera_extcon_without_writing():
    src = JW.read_text(encoding="utf-8")
    assert "madera-extcon" in src
    assert "MECHANICAL" in src and "HEADPHONE" in src
    assert "open(path, \"r\"" in src
    assert "GLib.timeout_add" in src


def test_amp_upgrades_the_shipped_rpm_with_jackwatch():
    spec = (ROOT / "apps/nuxel-amp/nuxel-amp.spec").read_text(encoding="utf-8")
    assert "cp -r nuxelamp %{buildroot}" in spec  # packages the whole module incl. jackwatch.py
    assert (ROOT / "apps/nuxel-amp/nuxelamp/jackwatch.py").exists()
    assert "def refresh_sink" in MV.read_text(encoding="utf-8")
