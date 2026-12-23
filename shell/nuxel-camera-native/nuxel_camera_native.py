#!/usr/bin/env python3
"""GTK4 Camera. Only a verified provider may supply the preview.
Photos and finalized VP8/Opus clips go to the common bridge media store.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path
import tempfile
import threading
import time
import os
import subprocess
import sys

# Temporary per-application renderer until the handset GTK GL path is qualified.
# Explicit launcher settings can select GL for qualification.
os.environ.setdefault("GSK_RENDERER", "cairo")

import gi

gi.require_version("Gtk", "4.0")
try:
    gi.require_version("Adw", "1")
    from gi.repository import Adw
    _HAS_ADW = True
except (ValueError, ImportError):
    Adw = None
    _HAS_ADW = False
from gi.repository import Gdk, Gio, GLib, Gtk

APP_ID = "org.nuxel.CameraNative"
TOPOLOGY_PATH = "/var/lib/nuxel/camera-topology.json"

CALLER = "nuxel-camera"  # permission/launcher id, distinct from the GTK surface
STREAM_NODE = "org.nuxel.Camera.main"
# Bound the in-memory base64 transfer well below the system bus message cap.
MAX_CLIP = 32 * 1024 * 1024

# Never interpolate external names or paths into a gst-launch description.
PREVIEW = (
    # MISSION-13: the provider publishes 1920x1080 NV12 at the role's cadence
    # (rear roles ~30 fps, front_aux 24 fps); negotiating fixed caps here broke
    # every role but the old hardcoded rear-main mode.  Match format only and
    # let GStreamer adapt geometry/cadence from the node's real caps.
    "pipewiresrc name=camera ! video/x-raw,format=NV12 ! videoconvert ! video/x-raw,format=I420 ! tee name=t "
    "t. ! queue leaky=downstream max-size-buffers=1 ! jpegenc quality=90 ! "
    "appsink name=frames max-buffers=1 drop=true sync=false wait-on-eos=false"
)
RECORD = (
    " t. ! queue ! videoscale ! video/x-raw,width=960,pixel-aspect-ratio=1/1 ! "
    "vp8enc deadline=1 cpu-used=8 threads=3 target-bitrate=2500000 keyframe-max-dist=60 ! "
    "queue ! mux. pulsesrc name=mic ! queue ! audioconvert ! audioresample ! "
    "audio/x-raw,rate=48000,channels=1 ! opusenc ! queue ! mux. "
    "webmmux name=mux ! filesink name=clip"
)


def bridge_call(method, *args):
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    params = GLib.Variant("(" + "s" * (1 + len(args)) + ")", (CALLER, *args))
    raw = bus.call_sync("org.nuxel.Bridge", "/org/nuxel/Bridge", "org.nuxel.Bridge",
                        method, params, None, Gio.DBusCallFlags.NONE,
                        125000 if method == "RequestCapability" else 15000, None)
    return json.loads(raw.unpack()[0])


def authorize(record):
    for cap in (["camera:capture", "microphone"] if record else ["camera:capture"]):
        if bridge_call("RequestCapability", cap).get("state") != "granted":
            raise RuntimeError(f"Permission denied for {cap}")
    return live_source(record)


def live_source(record):
    status = bridge_call("CameraStatus")
    if (status.get("privacy_blocked") is not False
            or not bridge_call("CheckPermission", "camera:capture").get("granted")):
        raise RuntimeError("Camera unavailable or permission revoked")
    mic = None
    if record:
        device = bridge_call("CameraRecordingSource").get("device")
        if not device or device.endswith(".monitor"):
            raise RuntimeError("No permitted microphone. Check microphone privacy and input routing.")
        mic = device
    # MISSION-13 wake semantics: the provider STREAMOFFs the sensor after 5 s
    # without a consumer, which leaves the bridge verification marker stale even
    # though capture works.  Refusing here deadlocks the idle case (only a real
    # consumer connection wakes the engine and refreshes the marker).  Report the
    # verified flag instead; _start opens the stream first and confirms once real
    # frames flow.
    return {"verified": status.get("capture_verified") is True, "mic": mic}


def save(kind, data):
    if not data or len(data) > (MAX_CLIP if kind == "video" else 16 * 1024 * 1024):
        raise RuntimeError("Capture empty or too large")
    mime = "image/jpeg" if kind == "photo" else "video/webm"
    reply = bridge_call("CameraCapture", kind, mime, base64.b64encode(data).decode("ascii"))
    if not reply.get("success"):
        raise RuntimeError(reply.get("error", "Could not save capture"))
    return reply["capture"]["name"]


def read_topology() -> dict:
    try:
        with open(TOPOLOGY_PATH) as fh:
            doc = json.load(fh)
        return doc if isinstance(doc, dict) else {}
    except (OSError, ValueError):
        return {}


def bridge_camera_status() -> dict:
    """Best-effort read of the authoritative bridge camera status."""
    try:
        return bridge_call("CameraStatus")
    except Exception:
        return {}


def hardware_summary() -> dict:
    status = bridge_camera_status()
    if not status:
        topo = read_topology()
        nodes = topo.get("video_nodes") or []
        return {
            "present": bool(nodes),
            "capture_verified": False,
            "reason": "bridge unavailable; system snapshot shows %d /dev/video* node(s)" % len(nodes),
            "blocked": True,
        }
    present = bool(status.get("camera_present"))
    verified = present and status.get("capture_verified") is True and status.get("privacy_blocked") is False
    reason = status.get("detail") or "Waiting for a verified native camera source"
    if status.get("privacy_blocked") is not False:
        reason = "Camera privacy is blocking access"
    return {
        "present": present,
        "capture_verified": verified,
        "reason": reason,
        "blocked": not verified,
    }


class CameraNativeWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Nuxel Camera")
        self.set_default_size(420, 720)
        # A65-15: drop the redundant per-app titlebar; global navigation + the
        # in-window Close button remain the escape paths.
        self.set_decorated(False)
        self._generation = 0
        self._stream = self._temp = self._frame = None
        self._poll_id = 0
        self._recording = self._finishing = self._pending = False
        self._unverified_wake = False
        self._status_id = GLib.timeout_add_seconds(15, self._refresh_status_line)
        self.connect("close-request", self._on_close)
        self.connect("notify::is-active", self._focus_changed)
        self._build()

    def _build(self):
        hw = hardware_summary()

        if _HAS_ADW:
            root = Adw.ToolbarView()
            self.set_child(root)
            content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
            content.set_margin_top(8)
            content.set_margin_bottom(16)
            content.set_margin_start(16)
            content.set_margin_end(16)
            root.set_content(content)
        else:
            root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
            content = root
            self.set_child(root)

        # Native system bar: a native xdg_toplevel is a separate Wayland
        # surface and cannot render the PWA DOM status bar.  Keep the same
        # truthful status and a guaranteed exit here; the layer-shell nav dock
        # remains the authoritative Back/Home/Recents control.
        system_bar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        title = Gtk.Label(label="Nuxel Camera")
        title.set_xalign(0.0)
        self.status_label = Gtk.Label(label=self._status_line())
        self.status_label.set_xalign(0.0)
        self.status_label.set_hexpand(True)
        home = Gtk.Button(label="⌂")
        close = Gtk.Button(label="✕")
        for w in (title, self.status_label, home, close):
            system_bar.append(w)
        content.append(system_bar)
        home.connect("clicked", lambda _b: self._go_home())
        close.connect("clicked", lambda _b: self.close())
        self._picture = Gtk.Picture()
        self._picture.set_vexpand(True)
        self._picture.set_can_shrink(True)
        content.append(self._picture)
        self._message = Gtk.Label(label="Open the camera to preview" if hw["capture_verified"]
                                  else hw["reason"])
        self._message.set_wrap(True)
        content.append(self._message)
        self._active_indicator = Gtk.Label(label="● Camera active")
        self._active_indicator.set_visible(False)
        content.append(self._active_indicator)
        row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        row.set_halign(Gtk.Align.CENTER)
        self._open = Gtk.Button(label="Preview")
        self._photo = Gtk.Button(label="Photo")
        self._video = Gtk.Button(label="Record video")
        self._open.connect("clicked", lambda *_: self._request(False))
        self._photo.connect("clicked", self._take_photo)
        self._video.connect("clicked", self._toggle_video)
        for button in (self._open, self._photo, self._video):
            row.append(button)
        content.append(row)
        self._verified = hw["capture_verified"]
        self._buttons()

        # Collapsible technical diagnostics (the FIMC-IS/68-node detail).
        expander = Gtk.Expander(label="Technical diagnostics")
        detail = Gtk.Label(label=hw["reason"])
        detail.set_wrap(True)
        detail.set_xalign(0.0)
        expander.set_child(detail)
        content.append(expander)

        # Actions: bounded Retry, Photos, and an explicit Close escape.
        btn_row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        btn_row.set_halign(Gtk.Align.CENTER)
        retry = Gtk.Button(label="Retry camera")
        self._retry = retry
        retry.connect("clicked", lambda _b: self._refresh())
        btn_row.append(retry)
        photos = Gtk.Button(label="Open Photos")
        photos.connect("clicked", lambda _b: self._open_photos() if not self._recording else None)
        btn_row.append(photos)
        close = Gtk.Button(label="Close")
        close.connect("clicked", lambda _b: self.close())
        btn_row.append(close)
        content.append(btn_row)

    # -- real stream ----------------------------------------------------------
    def _buttons(self):
        available = not self._pending and not self._finishing
        if hasattr(self, "_active_indicator"):
            self._active_indicator.set_visible(self._stream is not None)
        # An idle provider expires its frame marker. Opening a consumer wakes
        # it; _policy_checked confirms the new marker before capture.
        self._open.set_sensitive(available and not self._stream)
        self._photo.set_sensitive(available and self._verified and self._frame is not None and not self._recording)
        self._video.set_sensitive(available and (self._frame is not None or self._recording))
        self._video.set_label("Stop" if self._recording else "Record video")
        if hasattr(self, "_retry"):
            self._retry.set_sensitive(available and not self._recording)

    def _async(self, work, done):
        generation = self._generation

        def deliver(value, error):
            if self._generation == generation:
                if error:
                    self._fail(error)
                else:
                    done(value)
            return False

        def worker():
            try:
                result = work()
            except Exception as exc:
                GLib.idle_add(deliver, None, str(exc) or "Camera operation failed")
            else:
                GLib.idle_add(deliver, result, None)
        threading.Thread(target=worker, daemon=True).start()

    def _request(self, record):
        self._stop_stream()
        self._pending = True
        self._buttons()
        self._message.set_text("Checking permission…")
        self._async(lambda: authorize(record), self._start)

    def _start(self, spec):
        self._pending = False
        if not self.is_active():
            self._fail("Return to Camera and tap Preview")
            return
        try:
            gi.require_version("Gst", "1.0")
            gi.require_version("GstApp", "1.0")
            from gi.repository import Gst, GstApp  # noqa: F401
            Gst.init(None)
            self._gst = Gst
            mic = spec["mic"]
            self._mic = mic
            self._recording = bool(mic)
            self._verified = False
            self._unverified_wake = not spec.get("verified")
            self._stream = Gst.parse_launch(PREVIEW + (RECORD if mic else ""))
            self._stream.get_by_name("camera").set_property("target-object", STREAM_NODE)
            if mic:
                self._temp = tempfile.TemporaryDirectory(prefix="nuxel-camera-")
                self._file = Path(self._temp.name) / "clip.webm"
                self._stream.get_by_name("clip").set_property("location", str(self._file))
                self._stream.get_by_name("mic").set_property("device", mic)
            self._frames = self._stream.get_by_name("frames")
            if self._stream.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
                raise RuntimeError("Could not start camera stream")
            self._last_frame = self._started = self._checked = time.monotonic()
            self._checking = False
            self._poll_id = GLib.timeout_add(50, self._poll)
            self._message.set_text("Waiting for camera frames…")
            self._buttons()
        except Exception as exc:
            self._fail(str(exc))

    def _poll(self):
        try:
            return self._poll_stream()
        except Exception as exc:
            self._fail(str(exc))
            return False

    def _poll_stream(self):
        gst = self._gst
        msg = self._stream.get_bus().pop_filtered(gst.MessageType.ERROR | gst.MessageType.EOS)
        if msg:
            if msg.type == gst.MessageType.ERROR:
                raise RuntimeError(msg.parse_error()[0].message)
            if not self._finishing or self._frame is None:
                raise RuntimeError("Camera ended before recording finished")
            self._stream.set_state(gst.State.NULL)
            if not self._file.is_file() or self._file.stat().st_size > MAX_CLIP:
                raise RuntimeError("Invalid clip size")
            data = self._file.read_bytes()
            self._stop_stream()
            self._save("video", data)
            return False
        now = time.monotonic()
        if self._finishing:
            if now - self._finishing > 8:
                raise RuntimeError("Video finalization timed out")
            return True
        sample = self._frames.try_pull_sample(0)
        if sample:
            buf = sample.get_buffer()
            self._frame = buf.extract_dup(0, buf.get_size())
            self._picture.set_paintable(Gdk.Texture.new_from_bytes(GLib.Bytes.new(self._frame)))
            self._last_frame = now
            self._buttons()
            if not self._pending:
                self._message.set_text(("Recording with microphone  %ds" % (now - self._started))
                                      if self._recording else "Live preview")
        if now - self._last_frame > 5:
            raise RuntimeError("Camera frames stalled")
        if self._unverified_wake and now - self._started > 10:
            raise RuntimeError("Camera unavailable")
        if not self._checking and now - self._checked > 1:
            self._checking = True
            self._async(lambda: live_source(self._recording), self._policy_checked)
        if now - self._checked > 5:
            raise RuntimeError("Privacy check timed out")
        if self._recording and (now - self._started > 75 or
                                (self._file.exists() and self._file.stat().st_size > MAX_CLIP - 2097152)):
            self._toggle_video()
        return True

    def _policy_checked(self, spec):
        if spec.get("mic") != self._mic:
            self._fail("Microphone routing changed")
            return
        verified = bool(spec.get("verified"))
        if not verified and not self._unverified_wake:
            self._fail("Camera unavailable or permission revoked")
            return
        if verified and self._unverified_wake and self._frame is not None:
            # Real frames are flowing and the bridge marker refreshed from them:
            # the wake is confirmed by genuine capture, not assumed.
            self._unverified_wake = False
            self._verified = True
        self._checking = False
        self._checked = time.monotonic()

    def _take_photo(self, *_):
        if self._verified and self._frame and time.monotonic() - self._last_frame < 1:
            self._save("photo", self._frame)

    def _save(self, kind, data):
        self._pending = True
        self._buttons()
        self._message.set_text("Saving…")

        def saved(name):
            self._pending = False
            self._buttons()
            self._message.set_text("Saved " + name)
        self._async(lambda: save(kind, data), saved)

    def _toggle_video(self, *_):
        if not self._recording:
            self._request(True)
        elif not self._finishing:
            self._finishing = time.monotonic()
            self._buttons()
            self._message.set_text("Finishing video…")
            if not self._stream.send_event(self._gst.Event.new_eos()):
                self._fail("Failed to finish video")

    def _fail(self, text):
        self._stop_stream()
        self._message.set_text(text)

    def _focus_changed(self, *_):
        if not self.is_active() and self._stream:
            self._fail("Camera paused. Unfinished video discarded.")

    def _status_line(self) -> str:
        try:
            wifi = open("/sys/class/net/wlan0/operstate").read().strip()
        except OSError:
            wifi = "unknown"
        battery = "?"
        for name in ("battery", "bq27541-0", "max77865-charger"):
            try:
                battery = open("/sys/class/power_supply/%s/capacity" % name).read().strip() + "%"
                break
            except OSError:
                continue
        return "%s  ·  Wi-Fi %s  ·  Battery %s" % (__import__("time").strftime("%H:%M"), wifi, battery)

    def _refresh_status_line(self):
        if getattr(self, "status_label", None) is not None:
            self.status_label.set_text(self._status_line())
        return True

    def _on_close(self, *_):
        if self._status_id:
            GLib.source_remove(self._status_id)
            self._status_id = 0
        self._stop_stream()
        return False

    def _stop_stream(self):
        self._generation += 1
        if self._poll_id:
            GLib.source_remove(self._poll_id)
            self._poll_id = 0
        if self._stream is not None:
            self._stream.set_state(self._gst.State.NULL)
            self._stream = None
        if self._temp:
            self._temp.cleanup()
            self._temp = None
        self._frame = self._frames = None
        self._verified = False
        self._picture.set_paintable(None)
        self._pending = self._recording = self._finishing = False
        self._buttons()

    def _go_home(self):
        env = dict(os.environ)
        env.setdefault("XDG_RUNTIME_DIR", "/run/nuxel-wayland")
        env.setdefault("WAYLAND_DISPLAY", "wayland-0")
        try:
            subprocess.Popen(["/usr/lib/nuxel/nuxel-foreign-toplevel", "home"],
                             env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            pass
        self.close()

    def _refresh(self):
        # Rebuild the content with a fresh status read; stop the old stream.
        self._stop_stream()
        self.set_child(None)
        self._build()

    def _open_photos(self):
        # Delegate to the standalone Photos PWA; never a second media database.
        try:
            subprocess.Popen(
                ["xdg-open", "http://127.0.0.1:8000/pwa/nuxel-apps/photos/index.html"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            pass


class CameraNativeApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID,
                         flags=Gio.ApplicationFlags.NON_UNIQUE)
        if _HAS_ADW:
            Adw.init()

    def do_activate(self):
        win = CameraNativeWindow(self)
        win.present()
        GLib.idle_add(lambda: (win._request(False), False)[1])


def main():
    app = CameraNativeApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
