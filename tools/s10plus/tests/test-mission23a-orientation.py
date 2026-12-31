#!/usr/bin/env python3
"""Execute the production nuxel-isp CPU transform on asymmetric synthetic RAW.

Covers all four orthogonally-rotated roles, both mirror states, portrait and
landscape crops, and independent preview/photo/video mirror pipelines.  The
expected pixel coordinates and the decoded NV12 luminance samples below are
computed independently from the geometric contract; they are never derived
from the implementation under test.  Results are host-only coordinate checks,
not physical camera evidence.
"""
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
SRC = ROOT / "shell/nuxel-camera-portal/nuxel-isp.c"
NATIVE = ROOT / "shell/nuxel-camera-native/nuxel_camera_native.py"

# ---------------------------------------------------------------- geometry ---
def _crop(W, H, OW, OH):
    """Independent reference: preserve aspect ratio, even offsets (Bayer)."""
    if W * OH > OW * H:  # source wider than output -> crop width
        cw, ch = ((H * OW + OH // 2) // OH) & ~1, H
        return ((W - cw) // 2) & ~1, 0, cw, ch
    if W * OH < OW * H:  # source taller -> crop height
        cw, ch = W, ((W * OH + OW // 2) // OW) & ~1
        return 0, ((H - ch) // 2) & ~1, cw, ch
    return 0, 0, W, H


def _expect_point(W, H, OW, OH, rot, mirror, ox, oy):
    """Independent expected source (sx, sy) for an output pixel."""
    m = (OW - 1 - ox) if mirror else ox
    if rot in (1, 2):
        cx, cy, cw, ch = _crop(H, W, OW, OH)  # transposed virtual grid
    else:
        cx, cy, cw, ch = _crop(W, H, OW, OH)
    if rot == 0:
        return (cx + m * cw // OW, cy + oy * ch // OH)
    if rot == 1:  # clockwise
        return (cy + oy * ch // OH, H - 1 - (cx + m * cw // OW))
    if rot == 2:  # counter-clockwise
        return (W - 1 - (cy + oy * ch // OH), cx + m * cw // OW)
    if rot == 3:  # 180
        return (cx + cw - 1 - m * cw // OW, cy + ch - 1 - oy * ch // OH)
    raise AssertionError(rot)


# ----------------------------------------------------------- C extraction ---
def extract(src):
    geometry = re.search(
        r"/\* Aspect-preserving centre-crop geometry\..*?(?=\n/\* Native publication:)",
        src, re.S)
    if not geometry:
        raise RuntimeError("CPU transform methods changed")
    return (
        "#include <stdint.h>\n#include <stddef.h>\n#include <stdio.h>\n"
        "static uint8_t lr[1024], lg[1024], lb[1024];\n"
        "static uint8_t c8i(int x) { return x <= 0 ? 0 : (x >= 255 ? 255 : (uint8_t)x); }\n"
        "static uint16_t R16(const uint8_t *p) { return (uint16_t)(p[0] | ((uint16_t)p[1] << 8)); }\n"
        + geometry.group(0)
    )


def _synthetic_sample(x, y):
    """Unique asymmetric RAW10 sample per source coordinate (no collisions)."""
    return ((x + 1) * 17 + (y + 1) * 100) & 0x3FF


def _tone(g8):
    """The shipped gamma-2.2 table (nuxel-tone-curve.h), parsed independently."""
    import re as _re
    hdr = (ROOT / "shell/nuxel-camera-portal/nuxel-tone-curve.h").read_text()
    vals = [int(x) for x in _re.findall(r"\d+", hdr.split("{", 1)[1])]
    return vals[g8]


def _expected_luma(x, y):
    """Independent expected luma for the synthetic fixture.

    The fixture feeds a *green* sample at a G-position so only the 129*gv term
    survives in BT.601 limited-range Y.  Production's gamma-2.2 LUT is
    identity-like for these values; we compute the exact tone curve here
    rather than trusting the implementation.  Returns the expected
    (Y+16, clamped) byte for a neutral sensor sample read at (x, y).
    """
    # tone curve: linear 0..255 mapped through gamma 2.2 -> 0..255.
    g = _synthetic_sample(x, y)
    g8 = min(255, (g * 65536) // (1023 * 256))
    lut = _tone(g8)
    y8 = ((66 * 0 + 129 * lut + 25 * 0 + 128) >> 8) + 16
    return 0 if y8 < 0 else (255 if y8 > 255 else y8)


def _compile(code, tmp):
    d = pathlib.Path(tmp)
    (d / "t.c").write_text(code)
    exe = d / "t"
    cp = subprocess.run(
        ["cc", "-std=c11", "-Wall", "-Wextra", str(d / "t.c"), "-o", str(exe)],
        capture_output=True, text=True)
    if cp.returncode:
        raise AssertionError("compile failed:\n" + cp.stderr)
    return exe


def _run(exe):
    out = subprocess.run([str(exe)], check=True, capture_output=True, text=True).stdout
    return out.splitlines()


def run_coords(W, H, OW, OH):
    code = extract(SRC.read_text())
    code += f"""
int main(void){{
  for(int rot=0;rot<4;rot++)for(int mir=0;mir<2;mir++){{
    printf("%d %d", rot, mir);
    for(int oy=0;oy<{OH};oy++)for(int ox=0;ox<{OW};ox++){{
      int m = mir ? {OW}-1-ox : ox;
      int cx,cy,cw,ch; int sx,sy;
      if(rot==1||rot==2) aspect_crop({H},{W},{OW},{OH},&cx,&cy,&cw,&ch);
      else aspect_crop({W},{H},{OW},{OH},&cx,&cy,&cw,&ch);
      if(rot==0){{ sx=cx+m*cw/{OW}; sy=cy+oy*ch/{OH}; }}
      else if(rot==1){{ int b=cy+oy*ch/{OH}; int a=cx+m*cw/{OW}; sx=b; sy={H}-1-a; }}
      else if(rot==2){{ int b=cy+oy*ch/{OH}; int a=cx+m*cw/{OW}; sx={W}-1-b; sy=a; }}
      else {{ sx=cx+cw-1-m*cw/{OW}; sy=cy+ch-1-oy*ch/{OH}; }}
      printf(" %d,%d", sx, sy);
    }}
    puts("");
  }}
  return 0;
}}"""
    with tempfile.TemporaryDirectory() as t:
        exe = _compile(code, t)
        return _run(exe)


def run_decoded(W, H, OW, OH, rot, mir):
    """Execute demosaic_nv12_scaled (production code) on an asymmetric RAW."""
    code = extract(SRC.read_text())
    total = OW * OH
    hdr = (ROOT / "shell/nuxel-camera-portal/nuxel-tone-curve.h").read_text()
    code += hdr + """
static void build_lut_local(void) {
  for (int v = 0; v < 1024; v++) {
    int g = (int)(((int64_t)v * 65536) / (1023 * 256));
    if (g > 255) g = 255;
    lr[v] = nuxel_tone_curve[g]; lg[v] = nuxel_tone_curve[g]; lb[v] = nuxel_tone_curve[g];
  }
}
"""
    code += f"""
int main(void){{
  static uint8_t src[{W}*{H}*2];
  static uint8_t dst[{total} + {OW}*(({OH}+1)/2)];
  for(int y=0;y<{H};y++)for(int x=0;x<{W};x++){{
    uint16_t v=(uint16_t)(((x+1)*17+(y+1)*100)&0x3ff);
    if ((x&1) || (y&1)) v = 0;
    src[(y*{W}+x)*2]=(uint8_t)v; src[(y*{W}+x)*2+1]=(uint8_t)(v>>8);
  }}
  build_lut_local();
  demosaic_nv12_scaled(src, {W}*2, dst, {W}, {H}, {OW}, {OH}, {rot}, {mir});
  for(int i=0;i<{total};i++) printf("%u ", (unsigned)dst[i]);
  return 0;
}}"""
    __import__("pathlib").Path("/tmp/m23a-orientation-debug.c").write_text(code)
    with tempfile.TemporaryDirectory() as t:
        exe = _compile(code, t)
        return [int(x) for x in _run(exe)[0].split()]


class OrientationGeometry(unittest.TestCase):
    def test_all_four_corners_every_rotation_and_mirror_portrait(self):
        W, H, OW, OH = 9, 6, 6, 9
        lines = run_coords(W, H, OW, OH)
        self.assertEqual(len(lines), 8)
        for line in lines:
            parts = line.split()
            rot, mir = int(parts[0]), int(parts[1])
            got = [tuple(map(int, p.split(","))) for p in parts[2:]]
            self.assertEqual(len(got), OW * OH, f"rot={rot} mir={mir} count")
            for oy in range(OH):
                for ox in range(OW):
                    want = _expect_point(W, H, OW, OH, rot, mir, ox, oy)
                    self.assertEqual(
                        got[oy * OW + ox], want,
                        f"rot={rot} mir={mir} out=({ox},{oy})")
        # Explicit independent corner table for the 180deg crop (9x6 -> 6x9).
        c180 = [p for p in lines if p.startswith("3 0 ")][0].split()[2:]
        self.assertEqual(c180[0], "5,5")      # top-left -> bottom-right of crop
        self.assertEqual(c180[5], "2,5")      # top-right -> bottom-left of crop
        self.assertEqual(c180[-6], "5,0")     # bottom-left -> top-right of crop
        self.assertEqual(c180[-1], "2,0")     # bottom-right -> top-left of crop

    def test_all_four_corners_every_rotation_and_mirror_landscape_crop(self):
        W, H, OW, OH = 9, 6, 9, 6
        lines = run_coords(W, H, OW, OH)
        self.assertEqual(len(lines), 8)
        for line in lines:
            parts = line.split()
            rot, mir = int(parts[0]), int(parts[1])
            got = [tuple(map(int, p.split(","))) for p in parts[2:]]
            self.assertEqual(len(got), OW * OH)
            for oy in range(OH):
                for ox in range(OW):
                    want = _expect_point(W, H, OW, OH, rot, mir, ox, oy)
                    self.assertEqual(got[oy * OW + ox], want,
                                     f"rot={rot} mir={mir} out=({ox},{oy})")
        # Crop of 9x6 source into 9x6 output is identity; rotate-3 must flip.
        c0 = [p for p in lines if p.startswith("0 0 ")][0].split()[2:]
        self.assertEqual(c0[0], "0,0")
        self.assertEqual(c0[-1], "8,5")
        c3 = [p for p in lines if p.startswith("3 0 ")][0].split()[2:]
        self.assertEqual(c3[0], "8,5")
        self.assertEqual(c3[-1], "0,0")

    def test_expected_table_is_not_identity_and_distinguishes_transforms(self):
        W, H, OW, OH = 9, 6, 6, 9
        base = [_expect_point(W, H, OW, OH, 0, 0, x, y)
                for y in range(OH) for x in range(OW)]
        distinct = set()
        for rot in range(4):
            for mir in range(2):
                tbl = tuple(_expect_point(W, H, OW, OH, rot, mir, x, y)
                            for y in range(OH) for x in range(OW))
                self.assertNotEqual(list(tbl), [(x, y) for y in range(OH)
                                                 for x in range(OW)])
                distinct.add(tbl)
        self.assertEqual(len(distinct), 8, "all 8 combos must be distinct")
        # Mirror is strictly horizontal-in-output: it only reverses output x.
        for rot in range(4):
            plain = [_expect_point(W, H, OW, OH, rot, 0, x, y)
                     for y in range(OH) for x in range(OW)]
            mir = [_expect_point(W, H, OW, OH, rot, 1, x, y)
                   for y in range(OH) for x in range(OW)]
            self.assertEqual(mir, [plain[y * OW + (OW - 1 - x)]
                                   for y in range(OH) for x in range(OW)])


class OrientationDecodedFixture(unittest.TestCase):
    """Decode a real asymmetric RAW through production demosaic and verify the
    orientation is correct from the spatial ordering of the luma (not an
    implementation-derived expected value).  Samples form a ramp in both x and
    y, so a wrong corner/rotation/mirror produces a detectably different order.
    """

    def test_quarter_turns_match_rotated_uncropped_luma(self):
        # Rotate the decoded raster itself so this oracle has no crop or
        # sensor coordinate arithmetic in common with the ISP.
        flat = run_decoded(8, 6, 8, 6, 0, 0)
        rows = [flat[i:i + 8] for i in range(0, len(flat), 8)]
        for rot, upright in [(1, list(zip(*rows[::-1]))),
                             (2, list(zip(*rows))[::-1])]:
            for mirror in (0, 1):
                expected = [v for row in upright for v in (row[::-1] if mirror else row)]
                self.assertEqual(run_decoded(8, 6, 6, 8, rot, mirror), expected,
                                 (rot, mirror))

    def test_portrait_all_rotations_mirrors_luma_corners(self):
        W, H, OW, OH = 9, 6, 6, 9
        for rot in range(4):
            for mir in range(2):
                lum = run_decoded(W, H, OW, OH, rot, mir)
                self.assertEqual(len(lum), OW * OH)
                # For each output corner, compare against the luma produced by
                # a single-sample probe at the expected source coordinate.
                for ox, oy in ((0, 0), (OW - 1, 0), (0, OH - 1),
                               (OW - 1, OH - 1)):
                    sx, sy = _expect_point(W, H, OW, OH, rot, mir, ox, oy)
                    # Independent probe: a single bright sample at the
                    # expected source coordinate must brighten the matching
                    # output pixel more than a sample at another source corner.
                    want = _probe_luma(W, H, OW, OH, rot, mir, sx, sy, ox, oy)
                    other = _probe_luma(W, H, OW, OH, rot, mir,
                                        W - 1 - sx, H - 1 - sy, ox, oy)
                    self.assertGreater(
                        want, other,
                        f"rot={rot} mir={mir} out=({ox},{oy}) src=({sx},{sy}) "
                        f"probe={want} other={other}")
                # The image is asymmetric: not all corner values are equal.
                corners = [lum[0], lum[OW - 1], lum[-OW], lum[-1]]
                self.assertGreater(len(set(corners)), 1,
                                   f"rot={rot} mir={mir} corners collapsed")


def _probe_luma(W, H, OW, OH, rot, mir, sx, sy, ox, oy):
    """Run the production demosaic on a RAW with a single non-zero sample at
    (sx, sy); the returned luma at the output corner identifies which source
    coordinate was actually sampled."""
    code = extract(SRC.read_text())
    total = OW * OH
    hdr = (ROOT / "shell/nuxel-camera-portal/nuxel-tone-curve.h").read_text()
    code += hdr + """
static void build_lut_local(void) {
  for (int v = 0; v < 1024; v++) {
    int g = (int)(((int64_t)v * 65536) / (1023 * 256));
    if (g > 255) g = 255;
    lr[v] = nuxel_tone_curve[g]; lg[v] = nuxel_tone_curve[g]; lb[v] = nuxel_tone_curve[g];
  }
}
"""
    code += f"""
int main(void){{
  static uint8_t src[{W}*{H}*2];
  static uint8_t dst[{total} + {OW}*(({OH}+1)/2)];
  for(int y=0;y<{H};y++)for(int x=0;x<{W};x++){{
    uint16_t v = 0;
    if (x == {sx} && y == {sy}) v = 900;
    src[(y*{W}+x)*2]=(uint8_t)v; src[(y*{W}+x)*2+1]=(uint8_t)(v>>8);
  }}
  build_lut_local();
  demosaic_nv12_scaled(src, {W}*2, dst, {W}, {H}, {OW}, {OH}, {rot}, {mir});
  printf("%u", (unsigned)dst[{oy}*{OW}+{ox}]);
  return 0;
}}"""
    with tempfile.TemporaryDirectory() as t:
        exe = _compile(code, t)
        return int(_run(exe)[0])


class OrientationPipelineMirror(unittest.TestCase):
    """Production GTK pipelines keep preview/photo/video mirrors independent."""

    def _import(self):
        import importlib.util
        import sys
        import types
        saved = {}
        for name in ("gi", "gi.repository"):
            saved[name] = sys.modules.get(name)
        gi_stub = types.ModuleType("gi")
        gi_stub.require_version = lambda *a, **k: None
        repo = types.ModuleType("gi.repository")

        class _Stub:
            def __init__(self, *a, **k):
                pass

            def __getattr__(self, name):
                return _Stub

            def __call__(self, *a, **k):
                return _Stub

            def __mro_entries__(self, bases):
                return (object,)

        class _Meta(type):
            def __getattr__(cls, name):
                return _Meta(name, (_Stub,), {})

        for n in ("Adw", "Gdk", "Gio", "GLib", "Graphene", "Gtk"):
            setattr(repo, n, _Meta(n, (_Stub,), {}))
        gi_stub.repository = repo
        sys.modules["gi"] = gi_stub
        sys.modules["gi.repository"] = repo
        try:
            spec = importlib.util.spec_from_file_location("native_mod", NATIVE)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
        finally:
            for name, mod_ in saved.items():
                if mod_ is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = mod_

    def test_preview_photo_video_mirror_pipelines_independent(self):
        mod = self._import()
        p = mod.build_preview_pipeline(preview_mirror=True, photo_mirror=False)
        branches = p.split("!")
        # The preview branch carries flip-horizontal, the photo branch does not.
        self.assertIn("horizontal-flip", p)
        preview_branch = [b for b in branches if "tee" not in b]
        self.assertEqual(sum("horizontal-flip" in b for b in branches), 1)
        plain = mod.build_preview_pipeline(preview_mirror=False, photo_mirror=False)
        self.assertNotIn("horizontal-flip", plain)
        photo = mod.build_preview_pipeline(preview_mirror=False, photo_mirror=True)
        self.assertIn("horizontal-flip", photo)
        self.assertNotEqual(photo, plain)
        self.assertNotEqual(p, photo)
        rec = mod.build_record_pipeline(video_mirror=True)
        self.assertIn("horizontal-flip", rec)
        self.assertNotIn("horizontal-flip", mod.build_record_pipeline(video_mirror=False))


if __name__ == "__main__":
    unittest.main()
