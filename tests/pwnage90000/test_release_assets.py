#!/usr/bin/env python3
"""v0.8.0 release-asset + version lockstep gate.

This is intentionally dependency-free so the Release workflow can run it in the
lightweight `prepare` job before the expensive kernel/rootfs matrix.  It makes
missing release assets and inconsistent version pins fail before image builds.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# The release gate must follow the canonical version rather than retaining a
# historical release number after a bump.
EXPECTED = (ROOT / "VERSION").read_text(encoding="utf-8").strip()

failures: list[str] = []


def check(name: str, cond: bool, detail: object = "") -> None:
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {detail}"))
    if not cond:
        failures.append(name)


def text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def tracked(rel: str) -> bool:
    return subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "--error-unmatch", rel],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).returncode == 0


# ---- canonical version and lockstep ---------------------------------------
check("canonical VERSION", text("VERSION").strip() == EXPECTED)
check("package.json version", f'"version": "{EXPECTED[1:]}"' in text("pwa/nuxel-common/package.json"))
bridge = json.loads(text("pwa/nuxel-common/bridge-version.json"))
check("bridge-version host_version", bridge.get("host_version") == EXPECTED[1:])
for rel in ("pwa/nuxel-home/manifest.json", "pwa/nuxel-apps/settings/manifest.json",
            "pwa/nuxel-apps/nuxtore/manifest.json", "pwa/nuxel-apps/firewall/manifest.json",
            "pwa/nuxel-apps/permissions/manifest.json"):
    doc = json.loads(text(rel))
    nuxel = doc.get("nuxel", {})
    check(f"{rel} pwa_version", nuxel.get("pwa_version") == EXPECTED[1:], nuxel.get("pwa_version"))
status_bar = text("pwa/nuxel-home/js/status-bar.js")
check("status bar VERSION", f"return '{EXPECTED[1:]}'" in status_bar)
for rel in ("services/nuxel-bridge/systemd/nuxel-bridge.service",
            "services/nuxel-bridge/systemd/nuxel-http-bridge.service",
            "services/nuxel-notifications/systemd/nuxel-notifications.service"):
    check(f"{rel} host pin", f"NUXEL_BRIDGE_VERSION={EXPECTED[1:]}" in text(rel))

manifest = json.loads(text("pwa/nuxel-home/manifest.json"))
cache = manifest["nuxel"]["cache_version"]
check("service-worker cache version", f"const CACHE_VERSION = '{cache}'" in text("pwa/nuxel-home/sw.js"))

# ---- whole-repo version lockstep beyond the PWA/systemd surfaces ----------
for rel in ("device/g7power/APKBUILD", "device/google-pixel-10-pro-xl/APKBUILD",
            "device/s10plus/APKBUILD"):
    check(f"{rel} pkgver", f'pkgver="{EXPECTED[1:]}"' in text(rel))
for rel in ("pwa/launcher/meson.build", "shell/nuxel-home-native/meson.build",
            "shell/nuxel-shell/meson.build"):
    check(f"{rel} project version", f"version: '{EXPECTED[1:]}'" in text(rel))
check("nuxel-home-native Python version",
      f'__version__ = "{EXPECTED[1:]}"' in text("shell/nuxel-home-native/nuxel_home/__init__.py"))
check("nuxel-home-native startup banner",
      f"Starting Nuxel Home v{EXPECTED[1:]}" in text("shell/nuxel-home-native/nuxel_home/main.py"))
check("nuxel-settings about version",
      f"Nuxel OS v{EXPECTED[1:]}" in text("shell/nuxel-shell/nuxel-settings/main.c"))
_browser = text("shell/nuxel-browser-native/nuxel_browser_native.py")
check("nuxel-browser user agent",
      f"NuxelBrowser/{EXPECTED[1:]}" in _browser or
      ('NuxelBrowser/" + VERSION' in _browser and f'VERSION = "{EXPECTED[1:]}"' in _browser))
check("VM snapshot version pins",
      text("vm/nuxel-vm-snapshot.sh").count(f'"nuxel_version": "{EXPECTED[1:]}"') >= 2)
check("Home metainfo release entry",
      f'<release version="{EXPECTED[1:]}"' in text("shell/nuxel-home-native/data/org.nuxel.Home.metainfo.xml"))
check("OTA builder default version",
      f'VERSION="{EXPECTED}"' in text("images/build-ota.sh"))
check("release workflow installs Pillow for the image checks",
      "python3-pil" in text(".github/workflows/release.yml") and
      "import pytest, PIL" in text(".github/workflows/release.yml"))

# ---- retired boot media must not return; preserve normal sound assets -----
for rel in (
    "assets/nuxel-boot-audio.mp3",
    "assets/nuxel-sounds/nuxel-boot-audio.mp3",
    "assets/nuxel-sounds 2/nuxel-boot-audio.mp3",
    "assets/nuxel-preloading-screen.mp4",
    "configs/nuxel/boot/preload-cinema.json",
    "services/nuxel-session/systemd/nuxel-boot-sound.service",
    "services/nuxel-session/systemd/nuxel-boot-sound.path",
    "services/nuxel-preload-cinema/nuxel-preload-cinema",
    "services/nuxel-preload-cinema/nuxel-preload-cinema.service",
):
    check(f"retired asset absent: {rel}", not (ROOT / rel).exists() and not tracked(rel))
check("initramfs animation preserved", tracked("assets/nuxel-boot-animation.mp4") and
      (ROOT / "assets/nuxel-boot-animation.mp4").stat().st_size > 1000)
pow_cue = ROOT / "assets/nuxel-pow.mp3"
check("canonical pow cue exists", pow_cue.is_file() and pow_cue.stat().st_size > 1000,
      pow_cue.stat().st_size if pow_cue.exists() else "missing")
check("canonical pow cue is committed", tracked("assets/nuxel-pow.mp3"))
if pow_cue.is_file():
    twin = ROOT / "assets/nuxel-sounds/nuxel-pow.mp3"
    check("canonical and sound-library pow cue bytes agree",
          twin.is_file() and pow_cue.read_bytes() == twin.read_bytes())

builder = text("images/s10plus/build-phone-rootfs-inside-fedora.sh")
check("rootfs builder preserves volume cue", 'for _cue in nuxel-pow.mp3' in builder)

# The v0.9.69 release failed hours into the S10+ Fedora image build because the
# verifier requires this source-parity document but the builder omitted it.
# Fail here, before expensive kernel/rootfs work, if that wiring regresses.
_preload_doc = ROOT / "docs/pwnage-31000/IMPLEMENTATION.md"
check("PWNAGE-31000 source documentation exists",
      _preload_doc.is_file() and _preload_doc.stat().st_size > 0)
check("PWNAGE-31000 documentation installed by S10+ Fedora builder",
      'install -Dm0644 /nuxel/docs/pwnage-31000/IMPLEMENTATION.md' in builder and
      '"$STAGE/usr/share/nuxel/doc/PWNAGE-31000.md"' in builder)
_verifier = text("tools/s10plus/verify-fedora-phone-rootfs.py")
check("PWNAGE-31000 source parity remains required by rootfs verifier",
      "'/usr/share/nuxel/doc/PWNAGE-31000.md': 'docs/pwnage-31000/IMPLEMENTATION.md'" in _verifier)

# ---- Wonky ringtone (default incoming-call cue) ---------------------------
_wonky = ROOT / "assets/nuxel-wonky-ringtone.wav"
check("wonky ringtone exists", _wonky.is_file() and _wonky.stat().st_size > 1000,
      _wonky.stat().st_size if _wonky.exists() else "missing")
check("wonky ringtone is committed", tracked("assets/nuxel-wonky-ringtone.wav"))
if _wonky.is_file():
    _hdr = _wonky.read_bytes()[:12]
    check("wonky ringtone is a RIFF WAVE", _hdr[:4] == b"RIFF" and _hdr[8:12] == b"WAVE",
          _hdr.hex())
    check("wonky ringtone has plausible duration",
          _wonky.stat().st_size > 100000, _wonky.stat().st_size)
_watcher = text("services/nuxel-incoming-call/incoming-call-watch.c")
check("incoming watcher prefers the wonky WAV",
      'RING_WAV' in _watcher and 'nuxel-wonky-ringtone.wav' in _watcher and 'pw-play' in _watcher)
for rel in ("images/s10plus/build-phone-rootfs-inside-fedora.sh",
            "images/mkrootfs.sh", "tools/s10plus/verify-fedora-phone-rootfs.py",
            "tools/s10plus/a43/package-live.py", "tools/s10plus/a43/verify-live.py",
            "services/nuxel-sound/install-sound-library.sh"):
    src = text(rel)
    check(f"no retired media packaging: {rel}",
          not any(name in src for name in ("nuxel-boot-audio.mp3", "nuxel-preloading-screen.mp4",
                                           "nuxel-preload-cinema", "nuxel-boot-sound.service")))
check("sound settings no longer expose boot cue",
      "['boot', 'Boot-up']" not in text("pwa/nuxel-apps/settings/sound-settings.js"))
_sound_installer = text("services/nuxel-sound/install-sound-library.sh")
check("sound installer retains normal alarm and volume cues",
      "for f in nuxel-alarm.mp3 nuxel-pow.mp3; do" in _sound_installer)
check("sound installer migrates the retired boot action out of owner assignments",
      'del assigns["boot"]' in _sound_installer and '"boot" in actions' in _sound_installer)
check("service policy no longer exposes the retired boot cue",
      "nuxel-boot-sound" not in text("configs/nuxel/services/service-policy.json"))

print(f"\npwnage90000 release-asset gate: {len(failures)} failure(s)")
sys.exit(1 if failures else 0)
