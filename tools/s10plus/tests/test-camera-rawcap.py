#!/usr/bin/env python3
"""Mission 22A — camera-rawcap still-output tests (offline, synthetic only).

Compiles tools/s10plus/camera-rawcap.c against the vendored V4L2 UAPI headers,
runs --synthesize mode (no device), and validates:
  * PGM output: P5 header, maxval 1023, BE u16 pixels == synthetic formula.
  * RAW16 blob + JSON sidecar: LE u16 codes == formula; sidecar metadata honest
    (source=synthetic, exposure/gain null — never fabricated device values).
  * DNG output: handcrafted TIFF/IFD parsed independently (sorted entries,
    ColorLinearRAW 32803, BitsPerSample 16, WhiteLevel 1023, SamplesPerPixel 1, DNGVersion
    {1,4,0,0} type=1 inline, CFAPattern 0x828E type=1 count=4 = {1,0,2,1} GRBG),
    strip data == formula; exiftool cross-validation when available.
Synthetic fixtures are algorithm/file-format evidence only — never physical
camera evidence (Mission 22A §09).
"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "tools/s10plus/camera-rawcap.c"
UAPI = ROOT / "tools/s10plus/v4l2-uapi"

W, H = 64, 48
BASES = {"topG": 64, "R": 320, "B": 576, "botG": 832}


def synth_code(x: int, y: int) -> int:
    if y % 2 == 0:
        base = BASES["R"] if x % 2 else BASES["topG"]
    else:
        base = BASES["botG"] if x % 2 else BASES["B"]
    return (x * 7 + y * 13 + base) & 0x3FF


def build_binary(tmpdir: str) -> str:
    out = os.path.join(tmpdir, "rawcap3")
    subprocess.run(
        ["cc", "-x", "c", "-O2", "-Wall", "-Wextra", "-I", str(UAPI), "-o", out, str(SRC)],
        check=True, capture_output=True, text=True,
    )
    return out


class RawcapSynthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="m22a-rawcap-")
        cls.bin = build_binary(cls.tmp)
        cls.pgm = os.path.join(cls.tmp, "s.pgm")
        cls.dng = os.path.join(cls.tmp, "s.dng")
        cls.raw16 = os.path.join(cls.tmp, "s.raw16")
        r = subprocess.run(
            [cls.bin, "--synthesize", f"{W}x{H}", "--pgm", cls.pgm,
             "--dng", cls.dng, "--raw16", cls.raw16, "--model", "NuxelS5K2L4-A01"],
            capture_output=True, text=True, check=True,
        )
        cls.stdout = r.stdout

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_synthetic_banner(self):
        self.assertIn("SYNTHETIC", self.stdout)
        self.assertIn(f"{W}x{H}", self.stdout)
        self.assertIn("source=synthetic", self.stdout)

    def test_pgm_header_and_pixels(self):
        data = open(self.pgm, "rb").read()
        header_end = data.index(b"\n", data.index(b"\n", data.index(b"\n") + 1) + 1) + 1
        header = data[:header_end].decode()
        self.assertTrue(header.startswith("P5\n"))
        self.assertIn(f"{W} {H}", header)
        self.assertIn("1023", header)
        pixels = data[header_end:]
        self.assertEqual(len(pixels), W * H * 2)
        for y in range(H):
            for x in (0, 1, W - 1, W // 2):
                v = struct.unpack(">H", pixels[(y * W + x) * 2:(y * W + x) * 2 + 2])[0]
                self.assertEqual(v, synth_code(x, y), f"PGM pixel ({x},{y})")

    def test_raw16_blob_and_sidecar(self):
        blob = open(self.raw16, "rb").read()
        self.assertEqual(len(blob), W * H * 2)
        codes = struct.unpack("<" + "H" * (W * H), blob)
        for y in range(H):
            for x in (0, 1, W - 2, W // 3):
                self.assertEqual(codes[y * W + x], synth_code(x, y), f"RAW16 ({x},{y})")
        side = json.load(open(self.raw16 + ".json"))
        self.assertEqual(side["source"], "synthetic")
        self.assertIsNone(side["device"])
        self.assertEqual(side["width"], W)
        self.assertEqual(side["height"], H)
        self.assertEqual(side["fourcc"], "SGRBG10")
        self.assertEqual(side["bayer"], "GRBG")
        self.assertIsNone(side["exposure"])   # synthetic: never fabricated device values
        self.assertIsNone(side["gain"])

    def test_dng_tiff_structure(self):
        d = open(self.dng, "rb").read()
        self.assertEqual(d[:4], b"II*\x00")
        ifd_off = struct.unpack("<I", d[4:8])[0]
        self.assertEqual(ifd_off, 8)
        ntags = struct.unpack("<H", d[8:10])[0]
        self.assertEqual(ntags, 15)
        entries = {}
        for i in range(ntags):
            en = d[10 + i * 12: 10 + (i + 1) * 12]
            tag, typ, count = struct.unpack("<HHI", en[:8])
            valfield = struct.unpack("<I", en[8:12])[0]
            entries[tag] = (typ, count, valfield, en[8:12])
        # sorted ascending (TIFF requirement)
        tags_in_order = [struct.unpack("<H", d[10 + i * 12:12 + i * 12])[0] for i in range(ntags)]
        self.assertEqual(tags_in_order, sorted(tags_in_order))
        self.assertEqual(entries[0x0100], (4, 1, W, struct.pack("<I", W)))          # ImageWidth LONG
        self.assertEqual(entries[0x0101][2], H)                                     # ImageLength LONG
        self.assertEqual(entries[0x0102][:3], (3, 1, 16))                           # BitsPerSample SHORT=16
        self.assertEqual(entries[0x0103][:3], (3, 1, 1))                            # Compression uncompressed
        self.assertEqual(entries[0x0106][:3], (3, 1, 32803))                        # ColorLinearRAW/CFA
        self.assertEqual(entries[0x0115][:3], (3, 1, 1))                            # SamplesPerPixel
        self.assertEqual(entries[0x0117][2], W * H * 2)                             # StripByteCounts
        # CFAPattern: TIFF tag 0x828E, R=0/G=1/B=2 (GRBG: G R / B G)
        self.assertEqual(entries[0x828E][:2], (1, 4))
        self.assertEqual(entries[0x828E][3], bytes([1, 0, 2, 1]))
        self.assertEqual(entries[0x828D], (3, 2, 0x00020002, bytes([2, 0, 2, 0])))
        self.assertEqual(entries[0xC61D][:3], (4, 1, 1023))
        # DNGVersion / Backward: type=1(BYTE) count=4 inline {1,4,0,0} / {1,1,0,0}
        self.assertEqual(entries[0xC612][:2], (1, 4))
        self.assertEqual(entries[0xC612][3], bytes([1, 4, 0, 0]))
        self.assertEqual(entries[0xC613][:2], (1, 4))
        self.assertEqual(entries[0xC613][3], bytes([1, 1, 0, 0]))
        # UniqueCameraModel ASCII out-of-line
        typ, count, off, _ = entries[0xC614]
        self.assertEqual((typ, count), (2, len("NuxelS5K2L4-A01") + 1))
        self.assertEqual(d[off:off + count], b"NuxelS5K2L4-A01\x00")
        # Strip data == synthetic formula, LE u16
        strip_off = entries[0x0111][2]
        strip = d[strip_off:strip_off + W * H * 2]
        codes = struct.unpack("<" + "H" * (W * H), strip)
        for y in range(H):
            for x in (0, 3, W - 1):
                self.assertEqual(codes[y * W + x], synth_code(x, y), f"DNG ({x},{y})")

    def test_dng_exiftool_cross_validation(self):
        exiftool = shutil.which("exiftool") or "/opt/homebrew/bin/exiftool"
        if not os.path.exists(exiftool):
            self.skipTest("exiftool absent on host")
        r = subprocess.run([exiftool, "-j", self.dng], capture_output=True, text=True, check=True)
        meta = json.loads(r.stdout)[0]
        self.assertEqual(meta["FileType"], "DNG")
        self.assertEqual(meta["ImageWidth"], W)
        self.assertEqual(meta["ImageHeight"], H)
        self.assertEqual(meta["BitsPerSample"], 16)
        self.assertEqual(meta["DNGVersion"], "1.4.0.0")
        self.assertEqual(meta["DNGBackwardVersion"], "1.1.0.0")
        self.assertEqual(meta["UniqueCameraModel"], "NuxelS5K2L4-A01")
        self.assertEqual(meta["WhiteLevel"], 1023)
        self.assertEqual(meta["CFAPattern"], "[Green,Red][Blue,Green]")

    def test_device_mode_fail_closed(self):
        r = subprocess.run([self.bin, "3", "4", "/dev/nonexistent-m22a"],
                           capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("open", r.stderr)

    def test_size_flag_rejects_bad_geometry(self):
        # --size parsing is fail-closed: bad WxH string exits nonzero before device open
        r = subprocess.run([self.bin, "--size", "64x", "/dev/nonexistent-m22a"],
                           capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
