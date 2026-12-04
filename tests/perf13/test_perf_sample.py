#!/usr/bin/env python3
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "tools/diagnostics/nuxel-perf-sample.py"
spec = importlib.util.spec_from_file_location("perf13", SCRIPT)
perf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(perf)


def stat(pid=42, start=900, ticks=20, rss=5):
    fields = ["0"] * 22
    fields[0] = "S"
    fields[11], fields[12] = str(ticks), "0"
    fields[19], fields[21] = str(start), str(rss)
    return str(pid) + " (weird ) name) " + " ".join(fields)


def sample(at, processes, cpu=None):
    return dict(at=at, scan_s=0.1, cpu=cpu, memory_kib={}, network=None,
                disks=None, processes=processes, seen=len(processes), skipped=0,
                truncated=False, process_error=False)


class PerfTests(unittest.TestCase):
    def test_cpu_excludes_guest(self):
        self.assertEqual(perf.cpu_stat("cpu 10 2 3 40 5 1 1 1 8 2"),
                         dict(total=63, idle=45))
        self.assertIsNone(perf.cpu_stat("cpu 1 2"))
        self.assertIsNone(perf.cpu_stat(None))

    def test_memory_missing_not_zero(self):
        self.assertEqual(perf.memory("MemTotal: 100 kB\nMemAvailable: 0 kB")["MemAvailable"], 0)
        self.assertIsNone(perf.memory("MemTotal: 100 B")["MemTotal"])

    def test_process_parentheses_and_bad_rows(self):
        row = perf.process_stat(stat(), 42, 4096)
        self.assertEqual((row["comm"], row["rss_kib"], row["start_ticks"]),
                         ("weird ) name", 20, 900))
        self.assertIsNone(perf.process_stat(stat(), 43, 4096))
        self.assertIsNone(perf.process_stat("42 (bad) S", 42, 4096))

    def test_pid_reuse_and_cpu_units(self):
        a = perf.process_stat(stat(), 42, 4096)
        b = perf.process_stat(stat(ticks=220, rss=7), 42, 4096)
        out = perf.interval(sample(1, {(42, 900): a}, dict(total=100, idle=60)),
                            sample(2, {(42, 900): b}, dict(total=200, idle=80)), 100, 5)
        self.assertEqual(out["cpu_busy_pct"], 80)
        self.assertEqual(out["top_cpu"][0]["cpu_one_core_pct"], 200)
        self.assertEqual(out["top_rss_growth"][0]["rss_delta_kib"], 8)
        c = perf.process_stat(stat(start=901), 42, 4096)
        out = perf.interval(sample(1, {(42, 900): a}), sample(2, {(42, 901): c}), 100, 5)
        self.assertEqual(out["top_cpu"], [])
        self.assertIsNone(out["top_rss"][0]["rss_delta_kib"])

    def test_counter_reset_and_missing(self):
        self.assertEqual(perf.delta_map({"x": [10, 4]}, {"x": [2, 8]}, ("a", "b")),
                         {"x": {"a": None, "b": 4}})
        self.assertIsNone(perf.delta_map(None, {}, ("x",)))
        self.assertEqual(perf.delta_map({"gone": [1]}, {"new": [2]}, ("x",)), {})

    def test_network_and_disk_fields(self):
        raw = "header\nheader\nrmnet0: " + " ".join(map(str, range(16)))
        self.assertEqual(perf.network(raw)["rmnet0"], [0, 1, 2, 3, 8, 9, 10, 11])
        raw = "8 0 sda " + " ".join(map(str, range(11)))
        self.assertEqual(perf.disks(raw)["8:0:sda"], [0, 2, 4, 6, 9])

    def test_fixture_missing_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "42").mkdir()
            (root / "43").mkdir()
            (root / "42/stat").write_text(stat())
            result = perf.snapshot(root)
            self.assertEqual(result["seen"], 2)
            self.assertEqual(result["skipped"], 1)
            self.assertIsNone(result["cpu"])
            self.assertIsNone(result["network"])

    def test_cli_rejects_unbounded(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--interval", "60", "--samples", "6"],
                                capture_output=True)
        self.assertEqual(result.returncode, 2)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux procfs required")
    def test_live_host_smoke(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--interval", "1",
                                 "--samples", "1", "--top", "2"], capture_output=True,
                                text=True, timeout=15, check=True)
        report = json.loads(result.stdout)
        self.assertEqual(len(report["samples"]), 1)
        self.assertLessEqual(len(report["samples"][0]["top_cpu"]), 2)
        self.assertNotIn("systemd", report)
        self.assertNotIn("thermal_before", report)


if __name__ == "__main__":
    unittest.main()
