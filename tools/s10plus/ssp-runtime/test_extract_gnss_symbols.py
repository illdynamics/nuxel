#!/usr/bin/env python3
"""Offline tests for extract_gnss_symbols.py (XZ mini-debuginfo symbol recovery).

These tests exercise CLI errors and a successful extraction using a mock ELF
reader and real XZ bytes. They do not require vendor binaries or pyelftools.
The mocked fixture is not a vendor symbol-table validation.
"""
import io
import lzma
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import extract_gnss_symbols as extract

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "extract_gnss_symbols.py")


def build_mini_elf_placeholder():
    """Return bytes that at least decompress as XZ and are rejected cleanly.

    The real extraction depends on pyelftools being able to parse a real
    mini-ELF; here we validate the XZ detection path and error handling
    rather than fabricating a full ELF (which would entangle the test with
    ELF layout assumptions).
    """
    return lzma.compress(b"not an elf but a valid xz stream")


class ExtractSymbolsToolTests(unittest.TestCase):
    def test_existing_file_extracts_xz_symbols(self):
        mini_bytes = b"fixture mini ELF"
        compressed = lzma.compress(mini_bytes)

        class Symbol(dict):
            def __init__(self, name, kind, value, size):
                super().__init__(st_info={"type": kind}, st_value=value, st_size=size)
                self.name = name

        entries = [
            Symbol("valid", "STT_FUNC", 0x1000, 4),
            Symbol("data", "STT_OBJECT", 0x2000, 4),
            Symbol("zero_size", "STT_FUNC", 0x3000, 0),
            Symbol("zero_address", "STT_FUNC", 0, 8),
            Symbol("", "STT_FUNC", 0x4000, 8),
        ]
        section = {"sh_offset": 4, "sh_size": len(compressed)}
        outer = SimpleNamespace(get_section_by_name=lambda name:
                                section if name == ".gnu_debugdata" else None)
        inner = SimpleNamespace(get_section_by_name=lambda name:
                                SimpleNamespace(iter_symbols=lambda: iter(entries))
                                if name == ".symtab" else None)
        seen = []

        def fixture_elf(stream):
            seen.append(stream.read())
            return outer if len(seen) == 1 else inner

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture"
            path.write_bytes(b"head" + compressed)
            with patch.object(extract, "_elf_file", side_effect=fixture_elf):
                self.assertEqual(extract.extract_symbols(path),
                                 [(0x1000, 4, "valid")])
        self.assertEqual(seen, [b"head" + compressed, mini_bytes])

    def test_corrupt_debugdata_rejected(self):
        outer = SimpleNamespace(get_section_by_name=lambda _: {
            "sh_offset": 0, "sh_size": 3})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture"
            path.write_bytes(b"bad")
            with patch.object(extract, "_elf_file", return_value=outer):
                with self.assertRaisesRegex(SystemExit, "not XZ"):
                    extract.extract_symbols(path)

    def test_missing_binary_is_clean_error(self):
        rc = subprocess.run([sys.executable, TOOL, "/nonexistent-path"],
                            capture_output=True, text=True)
        self.assertNotEqual(rc.returncode, 0)
        self.assertIn("cannot open", rc.stderr + rc.stdout)

    def test_help_mentions_xz_and_gnu_debugdata(self):
        rc = subprocess.run([sys.executable, TOOL, "--help"],
                            capture_output=True, text=True)
        self.assertEqual(rc.returncode, 0)
        self.assertIn("gnu_debugdata", rc.stdout)
        self.assertIn("XZ", rc.stdout)

    def test_pattern_flag_requires_binary(self):
        rc = subprocess.run([sys.executable, TOOL, "--pattern", "Foo"],
                            capture_output=True, text=True)
        self.assertNotEqual(rc.returncode, 0)


if __name__ == "__main__":
    unittest.main()
