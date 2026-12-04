"""Harness contract tests; no repository fixtures, network or device required."""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

class RunnerTests(unittest.TestCase):
    def test_pass_fail_and_missing_tool(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for rc in (0, 7):
                row = runner.execute("case", [sys.executable, "-c", "raise SystemExit(%d)" % rc], root, os.environ, 5)
                self.assertEqual(row["status"], "PASS" if rc == 0 else "FAIL")
                self.assertEqual(row["exit_code"], rc)
            self.assertEqual(runner.execute("missing", [str(root / "absent")], root, os.environ, 5)["status"], "BLOCKED")

    def test_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            row = runner.execute("timeout", [sys.executable, "-c", "import time; time.sleep(5)"], Path(d), os.environ, 0.1)
            self.assertEqual(row["status"], "TIMEOUT")

    def test_no_false_success(self):
        self.assertEqual(runner.exit_status([{"status": "PASS"}]), 0)
        self.assertEqual(runner.exit_status([]), 1)
        for status in ("FAIL", "TIMEOUT", "BLOCKED", "NOT_TESTED"):
            self.assertEqual(runner.exit_status([{"status": "PASS"}, {"status": status}]), 1)

    def test_compile_failure_blocks_binary(self):
        fake_jobs = [("radio-cadence-build", ["cc"]), ("radio-cadence-run", ["binary"]), ("next", ["node"])]
        with patch.object(runner, "jobs", return_value=fake_jobs), patch.object(runner, "execute", side_effect=[
            {"status": "FAIL"}, {"status": "PASS"}]) as execute:
            rows = runner.run_suite(Path("."), Path("/tmp"), 5)
        self.assertEqual([r["status"] for r in rows], ["FAIL", "BLOCKED", "PASS"])
        self.assertEqual(execute.call_count, 2)

    def test_job_manifest_unique_and_explicit(self):
        entries = runner.jobs(Path("/tmp/example"))
        self.assertEqual(len(entries), len({name for name, _ in entries}))
        self.assertEqual(len(entries), 21)
        self.assertNotIn("sudo", {arg for _, cmd in entries for arg in cmd})
        self.assertNotIn("ssh", {arg for _, cmd in entries for arg in cmd})

if __name__ == "__main__":
    unittest.main()
