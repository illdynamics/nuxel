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
    import sys as _sys
    import types as _types
    tree = ast.parse(SOURCE.read_text())
    # Keep stdlib imports; module-level code needs os/json/pathlib etc.
    # The GTK bindings (gi) are unavailable on the host test-suite, so stub
    # them in sys.modules: require_version is a no-op and repository members
    # become inert objects. Only module-level constants/functions are needed
    # by these tests; live GTK use happens only on the handset.
    tree.body = [node for node in tree.body if isinstance(node, (
        ast.Assign, ast.FunctionDef, ast.Import, ast.ImportFrom))]
    gi = _types.ModuleType('gi')
    gi.require_version = lambda *a: None
    repo = _types.ModuleType('gi.repository')
    for name in ('Adw', 'Gdk', 'Gio', 'GLib', 'Graphene', 'Gtk'):
        setattr(repo, name, type(name, (), {}))
    gi.repository = repo
    _sys.modules.setdefault('gi', gi)
    _sys.modules.setdefault('gi.repository', repo)
    values = {'__name__': 'nuxel_camera_native_test'}
    exec(compile(tree, str(SOURCE), 'exec'), values)
    return values


class Native(unittest.TestCase):
    def test_record_flip_is_independent_of_preview_and_photo(self):
        api = ROOT / 'services/nuxel-bridge/src/api.py'
        fn = next(n for n in ast.walk(ast.parse(api.read_text()))
                  if isinstance(n, ast.FunctionDef) and n.name == '_camera_record_flip')
        ns = {}
        exec(compile(ast.Module([fn], type_ignores=[]), str(api), 'exec'), ns)
        flip = ns[fn.name]
        for role in ('front_main', 'front_aux', 'rear_main', 'rear_wide', 'rear_tele'):
            row = {}
            self._call_bridge = lambda method, app: {
                'success': True, 'cameras': {role: row}}
            with self.assertRaises(ValueError):
                flip(self, 'org.nuxel.CameraPWA', role)
            for bits in range(8):
                row.update(mirror_preview=bool(bits & 1), mirror_photo=bool(bits & 2),
                           mirror_video=bool(bits & 4))
                self.assertEqual(flip(self, 'org.nuxel.CameraPWA', role),
                                 row['mirror_video'])

    def test_shared_front_sources_do_not_bake_in_preview_mirroring(self):
        import json
        root = ROOT / 'shell/nuxel-camera-portal/calibration'
        for name in ('s5k3j1-front-main', 's5k4ha-front-aux'):
            config = json.loads((root / (name + '.json')).read_text())
            self.assertIs(config['mirror'], False)
            self.assertEqual(config['rot'], 'ccw')

    def test_denial(self):
        app = native()
        replies = {"CameraStatus": {"capture_verified": False, "privacy_blocked": False},
                   "CheckPermission": {"granted": True}, "RequestCapability": {"state": "granted"},
                   "CameraRecordingSource": {"device": "sink.monitor"}}
        app["bridge_call"] = lambda method, *args: replies[method]
        self.assertEqual(app["authorize"](False), {"verified": False, "mic": None,
            "role": None, "runtime_generation": None, "frame_ns": 0})
        replies["CameraStatus"]["capture_verified"] = True
        # record=True with a monitor source must fail closed (no permitted mic)
        with self.assertRaises(RuntimeError):
            app["authorize"](True)
        replies["CameraRecordingSource"]["device"] = "mic0"
        replies["CameraStatus"].update({"role": "rear_main", "runtime_generation": 7,
                                        "verified_frame_monotonic_ns": 12345})
        self.assertEqual(app["authorize"](True), {"verified": True, "mic": "mic0",
                                                  "role": "rear_main",
                                                  "runtime_generation": 7,
                                                  "frame_ns": 12345})
        replies["CameraStatus"]["privacy_blocked"] = True
        with self.assertRaises(RuntimeError):
            app["authorize"](True)

    def test_pwa_recorder_uses_realtime_software_vp8(self):
        src = (ROOT / 'services/nuxel-bridge/src/camera_preview_stream.py').read_text()
        self.assertIn('vp8enc deadline=1 cpu-used=8 threads=4 target-bitrate=4000000', src)
        self.assertIn('opusenc bitrate=128000 ! queue ! mux.audio_0', src)
        self.assertIn('webmmux name=mux', src)
        self.assertNotIn('openh264enc', src)
        api = (ROOT / 'services/nuxel-bridge/src/api.py').read_text()
        self.assertIn('rec_id[:10] + ".webm"', api)
        self.assertIn('"mime": "video/webm"', api)

    def test_encoder(self):
        # Exercise GStreamer via its C API so the host need not run GTK.
        app = native()
        self.assertIn('vp8enc deadline=1 cpu-used=8 threads=4 target-bitrate=4000000', app['RECORD'])
        self.assertNotIn('openh264enc', app['RECORD'])
        with tempfile.TemporaryDirectory() as d:
            clip = Path(d) / 'clip.webm'
            graph = (app['PREVIEW'] + app['RECORD']).replace(
                'pipewiresrc name=camera', 'videotestsrc num-buffers=60 pattern=ball').replace(
                'pulsesrc name=mic', 'audiotestsrc num-buffers=94 samplesperbuffer=1024').replace(
                'filesink name=clip', 'filesink name=clip location=' + str(clip))
            gst_library = ctypes.util.find_library("gstreamer-1.0")
            if not gst_library:
                import shutil
                gst_bin = shutil.which("gst-launch-1.0")
                if gst_bin:
                    candidate = Path(gst_bin).resolve().parent.parent / "lib/libgstreamer-1.0.dylib"
                    if candidate.is_file():
                        gst_library = str(candidate)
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
