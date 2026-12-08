"""One player per session, plus a relay for launcher/CLI invocations.

The window application runs with ``Gio.ApplicationFlags.NON_UNIQUE`` because
this GIO/PyGObject build dispatches a ``HANDLES_COMMAND_LINE`` app's
command-line/activate before it registers the session-bus name, which made a
plain launch print a GLib critical and exit without a window (the reported
"Book Player hangs" failure).  Ownership is therefore explicit:

* the running player exports ``org.nuxel.BookPlayer.Control`` and holds a
  per-user lock file;
* every new invocation relays its arguments to that control interface and
  exits; it never creates a second window;
* ``main()`` claims the lock before starting the app, so after a crash the
  next launch starts cleanly.

Only local reads/writes of the user's own data directory are involved; no
network listener is created.
"""
import fcntl
import json
import os
import sys

from gi.repository import Gio, GLib

BUS_NAME = "org.nuxel.BookPlayer.Control"
OBJECT_PATH = "/org/nuxel/BookPlayer/Control"
IFACE = "org.nuxel.BookPlayer.Control"
XML = f"""<?xml version="1.0" encoding="UTF-8"?>
<node>
  <interface name="{IFACE}">
    <method name="Command">
      <arg type="as" direction="in"/>
      <arg type="b" direction="out"/>
    </method>
  </interface>
</node>"""


def lock_path():
    from .paths import data_dir, ensure_private
    ensure_private(data_dir())
    return data_dir() / "instance.lock"


class InstanceLock:
    """Exclusive per-user lock; released by the OS if the process dies."""

    def __init__(self, path=None):
        self.path = path or lock_path()
        self._fh = None

    def acquire(self):
        fh = open(self.path, "a+b")
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return False
        fh.seek(0)
        fh.truncate()
        fh.write(str(os.getpid()).encode())
        fh.flush()
        self._fh = fh
        return True

    def release(self):
        if self._fh is not None:
            try:
                fcntl.flock(self._fh.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
            self._fh.close()
            self._fh = None


def forward_to_running(args, timeout_ms=3000):
    """Relay ``args`` to a running player.  True when it accepted them."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        reply = bus.call_sync(BUS_NAME, OBJECT_PATH, IFACE, "Command",
                              GLib.Variant("(as)", (list(args),)),
                              None, Gio.DBusCallFlags.NONE, timeout_ms, None)
        return bool(reply.unpack()[0])
    except GLib.Error:
        return False


class ControlServer:
    """Exports ``Command`` on the session bus for the running window app."""

    def __init__(self, handler, app=None):
        self.handler = handler
        self.app = app
        self._bus = None
        self._reg = None
        from .application import startup_trace
        self._node = Gio.DBusNodeInfo.new_for_xml(XML)
        startup_trace("control_own_name_request", name=BUS_NAME)
        self._name_id = Gio.bus_own_name(Gio.BusType.SESSION, BUS_NAME,
                                         Gio.BusNameOwnerFlags.NONE,
                                         self._acquired, self._name_ok, self._name_lost)

    def _name_ok(self, bus, name):
        from .application import startup_trace
        startup_trace("control_owned", name=name)

    def _name_lost(self, bus, name):
        print("CONTROL_LOST", name, file=__import__("sys").stderr, flush=True)

    def _acquired(self, bus, name):
        self._bus = bus
        if self._reg is None:
            # Ownership callback runs inside GDBus dispatch; export on the next
            # idle so the object is ready before the first remote call.
            GLib.idle_add(self._export)

    def _export(self):
        if self._bus is not None and self._reg is None:
            # The object can only be exported once the application has
            # registered its D-Bus connection (GApplication does that at
            # startup); retry on the next idle until then.
            if self.app is not None and not self.app.get_is_registered():
                return True
            try:
                self._reg = self._bus.register_object(OBJECT_PATH, self._node.interfaces[0],
                                                      self._call, None, None)
                from .application import startup_trace
                startup_trace("control_exported")
            except Exception as exc:  # pragma: no cover - defensive
                print("CONTROL_EXPORT_FAILED", repr(exc), file=__import__("sys").stderr, flush=True)
        return self._reg is None

    def _call(self, conn, sender, path, iface, method, params, invocation):
        try:
            args = params.unpack()[0]
            ok = bool(self.handler([str(a) for a in args]))
            invocation.return_value(GLib.Variant("(b)", (ok,)))
        except Exception as exc:  # never let a bad request kill the player
            invocation.return_dbus_error("org.nuxel.BookPlayer.Error", str(exc))

    def close(self):
        try:
            Gio.bus_unown_name(self._name_id)
        except Exception:
            pass
        if self._bus is not None and self._reg is not None:
            try:
                self._bus.unregister_object(self._reg)
            except Exception:
                pass
        self._bus = None
        self._reg = None


def run(argv):
    """Entry point used by ``cli.main`` once the GUI path was chosen.

    The control name (``org.nuxel.BookPlayer.Control``) is acquired *before*
    ``app.run()``.  That is the documented GApplication contract: spawning the
    primary instance triggers ``startup`` (and therefore registers the app),
    so when ``run()`` finally spins its loop it activates the app and shows the
    window.  Acquiring the name *after* ``run()`` had started made ``startup``
    register an application whose main loop was not yet running, after which
    ``GApplication.run()`` saw an already-started app and returned without ever
    calling ``activate()``: the process exited 0 with no window (the reported
    "Book Player hangs" failure).
    """
    from .application import BookPlayerApplication

    lock = InstanceLock()
    if lock.acquire():
        app = BookPlayerApplication()
        app.instance_lock = lock
        server = ControlServer(lambda args: app.handle_forwarded_command(args), app=app)
        try:
            rc = app.run([sys.argv[0]] + list(argv))
        finally:
            server.close()
            lock.release()
        return rc
    if forward_to_running(list(argv)):
        return 0
    # A short-lived starter owns the lock but has not exported control yet; it
    # will present its window, so never start a duplicate.
    return 0
