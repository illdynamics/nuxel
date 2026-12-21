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
    def test_same_size_foreign_profile_rejected(self):
        harness = load(ROOT / "tools/camera/mission12/qualsensor-rel.py")
        main = json.loads((ROOT / "shell/nuxel-camera-portal/calibration/s5k2l4-rear-main.json").read_text())
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / harness.PROFILE_NAMES["rear_tele"]
            path.write_text(json.dumps(main))
            with patch.object(harness, "PROFILE_DIR", Path(d)):
                with self.assertRaisesRegex(ValueError, "identity/mode mismatch"):
                    harness.profile_for("rear_tele", harness.SENSORS["rear_tele"])

    def test_shared_tone_curve(self):
        header = (ROOT / "shell/nuxel-camera-portal/nuxel-tone-curve.h").read_text()
        import re
        values = [int(x) for x in re.findall(r"\b\d+\b", header.split("= {", 1)[1].split("}", 1)[0])]
        self.assertEqual(len(values), 256)
        self.assertEqual((values[0], values[-1]), (0, 255))
        self.assertTrue(all(a <= b for a, b in zip(values, values[1:])))
        self.assertGreater(values[64], 64)  # display gamma lifts midtones
        for source in ("nuxel-isp.c", "nuxelisp.c"):
            text = (ROOT / "shell/nuxel-camera-portal" / source).read_text()
            self.assertIn('#include "nuxel-tone-curve.h"', text)
            self.assertIn("nuxel_tone_curve[", text)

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

    def test_aspect_crop_geometry(self):
        """The scaled demosaic must centre-crop to the output aspect ratio.

        A 4:3 source (2016x1512) previewed at 16:9 (1920x1080) has to crop
        rows, not stretch X and Y independently.  Extract the pure C geometry
        helper and exercise it with the host compiler; skipped when no CC.
        """
        import shutil
        import subprocess
        cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
        if not cc:
            self.skipTest("no host C compiler for aspect_crop geometry test")
        src = (ROOT / "shell/nuxel-camera-portal/nuxel-isp.c").read_text()
        start = src.index("static void aspect_crop(")
        end = src.index("static void demosaic_nv12_scaled(")
        helper = src[start:end]
        harness = "#include <stdint.h>\n" + helper + r"""
#include <stdio.h>
int main(void) {
    int cases[][4] = {{2016,1512,1920,1080},{2304,1728,1920,1080},
                      {1824,1368,1920,1080},{3104,2326,1920,1080},
                      {2016,1512,1080,1920}};
    for (int i = 0; i < 5; i++) {
        int x,y,w,h;
        aspect_crop(cases[i][0], cases[i][1], cases[i][2], cases[i][3], &x,&y,&w,&h);
        printf("%d %d %d %d\n", x, y, w, h);
    }
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as d:
            cpath = Path(d) / "geom.c"
            exe = Path(d) / "geom"
            cpath.write_text(harness)
            subprocess.run([cc, "-O2", "-o", str(exe), str(cpath)], check=True)
            out = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout
        rows = [tuple(map(int, line.split())) for line in out.strip().splitlines()]
        for (W, H, OW, OH), (x, y, w, h) in zip(
                [(2016, 1512, 1920, 1080), (2304, 1728, 1920, 1080),
                 (1824, 1368, 1920, 1080), (3104, 2326, 1920, 1080),
                 (2016, 1512, 1080, 1920)], rows):
            self.assertEqual(x % 2, 0)
            self.assertEqual(y % 2, 0)
            self.assertEqual(w % 2, 0)
            self.assertEqual(h % 2, 0)
            self.assertLessEqual(x + w, W)
            self.assertLessEqual(y + h, H)
            # same scale on both axes: w/OW == h/OH within rounding
            self.assertAlmostEqual(w / OW, h / OH, delta=0.002)

    def test_ae_gain_down_at_min_exposure(self):
        """AE must reduce gain when exposure is already at its minimum.

        The historical bright branch was gated on ``exposure > emin`` and
        froze gain-down at the floor; extract the real AE helper pair and
        drive it with a stubbed V4L2 control handler.
        """
        import shutil
        import subprocess
        cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
        if not cc:
            self.skipTest("no host C compiler for AE logic test")
        src = (ROOT / "shell/nuxel-camera-portal/nuxel-isp.c").read_text()
        a = src.index("typedef struct { double r, g, b; uint64_t n; } chan_stats;")
        b = src.index("static double mono_now(void) {")
        helper = src[a:b]
        harness = r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define V4L2_CID_EXPOSURE 0x00980911
#define V4L2_CID_ANALOGUE_GAIN 0x009e0903
static int fake_exposure = 16, fake_gain = 512, fail_writes = 0;
static int sctrl(int sfd, unsigned id, int *val, int set) {
    (void)sfd;
    if (!set) { *val = (id == V4L2_CID_EXPOSURE) ? fake_exposure : fake_gain; return 0; }
    if (fail_writes) return -1;
    if (id == V4L2_CID_EXPOSURE) fake_exposure = *val;
    else fake_gain = *val;
    return 0;
}
static int query_range(int sfd, unsigned id, int *mn, int *mx, int *def) {
    (void)sfd; (void)id; *mn = 16; *mx = 25232; *def = 100; return 0;
}
""" + helper + r"""
int main(void) {
    AEState ae;
    memset(&ae, 0, sizeof(ae));
    ae.enabled = 1; ae.emin = 16; ae.emax = 25232; ae.gmin = 32; ae.gmax = 512;
    ae.exposure = ae.emin; ae.gain = 512; ae.target_g = 115.0;
    ae.cur_rg = ae.cur_gg = ae.cur_bg = 1.0;
    chan_stats bright = { 200.0, 900.0, 200.0, 0 };   /* far above target */
    ae_update(&ae, 0, bright);
    printf("%d %d %d %d\n", ae.exposure, ae.gain, fake_exposure, fake_gain);
    ae.exposure = ae.emin; ae.gain = 512; fake_exposure = ae.emin; fake_gain = 512;
    fail_writes = 1;
    ae_update(&ae, 0, bright);
    printf("%d %d %d %d\n", ae.exposure, ae.gain, fake_exposure, fake_gain);
    chan_stats skewed = { 1.0, 115.0, 1000.0, 0 };
    for (int i = 0; i < 100; ++i) ae_update(&ae, 0, skewed);
    printf("%.4f %.4f\n", ae.cur_rg, ae.cur_bg);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as d:
            cpath = Path(d) / "ae.c"
            exe = Path(d) / "ae"
            cpath.write_text(harness)
            subprocess.run([cc, "-O2", "-o", str(exe), str(cpath)], check=True)
            out = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout
        parts = out.split()
        exp, gain, fake_exp, fake_gain, exp_failed, gain_failed, fake_exp_failed, fake_gain_failed = map(int, parts[:8])
        self.assertEqual(exp, fake_exp)      # state matches hardware
        self.assertEqual(gain, fake_gain)
        self.assertLess(gain, 512)           # gain came down even at emin exposure
        self.assertEqual(exp, 16)            # exposure stayed at its floor
        self.assertEqual((exp_failed, gain_failed), (fake_exp_failed, fake_gain_failed))
        self.assertEqual(gain_failed, 512)   # rejected write cannot advance state
        red_gain, blue_gain = map(float, parts[8:])
        self.assertAlmostEqual(red_gain, 3.0, delta=0.01)
        self.assertAlmostEqual(blue_gain, 0.5, delta=0.01)


if __name__ == "__main__":
    unittest.main()
