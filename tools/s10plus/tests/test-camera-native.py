#!/usr/bin/env python3
"""Exercise GTK-independent permissions and the actual GStreamer encoder graph."""
import ast
import ctypes as C
import ctypes.util
import os
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'shell/nuxel-camera-native/nuxel_camera_native.py'


def native():
    tree = ast.parse(SOURCE.read_text())
    tree.body = [node for node in tree.body if isinstance(node, (ast.Assign, ast.FunctionDef))]
    # The source-level import is intentionally excluded by the AST fixture.
    values = {"os": os}
    exec(compile(tree, str(SOURCE), 'exec'), values)
    return values


class Native(unittest.TestCase):
    def test_denial(self):
        app = native()
        replies = {"CameraStatus": {"capture_verified": False, "privacy_blocked": False},
                   "CheckPermission": {"granted": True}, "RequestCapability": {"state": "granted"},
                   "CameraRecordingSource": {"device": "sink.monitor"}}
        app["bridge_call"] = lambda method, *args: replies[method]
        self.assertEqual(app["authorize"](False), {"verified": False, "mic": None,
            "role": None, "runtime_generation": None, "frame_ns": 0})
        replies["CameraStatus"]["capture_verified"] = True
        with self.assertRaises(RuntimeError):
            app["authorize"](True)
        replies["CameraRecordingSource"]["device"] = "mic0"
        self.assertEqual(app["authorize"](True), {"verified": True, "mic": "mic0",
            "role": None, "runtime_generation": None, "frame_ns": 0})
        replies["CameraStatus"]["privacy_blocked"] = True
        with self.assertRaises(RuntimeError):
            app["authorize"](True)

    def test_encoder(self):
        # Exercise GStreamer via its C API so the host need not run GTK.
        app = native()
        with tempfile.TemporaryDirectory() as d:
            clip = Path(d) / 'clip.webm'
            graph = (app['PREVIEW'] + app['RECORD']).replace(
                'pipewiresrc name=camera', 'videotestsrc num-buffers=60 pattern=ball').replace(
                'pulsesrc name=mic', 'audiotestsrc num-buffers=94 samplesperbuffer=1024').replace(
                'filesink name=clip', 'filesink name=clip location=' + str(clip))
            gst_library = ctypes.util.find_library("gstreamer-1.0")
            if not gst_library:
                self.skipTest("GStreamer C library unavailable on this host")
            lib = C.CDLL(gst_library)
            ptr = C.c_void_p
            lib.gst_init(None, None)
            lib.gst_parse_launch.restype = ptr
            lib.gst_element_get_bus.restype = ptr
            lib.gst_bus_timed_pop_filtered.restype = ptr
            error = ptr()
            pipeline = ptr(lib.gst_parse_launch(graph.encode(), C.byref(error)))
            self.assertFalse(error.value, "missing plugin or invalid recording graph")
            self.assertTrue(pipeline.value)
            try:
                self.assertNotEqual(lib.gst_element_set_state(pipeline, 4), 0)
                bus = ptr(lib.gst_element_get_bus(pipeline))
                # EOS only. A timeout or pipeline error fails the regression.
                msg = ptr(lib.gst_bus_timed_pop_filtered(bus, C.c_uint64(10_000_000_000), 1))
                lib.gst_object_unref(bus)
                self.assertTrue(msg.value, "recording did not finish")
                lib.gst_message_unref(msg)
            finally:
                lib.gst_element_set_state(pipeline, 1)
                lib.gst_object_unref(pipeline)
            import subprocess
            codecs = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
                'stream=codec_name', '-of', 'csv=p=0', str(clip)], text=True)
            self.assertEqual(set(codecs.split()), {'vp8', 'opus'})


if __name__ == '__main__':
    unittest.main()
