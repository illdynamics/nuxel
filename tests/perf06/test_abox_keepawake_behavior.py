"""Run the actual shell policy against private files, never against sysfs.

The production script has no test-root override. Rewrite the literal sysfs
prefix in a disposable copy and reject any remaining sysfs reference before
execution. These tests cover selection and failure reporting, not kernel PM.
"""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "services/nuxel-s10/bin/nuxel-abox-keepawake.sh"


class KeepawakeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="nuxel-pm-fixture-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def node(self, name, state="auto\n"):
        path = self.root / "devices" / name / "power/control"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(state)
        return path

    def run_policy(self, source=None):
        source = SOURCE.read_text() if source is None else source
        prefix = "/sys/bus/platform/devices/"
        self.assertIn(prefix, source)
        script = source.replace(prefix, str(self.root / "devices") + "/")
        self.assertNotIn("/sys/", script, "fixture must never access real sysfs")
        # All fixture nodes are ordinary files/directories, with no symlink escape.
        self.assertFalse(any(p.is_symlink() for p in self.root.rglob("*")))
        return subprocess.run(["sh", "-c", script], capture_output=True,
                              text=True, timeout=5, cwd=self.root)

    def test_multiple_data_paths_and_repeated_execution(self):
        pins = [self.node(n, state) for n, state in [
            ("18c51100.abox-rdma", "auto\n"),
            ("18c51500.abox-rdma", "on\n"),
            ("18d2e000.abox-effect", "auto\n"),
            ("18d2e100.abox-effect", "on\n")]]
        untouched = [self.node(n) for n in ["18c50000.abox",
                     "18c55000.abox-core", "18c55080.abox-core",
                     "18c53100.abox-wdma", "elsewhere.abox-rdma"]]
        for _ in range(2):
            result = self.run_policy()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
            self.assertTrue(all(p.read_text() == "on\n" for p in pins))
            self.assertTrue(all(p.read_text() == "auto\n" for p in untouched))

    def test_missing_optional_nodes(self):
        result = self.run_policy()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_actual_write_error_logged_and_other_pin_attempted(self):
        broken = self.node("18c51100.abox-rdma")
        broken.unlink()
        broken.mkdir()  # A redirection error even when the suite runs as root.
        good = self.node("18c51500.abox-rdma")
        result = self.run_policy()
        self.assertEqual(result.returncode, 0)  # legacy best-effort contract
        self.assertIn("unable to pin " + str(broken), result.stderr)
        self.assertEqual(good.read_text(), "on\n")

    def test_core_glob_mutation_changes_protected_node(self):
        core = self.node("18c55000.abox-core")
        script = SOURCE.read_text()
        needle = "/sys/bus/platform/devices/18d2e*.abox-effect/power/control; do"
        self.assertIn(needle, script)
        mutated = script.replace(needle, needle.replace("; do",
            " /sys/bus/platform/devices/18c550*.abox-core/power/control; do"))
        self.assertEqual(self.run_policy(mutated).returncode, 0)
        self.assertNotEqual(core.read_text(), "auto\n",
                            "mutation must violate the protected-node invariant")


if __name__ == "__main__":
    unittest.main()
