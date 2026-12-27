import importlib.util
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[2]
PATH=ROOT/"tools/benchmarks/pengubench.py"
spec=importlib.util.spec_from_file_location("pengubench",PATH)
bench=importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)

class PlanTest(unittest.TestCase):
    def test_plan(self):
        plan=json.loads(bench.PLAN.read_text())
        self.assertEqual(len(plan),55)
        self.assertEqual(len({x["id"] for x in plan}),len(plan))
        gfx=[x for x in plan if x["kind"]=="gfxbench"]
        self.assertEqual(len(gfx),12)
        for x in gfx:
            b=x["config"]["upstream"]
            self.assertEqual(len(b["sha"]),40)
            self.assertEqual(b["screenmode"],1 if x["config"]["mode"]=="offscreen" else 0)
    def test_stats(self):
        self.assertEqual(bench.stats([1,2,3])["median"],2)
        for vals in ([1],[1,float("nan")],[0,1],[True,1]):
            with self.assertRaises(ValueError): bench.stats(vals)
if __name__=="__main__":
    unittest.main()
