"""Library pane: tabs, search, sort, view modes, context menu, root management."""
import os
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Gio, GLib, Pango  # noqa: E402

from . import widgets as W  # noqa: E402
from ..library import search_books, sort_books  # noqa: E402

FILTERS = [
    ("all", "ALL"), ("new", "NEW"), ("started", "STARTED"), ("finished", "FINISHED"),
]

SORT_OPTIONS = [
    ("title", "Title"), ("author", "Author"), ("narrator", "Narrator"),
    ("duration", "Duration"), ("progress", "Progress"), ("recent", "Recently played"),
    ("added", "Recently added"), ("year", "Publication year"), ("series", "Series"),
]


class LibraryPane(Gtk.Box):
    def __init__(self, window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.window = window
        self.app = window.app
        self.repo = window.repo
        self.settings = window.settings
        self._books = []
        self._filter = "all"
        self._search = ""
        self._sort_key = self.settings.get("library", "default_sort")
        self._descending = self.settings.get("library", "sort_descending")
        self._view_mode = self.settings.get("general", "default_library_view")
        self._active_id = None
        self._rows = {}
        self._empty_state = None
        self._build()
        self.refresh_view()

    # ---------------------------------------------------------------- build
    def _build(self):
        self.top_toolbar = W.hbox(8)
        self.top_toolbar.set_margin_start(10)
        self.top_toolbar.set_margin_end(10)
        self.top_toolbar.set_margin_top(6)
        self.top_toolbar.set_margin_bottom(2)
        self.search_entry_phone = Gtk.SearchEntry()
        self.search_entry_phone.set_placeholder_text("Search library")
        self.search_entry_phone.set_hexpand(True)
        self.search_entry_phone.connect("search-changed",
                                        lambda e: self.set_search(e.get_text()))
        self.top_toolbar.append(self.search_entry_phone)
        self.sort_button = W.icon_button("view-sort-ascending-symbolic", "Sort",
                                         self._sort_menu)
        self.view_button = W.icon_button("view-grid-symbolic", "Toggle list / grid view",
                                         self.toggle_view)
        self.refresh_button = W.icon_button("view-refresh-symbolic", "Refresh library",
                                            lambda *a: self.window.start_scan())
        self.add_button = W.icon_button("folder-new-symbolic", "Add audiobook folder",
                                        lambda *a: self.window.choose_folder())
        self.menu_button = Gtk.MenuButton()
        self.menu_button.set_icon_name("open-menu-symbolic")
        _lib_pop = Gtk.PopoverMenu.new_from_model(self._library_menu())
        self.menu_button.set_popover(_lib_pop)
        # Sort/view/refresh/add also live in the header, the sidebar and the
        # menu.  On a phone they would push the search box below the usable
        # width, so only the search box is shown inline there (see set_view).
        for b in (self.sort_button, self.view_button, self.refresh_button, self.add_button):
            b.add_css_class("nbp-tool-extra")
        self.top_toolbar.append(self.sort_button)
        self.top_toolbar.append(self.view_button)
        self.top_toolbar.append(self.refresh_button)
        self.top_toolbar.append(self.add_button)
        self.append(self.top_toolbar)

        # tabs
        # Filter tabs.  Label buttons (Gtk.Button/Gtk.ToggleButton, even with
        # overflow hidden) report a ~109 dp minimum for "STARTED": four of them
        # made the tabs row 411 dp and the whole window 617 dp wide.  A
        # non-measured Gtk.Fixed overlay draws the four buttons inside a 46 dp
        # strip at the *actual* bar width instead.
        self.tabs_holder = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.tabs_holder.add_css_class("nbp-tabs")
        self.tabs_holder.set_size_request(0, 46)
        self.tabs_holder.set_overflow(Gtk.Overflow.HIDDEN)
        self.tabs_holder.set_margin_start(10)
        self.tabs_holder.set_margin_end(10)
        self.tabs_holder.set_margin_bottom(4)
        self.tabs = self.tabs_holder  # API-compatible alias
        self.tabs_row = Gtk.Overlay()
        self.tabs_row.set_child(Gtk.Box())  # baseline: zero minimum
        self.tabs_fixed = Gtk.Fixed()
        self.tabs_row.add_overlay(self.tabs_fixed)
        self.tabs_holder.append(self.tabs_row)
        self._tab_buttons = {}
        self._tab_buttons_order = []
        for key, label in FILTERS:
            b = Gtk.Button(label=label)
            b.add_css_class("nbp-tab")
            b.set_size_request(70, 34)
            b.set_tooltip_text(label.title())
            b.connect("clicked", lambda btn, k=key: self.set_filter(k))
            self.tabs_fixed.put(b, 0, 5)
            self._tab_buttons[key] = b
            self._tab_buttons_order.append(b)
        self._tabs_width = 0
        self.tabs_row.connect("notify::width", self._layout_tabs)
        self.tabs_row.connect("map", self._layout_tabs)
        self.tabs_fixed.set_can_focus(False)
        self._mark_tab("all")
        self.append(self.tabs_holder)

        self.scan_status = W.hbox(6)
        self.scan_status.set_margin_start(14)
        self.scan_status.set_margin_end(14)
        self.scan_status.set_visible(False)
        self.scan_spinner = Gtk.Spinner()
        self.scan_label = W.text_label("Scanning…", ("nbp-muted",), ellipsize=Pango.EllipsizeMode.END)
        self.scan_status.append(self.scan_spinner)
        self.scan_status.append(self.scan_label)
        self.append(self.scan_status)

        self.view_stack = Gtk.Stack()
        self.view_stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.view_stack.set_vexpand(True)
        self.append(self.view_stack)

        # list view
        self.list_box = Gtk.ListBox()
        self.list_box.set_selection_mode(Gtk.SelectionMode.NONE)
        self.list_box.add_css_class("boxed-list-separate")
        self.list_box.set_margin_start(6)
        self.list_box.set_margin_end(6)
        self.list_box.set_margin_top(2)
        self.list_scroll = W.scrolled(self.list_box)
        self.view_stack.add_named(self.list_scroll, "list")

        # grid view
        self.flow = Gtk.FlowBox()
        self.flow.set_valign(Gtk.Align.START)
        self.flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self.flow.set_margin_start(10)
        self.flow.set_margin_end(10)
        self.flow.set_margin_top(6)
        self.flow.set_column_spacing(10)
        self.flow.set_row_spacing(10)
        self.flow.set_min_children_per_line(2)
        self.flow.set_max_children_per_line(8)
        self.grid_scroll = W.scrolled(self.flow)
        self.view_stack.add_named(self.grid_scroll, "grid")

        # empty state
        self.empty_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.empty_box.set_valign(Gtk.Align.CENTER)
        self.empty_box.set_halign(Gtk.Align.CENTER)
        self.empty_box.set_margin_top(40)
        self.empty_label = W.text_label("No audiobooks yet", ("nbp-empty",), xalign=0.5)
        self.empty_hint = W.text_label(
            "Add a folder that contains one directory per audiobook.",
            ("nbp-muted",), wrap=True, xalign=0.5)
        self.empty_button = W.label_button("Add audiobook folder",
                                           callback=lambda *a: self.window.choose_folder(),
                                           css=("suggested-action", "pill"))
        self.empty_box.append(self.empty_label)
        self.empty_box.append(self.empty_hint)
        self.empty_box.append(self.empty_button)
        self.view_stack.add_named(self.empty_box, "empty")

        # drop hint overlay
        self.drop_hint = Gtk.Label(label="Drop folders to import")
        self.drop_hint.add_css_class("nbp-drop-hint")
        self.drop_hint.set_vexpand(True)
        self.drop_hint.set_valign(Gtk.Align.FILL)
        self.drop_hint.set_visible(False)

        self.search_entry = self.search_entry_phone
        self._apply_view_mode()

    def build_top_toolbar(self, box, wide=False):
        """Expose toolbar widgets to the wide header (sort/search/view)."""
        if wide:
            search = Gtk.SearchEntry()
            search.set_placeholder_text("Search library")
            search.set_hexpand(True)
            search.set_max_width_chars(24)
            search.connect("search-changed", lambda e: self.set_search(e.get_text()))
            box.append(search)
            self.search_entry_wide = search
            box.append(W.icon_button("view-sort-ascending-symbolic", "Sort", self._sort_menu))
            box.append(W.icon_button("view-grid-symbolic", "Toggle view", self.toggle_view))
            box.append(W.icon_button("view-refresh-symbolic", "Refresh",
                                     lambda *a: self.window.start_scan()))
            box.append(W.icon_button("folder-new-symbolic", "Add folder",
                                     lambda *a: self.window.choose_folder()))

    def _library_menu(self):
        model = Gio.Menu()
        view = Gio.Menu()
        view.append("List", "lib.view_list")
        view.append("Grid", "lib.view_grid")
        model.append_submenu("View", view)
        sort = Gio.Menu()
        for key, label in SORT_OPTIONS:
            sort.append(label, "lib.sort_" + key)
        model.append_submenu("Sort by", sort)
        model.append("Add audiobook folder…", "lib.add_root")
        model.append("Manage library roots…", "win.roots")
        model.append("Queue", "win.queue")
        model.append("Migration assistant…", "win.migration")
        actions = {
            "view_list": lambda *a: self.set_view("list"),
            "view_grid": lambda *a: self.set_view("grid"),
            "add_root": lambda *a: self.window.choose_folder(),
        }
        for key, _ in SORT_OPTIONS:
            actions["sort_" + key] = (lambda k=key: self.set_sort(k))
        for name, fn in actions.items():
            act = Gio.SimpleAction.new(name, None)
            act.connect("activate", fn)
            self.app.add_action(act) if not self.app.lookup_action(name) else None
        return model

    # ----------------------------------------------------------------- data
    def set_books(self, books):
        self._books = list(books)
        self.refresh_view()

    def set_active_book(self, book_id):
        self._active_id = book_id
        for bid, row in self._rows.items():
            if bid == book_id:
                row.add_css_class("active")
            else:
                row.remove_css_class("active")
        self._update_tab_counts()

    def set_has_roots(self, has_roots):
        self.add_button.set_visible(True)
        self.refresh_view()

    def _filtered(self):
        books = self._books
        f = self._filter
        if f == "new":
            books = [b for b in books if (b.percent or 0) <= 0 and b.status != "finished"]
        elif f == "started":
            books = [b for b in books if 0 < (b.percent or 0) < 99.5 and b.status != "finished"]
        elif f == "finished":
            books = [b for b in books if b.status == "finished" or (b.percent or 0) >= 99.5]
        elif f == "favorites":
            books = [b for b in books if b.favorite]
        elif f == "missing":
            books = [b for b in books if b.missing]
        elif f == "queue":
            queued = {q["book_id"] for q in self.repo.queue()}
            books = [b for b in books if b.id in queued]
        if self._search:
            books = search_books(books, self._search)
        return sort_books(books, self._sort_key, self._descending)

    def refresh_view(self):
        if not hasattr(self, "list_box"):
            return
        books = self._filtered()
        self._render(books)
        self._update_tab_counts()
        if not self._books:
            self.view_stack.set_visible_child_name("empty")
            self.empty_label.set_text("No audiobooks yet")
            self.empty_hint.set_text("Add a folder that contains one directory per audiobook.")
        elif not books:
            self.view_stack.set_visible_child_name("empty")
            self.empty_label.set_text("Nothing matches")
            self.empty_hint.set_text("Try a different tab or clear the search.")
        else:
            self.view_stack.set_visible_child_name(self._view_mode)

    def _render(self, books):
        while self.list_box.get_first_child():
            self.list_box.remove(self.list_box.get_first_child())
        while self.flow.get_first_child():
            self.flow.remove(self.flow.get_first_child())
        self._rows = {}
        size = self.settings.get("library", "artwork_size")
        grid_size = self.settings.get("library", "grid_cover_size")
        thumbs = self.app.artwork
        for book in books:
            cover_path = self._cover_path(book)
            thumb = thumbs.thumbnail(cover_path, size * 2) if cover_path else None
            row = W.BookRow(book, cover_size=size, on_activate=self._on_activate,
                            on_menu=self._on_menu)
            if thumb:
                row.cover.set_cover(thumb)
            if book.id == self._active_id:
                row.add_css_class("active")
            self._rows[book.id] = row
            self.list_box.append(row)
            tile = W.BookTile(book, size=grid_size, on_activate=self._on_activate,
                              on_menu=self._on_menu)
            if thumb:
                tile.cover.set_cover(thumb)
            self.flow.append(tile)

    def _cover_path(self, book):
        for c in (book.cover_file, book.cover_embedded_cache, book.cover_online_cache):
            if c and os.path.isfile(c):
                return c
        return None

    def _update_tab_counts(self):
        total = len(self._books)
        new = sum(1 for b in self._books if (b.percent or 0) <= 0 and b.status != "finished")
        started = sum(1 for b in self._books if 0 < (b.percent or 0) < 99.5 and b.status != "finished")
        finished = sum(1 for b in self._books if b.status == "finished" or (b.percent or 0) >= 99.5)
        counts = {"all": total, "new": new, "started": started, "finished": finished}
        for key, btn in self._tab_buttons.items():
            base = dict(FILTERS).get(key, key)
            btn.set_label(f"{base}  {counts.get(key, 0)}")

    # --------------------------------------------------------------- controls
    def _layout_tabs(self, *_):
        """Lay the four filter buttons out edge-to-edge in the real bar."""
        width = self.tabs_row.get_width()
        if width <= 0 or width == self._tabs_width:
            return
        self._tabs_width = width
        n = len(self._tab_buttons_order)
        seg = max(1, width // n)
        for i, b in enumerate(self._tab_buttons_order):
            b.set_size_request(seg, 34)
            self.tabs_fixed.move(b, i * seg + 1, 5)
        self.tabs_fixed.set_size_request(width, 46)

    def _mark_tab(self, key):
        for k, btn in self._tab_buttons.items():
            (btn.add_css_class if k == key else btn.remove_css_class)("active")

    def set_filter(self, key):
        if key in self._tab_buttons:
            self._filter = key
            self._mark_tab(key)
            self.refresh_view()

    def set_search(self, text):
        self._search = (text or "").strip()
        if hasattr(self, "search_entry_wide") and self.search_entry_wide.get_text() != text:
            self.search_entry_wide.set_text(text or "")
        if self.search_entry_phone.get_text() != (text or ""):
            self.search_entry_phone.set_text(text or "")
        self.refresh_view()

    def focus_search(self):
        if hasattr(self, "search_entry_wide") and self.window._wide_mode:
            self.search_entry_wide.grab_focus()
        else:
            self.search_entry_phone.grab_focus()

    def set_sort(self, key):
        if self._sort_key == key:
            self._descending = not self._descending
        else:
            self._sort_key, self._descending = key, False
        self.settings.update("library", {"default_sort": self._sort_key,
                                          "sort_descending": self._descending})
        self.sort_button.set_icon_name("view-sort-descending-symbolic" if self._descending
                                       else "view-sort-ascending-symbolic")
        self.refresh_view()

    def _sort_menu(self, button):
        pop = Gtk.Popover()
        box = W.vbox(2)
        box.set_margin_top(6)
        box.set_margin_bottom(6)
        for key, label in SORT_OPTIONS:
            b = Gtk.Button(label=label)
            b.add_css_class("flat")
            b.set_halign(Gtk.Align.FILL)
            b.connect("clicked", lambda *a, k=key: (pop.popdown(), self.set_sort(k)))
            box.append(b)
        sep = Gtk.Separator()
        box.append(sep)
        order = Gtk.Button(label="Descending" if not self._descending else "Ascending")
        order.add_css_class("flat")
        order.connect("clicked", lambda *a: (pop.popdown(), self.set_sort(self._sort_key)))
        box.append(order)
        pop.set_child(box)
        # Persist the popover on the button (one per button, no parent churn)
        pop.set_has_arrow(True)
        button.popover = pop
        button.set_popover(pop)

    def _apply_view_mode(self):
        mode = self._view_mode if self._view_mode in ("list", "grid") else "list"
        self._view_mode = mode
        self.view_button.set_icon_name("view-list-symbolic" if mode == "grid"
                                       else "view-grid-symbolic")
        # Never hand GTK an unknown child name: "Child name 'phone' not found
        # in GtkStack" aborted the layout pass when a layout value leaked into
        # the view mode.
        if self.view_stack.get_child_by_name(mode) is not None:
            self.view_stack.set_visible_child_name(mode)

    def toggle_view(self, *a):
        self.set_view("grid" if (self._view_mode or "list") == "list" else "list")

    def set_view(self, mode):
        if mode not in ("list", "grid"):
            return
        self._view_mode = mode
        self.settings.set("general", "default_library_view", mode)
        self._apply_view_mode()

    def set_scanning(self, active, message=""):
        self.scan_status.set_visible(active)
        if active:
            self.scan_spinner.start()
            self.scan_label.set_text(message)
        else:
            self.scan_spinner.stop()

    def show_drop_hint(self, show):
        if show:
            self.empty_label.set_text("Drop to import")
            self.empty_hint.set_text("Folders and audiobook files can be dropped here.")
            self.view_stack.set_visible_child_name("empty")
        else:
            self.refresh_view()

    # ------------------------------------------------------------- activation
    def _on_activate(self, book):
        self.window.book_activated(book, autoplay=True)

    def _on_menu(self, book, gesture=None, widget=None):
        if widget is None and gesture is not None:
            widget = getattr(gesture, "nbp_widget", None)
            if widget is None:
                try:
                    widget = gesture.get_widget()
                except Exception:
                    widget = None
        menu = Gio.Menu()
        if self._active_id == book.id:
            menu.append("Open player", "lib.act_open")
        else:
            menu.append("Play", "lib.act_play")
            menu.append("Resume" if (book.percent or 0) > 0 else "Start", "lib.act_play")
        menu.append("View details", "lib.act_details")
        sec = Gio.Menu()
        sec.append("Mark as new", "lib.act_new")
        sec.append("Mark as started", "lib.act_started")
        sec.append("Mark as finished", "lib.act_finished")
        sec.append("Reset progress…", "lib.act_reset")
        menu.append_section(None, sec)
        sec2 = Gio.Menu()
        sec2.append("Remove from favorites" if book.favorite else "Add to favorites",
                    "lib.act_favorite")
        sec2.append("Add to queue", "lib.act_queue")
        sec2.append("Create bookmark", "lib.act_bookmark")
        menu.append_section(None, sec2)
        sec3 = Gio.Menu()
        sec3.append("Bookmarks", "lib.act_bookmarks")
        sec3.append("Characters", "lib.act_characters")
        sec3.append("Statistics", "lib.act_statistics")
        sec3.append("Change cover…", "lib.act_cover")
        sec3.append("Edit metadata…", "lib.act_metadata")
        menu.append_section(None, sec3)
        sec4 = Gio.Menu()
        sec4.append("Open containing folder", "lib.act_folder")
        sec4.append("Remove from library…", "lib.act_remove")
        menu.append_section(None, sec4)
        handlers = {
            "act_open": lambda: (self.window.show_player(), self.window.controller.play()),
            "act_play": lambda: self.window.book_activated(book, autoplay=True),
            "act_details": lambda: self.window.dialogs.book_details(book),
            "act_new": lambda: self._set_status(book, "new"),
            "act_started": lambda: self._set_status(book, "started"),
            "act_finished": lambda: self._set_status(book, "finished"),
            "act_reset": lambda: self._reset(book),
            "act_favorite": lambda: self._toggle_favorite(book),
            "act_queue": lambda: self._queue(book),
            "act_bookmark": lambda: self._bookmark(book),
            "act_bookmarks": lambda: self.window.dialogs.bookmarks(book),
            "act_characters": lambda: self.window.dialogs.characters(book),
            "act_statistics": lambda: self.window.dialogs.statistics(book),
            "act_cover": lambda: self.window.dialogs.change_cover(book),
            "act_metadata": lambda: self.window.dialogs.edit_metadata(book),
            "act_folder": lambda: self._open_folder(book),
            "act_remove": lambda: self._remove(book),
        }
        for name, fn in handlers.items():
            if self.app.lookup_action(name):
                self.app.remove_action(name)
            act = Gio.SimpleAction.new(name, None)
            act.connect("activate", lambda *a, f=fn: f())
            self.app.add_action(act)
        anchor = widget or getattr(self, "list_box", None)
        if anchor is None:
            return
        pop = Gtk.PopoverMenu.new_from_model(menu)
        # Anchor to the tapped row; never set_parent() it by hand (the parent
        # relationship follows from the anchor assignment).
        try:
            pop.set_parent(anchor)
        except Exception:
            pass
        pop.popup()

    def _set_status(self, book, status):
        self.repo.set_book_status(book.id, status)
        if status == "finished":
            self.repo.mark_finished(book.id, True)
        self._reload()

    def _reset(self, book):
        def do():
            self.repo.set_book_status(book.id, "new")
            self.repo.mark_finished(book.id, False)
            self._reload()
            self.window.toast("Progress reset")
        W.confirm(self.window, f"Reset progress for “{book.display_title}”?",
                  "The listening position, completion state and chapter progress "
                  "for this audiobook will be cleared. Bookmarks are kept.",
                  accept_label="Reset", destructive=True, on_accept=do)

    def _toggle_favorite(self, book):
        self.repo.set_favorite(book.id, not book.favorite)
        self._reload()

    def _queue(self, book):
        self.repo.add_to_queue(book.id)
        self.window.toast(f"Added “{book.display_title}” to the queue")
        self._reload()

    def _bookmark(self, book):
        if self.window.controller and self.window.controller.book and \
                self.window.controller.book.id == book.id:
            self.window.player_pane.add_bookmark_quick()
            return
        state = self.repo.progress(book.id) or {}
        self.repo.add_bookmark(book.id, "Bookmark", None,
                               int(state.get("file_index") or 0),
                               state.get("file_rel_path"),
                               int(state.get("position_ns") or 0),
                               int(state.get("book_position_ns") or 0))
        self.window.toast("Bookmark created at the last saved position")

    def _open_folder(self, book):
        if book.folder_path and os.path.isdir(book.folder_path):
            try:
                Gio.AppInfo.launch_default_for_uri(
                    Path(book.folder_path).as_uri(), None)
            except GLib.Error:
                self.window.toast(book.folder_path)
        else:
            self.window.toast("Folder is not available")

    def _remove(self, book):
        def do():
            self.repo.delete_book(book.id)
            self._reload()
            self.window.toast("Removed from library (files untouched)")
        W.confirm(self.window, f"Remove “{book.display_title}” from the library?",
                  "The audiobook's files on disk will NOT be deleted. Only the "
                  "library entry, progress, bookmarks and notes stored by Nuxel "
                  "Book Player are removed.",
                  accept_label="Remove", destructive=True, on_accept=do)

    def _reload(self):
        self.window.reload_library()
