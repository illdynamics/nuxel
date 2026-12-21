#!/usr/bin/env python3
"""Offline tests for the Mission 12 continuation helpers. No camera access."""
import importlib.util
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OfflineTests(unittest.TestCase):
    def test_raw_stride_and_upper_bits(self):
        raw = load(ROOT / "tools/s10plus/mission12/raw10-diagnostics.py")
        report = raw.analyze(struct.pack("<6H", 64, 512, 9999, 1023, 2048, 9999), 2, 2, 6)
        self.assertEqual(report["overall"]["pixels"], 4)
        self.assertEqual(report["overall"]["out_of_raw10_range"], 1)
        self.assertEqual(report["overall"]["at_or_below_nominal_black"], 1)
        self.assertEqual(report["grbg_parity_assumed"]["R"]["mean"], 512)
        self.assertEqual(report["grbg_parity_assumed"]["B"]["mean"], 1023)
        self.assertEqual(report["grbg_parity_assumed"]["G_odd"]["mean"], 2048)
        with self.assertRaises(ValueError):
            raw.analyze(b"\x00", 2, 2)

    @unittest.skipUnless(Path("/proc/sys/kernel/random/boot_id").exists(), "Linux boot identity required")
    def test_interruption_preserves_evidence(self):
        harness = load(ROOT / "tools/camera/mission12/qualsensor-rel.py")
        def fake_preview(role, *_):
            if role == "rear_wide":
                raise RuntimeError("simulated interruption")
            return {"role": role, "ok": True, "consumer": {"buffers": 18000}}
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "evidence.json"
            with patch.dict(os.environ, {"NUXEL_QUAL_OUTPUT": str(output)}), \
                 patch("sys.argv", ["qualsensor-rel.py", "all", "600", "0"]), \
                 patch.object(harness, "run_preview", fake_preview):
                with self.assertRaises(RuntimeError):
                    harness.main()
                result = json.loads(output.read_text())
                self.assertFalse(result["complete"])
                self.assertEqual(len(result["results"]), 1)
                self.assertEqual(result["results"][0]["role"], "rear_main")
                with self.assertRaises(FileExistsError):
                    harness.main()


if __name__ == "__main__":
    unittest.main()
