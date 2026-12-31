#!/usr/bin/env python3
"""Offline fixture tests for the read-only ABOX diagnostic collector."""
import importlib.machinery
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "diagnostics" / "nuxel-abox-diag"
loader = importlib.machinery.SourceFileLoader("nuxel_abox_diag", str(TOOL))
spec = importlib.util.spec_from_loader("nuxel_abox_diag", loader)
diag = importlib.util.module_from_spec(spec)
loader.exec_module(diag)


class DiagnosticFixtureTests(unittest.TestCase):
    def test_card_parser_ignores_unrelated_cards(self):
        text = " 0 [Headset        ]: USB-Audio - Headset\n 1 [beyondmadera   ]: Samsung - beyond-madera\n"
        self.assertEqual(diag.card_identity("beyondmadera").get("found"), None)
        # The parser is pure over /proc output; assert the expected match rules
        # through a small local fixture by replacing the reader temporarily.
        old = diag._read
        try:
            diag._read = lambda path, limit=400000: {"path": str(path), "text": text}
            found = diag.card_identity("beyondmadera")["found"]
            self.assertEqual(found["index"], "1")
            self.assertIn("beyondmadera", found["bracket"])
        finally:
            diag._read = old

    def test_evidence_is_explicitly_non_acoustic(self):
        self.assertIn("no acoustic result is inferred", TOOL.read_text().lower())
        self.assertIn("read-only", TOOL.read_text().lower())
        self.assertNotIn("cset", TOOL.read_text().split("def main")[0])

    def test_snapshot_has_bounded_sections(self):
        self.assertEqual(diag.SCHEMA, "nuxel.abox-diagnostic/1")
        self.assertLess(diag.MAX_BYTES, 1000000)
        self.assertLess(diag.MAX_LINES, 1200)


if __name__ == "__main__":
    unittest.main()
