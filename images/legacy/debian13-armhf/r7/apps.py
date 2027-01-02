#!/usr/bin/python3
"""One process and desktop identity per R7 application."""
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

# Keep test records separate even if GLib caches XDG paths at import time.
if __name__ == "__main__" and sys.argv[2:] == ["--smoke"]:
    fixture = tempfile.TemporaryDirectory()
    os.environ["HOME"] = os.environ["XDG_DATA_HOME"] = fixture.name
    (Path(fixture.name) / "sample.txt").write_text("hello")

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk
from model import APPS, Records, entries, preview, https

HERE = Path(__file__).resolve().parent


def column():
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, vexpand=True,
                   margin_start=10, margin_end=10, margin_top=8, margin_bottom=8)


def button(text, fn):
    item = Gtk.Button(label=text, height_request=44)
    item.connect("clicked", lambda *_: fn())
    return item


def scroll(widget):
    container = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
    container.set_child(widget)
    return container


def row(title, fn):
    item = Adw.ActionRow(title=title, use_markup=False, activatable=True)
    item.set_title_lines(2)
    item.connect("activated", lambda *_: fn())
    return item


class Editor:
    def __init__(self, window, layout, kind, directory):
        self.store = Records(directory, kind)
        self.pages = Gtk.Stack(vexpand=True)
        layout.append(self.pages)
        listing = column()
        self.pages.add_named(listing, "list")
        bar = Gtk.Box(spacing=6)
        self.query = Gtk.SearchEntry(hexpand=True)
        self.query.connect("search-changed", self.refresh)
        bar.append(self.query)
        bar.append(button("New", lambda: self.open(None)))
        listing.append(bar)
        self.results = scroll(Gtk.Label())
        listing.append(self.results)
        edit = column()
        self.pages.add_named(edit, "edit")
        contact = kind == "Contacts"
        self.title = Gtk.Entry(placeholder_text="Name" if contact else "Title", max_length=160)
        edit.append(self.title)
        edit.append(Gtk.Label(label="Phone, email and details" if contact else "Note", xalign=0))
        self.body = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR)
        edit.append(scroll(self.body))
        self.feedback = Gtk.Label(wrap=True)
        edit.append(self.feedback)
        actions = Gtk.Box(spacing=6, homogeneous=True)
        self.remove = button("Delete", self.delete)
        actions.append(button("Cancel", self.cancel))
        actions.append(self.remove)
        save = button("Save", self.save)
        save.add_css_class("suggested-action")
        actions.append(save)
        edit.append(actions)
        self.title.connect("changed", self.changed)
        self.body.get_buffer().connect("changed", self.changed)
        window.connect("close-request", self.close)
        self.dirty = False
        self.refresh()

    def changed(self, *_):
        self.dirty = True
        self.confirm = None
        self.feedback.set_text("Unsaved changes")

    def close(self, *_):
        if self.dirty:
            self.feedback.set_text("Save or cancel before closing.")
        return self.dirty

    def refresh(self, *_):
        items = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        items.set_placeholder(Gtk.Label(label="No entries"))
        for key, name in self.store.search(self.query.get_text()):
            items.append(row(name, lambda key=key: self.open(key)))
        self.results.set_child(items)

    def open(self, key):
        self.key = key
        title, body = self.store.read(key) if key is not None else ("", "")
        self.title.set_text(title)
        self.body.get_buffer().set_text(body)
        self.remove.set_sensitive(key is not None)
        self.confirm = None
        self.dirty = False
        self.feedback.set_text("")
        self.pages.set_visible_child_name("edit")
        self.title.grab_focus()

    def finish(self):
        self.dirty = False
        self.pages.set_visible_child_name("list")
        self.refresh()

    def save(self):
        buf = self.body.get_buffer()
        try:
            self.key = self.store.save(self.key, self.title.get_text(),
                                       buf.get_text(*buf.get_bounds(), True))
        except (ValueError, sqlite3.Error) as exc:
            self.feedback.set_text(str(exc))
            return
        self.finish()

    def cancel(self):
        if self.dirty and self.confirm != "discard":
            self.confirm = "discard"
            self.feedback.set_text("Tap Cancel again to discard changes.")
            return
        self.finish()

    def delete(self):
        if self.confirm != "delete":
            self.confirm = "delete"
            self.feedback.set_text("Tap Delete again to remove this entry.")
            return
        try:
            self.store.delete(self.key)
        except sqlite3.Error as exc:
            self.feedback.set_text(str(exc))
            return
        self.finish()


class Files:
    def __init__(self, layout, home):
        self.home = home.resolve()
        self.folder = self.home
        bar = Gtk.Box(spacing=6)
        self.path = Gtk.Label(hexpand=True, ellipsize=2, xalign=0)
        bar.append(button("Back", self.back))
        bar.append(self.path)
        bar.append(button("Refresh", lambda: self.show(self.folder)))
        layout.append(bar)
        self.content = scroll(Gtk.Label())
        layout.append(self.content)
        self.show(self.home)

    def back(self):
        self.show(self.folder if self.reading or self.folder == self.home else self.folder.parent)

    def show(self, path):
        self.reading = True
        try:
            if path.is_symlink() or not path.resolve(strict=True).is_relative_to(self.home):
                raise ValueError("Outside the home folder.")
            if path.is_dir():
                items = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
                items.set_placeholder(Gtk.Label(label="Empty folder"))
                for regular, name in entries(path):
                    title = os.fsencode(name).decode("utf-8", "replace")
                    items.append(row(title if regular else title + "/", lambda p=path / name: self.show(p)))
                self.folder = path
                self.reading = False
            else:
                items = Gtk.TextView(editable=False, wrap_mode=Gtk.WrapMode.WORD_CHAR)
                items.get_buffer().set_text(preview(path))
            self.path.set_text("~/" + os.fsencode(path.relative_to(self.home)).decode("utf-8", "replace"))
        except (OSError, ValueError):
            items = Gtk.Label(label="Cannot open. Select a readable folder or UTF-8 text up to 64 KiB.", wrap=True)
        self.content.set_child(items)


def web(layout, calculator, smoke_done):
    gi.require_version("WebKit", "6.0")
    from gi.repository import WebKit
    view = WebKit.WebView(network_session=WebKit.NetworkSession.new_ephemeral(), vexpand=True)
    view.get_settings().set_hardware_acceleration_policy(WebKit.HardwareAccelerationPolicy.NEVER)
    view.connect("permission-request", lambda _, request: (request.deny(), True)[1])
    local = (HERE / "calculator/index.html").as_uri()

    def policy(_, decision, kind):
        if kind == WebKit.PolicyDecisionType.NAVIGATION_ACTION:
            uri = decision.get_navigation_action().get_request().get_uri()
            if (uri == local if calculator else https(uri)):
                return False
        elif kind != WebKit.PolicyDecisionType.NEW_WINDOW_ACTION:
            return False
        decision.ignore()
        return True

    view.connect("decide-policy", policy)
    if calculator:
        if smoke_done:
            def check(_, event):
                if event == WebKit.LoadEvent.FINISHED:
                    view.evaluate_javascript("""
                        ['clear','6','mul','7','equals'].forEach(k => window.nuxelCalculator.press(k));
                        if (document.getElementById('result').textContent.trim() === '42')
                            document.title = 'CALC-PASS';
                    """, -1, None, None, None, None, None)
            view.connect("load-changed", check)
            view.connect("notify::title", lambda *_: smoke_done() if view.get_title() == "CALC-PASS" else None)
        view.load_uri(local)
    else:
        bar = Gtk.Box(spacing=4)
        address = Gtk.Entry(placeholder_text="https://", hexpand=True)
        status = Gtk.Label(wrap=True)
        def go(*_):
            uri = address.get_text().strip()
            if not https(uri):
                status.set_text("Enter a full HTTPS address.")
                return
            status.set_text("")
            view.load_uri(uri)
        address.connect("activate", go)
        bar.append(button("Back", view.go_back))
        bar.append(address)
        bar.append(button("Go", go))
        layout.append(bar)
        layout.append(status)
        view.connect("notify::uri", lambda *_: address.set_text(view.get_uri() or ""))
        def failed(*_):
            status.set_text("Page unavailable. Check the address and connection.")
            return True
        view.connect("load-failed", failed)
        if smoke_done:
            address.set_text("file:///etc/passwd")
            go()
            assert status.get_text() and not view.get_uri()
    layout.append(view)


def main():
    if sys.argv[1:] == ["--check"]:
        gi.require_version("WebKit", "6.0")
        from gi.repository import WebKit
        import binding
        assert WebKit.NetworkSession.new_ephemeral and binding.system_panel
        assert (HERE / "calculator/index.html").is_file()
        return 0
    kind = sys.argv[1]
    if kind not in APPS:
        return 2
    smoke = sys.argv[2:] == ["--smoke"]
    app = Adw.Application(application_id="org.nuxel.LegacyR7." + kind)
    passed = False

    def complete():
        nonlocal passed
        passed = True
        print("PASS R7", kind, flush=True)
        app.quit()
        return False

    def activate(application):
        if application.get_active_window():
            application.get_active_window().present()
            return
        window = Adw.ApplicationWindow(application=application, title="Nuxel " + kind,
                                       default_width=360, default_height=600)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        outer.append(Adw.HeaderBar())
        layout = column()
        outer.append(layout)
        window.set_content(outer)
        if smoke:
            GLib.timeout_add_seconds(30, application.quit)
        try:
            if kind in ("Notes", "Contacts"):
                data = Path(GLib.get_user_data_dir()) / "nuxel-r7"
                editor = Editor(window, layout, kind, data)
                if smoke:
                    editor.open(None)
                    editor.title.set_text("Test")
                    editor.body.get_buffer().set_text("Data")
                    assert editor.close()
                    editor.save()
                    assert editor.store.read(editor.key) == ("Test", "Data")
                    editor.open(editor.key)
                    editor.delete()
                    assert editor.store.read(editor.key)
                    editor.delete()
                    assert not editor.store.read(editor.key)
            elif kind == "Files":
                files = Files(layout, Path.home())
                if smoke:
                    files.show(Path.home() / "sample.txt")
                    assert files.content.get_child().get_buffer().get_char_count() == 5
                    files.back()
                    assert not files.reading
            elif kind == "Settings":
                import binding
                pages = Gtk.Stack(vexpand=True)
                layout.append(pages)
                binding.system_panel(pages, binding.scheduler(window))
            else:
                web(layout, kind == "Calculator", complete if smoke else None)
        except (sqlite3.Error, OSError) as exc:
            if smoke:
                raise
            layout.append(Gtk.Label(label="Storage unavailable. " + str(exc), wrap=True))
        window.present()
        if smoke and kind != "Calculator":
            GLib.timeout_add(650, complete)

    app.connect("activate", activate)
    code = app.run(sys.argv[:1])
    return 1 if smoke and not passed else code


if __name__ == "__main__":
    os.umask(0o077)
    raise SystemExit(main())
