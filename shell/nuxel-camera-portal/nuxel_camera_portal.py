#!/usr/bin/env python3
"""Private org.nuxel.Camera diagnostics and explicitly requested VM fixtures.
Production apps use xdg-desktop-portal and the qualified native provider.
Vendor FIMC discovery is inventory only. Generic V4L2 streaming on those
nodes is unsupported and has previously triggered a watchdog.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import subprocess

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
log = logging.getLogger("nuxel-camera-portal")

# ---------------------------------------------------------------------------
# D-Bus object model
#
# The org.nuxel.Camera interface is declared from a D-Bus
# introspection XML string (see _CAMERA_INTROSPECTION_XML below) that is parsed
# into a Gio.DBusNodeInfo. The object is then exported with
# Gio.DBusConnection.register_object(DBUS_PATH, node_info.interfaces[0],
# _method_call_closure) — the second positional argument is the interface info and
# the third is a PyGObject method-call closure, NOT a bare Python object.
#
# Camera: org.nuxel.Camera
#        + RunCamera(a{sv} options) -> o handle        (single out value)
#        + Release(o handle) -> ()
#        + AvailableCameras(a{sv} options) -> a{sv}    (state/cameras)
#        + Subscribe(on_changed, o handle) -> ()
#        + Unsubscribe(o handle) -> ()
# ---------------------------------------------------------------------------

DBUS_NAME = "org.nuxel.Camera"
DBUS_PATH = "/org/nuxel/Camera"

# Global backend handles the PipeWire node management.
_BACKEND = None


# Raw formats the FIMC-IS driver accepts on its capture nodes (see
# drivers/media/platform/exynos/fimc-is2/fimc-is-video.c fimc_is_formats[]).
FIMC_RAW_FOURCCS = ("YUYV", "UYVY", "YUV444", "GRBG", "RGGB", "GBRG", "BAYER")


def discover_fimc_nodes(sys_class="/sys/class/video4linux"):
    """Return real FIMC-IS capture candidates as [{node,name}].

    Discovery is by driver-owned sysfs name (exynos-fimc-is-*), never by
    enumerating /dev/video0..N. An empty list means "no proven FIMC-IS node";
    the caller must then report NO_CAMERA instead of streaming something else.
    """
    out = []
    try:
        entries = sorted(os.listdir(sys_class))
    except OSError:
        return out
    for entry in entries:
        if not entry.startswith("video"):
            continue
        try:
            with open(os.path.join(sys_class, entry, "name")) as fh:
                name = fh.read().strip()
        except OSError:
            continue
        if "fimc-is" in name:
            out.append({"node": "/dev/" + entry, "name": name})
    return out


class CameraBackend:
    """Owns a GStreamer pipeline that publishes a PipeWire camera node."""

    def __init__(self, synthetic: bool = False, video_source: str | None = None):
        self.synthetic = synthetic
        self.node_id = 0
        self.session_label = None
        self._pipeline = None
        self._bus_watch_id = 0
        self._source = "synthetic-colorbar" if synthetic else "unverified"
        self._gst_error = None
        self._has_gst = False
        if not synthetic:
            self._gst_error = "No qualified provider in private diagnostic broker"
            return
        try:
            import gi
            gi.require_version("Gst", "1.0")
            from gi.repository import Gst
            Gst.init(None)
            self.Gst = Gst
            self._has_gst = True
        except Exception as exc:  # pragma: no cover - environment dependent
            log.error("GStreamer bindings unavailable: %s", exc)
            self._has_gst = False
            self._gst_error = str(exc)
            return

        pipestr = (
            "videotestsrc ! video/x-raw,format=NV12,width=640,height=480,"
            "framerate=30/1 ! queue ! pipewiresink name=pwsink mode=provide "
            'stream-properties="props,node.name=org.nuxel.Camera.synthetic,media.class=Video/Source"'
        )

        try:
            self._pipeline = self.Gst.parse_launch(pipestr)
            self._bus = self._pipeline.get_bus()
            self._bus.add_signal_watch()
        except Exception as exc:  # pragma: no cover
            log.error("Failed to build camera pipeline: %s", exc)
            self._pipeline = None

    # -- lifecycle -----------------------------------------------------------
    def start(self) -> bool:
        if self._pipeline is None:
            return False
        if self._bus_watch_id:
            self._bus_watch_id += 1  # keep watch alive
        ret = self._pipeline.set_state(self.Gst.State.PLAYING)
        return ret != self.Gst.StateChangeReturn.FAILURE

    def stop(self) -> None:
        if self._pipeline is None:
            return
        self._pipeline.set_state(self.Gst.State.NULL)
        self.node_id = 0
        if self._bus_watch_id:
            self._bus_watch_id = 0

    def get_node_id(self) -> int:
        """Resolve the opt-in VM stream by name. Zero is never a handle."""
        if self._pipeline is None or not self.synthetic:
            return 0
        self.node_id = 0
        try:
            graph = json.loads(subprocess.check_output(["pw-dump"], timeout=2))
            matches = [item["id"] for item in graph if item.get("type") == "PipeWire:Interface:Node"
                       and ((item.get("info") or {}).get("props") or {}).get("node.name")
                       == "org.nuxel.Camera.synthetic"]
            if len(matches) == 1:
                self.node_id = int(matches[0])
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        return self.node_id

    def available_state(self) -> dict:
        return {
            "cameras": [{"id": "synthetic", "synthetic": True}] if self.synthetic else [],
            "active": self.get_node_id() > 0,
            "capture_verified": False,
            "gst_ok": bool(getattr(self, "_has_gst", False)),
            "gst_error": getattr(self, "_gst_error", None),
        }


def build_synthetic_pipeline():  # convenience alias for docs / tests
    return CameraBackend(synthetic=True)


# ---------------------------------------------------------------------------
# GLib D-Bus service
# ---------------------------------------------------------------------------


def _run_dbus_service(backend: CameraBackend, system_bus: bool = False):
    import gi  # noqa: F401 - imported lazily so --help works on bare hosts

    gi.require_version("Gio", "2.0")
    gi.require_version("GLib", "2.0")
    from gi.repository import Gio, GLib

    bus_type = Gio.BusType.SYSTEM if system_bus else Gio.BusType.SESSION
    bus = Gio.bus_get_sync(bus_type, None)
    owner_id = Gio.bus_own_name_on_connection(bus, DBUS_NAME, Gio.BusNameOwnerFlags.NONE,
                                               None, None)
    # Expose the backend to the method-call closure (the closure is stateless
    # and looks up the current backend each call).
    global _BACKEND
    _BACKEND = backend
    # Parse the introspection XML into a Gio.DBusNodeInfo describing the
    # org.nuxel.Camera interface, then export the object with a
    # PyGObject method-call closure. DoRunCamera returns exactly one out value
    # (an object path), matching the declared `o` out signature.
    node_info = Gio.DBusNodeInfo.new_for_xml(_CAMERA_INTROSPECTION_XML)
    bus.register_object(
        DBUS_PATH,
        node_info.interfaces[0],
        _method_call_closure,
    )
    log.info("Camera portal '%s' on %s bus registered", DBUS_NAME, bus_type)

    def _on_bus_message(bus_instance, message):
        # minimal signal pump; leave to main loop
        pass

    loop = GLib.MainLoop()

    def _quit(*_):
        loop.quit()

    import signal as _signal

    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 2, _quit)  # SIGINT
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 15, _quit)  # SIGTERM

    # Start the camera pipeline when the service comes up (VM default).
    if backend.synthetic:
        ok = backend.start()
        log.info("Camera pipeline (synthetic) started: %s", ok)
        # Discover the real PipeWire node id from the started pipewiresink
        # instead of a hardcoded constant, so the VM smoke test can validate a
        # live node id is returned.
        backend.node_id = backend.get_node_id()
        log.info("Camera PipeWire node id discovered: %d", backend.node_id)

    try:
        loop.run()
    finally:
        backend.stop()
        Gio.bus_unown_name(owner_id)


# D-Bus introspection XML describing org.nuxel.Camera.
_CAMERA_INTROSPECTION_XML = """<!DOCTYPE node PUBLIC "-//freedesktop//DTD D-BUS Object Introspection 1.0//EN"
"http://www.freedesktop.org/standards/dbus/1.0/introspect.dtd">
<node name="/org/nuxel/Camera">
  <interface name="org.nuxel.Camera">
    <method name="AvailableCameras">
      <arg type="a{sv}" name="options" direction="in"/>
      <arg type="a{sv}" name="cameras" direction="out"/>
    </method>
    <method name="IsCameraPresent">
      <arg type="s" name="app_id" direction="in"/>
      <arg type="b" name="present" direction="out"/>
    </method>
    <method name="RunCamera">
      <arg type="a{sv}" name="options" direction="in"/>
      <arg type="o" name="handle" direction="out"/>
    </method>
    <method name="Release">
      <arg type="o" name="handle" direction="in"/>
    </method>
    <method name="Subscribe">
      <arg type="s" name="on_changed" direction="in"/>
      <arg type="o" name="handle" direction="in"/>
    </method>
    <method name="Unsubscribe">
      <arg type="o" name="handle" direction="in"/>
    </method>
  </interface>
</node>"""


class CameraPortalNode:
    """D-Bus object implementing org.nuxel.Camera.

    Rather than being passed as the raw object, this class is driven by the
    module-level :func:`_method_call_closure` which is registered via
    Gio.DBusConnection.register_object(DBUS_PATH, node_info.interfaces[0], closure). Each
    method handler returns exactly the values the declared D-Bus out
    signature expects (a single value for RunCamera, not a 2-tuple).
    """

    def __init__(self, backend: CameraBackend):
        self._backend = backend
        self._handle = None

    def run_camera(self) -> str:
        global _BACKEND
        _BACKEND = self._backend
        # Start the stream, then discover and return the real PipeWire node id
        # so the camera PWA can attach to it (docs/camera-geolocation-design.md
        # documents that the RunCamera response carries the node_id). The handle
        # is encoded as a D-Bus object path carrying that node id, which both
        # satisfies the declared `o` out signature and exposes the node id.
        if not self._backend.start():
            raise RuntimeError("NO_CAMERA")
        node_id = self._backend.get_node_id()
        if not node_id:
            self._backend.stop()
            raise RuntimeError("No PipeWire source")
        self._handle = f"/org/nuxel/camera/{node_id}"
        return self._handle

    def release(self) -> None:
        # Stop publishing the node; real devices stop the stream.
        self._backend.stop()

    def available_cameras(self) -> dict:
        return self._backend.available_state()

    def subscribe(self, on_changed: str = "") -> None:
        # Real backends subscribe to CameraFlagsChanged; minimal backend is a
        # no-op but must exist to answer the D-Bus call.
        return

    def unsubscribe(self) -> None:
        return


def _v4l2_nodes_present() -> bool:
    """Any /dev/video* node exists. NOT a claim that capture works: FIMC-IS
    nodes need their MPLANE ioctl path (nuxel-fimc-capture), which this flag
    deliberately does not test."""
    try:
        return any(n.startswith("video") for n in os.listdir("/dev"))
    except OSError:
        return False


def _method_call_closure(
    connection,
    sender_name,
    object_path,
    interface_name,
    method_name,
    parameters,
    invocation,
):
    """PyGObject method-call callback for Gio.DBusConnection.register_object.

    Signature is fixed by PyGObject: (connection, sender, object_path,
    interface_name, method_name, parameters, invocation). Dispatch to the
    matching handler and reply with a GLib.Variant built from the declared
    out signature (RunCamera returns exactly one `o` value).
    """
    global _BACKEND
    try:
        gi = __import__("gi")
        gi.require_version("GLib", "2.0")
        from gi.repository import GLib

        backend = _BACKEND
        node = CameraPortalNode(backend if backend is not None else CameraBackend())

        if interface_name != "org.nuxel.Camera":
            invocation.return_dbus_error("org.freedesktop.DBus.Error.UnknownMethod", method_name)
            return
        if method_name == "IsCameraPresent":
            # Never advertise a VM fixture or an unverified hardware inventory.
            invocation.return_value(GLib.Variant("(b)", (False,)))
        elif method_name == "RunCamera":
            handle = node.run_camera()
            # Declared out signature: `o` (a single D-Bus object path).
            invocation.return_value(GLib.Variant("(o)", (handle,)))
        elif method_name == "Release":
            node.release()
            invocation.return_value(None)
        elif method_name == "AvailableCameras":
            state = node.available_cameras()
            # Declared out signature: a{sv}.
            variant_dict = {}
            for key, value in state.items():
                if isinstance(value, bool):
                    variant_dict[key] = GLib.Variant("b", value)
                elif isinstance(value, int):
                    variant_dict[key] = GLib.Variant("i", value)
                elif isinstance(value, list):
                    variant_dict[key] = GLib.Variant("as", [str(v) for v in value])
                else:
                    variant_dict[key] = GLib.Variant("s", str(value))
            invocation.return_value(GLib.Variant("(a{sv})", (variant_dict,)))
        elif method_name == "Subscribe":
            on_changed = ""
            if parameters is not None and parameters.n_children() > 0:
                on_changed = parameters.get_child_value(0).get_string()
            node.subscribe(on_changed)
            invocation.return_value(None)
        elif method_name == "Unsubscribe":
            node.unsubscribe()
            invocation.return_value(None)
        else:
            invocation.return_dbus_error("org.freedesktop.DBus.Error.UnknownMethod", method_name)
    except Exception as exc:
        log.error("Method-call dispatch failed for %s: %s", method_name, exc)
        invocation.return_dbus_error("org.nuxel.Camera.Error.Failed", str(exc))


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="nuxel-camera-portal",
        description="Nuxel minimal xdg-desktop-portal camera backend",
    )
    parser.add_argument(
        "--synthetic",
        action="store_true",
        help="Publish a synthetic color-bar camera node (explicit test only).",
    )
    parser.add_argument(
        "--test-source",
        action="store_true",
        help="Alias for --synthetic (explicit synthetic test source).",
    )
    parser.add_argument(
        "--hardware",
        action="store_true",
        help="Report hardware availability without opening a device.",
    )
    parser.add_argument(
        "--video-source",
        default=None,
        help="Reserved for a qualified provider. No device is opened.",
    )
    parser.add_argument(
        "--system-bus",
        action="store_true",
        help="Register on the system bus (requires root); default session bus.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print a JSON status record (for smoke tests) and exit.",
    )
    args = parser.parse_args(argv)

    synthetic = bool(args.synthetic or args.test_source)
    if synthetic and (args.hardware or args.video_source or args.system_bus):
        parser.error("test source requires an isolated session")
    if args.once:
        backend = CameraBackend(synthetic=synthetic, video_source=args.video_source)
        print(json.dumps({"status": "ok", **backend.available_state()}))
        return 0

    backend = CameraBackend(synthetic=synthetic, video_source=args.video_source)
    _run_dbus_service(backend, system_bus=args.system_bus)
    return 0


if __name__ == "__main__":
    sys.exit(main())
