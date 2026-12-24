#!/usr/bin/env python3
"""Mock-file tests only. Never access device sysfs."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

WD = Path(__file__).resolve().parents[1] / "nuxel_bbd_trial_watchdog.sh"


class WatchdogTests(unittest.TestCase):
    def run_case(self, command, expected, *, initial="0", deadline="5", sig=None):
        with tempfile.TemporaryDirectory() as temp:
            rail = Path(temp) / "rail"
            rail.write_text(initial)
            env = dict(os.environ, RAIL=str(rail), DEADLINE_SECS=deadline,
                       NUXEL_TRIAL_LOCK=str(Path(temp) / "lock"))
            marker = Path(temp) / "started"
            env["TRIAL_MARKER"] = str(marker)
            proc = subprocess.Popen([str(WD), *command], env=env,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            try:
                if sig:
                    until = time.monotonic() + 3
                    while not marker.exists() and proc.poll() is None and time.monotonic() < until:
                        time.sleep(0.02)
                    self.assertTrue(marker.exists(), "trial did not start")
                    proc.send_signal(sig)
                _, err = proc.communicate(timeout=10)
                self.assertEqual(proc.returncode, expected, err.decode())
                self.assertEqual(rail.read_text().strip(), initial)
                return marker.exists()
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()

    def test_normal_exit(self):
        for rc in (0, 7, 10):
            with self.subTest(rc=rc):
                self.run_case(["sh", "-c", "exit " + str(rc)], rc)

    def test_child_sigkill(self):
        self.run_case(["sh", "-c", "kill -9 $$"], 137)

    def test_timeout(self):
        self.run_case(["sleep", "90"], 124, deadline="1")

    def test_term_int_hup_with_ignoring_child(self):
        code = ("import os, signal, time; "
                "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
                "signal.signal(signal.SIGINT, signal.SIG_IGN); "
                "signal.signal(signal.SIGHUP, signal.SIG_IGN); "
                "open(os.environ['TRIAL_MARKER'], 'w').close(); time.sleep(90)")
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            with self.subTest(sig=sig):
                self.run_case([sys.executable, "-c", code], 128 + sig, sig=sig)

    def test_nonzero_initial_rail_not_written(self):
        self.assertFalse(self.run_case(
            ["sh", "-c", 'touch "$TRIAL_MARKER"'], 2, initial="1"))

    def test_invalid_deadline_never_energizes(self):
        for value in ("0", "-1", "abc", "1801"):
            with self.subTest(value=value):
                self.assertFalse(self.run_case(
                    ["sh", "-c", 'touch "$TRIAL_MARKER"'], 64, deadline=value))

    def test_missing_command(self):
        self.run_case(["/definitely/nonexistent/nuxel-test"], 2)

    def test_descendant_does_not_survive_leader(self):
        with tempfile.TemporaryDirectory() as temp:
            rail = Path(temp) / "rail"
            rail.write_text("0")
            pidfile = Path(temp) / "pid"
            code = ("import subprocess,sys; p=subprocess.Popen(['sleep','90']); "
                    "open(sys.argv[1],'w').write(str(p.pid))")
            env = dict(os.environ, RAIL=str(rail), DEADLINE_SECS="5",
                       NUXEL_TRIAL_LOCK=str(Path(temp) / "lock"))
            result = subprocess.run([str(WD), sys.executable, "-c", code, str(pidfile)],
                                    env=env, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual(rail.read_text(), "0")
            pid = int(pidfile.read_text())
            try:
                # A dead, unreaped orphan may remain as a zombie briefly. It
                # is not an executing trial process.
                status = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)],
                                        capture_output=True, text=True)
                self.assertTrue(status.returncode != 0 or
                                status.stdout.strip().startswith("Z"),
                                "descendant remains active: " + status.stdout)
            finally:
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass


if __name__ == "__main__":
    unittest.main(verbosity=2)
