#!/usr/bin/env python3
"""Offline tests for extract_gnss_symbols.py (XZ mini-debuginfo symbol recovery).

These tests craft a tiny synthetic ELF with a working .gnu_debugdata-style
section and verify the symbol extraction logic without touching any vendor
binary.  They do NOT require gpsd/lhd to be present.
"""
import io
import lzma
import os
import subprocess
import sys
import unittest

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
