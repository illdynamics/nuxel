"""Dialogs: migration assistant, backup/restore, Opus conversion, casting,
quick-toolbar configuration, About and the preferences window."""
import json
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Pango, Gio  # noqa: E402
from html import escape as esc  # noqa: E402

from . import widgets as W  # noqa: E402
from .dialog_helpers import (window_dialog, message, form_row, number_spin,  # noqa: E402
                             combo, time_spin, row_list, scrolled_list, toast)
from .constants_ui import QUICK_TOOLBAR_ITEMS  # noqa: E402
from .. import APP_NAME, APP_VERSION, util  # noqa: E402
from .. import migration as mig  # noqa: E402
from .. import converter  # noqa: E402

NS = 1_000_000_000


def _require_book(window, book=None):
    book = book or window.controller.book
    if not book:
        toast(window, "Open an audiobook first")
    return book


# ------------------------------------------------------------------- about
def about(window):
    dlg = Adw.AboutWindow(transient_for=window,
                          application_name=APP_NAME,
                          application_icon="org.nuxel.BookPlayer",
                          developer_name="Nuxel",
                          version=APP_VERSION,
                          comments="Native, privacy-friendly audiobook player for smartphones and desktops.",
                          website="https://github.com/illdynamics/nuxel",
                          issue_url="https://github.com/illdynamics/nuxel/issues",
                          copyright="© 2026 Nuxel",
                          license_type=Gtk.License.MIT_X11)
    try:
        dlg.add_legal_section("Runtime", None, Gtk.License.MIT_X11,
                              "PyGObject, GTK 4, libadwaita, GStreamer 1.x, SQLite")
    except (TypeError, AttributeError):
        pass
    dlg.add_credit_section("Credits", ["GStreamer contributors",
                                       "GTK and GNOME contributors",
                                       "SQLite contributors"])
    dlg.present()


# ------------------------------------------------------------- migration
def migration(window):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    intro = W.text_label(
        "Import listening positions from Smart AudioBook Player or set them by hand. "
        "Sidecar files (position.sabp.dat) are only ever read, never modified. "
        "Nuxel Book Player does not guess undocumented binary formats: when the "
        "sidecar cannot be decoded by a verified parser you can enter the chapter "
        "and timestamp yourself.", ("nbp-muted",), wrap=True)
    box.append(intro)
    row = W.hbox(6)
    folder_entry = Gtk.Entry()
    folder_entry.set_placeholder_text("Audiobook folder containing position.sabp.dat")
    folder_entry.set_hexpand(True)
    browse_btn = Gtk.Button(label="Browse…")
    row.append(folder_entry)
    row.append(browse_btn)
    box.append(row)
    analysis_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    box.append(analysis_box)
    lb = row_list()
    box.append(W.text_label("Books with detected sidecars", ("nbp-section-title",)))
    box.append(scrolled_list(lb))
    sw = Gtk.ScrolledWindow()
    sw.set_child(box)
    sw.set_vexpand(True)
    migration_win = window_dialog(window, "Smart AudioBook Player migration", sw, 640, 740)
    migration_win.present()

    def browse_folder():
        chooser = Gtk.FileChooserNative.new("Choose audiobook folder", window,
                                            Gtk.FileChooserAction.SELECT_FOLDER, "Choose", "Cancel")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                folder_entry.set_text(c.get_file().get_path() or "")
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def analyze():
        while analysis_box.get_first_child():
            analysis_box.remove(analysis_box.get_first_child())
        path = folder_entry.get_text().strip()
        if not path or not os.path.isdir(path):
            toast(window, "Choose an audiobook folder")
            return
        result = mig.analyze_book_folder(path)
        rows = row_list()
        rows.append(form_row("Folder", path))
        if result["sidecar"]:
            info = result["analysis"]
            rows.append(form_row("Sidecar", os.path.basename(result["sidecar"])))
            rows.append(form_row("Detected kind", info.get("kind", "unknown")))
            rows.append(form_row("Size", f"{info.get('size')} bytes"))
            rows.append(form_row("Automatic import",
                                 "verified" if result["verified"] else "not available (manual entry)"))
        else:
            rows.append(Adw.ActionRow(title="No Smart AudioBook Player sidecar found"))
        analysis_box.append(rows)
        book = window.repo.book_by_folder(path)
        if book:
            open_book = Gtk.Button(label="Import manual position")
            open_book.set_halign(Gtk.Align.START)
            open_book.connect("clicked", lambda *a: _manual_migration(window, book, result, migration_win))
            analysis_box.append(open_book)

    def scan_all():
        while lb.get_first_child():
            lb.remove(lb.get_first_child())
        for b in window.repo.books():
            if not b.folder_path:
                continue
            sidecar = mig.find_sidecar(b.folder_path)
            if not sidecar:
                continue
            res = mig.analyze_book_folder(b.folder_path)
            row = Adw.ActionRow(title=b.display_title,
                                subtitle="position.sabp.dat • " +
                                ("verified" if res["verified"] else "manual migration"))
            btn = Gtk.Button(label="Migrate…")
            btn.add_css_class("flat")
            btn.connect("clicked", lambda *a, bk=b, r=res: _manual_migration(window, bk, r, migration_win))
            row.add_suffix(btn)
            lb.append(row)
        if not lb.get_first_child():
            lb.append(Adw.ActionRow(title="No sidecars found in your library",
                                    subtitle="Point the assistant at an audiobook folder above."))
    browse_btn.connect("clicked", lambda *a: browse_folder())
    folder_entry.connect("activate", lambda *a: analyze())
    scan_all()


def _manual_migration(window, book, result, parent_win=None):
    files = window.repo.files(book.id)
    if not files:
        message(window.window, "No files", "This audiobook has no indexed files.")
        return
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    box.append(W.text_label("Manual migration", ("title-3",)))
    box.append(W.text_label(
        "Choose the file and position where you stopped listening in Smart "
        "AudioBook Player. Nuxel Book Player stores this in its own database.",
        ("nbp-muted",), wrap=True))
    options = [(f.rel_path, f.rel_path) for f in files]
    dd, keys = combo(options, files[0].rel_path)
    box.append(form_row("File", widget=dd))
    pos, get_pos = time_spin(0, 999)
    box.append(form_row("Position in file", widget=pos))
    ov, get_overall = time_spin(0, 9999)
    box.append(form_row("…or overall position", widget=ov))
    report_label = W.text_label("", ("nbp-muted",), wrap=True)
    box.append(report_label)
    apply_btn = Gtk.Button(label="Apply migration")
    apply_btn.add_css_class("suggested-action")
    apply_btn.set_halign(Gtk.Align.END)
    box.append(apply_btn)
    migration_win = window_dialog(window, f"Migrate — {book.display_title}", box, 520, 420)
    migration_win.present()

    def do_apply():
        idx = keys.index(keys[dd.get_selected()])
        overall = get_overall()
        plan = mig.manual_plan(book.id, files, idx, get_pos(),
                               overall_ns=overall if overall else None)
        window.repo.save_progress(book.id, plan["file_index"], files[plan["file_index"]].rel_path,
                                  plan["position_ns"], plan["overall_ns"] or plan["position_ns"],
                                  book.total_duration_ns, None if not book.total_duration_ns else
                                  (100.0 * (plan["overall_ns"] or plan["position_ns"]) / book.total_duration_ns),
                                  window.settings.get("playback", "default_speed"))
        window.repo.record_migration(book.folder_path or "", util.now_ns(), util.now_ns(),
                                     plan["report"])
        window.repo.add_history(book.id, "migration", plan["file_index"],
                                files[plan["file_index"]].rel_path, plan["position_ns"],
                                plan["overall_ns"], "manual Smart AudioBook Player migration")
        report = plan["report"]
        report_label.set_text(
            "Imported:\n" + "\n".join(f"• {i['field']}: {i['value']} ({i['status']})"
                                     for i in report["items"][:10]))
        window.reload_library()
        toast(window, "Listening position imported")
        win.close()



# -------------------------------------------------------------- backup/restore
def backup(window):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    box.set_margin_start(16)
    box.set_margin_end(16)
    box.set_margin_top(12)
    box.append(W.text_label("Backup and restore", ("title-2",)))
    box.append(W.text_label(
        "Progress, bookmarks, characters, notes, history, statistics, queue, "
        "favorites, custom metadata and preferences are exported as a portable "
        "versioned JSON file. Live SQLite databases are never synchronised between "
        "running installations.", ("nbp-muted",), wrap=True))
    full = Gtk.Button(label="Export complete JSON backup…")
    full.add_css_class("suggested-action")
    box.append(full)
    lib = Gtk.Button(label="Export library backup…")
    box.append(lib)
    restore = Gtk.Button(label="Restore from backup…")
    box.append(restore)
    book_bar = W.hbox(6)
    book_exp = Gtk.Button(label="Export current audiobook…")
    book_exp.connect("clicked", lambda *a: _export_current_book(window))
    book_bar.append(book_exp)
    box.append(W.text_label("Individual audiobook", ("nbp-section-title",)))
    box.append(book_bar)
    db_backup = Gtk.Button(label="Save raw database copy…")
    box.append(W.text_label("Advanced", ("nbp-section-title",)))
    box.append(db_backup)
    win = window_dialog(window, "Backup and restore", box, 560, 600)
    win.present()

    def do_export_full():
        chooser = Gtk.FileChooserNative.new("Export backup", window,
                                            Gtk.FileChooserAction.SAVE, "Export", "Cancel")
        chooser.set_current_name("nuxel-bookplayer-backup.json")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                path = c.get_file().get_path()
                if path:
                    from ..backup import export_backup
                    data = export_backup(window.repo, window.settings)
                    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
                    toast(window, "Backup exported")
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def do_export_library():
        chooser = Gtk.FileChooserNative.new("Export library backup", window,
                                            Gtk.FileChooserAction.SAVE, "Export", "Cancel")
        chooser.set_current_name("nuxel-bookplayer-library.json")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                path = c.get_file().get_path()
                if path:
                    from ..backup import export_backup
                    data = export_backup(window.repo, window.settings, include_history=False)
                    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
                    toast(window, "Library backup exported")
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def do_restore():
        chooser = Gtk.FileChooserNative.new("Restore backup", window,
                                            Gtk.FileChooserAction.OPEN, "Open", "Cancel")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                path = c.get_file().get_path()
                if path:
                    _restore_preview(window, path, win)
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def do_db_backup():
        chooser = Gtk.FileChooserNative.new("Save database copy", window,
                                            Gtk.FileChooserAction.SAVE, "Save", "Cancel")
        chooser.set_current_name("nuxel-bookplayer.sqlite3")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                path = c.get_file().get_path()
                if path:
                    window.app.db.backup_to(path)
                    toast(window, "Database copy saved")
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    full.connect("clicked", lambda *a: do_export_full())
    lib.connect("clicked", lambda *a: do_export_library())
    restore.connect("clicked", lambda *a: do_restore())
    db_backup.connect("clicked", lambda *a: do_db_backup())


def _restore_preview(window, path, parent):
    from ..backup import load_backup, preview_changes, apply_backup
    try:
        data = load_backup(path)
    except ValueError as exc:
        message(window.window, "Invalid backup", str(exc))
        return
    preview = preview_changes(window.repo, data)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    rows = row_list()
    rows.append(form_row("Backup version", str(data.get("format"))))
    rows.append(form_row("Audiobooks in backup", str(len(data.get("books", [])))))
    rows.append(form_row("New books", str(preview["new"])))
    rows.append(form_row("Updated books", str(preview["update"])))
    rows.append(form_row("Conflicts", str(preview["conflicts"])))
    box.append(rows)
    mode = Gtk.CheckButton(label="Replace existing progress instead of merging")
    box.append(mode)
    go = Gtk.Button(label="Restore")
    go.add_css_class("suggested-action")
    go.set_halign(Gtk.Align.END)
    box.append(go)
    win = window_dialog(window, "Restore preview", box, 480, 420)
    win.present()

    def do():
        try:
            apply_backup(window.repo, data, replace=mode.get_active())
        except Exception as exc:
            message(window.window, "Restore failed", str(exc))
            return
        window.reload_library()
        toast(window, "Backup restored")
        win.close()
    go.connect("clicked", lambda *a: do())


def _export_current_book(window):
    book = _require_book(window)
    if not book:
        return
    from ..backup import export_book
    chooser = Gtk.FileChooserNative.new("Export audiobook data", window,
                                        Gtk.FileChooserAction.SAVE, "Export", "Cancel")
    chooser.set_current_name(f"{book.display_title}.nbpbook.json")
    def resp(c, r):
        if r == Gtk.ResponseType.ACCEPT:
            path = c.get_file().get_path()
            if path:
                Path(path).write_text(json.dumps(export_book(window.repo, book.id), indent=2),
                                      encoding="utf-8")
                toast(window, "Audiobook data exported")
        c.destroy()
    chooser.connect("response", resp)
    chooser.show()


# -------------------------------------------------------------- Opus converter
def convert(window):
    book = window.controller.book
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    box.append(W.text_label(
        "Convert audiobook audio to Opus. This is a lossy re-encode: quality "
        "may decrease. Originals are never modified; output goes to a folder you "
        "choose and is verified before you can switch the library to it.",
        ("nbp-muted",), wrap=True))
    src_row = W.hbox(6)
    src_entry = Gtk.Entry()
    src_entry.set_hexpand(True)
    if book and book.folder_path:
        src_entry.set_text(book.folder_path)
    browse_src = Gtk.Button(label="Source…")
    src_row.append(src_entry)
    src_row.append(browse_src)
    box.append(form_row("Audiobook folder", widget=src_row))
    dst_row = W.hbox(6)
    dst_entry = Gtk.Entry()
    dst_entry.set_hexpand(True)
    if book and book.folder_path:
        dst_entry.set_text(str(Path(book.folder_path).parent / (Path(book.folder_path).name + " (Opus)")))
    browse_dst = Gtk.Button(label="Output…")
    dst_row.append(dst_entry)
    dst_row.append(browse_dst)
    box.append(form_row("Output folder", widget=dst_row))
    bitrate_dd, bitrate_keys = combo([("24", "24 kbps (speech)"), ("32", "32 kbps"),
                                      ("48", "48 kbps"), ("64", "64 kbps (default)"),
                                      ("96", "96 kbps"), ("custom", "Custom")], "64")
    box.append(form_row("Bitrate", widget=bitrate_dd))
    custom_bitrate = number_spin(64, 8, 512, 8, 0, "", 90)
    box.append(form_row("Custom bitrate (kbps)", widget=custom_bitrate))
    mode_dd, mode_keys = combo([("both", "Keep stereo"), ("mono", "Force mono")], "both")
    box.append(form_row("Channels", widget=mode_dd))
    progress = Gtk.ProgressBar()
    box.append(progress)
    status = W.text_label("", ("nbp-muted",), wrap=True)
    box.append(status)
    start = Gtk.Button(label="Start conversion")
    start.add_css_class("suggested-action")
    start.set_halign(Gtk.Align.END)
    box.append(start)
    win = window_dialog(window, "Convert to Opus", box, 600, 700)
    win.present()
    state = {"running": False, "cancel": None}

    def pick_src():
        chooser = Gtk.FileChooserNative.new("Source folder", window,
                                            Gtk.FileChooserAction.SELECT_FOLDER, "Choose", "Cancel")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                src_entry.set_text(c.get_file().get_path() or "")
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def pick_dst():
        chooser = Gtk.FileChooserNative.new("Output folder", window,
                                            Gtk.FileChooserAction.SELECT_FOLDER, "Choose", "Cancel")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                dst_entry.set_text(c.get_file().get_path() or "")
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def do_start():
        if state["running"]:
            if state["cancel"]:
                state["cancel"].set()
            return
        src = src_entry.get_text().strip()
        dst = dst_entry.get_text().strip()
        if not os.path.isdir(src) or not dst:
            toast(window, "Choose source and output folders")
            return
        key = bitrate_keys[bitrate_dd.get_selected()]
        bitrate = int(custom_bitrate.get_value()) if key == "custom" else int(key)
        mono = mode_keys[mode_dd.get_selected()] == "mono"
        from ..converter import convert_book
        cancel = threading.Event()
        state["running"] = True
        state["cancel"] = cancel
        start.set_label("Cancel")

        def progress(done, total, name):
            GLib.idle_add(lambda: (progress.set_fraction(done / max(1, total)),
                                   status.set_text(f"{done}/{total} — {name}"),
                                   False)[2])
        def work():
            report = convert_book(src, dst, bitrate_kbps=bitrate, mono=mono,
                                  cancel=cancel, progress=progress,
                                  probe=window.app.library._probe)
            def done():
                state["running"] = False
                start.set_label("Start conversion")
                status.set_text(f"Converted {report['converted']} of {report['total']} files; "
                                f"{report['failed']} failed.")
                if report.get("output_folder"):
                    offer = Gtk.Button(label="Use converted files")
                    offer.set_halign(Gtk.Align.START)
                    offer.connect("clicked", lambda *a: _switch_to_opus(window, src, report, win))
                    box.append(offer)
                return False
            GLib.idle_add(done)
        threading.Thread(target=work, daemon=True).start()
    browse_src.connect("clicked", lambda *a: pick_src())
    browse_dst.connect("clicked", lambda *a: pick_dst())
    start.connect("clicked", lambda *a: do_start())


def _switch_to_opus(window, src, report, win):
    book = window.repo.book_by_folder(src)
    def do():
        try:
            if book:
                window.app.library.reconcile_relocated(book.id, report["output_folder"])
                window.reload_library()
            toast(window, "Library now points at the converted copy")
            win.close()
        except ValueError as exc:
            toast(window, str(exc))
    message(window.window, "Use the converted audiobook?",
            "The library entry will point at the Opus copy. The original files remain untouched.",
            accept_label="Use converted", on_accept=do)


# ------------------------------------------------------------------- casting
def casting(window):
    from ..casting import discover_renderers
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    box.append(W.text_label(
        "Discover DLNA/UPnP renderers on your local network. Nuxel Book Player "
        "serves the current file through a temporary, token-protected HTTP server "
        "that only exposes the stream you are casting — never the whole library.",
        ("nbp-muted",), wrap=True))
    if not window.settings.get("integration", "casting_enabled", True):
        box.append(W.text_label("Casting is disabled in settings.", ("nbp-muted",)))
    status = W.text_label("Not connected", ("nbp-muted",))
    box.append(status)
    lb = row_list()
    box.append(scrolled_list(lb))
    scan = Gtk.Button(label="Search for devices")
    box.append(scan)
    win = window_dialog(window, "Casting & remote playback", box, 560, 620)
    win.present()
    devices = []

    def render():
        while lb.get_first_child():
            lb.remove(lb.get_first_child())
        if not devices:
            lb.append(Adw.ActionRow(title="No devices found yet",
                                    subtitle="Press “Search for devices”."))
            return
        for dev in devices:
            row = Adw.ActionRow(title=dev.get("name", "Renderer"), subtitle=dev.get("type", ""))
            connect = Gtk.Button(label="Connect")
            connect.add_css_class("flat")
            connect.connect("clicked", lambda *a, d=dev: _cast_connect(window, d, status, win))
            row.add_suffix(connect)
            lb.append(row)
        if window.window.caster and window.window.caster.active:
            status.set_text(f"Connected to {window.window.caster.device_name}")

    def do_scan():
        scan.set_sensitive(False)
        status.set_text("Searching…")
        def work():
            found = discover_renderers(timeout=3.0)
            def done():
                devices.clear(); devices.extend(found)
                scan.set_sensitive(True)
                status.set_text(f"{len(found)} device(s) found")
                render()
                return False
            GLib.idle_add(done)
        threading.Thread(target=work, daemon=True).start()
    scan.connect("clicked", lambda *a: do_scan())
    render()


def _cast_connect(window, device, status, win):
    from ..casting import Caster
    if window.window.caster is None:
        window.window.caster = Caster(window)
    try:
        window.window.caster.connect(device)
        status.set_text(f"Connected to {device.get('name')}")
        toast(window, "Casting started")
        win.close()
    except Exception as exc:
        message(window.window, "Casting failed", str(exc))


# ------------------------------------------------------------ toolbar config
def toolbar_config(window):
    from .constants_ui import DEFAULT_TOOLBAR
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    box.append(W.text_label("Choose which quick actions appear on the player.",
                            ("nbp-muted",), wrap=True))
    active = list(window.settings.get("interface", "toolbar_items") or DEFAULT_TOOLBAR)
    switches = {}
    lb = row_list()
    for key, spec in QUICK_TOOLBAR_ITEMS.items():
        sw = Gtk.Switch()
        sw.set_active(key in active)
        switches[key] = sw
        lb.append(_switch_row(spec["label"], spec.get("icon"), sw))
    box.append(scrolled_list(lb))
    save = Gtk.Button(label="Apply")
    save.add_css_class("suggested-action")
    save.set_halign(Gtk.Align.END)
    box.append(save)
    win = window_dialog(window, "Quick toolbar", box, 480, 640)
    win.present()

    def do_save():
        keys = [k for k in QUICK_TOOLBAR_ITEMS if switches[k].get_active()]
        window.settings.set("interface", "toolbar_items", keys)
        window.player_pane._build_quick_bar()
        win.close()
    save.connect("clicked", lambda *a: do_save())


def _switch_row(title, subtitle, switch):
    row = Adw.ActionRow(title=title)
    if subtitle and not subtitle.startswith("nbp-"):
        row.set_subtitle(subtitle)
    row.add_suffix(switch)
    row.set_activatable_widget(switch)
    return row


# -------------------------------------------------------------- preferences
def preferences(window):
    from .preferences import PreferencesWindow
    prefs = PreferencesWindow(window)
    prefs.present()
