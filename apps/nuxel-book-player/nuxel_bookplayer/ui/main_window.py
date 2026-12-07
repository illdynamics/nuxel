"""Adaptive main window: phone (stacked) and desktop (three-pane) layouts."""
import os
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gdk, Gio, GLib  # noqa: E402

from . import widgets as W  # noqa: E402
from .library_pane import LibraryPane  # noqa: E402
from .player_pane import PlayerPane  # noqa: E402
from .dialogs import Dialogs  # noqa: E402
from .. import util  # noqa: E402
from .. import engine as eng_mod  # noqa: E402

PHONE_WIDTH = 760


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.app = app
        self.settings = app.settings
        self.repo = app.repo
        self.controller = app.controller
        self.library = app.library
        self.set_default_size(self.settings.get("window", "width"),
                              self.settings.get("window", "height"))
        self.set_title("Nuxel Book Player")
        self.set_icon_name("org.nuxel.BookPlayer")
        self.add_css_class("nuxel-bookplayer")
        self.refresh_theme_classes()
        self._build_ui()
        self.dialogs = Dialogs(self)
        self._install_shortcuts()
        self._scan_running = False
        self._scan_again = False
        self._pending_open_folder = None
        self._scan_report = None
        self._library_loaded = False
        self.reload_library()
        self._install_drop_target()
        self._build_actions()
        self._notify_size = self.connect("notify::default-width", self._on_size)
        GLib.idle_add(self._initial_layout)

    # ------------------------------------------------------------ structure
    def _build_ui(self):
        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)
        self.root_stack = Gtk.Stack()
        self.root_stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.root_stack.set_transition_duration(160)
        self.toast_overlay.set_child(self.root_stack)
        self.adaptive = Adw.Bin()
        self.root_stack.add_named(self.adaptive, "main")

        # ---- panes first (headers reference them)
        self.library_pane = LibraryPane(self)
        self.player_pane = PlayerPane(self)

        # phone stack: library <-> player
        self.phone_stack = Gtk.Stack()
        self.phone_stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        self.phone_stack.set_transition_duration(200)
        self.phone_stack.add_named(self.library_pane, "library")
        self.phone_stack.add_named(self.player_pane, "player")
        self.phone_stack_stack = Gtk.Stack()
        self.phone_stack_stack.set_vexpand(True)
        self.phone_stack_stack.add_named(self.phone_stack, "phone")

        # phone header
        self.phone_header = Adw.HeaderBar()
        self.phone_header.add_css_class("nbp-header")
        self._build_phone_header(self.phone_header)

        # phone shell (header + stack + bottom bar)
        self._phone_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self._phone_box.append(self.phone_header)
        self._phone_box.append(self.phone_stack_stack)

        # desktop shell
        self.wide_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.wide_header = Adw.HeaderBar()
        self.wide_header.add_css_class("nbp-header")
        self._build_wide_header(self.wide_header)
        self.wide_box.append(self.wide_header)
        self.paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.paned.set_wide_handle(True)
        self.paned.set_vexpand(True)
        self.sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.sidebar.set_size_request(196, -1)
        self._build_sidebar()
        self.mid_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        # Desktop middle pane re-uses the library pane; the player is the end pane.
        self.paned.set_start_child(self.sidebar)
        self.library_host = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.paned.set_end_child(self.library_host)
        self.paned.set_position(210)
        self.wide_box.append(self.paned)

        self.bottom_bar = self.player_pane.bottom_bar()
        self._phone_box.append(self.bottom_bar)

        self._wide_mode = None
        self.adaptive.set_child(self._layout_host())
        self.show_library(animate=False)

    def _layout_host(self):
        # A simple stack so we can swap phone/wide boxes on resize.  Both
        # shells are built once above; reuse them.  Re-appending widgets that
        # already have a parent raises "gtk_widget_get_parent (child) == NULL"
        # criticals and loses the children of the previous box.
        self.layout_stack = Gtk.Stack()
        self.layout_stack.set_transition_type(Gtk.StackTransitionType.NONE)
        phone_box, self._phone_box = self._phone_box, None
        if phone_box.get_parent() is not None:
            phone_box.get_parent().remove(phone_box)
        self.layout_stack.add_named(phone_box, "phone")
        self._phone_box = phone_box
        if self.wide_box.get_parent() is not None:
            self.wide_box.get_parent().remove(self.wide_box)
        self.layout_stack.add_named(self.wide_box, "wide")
        self.layout_stack.set_visible_child_name("phone")
        return self.layout_stack

    # ---------------------------------------------------------------- headers
    def _build_phone_header(self, hb):
        back = W.icon_button("go-previous-symbolic", "Back to library", self.show_library)
        self.back_button = back
        hb.pack_start(back)
        self.phone_title = Adw.WindowTitle(title="Nuxel Book Player", subtitle="Library")
        hb.set_title_widget(self.phone_title)
        self._menu_model = self._build_menu_model()
        menu = Gtk.MenuButton()
        menu.set_icon_name("open-menu-symbolic")
        menu.set_menu_model(self._menu_model)
        menu.set_tooltip_text("Main menu")
        hb.pack_end(menu)
        self.phone_lib_search = W.icon_button("system-search-symbolic", "Search library",
                                              lambda *a: self.activate_search())
        hb.pack_end(self.phone_lib_search)
        self.settings_button = W.icon_button("emblem-system-symbolic", "Preferences",
                                             lambda *a: self.open_preferences())
        hb.pack_end(self.settings_button)

    def _build_wide_header(self, hb):
        box = W.hbox(10)
        title = W.text_label("Nuxel Book Player", ("nbp-title",))
        box.append(title)
        self.library_pane.build_top_toolbar(box, wide=True)
        hb.set_title_widget(box)
        self.global_search = Gtk.SearchEntry()
        self.global_search.set_placeholder_text("Search audiobooks, authors, narrators…")
        self.global_search.set_max_width_chars(32)
        self.global_search.connect("search-changed",
                                   lambda e: self.library_pane.set_search(e.get_text()))
        hb.pack_start(self.global_search)
        prefs = W.icon_button("emblem-system-symbolic", "Preferences",
                              lambda *a: self.open_preferences())
        hb.pack_end(prefs)
        menu = Gtk.MenuButton()
        menu.set_icon_name("open-menu-symbolic")
        menu.set_menu_model(self._build_menu_model())
        hb.pack_end(menu)

    def _build_menu_model(self):
        model = Gio.Menu()
        m1 = Gio.Menu()
        m1.append("Preferences", "app.preferences")
        m1.append("Keyboard Shortcuts", "win.shortcuts")
        model.append_submenu("Application", m1)
        m2 = Gio.Menu()
        m2.append("Bookmarks", "win.bookmarks")
        m2.append("Characters", "win.characters")
        m2.append("Notes", "win.notes")
        m2.append("Chapters", "win.chapters")
        m2.append("History", "win.history")
        m2.append("Statistics", "win.statistics")
        model.append_submenu("This Audiobook", m2)
        m3 = Gio.Menu()
        m3.append("Queue", "win.queue")
        m3.append("Library Roots…", "win.roots")
        m3.append("Migration Assistant…", "win.migration")
        m3.append("Backup & Restore…", "win.backup")
        m3.append("Convert to Opus…", "win.convert")
        m3.append("Casting…", "win.casting")
        m3.append("Import Subtitles…", "win.subtitles")
        model.append_submenu("Tools", m3)
        m4 = Gio.Menu()
        m4.append("Diagnostics", "win.diagnostics")
        m4.append("About Nuxel Book Player", "win.about")
        model.append_submenu("Help", m4)
        return model

    def _build_sidebar(self):
        box = self.sidebar
        box.set_margin_top(10)
        box.set_margin_bottom(10)
        box.set_margin_start(8)
        box.set_margin_end(8)
        box.set_spacing(2)
        self.sidebar_list = Gtk.ListBox()
        self.sidebar_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.sidebar_list.add_css_class("navigation-sidebar")
        self._sidebar_rows = {}
        filters = [("all", "All Books", "view-grid-symbolic"),
                   ("new", "New", "list-add-symbolic"),
                   ("started", "Started", "media-playback-start-symbolic"),
                   ("finished", "Finished", "object-select-symbolic"),
                   ("favorites", "Favorites", "starred-symbolic"),
                   ("queue", "Queue", "view-list-symbolic"),
                   ("missing", "Missing files", "dialog-warning-symbolic")]
        self.sidebar_extra = Gtk.ListBox()
        self.sidebar_extra.set_selection_mode(Gtk.SelectionMode.NONE)
        self.sidebar_extra.add_css_class("navigation-sidebar")
        self.sidebar_extra.append(self._sidebar_row("recent", "Recently played", "document-open-recent-symbolic"))
        self.sidebar_extra.append(self._sidebar_row("add_root", "Add audiobook folder", "folder-new-symbolic"))
        self.sidebar_extra.append(self._sidebar_row("refresh", "Refresh library", "view-refresh-symbolic"))
        box.append(W.text_label("LIBRARY", ("nbp-section-title",)))
        box.append(W.scrolled(self.sidebar_list, vexpand=False))
        box.append(W.text_label("BROWSE", ("nbp-section-title",)))
        box.append(self.sidebar_extra)
        for key, label, icon in filters:
            self.sidebar_list.append(self._sidebar_row(key, label, icon))
        self.sidebar_list.connect("row-selected", self._on_sidebar)
        self.sidebar_extra.connect("row-selected", self._on_sidebar)

    def _sidebar_row(self, key, label, icon):
        row = Adw.ActionRow(title=label)
        row.set_activatable(True)
        img = Gtk.Image.new_from_icon_name(icon)
        row.add_prefix(img)
        row._nbp_key = key
        self._sidebar_rows[key] = row
        return row

    def _on_sidebar(self, lb, row):
        if row is None:
            return
        key = getattr(row, "_nbp_key", None)
        if lb is not self.sidebar_list and key != "recent":
            if key == "add_root":
                self.choose_folder()
            elif key == "refresh":
                self.start_scan()
            lb.unselect_all() if hasattr(lb, "unselect_all") else None
            return
        for other in (self.sidebar_list, self.sidebar_extra):
            if other is not lb:
                other.unselect_all()
        if key == "recent":
            self.library_pane.set_sort("recent")
        elif key:
            self.library_pane.set_filter(key)
        self.show_library()

    # -------------------------------------------------------------- adaptive
    def _initial_layout(self):
        width = self.get_width() or self.get_default_size()[0] or 1180
        if width <= 0:
            width = self.settings.get("window", "width") or 1180
        self.select_layout(width >= PHONE_WIDTH)
        return False

    def _on_size(self, widget, param=None):
        width = self.get_width()
        if not width:
            width = self.get_default_size()[0] or 1180
        self.select_layout(width >= PHONE_WIDTH)

    def select_layout(self, wide):
        if wide == self._wide_mode:
            return
        if wide:
            self._move_child(self.library_pane, self.library_host, before=False)
            self._move_child(self.player_pane, self.library_host, after=True)
            self._show_wide_player()
            self._reparent_bottom(self.wide_box)
            self.layout_stack.set_visible_child_name("wide")
            self.player_pane.enter_layout("desktop")
            self._wide_mode = True
        else:
            self._wide_mode = False
            self._move_child(self.library_pane, self.phone_stack, name="library")
            self._move_child(self.player_pane, self.phone_stack, name="player")
            self._reparent_bottom(self._phone_box)
            self.layout_stack.set_visible_child_name("phone")
            self.player_pane.enter_layout("phone")
            self.show_library(animate=False)

    def _show_wide_player(self):
        self.library_host.set_orientation(Gtk.Orientation.HORIZONTAL)
        self.library_host.set_spacing(0)
        for w, expand in ((self.library_pane, True), (self.player_pane, False)):
            w.set_hexpand(expand)
        self.player_pane.set_size_request(390, -1)

    def _move_child(self, widget, new_parent, name=None, before=False, after=False):
        old = widget.get_parent()
        if old is new_parent:
            return
        if old is not None:
            if isinstance(old, Gtk.Stack):
                old.remove(widget)
            else:
                old.remove(widget)
        if isinstance(new_parent, Gtk.Stack) and name:
            new_parent.add_named(widget, name)
        else:
            new_parent.append(widget)

    def _reparent_bottom(self, target):
        parent = self.bottom_bar.get_parent()
        if parent is target:
            return
        if parent is not None:
            parent.remove(self.bottom_bar)
        target.append(self.bottom_bar)


    # ---------------------------------------------------------------- views
    def show_library(self, *a, animate=True):
        if self._wide_mode:
            return
        self.phone_stack.set_visible_child_name("library")
        self.phone_title.set_subtitle("Library")
        self.back_button.set_visible(False)
        self.settings_button.set_visible(True)
        self.phone_lib_search.set_visible(True)

    def show_player(self, *a, animate=True):
        if self._wide_mode:
            self.player_pane.refresh_all()
            return
        self.phone_stack.set_visible_child_name("player")
        self.phone_title.set_subtitle("Now Playing")
        self.back_button.set_visible(True)
        self.settings_button.set_visible(False)
        self.phone_lib_search.set_visible(False)
        self.player_pane.refresh_all()

    def activate_search(self):
        if self._wide_mode:
            self.global_search.grab_focus()
        else:
            self.library_pane.focus_search()

    def toggle_search(self):
        self.activate_search()

    # ------------------------------------------------------------ library ops
    def reload_library(self):
        books = self.repo.books()
        self.library_pane.set_books(books)
        self._library_loaded = True
        self.player_pane.refresh_all()
        self._update_header_state()

    def _update_header_state(self):
        roots = self.repo.roots()
        self.library_pane.set_has_roots(bool(roots))

    def book_activated(self, book, autoplay=True):
        if not self.controller or not book:
            return
        current = self.controller.book
        if current and current.id == book.id:
            self.show_player()
            if autoplay:
                self.controller.play()
            return
        ok = self.controller.open_book(book.id, autoplay=autoplay)
        if ok:
            self.show_player()
            if not autoplay:
                self.controller.engine.pause()
        else:
            self.toast("Could not open that audiobook")

    def choose_folder(self):
        chooser = Gtk.FileChooserNative.new("Add audiobook root folder", self,
                                            Gtk.FileChooserAction.SELECT_FOLDER,
                                            "Add folder", "Cancel")
        def response(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                path = c.get_file().get_path()
                if path:
                    self.add_root(path)
            c.destroy()
        chooser.connect("response", response)
        chooser.show()

    def add_root(self, path):
        self.app.library.repo.add_root(path)
        self.toast(f"Added root: {Path(path).name}")
        self.start_scan()

    def open_file_dialog(self):
        filters = Gtk.FileFilter()
        filters.set_name("Audio files")
        for ext in ("mp3", "m4b", "m4a", "opus", "ogg", "flac", "wav", "aac", "aiff", "wma"):
            filters.add_suffix(ext)
        chooser = Gtk.FileChooserNative.new("Open audiobook file or folder", self,
                                            Gtk.FileChooserAction.OPEN,
                                            "Open", "Cancel")
        chooser.add_filter(filters)
        def response(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                f = c.get_file().get_path()
                if f:
                    self.open_path(f)
            c.destroy()
        chooser.connect("response", response)
        chooser.show()

    def open_path(self, path):
        path = os.path.realpath(os.path.expanduser(path))
        self._pending_open_folder = None
        book = self.repo.book_by_folder(path)
        if book:
            self.book_activated(book)
            return
        if os.path.isfile(path):
            folder = os.path.dirname(path)
            book = self.repo.book_by_folder(folder)
            if book:
                self.book_activated(book)
                return
            self._pending_open_folder = folder
            self.add_root(folder)
            return
        if os.path.isdir(path):
            # is it a single book folder or a root?
            from ..scanner import discover, ScanOptions
            try:
                res = discover(path, ScanOptions())
            except ValueError:
                self.toast("Folder is not readable")
                return
            if len(res.books) == 1:
                self._pending_open_folder = os.path.realpath(res.books[0].folder)
                self.add_root(path)
            else:
                self.add_root(path)
            return
        self.toast("Path not found")

    def start_scan(self, quiet=False):
        if self._scan_running:
            if not quiet:
                self._scan_again = True
            return
        roots = self.repo.roots()
        if not roots:
            if not quiet:
                self.dialogs.first_run_wizard()
            return
        self._scan_running = True
        self.library_pane.set_scanning(True, "Scanning library…")

        def progress(count, name):
            def update():
                self.library_pane.set_scanning(True, f"Scanning… {count} audiobook(s)")
                return False
            GLib.idle_add(update)

        def work():
            try:
                report = self.library.scan(progress=progress)
            except Exception as exc:
                report = {"status": "error", "errors": [str(exc)]}
            def done():
                self._scan_running = False
                self.library_pane.set_scanning(False)
                self.reload_library()
                self.player_pane.refresh_all()
                if self._scan_again:
                    self._scan_again = False
                    self.start_scan(quiet=quiet)
                    return False
                if report.get("status") == "busy":
                    self.toast("Library scan busy; retry the scan")
                    return False
                if report.get("status") == "error":
                    self._pending_open_folder = None
                    self.toast("Library scan failed: " + str(report["errors"][0]))
                    return False
                pending = self._pending_open_folder
                self._pending_open_folder = None
                if pending and report.get("status") == "ok":
                    book = self.repo.book_by_folder(pending)
                    if book and self.repo.files(book.id):
                        self.book_activated(book)
                    else:
                        self.toast("Requested audiobook not found after scan")
                added, updated = report.get("added", 0), report.get("updated", 0)
                msg = f"Library: {added} new, {updated} updated"
                if report.get("errors"):
                    msg += f", {len(report['errors'])} inaccessible"
                if not quiet or added or updated or report.get("errors"):
                    self.toast(msg)
                self._scan_report = report
                return False
            GLib.idle_add(done)

        import threading
        t = threading.Thread(target=work, name="nbp-scan", daemon=True)
        t.start()

    # ----------------------------------------------------- engine callbacks
    def on_engine_state(self, state, detail):
        self.player_pane.on_state(state, detail)
        if self.app.mpris:
            self.app.mpris.publish()
        self.app._update_inhibit(state in ("playing", "buffering"))
        if state == eng_mod.PLAYING and self.controller and self.controller.book:
            self.app.db.set_app_stat("last_book_id", self.controller.book.id)

    def on_progress(self, book_ns, total_ns, file_index, in_file_ns):
        self.player_pane.on_progress(book_ns, total_ns, file_index, in_file_ns)
        if self.app.mpris and int(util.now_ns() // 1_000_000_000) % 2 == 0:
            pass

    def on_controller_event(self, kind, detail):
        if kind == "book_finished":
            self.toast("Audiobook finished")
            self.reload_library()
        elif kind == "smart_rewind":
            self.toast(f"Smart rewind −{int(detail // 1_000_000_000)}s")
        elif kind == "sleep_expired":
            self.toast("Sleep timer: playback paused")
        elif kind == "sleep_started":
            self.toast(f"Sleep timer set for {int(detail // 60)} min")
        elif kind == "sleep_cancelled":
            self.toast("Sleep timer cancelled")
        elif kind == "interrupted":
            self.player_pane.show_interrupted(detail)
        elif kind == "open_path":
            self.open_path(detail)

    def on_book_changed(self, book, files, chapters):
        self.player_pane.set_book(book, files, chapters)
        self.library_pane.set_active_book(book.id)
        self.app.db.set_app_stat("last_book_id", book.id)
        if self.app.mpris:
            self.app.mpris.publish()

    def on_error(self, message, actionable):
        self.dialogs.error(message, actionable)

    # ------------------------------------------------------------- utilities
    def toast(self, message):
        t = Adw.Toast.new(message)
        t.set_timeout(3)
        self.toast_overlay.add_toast(t)

    def toast_background(self):
        self.toast("Still playing in the background")

    def refresh_theme_classes(self):
        general = self.settings.get("general")
        for cls in ("amoled", "large-text"):
            self.remove_css_class(cls)
        if general.get("amoled"):
            self.add_css_class("amoled")
        if general.get("large_text"):
            self.add_css_class("large-text")

    def open_preferences(self):
        self.dialogs.preferences()

    def toggle_mini_player(self):
        self.player_pane.toggle_mini()

    def show_sleep_dialog(self):
        self.dialogs.sleep_timer()

    def toggle_control_lock(self):
        self.player_pane.toggle_lock()

    def quick_bookmark(self):
        if not self.controller or not self.controller.book:
            self.toast("Open an audiobook first")
            return
        self.player_pane.add_bookmark_quick()

    def _install_shortcuts(self):
        ctrl = Gtk.ShortcutController()
        def add(accel, callback):
            ctrl.add_shortcut(Gtk.Shortcut.new(
                Gtk.ShortcutTrigger.parse_string(accel),
                Gtk.CallbackAction.new(lambda *a: (callback(), True)[1])))
        add("Escape", self._escape)
        self.add_controller(ctrl)

    def _escape(self):
        if self._wide_mode:
            return
        if self.phone_stack.get_visible_child_name() == "player":
            self.show_library()

    def _install_drop_target(self):
        drop = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        drop.connect("drop", self._on_drop)
        drop.connect("enter", lambda *a: self.library_pane.show_drop_hint(True))
        drop.connect("leave", lambda *a: self.library_pane.show_drop_hint(False))
        self.add_controller(drop)

    def _on_drop(self, target, value, x, y):
        self.library_pane.show_drop_hint(False)
        files = value.get_files()
        folders = []
        for f in files:
            p = f.get_path()
            if not p:
                continue
            if os.path.isdir(p):
                folders.append(p)
            elif os.path.isfile(p):
                folders.append(os.path.dirname(p))
        if not folders:
            return False
        imported = 0
        seen = set()
        for folder in folders:
            if folder in seen:
                continue
            seen.add(folder)
            try:
                self.app.library.import_folder_now(folder)
                imported += 1
            except Exception as exc:
                self.toast(f"Import failed: {exc}")
        self.toast(f"Imported {imported} folder(s)")
        self.reload_library()
        return True

    def _build_actions(self):
        actions = {
            "shortcuts": lambda *a: self.dialogs.shortcuts(),
            "bookmarks": lambda *a: self.dialogs.bookmarks(),
            "characters": lambda *a: self.dialogs.characters(),
            "notes": lambda *a: self.dialogs.notes(),
            "chapters": lambda *a: self.dialogs.chapters(),
            "history": lambda *a: self.dialogs.history(),
            "statistics": lambda *a: self.dialogs.statistics(),
            "queue": lambda *a: self.dialogs.queue(),
            "roots": lambda *a: self.dialogs.roots(),
            "migration": lambda *a: self.dialogs.migration(),
            "backup": lambda *a: self.dialogs.backup(),
            "convert": lambda *a: self.dialogs.convert(),
            "casting": lambda *a: self.dialogs.casting(),
            "subtitles": lambda *a: self.dialogs.subtitles(),
            "diagnostics": lambda *a: self.dialogs.diagnostics(),
            "about": lambda *a: self.dialogs.about(),
        }
        for name, fn in actions.items():
            act = Gio.SimpleAction.new(name, None)
            act.connect("activate", fn)
            self.add_action(act)

    def step_down(self):
        self.player_pane.toggle_mini()
