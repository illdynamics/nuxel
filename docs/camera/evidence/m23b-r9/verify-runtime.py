"""Read-only comparison of a handset snapshot against the R9 camera sources.

From the repository root, pass the directory containing the files named
below. No service is contacted or changed. Requires git and Python 3.
"""
import hashlib
from pathlib import Path
import subprocess
import sys

snapshot = Path(sys.argv[1])


def checked(name, digest):
    data = (snapshot / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit(f"Review changed snapshot file {name}")
    return data.decode()


def source(revision, name):
    return subprocess.check_output(["git", "show", f"{revision}:{name}"]).decode()


def transplant(base, old, new, first, after):
    """Replace only a uniquely matched, unchanged block in the handset base."""
    before = old[old.index(first):old.index(after, old.index(first))]
    replacement = new[new.index(first):new.index(after, new.index(first))]
    if not before or base.count(before) != 1:
        raise SystemExit(f"Ambiguous or modified context at {first}")
    return base.replace(before, replacement)


def verify(name, expected):
    compile(expected, name, "exec")
    if (snapshot / name).read_bytes() != expected.encode():
        raise SystemExit(f"Runtime mismatch in {name}")
    print(hashlib.sha256(expected.encode()).hexdigest(), name)


api = checked("api.py.orig", "8fd07788f1a70144da35f005a758bee44ffb22fbaf5962a3b4c9bac389e6fe80")
path = "services/nuxel-bridge/src/api.py"
old, new = source("426062e1", path), source("6112b8e0", path)
for start, end in [
    ("    def log_message(", "    def _get_json_body("),
    ("    def _camera_rec_identity(", "    def _send_storage_thumbnail("),
    ("            if urlparse(self.path).path in ('/api/v1/camera/live'", "                                            '/api/v1/camera/record/stream'"),
]:
    api = transplant(api, old, new, start, end)
for start, end in [('        ("camera", "capabilities")', '        ("camera", "select-role")'),
                   ('        "CameraCapabilities": lambda', '        "CameraSelectRole": lambda')]:
    if start in api or api.count(end) != 1:
        raise SystemExit("Unexpected camera RPC table")
    api = api.replace(end, new[new.index(start):new.index(end)] + end)
verify("api.py", api)

gtk = checked("native.orig", "806cb51d6f7b72d8315c7adce40678708a5a46b5599458eb0ece948f70e24fc0")
path = "shell/nuxel-camera-native/nuxel_camera_native.py"
old, new = source("ea03a04d^", path), source("ea03a04d", path)
gtk = gtk.replace("def authorize(record):", new[new.index("def camera_remote()"):new.index("def authorize(record):")] + "def authorize(record):")
gtk = transplant(gtk, old, new, "    def _async(", "    def _async_staged(")
gtk = gtk.replace('            self._stream.get_by_name("camera").set_property("target-object", STREAM_NODE)\n',
                  new[new.index('            source = self._stream.get_by_name("camera")'):new.index('            if mic:', new.index('            source = self._stream.get_by_name("camera")'))])
start = new.index('            if getattr(self, "_remote_fd", None)')
gtk = gtk.replace('            self._stream = None\n', '            self._stream = None\n' +
                  new[start:new.index('            # Provider lifecycle', start)])
verify("nuxel_camera_native.py", gtk)
