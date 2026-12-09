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

def test_operational_tools_do_not_activate_retired_units():
    """Active tooling must never re-create or enable the retired units."""
    for path in (
        "services/nuxel-s10/bin/nuxel-apply-pwnage36000.sh",
        "tools/s10plus/a37/install-live.sh",
        "tools/s10plus/a37/nuxel-a37-check",
        "tools/s10plus/a40/install-live.py",
        "tools/s10plus/a40/package-live.sh",
        "tools/beta/run-all-tests.sh",
        "configs/nuxel/services/service-policy.json",
    ):
        body = (ROOT / path).read_text()
        for bad in ("systemctl enable nuxel-boot-sound",
                    "systemctl enable --now nuxel-boot-sound",
                    "nuxel-boot-sound.service', '/etc/systemd/system/nuxel-boot-sound.service'"):
            assert bad not in body, (path, bad)
    policy = json.loads((ROOT / "configs/nuxel/services/service-policy.json").read_text())
    assert "nuxel-boot-sound" not in policy["allowlist"]


def test_installer_implements_exact_path_retired_migration():
    body = (ROOT / "scripts/nuxel-live-install.py").read_text()
    assert "def perf20_migrate(" in body
    assert "_owned_by_retired_component" in body
    # Only exact paths are targeted; no blanket find/glob delete and no masking.
    assert "systemctl mask" not in body
    assert "perf20_migrate(root, backup_root)" in body


def test_boot_sound_path_trigger_is_not_repackaged():
    builder = (ROOT / "images/s10plus/build-phone-rootfs-inside-fedora.sh").read_text()
    assert "nuxel-boot-sound.path" not in builder
    assert "preload-cinema" not in builder
