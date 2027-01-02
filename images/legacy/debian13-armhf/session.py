"""Phosh session integration for the R6 overlay only."""
import os
from pathlib import Path
import threading

import services

DESKTOP = """[Desktop Entry]
Type=Application
Name=Nuxel Home R6
OnlyShowIn=Phosh;
TryExec=/usr/lib/nuxel-home-r6/home.py
Exec=/usr/lib/nuxel-home-r6/home.py
Terminal=false
"""


def autostart(enable, config):
    path = Path(config) / "autostart/org.nuxel.HomeLegacyR6.desktop"
    if not path.is_absolute():
        raise ValueError("Expected an absolute configuration path")
    if path.is_symlink() or (path.exists() and path.read_text() != DESKTOP):
        raise ValueError("Refusing to change an unmanaged autostart entry")
    if enable:
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x") as stream:
                stream.write(DESKTOP)
    else:
        path.unlink(missing_ok=True)


def configure(enable):
    if os.geteuid() == 0:
        raise SystemExit("Run as the Phosh user without sudo")
    autostart(enable, os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")


def request_lock():
    # Phosh owns authentication. Never implement an unlock or collect credentials.
    services.bus(True, "org.gnome.ScreenSaver", "/org/gnome/ScreenSaver",
                 "org.gnome.ScreenSaver", "Lock", ("()", ()), "()")


def switch(current, vx, vy):
    names = ("home", "apps", "system")
    if abs(vx) < 120 or abs(vx) <= abs(vy):
        return current
    index = names.index(current) + (1 if vx < 0 else -1)
    return names[index] if 0 <= index < len(names) else current


def attach(window, layout, pages, view, uri, smoke):
    from gi.repository import GLib, Gtk
    window.maximize()
    pages.set_visible_child_name("apps")
    pages.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
    controls = Gtk.Box(spacing=10, halign=Gtk.Align.CENTER)
    lock = Gtk.Button(label="Lock via Phosh")
    leave = Gtk.Button(label="Exit Home")
    controls.append(lock)
    controls.append(leave)
    layout.append(controls)
    status = Gtk.Label(wrap=True)
    layout.append(status)
    leave.connect("clicked", lambda *_: window.close())

    def done(message):
        status.set_text(message)
        lock.set_sensitive(True)
        return False

    def worker():
        try:
            request_lock()
        except Exception:
            message = "Lock failed. Use Phosh to lock the phone."
        else:
            message = "Lock requested. Verify the Phosh lock screen."
        GLib.idle_add(done, message)

    def clicked(*_):
        lock.set_sensitive(False)
        pages.set_visible_child_name("apps")
        status.set_text("Requesting lock…")
        threading.Thread(target=worker, daemon=True).start()

    lock.connect("clicked", clicked)
    # Reserve the footer for navigation. Leave app and compositor gestures alone.
    swipe = Gtk.GestureSwipe.new()

    def move(_, vx, vy):
        pages.set_visible_child_name(switch(pages.get_visible_child_name(), vx, vy))

    swipe.connect("swipe", move)
    # A swipe starting on a button must never accidentally lock or exit.
    strip = Gtk.Label(label="‹   Swipe to change tabs   ›", height_request=36)
    strip.add_controller(swipe)
    layout.insert_child_after(strip, pages)
    loaded = False

    def selected(*_):
        nonlocal loaded
        if not loaded and pages.get_visible_child_name() == "home":
            loaded = True
            view.load_uri(uri)

    pages.connect("notify::visible-child", selected)
    if smoke:
        assert pages.get_visible_child_name() == "apps" and not loaded
        move(None, 400, 0)
        assert loaded
