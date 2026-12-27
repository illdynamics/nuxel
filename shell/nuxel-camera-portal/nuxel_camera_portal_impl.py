#!/usr/bin/env python3
"""Nuxel standard XDG Camera portal backend (``org.freedesktop.impl.portal.Camera``).

This is the Nuxel camera backend (``org.freedesktop.impl.portal.Camera``).

On xdg-desktop-portal 1.20.4 the PUBLIC ``org.freedesktop.portal.Camera``
interface is implemented by the frontend itself (src/camera.c): availability is
the frontend's own PipeWire portal-monitor seeing a Video/Source node with
media.role=Camera, consent is the Access backend, and OpenPipeWireRemote is
the frontend's restricted PipeWire remote.  This backend is NOT what the
public frontend consults for 1.20.4; its role is (a) keep the native camera
provider running as a discovery publisher so the frontend can see the node,
and (b) answer the impl.portal.Camera contract for callers that still ask
this bus name directly.

It owns its OWN bus name (org.freedesktop.impl.portal.desktop.nuxel.camera);
org.freedesktop.impl.portal.desktop.nuxel belongs exclusively to the Nuxel
FileChooser backend and must never be claimed here.  The private
``org.nuxel.Camera`` broker is a different service and is never claimed.

Contract (xdg-desktop-portal Camera.xml / desktop-portal/camera.c):

    AccessCamera(o handle, s app_id, a{sv} options) -> (u response, a{sv} results)
        Only answers 0 = granted / 1 = cancelled / 2 = other. Nuxel grants
        through the canonical ``camera`` permission (consent), never implicitly.

    OpenPipeWireRemote(o handle, s app_id, a{sv} options) -> (h fd, a{sv} results)
        Returns a PipeWire remote fd when the caller has an active grant.

    IsCameraPresent -> b
        True only when the qualified rear-main ``exynos9820-csis`` capture node
        is present (a node name is NOT proof of frames — that is measured by the
        provider, which publishes a PipeWire node only from genuine DQBUF).

    version -> u (1)

The backend never fabricates a camera: with no qualified capture node it reports
IsCameraPresent=false and refuses OpenPipeWireRemote.

The qualified rear-main capture node is the native ``exynos9820-csis`` driver
(named ``exynos9820-csis capture`` in ``/sys/class/video4linux``), NOT the vendor
``exynos-fimc-is`` MPLANE nodes (which do not implement standard S_FMT and must
never be opened by generic tools). This is the corrected discovery (the prior
``"fimc-is"`` match reported NO_CAMERA despite the qualified node being present).
"""
from __future__ import annotations

import json
import os
import sys

BUS_NAME = "org.freedesktop.impl.portal.desktop.nuxel.camera"
OBJECT_PATH = "/org/freedesktop/portal/desktop"
IFACE = "org.freedesktop.impl.portal.Camera"
SERVICE_VERSION = "1"

PERMISSIONS_DIR = os.environ.get("NUXEL_PERMISSIONS_DIR", "/var/lib/nuxel/permissions")
PIPEWIRE_REMOTE_CANDIDATES = (
    "/run/nuxel-pipewire/pipewire-0",
    "/run/nuxel-wayland/pipewire-0",
)
# The node name published by nuxel_camera_provider.py (media.role=Camera).
CAMERA_NODE_NAME = os.environ.get("NUXEL_CAMERA_NODE", "org.nuxel.Camera.main")


def _log(message: str) -> None:
    sys.stderr.write("nuxel-camera-impl: %s\n" % message)
    sys.stderr.flush()


def discover_capture_nodes(sys_class: str = "/sys/class/video4linux"):
    """Return the qualified rear-main capture nodes (``exynos9820-csis``).

    Discovery is by driver-owned sysfs name. Only ``exynos9820-csis capture`` is
    returned; vendor ``exynos-fimc-is`` MPLANE nodes and private MFC/jpeg/scaler
    nodes are never matched (they would be unsafe for generic streaming).
    """
    nodes = []
    try:
        entries = sorted(os.listdir(sys_class))
    except OSError:
        return nodes
    for entry in entries:
        if not entry.startswith("video"):
            continue
        try:
            with open(os.path.join(sys_class, entry, "name")) as fh:
                name = fh.read().strip()
        except OSError:
            continue
        if name == "exynos9820-csis capture":
            nodes.append({"node": "/dev/" + entry, "name": name})
    return nodes


def pipewire_remote_path():
    override = os.environ.get("NUXEL_PIPEWIRE_REMOTE")
    candidates = (override,) if override else ()
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if runtime:
        candidates += (os.path.join(runtime, "pipewire-0"),)
    candidates += PIPEWIRE_REMOTE_CANDIDATES
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None


def camera_present():
    return bool(discover_capture_nodes())


PROVIDER_UNIT = "nuxel-camera-provider.service"
_ACTIVE_CLIENTS: "set[str]" = set()


def _systemctl(*args: str) -> bool:
    """Best-effort bounded systemctl call; never raises into camera flow."""
    import subprocess
    try:
        subprocess.run(
            ["systemctl", *args, PROVIDER_UNIT],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=10, check=False)
        return True
    except (OSError, subprocess.TimeoutExpired):
        return False


def _ensure_provider(app_id: str) -> None:
    """Start the qualified provider on first authorized camera open.

    The provider is the single root producer of the genuine node; it only
    publishes ``org.nuxel.Camera.main`` from real S5K2L4 DQBUFs.  The
    provider is ALSO kept running as a *discovery publisher* while the
    xdg-desktop-portal frontend is up (see ``_start_discovery_publisher``):
    the standard frontend decides ``IsCameraPresent`` purely from its own
    PipeWire portal-monitor connection seeing a ``Video/Source`` node with
    ``media.role=Camera`` (xdg-desktop-portal 1.20.4 src/camera.c
    ``global_added_cb``).  With the provider stopped, that property is
    always false and the frontend never exposes the camera at all.  The
    provider's ``NUXEL_CAMERA_IDLE_STREAMOFF`` keeps the physical sensor
    powered down while no PipeWire consumer is linked, so an idle provider
    is a node-only discovery publisher, not an active capture.
    """
    if app_id in _ACTIVE_CLIENTS:
        return
    _ACTIVE_CLIENTS.add(app_id)
    _systemctl("start")


def _release_provider(app_id: str) -> None:
    """Release a client's claim; the provider stays up for discovery.

    The provider is not stopped here: the public frontend's
    ``IsCameraPresent`` must stay truthful between camera sessions, and the
    provider's own idle-streamoff powers the sensor down when the last
    consumer unlinks.  The provider is stopped only when the portal impl
    itself exits (``_stop_discovery_publisher`` on shutdown).
    """
    _ACTIVE_CLIENTS.discard(app_id)


def _start_discovery_publisher() -> None:
    """Ensure the node publisher is up so the frontend can discover a camera.

    Called once the impl owns its bus name (the session portal is up and
    the system is ready to answer ``org.freedesktop.portal.Camera``).
    Idempotent: ``systemctl start`` on an already-active unit is a no-op.
    """
    _systemctl("start")


def _stop_discovery_publisher() -> None:
    """No-op on impl shutdown: the session owns the discovery publisher.

    The provider is started by the session (nuxel-session.sh) as a node-only
    discovery publisher; its NUXEL_CAMERA_IDLE_STREAMOFF powers the physical
    sensor down when no consumer is linked.  The impl must not stop it on
    exit, because the impl is now an optional compat service (the public
    xdg-desktop-portal 1.20.4 frontend does not call impl.portal.Camera) and
    an impl restart must not withdraw camera discovery from the frontend.
    """
    return


def _granted(app_id: str) -> bool:
    """Return True only when the canonical camera permission is granted.

    Fail closed: a missing bridge or an explicit deny both return False.
    NUXEL_CAMERA_IMPL_SELFTEST_ALLOW is honoured only for offline tests.
    """
    if os.environ.get("NUXEL_CAMERA_IMPL_SELFTEST_ALLOW") == "1":
        return True
    try:
        import dbus  # type: ignore
        bus = dbus.SessionBus()
        proxy = bus.get_object("org.nuxel.Bridge", "/org/nuxel/Bridge")
        status = json.loads(str(proxy.CameraStatus(app_id)))
        perm = status.get("permission") or {}
        return bool(perm.get("camera_capture_granted"))
    except Exception as exc:  # noqa: BLE001
        _log("bridge permission check unavailable for %r: %s" % (app_id, exc))
    try:
        safe = app_id.replace("/", "_").replace("..", "_")
        with open(os.path.join(PERMISSIONS_DIR, "%s.json" % safe)) as fh:
            grants = json.load(fh)
        entry = grants.get("camera") or {}
        if isinstance(entry, bool):
            return entry
        if isinstance(entry, dict):
            return bool(entry.get("granted")) and entry.get("duration") != "revoked"
        return False
    except Exception as exc:  # noqa: BLE001
        _log("permission check failed for %r: %s" % (app_id, exc))
        return False


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--once" in argv:
        print(json.dumps({
            "bus_name": BUS_NAME, "interface": IFACE, "version": SERVICE_VERSION,
            "is_camera_present": camera_present(),
            "capture_nodes": discover_capture_nodes(),
            "camera_node_name": CAMERA_NODE_NAME,
            "pipewire_remote": pipewire_remote_path(),
        }))
        return 0
    if "--selftest" in argv:
        nodes = discover_capture_nodes()
        present = camera_present()
        print("capture_nodes=%d present=%s pipewire=%s node=%s"
              % (len(nodes), present, pipewire_remote_path(), CAMERA_NODE_NAME))
        return 0 if nodes else 3
    if "--version" in argv:
        print("%s %s" % (BUS_NAME, SERVICE_VERSION))
        return 0

    import dbus
    import dbus.mainloop.glib
    import dbus.service
    from gi.repository import GLib

    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    try:
        name = dbus.service.BusName(BUS_NAME, bus, do_not_queue=True)
    except dbus.exceptions.NameExistsException:
        _log("another instance owns %s" % BUS_NAME)
        return 0

    class CameraImpl(dbus.service.Object):
        @dbus.service.method(IFACE, in_signature="osa{sv}", out_signature="ua{sv}")
        def AccessCamera(self, handle, app_id, options):
            app_id = str(app_id)
            if not camera_present():
                _log("AccessCamera %s: NO_CAMERA" % app_id)
                return dbus.UInt32(2), dbus.Dictionary({"error": "no camera"}, signature="sv")
            if not _granted(app_id):
                _log("AccessCamera %s: denied (no camera grant)" % app_id)
                return dbus.UInt32(1), dbus.Dictionary({}, signature="sv")
            _ensure_provider(app_id)
            _log("AccessCamera %s: granted" % app_id)
            return dbus.UInt32(0), dbus.Dictionary({}, signature="sv")

        @dbus.service.method(IFACE, in_signature="osa{sv}", out_signature="ha{sv}")
        def OpenPipeWireRemote(self, handle, app_id, options):
            app_id = str(app_id)
            if not camera_present() or not _granted(app_id):
                raise dbus.exceptions.DBusException(
                    "camera access not granted",
                    name="org.freedesktop.DBus.Error.AccessDenied")
            path = pipewire_remote_path()
            fd = os.open(path, os.O_RDWR | os.O_CLOEXEC)
            results = dbus.Dictionary(
                {"node": CAMERA_NODE_NAME,
                 "streams": dbus.Array([dbus.UInt32(0)], signature="u")},
                signature="sv")
            return dbus.types.UnixFd(fd), results

        @dbus.service.method(IFACE, in_signature="", out_signature="b")
        def IsCameraPresent(self):
            return camera_present()

        @dbus.service.method(IFACE, in_signature="", out_signature="u")
        def version(self):
            return dbus.UInt32(int(SERVICE_VERSION))

    impl = CameraImpl(bus, OBJECT_PATH)
    # Discovery publisher: the standard xdg-desktop-portal frontend derives
    # org.freedesktop.portal.Camera.IsCameraPresent from its own PipeWire
    # portal-monitor seeing a Video/Source + media.role=Camera node, NOT from
    # this impl's IsCameraPresent.  Keep the node publisher up while the
    # portal is up; its idle-streamoff keeps the sensor powered down until a
    # consumer links.
    _start_discovery_publisher()
    _log("READY %s %s pid=%d present=%s" % (BUS_NAME, IFACE, os.getpid(), camera_present()))
    loop = GLib.MainLoop()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 2, loop.quit)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, 15, loop.quit)
    try:
        loop.run()
    finally:
        _stop_discovery_publisher()
        del impl, name
    return 0


if __name__ == "__main__":
    sys.exit(main())
