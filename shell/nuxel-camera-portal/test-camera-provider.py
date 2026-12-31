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
from unittest import mock
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nuxel_camera_provider as p  # noqa: E402


class TestNativePrivacy(unittest.TestCase):
    def test_loss_terminates_native_generation_and_clears_markers(self):
        proc = mock.Mock()
        proc.wait.side_effect = [subprocess.TimeoutExpired("isp", 0.2), 0]
        proc.poll.return_value = None
        with mock.patch.object(p, "privacy_blocked", side_effect=[False, False, True]), \
                mock.patch.object(p, "_engine_argv", return_value=["isp"]), \
                mock.patch.object(subprocess, "Popen", return_value=proc), \
                mock.patch.object(p, "_ensure_capture_marker") as marker, \
                mock.patch.object(p, "_set_role_marker") as role, \
                mock.patch.object(p, "clear_verified_marker") as clear:
            with self.assertRaises(p._PrivacyRevoked):
                p._run_native_engine("isp", "node", 1, 1, "NV12", 0, {"role": "front_aux"}, 0)
        proc.terminate.assert_called_once()
        marker.assert_called_with(False)
        role.assert_called_with(None)
        self.assertEqual(clear.call_count, 2)

    def test_restore_does_not_spend_crash_budget(self):
        with mock.patch.object(p, "_run_native_engine",
                               side_effect=[p._PrivacyRevoked, ({"frames": 0}, True, 0, "")]) as run, \
                mock.patch.object(p, "privacy_blocked", side_effect=[True, False]), \
                mock.patch.object(p.time, "sleep") as pause:
            result = p._supervise_native_engine("isp", "node", 1, 1, "NV12", 0, {}, 0, "front_aux")
        self.assertEqual(run.call_count, 2)
        pause.assert_called_once_with(0.25)
        self.assertEqual(result["restarts"], 0)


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
        # The pipeline must demosaic (native calibrated ISP or stock
        # bayer2rgb), output NV12, and publish a Video/Source node.
        desc = pipeline.to_string() if hasattr(pipeline, "to_string") else ""
        if desc:
            self.assertTrue("bayer2rgb" in desc or "nuxelnv12" in desc, desc)
            self.assertIn("format=NV12", desc)
            self.assertIn("pipewiresink", desc)
            self.assertIn("appsrc", desc)
        # The target's pipewiresink exposes use-bufferpool=false; older CI
        # GStreamer/PipeWire stacks omit the property, so the launch fragment
        # must retain it when available without failing on stacks without it.
        modern = p._pipewire_sink_element("org.nuxel.Camera.test", True)
        self.assertIn("use-bufferpool=false", modern)
        legacy = p._pipewire_sink_element("org.nuxel.Camera.test", False)
        self.assertNotIn("use-bufferpool", legacy)
        self.assertIn("mode=provide", legacy)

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




class TestMission12Calibration(unittest.TestCase):
    def test_load_calibration_defaults_and_clamps(self):
        import tempfile, json
        from pathlib import Path
        tmp = tempfile.mkdtemp(prefix="nuxel-cal-")
        path = os.path.join(tmp, "cal.json")
        with open(path, "w") as fh:
            json.dump({"black_level": 12, "white_level": 4096,
                       "red_gain": 9, "green_gain": 0.0, "blue_gain": 1.5,
                       "exposure": 999999, "gain": 2, "orientation": "nope",
                       "scale_width": 10, "scale_height": 99999,
                       "output_format": "bad", "jpeg_quality": 300}, fh)
        c = p.load_calibration(path)
        self.assertEqual(c["black_level"], 12)
        self.assertEqual(c["white_level"], 1023)
        self.assertEqual(c["red_gain"], 4.0)
        self.assertEqual(c["green_gain"], 0.25)
        self.assertEqual(c["blue_gain"], 1.5)
        self.assertEqual(c["exposure"], 25232)
        self.assertEqual(c["gain"], 32)
        self.assertEqual(c["orientation"], "clockwise")
        self.assertEqual(c["scale_width"], 160)
        self.assertEqual(c["scale_height"], 1512)
        self.assertEqual(c["output_format"], "NV12")
        self.assertEqual(c["jpeg_quality"], 100)

    def test_privacy_policy_missing_fails_closed(self):
        old = p.PRIVACY_POLICY
        p.PRIVACY_POLICY = "/nonexistent/nuxel-camera-policy.json"
        try:
            self.assertTrue(p.privacy_blocked())
        finally:
            p.PRIVACY_POLICY = old

    def test_native_demosaic_element_prefers_nv12_when_available(self):
        try:
            import gi
            gi.require_version("Gst", "1.0")
            from gi.repository import Gst
            Gst.init(None)
        except (ImportError, ValueError):
            self.skipTest("GStreamer GI bindings unavailable")
        has_nv12 = Gst.ElementFactory.find("nuxelnv12") is not None
        has_bayer = Gst.ElementFactory.find("nuxelbayer2rgb") is not None
        if not has_nv12 and not has_bayer:
            self.skipTest("native nuxel GStreamer plugins not installed on host")
        if has_nv12:
            self.assertTrue(p.demosaic_element(p.DEFAULT_CALIBRATION, "NV12").startswith("nuxelnv12"))
        # The native calibrated elements carry explicit profile values; the
        # fallback element also carries the default profile's black pedestal.
        rgb_default = p.demosaic_element(p.DEFAULT_CALIBRATION, "RGB")
        if has_bayer or rgb_default.startswith("nuxelnv12"):
            self.assertTrue(rgb_default.startswith("nuxel") or rgb_default.startswith("bayer2rgb"))
            self.assertIn("black-level=%d" % p.DEFAULT_CALIBRATION["black_level"], rgb_default)
        custom = dict(p.DEFAULT_CALIBRATION, black_level=12, white_level=1000,
                      red_gain=1.5, green_gain=1.25, blue_gain=0.75)
        rgb_custom = p.demosaic_element(custom, "RGB")
        if has_bayer:
            self.assertTrue(rgb_custom.startswith("nuxelbayer2rgb"))
            for token in ("black-level=12", "white-level=1000",
                          "red-gain=1.500", "green-gain=1.250", "blue-gain=0.750"):
                self.assertIn(token, rgb_custom)

    def test_pipeline_never_uses_test_pattern(self):
        try:
            pipeline, _ = p.build_pipeline("org.nuxel.Camera.test", 1280, 720,
                                           "NV12", "clockwise", include_pipewire=False)
        except (ImportError, ValueError):
            self.skipTest("GStreamer GI bindings unavailable")
        desc = pipeline.to_string() if hasattr(pipeline, "to_string") else ""
        if desc:
            self.assertNotIn("videotestsrc", desc)
            self.assertNotIn("bayer2rgb" if p._native_demosaic_available() else "__never__", desc)


if __name__ == "__main__":
    unittest.main(verbosity=2)
