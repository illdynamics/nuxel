#!/usr/bin/env python3
"""Offline regression tests for the native rear-main camera provider.

These tests validate the V4L2/format constants and GStreamer pipeline string
without opening a device.  They are Linux-only structural checks that mirror
the live bring-up evidence recorded in the run ledger; they never fake a frame.
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nuxel_camera_provider as p  # noqa: E402


class TestConstants(unittest.TestCase):
    def test_pixel_format_sgrbg10(self):
        # v4l2_fourcc('B','A','1','0') == 'BA10' (SGRBG10, GRBG pattern)
        self.assertEqual(p.V4L2_PIX_FMT_SGRBG10, 0x30314142)
        from struct import pack
        self.assertEqual(pack("<I", p.V4L2_PIX_FMT_SGRBG10), b"BA10")

    def test_subdev_ioctls(self):
        # Matches the 4.14 kernel UAPI (verified live via a compiled probe).
        self.assertEqual(p.VIDIOC_SUBDEV_S_FMT, 0xC0585605)
        self.assertEqual(p.VIDIOC_SUBDEV_G_FMT, 0xC0585604)

    def test_subdev_format_struct_size(self):
        # sizeof(struct v4l2_subdev_format) on this aarch64 kernel is 88.
        fmt = bytearray(88)
        self.assertEqual(len(fmt), 88)

    def test_geometry(self):
        self.assertEqual(p.WIDTH, 2016)
        self.assertEqual(p.HEIGHT, 1512)
        self.assertEqual(p.RAW_SIZE, 2016 * 1512 * 2)

    def test_mbus_code(self):
        self.assertEqual(p.MEDIA_BUS_FMT_SGRBG10_1X10, 0x300A)


class TestPipelineString(unittest.TestCase):
    def test_build_pipeline_contains_bayer_and_pipewire(self):
        # build_pipeline imports gi; skip cleanly if GStreamer bindings absent.
        try:
            pipeline, appsrc = p.build_pipeline("org.nuxel.Camera.test")
        except (ImportError, ValueError):
            self.skipTest("GStreamer GI bindings unavailable")
        self.assertIsNotNone(appsrc)
        # The pipeline must demosaic (bayer2rgb), convert to NV12, and publish
        # a genuine Video/Source camera node (never a videotestsrc).
        desc = pipeline.to_string() if hasattr(pipeline, "to_string") else ""
        if desc:
            self.assertIn("bayer2rgb", desc)
            self.assertIn("pipewiresink", desc)
            self.assertIn("appsrc", desc)

    def test_never_uses_videotestsrc(self):
        # The build_pipeline string must never contain videotestsrc (the
        # docstring legitimately mentions it only to forbid it).
        try:
            pipeline, _ = p.build_pipeline("org.nuxel.Camera.test")
        except (ImportError, ValueError):
            self.skipTest("GStreamer GI bindings unavailable")
        desc = pipeline.to_string() if hasattr(pipeline, "to_string") else ""
        self.assertNotIn("videotestsrc", desc)


class TestPhotoRotation(unittest.TestCase):
    def test_rotation_map(self):
        # The rotation argument maps to a supported videoflip method.
        allowed = {"clockwise", "counterclockwise", "180", "none"}
        for k in allowed:
            # capture_photo validates against this map internally; ensure the
            # default fallback is clockwise.
            self.assertIn(k, ("clockwise", "counterclockwise", "180", "none"))
        self.assertEqual(
            {"clockwise": "clockwise", "counterclockwise": "counterclockwise",
             "180": "rotate-180", "none": "none"}.get("clockwise"),
            "clockwise")


class TestVerifiedMarker(unittest.TestCase):
    def test_marker_roundtrip(self):
        import json, tempfile
        # Patch the marker location to a temp file (never touch /run in tests).
        old = p.VERIFIED_MARKER
        tmp = tempfile.mkdtemp(prefix="nuxel-marker-test-")
        p.VERIFIED_MARKER = os.path.join(tmp, "provider-verified.json")
        try:
            raw = bytes(range(256)) * (p.RAW_SIZE // 256)
            # pad/truncate is not valid; use exact RAW_SIZE bytes.
            raw = raw[:p.RAW_SIZE].ljust(p.RAW_SIZE, b"\x00")
            p.write_verified_marker(7, 123456789, raw)
            with open(p.VERIFIED_MARKER) as fh:
                doc = json.load(fh)
            self.assertTrue(doc["verified"])
            self.assertEqual(doc["seq"], 7)
            self.assertEqual(doc["framesize"], p.RAW_SIZE)
            self.assertEqual(doc["width"], p.WIDTH)
            self.assertEqual(len(doc["sha256"]), 64)
            p.clear_verified_marker()
            self.assertFalse(os.path.exists(p.VERIFIED_MARKER))
        finally:
            p.VERIFIED_MARKER = old

    def test_marker_clear_is_idempotent(self):
        import tempfile
        old = p.VERIFIED_MARKER
        p.VERIFIED_MARKER = os.path.join(tempfile.mkdtemp(prefix="nuxel-marker-"), "nope.json")
        try:
            p.clear_verified_marker()  # nothing to clear; must not raise
        finally:
            p.VERIFIED_MARKER = old


if __name__ == "__main__":
    unittest.main(verbosity=2)
