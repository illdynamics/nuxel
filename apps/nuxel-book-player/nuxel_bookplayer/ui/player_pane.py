"""Audiobook player pane: cover, title, chapter, seek bar, transport, quick bar.

The same widget tree is used in the phone layout (full-height player view) and
as the desktop "Now Playing" pane.  Small screens get a compact, thumb-friendly
arrangement; large screens show a large cover next to metadata.
"""
import os

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gio, GLib, Pango, Gdk  # noqa: E402

from . import widgets as W  # noqa: E402
from .. import util  # noqa: E402
from .. import engine as eng_mod  # noqa: E402
from .constants_ui import QUICK_TOOLBAR_ITEMS  # noqa: E402

NS = 1_000_000_000
SEEK_MODES = [("chapter", "Chapter"), ("file", "File"), ("book", "Whole book")]


class PlayerPane(Gtk.Box):
    def __init__(self, window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.window = window
        self.app = window.app
        self.settings = window.settings
        self.repo = window.repo
        self.controller = window.controller
        self.book = None
        self.files = []
        self.chapters = []
        self._lock = False
        self._unlock_hold = 0
        self._mini = False
        self._seek_mode = self.settings.get("playback", "seek_mode")
        self._drag_value = None
        self._layout = "phone"
        self._bottom_bar = None
        self._cover_path = None
        self._build()
        # Pin the transport dock from the start (not only after the first
        # layout switch, which may never happen on a phone-only session).
        self.set_view("phone")
        self.refresh_all()

    # ================================================================ build

    def _build(self):
        self._landscape = False
        self._dock_host = None
        self.scroller = Gtk.ScrolledWindow()
        self.scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scroller.set_vexpand(True)
        self.main_area = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.main_area.add_css_class("nbp-player-main")
        self.main_area.set_overflow(Gtk.Overflow.HIDDEN)
        self.main_area.set_size_request(0, 0)
        self._content = self._build_content()
        self.scroller.set_child(self._content)
        self.main_area.append(self.scroller)
        self.main_area.set_vexpand(True)
        self.append(self.main_area)
        self.lock_overlay = self._build_lock_overlay()
        # overlay wrapper: the lock panel must never set the pane minimum
        self.lock_host = Gtk.Overlay()
        self.lock_host.add_overlay(self.lock_overlay)
        self.lock_host.set_visible(False)
        self.append(self.lock_host)
        self.connect("notify::height", lambda *a: self._repair_landscape())
        self.connect("notify::width", lambda *a: self._repair_landscape())

    def _build_content(self):
        self.content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.content.add_css_class("nbp-player-body")
        self.content.set_margin_start(12)
        self.content.set_margin_end(12)
        self.content.set_margin_top(4)
        self.content.add_css_class("nbp-player-root")

        # ---------- top info row: file/chapter info + overflow menu
        top = W.hbox(2)
        # Mobile-first: one ellipsized chapter/file line (output, history and
        # conversion live in the overflow menu) so no whole row is spent on
        # rarely used buttons on a 360 dp phone.
        self.info_label = W.text_label("No audiobook open", ("nbp-muted", "nbp-info-line"),
                                       ellipsize=Pango.EllipsizeMode.END, max_lines=1, hexpand=True)
        self.info_label.set_width_chars(1)
        self.info_label.set_max_width_chars(1)
        top.append(self.info_label)
        self.output_btn = W.icon_button("audio-speakers-symbolic", "Audio output",
                                        lambda *a: self.window.dialogs.audio_output())
        self.output_btn.add_css_class("nbp-compact-btn")
        self.output_btn.set_size_request(34, 34)
        self.history_btn = W.icon_button("document-open-recent-symbolic",
                                         "Playback history", lambda *a: self.window.dialogs.history())
        self.history_btn.add_css_class("nbp-compact-btn")
        self.history_btn.set_size_request(34, 34)
        self.opus_btn = W.icon_button("media-record-symbolic", "Convert to Opus",
                                      lambda *a: self.window.dialogs.convert())
        self.opus_btn.add_css_class("nbp-compact-btn")
        self.opus_btn.set_size_request(34, 34)
        # A popover-menu button keeps its popover content *out* of the pane's
        # minimum width.  A plain Gtk.MenuButton (GtkPopoverMenuBar-backed)
        # measured its ~490 dp menu template into the player and forced the
        # whole window to 514 dp on a 360 dp phone.
        self.overflow = Gtk.MenuButton()
        self.overflow.set_icon_name("view-more-symbolic")
        self.overflow.set_tooltip_text("More actions")
        self.overflow.add_css_class("nbp-compact-btn")
        _ov_pop = Gtk.PopoverMenu.new_from_model(self._overflow_menu())
        self.overflow.set_popover(_ov_pop)
        top.append(self.overflow)
        self.content.append(top)

        # ---------- quick control toolbar
        # Desktop toolbar: horizontal icon+label buttons with a ~490 dp
        # minimum, so it is only attached in the wide layout (the mobile quick
        # row below is the phone equivalent).  Hidden widgets are not measured.
        self.quick_bar = W.hbox(2)
        self.quick_bar.add_css_class("nbp-quick-bar")
        self.quick_bar.set_homogeneous(True)
        self.quick_bar.set_visible(False)
        self.content.append(self.quick_bar)
        self.quick_bar_index = self.content.index_of(self.quick_bar) if hasattr(self.content, "index_of") else -1
        self._build_quick_bar()

        # ---------- cover + metadata (adaptive)
        self.adapt = Adw.Bin()
        self.cover_stage = Gtk.Overlay()
        self.cover_stage.add_css_class("nbp-cover-stage")
        self.cover_picture = Gtk.Picture()
        self.cover_picture.set_can_shrink(True)
        self.cover_picture.set_content_fit(Gtk.ContentFit.CONTAIN)
        self.cover_picture.add_css_class("nbp-cover-large")
        self.cover_picture.set_size_request(-1, -1)
        self.cover_stage.set_child(self.cover_picture)
        self._cover_stage_child = self.cover_picture
        self.play_overlay = Gtk.Button()
        self.play_overlay.set_icon_name("media-playback-start-symbolic")
        self.play_overlay.add_css_class("osd")
        self.play_overlay.add_css_class("circular")
        self.play_overlay.set_halign(Gtk.Align.CENTER)
        self.play_overlay.set_valign(Gtk.Align.CENTER)
        self.play_overlay.connect("clicked", self._cover_clicked)
        self.cover_stage.add_overlay(self.play_overlay)
        open_full = Gtk.Button()
        open_full.set_icon_name("view-fullscreen-symbolic")
        open_full.add_css_class("osd")
        open_full.add_css_class("circular")
        open_full.set_halign(Gtk.Align.END)
        open_full.set_valign(Gtk.Align.START)
        open_full.set_tooltip_text("Fullscreen cover")
        open_full.connect("clicked", lambda *a: self.fullscreen_cover())
        self.cover_stage.add_overlay(open_full)
        self.cover_click = Gtk.GestureClick()
        self.cover_click.connect("released", lambda *a: self._cover_clicked())
        self.cover_stage.add_controller(self.cover_click)

        meta = W.vbox(4)
        meta.set_valign(Gtk.Align.END)
        self.title_label = W.text_label("Choose an audiobook", ("nbp-player-title",),
                                        wrap=True, max_lines=3, xalign=0.5)
        self.title_label.set_width_chars(1)
        self.title_label.set_max_width_chars(1)
        self.title_label.set_justify(Gtk.Justification.CENTER)
        self.author_label = W.text_label("", ("nbp-player-author",), wrap=True,
                                         max_lines=2, xalign=0.5)
        self.author_label.set_width_chars(1)
        self.author_label.set_max_width_chars(1)
        self.progress_label = W.text_label("", ("nbp-muted",), xalign=0.5)
        self.percent_bar = W.shrinkbar(Gtk.ProgressBar())
        self.percent_bar.set_show_text(True)
        self.percent_bar.add_css_class("nbp-accent-bar")
        self.progress_label.add_css_class("nbp-remaining")
        self.percent_bar.set_size_request(0, 6)
        meta.add_css_class("nbp-meta")
        meta.add_css_class("nbp-player-secondary")
        meta.append(self.title_label)
        meta.append(self.author_label)
        meta.append(self.percent_bar)
        meta.append(self.progress_label)
        self.meta_box = meta

        self.meta_slot_phone = W.vbox(6)
        self.meta_slot_phone.append(self.cover_stage)
        self.meta_slot_phone.append(meta)
        self.adapt_phone = self.meta_slot_phone

        self.adapt_desktop = W.hbox(12)
        self._desktop_meta = meta
        self._desktop_cover = self.cover_stage
        self.content.append(self.adapt)
        self.adapt.set_child(self.adapt_phone)
        self._phone_column = self.meta_slot_phone
        self._landscape_split = W.hbox(12)
        self._landscape_split.add_css_class("nbp-landscape-split")
        self._landscape_split.set_valign(Gtk.Align.CENTER)
        self._landscape_split.append(self.cover_stage)

        # ---------- chapter navigation
        nav = W.hbox(4)
        self.prev_btn = W.icon_button("go-previous-symbolic", "Previous chapter",
                                      lambda *a: self._nav(self.controller.previous_chapter))
        self.chapter_button = Gtk.Button()
        self.chapter_button.add_css_class("flat")
        self.chapter_button.set_hexpand(True)
        self.chapter_label = W.text_label("No chapter", ("nbp-player-chapter",),
                                          ellipsize=Pango.EllipsizeMode.END, max_lines=2,
                                          xalign=0.5, wrap=True)
        self.chapter_label.set_width_chars(1)
        self.chapter_label.set_max_width_chars(1)
        self.chapter_button.set_child(self.chapter_label)
        self.chapter_button.set_tooltip_text("Open chapter list")
        self.chapter_button.connect("clicked", lambda *a: self.window.dialogs.chapters())
        self.next_btn = W.icon_button("go-next-symbolic", "Next chapter",
                                      lambda *a: self._nav(self.controller.next_chapter))
        for b in (self.prev_btn, self.next_btn):
            b.add_css_class("nbp-nav")
        nav.append(self.prev_btn)
        nav.append(self.chapter_button)
        nav.append(self.next_btn)
        nav.add_css_class("nbp-player-secondary")
        nav.add_css_class("nbp-chapter-nav")
        self.chapter_nav = nav
        self._chapter_slot = nav
        self.meta_slot_phone.append(nav)

        # ---------- mobile quick actions (speed / sleep / bookmark / chapters)
        quick = W.hbox(4)
        quick.set_homogeneous(True)
        quick.set_overflow(Gtk.Overflow.HIDDEN)
        quick.add_css_class("nbp-mobile-quick")
        quick.add_css_class("nbp-player-secondary")
        self.mobile_quick = quick
        self.mobile_speed_btn = self._quick_action("media-playback-speed-symbolic",
                                                   "Playback speed", lambda *a: self.window.dialogs.speed())
        self.mobile_sleep_btn = self._quick_action("alarm-symbolic",
                                                   "Sleep timer", lambda *a: self.window.show_sleep_dialog())
        self.mobile_mark_btn = self._quick_action("bookmark-new-symbolic",
                                                  "Add bookmark", lambda *a: self.add_bookmark_quick())
        self.mobile_chapters_btn = self._quick_action("view-list-symbolic",
                                                      "Chapters", lambda *a: self.window.dialogs.chapters())
        self.mobile_marks_btn = self._quick_action("document-open-recent-symbolic",
                                                   "Bookmarks", lambda *a: self.window.dialogs.bookmarks())
        for b in (self.mobile_speed_btn, self.mobile_sleep_btn, self.mobile_mark_btn,
                  self.mobile_chapters_btn, self.mobile_marks_btn):
            quick.append(b)
        self.content.append(quick)

        # ---------- whole-book progress: one compact summary line
        # (book percent + remaining audiobook time + seek mode + speed).
        self.book_bar = W.shrinkbar(Gtk.ProgressBar())
        self.book_bar.set_show_text(True)
        self.book_bar.add_css_class("nbp-book-bar")
        self.book_left_label = W.text_label("", ("nbp-time", "nbp-book-remaining"),
                                            ellipsize=Pango.EllipsizeMode.END, hexpand=True)
        self.summary_label = W.text_label("", ("nbp-muted",), ellipsize=Pango.EllipsizeMode.END)
        self.book_bar_row = W.hbox(6)
        self.book_bar_row.add_css_class("nbp-player-secondary")
        self.book_bar_row.add_css_class("nbp-book-summary")
        self.book_bar_row.set_hexpand(True)
        self.book_left_label.set_hexpand(True)
        self.book_bar_row.append(self.book_left_label)
        self.summary_row = W.hbox(6)
        self.summary_row.add_css_class("nbp-player-secondary")
        self.summary_row.add_css_class("nbp-summary-row")
        self.summary_row.append(self.percent_bar)
        self.summary_row.append(self.book_left_label)
        self.summary_row.append(self.summary_label)
        self.content.append(self.summary_row)
        self.book_bar_row.set_visible(False)

        # ---------- seek
        self.seek = W.SeekScale(on_change=self._seek_drag, on_release=self._seek_release)
        self.content.append(self.seek)
        # Segmented Chapter/File/Book switch.  Labelled buttons report their
        # natural width (88+115+59 = 353 dp with the earlier labels) as a
        # minimum, so the segments are laid out inside a non-measured overlay
        # exactly like the library filter tabs.
        self.mode_holder = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.mode_holder.add_css_class("nbp-mode-row")
        self.mode_holder.set_size_request(0, 28)
        self.mode_overlay = Gtk.Overlay()
        self.mode_overlay.set_child(Gtk.Box())
        self.mode_fixed = Gtk.Fixed()
        self.mode_overlay.add_overlay(self.mode_fixed)
        self.mode_holder.append(self.mode_overlay)
        self.mode_buttons = {}
        self.mode_buttons_order = []
        for key, label in SEEK_MODES:
            b = Gtk.Button(label=label)
            b.add_css_class("flat")
            b.add_css_class("nbp-tab")
            b.set_size_request(64, 26)
            b.connect("clicked", lambda btn, k=key: self._set_seek_mode(k))
            self.mode_fixed.put(b, 0, 1)
            self.mode_buttons[key] = b
            self.mode_buttons_order.append((key, b))
        self._mode_width = 0
        self.mode_overlay.connect("notify::width", self._layout_mode_row)
        self.mode_overlay.connect("map", self._layout_mode_row)
        self._mark_seek_mode()
        

        self.summary_row.append(self.mode_holder)
        self.content.append(self.summary_row)

        # ---------- output limiter / touch-sized transport (built here, parented
        # in set_view(): the phone view pins it below the scroll area)
        self.transport = W.hbox(4)
        self.transport.set_homogeneous(False)
        self.transport.add_css_class("nbp-transport")
        self.transport.set_margin_top(2)
        self.btn_prev_chapter = W.icon_button("go-previous-symbolic", "Previous chapter",
                                              lambda *a: self._nav(self.controller.previous_chapter))
        self.btn_prev_chapter.add_css_class("nbp-nav")
        self.btn_prev_chapter.set_size_request(48, 48)
        self.btn_back = self._skip_button("−10", self.settings.skip_short_ns, "back_label")
        self.btn_back.add_css_class("nbp-skip-mark")
        self.btn_back.set_size_request(52, 48)
        self.play_button = Gtk.Button()
        self.play_button.add_css_class("nbp-play")
        self.play_button.set_icon_name("media-playback-start-symbolic")
        self.play_button.set_tooltip_text("Play / Pause")
        self.play_button.set_size_request(64, 64)
        self.play_button.connect("clicked", lambda *a: self.controller.toggle())
        self.btn_fwd = self._skip_button("+30", self.settings.skip_long_ns, "fwd_label")
        self.btn_fwd.add_css_class("nbp-skip-mark")
        self.btn_fwd.set_size_request(52, 48)
        self.btn_next_chapter = W.icon_button("go-next-symbolic", "Next chapter",
                                              lambda *a: self._nav(self.controller.next_chapter))
        self.btn_next_chapter.add_css_class("nbp-nav")
        self.btn_next_chapter.set_size_request(48, 48)
        for b in (self.btn_prev_chapter, self.btn_back, self.play_button,
                  self.btn_fwd, self.btn_next_chapter):
            self.transport.append(b)
        self.transport_dock = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.transport_dock.add_css_class("nbp-transport-dock")
        self.transport_dock.set_visible(False)
        self.append(self.transport_dock)
        return self.content

    def _quick_action(self, icon, tooltip, callback):
        b = Gtk.Button()
        img = Gtk.Image.new_from_icon_name(icon)
        img.set_pixel_size(20)
        b.set_child(img)
        b.add_css_class("nbp-quick-pill")
        b.set_tooltip_text(tooltip)
        b.connect("clicked", callback)
        return b

    def _skip_button(self, text, delta_fn, caption_attr=None):
        b = Gtk.Button()
        box = W.vbox(0)
        lbl = Gtk.Label(label=text)
        lbl.add_css_class("nbp-skip-label")
        box.append(lbl)
        b.set_child(box)
        b.set_tooltip_text(f"Seek {text} seconds")
        b.connect("clicked", lambda *a: self._nav(lambda: self.controller.seek_relative(delta_fn())))
        b.nbp_delta = delta_fn
        b.label_widget = lbl
        if caption_attr:
            setattr(self, caption_attr, lbl)
        return b


    def _build_quick_bar(self):
        while self.quick_bar.get_first_child():
            self.quick_bar.remove(self.quick_bar.get_first_child())
        self.quick_buttons = {}
        items = self.settings.get("interface", "toolbar_items")
        for key in items:
            spec = QUICK_TOOLBAR_ITEMS.get(key)
            if not spec:
                continue
            b = Gtk.Button()
            box = W.vbox(0)
            img = Gtk.Image.new_from_icon_name(spec["icon"])
            img.set_pixel_size(18)
            box.append(img)
            box.append(Gtk.Label(label=spec["label"]))
            b.set_child(box)
            b.add_css_class("flat")
            b.connect("clicked", lambda *a, k=key: self._quick(k))
            self.quick_bar.append(b)
            self.quick_buttons[key] = b

    def _overflow_menu(self):
        m = Gio.Menu()
        m.append("Book details", "player.details")
        m.append("Edit metadata…", "player.metadata")
        m.append("Change cover…", "player.cover")
        m.append("Notes", "player.notes")
        m.append("Subtitles / transcript…", "player.subtitles")
        m.append("Output device…", "player.output")
        m.append("Bookmark here", "player.bookmark")
        m.append("Quick toolbar…", "player.toolbar")
        m.append("Control lock", "player.lock")
        handlers = {
            "details": lambda *a: self.window.dialogs.book_details(self.book) if self.book else None,
            "metadata": lambda *a: self.window.dialogs.edit_metadata(self.book) if self.book else None,
            "cover": lambda *a: self.window.dialogs.change_cover(self.book) if self.book else None,
            "notes": lambda *a: self.window.dialogs.notes(),
            "subtitles": lambda *a: self.window.dialogs.subtitles(),
            "output": lambda *a: self.window.dialogs.audio_output(),
            "bookmark": lambda *a: self.add_bookmark_quick(),
            "toolbar": lambda *a: self.window.dialogs.toolbar_config(),
            "lock": lambda *a: self.toggle_lock(),
        }
        for name, fn in handlers.items():
            act = Gio.SimpleAction.new(name, None)
            act.connect("activate", fn)
            if self.window.lookup_action(name):
                self.window.remove_action(name)
            self.window.add_action(act)
        return m

    def _build_lock_overlay(self):
        ov = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        ov.add_css_class("nbp-lock")
        ov.set_valign(Gtk.Align.CENTER)
        ov.set_halign(Gtk.Align.CENTER)
        ov.set_size_request(260, -1)
        banner = Gtk.Label(label="Controls locked")
        banner.add_css_class("nbp-locked-banner")
        banner.set_halign(Gtk.Align.CENTER)
        ov.append(banner)
        self.lock_play = Gtk.Button()
        self.lock_play.set_icon_name("media-playback-start-symbolic")
        self.lock_play.add_css_class("nbp-play")
        self.lock_play.set_halign(Gtk.Align.CENTER)
        self.lock_play.connect("clicked", lambda *a: self.controller.toggle())
        ov.append(self.lock_play)
        self.unlock_btn = Gtk.Button(label="Hold to unlock")
        self.unlock_btn.add_css_class("pill")
        self.unlock_btn.set_halign(Gtk.Align.CENTER)
        hold = Gtk.GestureLongPress()
        for prop in ("delay", "long-press-delay"):
            try:
                hold.set_property(prop, 1200)
            except (TypeError, GLib.Error):
                pass
        hold.connect("pressed", self._unlock_pressed)
        self.unlock_btn.add_controller(hold)
        press = Gtk.GestureClick()
        press.connect("pressed", lambda *a: self._unlock_pressed())
        press.connect("released", lambda *a: self._unlock_released())
        self.unlock_btn.add_controller(press)
        ov.append(self.unlock_btn)
        self.lock_hint = W.text_label("Seeking and chapter changes are disabled.",
                                      ("nbp-muted",), xalign=0.5, wrap=True)
        ov.append(self.lock_hint)
        return ov

    # ============================================================== layout
    def set_view(self, view):
        """``phone`` and ``desktop`` both keep the touch-sized transport dock
        pinned under the scrolling content, so play/pause, skips and chapter
        navigation can never be scrolled off-screen.  The desktop quick bar is
        only shown when there is room for it."""
        self._view = view
        if not hasattr(self, "transport_dock"):
            return
        if hasattr(self, "quick_bar"):
            self.quick_bar.set_visible(view != "phone")
        if self.transport.get_parent() is self.content:
            self.content.remove(self.transport)
        if self.transport.get_parent() is None:
            self.transport_dock.append(self.transport)
        self.transport_dock.set_visible(True)
        self.scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.content.set_margin_bottom(2)
        self._refresh_skip_labels()

    def _restore_phone_order(self):
        """Put the metadata and secondary rows back into the phone column."""
        box = getattr(self, "_phone_column", None)
        for widget in (getattr(self, "mobile_quick", None),
                       getattr(self, "book_bar_row", None),
                       getattr(self, "meta_box", None)):
            if widget is None:
                continue
            widget.set_visible(True)
            if box is not None and widget.get_parent() is not box:
                if widget.get_parent() is not None:
                    widget.get_parent().remove(widget)
                box.append(widget)
        if getattr(self, "_chapter_slot", None) is not None:
            self.chapter_nav.set_visible(True)
            if self.chapter_nav.get_parent() is not box and box is not None:
                if self.chapter_nav.get_parent() is not None:
                    self.chapter_nav.get_parent().remove(self.chapter_nav)
                box.append(self.chapter_nav)
        if getattr(self, "cover_stage", None) is not None:
            try:
                self.cover_stage.set_hexpand(False)
                self.cover_stage.set_vexpand(False)
            except Exception:
                pass
        self._update_info()

    def _repair_landscape(self):
        """Landscape phones are too short for a big cover above the controls:
        lay the cover out beside the metadata so the pinned transport and the
        seek bar stay on screen.  Called on every size change and once after
        startup, so a missed notify can never leave the pane stretched."""
        try:
            w = self.get_width()
            h = self.get_height()
        except Exception:
            return False
        if w <= 0 or h <= 0:
            return False
        want = w > h
        if want == getattr(self, "_landscape", False):
            return False
        self._landscape = want
        try:
            if want:
                self._enter_landscape()
            else:
                self._exit_landscape()
        except Exception as exc:  # never let a layout tweak break playback
            print("PLAYER_LANDSCAPE_FAILED", repr(exc), file=__import__("sys").stderr, flush=True)
            self._landscape = False
        return False

    def _enter_landscape(self):
        column = self._phone_column
        split = self._landscape_split
        meta = self.meta_box
        for child in (self.cover_stage, self.meta_box, self.chapter_nav):
            if child.get_parent() is not None and child.get_parent() is not split:
                child.get_parent().remove(child)
            if child.get_parent() is None:
                split.append(child)
            child.set_visible(True)
        meta.set_visible(True)
        # secondary rows are not essential in landscape (they are the first
        # things to scroll); keep the seek + transport + chapter line.
        for widget in (self.mobile_quick, self.book_bar_row):
            try:
                widget.set_visible(False)
            except Exception:
                pass
        self.cover_stage.set_size_request(max(96, int(split.get_width() or 140) - 8), -1)
        self.main_area.set_child(split)
        GLib.idle_add(self._fit_landscape_cover)
        self._update_cover_height()

    def _fit_landscape_cover(self):
        if not self._landscape:
            return False
        try:
            h = self.main_area.get_height()
            if h > 0:
                self.cover_stage.set_size_request(max(96, int(h * 0.92)), -1)
        except Exception:
            pass
        return False

    def _exit_landscape(self):
        split = self._landscape_split
        self._restore_phone_order()
        self.main_area.set_child(self.scroller)
        self._update_cover_height()

    def _skip_seconds(self, ns):
        return int(round((ns or 0) / NS))

    def _refresh_skip_labels(self):
        """Keep the transport captions in sync with the configured skip sizes
        (they are user-configurable) without rebuilding the buttons."""
        back_s = self._skip_seconds(self.settings.skip_short_ns())
        fwd_s = self._skip_seconds(self.settings.skip_long_ns())
        if getattr(self, "back_label", None) is not None:
            self.back_label.set_text("−%d" % back_s)
            self.btn_back.set_tooltip_text("Rewind %d seconds" % back_s)
        if getattr(self, "fwd_label", None) is not None:
            self.fwd_label.set_text("+%d" % fwd_s)
            self.btn_fwd.set_tooltip_text("Fast-forward %d seconds" % fwd_s)

    def enter_layout(self, mode):
        self._layout = mode
        self._refresh_skip_labels()
        if mode == "desktop":
            for child, parent in ((self.cover_stage, self.meta_slot_phone),
                                  (self._desktop_meta, self.meta_slot_phone)):
                if child.get_parent() is parent:
                    parent.remove(child)
            if self.cover_stage.get_parent() is None:
                self.adapt_desktop.append(self.cover_stage)
            if self._desktop_meta.get_parent() is None:
                self.adapt_desktop.append(self._desktop_meta)
            self.adapt.set_child(self.adapt_desktop)
            self.cover_stage.set_size_request(300, 300)
            self.title_label.set_xalign(0)
            self.title_label.set_justify(Gtk.Justification.LEFT)
            self.author_label.set_xalign(0)
            self.progress_label.set_xalign(0)
            self.meta_box.set_valign(Gtk.Align.CENTER)
        else:
            for child, parent in ((self.cover_stage, self.adapt_desktop),
                                  (self._desktop_meta, self.adapt_desktop)):
                if child.get_parent() is parent:
                    parent.remove(child)
            if self.cover_stage.get_parent() is None:
                self.meta_slot_phone.prepend(self.cover_stage)
            if self._desktop_meta.get_parent() is None:
                self.meta_slot_phone.append(self._desktop_meta)
            self.adapt.set_child(self.adapt_phone)
            self.cover_stage.set_size_request(-1, 260)
            self.title_label.set_xalign(0.5)
            self.title_label.set_justify(Gtk.Justification.CENTER)
            self.author_label.set_xalign(0.5)
            self.progress_label.set_xalign(0.5)
        self._update_cover_height()

    def _update_cover_height(self):
        width = self.get_width() if self.get_width() > 0 else 360
        if self._layout == "desktop":
            self.cover_stage.set_size_request(300, 300)
        else:
            # Phone: a 3:4 portrait cover that never eats the transport;
            # 360 dp wide viewport -> ~205 dp cover, leaving room for the
            # title, chapter nav, seek and the pinned transport without scroll.
            h = max(120, min(252, int((width - 24) * 3 / 4)))
            self.cover_stage.set_size_request(-1, h)
        try:
            self.cover_stage.set_hexpand(True)
        except Exception:
            pass

    def bottom_bar(self):
        if self._bottom_bar is None:
            self._bottom_bar = W.hbox(10)
            self._bottom_bar.add_css_class("nbp-card")
            self._bottom_bar.set_margin_start(10)
            self._bottom_bar.set_margin_end(10)
            self._bottom_bar.set_margin_bottom(8)
            self.bottom_cover = W.Cover(size=48, css=("nbp-cover",))
            self._bottom_bar.append(self.bottom_cover)
            info = W.vbox(0, hexpand=True)
            self.bottom_title = W.text_label("No audiobook", ("nbp-book-title",),
                                             ellipsize=Pango.EllipsizeMode.END, max_lines=1)
            self.bottom_sub = W.text_label("", ("nbp-book-sub",), ellipsize=Pango.EllipsizeMode.END)
            info.append(self.bottom_title)
            info.append(self.bottom_sub)
            self._bottom_bar.append(info)
            grp = W.hbox(4)
            self.bottom_back10 = W.icon_button("media-seek-backward-symbolic", "Rewind 10s",
                                               lambda *a: self._nav(lambda: self.controller.seek_relative(-self.settings.skip_short_ns())))
            self.bottom_play = W.icon_button("media-playback-start-symbolic", "Play / Pause",
                                             lambda *a: self.controller.toggle())
            self.bottom_fwd10 = W.icon_button("media-seek-forward-symbolic", "Forward 10s",
                                              lambda *a: self._nav(lambda: self.controller.seek_relative(self.settings.skip_short_ns())))
            for b in (self.bottom_back10, self.bottom_play, self.bottom_fwd10):
                grp.append(b)
            self._bottom_bar.append(grp)
            self.bottom_open = W.icon_button("go-up-symbolic", "Open player",
                                             lambda *a: self.window.show_player())
            self._bottom_bar.append(self.bottom_open)
        return self._bottom_bar

    # ============================================================ book data
    def set_book(self, book, files, chapters):
        self.book = book
        self.files = files
        self.chapters = chapters
        self._cover_path = self._pick_cover(book)
        self._load_cover()
        self.title_label.set_text(book.display_title)
        narrator = f"Narrated by {book.narrator}" if book.narrator else ""
        author = book.author or ""
        self.author_label.set_text(" • ".join(x for x in (author, narrator) if x))
        self.bottom_title.set_text(book.display_title)
        self.bottom_sub.set_text(book.author or "")
        self.bottom_cover.set_cover(self._thumb())
        self.seek.set_range(max(1, self.controller.total_ns))
        self._update_info()
        self._update_chapter()
        self._update_seek_mode()
        self.refresh_play_button(self.controller.engine.state)
        self._update_mobile_quick()

    def _pick_cover(self, book):
        for c in (book.cover_file, book.cover_embedded_cache, book.cover_online_cache):
            if c and os.path.isfile(c):
                return c
        return None

    def _thumb(self, size=96):
        if self._cover_path:
            try:
                return self.app.artwork.thumbnail(self._cover_path, size)
            except Exception:
                return self._cover_path
        return None

    def _load_cover(self):
        try:
            if self._cover_path:
                self.cover_picture.set_filename(self._cover_path)
            else:
                from ..artwork import default_artwork_path
                self.cover_picture.set_filename(default_artwork_path())
        except GLib.Error:
            pass
        self.play_overlay.set_visible(False)

    def refresh_all(self):
        c = self.controller
        self.title_label.set_text(self.book.display_title if self.book else "Choose an audiobook")
        if not self.book:
            self.info_label.set_text("No audiobook open")
        self.refresh_play_button(c.engine.state)
        if self.book:
            self._update_info()
            self._update_chapter()
        self.on_progress(c.book_ns, c.total_ns, c.file_index, c.position_in_file)
        self._update_quick_states()

    # ============================================================ updates
    def _update_info(self):
        c = self.controller
        if not self.book or not self.files:
            return
        total = len(self.files)
        idx = c.file_index + 1
        ch = c.current_chapter()
        parts = [f"Read {idx} of {total} files"]
        if ch and ch.get("title"):
            parts.append(ch["title"])
        if self.book.narrator:
            parts.append(self.book.narrator)
        self.info_label.set_text(" • ".join(str(p) for p in parts if p))
        pct = c.percent
        self.percent_bar.set_fraction(max(0.0, min(1.0, pct / 100)))
        rem = c.remaining_ns
        actual = util.faster_remaining(rem, c.speed)
        speed = f" at {c.speed:g}x" if abs(c.speed - 1.0) > 0.001 else ""
        self.progress_label.set_text(
            f"{util.format_human(rem)} left{speed} • {util.format_human(actual)} listening")
        self.refresh_play_button(self.controller.engine.state)

    def _update_chapter(self):
        c = self.controller
        ch = c.current_chapter()
        if ch:
            title = ch.get("title") or f"Chapter {ch['ordinal'] + 1}"
            self.chapter_label.set_text(title)
        else:
            self.chapter_label.set_text("No chapter")
        self.seek.set_range(max(1, self._seek_total()))

    def _seek_total(self):
        c = self.controller
        mode = self._seek_mode
        if mode == "chapter":
            ch = c.current_chapter()
            if ch:
                return max(1, int(ch.get("duration_ns") or 0))
            return max(1, int(c.total_ns))
        if mode == "file":
            return max(1, int(c.durations[c.file_index] if c.durations else 0))
        return max(1, int(c.total_ns))

    def _seek_position_for(self):
        c = self.controller
        mode = self._seek_mode
        if mode == "chapter":
            ch = c.current_chapter()
            if ch:
                return c.book_ns - int(ch.get("book_start_ns") or 0)
            return c.book_ns
        if mode == "file":
            return c.position_in_file
        return c.book_ns

    def _set_seek_mode(self, key):
        self._seek_mode = key
        self.settings.set("playback", "seek_mode", key)
        self._mark_seek_mode()
        self._update_seek_mode()

    def _layout_mode_row(self, *_):
        width = self.mode_overlay.get_width()
        if width <= 0 or width == self._mode_width:
            return
        self._mode_width = width
        n = len(self.mode_buttons_order)
        seg = max(1, width // n)
        for i, (key, b) in enumerate(self.mode_buttons_order):
            b.set_size_request(seg - 4, 26)
            self.mode_fixed.move(b, i * seg + 2, 1)
        self.mode_fixed.set_size_request(width, 28)

    def _mark_seek_mode(self):
        for k, b in getattr(self, "mode_buttons_order", []):
            (b.add_css_class if k == self._seek_mode else b.remove_css_class)("active")

    def _update_seek_mode(self):
        self.seek.set_range(self._seek_total())
        self.on_progress(self.controller.book_ns, self.controller.total_ns,
                         self.controller.file_index, self.controller.position_in_file)

    def on_progress(self, book_ns, total_ns, file_index, in_file_ns):
        c = self.controller
        if self._drag_value is None:
            pos = self._seek_position_for()
            self.seek.set_position(pos)
        total = self._seek_total()
        pos = self._seek_position_for()
        remaining = max(0, total - pos)
        if self._seek_mode == "book":
            self.seek.mid.set_text("")
            self.seek.elapsed.set_text(util.format_clock(pos))
            self.seek.remaining.set_text(util.format_clock(remaining, remaining=True))
        elif self._seek_mode == "file":
            self.seek.mid.set_text(f"file {file_index + 1}/{len(self.files)}")
            self.seek.elapsed.set_text(util.format_clock(pos))
            self.seek.remaining.set_text(util.format_clock(remaining, remaining=True))
        else:
            ch = c.current_chapter()
            self.seek.mid.set_text(f"chapter {(ch['ordinal'] + 1) if ch else 0}/{len(self.chapters)}")
            self.seek.elapsed.set_text(util.format_clock(pos))
            self.seek.remaining.set_text(util.format_clock(remaining, remaining=True))
        if self.book:
            self._update_info_light()
            total = max(1, int(c.total_ns))
            pct = max(0.0, min(1.0, c.book_ns / total))
            rem_book = max(0, total - c.book_ns)
            self.book_left_label.set_text(f"{pct * 100:.0f}%  ·  {util.format_human(rem_book)} left")
            mode_name = dict(SEEK_MODES).get(self._seek_mode, "")
            self.summary_label.set_text(f"{mode_name.lower()}  ·  {c.speed:g}×")

    def _update_info_light(self):
        c = self.controller
        pct = c.percent
        self.percent_bar.set_fraction(max(0.0, min(1.0, pct / 100)))
        ch = c.current_chapter()
        if ch:
            self.chapter_label.set_text(ch.get("title") or f"Chapter {ch['ordinal'] + 1}")
        total = len(self.files)
        self.info_label.set_text(f"Read {c.file_index + 1} of {total} files")
        rem = c.remaining_ns
        actual = util.faster_remaining(rem, c.speed)
        speed = f" at {c.speed:g}x" if abs(c.speed - 1.0) > 0.001 else ""
        self.progress_label.set_text(
            f"{util.format_human(rem)} left{speed} • {util.format_human(actual)} listening")

    def on_state(self, state, detail):
        self.refresh_play_button(state)
        if state == eng_mod.BUFFERING:
            self.info_label.set_text(f"Buffering… {detail}" if detail else "Buffering…")

    def flash_play_overlay(self, on=True):
        """Show the 'tap the cover to play' affordance only when idle."""
        try:
            self.play_overlay.set_visible(bool(on) and self.book is not None)
        except Exception:
            pass

    def refresh_play_button(self, state):
        playing = state in (eng_mod.PLAYING, eng_mod.BUFFERING, eng_mod.SEEKING)
        icon = "media-playback-pause-symbolic" if playing else "media-playback-start-symbolic"
        self.play_button.set_icon_name(icon)
        if self._bottom_bar is not None:
            self.bottom_play.set_icon_name(icon)
        self.lock_play.set_icon_name(icon)
        self.play_overlay.set_icon_name(icon)
        self.play_overlay.set_visible(not playing and self.book is not None
                                      and self.settings.get("interface", "tap_cover_plays"))

    def show_interrupted(self, reason):
        self.info_label.set_text(f"Paused: {reason}")

    # ============================================================ actions
    def _nav(self, fn):
        if self._lock:
            self.window.toast("Controls are locked")
            return
        fn()

    def _cover_clicked(self, *a):
        if self._lock:
            self.window.toast("Controls are locked")
            return
        if self.settings.get("interface", "tap_cover_plays"):
            self.controller.toggle()
        else:
            self.fullscreen_cover()

    def fullscreen_cover(self):
        if not self._cover_path:
            return
        win = Adw.Window(transient_for=self.window, modal=True)
        win.set_title("Cover")
        pic = Gtk.Picture()
        pic.set_filename(self._cover_path)
        pic.set_can_shrink(True)
        pic.set_content_fit(Gtk.ContentFit.CONTAIN)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        hb = Adw.HeaderBar()
        box.append(hb)
        box.append(pic)
        win.set_content(box)
        pic.set_vexpand(True)
        win.set_default_size(600, 700)
        esc = Gtk.EventControllerKey()
        esc.connect("key-pressed", lambda c, k, *a: (win.close(), True)[1] if k == Gdk.KEY_Escape else False)
        win.add_controller(esc)
        win.present()

    def _seek_drag(self, value):
        self._drag_value = value
        total = self._seek_total()
        self.seek.elapsed.set_text(util.format_clock(value))
        self.seek.remaining.set_text(util.format_clock(max(0, total - value), remaining=True))

    def _seek_release(self, value):
        self._drag_value = None
        if self._lock:
            self.window.toast("Controls are locked")
            self._update_seek_mode()
            return
        c = self.controller
        if self._seek_mode == "book":
            c.seek_book(value)
        elif self._seek_mode == "file":
            c._seek_confirmed(c.file_index, value)
        else:
            ch = c.current_chapter()
            if ch:
                c.seek_book(int(ch.get("book_start_ns") or 0) + int(value))

    def _quick(self, key):
        if key == "sleep":
            self.window.show_sleep_dialog()
        elif key == "speed":
            self.window.dialogs.speed()
        elif key == "bookmarks":
            self.window.dialogs.bookmarks()
        elif key == "chapters":
            self.window.dialogs.chapters()
        elif key == "eq":
            self.window.dialogs.equalizer()
        elif key == "characters":
            self.window.dialogs.characters()
        elif key == "volume":
            self.window.dialogs.volume_boost()
        elif key == "lock":
            self.toggle_lock()
        elif key == "repeat":
            self.cycle_repeat()
        elif key == "history":
            self.window.dialogs.history()
        elif key == "notes":
            self.window.dialogs.notes()
        elif key == "subtitles":
            self.window.dialogs.subtitles()
        elif key == "output":
            self.window.dialogs.audio_output()
        elif key == "stats":
            self.window.dialogs.statistics()

    def _update_quick_states(self):
        self._update_mobile_quick()
        if not hasattr(self, "quick_buttons"):
            return
        if "sleep" in self.quick_buttons:
            remaining = self.controller.sleep_remaining()
            self.quick_buttons["sleep"].set_tooltip_text(
                f"Sleep timer: {util.format_human(remaining)}" if remaining else "Sleep timer")
        if "repeat" in self.quick_buttons:
            self.quick_buttons["repeat"].set_tooltip_text(
                f"Repeat: {self.controller.repeat_mode}")
        if "lock" in self.quick_buttons:
            btn = self.quick_buttons["lock"]
            (btn.add_css_class if self._lock else btn.remove_css_class)("active")

    def _update_mobile_quick(self):
        if not hasattr(self, "mobile_speed_btn"):
            return
        c = self.controller
        self.mobile_speed_btn.set_tooltip_text(f"Playback speed {c.speed:g}x")
        rem = c.sleep_remaining() if hasattr(c, "sleep_remaining") else 0
        self.mobile_sleep_btn.set_tooltip_text(
            f"Sleep timer: {util.format_human(rem)}" if rem else "Sleep timer")
        (self.mobile_sleep_btn.add_css_class if rem else self.mobile_sleep_btn.remove_css_class)("active")

    def cycle_repeat(self):
        order = ["off", "chapter", "book"]
        idx = order.index(self.controller.repeat_mode) if self.controller.repeat_mode in order else 0
        mode = order[(idx + 1) % len(order)]
        self.controller.set_repeat(mode)
        self.window.toast(f"Repeat: {mode}")
        self._update_quick_states()

    def add_bookmark_quick(self):
        c = self.controller
        if not c.book or not c.files:
            return
        anchor = c.current_bookmark_anchor()
        label = f"{c.current_chapter()['title'] if c.current_chapter() else 'Bookmark'} @ {util.format_clock(c.position_in_file)}"
        bid = self.repo.add_bookmark(c.book.id, label, None, anchor["file_index"],
                                     anchor["file_rel_path"], anchor["position_ns"],
                                     anchor["book_position_ns"], chapter=anchor["chapter"])
        self.window.toast("Bookmark added")
        c.repo.add_history(c.book.id, "bookmark", anchor["file_index"],
                           anchor["file_rel_path"], anchor["position_ns"],
                           anchor["book_position_ns"], "bookmark created")
        return bid

    # ============================================================ lock
    def toggle_lock(self):
        self._lock = not self._lock
        self.lock_host.set_visible(self._lock)
        self.lock_overlay.set_visible(self._lock)
        self.lock_hint.set_text("Seeking and chapter changes are disabled. "
                                "Play/pause stays available.")
        self._update_quick_states()
        self.window.toast("Controls locked" if self._lock else "Controls unlocked")

    def _unlock_pressed(self, *a):
        self._unlock_hold = GLib.timeout_add(1200, self._do_unlock)

    def _unlock_released(self, *a):
        if self._unlock_hold:
            GLib.source_remove(self._unlock_hold)
            self._unlock_hold = 0

    def _do_unlock(self):
        self._unlock_hold = 0
        self._lock = False
        self.lock_host.set_visible(False)
        self.lock_overlay.set_visible(False)
        self._update_quick_states()
        self.window.toast("Controls unlocked")
        return False

    # ============================================================ mini
    def toggle_mini(self):
        self._mini = not self._mini
        self.window.root_stack.set_visible_child_name("main")
        if self._mini:
            self.scroller.set_visible(False)
            self.mini_bar = self.bottom_bar()
            self.content.append(self.mini_bar)
        else:
            self.scroller.set_visible(True)
