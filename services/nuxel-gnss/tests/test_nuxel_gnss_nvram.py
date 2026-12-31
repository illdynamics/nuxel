import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from nuxel_gnss_nvram import nvram_records_for_family
from nuxel_rf_subtype import NvRamQueryPlan, serialize_nvram_word_request

class NvramTests(unittest.TestCase):
    def test_pike_family_records_are_stuffed(self):
        recs = nvram_records_for_family(3)
        self.assertEqual(len(recs), 3)
        self.assertEqual([len(r) for r in recs], [13, 9, 9])
        self.assertEqual(recs, NvRamQueryPlan.pike().serialize())

    def test_family_selection_fails_closed(self):
        with self.assertRaises(ValueError):
            nvram_records_for_family(0)
