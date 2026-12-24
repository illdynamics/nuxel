#!/usr/bin/env python3
"""Explicit R5 mock-only checks, to run after local R4 lease changes are integrated.

These checks are deliberately separate from make check until the local R4
implementation is committed and corrected. No hardware path is accessed.
"""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).with_name("nuxel_bbd_trial_watchdog.py")
spec = importlib.util.spec_from_file_location("trial_supervisor", SOURCE)
wd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wd)


class RecoveryContract(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.rail = base / "rail"
        self.lease = base / "lease"
        self.rail.write_text("0")
        env = {
            "RAIL": str(self.rail),
            "NUXEL_TRIAL_LOCK": str(base / "lock"),
            "NUXEL_TRIAL_LEASE": str(self.lease),
            "DEADLINE_SECS": "2",
        }
        ctx = patch.dict(os.environ, env)
        ctx.start()
        self.addCleanup(ctx.stop)
        self.assertTrue(hasattr(wd, "write_lease"),
                        "Integrate the local R4 lease changes first")

    def test_failed_restore_preserves_recovery_lease(self):
        real_write = wd.write_rail

        def simulated_write(path, value):
            self.assertEqual(path, self.rail)
            if value == "0":
                raise OSError("injected mock restore failure")
            return real_write(path, value)

        with patch.object(wd, "write_rail", side_effect=simulated_write):
            rc = wd.main([sys.executable, "-c", "pass"])
        self.assertEqual(rc, wd.CLEANUP_FAILED)
        self.assertEqual(self.rail.read_text().strip(), "1")
        self.assertTrue(self.lease.exists(), "recovery authority was discarded")

    def test_pending_lease_blocks_new_trial_even_if_rail_low(self):
        marker = self.rail.parent / "child-started"
        boot = wd.read_boot_id() or "unknown-boot"
        pending = ("boot_id=" + boot + "\nrail=" + str(self.rail) +
                   "\nnonce=pending-cleanup\npid=1\n")
        self.lease.write_text(pending)
        rc = wd.main([sys.executable, "-c",
                      "from pathlib import Path; import sys; Path(sys.argv[1]).touch()",
                      str(marker)])
        self.assertNotEqual(rc, 0)
        self.assertFalse(marker.exists(), "new trial launched over pending recovery")
        self.assertEqual(self.lease.read_text(), pending)
        self.assertEqual(self.rail.read_text().strip(), "0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
