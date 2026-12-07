"""Dialogs: book details, metadata & cover, bookmarks, characters, notes,
chapters, history, queue, playback speed and the sleep timer."""
import os
import shutil
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Adw, GLib, Pango, Gdk, Gio, GdkPixbuf  # noqa: E402
from html import escape as esc  # noqa: E402

from . import widgets as W  # noqa: E402
from .dialog_helpers import (window_dialog, message, form_row, number_spin, combo,  # noqa: E402
                             time_spin, row_list, scrolled_list, toast)
from .. import util  # noqa: E402
from .. import metadata as md  # noqa: E402
from ..engine import EQ_PRESETS, EQ_FREQS  # noqa: E402
from ..settings import SPEED_PRESETS  # noqa: E402
from ..sleeptimer import PRESETS_MINUTES  # noqa: E402

NS = 1_000_000_000


def _remove_cover(window, book, preview):
    window.repo.update_book_fields(book.id, cover_file=book.cover_embedded_cache)
    window.reload_library()
    window.player_pane.refresh_all()
    if book.cover_embedded_cache:
        preview.set_cover(window.app.artwork.thumbnail(book.cover_embedded_cache, 440))
    toast(window, "Custom cover removed")


def _require_book(window, book=None):
    book = book or window.controller.book
    if not book:
        toast(window, "Open an audiobook first")
    return book


# ---------------------------------------------------------------- book details
def book_details(window, book=None):
    book = _require_book(window, book)
    if not book:
        return
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    box.set_margin_top(10)
    box.set_margin_bottom(10)
    box.set_margin_start(14)
    box.set_margin_end(14)
    header = W.hbox(14)
    cover = W.Cover(size=132, css=("nbp-cover", "nbp-cover-large"))
    path = book.cover_file or book.cover_embedded_cache or book.cover_online_cache
    if path:
        cover.set_cover(window.app.artwork.thumbnail(path, 264))
    header.append(cover)
    info = W.vbox(2)
    info.append(W.text_label(book.display_title, ("title-2",), wrap=True, xalign=0))
    for label, value in (("Author", book.author), ("Narrator", book.narrator),
                         ("Series", book.series), ("Genre", book.genre),
                         ("Published", book.year), ("Language", book.language),
                         ("ISBN", book.isbn), ("Publisher", book.publisher)):
        if value:
            info.append(W.text_label(f"{label}: {value}", ("nbp-book-sub",), wrap=True, xalign=0))
    header.append(info)
    box.append(header)
    state = window.repo.progress(book.id) or {}
    meta = row_list()
    files = window.repo.files(book.id)
    total = book.total_duration_ns or 0
    pos = int(state.get("book_position_ns") or 0)
    pct = (pos / total * 100) if total else 0
    rows = [
        ("Files", f"{len(files)}"),
        ("Total duration", util.format_clock(total)),
        ("Position", util.format_clock(pos)),
        ("Progress", f"{pct:.1f}% • {util.format_human(max(0, total - pos))} left"),
        ("Status", book.status),
        ("Speed", f"{float(state.get('speed') or 1.0):g}x"),
        ("First played", _ts(book.first_played_ns)),
        ("Last played", _ts(book.last_played_ns)),
        ("Folder", book.folder_path or "—"),
    ]
    for label, value in rows:
        meta.append(form_row(label, value))
    box.append(meta)
    if book.description:
        box.append(W.text_label("Description", ("nbp-section-title",)))
        box.append(W.text_label(book.description, ("nbp-book-sub",), wrap=True))
    file_list = row_list()
    for f in files:
        r = Adw.ActionRow(title=f.title or f.rel_path,
                          subtitle=util.format_clock(f.duration_ns))
        if f.exists is False or not os.path.isfile(f.abs_path):
            r.add_suffix(Gtk.Image.new_from_icon_name("dialog-warning-symbolic"))
        file_list.append(r)
    expander = Adw.ExpanderRow(title="All files")
    expander.add_row(file_list)
    box.append(expander)
    content = Gtk.ScrolledWindow()
    content.set_child(box)
    content.set_vexpand(True)
    win = window_dialog(window, "Audiobook details", content, 560, 720)
    win.present()


def _ts(ns):
    if not ns:
        return "—"
    from datetime import datetime
    return datetime.fromtimestamp(ns / NS).strftime("%Y-%m-%d %H:%M")


# --------------------------------------------------------------------- metadata
def edit_metadata(window, book=None):
    book = _require_book(window, book)
    if not book:
        return
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    box.set_margin_bottom(10)
    fields = {}
    for key, label in (("title", "Title"), ("author", "Author"),
                       ("narrator", "Narrator"), ("series", "Series"),
                       ("series_index", "Series number"), ("genre", "Genre"),
                       ("year", "Publication year"), ("language", "Language"),
                       ("isbn", "ISBN"), ("publisher", "Publisher")):
        entry = Gtk.Entry()
        entry.set_text(getattr(book, key) or "")
        entry.set_hexpand(True)
        fields[key] = entry
        box.append(form_row(label, widget=entry))
    desc = Gtk.TextView()
    desc.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    buf = desc.get_buffer()
    buf.set_text(book.description or "")
    desc_sw = Gtk.ScrolledWindow()
    desc_sw.set_min_content_height(120)
    desc_sw.set_child(desc)
    box.append(W.text_label("Description", ("nbp-section-title",)))
    box.append(desc_sw)
    sw = Gtk.ScrolledWindow()
    sw.set_child(box)
    sw.set_vexpand(True)

    actions = W.hbox(6, halign=Gtk.Align.END)
    actions.set_margin_end(14)
    actions.set_margin_bottom(12)
    save = Gtk.Button(label="Save metadata")
    save.add_css_class("suggested-action")
    cancel = Gtk.Button(label="Cancel")
    actions.append(cancel)
    actions.append(save)

    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    outer.append(sw)
    outer.append(actions)
    win = window_dialog(window, "Edit metadata", outer, 560, 720)
    cancel.connect("clicked", lambda *a: win.close())

    def do_save():
        values = {k: (v.get_text().strip() or None) for k, v in fields.items()}
        start, end = buf.get_bounds()
        values["description"] = buf.get_text(start, end, False).strip() or None
        values["metadata_source"] = "user"
        window.repo.update_book_fields(book.id, **values)
        window.reload_library()
        window.player_pane.refresh_all()
        toast(window, "Metadata saved (database only; audio files untouched)")
        win.close()
    save.connect("clicked", lambda *a: do_save())
    win.present()


def change_cover(window, book=None):
    book = _require_book(window, book)
    if not book:
        return
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    preview = W.Cover(size=220, css=("nbp-cover", "nbp-cover-large"))
    box.append(preview)
    choose = Gtk.Button(label="Choose image…")
    remove = Gtk.Button(label="Remove custom cover")
    paste = Gtk.Button(label="Paste from clipboard")
    reset = Gtk.Button(label="Use embedded/local cover")
    actions = W.hbox(6)
    for b in (choose, remove, reset):
        actions.append(b)
    box.append(actions)
    box.append(paste)
    pick = Gtk.FileFilter()
    pick.set_name("Images")
    for ext in ("jpg", "jpeg", "png", "webp"):
        pick.add_suffix(ext)

    def pick_image():
        chooser = Gtk.FileChooserNative.new("Select cover image", window,
                                            Gtk.FileChooserAction.OPEN, "Use", "Cancel")
        chooser.add_filter(pick)
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                path = c.get_file().get_path()
                if path:
                    apply_cover_file(path)
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def apply_cover_file(path):
        try:
            stored, digest = window.app.artwork.store_file(book.uuid, path, source="custom")
        except ValueError:
            toast(window, "That image is not a valid JPG/PNG/WebP")
            return
        window.repo.update_book_fields(book.id, cover_file=stored)
        window.repo.record_artwork(book.id, "cover", stored, "custom", digest)
        preview.set_cover(window.app.artwork.thumbnail(stored, 440))
        window.reload_library()
        window.player_pane.refresh_all()
        toast(window, "Cover updated")

    def reset_cover():
        local = md.local_artwork(book.folder_path) if book.folder_path else None
        if local:
            apply_cover_file(local)
            return
        window.repo.update_book_fields(book.id, cover_file=book.cover_embedded_cache)
        window.reload_library()
        window.player_pane.refresh_all()

    def paste_cover():
        try:
            clipboard = window.get_clipboard()
            formats = clipboard.get_formats()
            data = None
            if formats.contain_mime_type("image/png"):
                data = clipboard.read_value_async(Gdk.Texture, 1, None, on_paste, None)
            else:
                toast(window, "Clipboard does not contain an image")
        except Exception as exc:
            toast(window, f"Clipboard error: {exc}")

    def on_paste(clip, result, _):
        try:
            texture = clip.read_value_finish(result)
            save_pixbuf = texture.save_to_png_bytes()
            data = bytes(save_pixbuf.get_data())
            path = Path(window.app.artwork.root) / f"{book.uuid}-paste.png"
            path.write_bytes(data)
            apply_cover_file(str(path))
        except Exception as exc:
            toast(window, f"Paste failed: {exc}")

    choose.connect("clicked", lambda *a: pick_image())
    remove.connect("clicked", lambda *a: _remove_cover(window, book, preview))
    reset.connect("clicked", lambda *a: reset_cover())
    paste.connect("clicked", lambda *a: paste_cover())
    win = window_dialog(window, "Change cover", box, 420, 560)
    if path := (book.cover_file or book.cover_embedded_cache):
        preview.set_cover(window.app.artwork.thumbnail(path, 440))
    win.present()


# ------------------------------------------------------------------- bookmarks
def bookmarks(window, book=None):
    book = book or window.controller.book
    if not book:
        toast(window, "Open an audiobook first")
        return
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    toolbar = W.hbox(6)
    toolbar.set_margin_start(12)
    toolbar.set_margin_end(12)
    search = Gtk.SearchEntry()
    search.set_placeholder_text("Search bookmarks")
    search.set_hexpand(True)
    fav_filter = Gtk.ToggleButton(label="Favorites only")
    sort_btn = Gtk.Button(label="Sort")
    sort_state = {"key": "position"}
    add = Gtk.Button(label="Add bookmark")
    add.add_css_class("suggested-action")
    for w in (search, fav_filter, add):
        toolbar.append(w)
    box.append(toolbar)
    lb = row_list()
    sw = scrolled_list(lb)
    box.append(sw)
    export = Gtk.Button(label="Export bookmarks…")
    imp = Gtk.Button(label="Import bookmarks…")
    footer = W.hbox(6)
    footer.set_margin_start(12)
    footer.set_margin_end(12)
    footer.set_margin_bottom(10)
    footer.append(export)
    footer.append(imp)
    box.append(footer)
    win = window_dialog(window, f"Bookmarks — {book.display_title}", box, 600, 720)
    win.present()

    def render():
        while lb.get_first_child():
            lb.remove(lb.get_first_child())
        items = window.repo.bookmarks(book.id)
        q = search.get_text().strip().casefold()
        if q:
            items = [b for b in items if q in (b.label or "").casefold()
                     or q in (b.note or "").casefold() or q in (b.chapter or "").casefold()]
        if fav_filter.get_active():
            items = [b for b in items if b.favorite]
        key = sort_state["key"]
        if key == "position":
            items.sort(key=lambda b: b.book_position_ns)
        else:
            items.sort(key=lambda b: b.created_ns or 0, reverse=True)
        if not items:
            lb.append(Adw.ActionRow(title=esc("No bookmarks"),  subtitle=esc("Tap “Add bookmark” to create one.")))
            return
        for b in items:
            row = Adw.ActionRow(title=b.label or "Bookmark",
                                subtitle=_bookmark_subtitle(b))
            row.set_activatable(True)
            row.connect("activated", lambda r, bm=b: (window.controller.open_book(book.id),
                                                     window.controller.seek_book(bm.book_position_ns),
                                                     window.show_player(), win.close()))
            fav = Gtk.ToggleButton()
            fav.set_icon_name("starred-symbolic")
            fav.set_active(b.favorite)
            fav.add_css_class("flat")
            fav.connect("toggled", lambda btn, bm=b: window.repo.update_bookmark(
                bm.id, favorite=btn.get_active()))
            row.add_suffix(fav)
            edit = Gtk.Button(icon_name="document-edit-symbolic")
            edit.add_css_class("flat")
            edit.connect("clicked", lambda *a, bm=b: _edit_bookmark(window, bm, render))
            row.add_suffix(edit)
            delete = Gtk.Button(icon_name="user-trash-symbolic")
            delete.add_css_class("flat")
            delete.connect("clicked", lambda *a, bm=b: _delete_bookmark(window, bm, render))
            row.add_suffix(delete)
            lb.append(row)

    def add_now():
        anchor = window.controller.current_bookmark_anchor() if window.controller.book and \
            window.controller.book.id == book.id else None
        if not anchor:
            state = window.repo.progress(book.id) or {}
            anchor = {"file_index": int(state.get("file_index") or 0),
                      "file_rel_path": state.get("file_rel_path"),
                      "position_ns": int(state.get("position_ns") or 0),
                      "book_position_ns": int(state.get("book_position_ns") or 0),
                      "chapter": None}
        label = f"Bookmark {util.format_clock(anchor['book_position_ns'])}"
        _edit_bookmark(window, None, render, anchor=anchor, title=label)

    def export_now():
        chooser = Gtk.FileChooserNative.new("Export bookmarks", window,
                                            Gtk.FileChooserAction.SAVE, "Export", "Cancel")
        chooser.set_current_name(f"{book.display_title} - bookmarks.json")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                path = c.get_file().get_path()
                if path:
                    import json
                    data = {"format": "nuxel-bookplayer-bookmarks/1", "book_uuid": book.uuid,
                            "bookmarks": [b.__dict__ for b in window.repo.bookmarks(book.id)]}
                    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
                    toast(window, "Bookmarks exported")
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def import_now():
        chooser = Gtk.FileChooserNative.new("Import bookmarks", window,
                                            Gtk.FileChooserAction.OPEN, "Import", "Cancel")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                path = c.get_file().get_path()
                if path:
                    _import_bookmarks(window, book, path)
                    render()
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    search.connect("search-changed", lambda *a: render())
    fav_filter.connect("toggled", lambda *a: render())
    add.connect("clicked", lambda *a: add_now())
    export.connect("clicked", lambda *a: export_now())
    imp.connect("clicked", lambda *a: import_now())
    render()


def _bookmark_subtitle(b):
    bits = [util.format_clock(b.book_position_ns)]
    if b.chapter:
        bits.append(b.chapter)
    if b.note:
        bits.append(b.note)
    if b.created_ns:
        bits.append(util.date_key(b.created_ns))
    return " • ".join(bits)


def _delete_bookmark(window, bm, refresh):
    def do():
        window.repo.delete_bookmark(bm.id)
        refresh()
    if window.settings.get("interface", "bookmark_confirm_delete"):
        message(window.window, "Delete bookmark?", bm.label or "Bookmark",
                accept_label="Delete", destructive=True, on_accept=do)
    else:
        do()


def _edit_bookmark(window, bm, refresh, anchor=None, title=None):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    label = Gtk.Entry()
    label.set_text((bm.label if bm else title) or "")
    note = Gtk.TextView()
    note.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    nbuf = note.get_buffer()
    nbuf.set_text((bm.note if bm else "") or "")
    box.append(form_row("Label", widget=label))
    box.append(W.text_label("Note", ("nbp-section-title",)))
    sw_note = Gtk.ScrolledWindow()
    sw_note.set_min_content_height(90)
    sw_note.set_child(note)
    box.append(sw_note)
    pos_box, get_pos = time_spin(bm.book_position_ns if bm else (anchor or {}).get("book_position_ns", 0), 999)
    box.append(form_row("Position", widget=pos_box))
    save = Gtk.Button(label="Save")
    save.add_css_class("suggested-action")
    save.set_halign(Gtk.Align.END)
    box.append(save)
    win = window_dialog(window, "Edit bookmark" if bm else "New bookmark", box, 420, 420)
    win.present()

    def do_save():
        start, end = nbuf.get_bounds()
        text = nbuf.get_text(start, end, False).strip()
        if bm:
            window.repo.update_bookmark(bm.id, label=label.get_text() or None, note=text,
                                        book_position_ns=get_pos())
        else:
            window.repo.add_bookmark(window.controller.book.id if window.controller.book else None,
                                     label.get_text() or "Bookmark", text,
                                     anchor["file_index"], anchor["file_rel_path"],
                                     anchor["position_ns"], get_pos(),
                                     chapter=anchor.get("chapter"))
        refresh()
        win.close()
    save.connect("clicked", lambda *a: do_save())


def _import_bookmarks(window, book, path):
    import json
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        toast(window, "Not a valid bookmark file")
        return
    items = data.get("bookmarks") if isinstance(data, dict) else data
    if not isinstance(items, list):
        toast(window, "No bookmarks found")
        return
    count = 0
    for item in items:
        try:
            window.repo.add_bookmark(book.id, item.get("label") or "Imported bookmark",
                                     item.get("note"), int(item.get("file_index") or 0),
                                     item.get("file_rel_path"),
                                     int(item.get("position_ns") or 0),
                                     int(item.get("book_position_ns") or 0),
                                     chapter=item.get("chapter"))
            count += 1
        except (TypeError, ValueError):
            continue
    toast(window, f"Imported {count} bookmarks")


# ----------------------------------------------------------------- characters
def characters(window, book=None):
    book = _require_book(window, book)
    if not book:
        return
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    toolbar = W.hbox(6)
    toolbar.set_margin_start(12)
    toolbar.set_margin_end(12)
    search = Gtk.SearchEntry()
    search.set_placeholder_text("Search characters")
    search.set_hexpand(True)
    add = Gtk.Button(label="Add character")
    add.add_css_class("suggested-action")
    toolbar.append(search)
    toolbar.append(add)
    box.append(toolbar)
    lb = row_list()
    box.append(scrolled_list(lb))
    footer = W.hbox(6)
    footer.set_margin_start(12)
    footer.set_margin_end(12)
    exp = Gtk.Button(label="Export…")
    imp = Gtk.Button(label="Import…")
    footer.append(exp)
    footer.append(imp)
    box.append(footer)
    win = window_dialog(window, f"Characters — {book.display_title}", box, 600, 720)
    win.present()

    def render():
        while lb.get_first_child():
            lb.remove(lb.get_first_child())
        q = search.get_text().strip().casefold()
        chars = window.repo.characters(book.id)
        if q:
            chars = [c for c in chars if q in (c.name or "").casefold()
                     or q in (c.aliases or "").casefold() or q in (c.description or "").casefold()]
        if not chars:
            lb.append(Adw.ActionRow(title="No characters yet",
                                    subtitle="Add people to keep track of who is who."))
            return
        for c in sorted(chars, key=lambda x: (x.sort_order, (x.name or "").casefold())):
            reveal = window.repo.book_setting(book.id, "show_spoilers", False)
            sub = c.role or ""
            if c.spoiler and not reveal:
                sub = (sub + " • " if sub else "") + "Spoiler hidden"
            row = Adw.ExpanderRow(title=c.name, subtitle=sub)
            if c.aliases:
                row.add_row(form_row("Also known as", c.aliases))
            if c.description:
                row.add_row(W.text_label(c.description, ("nbp-book-sub",), wrap=True))
            if c.relationships:
                row.add_row(W.text_label(f"Relationships: {c.relationships}", ("nbp-book-sub",), wrap=True))
            if c.notes:
                row.add_row(W.text_label(c.notes, ("nbp-book-sub",), wrap=True))
            if c.first_appearance_ns:
                row.add_row(form_row("First appearance", util.format_clock(c.first_appearance_ns)))
            edit = Gtk.Button(icon_name="document-edit-symbolic")
            edit.add_css_class("flat")
            edit.connect("clicked", lambda *a, ch=c: _edit_character(window, book, ch, render))
            row.add_suffix(edit)
            jump = Gtk.Button(icon_name="go-jump-symbolic")
            jump.add_css_class("flat")
            jump.connect("clicked", lambda *a, ch=c: _jump(window, book, ch.first_appearance_ns))
            row.add_suffix(jump)
            delete = Gtk.Button(icon_name="user-trash-symbolic")
            delete.add_css_class("flat")
            delete.connect("clicked", lambda *a, ch=c: _delete_character(window, ch, render))
            row.add_suffix(delete)
            lb.append(row)

    def export_now():
        chooser = Gtk.FileChooserNative.new("Export characters", window,
                                            Gtk.FileChooserAction.SAVE, "Export", "Cancel")
        chooser.set_current_name(f"{book.display_title} - characters.json")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                path = c.get_file().get_path()
                if path:
                    import json
                    data = {"format": "nuxel-bookplayer-characters/1", "book_uuid": book.uuid,
                            "characters": [c.__dict__ for c in window.repo.characters(book.id)]}
                    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
                    toast(window, "Characters exported")
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def import_now():
        chooser = Gtk.FileChooserNative.new("Import characters", window,
                                            Gtk.FileChooserAction.OPEN, "Import", "Cancel")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                path = c.get_file().get_path()
                if path:
                    import json
                    try:
                        data = json.loads(Path(path).read_text(encoding="utf-8"))
                        for c in data.get("characters", []):
                            window.repo.add_character(book.id, name=c.get("name", "?"),
                                                      aliases=c.get("aliases"), role=c.get("role"),
                                                      description=c.get("description"),
                                                      relationships=c.get("relationships"),
                                                      notes=c.get("notes"),
                                                      first_appearance_ns=c.get("first_appearance_ns"),
                                                      spoiler=bool(c.get("spoiler")))
                        toast(window, "Characters imported")
                        render()
                    except (OSError, ValueError):
                        toast(window, "Invalid character file")
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    search.connect("search-changed", lambda *a: render())
    add.connect("clicked", lambda *a: _edit_character(window, book, None, render))
    exp.connect("clicked", lambda *a: export_now())
    imp.connect("clicked", lambda *a: import_now())
    render()


def _jump(window, book, pos):
    if pos is None:
        return
    if not window.controller.book or window.controller.book.id != book.id:
        window.controller.open_book(book.id, autoplay=False)
    window.controller.seek_book(pos)
    window.show_player()


def _delete_character(window, ch, refresh):
    def do():
        window.repo.delete_character(ch.id)
        refresh()
    message(window.window, f"Delete character “{ch.name}”?", "",
            accept_label="Delete", destructive=True, on_accept=do)


def _edit_character(window, book, ch, refresh):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    entries = {}
    for key, label in (("name", "Name"), ("aliases", "Also known as"), ("role", "Role"),
                       ("relationships", "Relationships")):
        e = Gtk.Entry()
        e.set_text(getattr(ch, key) or "" if ch else "")
        entries[key] = e
        box.append(form_row(label, widget=e))
    desc = Gtk.TextView()
    desc.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    dbuf = desc.get_buffer()
    dbuf.set_text((ch.description if ch else "") or "")
    nb = Gtk.TextView()
    nb.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    nbuf = nb.get_buffer()
    nbuf.set_text((ch.notes if ch else "") or "")
    box.append(W.text_label("Description", ("nbp-section-title",)))
    sw1 = Gtk.ScrolledWindow(); sw1.set_min_content_height(70); sw1.set_child(desc); box.append(sw1)
    box.append(W.text_label("Personal notes", ("nbp-section-title",)))
    sw2 = Gtk.ScrolledWindow(); sw2.set_min_content_height(70); sw2.set_child(nb); box.append(sw2)
    spoiler = Gtk.CheckButton(label="Contains spoilers")
    spoiler.set_active(bool(ch.spoiler) if ch else False)
    box.append(spoiler)
    pos, get_pos = time_spin(ch.first_appearance_ns if ch else 0, 999)
    box.append(form_row("First appearance", widget=pos))
    save = Gtk.Button(label="Save")
    save.add_css_class("suggested-action")
    save.set_halign(Gtk.Align.END)
    box.append(save)
    win = window_dialog(window, "Edit character" if ch else "Add character", box, 460, 640)
    win.present()

    def do_save():
        s1, e1 = dbuf.get_bounds()
        s2, e2 = nbuf.get_bounds()
        fields = {k: (v.get_text() or None) for k, v in entries.items()}
        fields["description"] = dbuf.get_text(s1, e1, False).strip() or None
        fields["notes"] = nbuf.get_text(s2, e2, False).strip() or None
        fields["spoiler"] = spoiler.get_active()
        fields["first_appearance_ns"] = get_pos() or None
        if not fields.get("name"):
            toast(window, "A name is required")
            return
        if ch:
            window.repo.update_character(ch.id, **fields)
        else:
            window.repo.add_character(book.id, **fields)
        refresh()
        win.close()
    save.connect("clicked", lambda *a: do_save())


# --------------------------------------------------------------------- notes
def notes(window, book=None):
    book = _require_book(window, book)
    if not book:
        return
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    toolbar = W.hbox(6)
    toolbar.set_margin_start(12)
    toolbar.set_margin_end(12)
    add = Gtk.Button(label="New note")
    add.add_css_class("suggested-action")
    toolbar.append(W.text_label("General notes for this audiobook", ("nbp-muted",), hexpand=True))
    toolbar.append(add)
    box.append(toolbar)
    lb = row_list()
    box.append(scrolled_list(lb))
    win = window_dialog(window, f"Notes — {book.display_title}", box, 560, 640)
    win.present()

    def render():
        while lb.get_first_child():
            lb.remove(lb.get_first_child())
        items = window.repo.notes(book.id)
        if not items:
            lb.append(Adw.ActionRow(title=esc("No notes yet"),  subtitle=esc("Notes are stored locally.")))
            return
        for n in items:
            row = Adw.ExpanderRow(title=n.get("title") or "Note",
                                  subtitle=(n.get("body") or "")[:120])
            row.add_row(W.text_label(n.get("body") or "", ("nbp-book-sub",), wrap=True))
            edit = Gtk.Button(icon_name="document-edit-symbolic")
            edit.add_css_class("flat")
            edit.connect("clicked", lambda *a, nn=n: _edit_note(window, book, nn, render))
            row.add_suffix(edit)
            delete = Gtk.Button(icon_name="user-trash-symbolic")
            delete.add_css_class("flat")
            delete.connect("clicked", lambda *a, nn=n: (window.repo.delete_note(nn["id"]), render()))
            row.add_suffix(delete)
            lb.append(row)

    add.connect("clicked", lambda *a: _edit_note(window, book, None, render))
    render()


def _edit_note(window, book, note, refresh):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    title = Gtk.Entry()
    title.set_text((note or {}).get("title") or "")
    body = Gtk.TextView()
    body.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    buf = body.get_buffer()
    buf.set_text((note or {}).get("body") or "")
    box.append(form_row("Title", widget=title))
    sw = Gtk.ScrolledWindow()
    sw.set_vexpand(True)
    sw.set_child(body)
    box.append(sw)
    save = Gtk.Button(label="Save")
    save.add_css_class("suggested-action")
    save.set_halign(Gtk.Align.END)
    box.append(save)
    win = window_dialog(window, "Edit note" if note else "New note", box, 460, 520)
    win.present()

    def do_save():
        s, e = buf.get_bounds()
        text = buf.get_text(s, e, False)
        if note:
            window.repo.update_note(note["id"], title.get_text() or None, text)
        else:
            anchor = None
            if window.controller.book and window.controller.book.id == book.id:
                anchor = window.controller.book_ns
            window.repo.add_note(book.id, title.get_text() or None, text, anchor)
        refresh()
        win.close()
    save.connect("clicked", lambda *a: do_save())


# ------------------------------------------------------------------ chapters
def chapters(window, book=None):
    book = _require_book(window, book)
    if not book:
        return
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    toolbar = W.hbox(6)
    toolbar.set_margin_start(12)
    toolbar.set_margin_end(12)
    search = Gtk.SearchEntry()
    search.set_placeholder_text("Search chapters")
    search.set_hexpand(True)
    add = Gtk.Button(label="Add chapter")
    toolbar.append(search)
    toolbar.append(add)
    box.append(toolbar)
    lb = row_list()
    box.append(scrolled_list(lb))
    win = window_dialog(window, f"Chapters — {book.display_title}", box, 520, 700)
    win.present()
    c = window.controller
    active = c.book and c.book.id == book.id
    files = window.repo.files(book.id)

    def render():
        while lb.get_first_child():
            lb.remove(lb.get_first_child())
        items = window.repo.chapters(book.id)
        q = search.get_text().strip().casefold()
        if q:
            items = [ch for ch in items if q in (ch.title or "").casefold()
                     or q in str(ch.ordinal + 1)]
        current_pos = c.book_ns if active else -1
        for ch in items:
            end = ch.book_start_ns + ch.duration_ns
            row = Adw.ActionRow(title=f"{ch.ordinal + 1}. {ch.title or 'Chapter'}",
                                subtitle=f"{util.format_clock(ch.book_start_ns)} • {util.format_human(ch.duration_ns)} • {ch.source}")
            if ch.book_start_ns <= current_pos < end:
                row.add_css_class("nbp-accent")
            row.set_activatable(True)
            row.connect("activated", lambda r, chh=ch: _goto_chapter(window, book, chh.book_start_ns, win))
            if ch.source == "manual":
                edit = Gtk.Button(icon_name="document-edit-symbolic")
                edit.add_css_class("flat")
                edit.connect("clicked", lambda *a, chh=ch: _rename_chapter(window, chh, render))
                row.add_suffix(edit)
                delete = Gtk.Button(icon_name="user-trash-symbolic")
                delete.add_css_class("flat")
                delete.connect("clicked", lambda *a, chh=ch: (window.repo.delete_chapter(chh.id), render()))
                row.add_suffix(delete)
            lb.append(row)

    def add_now():
        _add_chapter(window, book, render)
    search.connect("search-changed", lambda *a: render())
    add.connect("clicked", lambda *a: add_now())
    render()


def _goto_chapter(window, book, pos, win=None):
    c = window.controller
    if not c.book or c.book.id != book.id:
        c.open_book(book.id, autoplay=False)
    c.seek_book(pos)
    window.show_player()
    if win:
        win.close()


def _rename_chapter(window, ch, refresh):
    dlg = Adw.MessageDialog(transient_for=window.window, heading="Rename chapter")
    entry = Gtk.Entry()
    entry.set_text(ch.title or "")
    entry.set_margin_top(8)
    dlg.set_extra_child(entry)
    dlg.add_response("cancel", "Cancel")
    dlg.add_response("ok", "Rename")
    dlg.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)
    def resp(d, r):
        if r == "ok":
            window.repo.rename_chapter(ch.id, entry.get_text() or None)
            refresh()
    dlg.connect("response", resp)
    dlg.present()


def _add_chapter(window, book, refresh):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    title = Gtk.Entry()
    pos, get_pos = time_spin(0, 999)
    box.append(form_row("Title", widget=title))
    box.append(form_row("Starts at", widget=pos))
    save = Gtk.Button(label="Add chapter")
    save.add_css_class("suggested-action")
    save.set_halign(Gtk.Align.END)
    box.append(save)
    win = window_dialog(window, "Add chapter", box, 420, 240)
    win.present()
    def do():
        start = get_pos()
        chapters = window.repo.chapters(book.id)
        sorted_ch = sorted(chapters + [type("C", (), {"book_start_ns": start, "duration_ns": 0})()],
                           key=lambda x: x.book_start_ns)
        idx = [i for i, ch in enumerate(sorted_ch) if ch.book_start_ns == start][0]
        nxt = sorted_ch[idx + 1].book_start_ns if idx + 1 < len(sorted_ch) else book.total_duration_ns
        window.repo.add_manual_chapter(book.id, title.get_text() or "Chapter", start,
                                       max(0, nxt - start))
        refresh()
        win.close()
    save.connect("clicked", lambda *a: do())


# -------------------------------------------------------------------- history
def history(window, book=None):
    book = book or window.controller.book
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    filter_row = W.hbox(6)
    filter_row.set_margin_start(12)
    filter_row.set_margin_end(12)
    scope = Gtk.CheckButton(label="This audiobook only")
    scope.set_active(book is not None)
    actions = Gtk.Button(label="Undo last seek")
    clear = Gtk.Button(label="Clear history…")
    filter_row.append(scope)
    filter_row.append(actions)
    filter_row.append(clear)
    box.append(filter_row)
    lb = row_list()
    box.append(scrolled_list(lb))
    win = window_dialog(window, "Playback history", box, 620, 720)
    win.present()

    def render():
        while lb.get_first_child():
            lb.remove(lb.get_first_child())
        entries = window.repo.history(book.id if (scope.get_active() and book) else None, limit=400)
        if not entries:
            lb.append(Adw.ActionRow(title=esc("No history"),  subtitle=esc("Listening events appear here.")))
            return
        for e in entries:
            when = util.date_key(e.created_ns) + " " + _hm(e.created_ns)
            title = f"{e.kind.replace('_', ' ').title()} — {util.format_clock(e.book_position_ns or 0)}"
            sub = " • ".join(x for x in (when, e.detail) if x)
            row = Adw.ActionRow(title=esc(title),  subtitle=esc(sub))
            if e.book_id and e.book_position_ns is not None:
                restore = Gtk.Button(icon_name="edit-undo-symbolic")
                restore.add_css_class("flat")
                restore.set_tooltip_text("Return to this position")
                restore.connect("clicked", lambda *a, ev=e: _restore_history(window, ev, win))
                row.add_suffix(restore)
            lb.append(row)

    def undo():
        entries = window.repo.history(book.id if (scope.get_active() and book) else None, limit=40)
        seeks = [e for e in entries if e.book_position_ns is not None and e.kind in ("seek", "file_change", "chapter")]
        if len(seeks) < 2:
            toast(window, "Nothing to undo")
            return
        target = seeks[1]
        _restore_history(window, target, win)

    def clear_all():
        def do():
            window.repo.clear_history(book.id if (scope.get_active() and book) else None)
            render()
        message(window.window, "Clear history?", "This cannot be undone.",
                accept_label="Clear", destructive=True, on_accept=do)

    scope.connect("toggled", lambda *a: render())
    actions.connect("clicked", lambda *a: undo())
    clear.connect("clicked", lambda *a: clear_all())
    render()


def _restore_history(window, entry, win=None):
    c = window.controller
    if not c.book or c.book.id != entry.book_id:
        if not entry.book_id:
            return
        c.open_book(entry.book_id, autoplay=False)
    c.seek_book(entry.book_position_ns)
    window.show_player()
    if win:
        win.close()


def _hm(ns):
    from datetime import datetime
    return datetime.fromtimestamp(ns / NS).strftime("%H:%M")


# ---------------------------------------------------------------------- queue
def queue(window):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    toolbar = W.hbox(6)
    toolbar.set_margin_start(12)
    toolbar.set_margin_end(12)
    toolbar.append(W.text_label("The queue plays in this order when enabled.", ("nbp-muted",), hexpand=True))
    box.append(toolbar)
    lb = Gtk.ListBox()
    lb.set_selection_mode(Gtk.SelectionMode.NONE)
    lb.add_css_class("boxed-list")
    lb.set_margin_start(12)
    lb.set_margin_end(12)
    box.append(scrolled_list(lb))
    win = window_dialog(window, "Audiobook queue", box, 560, 640)
    win.present()
    drag = {"row": None, "from": None}

    def render():
        while lb.get_first_child():
            lb.remove(lb.get_first_child())
        items = window.repo.queue()
        if not items:
            lb.append(Adw.ActionRow(title="Queue is empty",
                                    subtitle="Add audiobooks from the library context menu."))
            return
        for idx, item in enumerate(items):
            row = Adw.ActionRow(title=item.get("title") or f"Book {item['book_id']}")
            top = Gtk.Button(icon_name="go-top-symbolic")
            top.add_css_class("flat")
            top.connect("clicked", lambda *a, bid=item["book_id"]: _move_top(window, bid, render))
            row.add_suffix(top)
            up = Gtk.Button(icon_name="go-up-symbolic")
            up.add_css_class("flat")
            up.connect("clicked", lambda *a, i=idx: _move_relative(window, i, -1, render))
            row.add_suffix(up)
            down = Gtk.Button(icon_name="go-down-symbolic")
            down.add_css_class("flat")
            down.connect("clicked", lambda *a, i=idx: _move_relative(window, i, 1, render))
            row.add_suffix(down)
            rem = Gtk.Button(icon_name="list-remove-symbolic")
            rem.add_css_class("flat")
            rem.connect("clicked", lambda *a, bid=item["book_id"]: (window.repo.remove_from_queue(bid), render()))
            row.add_suffix(rem)
            play = Gtk.Button(icon_name="media-playback-start-symbolic")
            play.add_css_class("flat")
            play.connect("clicked", lambda *a, bid=item["book_id"]: (window.book_activated(
                window.repo.book(bid)), win.close()))
            row.add_suffix(play)
            lb.append(row)
    render()


def _move_top(window, bid, refresh):
    ids = [q["book_id"] for q in window.repo.queue() if q["book_id"] != bid]
    ids.insert(0, bid)
    window.repo.reorder_queue(ids)
    refresh()


def _move_relative(window, idx, delta, refresh):
    ids = [q["book_id"] for q in window.repo.queue()]
    j = idx + delta
    if 0 <= j < len(ids):
        ids[idx], ids[j] = ids[j], ids[idx]
        window.repo.reorder_queue(ids)
    refresh()


# --------------------------------------------------------------------- speed
def speed(window):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    box.set_margin_start(16)
    box.set_margin_end(16)
    box.set_margin_top(12)
    label = W.text_label(f"{window.controller.speed:g}x", ("title-1", "nbp-accent"), xalign=0.5)
    box.append(label)
    slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 50, 300, 5)
    slider.set_value(int(window.controller.speed * 100))
    slider.set_draw_value(False)
    box.append(slider)
    grid = Gtk.Grid(column_spacing=6, row_spacing=6)
    for i, sp in enumerate(SPEED_PRESETS):
        b = Gtk.Button(label=f"{sp:g}x")
        b.connect("clicked", lambda *a, s=sp: _set_speed(window, s, label, slider))
        grid.attach(b, i % 6, i // 6, 1, 1)
    box.append(grid)
    pitch = Gtk.CheckButton(label="Preserve pitch (recommended)")
    pitch.set_active(window.settings.get("audio", "pitch_preserve"))
    box.append(pitch)
    semis = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, -12, 12, 1)
    semis.set_value(window.settings.get("audio", "pitch_semitones") or 0)
    semis.set_draw_value(True)
    semis.set_format_value_func(lambda s, v: f"{v:+g} semitones")
    box.append(W.text_label("Pitch fine-tune", ("nbp-section-title",)))
    box.append(semis)
    def changed(*a):
        window.settings.update("audio", {"pitch_preserve": pitch.get_active(),
                                         "pitch_semitones": semis.get_value()})
        from ..application import BookPlayerApplication
        window.app.reload_audio()
    pitch.connect("toggled", changed)
    semis.connect("value-changed", changed)
    def on_slider(*a):
        s = slider.get_value() / 100.0
        label.set_text(f"{s:g}x")
        window.controller.set_speed(s)
    slider.connect("value-changed", on_slider)
    win = window_dialog(window, "Playback speed", box, 440, 460)
    win.present()


def _set_speed(window, s, label, slider):
    window.controller.set_speed(s)
    label.set_text(f"{s:g}x")
    slider.set_value(int(s * 100))


# --------------------------------------------------------------- sleep timer
def sleep_timer(window):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    status = W.text_label("", ("nbp-accent",), xalign=0.5)
    box.append(status)
    remaining = window.controller.sleep_remaining()
    status.set_text(("Active — " + util.format_human(remaining)) if remaining else "No sleep timer set")
    chips = Gtk.FlowBox()
    chips.set_max_children_per_line(5)
    chips.set_selection_mode(Gtk.SelectionMode.NONE)
    for minutes in PRESETS_MINUTES:
        b = Gtk.Button(label=f"{minutes} min")
        b.connect("clicked", lambda *a, m=minutes: _sleep_set(window, status, m))
        chips.append(b)
    box.append(W.text_label("Duration", ("nbp-section-title",)))
    box.append(chips)
    cond = W.hbox(4)
    for label, mode in (("End of chapter", "chapter"), ("End of file", "file"),
                        ("End of audiobook", "book")):
        b = Gtk.Button(label=label)
        b.connect("clicked", lambda *a, m=mode: (window.controller.start_sleep_condition(m),
                                                 status.set_text(f"Stops at {label.lower()}")))
        cond.append(b)
    box.append(W.text_label("Stop at", ("nbp-section-title",)))
    box.append(cond)
    custom = W.hbox(4)
    mins = number_spin(30, 1, 720, 5, 0, "", 90)
    custom.append(W.text_label("Custom minutes:", ("nbp-muted",)))
    custom.append(mins)
    setb = Gtk.Button(label="Set")
    setb.connect("clicked", lambda *a: _sleep_set(window, status, int(mins.get_value())))
    custom.append(setb)
    box.append(custom)
    more = W.hbox(4)
    ext = Gtk.Button(label="+10 min")
    ext.connect("clicked", lambda *a: (window.controller.extend_sleep(600),
                                        status.set_text("Extended by 10 minutes")))
    wrap = Gtk.Button(label="Restart")
    wrap.connect("clicked", lambda *a: _sleep_set(window, status, int(mins.get_value())))
    cancel = Gtk.Button(label="Cancel timer")
    cancel.connect("clicked", lambda *a: (window.controller.cancel_sleep(), status.set_text("No sleep timer set")))
    for b in (ext, wrap, cancel):
        more.append(b)
    box.append(more)
    shake = Gtk.CheckButton(label="Enable shake-to-extend (if a motion sensor is available)")
    shake.set_active(window.settings.get("sleep", "shake_enabled"))
    shake.connect("toggled", lambda b: window.settings.set("sleep", "shake_enabled", b.get_active()))
    box.append(shake)
    shake_sens = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 10, 1)
    shake_sens.set_value(window.settings.get("sleep", "shake_sensitivity"))
    shake_sens.connect("value-changed", lambda s: window.settings.set(
        "sleep", "shake_sensitivity", int(s.get_value())))
    box.append(W.text_label("Shake sensitivity", ("nbp-section-title",)))
    box.append(shake_sens)
    win = window_dialog(window, "Sleep timer", box, 460, 560)
    win.present()


def _sleep_set(window, status, minutes):
    window.controller.start_sleep_duration(minutes)
    status.set_text("Active — " + util.format_human(window.controller.sleep_remaining()))
