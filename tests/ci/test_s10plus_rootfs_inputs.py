"""Fail-closed preflight for the Fedora S10+ rootfs builder's checkout inputs.

v0.9.90-beta aborted after the whole multi-hour rootfs run with

    FileNotFoundError: '/home/runner/work/nuxel/nuxel/tools/s10plus/a45/navdock-art.h'

because that generated header was gitignored and a clean GitHub checkout never
had it.  The builder's other /nuxel/... inputs must be proven present in
seconds, before the expensive build, not hours into it.
"""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/s10plus/verify-s10plus-rootfs-inputs.py"
BUILDER = "images/s10plus/build-phone-rootfs-inside-fedora.sh"


def load_tool():
    spec = importlib.util.spec_from_file_location("rootfs_inputs", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class S10plusRootfsInputTests(unittest.TestCase):
    def test_clean_checkout_passes(self):
        result = subprocess.run(
            [sys.executable, str(TOOL)],
            cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_tracked_navdock_header_is_present(self):
        # The header must be tracked (git ls-files), not merely on disk.
        out = subprocess.run(
            ["git", "ls-files", "--error-unmatch",
             "tools/s10plus/a45/navdock-art.h"],
            cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertFalse(
            subprocess.run(["git", "check-ignore", "-q",
                            "tools/s10plus/a45/navdock-art.h"],
                           cwd=ROOT).returncode == 0,
            "navdock-art.h must not be gitignored")

    def test_missing_input_fails_fast(self):
        # Replicate a clean checkout: only the builder + a tiny repo shell.
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "images/s10plus").mkdir(parents=True)
            shutil.copy(ROOT / BUILDER, repo / BUILDER)
            (repo / "tools/s10plus/a45").mkdir(parents=True)
            shutil.copy(ROOT / "tools/s10plus/a45/nuxel-navdock.c",
                        repo / "tools/s10plus/a45/nuxel-navdock.c")
            result = subprocess.run(
                [sys.executable, str(TOOL), "--root", str(repo)],
                cwd=ROOT, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0,
                                "a clean checkout missing navdock-art.h must fail")
            self.assertIn("missing checkout input", result.stderr)

    def test_loop_expansion_checks_templated_paths(self):
        tool = load_tool()
        text = (ROOT / BUILDER).read_text()
        expanded = tool.expand_loop_tokens(text)
        # A representative templated path from each loop family.
        for path in (
            "shell/nuxel-shell/nuxel-dialer/main.c",
            "tools/s10plus/a33/nuxel-nfc-diag.sh",
            "configs/nuxel/privacy/camera.json",
            "services/nuxel-s10/bin/nuxel-flatpak-firefox",
            "services/nuxel-s10/systemd/fast-stop/nuxel-web.service.d.conf",
            "tools/s10plus/a69-nuxel-zc-present/gen/linux-dmabuf-unstable-v1.xml",
        ):
            self.assertIn(path, expanded)


if __name__ == "__main__":
    unittest.main()
