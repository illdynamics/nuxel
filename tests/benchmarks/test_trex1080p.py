"""Offline fixture tests. No hardware or benchmark execution."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

P = Path(__file__).resolve().parents[2] / "tools/benchmarks/trex1080p.py"
spec = importlib.util.spec_from_file_location("trex1080p", P)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class TestTrex(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "result.json"

    def fixture(self, fps=100, frames=5600, status="OK", test_id="gl_trex_off"):
        return {"results":[{"test_id":test_id,"status":status,
                            "score":frames,"unit":"Frames",
                            "gfx_result":{"fps":fps,"frame_count":frames}}]}

    def parse(self, obj):
        self.path.write_text(json.dumps(obj))
        return m.parse_result(self.path)

    def test_uses_fps_not_frame_count(self):
        self.assertEqual(self.parse(self.fixture()), {"fps":100,"frames":5600})

    def test_rejects_bad_results(self):
        for obj in [self.fixture(fps=0),self.fixture(fps=float("nan")),
                    self.fixture(frames=10),self.fixture(status="FAILED"),
                    self.fixture(test_id="gl_trex"),{"results":[]},
                    {"results":self.fixture()["results"]*2}]:
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                self.parse(obj)

    def test_descriptor(self):
        m.check_descriptor(m.DESCRIPTOR)
        desc=json.loads(m.DESCRIPTOR.read_text())
        desc["raw_config"]["offscreen_width"]=1280
        self.path.write_text(json.dumps(desc))
        with self.assertRaises(ValueError):
            m.check_descriptor(self.path)

    def test_compiler_guard(self):
        for name in ("clang++","clang-17","g++","ld.lld","ninja","cc1plus"):
            self.assertIsNotNone(m.BUILD_NAMES.fullmatch(name))
        self.assertIsNone(m.BUILD_NAMES.fullmatch("phoc"))

if __name__ == "__main__":
    unittest.main()
