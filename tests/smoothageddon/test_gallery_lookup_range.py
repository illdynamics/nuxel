#!/usr/bin/env python3
"""SMOOTHAGEDDON: Gallery MediaStore lookup + HTTP Range production path."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import types
import urllib.error
import urllib.request
from http.server import HTTPServer

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "services" / "nuxel-bridge" / "src"
sys.path.insert(0, str(SRC))

fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)))
    if not cond:
        fails.append(name)


def install_dbus_stub():
    class Raises:
        def __getattr__(self, name):
            def boom(*a, **k):
                raise RuntimeError("no D-Bus in this test")
            return boom

    dbus = types.ModuleType("dbus")
    dbus.exceptions = types.SimpleNamespace(DBusException=RuntimeError)
    dbus.Interface = lambda *a, **k: Raises()
    dbus.SystemBus = lambda *a, **k: Raises()
    dbus.SessionBus = lambda *a, **k: Raises()
    mainloop = types.ModuleType("dbus.mainloop")
    glib = types.ModuleType("dbus.mainloop.glib")
    glib.DBusGMainLoop = lambda *a, **k: None
    mainloop.glib = glib
    dbus.mainloop = mainloop
    sys.modules["dbus"] = dbus
    sys.modules["dbus.mainloop"] = mainloop
    sys.modules["dbus.mainloop.glib"] = glib


def load_api():
    install_dbus_stub()
    os.environ["NUXEL_HTTP_MODE"] = "dev"
    os.environ["NUXEL_HTTP_DEV_LOOPBACK_BYPASS"] = "1"
    spec = importlib.util.spec_from_file_location("gallery_range_api", SRC / "api.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    mod.APP_REGISTRY_PATH = str(ROOT / "pwa" / "nuxel-common" / "app-registry.json")
    # This host test must never ask the local system manager (nor prompt for
    # polkit credentials) to enumerate Flatpak apps while checking Gallery auth.
    mod.flatpak_provider = None
    mod.HTTP_MODE = "production"
    mod.DEV_LOOPBACK_BYPASS = False
    return mod


def http(base, path, *, headers=None):
    req = urllib.request.Request(base + path, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as res:
            return res.status, dict(res.headers), res.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


with tempfile.TemporaryDirectory(prefix="nuxel-gallery-range-") as td:
    root = Path(td) / "media"
    os.environ["NUXEL_MEDIA_DIR"] = str(root)
    import media_store
    store = media_store.MediaStore(str(root))
    payload = bytes(range(256)) * 8
    rec = store.save("video", payload, mime="video/webm")
    capture_id = rec["id"]

    api = load_api()
    class Keyring:
        @staticmethod
        def bind_request_identity(session, app_id):
            if session.get("app_id") != app_id:
                return {"success": False, "error": "identity_mismatch"}
            return None
    api._keyring_api = Keyring
    api.flatpak_provider = None
    api.SESSION_TOKENS.clear()
    api.SESSION_TOKENS["gallery-token"] = {
        "app_id": "org.nuxel.Photos", "issuer": "nuxel-launcher",
        "expires": time.time() + 300,
    }
    api.SESSION_TOKENS["home-token"] = {
        "app_id": "org.nuxel.Home", "issuer": "nuxel-launcher",
        "expires": time.time() + 300,
    }
    api.BridgeAPIHandler.server_token = None
    server = HTTPServer(("127.0.0.1", 0), api.BridgeAPIHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = "http://127.0.0.1:%d" % server.server_address[1]
    route = "/api/v1/gallery/camera-media?id=" + capture_id
    try:
        status, _h, body = http(base, route)
        check("unauthenticated Gallery media request is refused (401)",
              status == 401 and b"unauthorized" in body, (status, body[:80]))

        status, _h, body = http(base, route, headers={"Authorization": "Bearer home-token"})
        check("a non-Gallery app token is refused by Gallery authorization (403)",
              status == 403 and b"gallery_identity_required" in body, (status, body[:120]))

        status, headers, body = http(base, route, headers={
            "Authorization": "Bearer gallery-token", "Range": "bytes=10-19"})
        check("bounded Range returns exact 206 bytes and Content-Range",
              status == 206 and body == payload[10:20]
              and headers.get("Content-Range") == "bytes 10-19/%d" % len(payload)
              and headers.get("Content-Length") == "10", (status, headers, len(body)))

        status, headers, body = http(base, route + "&t=gallery-token", headers={"Range": "bytes=-16"})
        check("suffix Range returns the final bytes for the query-bound Gallery token",
              status == 206 and body == payload[-16:]
              and headers.get("Content-Range") == "bytes %d-%d/%d" % (
                  len(payload) - 16, len(payload) - 1, len(payload)),
              (status, headers, len(body)))

        status, headers, body = http(base, route, headers={
            "Authorization": "Bearer gallery-token", "Range": "bytes=250-"})
        check("open-ended Range returns the bounded tail",
              status == 206 and body == payload[250:] and headers.get("Content-Length") == str(len(payload) - 250),
              (status, headers, len(body)))

        status, headers, body = http(base, route, headers={
            "Authorization": "Bearer gallery-token", "Range": "bytes=999999-"})
        check("out-of-range request returns 416 with the real size",
              status == 416 and headers.get("Content-Range") == "bytes */%d" % len(payload),
              (status, headers, body[:120]))

        status, headers, body = http(base, route, headers={"Authorization": "Bearer gallery-token"})
        check("plain Gallery media GET streams the complete file (200)",
              status == 200 and body == payload and headers.get("Accept-Ranges") == "bytes",
              (status, headers, len(body)))

        # Lookup/playback never rewrites the metadata index.
        index_before = os.stat(store.index_path).st_mtime_ns
        status, _h, body = http(base, route, headers={
            "Authorization": "Bearer gallery-token", "Range": "bytes=0-7"})
        check("repeated Range lookup does not rewrite the media index",
              status == 206 and body == payload[:8]
              and os.stat(store.index_path).st_mtime_ns == index_before)

        # A symlink in the watched media folder is never exposed by the HTTP route.
        outside = Path(td) / "outside.mp4"
        outside.write_bytes(b"NOT-IN-THE-MEDIA-STORE")
        os.makedirs(store.video_dir, exist_ok=True)
        os.symlink(outside, Path(store.video_dir) / "escape.mp4")
        status, _h, body = http(base, "/api/v1/gallery/camera-media?id=escape.mp4",
                                headers={"Authorization": "Bearer gallery-token"})
        check("HTTP Gallery media route refuses a symlink escape as 404",
              status == 404 and b"capture not found" in body, (status, body[:120]))
        os.unlink(Path(store.video_dir) / "escape.mp4")

        # Deleting the real file is reflected immediately without rewriting index.
        os.unlink(rec["path"])
        index_after_delete = os.stat(store.index_path).st_mtime_ns
        status, _h, body = http(base, route, headers={"Authorization": "Bearer gallery-token"})
        check("deleted capture is refused immediately (404) without an index write",
              status == 404 and b"capture not found" in body
              and os.stat(store.index_path).st_mtime_ns == index_after_delete,
              (status, body[:120]))
    finally:
        server.shutdown()
        server.server_close()

print("\n%d failing check(s)" % len(fails))
sys.exit(1 if fails else 0)
