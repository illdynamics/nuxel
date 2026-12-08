"""PERF20 replaces the retired PWNAGE-31000 controller tests.

Offline source assertions only; real lockscreen ownership, readiness and boot
timing are separately qualified on the handset.
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]

def test_retired_cinema_source_is_absent():
    for path in (
        "services/nuxel-preload-cinema/nuxel-preload-cinema",
        "services/nuxel-preload-cinema/nuxel-preload-cinema.service",
        "configs/nuxel/boot/preload-cinema.json",
        "assets/nuxel-preloading-screen.mp4",
        "pwa/nuxel-home/assets/nuxel-preload-cover.jpg",
    ):
        assert not (ROOT / path).exists(), path

def test_sessions_do_not_start_cinema():
    for path in ("tools/s10plus/a29/nuxel-session.sh",
                 "tools/s10plus/a45/nuxel-session.sh",
                 "release/s10plus/gpu/nuxel-session.sh"):
        body = (ROOT / path).read_text()
        assert "nuxel-preload-cinema" not in body, path

def test_secure_home_gate_and_early_animation_remain():
    assert "nuxel-boot-locked" in (ROOT / "pwa/nuxel-home/js/app.js").read_text()
    assert (ROOT / "assets/nuxel-boot-animation.mp4").is_file()
    assert (ROOT / "configs/nuxel/boot/animation-handoff.json").is_file()

def test_launcher_cache_version_matches_manifest():
    home = ROOT / "pwa/nuxel-home"
    cache = json.loads((home / "manifest.json").read_text())["nuxel"]["cache_version"]
    assert f"const CACHE_VERSION = '{cache}'" in (home / "sw.js").read_text()
