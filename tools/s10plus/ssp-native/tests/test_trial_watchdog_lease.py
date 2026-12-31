#!/usr/bin/env python3
"""Mock-file tests for the supervisor's ownership lease lifecycle.

Verifies the supervisor writes a lease before energizing the rail and removes
it after restoration. When the supervisor is SIGKILLed mid-trial, the lease
must REMAIN so the independent systemd guard can still restore the rail.

The independent-guard restoration assertion requires a live boot_id (Linux);
on hosts without /proc it is skipped, and is instead exercised authoritatively
on the handset via test_trial_guard.sh + the systemd-qualification harness.
"""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

WD = Path(__file__).resolve().parents[1] / "nuxel_bbd_trial_watchdog.sh"
CHILD_SLEEP = ("import os, time; "
               "open(os.environ['TRIAL_MARKER'],'w').close(); time.sleep(90)")


def boot_id():
    try:
        return Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        return None


def start_supervisor(command, temp):
    rail = Path(temp) / "rail"
    rail.write_text("0")
    lease = Path(temp) / "lease"
    env = dict(os.environ, RAIL=str(rail), DEADLINE_SECS="5",
               NUXEL_TRIAL_LOCK=str(Path(temp) / "lock"),
               NUXEL_TRIAL_LEASE=str(lease))
    marker = Path(temp) / "started"
    env["TRIAL_MARKER"] = str(marker)
    proc = subprocess.Popen([str(WD), *command], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return proc, rail, lease, marker


def wait_marker(marker, proc):
    until = time.monotonic() + 5
    while not marker.exists() and proc.poll() is None and time.monotonic() < until:
        time.sleep(0.02)
    return marker.exists()


class LeaseTests(unittest.TestCase):
    def test_lease_written_then_removed_on_normal_exit(self):
        with tempfile.TemporaryDirectory() as temp:
            proc, rail, lease, marker = start_supervisor(
                ["sh", "-c", "touch \"$TRIAL_MARKER\"; exit 0"], temp)
            self.assertTrue(wait_marker(marker, proc), "child did not start")
            self.assertEqual(proc.wait(timeout=10), 0)
            self.assertFalse(lease.exists(), "lease not removed after restore")
            self.assertEqual(rail.read_text().strip(), "0")

    def test_lease_remains_when_supervisor_sigkilled(self):
        with tempfile.TemporaryDirectory() as temp:
            proc, rail, lease, marker = start_supervisor(
                [sys.executable, "-c", CHILD_SLEEP], temp)
            self.assertTrue(wait_marker(marker, proc), "child did not start")
            self.assertTrue(lease.exists(), "lease missing while trial runs")
            content = lease.read_text()
            self.assertIn("rail=" + str(rail), content)
            self.assertIn("boot_id=", content)
            os.kill(proc.pid, signal.SIGKILL)
            proc.wait(timeout=5)
            self.assertTrue(lease.exists(),
                            "lease removed on SIGKILL; guard would be blind")

            live = boot_id()
            if live is None:
                self.skipTest("no /proc boot_id; restore covered on handset")

            guard = Path(__file__).resolve().parents[1] / "nuxel_bbd_trial_guard.sh"
            genv = dict(os.environ, GUARD_RAIL=str(rail),
                        GUARD_LEASE=str(lease), GUARD_BOOT_ID=live,
                        GUARD_SKIP_CONTROL="1", GUARD_PID_ALIVE="no")
            grc = subprocess.run([str(guard)], env=genv,
                                 capture_output=True, text=True, timeout=5)
            self.assertEqual(grc.returncode, 0, grc.stderr)
            self.assertEqual(rail.read_text().strip(), "0",
                             "guard did not restore rail")
            self.assertFalse(lease.exists(), "guard did not clean lease")


if __name__ == "__main__":
    unittest.main(verbosity=2)
