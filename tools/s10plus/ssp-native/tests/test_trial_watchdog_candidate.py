"""File-only watchdog tests. No real sysfs or handset access."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

WD = Path(__file__).resolve().parents[1] / "nuxel_bbd_trial_watchdog.py"


class WatchdogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.rail = Path(self.temp.name) / "rail"
        self.rail.write_text("0")

    def cmd(self, deadline, code):
        return [sys.executable, str(WD), "--rail", str(self.rail),
                "--deadline-secs", str(deadline), "--", sys.executable, "-c", code]

    def test_refusal_does_not_change_preexisting_on(self):
        self.rail.write_text("1")
        p = subprocess.run(self.cmd(2, "raise SystemExit(99)"), timeout=5)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(self.rail.read_text(), "1")

    def test_invalid_deadline_does_not_energize(self):
        p = subprocess.run(self.cmd(0, "raise SystemExit(99)"), timeout=5)
        self.assertEqual(p.returncode, 64)
        self.assertEqual(self.rail.read_text(), "0")

    def test_child_exit_preserved_and_rail_restored(self):
        p = subprocess.run(self.cmd(2, "raise SystemExit(10)"), timeout=5)
        self.assertEqual(p.returncode, 10)
        self.assertEqual(self.rail.read_text(), "0")

    def test_deadline(self):
        p = subprocess.run(self.cmd(1, "import time; time.sleep(90)"), timeout=8)
        self.assertEqual(p.returncode, 124)
        self.assertEqual(self.rail.read_text(), "0")

    def test_wrapper_term_reaps_child_even_if_it_ignores_term(self):
        marker = Path(self.temp.name) / "child"
        code = ("import os, signal, time; from pathlib import Path; "
                "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
                f"Path({str(marker)!r}).write_text(str(os.getpid())); time.sleep(90)")
        p = subprocess.Popen(self.cmd(8, code))
        try:
            end = time.monotonic() + 4
            while not marker.exists() and time.monotonic() < end:
                time.sleep(.02)
            self.assertTrue(marker.exists())
            pid = int(marker.read_text())
            self.assertEqual(self.rail.read_text(), "1")
            p.send_signal(signal.SIGTERM)
            self.assertEqual(p.wait(timeout=7), 143)
            self.assertEqual(self.rail.read_text(), "0")
            with self.assertRaises(ProcessLookupError):
                os.kill(pid, 0)
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()


if __name__ == "__main__":
    unittest.main()
