"""Tests for the native GNSS outdoor runner (offline, no handset)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import nuxel_gnss_runner as runner


class TestDryRunMode(unittest.TestCase):
    def test_dry_run_never_transmits(self):
        # Locally the dry-run reuses the null transport and must return 0.
        rc = runner.dry_run()
        self.assertEqual(rc, 0)


class TestArgParsing(unittest.TestCase):
    def test_no_mode_fails(self):
        # No mode selected -> print help and return 2 (never transmits).
        rc = runner.main(["--duration", "10"])
        self.assertEqual(rc, 2)

    def test_multiple_modes_fails(self):
        rc = runner.main(["--preflight", "--dry-run"])
        self.assertEqual(rc, 2)


class TestOutdoorFailClosed(unittest.TestCase):
    def test_outdoor_without_auth_fails(self):
        real = runner.AUTH_GATE
        runner.AUTH_GATE = "/nonexistent/gnss-owner-authorized"
        try:
            rc = runner.outdoor(10.0, "/tmp/nuxel-gnss-capture-test")
            self.assertEqual(rc, 1)
        finally:
            runner.AUTH_GATE = real

    def test_outdoor_invalid_duration_fails(self):
        # Authorization gate check comes first; simulate auth present.
        real = runner.AUTH_GATE
        import tempfile, os
        d = tempfile.mkdtemp()
        gate = os.path.join(d, "gnss-owner-authorized")
        open(gate, "w").close()
        runner.AUTH_GATE = gate
        real_state = runner.MCU_STATE
        sdir = tempfile.mkdtemp()
        runner.MCU_STATE = os.path.join(sdir, "state.json")
        import json
        with open(runner.MCU_STATE, "w") as f:
            json.dump({"firmware_loaded": True, "boot_id": "x"}, f)
        try:
            rc = runner.outdoor(0.0, "/tmp/cap")
            # duration invalid -> fail closed
            self.assertEqual(rc, 1)
        finally:
            runner.AUTH_GATE = real
            runner.MCU_STATE = real_state


if __name__ == "__main__":
    unittest.main()
