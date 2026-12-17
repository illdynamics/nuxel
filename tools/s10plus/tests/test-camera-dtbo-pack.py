#!/usr/bin/env python3
"""Synthetic packaging regressions; no device access or boot acceptance claim."""
import importlib.util
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import dt_graph


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fixtures = load('fixtures', HERE / 'test-camera-offline-gates.py')
packer = load('packer', HERE.parent / 'camera-dtbo-pack.py')


def overlay(extra=0, compatible='samsung,BEYOND2LTE EUR OPEN 26'):
    return fixtures.mkfdt({
        '/': {'compatible': fixtures.string(compatible),
              'dtbo-hw_rev': fixtures.cells(26), 'dtbo-hw_rev_end': fixtures.cells(255)},
        '/fragment@0': {'target-path': fixtures.string('/')},
        '/fragment@0/__overlay__': {'camera-data': b'x' * extra}})


def baseline():
    # Deliberately nondefault header/table offset/entry stride and opaque metadata.
    a, b = overlay(), overlay(12)
    out = bytearray(8192)
    total = 4096 + len(b)
    struct.pack_into('>8I', out, 0, 0xd7b7ab1e, total, 48, 48, 2, 64, 2048, 0)
    out[32:48] = b'HEADER_EXTENSION'
    for i, (off, blob) in enumerate(((2048, a), (4096, b))):
        struct.pack_into('>8I', out, 64 + i * 48, len(blob), off, 7, 9, 26, 255, 31, 32)
        out[64+i*48+32:64+i*48+48] = b'ENTRY_EXTENSION!'
        out[off:off+len(blob)] = blob
    return bytes(out)


class PackTests(unittest.TestCase):
    def pack(self, src, blob, index=1, capacity=None, expected=None):
        return packer.replace_last(src, blob, index, capacity or len(src), expected or packer.sha(src))

    def test_exact_noop(self):
        src = baseline()
        out, receipt = self.pack(src, overlay(12))
        self.assertEqual(out, src)
        self.assertEqual(receipt['unchanged_entries'], [0])

    def test_growth_preserves_metadata_offsets_and_other_entries(self):
        src = baseline()
        out, _ = self.pack(src, overlay(500))
        self.assertEqual(len(out), len(src))
        self.assertEqual(out[8:112], src[8:112])
        self.assertEqual(out[116:4096], src[116:4096])
        self.assertEqual(dt_graph.dtbo_entries(out)[1]['offset'], 4096)
        self.assertEqual(out[4096:4096+len(overlay(500))], overlay(500))

    def test_shrink_clears_old_payload_preserves_total(self):
        src = baseline()
        out, _ = self.pack(src, overlay())
        self.assertEqual(out[4:8], src[4:8])
        self.assertFalse(any(out[4096+len(overlay()):]))

    def test_wrong_hash_and_capacity(self):
        for kw in ({'expected': '0'*64}, {'capacity': 16384}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.pack(baseline(), overlay(), **kw)

    def test_bad_index_nonfinal_and_oversize(self):
        for index, blob in ((-1, overlay()), (2, overlay()), (0, overlay()), (1, overlay(8192))):
            with self.subTest(index=index, size=len(blob)), self.assertRaises(ValueError):
                self.pack(baseline(), blob, index)

    def test_identity_change(self):
        with self.assertRaisesRegex(ValueError, 'board identity'):
            self.pack(baseline(), overlay(compatible='samsung,beyond2lte'))

    def test_unknown_trailer_and_version(self):
        src = bytearray(baseline()); src[-1] = 1
        self.assertEqual(self.pack(bytes(src), overlay(12))[0], bytes(src))
        with self.assertRaisesRegex(ValueError, 'trailer'):
            self.pack(bytes(src), overlay())
        src[-1] = 0; struct.pack_into('>I', src, 28, 1)
        with self.assertRaisesRegex(ValueError, 'version-0'):
            self.pack(bytes(src), overlay())

    def test_truncated_and_padded_overlay(self):
        for blob in (overlay()[:-1], overlay()+b'\0'*4):
            with self.assertRaises(ValueError):
                self.pack(baseline(), blob)

    def test_conflicting_phandle_aliases(self):
        nodes = {'/': {'phandle': fixtures.cells(1), 'linux,phandle': fixtures.cells(2)}}
        with self.assertRaisesRegex(ValueError, 'conflicting phandle'):
            dt_graph.parse_fdt(fixtures.mkfdt(nodes))
        nodes['/']['linux,phandle'] = fixtures.cells(1)
        self.assertEqual(dt_graph.parse_fdt(fixtures.mkfdt(nodes)).phandle_map, {1: '/'})

    def test_cli_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp); src = baseline()
            (p/'baseline').write_bytes(src); (p/'overlay').write_bytes(overlay())
            (p/'output').write_bytes(b'preserve')
            run = subprocess.run([sys.executable, str(HERE.parent/'camera-dtbo-pack.py'),
                '--baseline', str(p/'baseline'), '--baseline-sha256', packer.sha(src),
                '--overlay', str(p/'overlay'), '--index', '1', '--partition-bytes', str(len(src)),
                '--output', str(p/'output')], capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual((p/'output').read_bytes(), b'preserve')


if __name__ == '__main__':
    unittest.main()
