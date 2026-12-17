#!/usr/bin/env python3
"""Offline portal ownership, physical source identification and privacy checks."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
IMPL = os.path.join(ROOT, "tools", "s10plus", "camera-session-check.py")
PRIVACY = os.path.join(ROOT, "services", "nuxel-bridge", "src", "privacy_provider.py")

FAILURES: list = []


def check(cond, msg, detail=""):
    print(("  OK   " if cond else "  FAIL ") + msg + ("" if cond or not detail else " — " + detail))
    if not cond:
        FAILURES.append(msg)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    impl = load(IMPL, "nuxel_camera_impl")
    root = Path(ROOT)
    conf = (root / "configs/nuxel/portals.conf").read_text()
    check("org.freedesktop.impl.portal.Camera=" not in conf and
          "org.freedesktop.impl.portal.Access=gtk" in conf, "public Camera uses XDP Access")
    claim = "Name=org.freedesktop.impl.portal.desktop.nuxel"
    owners = [p for p in root.glob("*/**/dbus/*.service") if
              p.relative_to(root).parts[0] in ("shell", "services") and claim in p.read_text().splitlines()]
    check(len(owners) == 1 and "nuxel-portal-chooser" in str(owners[0]),
          "only FileChooser owns the Nuxel portal activation name")
    props = {"media.class": "Video/Source", "media.role": "Camera", "node.name": impl.NODE}
    node = {"id": 41, "type": "PipeWire:Interface:Node", "info": {"props": props}}
    check(impl.sources([node]) == [41], "camera source has the required PipeWire properties")
    for k in props:
        changed = dict(node, info={"props": dict(props, **{k: "synthetic"})})
        check(not impl.sources([changed]), "ignore unrelated or synthetic " + k)

    # privacy fail-closed
    os.environ["NUXEL_PRIVACY_DIR"] = tempfile.mkdtemp()
    privacy = load(PRIVACY, "nuxel_privacy_provider")
    d2 = tempfile.mkdtemp()
    privacy.CAMERA_DOC = os.path.join(d2, "camera.json")
    check(privacy.camera_capture_blocked() is True, "missing privacy file => camera blocked (fail closed)")
    open(privacy.CAMERA_DOC, "w").write('{"blocked": false}')
    check(privacy.camera_capture_blocked() is False, "explicit blocked=false => unblocked")
    open(privacy.CAMERA_DOC, "w").write("{broken")
    check(privacy.camera_capture_blocked() is True, "corrupt privacy file => camera blocked")
    open(privacy.CAMERA_DOC, "w").write('{"blocked": "false"}')
    check(privacy.camera_capture_blocked() is True, "non-boolean blocked => camera blocked")

    print()
    if FAILURES:
        print("%d CHECK(S) FAILED: %s" % (len(FAILURES), ", ".join(FAILURES)))
        return 1
    print("all checks PASS — portal ownership + fail-closed privacy (OFFLINE_TESTED)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
