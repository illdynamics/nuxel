"""Headless parser tests: no GTK, root, network, or target device required."""
import importlib.machinery
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
loader = importlib.machinery.SourceFileLoader(
    "perfcenter", str(ROOT / "apps/nuxel-performance-center/nuxel-performance-center"))
spec = importlib.util.spec_from_loader(loader.name, loader)
app = importlib.util.module_from_spec(spec)
loader.exec_module(app)


class Metrics(unittest.TestCase):
    def test_cpu_guest_not_double_counted(self):
        a = app.cpu_ticks("cpu 10 0 10 80 0 0 0 0 9 0\n")
        b = app.cpu_ticks("cpu 20 0 20 160 0 0 0 0 18 0\n")
        self.assertEqual(a, (100, 80))
        self.assertEqual(app.cpu_percent(a, b), 20)
        self.assertIsNone(app.cpu_percent(b, a))
        self.assertIsNone(app.cpu_percent(a, a))

    def test_cpu_bad_input(self):
        for text in ("", "cpu x 0 0 0", "cpu -1 0 0 0", "cpu0 1 2 3 4"):
            self.assertIsNone(app.cpu_ticks(text))

    def test_memory(self):
        self.assertEqual(app.memory("MemTotal: 100 kB\nMemAvailable: 70 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB"),
                         ((30, 100), (0, 0)))
        self.assertEqual(app.memory("MemTotal: 100 kB\nMemAvailable: 101 kB"), (None, None))
        self.assertEqual(app.memory("MemTotal: invalid"), (None, None))

    def test_net(self):
        data = "header\nheader\nrmnet0: 100 0 0 0 0 0 0 0 200 0\nlo: 1 0 0 0 0 0 0 0 2\nbad: x"
        self.assertEqual(app.net_counters(data), {"rmnet0": (100, 200)})
        self.assertEqual(app.net_rates({"rmnet0": (100, 200)}, {"rmnet0": (300, 240)}, 2),
                         {"rmnet0": (100, 20)})
        self.assertEqual(app.net_rates({"rmnet0": (100, 200)}, {"rmnet0": (1, 2)}, 2), {})
        self.assertEqual(app.net_rates({}, {"wlan0": (1, 2)}, 0), {})

    def test_missing_file(self):
        self.assertEqual(app.read_text("/nonexistent-perf15-file"), "")


if __name__ == "__main__":
    unittest.main()
