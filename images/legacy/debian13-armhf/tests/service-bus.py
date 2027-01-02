"""Run inside dbus-run-session. No hardware or system service required."""
import os
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

os.environ["DBUS_SYSTEM_BUS_ADDRESS"] = os.environ["DBUS_SESSION_BUS_ADDRESS"]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gi.repository import Gio, GLib
import services
import session

loop = GLib.MainLoop()
conn = Gio.bus_get_sync(Gio.BusType.SESSION, None)
nm = "org.freedesktop.NetworkManager"
notifications = "org.freedesktop.Notifications"
locker = "org.gnome.ScreenSaver"
for name in (nm, notifications, locker):
    assert services.bus(True, "org.freedesktop.DBus", "/org/freedesktop/DBus",
                        "org.freedesktop.DBus", "RequestName", ("(su)", (name, 4)), "(u)") == (1,)

def register(name, body, method=None, prop=None):
    xml = f'<node><interface name="{name}">{body}</interface></node>'
    node = Gio.DBusNodeInfo.new_for_xml(xml)
    info = node.interfaces[0]
    conn.register_object("/" + name.replace(".", "/"), info, method, prop, None)

def notify(conn, sender, path, interface, method, args, invocation):
    assert args.unpack() == ("Nuxel Home", 0, "", "Nuxel Home", "Notifications active", [], {}, 3000)
    invocation.return_value(GLib.Variant("(u)", (1,)))

register(nm, '<property name="State" type="u" access="read"/>',
         prop=lambda *_: GLib.Variant("u", 70))
register(notifications, '<method name="Notify">' +
         ''.join(f'<arg type="{t}" direction="in"/>' for t in
                 ("s", "u", "s", "s", "s", "as", "a{sv}", "i")) +
         '<arg type="u" direction="out"/></method>', method=notify)

locks = []

def lock(conn, sender, path, interface, method, args, invocation):
    locks.append((method, args.unpack()))
    invocation.return_value(GLib.Variant("()", ()))

register(locker, '<method name="Lock"/>', method=lock)

def check():
    try:
        assert services.network() == "online"
        session.request_lock()
        assert locks == [("Lock", ())]
        assert services.notify() == "sent"
    finally:
        GLib.idle_add(loop.quit)

with ThreadPoolExecutor(max_workers=1) as pool:
    result = pool.submit(check)
    loop.run()
    result.result()
print("PASS Phosh Lock, NetworkManager and notification RPC on isolated D-Bus")

# Saturate status workers without touching real devices.
from threading import Event
from unittest.mock import Mock, patch
import binding

release = Event()
started = Event()
def dispatch(method, key):
    if method == "status.read":
        assert release.wait(5)
    else:
        started.set()
    return True, {"text": "test"}

window = Mock()
with patch.object(services, "dispatch", dispatch):
    submit = binding.scheduler(window)
    try:
        for i in range(8):
            submit("status.read", "volume", Mock())
        submit("system.action", "volume-up", Mock())
        assert started.wait(2)
        rejected = Mock()
        submit("system.action", "volume-down", rejected)
        rejected.assert_called_once_with(False, {"error": "busy"})
    finally:
        window.connect.call_args.args[1]()
        release.set()
print("PASS R5 control scheduling under read load")
