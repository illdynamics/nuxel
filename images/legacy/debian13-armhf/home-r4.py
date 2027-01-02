#!/usr/bin/python3
"""Opt-in ARMHF Home. No privileged web messages or session takeover."""
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import assets
from app_model import AppDef

assets.ROOT = Path(__file__).resolve().parent / "web"
INDEX = "/pwa/nuxel-home/index.html"
R6 = (assets.ROOT.parent / "session.py").is_file()
BRIDGE = (assets.ROOT.parent / "binding.py").is_file()
SELF = "org.nuxel.HomeLegacy" + ("R6" if R6 else "R5" if BRIDGE else "")


def allowed(uri, origin):
    try:
        parts = urlsplit(uri)
        return (parts.scheme == "http" and parts.netloc == origin
                and parts.path == INDEX)
    except ValueError:
        return False


def installed(Gio):
    # Only the native UI can initiate launches. Never parse an Exec string.
    entries = []
    for info in Gio.AppInfo.get_all():
        key = info.get_id()
        if key and key != SELF + ".desktop" and info.should_show():
            entries.append(AppDef(id=key, name=info.get_display_name(),
                                  kind="native", native_binary=info))
    return sorted(entries, key=lambda a: a.name.casefold())


def main():
    if R6:
        import session
        if sys.argv[1:] in (["--enable-autostart"], ["--disable-autostart"]):
            session.configure(sys.argv[1] == "--enable-autostart")
            return 0
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("WebKit", "6.0")
    from gi.repository import Adw, Gio, GLib, Gtk, WebKit

    if BRIDGE:
        import binding
    smoke = sys.argv[1:] == ["--smoke"]
    passed = False
    if sys.argv[1:] == ["--check"]:
        assert (assets.ROOT / INDEX[1:]).is_file()
        assert WebKit.NetworkSession.new_ephemeral and Adw.ApplicationWindow
        assert WebKit.HardwareAccelerationPolicy.NEVER is not None
        print(SELF, "imports and assets OK")
        return 0

    app = Adw.Application(application_id=SELF)

    def activate(application):
        existing = application.get_active_window()
        if existing:
            existing.present()
            return
        window = Adw.ApplicationWindow(application=application, title="Nuxel Home")
        window.set_default_size(360, 640)
        layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        header = Adw.HeaderBar()
        pages = Gtk.Stack(vexpand=True)
        header.set_title_widget(Gtk.StackSwitcher(stack=pages))
        layout.append(header)
        layout.append(pages)
        window.set_content(layout)
        view = WebKit.WebView(network_session=WebKit.NetworkSession.new_ephemeral())
        view.get_settings().set_hardware_acceleration_policy(
            WebKit.HardwareAccelerationPolicy.NEVER)
        origin = "%s:%d" % server.server_address

        def policy(_, decision, kind):
            if kind == WebKit.PolicyDecisionType.NEW_WINDOW_ACTION:
                decision.ignore()
                return True
            if kind == WebKit.PolicyDecisionType.NAVIGATION_ACTION:
                uri = decision.get_navigation_action().get_request().get_uri()
                if not allowed(uri, origin):
                    decision.ignore()
                    return True
            return False

        view.connect("decide-policy", policy)
        pages.add_titled(view, "home", "Preview" if R6 else "Home")
        overlay = Adw.ToastOverlay()
        scroll = Gtk.ScrolledWindow()
        rows = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        scroll.set_child(rows)
        overlay.set_child(scroll)
        pages.add_titled(overlay, "apps", "Apps")

        def launch(_, entry):
            try:
                if not entry.native_binary.launch([], window.get_display().get_app_launch_context()):
                    overlay.add_toast(Adw.Toast.new("Could not launch application"))
            except GLib.Error as err:
                overlay.add_toast(Adw.Toast.new(err.message))

        def refresh_apps(*_):
            while rows.get_first_child():
                rows.remove(rows.get_first_child())
            for entry in installed(Gio):
                row = Adw.ActionRow(activatable=True, use_markup=False, title=entry.name)
                row.connect("activated", launch, entry)
                rows.append(row)

        monitor = Gio.AppInfoMonitor.get()
        handler = monitor.connect("changed", refresh_apps)
        window.connect("close-request", lambda *_: monitor.disconnect(handler))
        refresh_apps()
        if BRIDGE:
            binding.attach(window, view, pages, origin, allowed, smoke)
        if smoke:
            def complete(*_):
                nonlocal passed
                passed = True
                print("PASS graphical smoke", SELF, flush=True)
                application.quit()

            def loaded(_, event):
                if event == WebKit.LoadEvent.FINISHED and allowed(view.get_uri() or "", origin):
                    if not BRIDGE:
                        view.evaluate_javascript(
                            "if(window.NuxelHost && !window.NuxelHost.available) document.title='R4-PASS'",
                            -1, None, None, None, None, None)

            def title(*_):
                if view.get_title() == ("R6-PASS" if R6 else "R5-PASS" if BRIDGE else "R4-PASS"):
                    complete()

            view.connect("load-changed", loaded)
            view.connect("notify::title", title)
            GLib.timeout_add_seconds(35, application.quit)
        uri = "http://" + origin + INDEX
        if R6:
            session.attach(window, layout, pages, view, uri, smoke)
        else:
            view.load_uri(uri)
        window.present()

    app.connect("activate", activate)
    with ThreadingHTTPServer(("127.0.0.1", 0), assets.Assets) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            status = app.run(sys.argv[:1] if smoke else sys.argv)
            return 1 if smoke and not passed else status
        finally:
            server.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
