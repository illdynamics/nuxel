#!/usr/bin/env python3
"""Mission 24A R3 — mirror media transformation fixture gate.

Runs one representative case per combination family through the *production*
GStreamer pipeline builders and verifies decoded pixels. The full 40-case
matrix is run by tools/s10plus/tests/mission24a-r3-mirror-media.py and its
machine-readable evidence is checked into docs/camera/.

This gate is skipped when GStreamer / ffmpeg is unavailable (offline CI hosts
without media tooling) — never faked.
"""
import importlib.util
import pathlib
import shutil
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[3]
HARNESS = ROOT / 'tools/s10plus/tests/mission24a-r3-mirror-media.py'

spec = importlib.util.spec_from_file_location('mirror_media', HARNESS)
mm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mm)

HAVE_GST = bool(shutil.which('gst-launch-1.0'))
HAVE_FFMPEG = bool(shutil.which('ffmpeg'))
HAVE_FFPROBE = bool(shutil.which('ffprobe'))


class MirrorMediaTransform(unittest.TestCase):
    def _case(self, role, pm, phm, vm):
        if not (HAVE_GST and HAVE_FFMPEG and HAVE_FFPROBE):
            self.skipTest('gstreamer/ffmpeg/ffprobe not installed')
        with tempfile.TemporaryDirectory() as td:
            problems = mm.run_case(role, pm, phm, vm, pathlib.Path(td))
        self.assertEqual(problems, [])

    def test_rear_main_no_mirror(self):
        self._case('rear_main', False, False, False)

    def test_front_main_default_preview_only(self):
        self._case('front_main', True, False, False)

    def test_all_three_mirrors(self):
        self._case('rear_wide', True, True, True)

    def test_photo_and_video_no_preview(self):
        self._case('front_aux', False, True, True)

    def test_preview_and_video_no_photo(self):
        self._case('rear_tele', True, False, True)

    def test_fixture_asymmetry_detects_mirror(self):
        img = mm.make_fixture_gray()
        self.assertEqual(mm.check_image(img, False), [])
        self.assertTrue(mm.check_image(img, True))  # mirror is detectable


class CommittedEvidence(unittest.TestCase):
    def test_full_matrix_evidence_is_complete(self):
        import json
        ev = ROOT / 'docs/camera/mission24a-r3-mirror-matrix.json'
        if not ev.exists():
            self.skipTest('evidence file not present')
        doc = json.loads(ev.read_text())
        self.assertEqual(doc['total_case_slots'], 40)
        self.assertEqual(doc['passed'], 40)
        self.assertEqual(doc['still_mirror_cases_pass'], 40)
        self.assertEqual(doc['video_mirror_cases_pass'], 40)
        roles = {c['role'] for c in doc['cases']}
        self.assertEqual(len(roles), 5)
        combos = {(c['preview'], c['photo'], c['video']) for c in doc['cases']}
        self.assertEqual(len(combos), 8)


if __name__ == '__main__':
    unittest.main(verbosity=2)
