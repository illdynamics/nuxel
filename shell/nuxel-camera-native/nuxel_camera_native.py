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
import uuid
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
from gi.repository import Gdk, Gio, GLib, Graphene, Gtk

APP_ID = "org.nuxel.CameraNative"
TOPOLOGY_PATH = "/var/lib/nuxel/camera-topology.json"

CALLER = "nuxel-camera"  # permission/launcher id, distinct from the GTK surface
STREAM_NODE = "org.nuxel.Camera.main"
ROLES = (
    ("rear_main", "Rear main · S5K2L4"),
    ("rear_wide", "Rear ultrawide · S5K3P9"),
    ("rear_tele", "Rear telephoto · S5K3M3"),
    ("front_main", "Front 1× · S5K3J1"),
    ("front_aux", "Front auxiliary · S5K4HA"),
)


def wired_roles(model=None, data=None):
    """One selector source for both front apps; Wide requires optical proof."""
    data = data or (model.data if model is not None else {})
    entry = (data.get("interfaces") or {}).get("front_aux") or {}
    # A model may change this only with qualified, artifact-bound device data.
    wide = bool(entry.get("wide_label_enabled") is True and
                (data.get("optical_evidence") or {}).get("wide_label_enabled") is True and
                (data.get("optical_evidence") or {}).get("wider_than_front_main")
                in ("VERIFIED_PHYSICAL_PAIR", "VERIFIED_SAME_POSITION_HORIZONTAL"))
    aux = "Front Wide" if wide else (entry.get("auxiliary_label") or "Front auxiliary")
    return tuple((role, (label + " · " + sensor))
                 for role, label, sensor in (
                     ("rear_main", "Rear main", "S5K2L4"),
                     ("rear_wide", "Rear ultrawide", "S5K3P9"),
                     ("rear_tele", "Rear telephoto", "S5K3M3"),
                     ("front_main", "Front 1×", "S5K3J1"),
                     ("front_aux", aux, "S5K4HA"),
                 ))
# Bound the in-memory base64 transfer well below the system bus message cap.
MAX_CLIP = 32 * 1024 * 1024
# Mission 15: the system bus max_message_size is 10 MB (org.nuxel.Bridge.conf),
# so a finalized MP4 longer than ~28 s cannot travel as a base64 D-Bus string
# (the bus closes the client connection).  Longer videos are written by the
# GStreamer filesink straight into the shared same-filesystem staging directory
# (root:nuxel 1770, provided by tmpfiles.d) and published by NAME through the
# bridge's CameraCaptureFile D-Bus method (atomic os.replace, no payload, no
# full-file copy).  The canonical media store bound is 512 MiB.
STAGING_DIR = os.environ.get("NUXEL_CAMERA_STAGING_DIR") or "/var/lib/nuxel/media/.staging"
MAX_STAGED_CLIP = 512 * 1024 * 1024

# Mission 24A §15: one shared capability model and preference contract serve the
# GTK, PWA and bridge surfaces. A missing model degrades gracefully to the
# legacy fixed-cadence provider path with an honest message; nothing is
# fabricated. Hardware gates are armed by kernel module params at boot; the UI
# reflects them via NUXEL_CAMERA_GATES (comma-separated armed gate names).
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "nuxel-camera-portal"))
try:
    from nuxel_camera_caps import load_model, ProfileUnavailable
    CAMERA_MODEL = load_model(os.environ.get("NUXEL_CAMERA_CAPABILITY_MODEL") or None)
except Exception:
    CAMERA_MODEL = None
    ProfileUnavailable = None
try:
    from nuxel_camera_prefs import PreferenceStore
    CAMERA_PREFS = PreferenceStore(model=CAMERA_MODEL)
except Exception:
    CAMERA_PREFS = None

PROFILE_ORDER = ("balanced", "performance", "maximum_quality",
                 "high_resolution_video", "slow_motion", "low_power",
                 "pro_custom")
PROFILE_LABELS = {
    "balanced": "Balanced",
    "performance": "Performance",
    "maximum_quality": "Maximum quality",
    "high_resolution_video": "High-resolution video",
    "slow_motion": "Slow motion",
    "low_power": "Low power",
    "pro_custom": "Pro / custom",
}


def _gates():
    armed = set(filter(None, os.environ.get("NUXEL_CAMERA_GATES", "").split(",")))
    return {"rear_main_60": "rear_main_60" in armed,
            "maximum_modes": "maximum_modes" in armed}


def _mirror_flip(enabled):
    """User mirroring is applied in final upright coordinates at the chosen
    boundary only; canonical mounting correction stays at the provider."""
    return "videoflip method=horizontal-flip ! " if enabled else ""


def _staged_recording_target():
    """Return (final_path, work_path, staged_name) for a new video recording.

    The file is written to ``<nonce>.part`` in the shared staging directory and
    renamed to ``<nonce>.mp4`` only after the muxer finalized the moov atom, so
    the bridge never sees a half-written clip under a publishable name.  If the
    staging directory is unavailable (e.g. host test-suite), return None and
    the caller falls back to the in-memory base64 path.
    """
    try:
        if not os.path.isdir(STAGING_DIR):
            return None
        # Bounded orphan sweep: a hard-killed app cannot clean its own staged
        # clip; drop stale entries (> 1 h) so .staging never grows unbounded.
        try:
            now = time.time()
            for nm in os.listdir(STAGING_DIR):
                if not (nm.startswith("nuxel-cam-") and
                        (nm.endswith(".part") or nm.endswith(".mp4"))):
                    continue
                p = os.path.join(STAGING_DIR, nm)
                try:
                    st = os.lstat(p)
                except OSError:
                    continue
                if now - st.st_mtime > 3600 and os.path.isfile(p) and not os.path.islink(p):
                    try:
                        os.unlink(p)
                    except OSError:
                        pass
        except OSError:
            pass
        name = "nuxel-cam-" + uuid.uuid4().hex[:20]
        final = os.path.join(STAGING_DIR, name + ".mp4")
        work = os.path.join(STAGING_DIR, name + ".part")
        # O_EXCL reservation: never reuse an existing staged path.
        fd = os.open(work, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        return final, work, name + ".mp4"
    except OSError:
        return None

# Never interpolate external names or paths into a gst-launch description.
def build_preview_pipeline(preview_mirror=False, photo_mirror=False):
    # MISSION-13: the provider publishes NV12 at the role's cadence; match
    # format only and let GStreamer adapt geometry/cadence from real caps.
    # Mission 24A §13: preview mirroring feeds the display branch only; the
    # independent still branch carries its own (separate) user mirror flag so
    # saved photos never inherit a viewer-only transform, and vice versa.
    return (
        "pipewiresrc name=camera ! video/x-raw,format=NV12 ! videoconvert ! "
        "video/x-raw,format=I420 ! tee name=t "
        "t. ! queue leaky=downstream max-size-buffers=1 ! " + _mirror_flip(preview_mirror) +
        "jpegenc quality=90 ! "
        "appsink name=frames max-buffers=1 drop=true sync=false wait-on-eos=false "
        "t. ! queue leaky=downstream max-size-buffers=1 ! " + _mirror_flip(photo_mirror) +
        "jpegenc quality=92 ! "
        "appsink name=still max-buffers=1 drop=true sync=false wait-on-eos=false"
    )


PREVIEW = build_preview_pipeline()
# Mission 15/22B: the installed GStreamer package provides realtime VP8 and
# OpenH264, but OpenH264 cannot sustain the 1080p capture cadence on this
# handset.  Keep the interoperable A/V recording shape and use the measured
# realtime VP8 encoder for the camera clip; it remains a software encoder,
# never a hardware codec.  The two tee branches share the GStreamer pipeline
# clock and the muxer finalizes on EOS before the bridge publishes the file.
def build_record_pipeline(video_mirror=False):
    # Mission 24A §13: recorded-video mirroring is a third independent control,
    # applied to the encoded branch in upright coordinates (software VP8 path;
    # MFC/hardware codec remains deferred).
    return (
    " t. ! queue max-size-buffers=4 max-size-bytes=0 max-size-time=0 ! " + _mirror_flip(video_mirror) +
    "vp8enc deadline=1 cpu-used=8 threads=4 target-bitrate=4000000 ! "
    "queue ! mux. pulsesrc name=mic ! queue max-size-buffers=5 ! audioconvert ! "
    "audioresample ! audio/x-raw,rate=48000,channels=2,format=S16LE ! "
    "opusenc bitrate=128000 ! queue ! mux.audio_0 webmmux name=mux ! "
    "filesink name=clip"
    )


RECORD = build_record_pipeline()


def bridge_call(method, *args):
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    params = GLib.Variant("(" + "s" * (1 + len(args)) + ")", (CALLER, *args))
    raw = bus.call_sync("org.nuxel.Bridge", "/org/nuxel/Bridge", "org.nuxel.Bridge",
                        method, params, None, Gio.DBusCallFlags.NONE,
                        125000 if method == "RequestCapability" else
                        (40000 if method == "CameraSelectRole" else 15000), None)
    return json.loads(raw.unpack()[0])


def camera_remote():
    """Request the desktop portal's restricted connection after app consent."""
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    reply, fds = bus.call_with_unix_fd_list_sync(
        "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop",
        "org.freedesktop.portal.Camera", "OpenPipeWireRemote",
        GLib.Variant("(a{sv})", ({},)), GLib.VariantType.new("(h)"),
        Gio.DBusCallFlags.NONE, 5000, None, None)
    handle, = reply.unpack()
    if fds is None or handle < 0 or handle >= fds.get_length():
        raise RuntimeError("Camera portal returned no connection")
    return fds.get(handle)


def authorize(record):
    caps = ["camera:capture", "microphone"] if record else ["camera:capture"]
    for cap in caps:
        if bridge_call("RequestCapability", cap).get("state") != "granted":
            raise RuntimeError(f"Permission denied for {cap}")
        # A grant may be revoked after the provider was opened.  CheckPermission
        # is the live, fail-closed gate used by recording and privacy status.
        if not bridge_call("CheckPermission", cap).get("granted"):
            raise RuntimeError(f"Permission revoked for {cap}")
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
    return {"verified": status.get("capture_verified") is True, "mic": mic,
            "role": status.get("role"),
            "runtime_generation": status.get("runtime_generation"),
            "frame_ns": status.get("verified_frame_monotonic_ns") or 0}


def save(kind, data, *, width=None, height=None, orientation=None, camera=None, duration=None):
    if not data or len(data) > (MAX_CLIP if kind == "video" else 16 * 1024 * 1024):
        raise RuntimeError("Capture empty or too large")
    mime = "image/jpeg" if kind == "photo" else "video/mp4"
    reply = bridge_call("CameraCapture", kind, mime, base64.b64encode(data).decode("ascii"))
    if not reply.get("success"):
        raise RuntimeError(reply.get("error", "Could not save capture"))
    capture_name = reply["capture"]["name"]
    if kind == "video":
        _update_video_meta(capture_name, width=width, height=height, orientation=orientation,
                           camera=camera, duration=duration)
    return capture_name


def _update_video_meta(capture_name, *, width=None, height=None, orientation=None,
                       camera=None, duration=None):
    try:
        # D-Bus signature sssssss: every argument must be a string, so the
        # numeric width/height from the role table are stringified here.
        bridge_call("CameraCaptureMeta", capture_name, str(width or ""), str(height or ""),
                    str(orientation or "portrait"), str(camera or ""), str(duration or 0))
    except Exception:
        # The completed MP4 is already atomically published; metadata is
        # best-effort and must not turn a valid recording into a failure.
        pass


def save_staged_video(staged_name, *, width=None, height=None, orientation=None,
                      camera=None, duration=None):
    """Publish a finalized staged MP4 by NAME (bounded D-Bus message).

    The bridge validates the app-bound camera:capture capability, the live
    privacy/microphone gates, the bare staged name and the file itself, then
    atomically moves it into the canonical media store.  Nothing but the name
    crosses D-Bus, so long recordings never exceed the 10 MB bus limit.
    """
    reply = bridge_call("CameraCaptureFile", "video", "video/mp4", str(staged_name))
    if not reply.get("success"):
        raise RuntimeError(reply.get("error") or reply.get("error_code") or "Could not save capture")
    capture_name = reply["capture"]["name"]
    _update_video_meta(capture_name, width=width, height=height, orientation=orientation,
                       camera=camera, duration=duration)
    return capture_name


def jpeg_size(data):
    """Parse the JPEG SOF marker: the app's real frame geometry."""
    try:
        i = 2
        n = len(data)
        while i + 9 < n:
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                height = (data[i + 5] << 8) | data[i + 6]
                width = (data[i + 7] << 8) | data[i + 8]
                if width > 0 and height > 0:
                    return width, height
                return None
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seglen = (data[i + 2] << 8) | data[i + 3]
            if seglen < 2:
                return None
            i += 2 + seglen
    except (IndexError, TypeError):
        pass
    return None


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


class CameraPicture(Gtk.Widget):
    """Aspect-preserving texture view.

    The shared camera source is upright and unmirrored. Only the display
    branch applies the preview preference. Capture has independent settings.
    """
    def __init__(self):
        super().__init__()
        self._texture = None
        self._mirrored = False
        self.set_hexpand(True)
        self.set_vexpand(True)

    def set_paintable(self, texture):
        self._texture = texture
        self.queue_draw()

    def set_mirrored(self, value):
        self._mirrored = bool(value)
        self.queue_draw()

    def do_measure(self, orientation, _for_size):
        return (160, 320, -1, -1) if orientation == Gtk.Orientation.HORIZONTAL else (120, 240, -1, -1)

    def do_snapshot(self, snapshot):
        texture = self._texture
        if texture is None:
            return
        width, height = self.get_width(), self.get_height()
        if width <= 0 or height <= 0:
            return
        scale = min(width / texture.get_width(), height / texture.get_height())
        draw_w, draw_h = texture.get_width() * scale, texture.get_height() * scale
        rect = Graphene.Rect().init((width - draw_w) / 2, (height - draw_h) / 2,
                                   draw_w, draw_h)
        snapshot.save()
        if self._mirrored:
            snapshot.translate(Graphene.Point().init(float(width), 0.0))
            snapshot.scale(-1.0, 1.0)
        snapshot.append_texture(texture, rect)
        snapshot.restore()


class CameraNativeWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Nuxel Camera")
        self.set_default_size(420, 720)
        # A65-15: drop the redundant per-app titlebar; global navigation + the
        # in-window Close button remain the escape paths.
        self.set_decorated(False)
        self._generation = 0
        self._role = bridge_camera_status().get("role") or "rear_main"
        self._expected_ns = 0
        self._expected_generation = None
        self._role_setting = False
        self._resume_on_focus = False
        self._stream = self._temp = self._frame = None
        self._poll_id = 0
        self._recording = self._finishing = self._pending = False
        self._staged = None            # (final_path, work_path, staged_name)
        self._rec_started = 0.0         # recording start (not preview start)
        self._unverified_wake = False
        self._reconnects = 0           # bounded preview reconnect budget
        self._still_frame = None       # independent still-capture branch frame
        self._still_sink = None
        self._active_cfg = None        # published runtime configuration
        self._prefs_cache = {}         # per-role preference snapshot
        if CAMERA_PREFS is not None:
            try:
                self._prefs_cache = CAMERA_PREFS.all()
            except Exception:
                self._prefs_cache = {}
        self._landscape = False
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
        self._content = content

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
        self._wired_roles = wired_roles(CAMERA_MODEL)
        self._lens = Gtk.DropDown.new_from_strings([label for _, label in self._wired_roles])
        self._lens.set_selected(next((i for i, (role, _) in enumerate(self._wired_roles)
                                      if role == self._role), 0))
        self._lens.connect("notify::selected", self._role_changed)
        content.append(self._lens)

        # Mission 24A §15: profile selection resolved from the shared capability
        # model. Unavailable profiles are labelled and refused with an explicit
        # reason; per-camera selection is independent (prefs are per role).
        pref = self._prefs_for_role()
        avail = {}
        if CAMERA_MODEL is not None:
            try:
                avail = CAMERA_MODEL.profile_availability(self._role, _gates())
            except Exception:
                avail = {}
        labels = []
        for name in PROFILE_ORDER:
            info = avail.get(name) or {}
            suffix = "" if info.get("available", True) else " — unavailable"
            labels.append(PROFILE_LABELS[name] + suffix)
        self._profile_setting = False
        self._profile = Gtk.DropDown.new_from_strings(labels)
        self._profile.set_selected(PROFILE_ORDER.index(pref.get("profile", "balanced")))
        self._profile.connect("notify::selected", self._profile_changed)
        content.append(self._profile)

        # Three independent per-camera mirror controls (§13). Canonical mounting
        # correction stays at the provider boundary and is never double-applied.
        mirror_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._mirror_preview = Gtk.CheckButton(label="Mirror preview")
        self._mirror_photo = Gtk.CheckButton(label="Mirror photos")
        self._mirror_video = Gtk.CheckButton(label="Mirror videos")
        self._mirror_buttons = {}
        for key, widget in (("preview", self._mirror_preview),
                            ("photo", self._mirror_photo),
                            ("video", self._mirror_video)):
            widget.set_active(bool(pref.get("mirror_" + key, False)))
            widget.connect("toggled", lambda b, k=key: self._mirror_toggled(k, b))
            self._mirror_buttons[key] = widget
            mirror_row.append(widget)
        content.append(mirror_row)

        reset_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        reset = Gtk.Button(label="Reset to defaults")
        reset.connect("clicked", lambda _b: self._reset_defaults())
        reset_row.append(reset)
        content.append(reset_row)

        # Active-mode indication + transition feedback.
        self._mode_label = Gtk.Label(label="")
        self._mode_label.set_xalign(0.0)
        self._mode_label.set_wrap(True)
        content.append(self._mode_label)
        self._update_mode_label()

        self._picture = CameraPicture()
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
        self._orient_id = GLib.timeout_add_seconds(1, self._orientation_tick)
        self._buttons()

        # Mission 24A §15: advanced configuration — independent preview/photo/
        # video resolution+FPS selection filtered by the shared capability model.
        adv = Gtk.Expander(label="Advanced configuration")
        adv_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._mode_dropdowns = {}
        for kind, label in (("preview", "Preview resolution / FPS"),
                            ("photo", "Photo resolution"),
                            ("video", "Video resolution / FPS")):
            row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            cap = Gtk.Label(label=label)
            cap.set_xalign(0.0)
            dd = Gtk.DropDown.new_from_strings(["Provider default"])
            dd.connect("notify::selected", lambda d, k=kind: self._mode_option_changed(k, d))
            row.append(cap)
            row.append(dd)
            adv_box.append(row)
            self._mode_dropdowns[kind] = dd
        adv.set_child(adv_box)
        content.append(adv)
        self._populate_mode_dropdowns()

        # Collapsible technical diagnostics (the FIMC-IS/68-node detail).
        expander = Gtk.Expander(label="Technical diagnostics")
        detail = Gtk.Label(label=hw["reason"])
        detail.set_wrap(True)
        detail.set_xalign(0.0)
        expander.set_child(detail)
        content.append(expander)

        # Actions: bounded Retry, Open Gallery, and an explicit Close escape.
        btn_row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        btn_row.set_halign(Gtk.Align.CENTER)
        retry = Gtk.Button(label="Retry camera")
        self._retry = retry
        retry.connect("clicked", lambda _b: self._refresh())
        btn_row.append(retry)
        photos = Gtk.Button(label="Open Gallery")
        photos.connect("clicked", lambda _b: self._open_photos() if not self._recording else None)
        btn_row.append(photos)
        close = Gtk.Button(label="Close")
        close.connect("clicked", lambda _b: self.close())
        btn_row.append(close)
        content.append(btn_row)

    # -- Mission 24A: shared capability model + preference integration -------
    def _prefs_for_role(self):
        fallback = {"profile": "balanced", "preview_mode": None, "photo_mode": None,
                    "video_mode": None, "mirror_preview": self._role in ("front_main", "front_aux"),
                    "mirror_photo": False,
                    "mirror_video": False, "controls": {}}
        if CAMERA_PREFS is None:
            return fallback
        try:
            entry = dict(CAMERA_PREFS.get(self._role))
            self._prefs_cache[self._role] = entry
            return entry
        except Exception:
            return fallback

    def _apply_role_preferences(self):
        """Repopulate every per-camera control from the shared preference contract."""
        pref = self._prefs_for_role()
        if CAMERA_MODEL is not None:
            try:
                avail = CAMERA_MODEL.profile_availability(self._role, _gates())
                labels = []
                for name in PROFILE_ORDER:
                    info = avail.get(name) or {}
                    suffix = "" if info.get("available", True) else " — unavailable"
                    labels.append(PROFILE_LABELS[name] + suffix)
                # Rebuild the model with fresh availability labels.
                from gi.repository import Gtk as _G
                self._profile.set_model(_G.StringList.new(labels))
            except Exception:
                pass
        try:
            self._profile.set_selected(PROFILE_ORDER.index(pref.get("profile", "balanced")))
        except (ValueError, AttributeError):
            pass
        for key, widget in getattr(self, "_mirror_buttons", {}).items():
            widget.set_active(bool(pref.get("mirror_" + key, False)))
        self._populate_mode_dropdowns()
        self._update_mode_label()

    def _populate_mode_dropdowns(self):
        """Fill preview/photo/video option lists from the capability model."""
        pref = self._prefs_for_role()
        gates = _gates()
        for kind, dd in getattr(self, "_mode_dropdowns", {}).items():
            options = []
            if CAMERA_MODEL is not None:
                try:
                    options = CAMERA_MODEL.stream_options(self._role, kind, gates)
                except Exception:
                    options = []
            labels = ["Provider default"] + [
                "%s · %.1f fps · %s%s" % (o["resolution"], o["fps"] or 0.0, o["id"],
                                          " (gated)" if o.get("gated_by") else "")
                for o in options]
            if self._role == "front_aux" and not options:
                labels = ["Front auxiliary: no production modes qualified"]
            from gi.repository import Gtk as _G
            dd.set_model(_G.StringList.new(labels))
            wanted = pref.get(kind + "_mode")
            idx = 0
            if wanted:
                for i, o in enumerate(options, start=1):
                    if o["id"] == wanted:
                        idx = i
                        break
            dd.set_selected(idx)

    def _profile_changed(self, *_):
        if getattr(self, "_profile_setting", False):
            return
        if getattr(self, "_recording", False):
            self._message.set_text("Stop recording before changing profile")
            self._apply_role_preferences()
            return
        name = PROFILE_ORDER[self._profile.get_selected()]
        if CAMERA_MODEL is not None:
            try:
                res = CAMERA_MODEL.resolve_profile(self._role, name, _gates())
            except Exception as exc:
                self._profile_setting = True
                pref = self._prefs_for_role()
                self._profile.set_selected(PROFILE_ORDER.index(pref.get("profile", "balanced")))
                self._profile_setting = False
                self._message.set_text("Profile unavailable: %s" % exc)
                return
            used = res.get("fallbacks_used") or []
            if used:
                self._message.set_text("Profile fell back: " + ", ".join(used))
        if CAMERA_PREFS is not None:
            try:
                CAMERA_PREFS.set_role(self._role, {"profile": name})
            except Exception as exc:
                self._message.set_text("Could not save profile: %s" % exc)
        self._populate_mode_dropdowns()
        self._update_mode_label()

    def _mirror_toggled(self, kind, button):
        """Persist one independent mirror control; preview changes apply to the
        next preview open, photo/video to the next capture/recording."""
        if CAMERA_PREFS is None:
            return
        try:
            CAMERA_PREFS.set_role(self._role, {"mirror_" + kind: bool(button.get_active())})
        except Exception as exc:
            self._message.set_text("Could not save mirror preference: %s" % exc)

    def _mode_option_changed(self, kind, dropdown):
        if getattr(self, "_recording", False):
            self._message.set_text("Stop recording before changing sensor mode")
            self._populate_mode_dropdowns()
            return
        pref = self._prefs_for_role()
        options = []
        if CAMERA_MODEL is not None:
            try:
                options = CAMERA_MODEL.stream_options(self._role, kind, _gates())
            except Exception:
                options = []
        idx = dropdown.get_selected()
        mode_id = options[idx - 1]["id"] if idx >= 1 and idx <= len(options) else None
        if CAMERA_PREFS is not None:
            try:
                CAMERA_PREFS.set_role(self._role, {kind + "_mode": mode_id})
            except Exception as exc:
                self._message.set_text("Could not save mode preference: %s" % exc)
        self._update_mode_label()

    def _reset_defaults(self):
        if CAMERA_PREFS is None:
            return
        try:
            CAMERA_PREFS.reset(self._role)
        except Exception as exc:
            self._message.set_text("Reset failed: %s" % exc)
            return
        self._prefs_cache.pop(self._role, None)
        self._apply_role_preferences()
        self._message.set_text("Restored default preferences for this camera")

    def _target_preview_mode(self):
        pref = self._prefs_for_role()
        if pref.get("preview_mode"):
            return pref["preview_mode"]
        if CAMERA_MODEL is None:
            return None
        try:
            res = CAMERA_MODEL.resolve_profile(self._role, pref.get("profile", "balanced"), _gates())
            return (res.get("preview") or {}).get("id")
        except Exception:
            return None

    def _transactional_switch(self, target_mode):
        """§10 transactional sensor switch when real V4L2 nodes exist.

        The provider service owns the live VB2 queue.  This helper is an
        in-process adapter for mode-switcher tests and non-streaming
        consumers; a second process opening the same capture node and issuing
        STREAMON would collide with the provider and firmware queue.
        Production preview therefore starts the provider's already-qualified
        default mode and leaves mid-stream switching to the guarded role
        transaction.  Non-default modes remain rejected unless the provider
        itself has been qualified for them.
        """
        if target_mode and target_mode != (self._role or "") + "-A00":
            self._message.set_text(
                "Mode switch to %s requires the provider transaction; using the qualified default"
                % target_mode)

    def _update_mode_label(self):
        label = getattr(self, "_mode_label", None)
        if label is None:
            return
        cfg = self._active_cfg
        if cfg:
            label.set_text("Active: %s · %d×%d · %.1f fps sensor"
                           % (cfg["mode_id"], cfg["width"], cfg["height"],
                              cfg.get("sensor_fps") or 0.0))
            return
        target = self._target_preview_mode()
        pref = self._prefs_for_role()
        if target:
            label.set_text("Selected: %s (%s profile)" % (target, PROFILE_LABELS.get(pref.get("profile"), "balanced")))
        else:
            label.set_text("")

    def _orientation_tick(self):
        w, h = self.get_allocated_width(), self.get_allocated_height()
        if w > 0 and h > 0:
            landscape = w > h * 1.25
            portrait = h > w * 1.25
            target = True if landscape else (False if portrait else self._landscape)
            if target != self._landscape:
                self._landscape = target
                self._apply_orientation()
        return True

    def _apply_orientation(self):
        # Portrait stacks controls under the preview; landscape places them
        # beside it. Rendered verification remains pending M24B.
        content = getattr(self, "_content", None)
        if content is not None:
            content.set_orientation(Gtk.Orientation.HORIZONTAL if self._landscape
                                    else Gtk.Orientation.VERTICAL)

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
        if hasattr(self, "_lens"):
            self._lens.set_sensitive(available and not self._recording)

    def _role_changed(self, *_):
        if self._role_setting:
            return
        requested = getattr(self, "_wired_roles", wired_roles(CAMERA_MODEL))[
            self._lens.get_selected()][0]
        if requested == self._role:
            return
        if getattr(self, "_recording", False) or getattr(self, "_finishing", False):
            self._role_setting = True
            self._lens.set_selected(next(i for i, (r, _) in enumerate(
                getattr(self, "_wired_roles", ROLES)) if r == self._role))
            self._role_setting = False
            self._message.set_text("Stop recording before changing the physical lens")
            return
        previous = self._role
        self._stop_stream()  # release our PipeWire link before the guarded transition
        self._pending = True
        self._buttons()
        self._message.set_text("Switching to %s…" % requested.replace("_", " "))

        def finish(reply):
            self._pending = False
            if not reply.get("success") or reply.get("role") != requested:
                self._role_setting = True
                self._lens.set_selected(next(i for i, (r, _) in
                                             enumerate(getattr(self, "_wired_roles", ROLES))
                                             if r == previous))
                self._role_setting = False
                self._role = previous
                self._message.set_text("Lens switch failed: " +
                                       (reply.get("error") or reply.get("error_code") or "unknown error"))
                self._buttons()
                return
            self._role = requested
            self._apply_role_preferences()     # per-camera prefs are independent (§14)
            self._expected_ns = int(reply.get("requested_at_ns") or 0)
            self._expected_generation = reply.get("runtime_generation")
            self._request(False)  # starts preview through the selected role

        self._async(lambda: bridge_call("CameraSelectRole", requested), finish)

    def _async(self, work, done):
        generation = self._generation

        # Continuous rendering can starve default-idle callbacks beyond
        # the policy deadline. Deliver with the same priority as polling.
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
                GLib.idle_add(deliver, None, str(exc) or "Camera operation failed",
                              priority=GLib.PRIORITY_DEFAULT)
            else:
                GLib.idle_add(deliver, result, None, priority=GLib.PRIORITY_DEFAULT)
        threading.Thread(target=worker, daemon=True).start()

    def _async_staged(self, work, done, failed):
        """Run a staged publication in a worker; a refusal calls failed()."""
        generation = self._generation

        def deliver(value, error):
            if self._generation == generation:
                if error:
                    failed(error)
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

    def _ensure_provider(self):
        """Start the root provider only when no active generation exists.

        The libhybris-free production path uses a single systemd-owned provider
        for all roles; never stop a live provider from the GTK unprivileged
        process (it may be serving another consumer) and never race a second
        V4L2 queue.  Waiting for the PipeWire node avoids target-not-found
        during provider startup.
        """
        active = subprocess.run(["/usr/bin/systemctl", "is-active", "--quiet",
                                 "nuxel-camera-provider.service"]).returncode == 0
        if not active:
            subprocess.run(["/usr/bin/systemctl", "start",
                            "nuxel-camera-provider.service"],
                           capture_output=True, text=True, timeout=15)
        for _attempt in range(40):
            if subprocess.run(["/usr/bin/systemctl", "is-active", "--quiet",
                               "nuxel-camera-provider.service"]).returncode != 0:
                time.sleep(0.25)
                continue
            # Untagged pw-cli clients must not see the camera source.
            props = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            present = props.call_sync(
                "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop",
                "org.freedesktop.DBus.Properties", "Get",
                GLib.Variant("(ss)", ("org.freedesktop.portal.Camera", "IsCameraPresent")),
                None, Gio.DBusCallFlags.NONE, 2000, None)
            if present.unpack()[0]:
                return
            time.sleep(0.25)
        raise RuntimeError("Camera provider did not publish its PipeWire node")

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
            self._unverified_wake = not spec.get("verified") or bool(self._expected_ns)
            pref = self._prefs_for_role()
            preview_pipe = build_preview_pipeline(pref.get("mirror_preview", False),
                                                  pref.get("mirror_photo", False))
            record_pipe = build_record_pipeline(pref.get("mirror_video", False)) if mic else ""
            target = self._target_preview_mode()
            if CAMERA_MODEL is not None and target:
                self._transactional_switch(target)
            self._ensure_provider()
            self._stream = Gst.parse_launch(preview_pipe + record_pipe)
            source = self._stream.get_by_name("camera")
            self._remote_fd = camera_remote()
            source.set_property("fd", self._remote_fd)
            source.set_property("target-object", STREAM_NODE)
            if mic:
                # Mission 15: prefer the same-filesystem staging dir so long
                # clips are published by name (CameraCaptureFile) rather than
                # as an oversized base64 D-Bus message.  Small hosts without
                # the staging dir keep the legacy in-memory path.
                self._staged = _staged_recording_target()
                if self._staged is not None:
                    _final, work, _name = self._staged
                    self._file = Path(work)
                else:
                    self._temp = tempfile.TemporaryDirectory(prefix="nuxel-camera-")
                    self._file = Path(self._temp.name) / "clip.mp4"
                self._stream.get_by_name("clip").set_property("location", str(self._file))
                self._stream.get_by_name("mic").set_property("device", mic)
            self._frames = self._stream.get_by_name("frames")
            self._still_sink = self._stream.get_by_name("still")
            result = self._stream.set_state(Gst.State.PLAYING)
            if result == Gst.StateChangeReturn.FAILURE:
                msg = self._stream.get_bus().pop_filtered(
                    Gst.MessageType.ERROR | Gst.MessageType.EOS)
                detail = (msg.parse_error()[0].message if msg and msg.type == Gst.MessageType.ERROR
                          else "Pipeline failed to start")
                raise RuntimeError("Could not start camera stream: %s" % detail)
            self._last_frame = self._started = self._checked = time.monotonic()
            self._rec_started = self._started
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
        if not self.is_active() and not self._lens_popup_visible():
            self._resume_on_focus = True
            raise RuntimeError("Camera paused. Unfinished video discarded.")
        gst = self._gst
        msg = self._stream.get_bus().pop_filtered(gst.MessageType.ERROR | gst.MessageType.EOS)
        if msg:
            if (not self._recording and self._reconnects < 3):
                # A provider generation can end on its own; the supervisor
                # restarts it within two seconds.  Re-open the preview a
                # bounded number of times instead of leaving the window
                # silently dead.  Recording keeps honest failure semantics.
                detail = (msg.parse_error()[0].message
                          if msg.type == gst.MessageType.ERROR else "stream ended")
                self._reconnects += 1
                self._stop_stream()
                self._message.set_text("Camera stream ended (%s); reconnecting..." % detail)
                GLib.idle_add(lambda: (self._request(False), False)[1])
                return False
            if msg.type == gst.MessageType.ERROR:
                raise RuntimeError(msg.parse_error()[0].message)
            if not self._finishing or self._frame is None:
                raise RuntimeError("Camera ended before recording finished")
            self._stream.set_state(gst.State.NULL)
            staged = self._staged
            if staged is not None:
                # Staged publication: finalize the muxed file under its
                # publishable name, then hand the bridge ONLY the name.
                _final, work, staged_name = staged
                try:
                    if not os.path.isfile(work) or os.path.getsize(work) > MAX_STAGED_CLIP:
                        raise RuntimeError("Invalid clip size")
                    os.chmod(work, 0o640)
                    os.replace(work, _final)
                except OSError as exc:
                    raise RuntimeError("Could not finalize recording: %s" % exc)
                duration = max(0.0, time.monotonic() - self._rec_started)
                role = self._role or "rear_main"
                size = jpeg_size(self._frame or b"")
                if size:
                    width, height = size
                else:
                    width, height = 1080, 1920
                orientation = "portrait" if height >= width else "landscape"
                self._stop_stream(keep_staged=True)
                self._save_video_staged(staged_name, width=width, height=height,
                                        orientation=orientation, camera=role,
                                        duration=duration)
                return False
            if not self._file.is_file() or self._file.stat().st_size > MAX_CLIP:
                raise RuntimeError("Invalid clip size")
            data = self._file.read_bytes()
            duration = max(0.0, time.monotonic() - self._rec_started)
            role = self._role or "rear_main"
            # The real delivered geometry comes from the processed frame the
            # encoder consumed (the same NV12/I420 tee source the preview uses);
            # the role table is only a fallback.
            size = jpeg_size(self._frame or b"")
            if size:
                width, height = size
            elif role.startswith("front_"):
                width, height = 1080, 1920
            else:
                width, height = 1080, 1920
            orientation = "portrait" if height >= width else "landscape"
            self._stop_stream()
            self._save("video", data, width=width, height=height,
                       orientation=orientation, camera=role, duration=duration)
            return False
        now = time.monotonic()
        if self._finishing:
            if now - self._finishing > 8:
                raise RuntimeError("Video finalization timed out")
            return True
        if self._still_sink is not None:
            still_sample = self._still_sink.try_pull_sample(0)
            if still_sample:
                buf = still_sample.get_buffer()
                self._still_frame = buf.extract_dup(0, buf.get_size())
        sample = self._frames.try_pull_sample(0)
        if sample:
            buf = sample.get_buffer()
            self._frame = buf.extract_dup(0, buf.get_size())
            self._picture.set_paintable(Gdk.Texture.new_from_bytes(GLib.Bytes.new(self._frame)))
            self._last_frame = now
            self._buttons()
            if not self._pending:
                self._message.set_text(("Recording with microphone  %ds" % (now - self._rec_started))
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
        if self._recording and self._staged is not None:
            if (now - self._rec_started > 90 or
                    (self._file.exists() and self._file.stat().st_size > MAX_STAGED_CLIP - 2097152)):
                self._toggle_video()
        elif self._recording and (now - self._rec_started > 75 or
                                  (self._file.exists() and
                                   self._file.stat().st_size > MAX_CLIP - 2097152)):
            self._toggle_video()
        return True

    def _policy_checked(self, spec):
        if spec.get("mic") != self._mic:
            self._fail("Microphone routing changed")
            return
        if spec.get("role") != self._role:
            self._fail("Physical lens changed outside Camera")
            return
        if (self._expected_generation is not None and
                spec.get("runtime_generation") != self._expected_generation):
            self._fail("Camera provider generation changed")
            return
        verified = bool(spec.get("verified") and
                        int(spec.get("frame_ns") or 0) > self._expected_ns)
        if not verified and not self._unverified_wake:
            self._fail("Camera unavailable or permission revoked")
            return
        if verified and self._frame is not None:
            # Real frames are flowing and the bridge marker refreshed from them:
            # the wake is confirmed by genuine capture, not assumed.
            self._unverified_wake = False
            self._verified = True
            self._expected_ns = 0
        if verified and self._frame is not None:
            self._reconnects = 0
        self._checking = False
        self._checked = time.monotonic()

    def _target_photo_mode(self):
        """§15: photo-mode preference (explicit, else the profile's photo row)."""
        pref = self._prefs_for_role()
        if pref.get("photo_mode"):
            return pref["photo_mode"]
        if CAMERA_MODEL is None:
            return None
        try:
            res = CAMERA_MODEL.resolve_profile(self._role, pref.get("profile", "balanced"),
                                               _gates())
            return (res.get("photo") or {}).get("id")
        except Exception:
            return None

    def _take_photo(self, *_):
        # The still branch carries the independent photo-mirror transform; the
        # display branch never leaks a viewer-only transform into saved media.
        data = self._still_frame or self._frame
        if not (self._verified and data and time.monotonic() - self._last_frame < 1):
            return
        # A profile default must not open a second queue over the live provider.
        # Only an explicit photo-mode selection requests a mode transaction.
        target = self._prefs_for_role().get("photo_mode")
        if (target and CAMERA_MODEL is not None and target != self._active_cfg_mode()
                and any(os.path.exists(n) for n in ("/dev/v4l-subdev0", "/dev/video0"))):
            # §12: honour the photo-mode preference by capturing the still at
            # the selected mode geometry, then restoring the preview config.
            self._capture_photo_mode(target)
            return
        self._save("photo", data)

    def _active_cfg_mode(self):
        cfg = getattr(self, "_active_cfg", None)
        return cfg.get("mode_id") if cfg else None

    def _capture_photo_mode(self, photo_mode):
        """Temporary transition to the selected photo mode, then restore preview."""
        import os as _os
        try:
            import nuxel_camera_provider as prov
            from nuxel_camera_switch import build_switcher, V4L2Adapter
            sw = build_switcher(CAMERA_MODEL, V4L2Adapter(prov),
                                app_id=CALLER,
                                recorder=lambda: {"recording": bool(self._recording),
                                                  "session": 'nuxel-camera'})
            prev_mode = self._active_cfg_mode() or self._target_preview_mode()
            if prev_mode:
                sw.switch(self._role, prev_mode, gates=_gates())
            out = sw.capture_max_still(self._role, photo_mode, gates=_gates())
            self._active_cfg = sw.active or self._active_cfg
            path = (out.get("photo") or {}).get("path")
            if path:
                with open(path, "rb") as fh:
                    self._save("photo", fh.read())
        except Exception as exc:
            self._message.set_text("Photo mode capture failed (%s)" % exc)

    def _save(self, kind, data, **meta):
        self._pending = True
        self._buttons()
        self._message.set_text("Saving…")

        def saved(name):
            self._pending = False
            self._buttons()
            self._message.set_text("Saved " + name)
        self._async(lambda: save(kind, data, **meta), saved)

    def _save_video_staged(self, staged_name, **meta):
        self._pending = True
        self._buttons()
        self._message.set_text("Saving…")

        def saved(name):
            self._pending = False
            self._buttons()
            self._message.set_text("Saved " + name)

        def failed(text):
            # The staged clip is still on disk if the bridge refused it; leave
            # the message truthful and clean the orphan staging file.
            try:
                self._discard_staged_work()
            except Exception:
                pass
            self._fail(text)

        self._async_staged(lambda: save_staged_video(staged_name, **meta), saved, failed)

    def _discard_staged_work(self):
        """Remove a staged clip that was never published (cancel/cleanup)."""
        staged = getattr(self, "_staged", None)
        if not staged:
            return
        _final, work, _name = staged
        for p in (work, _final):
            try:
                if os.path.isfile(p):
                    os.unlink(p)
            except OSError:
                pass
        self._staged = None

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
        if not self.is_active() and self._stream and not self._lens_popup_visible():
            self._resume_on_focus = True
            self._fail("Camera paused. Unfinished video discarded.")
        elif self.is_active() and self._resume_on_focus and not self._stream:
            self._resume_on_focus = False
            self._request(False)

    def _lens_popup_visible(self):
        """A GTK DropDown popover briefly deactivates its parent toplevel."""
        def walk(widget):
            if isinstance(widget, Gtk.Popover) and widget.get_visible():
                return True
            child = widget.get_first_child()
            while child is not None:
                if walk(child):
                    return True
                child = child.get_next_sibling()
            return False
        return hasattr(self, "_lens") and walk(self._lens)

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
        self._resume_on_focus = False
        if self._status_id:
            GLib.source_remove(self._status_id)
            self._status_id = 0
        if getattr(self, "_orient_id", 0):
            GLib.source_remove(self._orient_id)
            self._orient_id = 0
        self._stop_stream()
        return False

    def _stop_stream(self, keep_staged=False):
        self._generation += 1
        if self._poll_id:
            GLib.source_remove(self._poll_id)
            self._poll_id = 0
        if self._stream is not None:
            self._stream.set_state(self._gst.State.NULL)
            self._stream = None
            if getattr(self, "_remote_fd", None) is not None:
                os.close(self._remote_fd)
                self._remote_fd = None
            # Provider lifecycle is owned by the idle-streamoff policy and
            # the next _start() generation.  Do not stop it from generic
            # widget teardown (which would race child teardown in PipeWire).
        if self._temp:
            self._temp.cleanup()
            self._temp = None
        if not keep_staged:
            # An aborted/cancelled/failed recording must not leave an orphan
            # staged file behind; a published one was already moved out.
            self._discard_staged_work()
        self._frame = self._frames = None
        self._still_frame = self._still_sink = None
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
        self._expected_ns = 0
        self._expected_generation = None
        self._role = bridge_camera_status().get("role") or self._role
        self.set_child(None)
        self._build()

    def _open_photos(self):
        # Enter the trusted Nuxel host, which issues Gallery's app-bound media
        # token. A direct xdg-open Firefox tab cannot acquire that authority.
        try:
            result = subprocess.run(
                ["pkexec", "/usr/libexec/nuxel/nuxel-gallery-launch"],
                capture_output=True, text=True, timeout=8)
            if result.returncode == 0:
                self.close()
            else:
                self._message.set_text("Could not open Gallery: " +
                                       (result.stderr.strip() or "launcher refused"))
        except (OSError, subprocess.TimeoutExpired) as exc:
            self._message.set_text("Could not open Gallery: %s" % exc)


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
