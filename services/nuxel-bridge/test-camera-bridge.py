#!/usr/bin/env python3
"""Offline unit tests: bridge camera verbs + file-backed media store (A52).

Guards the A52 camera-storage contract end to end (no D-Bus daemon, no handset):
permission gating (deny -> no file), base64 capture -> real file -> list -> open
-> delete, honest NO_CAMERA status, and the HTTP verb/arg wiring for
camera.status/open/delete.  Uses inert dbus/gi stubs so bridge.py imports on a
host with no dbus package.
"""
from __future__ import annotations

import base64
import json
import importlib.util
import os
import shutil
import sys
import tempfile
import types
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
BRIDGE_SRC = os.path.join(HERE, "src", "bridge.py")
API_SRC = os.path.join(HERE, "src", "api.py")

FAILURES: list = []


def check(cond: bool, msg: str) -> None:
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        FAILURES.append(msg)


def install_stubs() -> None:
    dbus = types.ModuleType("dbus")

    class _DBusException(Exception):
        def __init__(self, *a, **k):
            super().__init__(*(a or ("failed",)))
        def get_dbus_name(self):
            return "org.freedesktop.DBus.Error.Failed"

    exceptions = types.ModuleType("dbus.exceptions")
    exceptions.DBusException = _DBusException
    exceptions.NameExistsException = type("NameExistsException", (_DBusException,), {})
    dbus.exceptions = exceptions
    dbus.DBusException = _DBusException
    dbus.PROPERTIES_IFACE = "org.freedesktop.DBus.Properties"
    dbus.types = types.SimpleNamespace(
        String=lambda *a, **k: str(a[0]) if a else "",
    )
    dbus.ByteArray = bytearray
    dbus.String = str
    dbus.Boolean = bool
    dbus.Int32 = int
    dbus.ObjectPath = str
    dbus.Dictionary = lambda *a, **k: dict(a[0]) if a else {}

    class _Any:
        def __getattr__(self, name):
            def _boom(*a, **k):
                raise RuntimeError("no D-Bus in this test: %s" % name)
            return _boom

    dbus.Interface = lambda obj, name: obj
    dbus.SystemBus = lambda *a, **k: _Any()

    service = types.ModuleType("dbus.service")
    def method(iface, in_signature=None, out_signature=None):
        def deco(fn):
            fn._dbus_in_signature = in_signature
            fn._dbus_out_signature = out_signature
            return fn
        return deco
    def signal(iface, signature=None):
        def deco(fn):
            return fn
        return deco
    class Object:
        def __init__(self, *a, **k):
            pass
    class BusName:
        def __init__(self, *a, **k):
            pass
    service.method = method
    service.signal = signal
    service.Object = Object
    service.BusName = BusName
    dbus.service = service

    mainloop = types.ModuleType("dbus.mainloop")
    glib = types.ModuleType("dbus.mainloop.glib")
    glib.DBusGMainLoop = lambda *a, **k: None
    mainloop.glib = glib
    dbus.mainloop = mainloop

    gi = types.ModuleType("gi")
    repo = types.ModuleType("gi.repository")
    class _GLib:
        class MainLoop:
            def __init__(self, *a, **k):
                pass
            def run(self, *a, **k):
                pass
            def quit(self, *a, **k):
                pass
    repo.GLib = _GLib()
    gi.repository = repo

    sys.modules["dbus"] = dbus
    sys.modules["dbus.exceptions"] = exceptions
    sys.modules["dbus.service"] = service
    sys.modules["dbus.mainloop"] = mainloop
    sys.modules["dbus.mainloop.glib"] = glib
    sys.modules["gi"] = gi
    sys.modules["gi.repository"] = repo


def load(module_name, path):
    spec = importlib.util.spec_from_file_location(module_name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_preview_revocation(root):
    # A stalled subprocess supplies no media. Revocation must still stop it.
    api = load("camera_api_under_test", API_SRC)
    handler = object.__new__(api.BridgeAPIHandler)
    app = "org.nuxel.CameraPWA"
    handler._session_token = lambda: {"app_id": app}
    handler.headers = {}
    handler.send_response = handler.send_header = handler.end_headers = mock.Mock()
    handler.wfile = mock.Mock()
    helper = os.path.join(root, "silent.py")
    with open(helper, "w") as out:
        out.write("import time\ntime.sleep(4)\n")
    status = {"success": True, "camera_present": True, "privacy_blocked": False}
    for reason in ({"granted": False}, {"error": "unavailable"},
                   dict(status, privacy_blocked=True)):
        replies = [{"granted": True}, status]
        if "privacy_blocked" in reason:
            replies.append({"granted": True})
        replies.append(reason)
        handler._call_bridge = mock.Mock(side_effect=replies)
        with mock.patch.dict(os.environ, NUXEL_CAMERA_PREVIEW_HELPER=helper):
            handler._send_camera_live_stream()
        calls = handler._call_bridge.call_args_list
        check(len(calls) == len(replies) and
              calls[2] == mock.call("CheckPermission", app, "camera:capture")
              and not handler._CAM_LIVE_HELPERS and not handler.wfile.write.called,
              "stalled preview releases on policy change %r" % reason)


def check_recording_revocation(root):
    api = load("camera_rec_api", API_SRC)
    handler = object.__new__(api.BridgeAPIHandler)
    app = "org.nuxel.CameraPWA"
    handler.headers = {}
    handler.path = "/api/v1/camera/record/stream?recording_id=clip&t=page"
    handler.client_address = ("127.0.0.1", 1)
    with mock.patch.object(api.logger, "info") as info:
        handler.log_message("%s", handler.path)
        check("page" not in info.call_args.args[-1], "recording request log omits session token")
    api.SESSION_TOKENS["page"] = {"app_id": app, "expires": api.time.time() + 60}
    check(handler._camera_rec_identity(media=True)[0] == app and
          handler._camera_rec_identity()[0] is None, "media session cannot issue recording controls")
    handler.headers["Authorization"] = "Bearer invalid"
    check(handler._camera_rec_identity(media=True)[0] is None, "invalid header never falls back to query")
    handler.headers.clear()
    api.SESSION_TOKENS["page"]["app_id"] = "org.nuxel.Photos"
    check(handler._camera_rec_identity(media=True)[0] is None, "unrelated app cannot view recording")
    api.SESSION_TOKENS["page"].update(app_id=app, expires=0)
    check(handler._camera_rec_identity(media=True)[0] is None, "expired recording token fails closed")
    status = {"role": "front_aux", "success": True, "camera_present": True,
              "privacy_blocked": False}
    mic = {"success": True, "device": "microphone"}
    allow = {"granted": True}
    for replies in ([{"granted": False}], [allow, dict(status, privacy_blocked=True)],
                    [allow, status, {"success": False}], [allow, dict(status, role="rear_main"), mic]):
        proc = mock.Mock()
        proc.wait.side_effect = [api.subprocess.TimeoutExpired("idle", 1), 0]
        proc.poll.return_value = None
        meta = dict(state="recording", role="front_aux", device="microphone", app_id=app, proc=proc)
        for key in ("part", "fifo", "stream"):
            meta[key] = os.path.join(root, key)
            open(meta[key], "wb").close()
        handler._CAM_REC_ACTIVE.add(app)
        handler._call_bridge = mock.Mock(side_effect=replies)
        handler._watch_camera_recording(meta)
        check(proc.terminate.call_count == 1 and meta["state"] == "discarded"
              and app not in handler._CAM_REC_ACTIVE
              and not any(os.path.exists(meta[k]) for k in ("part", "fifo", "stream")),
              "recorder retires on consent or role loss without a browser stop")
    handler._call_bridge = mock.Mock(side_effect=[allow, status, mic])
    check(handler._recording_allowed(meta), "same authorized sources remain eligible")
    meta.update(state="recording", started=api.time.monotonic() - 300)
    proc.wait.side_effect = [0]
    handler._call_bridge = mock.Mock(side_effect=[allow, status, mic])
    with mock.patch.object(api.time, "sleep", side_effect=lambda _: meta.update(state="finalizing")):
        handler._watch_camera_recording(meta)
    check(meta["state"] == "finalizing", "clean five-minute EOS can still be saved")
    meta.update(state="finalizing")
    handler._watch_camera_recording(meta)
    check(meta["state"] == "finalizing", "normal stop owns EOS and publication")


def main() -> int:
    install_stubs()
    sys.path.insert(0, os.path.join(HERE, "src"))
    root = tempfile.mkdtemp(prefix="nuxel-camera-bridge-test-")
    os.environ["NUXEL_MEDIA_DIR"] = root
    os.environ["NUXEL_PERMISSIONS_DIR"] = os.path.join(root, "permissions")
    # Privacy remains fail-closed in production; this fixture is the explicit
    # owner-unblocked state required to exercise the capture store itself.
    policy = os.path.join(root, "camera-policy.json")
    with open(policy, "w") as fh:
        json.dump({"blocked": False}, fh)
    os.environ["NUXEL_CAMERA_POLICY"] = policy
    try:
        check_preview_revocation(root)
        check_recording_revocation(root)
        bridge = load("bridge_under_test", BRIDGE_SRC)
        svc = bridge.NuxelBridgeService(None, "/org/nuxel/Bridge")

        app = "org.nuxel.CameraPWA"
        os.makedirs(bridge.PERMISSIONS_DIR, exist_ok=True)
        path = os.path.join(bridge.PERMISSIONS_DIR, app + ".json")
        delegates = {"camera:preview": {"duration": "session"},
                     "camera:capture": {"duration": "session"}}
        for decision in ({"duration": "always"}, {"decision": "deny"}):
            with open(path, "w") as fh:
                json.dump(dict(delegates, camera=decision), fh)
            status = json.loads(svc.CameraStatus(app))
            check(status["preview_allowed"] == ("decision" not in decision),
                  "Camera Web status follows its own grant")
            for cap in delegates:
                result = json.loads(svc.CheckPermission(app, cap))
                check(result["granted"] == ("decision" not in decision),
                      f"{cap} follows live camera decision {decision}")
        os.unlink(path)

        # 1. honest status: no /dev/video nodes in this sandbox -> NO_CAMERA, never verified
        status = bridge.json.loads(svc.CameraStatus("org.nuxel.Camera"))
        check(status.get("capture_verified") is False, "camera status never claims a verified frame")
        check(status.get("success") is True, "camera status responds")

        # 2. permission deny -> no capture, no file
        denied = bridge.json.loads(svc.CameraCapture("org.nuxel.Camera", "photo", "image/jpeg",
                                                      base64.b64encode(b"DENIED").decode()))
        check(denied.get("success") is False and denied.get("error_code") == "PERMISSION_DENIED",
              "capture denied without camera:capture grant")
        check(len(svc.media.list()) == 0, "denied capture writes no file")

        # 3. grant -> capture -> real file -> list -> open -> delete round trip
        # The camera privacy gate is a separate owner switch; this test is about
        # the capture store and cannot pass with the privacy block engaged.
        # Report that honestly by exercising the store only when the block is
        # clearly OFF in the test environment; otherwise fail with the reason.
        if bridge.privacy_provider is not None and bridge.privacy_provider.camera_capture_blocked():
            check(False, "camera privacy gate is OFF for the capture-store round trip "
                         "(enable it in Settings / remove the test override)")
            print("\nbridge-camera: %d failure(s)" % len(FAILURES))
            return 1
        # Grants are stored under canonical capability ids (PenGuru G0).
        svc.capability_grants["org.nuxel.Camera"] = {
            bridge.resolve_capability("camera:capture"): "always",
            bridge.resolve_capability("camera:preview"): "always"}
        jpeg = b"\xff\xd8\xff\xe0" + b"REALJPEGBYTES" * 64
        # A missing privacy provider must deny even an explicitly granted app.
        saved_provider = bridge.privacy_provider
        try:
            bridge.privacy_provider = None
            unavailable = bridge.json.loads(svc.CameraCapture(
                "org.nuxel.Camera", "photo", "image/jpeg", ""))
            check(unavailable.get("error_code") == "CAMERA_PRIVACY_BLOCKED",
                  "missing privacy provider fails closed")
            check(bridge.json.loads(svc.CameraStatus("org.nuxel.Camera")).get("privacy_blocked") is True,
                  "missing privacy provider reports blocked status")
            check(len(svc.media.list()) == 0, "missing privacy provider writes no capture")
            class BrokenPrivacy:
                @staticmethod
                def camera_capture_blocked():
                    raise RuntimeError("privacy policy unavailable")
            bridge.privacy_provider = BrokenPrivacy()
            unavailable = bridge.json.loads(svc.CameraCapture(
                "org.nuxel.Camera", "photo", "image/jpeg", ""))
            check(unavailable.get("error_code") == "CAMERA_PRIVACY_BLOCKED",
                  "privacy provider exception fails closed")
        finally:
            bridge.privacy_provider = saved_provider

        cap = bridge.json.loads(svc.CameraCapture("org.nuxel.Camera", "photo", "image/jpeg",
                                                   base64.b64encode(jpeg).decode()))
        check(cap.get("success") is True, "granted capture succeeds")
        cid = cap["capture"]["id"]
        check(cid.endswith(".jpg"), "capture id carries .jpg extension")

        listed = bridge.json.loads(svc.CameraListCaptures("org.nuxel.Camera", "photo"))
        check(listed.get("count") == 1, "list returns the one captured photo")
        check(listed["captures"][0]["id"] == cid, "list id matches capture")
        check("data_b64" not in listed["captures"][0], "list never returns base64 pixel data")

        opened = bridge.json.loads(svc.CameraOpen("org.nuxel.Camera", cid))
        check(opened.get("success") is True, "open returns the capture")
        check(base64.b64decode(opened["capture"]["data_b64"]) == jpeg, "open returns original bytes")

        # The inline-open path must bound memory from metadata before reading a
        # large file (HTTP Gallery playback streams separately with Range).
        os.makedirs(svc.media.photo_dir, exist_ok=True)
        big_path = os.path.join(svc.media.photo_dir, "oversized-inline.jpg")
        with open(big_path, "wb") as fh:
            fh.truncate(bridge.media_store.MAX_PHOTO_BYTES * 2 + 1)
        big = bridge.json.loads(svc.CameraOpen("org.nuxel.Camera", "oversized-inline.jpg"))
        check(big.get("error_code") == "PAYLOAD_TOO_LARGE",
              "CameraOpen rejects oversized capture from metadata before reading")
        os.unlink(big_path)

        deleted = bridge.json.loads(svc.CameraDelete("org.nuxel.Camera", cid))
        check(deleted.get("success") is True, "delete succeeds")
        check(bridge.json.loads(svc.CameraListCaptures("org.nuxel.Camera", "photo")).get("count") == 0,
              "delete removes the file from the store")

        # 4. video gets honest .webm extension (never mis-extensioned)
        webm = b"\x1a\x45\xdf\xa3" + b"WEBM" * 64
        blocked = bridge.json.loads(svc.CameraCapture("org.nuxel.Camera", "video", "video/webm",
                                                      base64.b64encode(webm).decode()))
        check(blocked.get("error_code") == "MICROPHONE_BLOCKED", "camera grant cannot authorize a mic")
        from unittest.mock import patch
        from types import SimpleNamespace
        svc.capability_grants["org.nuxel.Camera"]["microphone"] = "always"
        privacy = bridge.privacy_provider
        privacy.MIC_DOC = os.path.join(root, "microphone.json")
        with open(privacy.MIC_DOC, "w") as fh:
            json.dump({"enabled": True}, fh)
        def pactl(argv):
            output = {"get-default-source": "test-mic", "get-source-mute": "Mute: no",
                      "list": "1\ttest-mic\tmodule-alsa"}
            return SimpleNamespace(returncode=0, stdout=output[argv[1]])
        with patch.object(privacy, "_run", pactl):
            dev = json.loads(svc.CameraRecordingSource("org.nuxel.Camera"))
            check(dev["device"] == "test-mic", "permitted default input is selected")
            vcap = bridge.json.loads(svc.CameraCapture("org.nuxel.Camera", "video", "video/webm;codecs=vp8,opus",
                                                    base64.b64encode(webm).decode()))
        check(vcap.get("success") is True and vcap["capture"]["id"].endswith(".webm"),
              "video/webm saves as .webm")

        # 5. D-Bus signatures match the contract
        check(svc.CameraCapture._dbus_in_signature == "ssss", "CameraCapture in_signature ssss")
        check(svc.CameraListCaptures._dbus_in_signature == "ss", "CameraListCaptures in_signature ss")
        check(svc.CameraOpen._dbus_in_signature == "ss", "CameraOpen in_signature ss")
        check(svc.CameraDelete._dbus_in_signature == "ss", "CameraDelete in_signature ss")
        check(svc.CameraStatus._dbus_in_signature == "s", "CameraStatus in_signature s")

        # 6. Mission 24A §14: shared preference contract through the bridge
        os.environ["NUXEL_CAMERA_REPO"] = os.path.abspath(os.path.join(HERE, "..", ".."))
        os.environ["NUXEL_CAMERA_PREFERENCES"] = os.path.join(root, "camera-preferences.json")
        # The camera app ids are the canonical PWA/GTK identities (CAMERA_APP_IDS).
        svc.capability_grants["nuxel-camera"] = {
            bridge.resolve_capability("camera:capture"): "always"}
        got = bridge.json.loads(svc.CameraGetPreferences("nuxel-camera"))
        check(got.get("success") is True and got.get("schema") == 1
              and len(got.get("cameras", {})) == 5,
              "CameraGetPreferences serves schema v1 with all five cameras")
        front = got["cameras"].get("front_main", {})
        check(front.get("mirror_preview") is True,
              "model-derived front preview mirror default is ON")
        rear = got["cameras"].get("rear_main", {})
        check((rear.get("mirror_preview"), rear.get("mirror_photo"),
               rear.get("mirror_video")) == (False, False, False),
              "rear mirror defaults are OFF/OFF/OFF")
        setres = bridge.json.loads(svc.CameraSetPreferences(
            "nuxel-camera", "rear_wide",
            bridge.json.dumps({"preview_mode": "3P9-A10", "mirror_photo": True})))
        check(setres.get("success") is True and setres["entry"]["preview_mode"] == "3P9-A10"
              and setres["entry"]["mirror_photo"] is True,
              "CameraSetPreferences merges explicit per-camera patch")
        got2 = bridge.json.loads(svc.CameraGetPreferences("nuxel-camera"))
        check(got2["cameras"]["rear_wide"]["preview_mode"] == "3P9-A10",
              "preferences persist across calls (atomic store)")
        bad = bridge.json.loads(svc.CameraSetPreferences(
            "nuxel-camera", "rear_wide", bridge.json.dumps({"telepathy": True})))
        check(bad.get("success") is False and bad.get("error_code") == "PREFERENCE_REJECTED",
              "unknown preference key fails closed")
        denied = bridge.json.loads(svc.CameraGetPreferences("org.nuxel.Dialer"))
        check(denied.get("error_code") == "PERMISSION_DENIED",
              "non-camera app is denied the preference contract")
        check(svc.CameraGetPreferences._dbus_in_signature == "s", "CameraGetPreferences in_signature s")
        check(svc.CameraSetPreferences._dbus_in_signature == "sss", "CameraSetPreferences in_signature sss")

        print("\nbridge-camera: %d failure(s)" % len(FAILURES))
        return 1 if FAILURES else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
