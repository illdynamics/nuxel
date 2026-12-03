"""APP-AMP-MULTIMEDIA-07: the one-time consent and the 5% step machine.

Runs the real `nuxel-media-volume` CLI against a temporary audio dir with a
no-op `pactl`, so every assertion is about the shipped code, not a mock of it.

Pinned behaviour (owner request):
  * at 100% a Volume-Up press asks ONE confirmation (Cancel / Enable),
  * confirmed: +5% steps up to 250%,
  * down steps work freely, 5% each, below 100% too,
  * the confirmation is remembered: below 100% and back up never asks again,
  * Cancel keeps normal 100% and does not change the stored level,
  * the level (not a 30/50% default) is what a reboot restores.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CLI = ROOT / "services" / "nuxel-sound" / "nuxel-media-volume"
PACTL = "/usr/bin/true" if Path("/usr/bin/true").exists() else "/bin/true"
AMIXER = "/usr/bin/true" if Path("/usr/bin/true").exists() else "/bin/true"


class Authority:
    def __init__(self, tmp_path, volume=None):
        self.dir = tmp_path
        self.env = dict(os.environ, NUXEL_AUDIO_DIR=str(tmp_path),
                        NUXEL_PACTL=PACTL, NUXEL_AMIXER=AMIXER,
                        PULSE_SERVER="unix:/nonexistent")
        if volume is not None:
            self.write("media-volume.json", {"schema": "nuxel.media-volume/1",
                                             "volume_percent": volume})

    def write(self, name, doc):
        (self.dir / name).write_text(json.dumps(doc), encoding="utf-8")

    def read(self, name):
        try:
            return json.loads((self.dir / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def run(self, *args):
        p = subprocess.run([sys.executable, str(CLI), *map(str, args)],
                           capture_output=True, text=True, env=self.env)
        lines = [l for l in p.stdout.splitlines() if l.strip()]
        return p.returncode, json.loads(lines[-1]) if lines else {"stderr": p.stderr}

    def pct(self):
        return self.run("get")[1]["volume_percent"]

    def authorized(self):
        return self.run("get")[1]["extended_volume_authorized"]

    def prompt(self):
        return self.read("boost-prompt.json")


def test_codec_write_maps_the_proven_unity_linearly(tmp_path):
    """<=100% is the hardware amplifier: 100% is the proven unity value the
    volume keys always used, 50% is half of it, and the boost band never asks
    for a codec value above that proven unity."""
    sys.path.insert(0, str(ROOT / "services/nuxel-sound"))
    import media_volume_model as m
    assert m.codec_amp_value(12, 100) == 12
    assert m.codec_amp_value(12, 50) == 6
    assert m.codec_amp_value(12, 0) == 0
    assert m.codec_amp_value(12, 105) is None


def test_steps_are_five_percent_below_100(tmp_path):
    a = Authority(tmp_path, volume=50)
    assert a.run("up")[1]["volume_percent"] == 55
    assert a.run("up")[1]["volume_percent"] == 60
    assert a.run("down")[1]["volume_percent"] == 55
    assert a.run("down")[1]["volume_percent"] == 50


def test_100_without_consent_asks_exactly_once(tmp_path):
    a = Authority(tmp_path, volume=100)
    rc, snap = a.run("up")
    assert rc == 3
    assert snap["volume_percent"] == 100          # nothing boosted before consent
    assert snap["prompt_pending"] is True
    assert a.prompt()["state"] == "pending"
    # more presses while the prompt is open do not reopen/renumber it
    prompt_id = a.prompt()["id"]
    for _ in range(3):
        assert a.run("up")[0] == 3
    assert a.prompt()["id"] == prompt_id


def test_rising_to_100_prompts_and_clamps(tmp_path):
    a = Authority(tmp_path, volume=90)
    assert a.run("up")[1]["volume_percent"] == 95
    rc, snap = a.run("up")
    assert snap["volume_percent"] == 100 and snap["prompt_pending"] is True


def test_cancel_keeps_100_and_asks_again_next_press(tmp_path):
    a = Authority(tmp_path, volume=100)
    a.run("up")
    rc, snap = a.run("prompt-answer", "no")
    assert rc == 0 and snap["volume_percent"] == 100
    assert a.prompt()["state"] == "cancelled"
    assert a.authorized() is False
    assert a.run("up")[0] == 3                    # a new ask, once


def test_confirm_enables_steps_to_250(tmp_path):
    a = Authority(tmp_path, volume=100)
    a.run("up")
    rc, snap = a.run("prompt-answer", "yes")
    assert rc == 0 and snap["volume_percent"] == 105 and snap["boost"] is True
    seen = []
    for _ in range(50):
        seen.append(a.run("up")[1]["volume_percent"])
    assert seen[:3] == [110, 115, 120]
    assert max(seen) == 250 and seen[-1] == 250   # saturates, never overshoots
    assert a.read("media-volume.json")["volume_percent"] == 250


def test_down_steps_cross_100_and_never_restore_a_default(tmp_path):
    a = Authority(tmp_path, volume=100)
    a.run("up")
    a.run("prompt-answer", "yes")
    for _ in range(4):                            # 105 -> 125
        a.run("up")
    got = [a.run("down")[1]["volume_percent"] for _ in range(6)]
    assert got == [120, 115, 110, 105, 100, 95]
    assert a.run("down")[1]["effgain" if False else "effective_percent"] == 90


def test_consent_is_remembered_across_the_boundary(tmp_path):
    a = Authority(tmp_path, volume=100)
    a.run("up")
    a.run("prompt-answer", "yes")
    for _ in range(25):                           # down to 0
        a.run("down")
    assert a.pct() == 0
    up = []
    for _ in range(60):
        rc, snap = a.run("up")
        assert rc == 0, snap
        up.append(snap["volume_percent"])
    assert up[-1] == 250                          # never asked again
    assert "pending" not in (a.prompt().get("state") or "")


def test_reboot_restores_the_level_not_a_default(tmp_path):
    a = Authority(tmp_path, volume=100)
    a.run("up")
    a.run("prompt-answer", "yes")
    for _ in range(4):
        a.run("up")                               # 125%
    stored = a.read("media-volume.json")["volume_percent"]
    assert stored == 125
    # A fresh process on the same store (what boot does) reads the same value.
    b = Authority(tmp_path)
    assert b.pct() == 125
    rc, snap = b.run("restore")
    assert rc == 0 and snap["volume_percent"] == 125 and snap["boost"] is True
    assert b.authorized() is True


def test_restore_without_state_does_not_invent_a_default(tmp_path):
    a = Authority(tmp_path)
    rc, snap = a.run("restore")
    assert rc == 4 and snap["restored"] is False
    assert not (tmp_path / "media-volume.json").exists()


def test_revoke_drops_back_to_100(tmp_path):
    a = Authority(tmp_path, volume=100)
    a.run("up")
    a.run("prompt-answer", "yes")
    for _ in range(10):
        a.run("up")
    rc, snap = a.run("revoke")
    assert snap["volume_percent"] == 100 and snap["extended_volume_authorized"] is False
    assert a.run("up")[0] == 3                    # consent is asked again once revoked


def test_corrupt_state_and_invalid_requests_are_safe(tmp_path):
    a = Authority(tmp_path, volume=100)
    (tmp_path / "media-volume.json").write_text("{not json", encoding="utf-8")
    assert a.run("get")[1]["volume_percent"] == 80     # documented fallback read
    assert a.run("set", "nope")[0] == 2
    assert a.run("set", "10000")[1]["volume_percent"] == 100   # no consent
    assert a.run("authorize")[0] == 0
    assert a.run("set", "10000")[1]["volume_percent"] == 250


def test_snapshot_reports_the_single_gain_path(tmp_path):
    a = Authority(tmp_path, volume=150)
    a.run("authorize")
    snap = a.run("get")[1]
    assert snap["effective_percent"] == 150 and snap["class"] == "digital"
    assert snap["sink_gain"] == 1.5 and snap["app_gain"] == 1.0
    assert snap["limiter"] is False
    a.run("set", "80")
    snap = a.run("get")[1]
    assert snap["class"] == "codec" and snap["app_gain"] == 1.0 and snap["limiter"] is False
