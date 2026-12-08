"""Adaptive main window: phone (stacked) and desktop (three-pane) layouts."""
import os
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gdk, Gio, GLib, Pango  # noqa: E402

from . import widgets as W  # noqa: E402
from .library_pane import LibraryPane  # noqa: E402
from .player_pane import PlayerPane  # noqa: E402
from .dialogs import Dialogs  # noqa: E402
from .. import util  # noqa: E402
from .. import engine as eng_mod  # noqa: E402

# Anything narrower than this gets the phone layout (S10+ logical width is
# ~410 dp; 320 is the smallest supported mobile width).
PHONE_WIDTH = 720


class _MenuHitArea(Gtk.Box):
    """Touch-sized invisible target that opens a (zero-size) menu button.

    A GtkMenuButton must not contribute its popover template to the layout
    minimum (GTK measures GtkPopoverMenu templates even while closed and
    reports the menu width as the button width).  Anchoring a zero-sized
    menu button in a fixed-size box gives a reliable 44 dp touch target while
    keeping a 320-412 dp window possible.
    """

    def __init__(self, button, width=44, top_pad=8, bottom_pad=56):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL)
        self.button = button
        self.set_size_request(width, top_pad)
        self.set_valign(Gtk.Align.CENTER)
        self.set_halign(Gtk.Align.END)
        self.set_overflow(Gtk.Overflow.HIDDEN)
        self.set_can_target(True)
        self.append(button)
        img = Gtk.Image.new_from_icon_name("open-menu-symbolic")
        img.set_pixel_size(18)
        img.set_can_target(False)
        self.append(img)
        click = Gtk.GestureClick()
        click.set_button(1)
        click.connect("released", lambda *a: self._open())
        self.add_controller(click)

    def _open(self):
        pop = self.button.get_popover()
        if pop is None:
            return
        if pop.get_visible():
            pop.popdown()
        else:
            pop.popup()


class MainWindow(Adw.ApplicationWindow):
    def _build_nav_group(self):
        """Library / Player switch used by the mobile bottom navigation."""
        group = W.hbox(2)
        group.add_css_class("nbp-nav-group")
        self.nav_library = Gtk.ToggleButton(label="Library")
        self.nav_player = Gtk.ToggleButton(label="Player")
        self.nav_player.set_group(self.nav_library)
        for b in (self.nav_library, self.nav_player):
            b.add_css_class("nbp-nav-toggle")
            b.set_focus_on_click(False)
        self.nav_library.set_active(True)
        self.nav_library.connect("toggled", lambda b: self.show_library() if b.get_active() else None)
        self.nav_player.connect("toggled", lambda b: self.show_player() if b.get_active() else None)
        group.append(self.nav_library)
        group.append(self.nav_player)
        return group


    def __init__(self, app):
        super().__init__(application=app)
        self.app = app
        self._nav_setting = False
        self._panes_wired = False
        self.settings = app.settings
        self.repo = app.repo
        self.controller = app.controller
        self.library = app.library
        # A saved desktop size (1180x760) must never be requested on a phone:
        # the compositor would map the toplevel wider than the 410 dp panel and
        # it would appear as a 0x0 / off-screen window.  Shrink a saved size to
        # the real monitor work area before requesting it.
        self.set_default_size(*self._saved_window_size())
        from ..application import startup_trace
        startup_trace("requested_size", size=list(self.get_default_size()))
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
        self.connect("map", self._on_first_map)
        self.connect("notify::visible", lambda w, p: self._trace_visible())
        self.connect("notify::mapped", lambda w, p: self._trace_visible())
        self.connect("notify::width", lambda w, p: self._trace_size("width"))
        self.connect("notify::height", lambda w, p: self._trace_size("height"))
        GLib.idle_add(self._initial_layout)

    def _ensure_phone_intact(self):
        """Re-attach the library/player panes if a stacking transition or a
        late layout call detached them (they must always live in phone_stack)."""
        try:
            for pane, name in ((self.library_pane, "library"), (self.player_pane, "player")):
                parent = pane.get_parent()
                if parent is self.phone_stack:
                    continue
                if parent is not None:
                    parent.remove(pane)
                self.phone_stack.add_named(pane, name)
            phone_box = getattr(self, "_phone_box", None)
            if phone_box is not None:
                # A toplevel Stack whose *visible child* is not attached warns
                # "Child name 'phone' not found" and aborts the layout pass.
                holder = phone_box.get_parent()
                if holder is not None and isinstance(holder, Gtk.Stack) \
                        and holder.get_visible_child_name() != "phone":
                    holder.set_visible_child_name("phone")
        except Exception as exc:  # pragma: no cover - defensive
            print("PHONE_REPAIR_FAILED", repr(exc), file=__import__("sys").stderr, flush=True)
        return False

    def _saved_window_size(self):
        """Logical panel size of the phone (GdkWaylandMonitor reports no
        workarea; on Nuxel the geometry is the full panel under the bars)."""
        saved_w = self.settings.get("window", "width") or 0
        saved_h = self.settings.get("window", "height") or 0
        try:
            display = Gdk.Display.get_default()
            monitor = display.get_monitors().get_item(0) if display else None
            if monitor is not None:
                geom = monitor.get_geometry()
                pw = max(320, int(geom.width))
                ph = max(480, int(geom.height))
                # On a phone the saved desktop size must never be used; the
                # panel is the viewport.
                if pw <= 720:
                    return (pw, ph)
                return (min(saved_w or pw, pw), min(saved_h or ph, ph))
        except Exception:
            pass
        return (min(saved_w or 1180, 720), min(saved_h or 760, 1600))

    def _trace_sizes(self, tag):
        """Opt-in widget-tree dump (NUXEL_BOOKPLAYER_STARTUP_TRACE=1).

        Prints every node whose preferred minimum width exceeds 40 dp, which
        is how the mobile minimum-width regressions were tracked down.
        """
        import os
        import sys
        if not os.environ.get("NUXEL_BOOKPLAYER_STARTUP_TRACE"):
            return
        rows = []
        stack = [(self, 0)]
        while stack:
            widget, depth = stack.pop()
            try:
                minimum, natural = widget.get_preferred_size()
            except Exception:
                continue
            if minimum.width > 40:
                rows.append((depth, widget, minimum.width, natural.width))
            child = widget.get_first_child()
            while child is not None:
                stack.append((child, depth + 1))
                child = child.get_next_sibling()
        print(f"SIZES-{tag} BEGIN", file=sys.stderr, flush=True)
        for depth, widget, mw, nw in rows:
            css = " ".join(widget.get_css_classes()[:2])
            print("SIZES " + "  " * depth +
                  f"{type(widget).__name__} [{css}] min {mw} nat {nw}",
                  file=sys.stderr, flush=True)
        print(f"SIZES-{tag} END", file=sys.stderr, flush=True)

    def _on_first_map(self, *_):
        from ..application import startup_trace
        startup_trace("mapped", width=self.get_width(), height=self.get_height())
        return False

    def _trace_size(self, prop):
        from ..application import startup_trace
        startup_trace("size", prop=prop, width=self.get_width(), height=self.get_height(),
                      default=self.get_default_size())

    def _trace_visible(self):
        from ..application import startup_trace
        startup_trace("visible", visible=self.get_visible(), mapped=self.get_mapped(),
                      width=self.get_width(), height=self.get_height())

    # ------------------------------------------------------------ structure
    def _build_ui(self):
        self.toast_overlay = Adw.ToastOverlay()
        self.toast_overlay.set_size_request(0, 0)
        self.set_content(self.toast_overlay)
        self.root_stack = Gtk.Stack()
        self.root_stack.set_size_request(0, 0)
        self.root_stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.root_stack.set_transition_duration(160)
        self.toast_overlay.set_child(self.root_stack)
        # Narrow windows must be usable on a phone without fighting the
        # toolkit's content-based minimum size: GTK lets the content request a
        # minimum width, and the compositor rejects smaller toplevels.  A
        # never-scrolling viewport makes our own layout the size authority.
        self.viewport = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.viewport.set_vexpand(True)
        self.viewport.set_overflow(Gtk.Overflow.HIDDEN)
        self.viewport.set_size_request(0, 0)
        self.viewport.set_hexpand(True)
        self.viewport.set_vexpand(True)
        self.adaptive = Adw.Bin()
        self.adaptive.set_overflow(Gtk.Overflow.HIDDEN)
        self.adaptive.set_size_request(0, 0)
        self.adaptive.set_hexpand(True)
        self.adaptive.set_vexpand(True)
        self.viewport.append(self.adaptive)
        self.root_stack.add_named(self.viewport, "main")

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

        # phone header: text-only Adw.HeaderBar.  Adw.HeaderBar measures every
        # child it places beside the title (and WindowHandle reports menu
        # popover templates), so a title box with toggle buttons / menu buttons
        # made the minimum width 359-617 dp.  Title text + two buttons and a
        # zero-measured menu anchor keep it at ~200 dp.
        self.phone_header = Adw.HeaderBar()
        self.phone_header.add_css_class("nbp-header")
        self._build_phone_header(self.phone_header)

        # phone shell (header + stack + bottom bar)
        self._phone_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        # Show/hide children must never advertise their own minimum size.
        self._phone_box.set_overflow(Gtk.Overflow.HIDDEN)
        self.phone_header.set_size_request(0, -1)
        self._phone_box.append(self.phone_header)

        # The desktop shell is built lazily (select_layout(True)) only when the
        # window really is wide: building it up front made the hidden layout
        # stack report the desktop minimum (597 dp) on a 360 dp phone.
        self.wide_box = None

        self.bottom_bar = self.player_pane.bottom_bar()
        # Mobile primary navigation: Library | Player, always visible at the
        # bottom like a native app.  (Player transport is pinned inside the
        # player view's own dock.)
        self.mobile_nav = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.mobile_nav.add_css_class("nbp-mobile-nav")
        self.nav_group.set_halign(Gtk.Align.CENTER)
        self.nav_group.set_hexpand(True)
        self.nav_group.set_homogeneous(False)
        for b in (self.nav_library, self.nav_player):
            b.set_hexpand(True)
        self.mobile_nav.append(self.nav_group)
        self.mobile_nav.set_overflow(Gtk.Overflow.HIDDEN)
        self.mobile_nav.set_size_request(0, -1)
        _toolbar = self._build_mobile_toolbar()
        _toolbar.set_overflow(Gtk.Overflow.HIDDEN)
        self._phone_box.append(_toolbar)
        self._phone_box.append(self.phone_stack_stack)
        self._phone_box.append(self.mobile_nav)
        GLib.idle_add(lambda: (self._trace_sizes("after-mobile-nav"), False)[1])

        self._wide_mode = None
        self.adaptive.set_child(self._layout_host())
        self._update_geometry_classes()
        # No early show_library() here: the phone stack already shows the
        # library, and toggling the nav button before the window is realised
        # ran inside construction (Gtk criticals, detached panes).
        self.nav_library.set_active(True)

    def _layout_host(self):
        # A simple stack so we can swap phone/wide boxes on resize.  The phone
        # shell (header + toolbar + panes + navigation) is built once in
        # _build_ui(); this only makes it the visible child.  Re-adding widgets
        # that already have a parent raises Gtk criticals and detaches panes.
        self.layout_stack = Gtk.Stack()
        self.layout_stack.set_transition_type(Gtk.StackTransitionType.NONE)
        self.layout_stack.set_size_request(0, 0)
        self.layout_stack.set_overflow(Gtk.Overflow.HIDDEN)
        self._phone_box.set_overflow(Gtk.Overflow.HIDDEN)
        self._phone_box.set_size_request(0, 0)
        self.layout_stack.add_named(self._phone_box, "phone")
        self.layout_stack.set_visible_child_name("phone")
        # Watchdog: a late re-entrant layout call during construction used to
        # detach the panes; verify once per layout switch and repair if needed.
        GLib.idle_add(self._ensure_phone_intact)
        self._trace_sizes("after-stack-wire")
        import os as _os
        return self.layout_stack

    # ---------------------------------------------------------------- headers

    def _build_phone_header(self, hb):
        self.phone_title = Adw.WindowTitle(title="Nuxel Book Player", subtitle="Library")
        hb.set_title_widget(self.phone_title)
        # Library / Player live in the bottom navigation (mobile app pattern);
        # the header keeps only the title plus search/settings/menu.
        self.nav_group = self._build_nav_group()
        self.back_button = self.nav_library  # kept for API compatibility
        # THE header rule for a working phone layout: an Adw.HeaderBar
        # advertises min width title + every pack_start/pack_end child, so a
        # button cluster plus a 69 dp title exceeded the 360 dp panel.  The
        # mobile header keeps only the view title; menu/search/settings live
        # in the mobile toolbar row (see _build_mobile_toolbar).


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
        # Desktop-only chrome must not set the (hidden) wide layout's minimum
        # width.  GtkSearchEntry and GtkMenuButton host popovers that GTK
        # measures even while closed (grandchild popover widening), so the
        # wide header's packed widgets get fixed sizes and popover parents.
        hb.pack_start(self.global_search)
        prefs = W.icon_button("emblem-system-symbolic", "Preferences",
                              lambda *a: self.open_preferences())
        prefs.set_size_request(34, 34)
        hb.pack_end(prefs)
        _wide_pop = Gtk.PopoverMenu.new_from_model(self._build_menu_model())
        _wide_menu = Gtk.MenuButton()
        _wide_menu.set_icon_name("open-menu-symbolic")
        _wide_menu.set_popover(_wide_pop)
        _wide_menu.set_size_request(34, 34)
        hb.pack_end(_wide_menu)
        self._wide_header = hb

    def _build_mobile_toolbar(self):
        """Phone: a single 48 dp toolbar row above the Library/Player stack:
        menu (left), title, search + settings (right).  It belongs to the phone
        layout (the library has its own search row; the player does not)."""
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        bar.add_css_class("nbp-mobile-toolbar")
        bar.set_size_request(0, -1)
        # menu anchor: a fixed 44 dp box holding a zero-measured popover
        # button (GTK measures popover templates into MenuButton widths).
        self._menu_model = self._build_menu_model()
        self.menu_button_phone = Gtk.MenuButton()
        # The menu button needs a visible icon: the anchor box measures 1 px
        # (so the popover template never sets the window minimum) and a plain
        # glyph must be drawn beside it, otherwise the button is invisible.
        try:
            self.menu_button_phone.set_always_show_arrow(False)
        except Exception:
            pass
        _mi = Gtk.Image.new_from_icon_name("open-menu-symbolic")
        _mi.set_pixel_size(18)
        self.menu_button_phone.set_child(_mi)
        self.menu_button_phone.set_icon_name("open-menu-symbolic")
        _pop = Gtk.PopoverMenu.new_from_model(self._menu_model)
        self.menu_button_phone.set_popover(_pop)
        self.menu_button_phone.set_tooltip_text("Main menu")
        # Zero-size anchor: the 44 dp box captures the tap and opens the popover;
        # size 1x1 (not 0x0) still keeps the template out of the minimum.
        self.menu_button_phone.add_css_class("nbp-menu-anchor")
        self.menu_button_phone.set_size_request(1, 1)
        bar.append(_MenuHitArea(self.menu_button_phone, 44, 8, 56))
        self.mobile_title = W.text_label("Nuxel Book Player", ("nbp-title",),
                                         ellipsize=Pango.EllipsizeMode.END,
                                         max_lines=1, hexpand=True)
        self.mobile_title.set_width_chars(1)
        self.mobile_title.set_max_width_chars(1)
        bar.append(self.mobile_title)
        self.phone_lib_search = W.icon_button("system-search-symbolic", "Search library",
                                              lambda *a: self.activate_search())
        self.phone_lib_search.set_size_request(44, 44)
        bar.append(self.phone_lib_search)
        self.settings_button = W.icon_button("emblem-system-symbolic", "Preferences",
                                             lambda *a: self.open_preferences())
        self.settings_button.set_size_request(44, 44)
        bar.append(self.settings_button)
        return bar

    def _build_menu_model(self):
        model = Gio.Menu()
        m1 = Gio.Menu()
        m1.append("Preferences", "app.preferences")
        m1.append("Search library", "app.search")
        m1.append("Quit", "app.quit")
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
        if width >= PHONE_WIDTH:
            self.select_layout(True)
        else:
            # 'phone' is already the built and visible child; re-selecting it
            # would remove/re-add widgets that still have a parent (Gtk-CRITICAL
            # + "Child name 'phone' not found in GtkStack") and can leave the
            # player pane detached/blank.  Only switch when we really are wide.
            self._wide_mode = False
            self.layout_stack.set_visible_child_name("phone")
        return False

    def _on_size(self, widget, param=None):
        width = self.get_width()
        if not width:
            width = self.get_default_size()[0] or 1180
        self.select_layout(width >= PHONE_WIDTH)
        self._update_geometry_classes()

    def _update_geometry_classes(self):
        """Fold the real logical size into CSS classes so the mobile layout is
        tuned for the actual viewport, not a guessed device resolution."""
        width = self.get_width()
        height = self.get_height()
        for cls in ("nbp-narrow", "nbp-tiny", "nbp-short", "nbp-landscape", "nbp-portrait"):
            self.remove_css_class(cls)
        if width and width < PHONE_WIDTH:
            self.add_css_class("nbp-narrow")
            if width < 360:
                self.add_css_class("nbp-tiny")
            if height and width > height:
                self.add_css_class("nbp-landscape")
            else:
                self.add_css_class("nbp-portrait")

    def select_layout(self, wide):
        if wide == self._wide_mode:
            return
        if wide:
            if self.wide_box is None:
                self._build_wide_shell()
            self._move_child(self.library_pane, self.library_host, before=False)
            self._move_child(self.player_pane, self.library_host, after=True)
            self._show_wide_player()
            self._reparent_bottom(self.wide_box)
            self.layout_stack.set_visible_child_name("wide")
            self.player_pane.set_view("desktop")
            self.player_pane.enter_layout("desktop")
            self._wide_mode = True
            self._trace_sizes("after-wide")
        else:
            self._wide_mode = False
            self._move_child(self.library_pane, self.phone_stack, name="library")
            self._move_child(self.player_pane, self.phone_stack, name="player")
            self._reparent_bottom(self._phone_box)
            self.layout_stack.set_visible_child_name("phone")
            self.player_pane.set_view("phone")
            self.player_pane.enter_layout("phone")
            self._trace_sizes("after-phone")
            self.show_library(animate=False)

    def _build_wide_shell(self):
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
        self.paned.set_start_child(self.sidebar)
        self.library_host = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.paned.set_end_child(self.library_host)
        self.paned.set_position(210)
        self.wide_box.append(self.paned)
        self.layout_stack.add_named(self.wide_box, "wide")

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
    def _set_nav(self, player):
        """Switch the bottom navigation without re-entering toggled handlers.

        The nav buttons are what callers (and the UI) see as the source of
        truth; during construction or a pending idle they can fire while the
        window is half-built.  Guard the re-entrancy and only touch a button
        when its state really changes.
        """
        self._nav_setting = True
        try:
            for btn, want in ((self.nav_library, not player), (self.nav_player, player)):
                try:
                    if btn.get_active() != want:
                        btn.set_active(want)
                except Exception:
                    pass
        finally:
            self._nav_setting = False

    def show_library(self, *a, animate=True):
        if getattr(self, "_nav_setting", False):
            return
        if self._wide_mode:
            return
        self.phone_stack.set_visible_child_name("library")
        self.phone_title.set_subtitle("Library")
        self._set_nav(False)
        self.settings_button.set_visible(True)
        self.phone_lib_search.set_visible(True)

    def show_player(self, *a, animate=True):
        if getattr(self, "_nav_setting", False):
            return
        if self._wide_mode:
            self.player_pane.refresh_all()
            return
        self.phone_stack.set_visible_child_name("player")
        self.phone_title.set_subtitle("Now Playing")
        self._set_nav(True)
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
        # Seeked is emitted from the controller for user seeks; periodic ticks
        # must not fake progress signals (MPRIS consumers interpolate).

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

    def on_seeked(self, book_ns):
        if self.app.mpris:
            self.app.mpris.seeked(self.app.mpris._position_us())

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
