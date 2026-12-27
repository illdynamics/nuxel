"""Reusable GTK widgets and helpers."""
import os

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Adw, GLib, Pango  # noqa: E402
import html as _html  # noqa: E402


def esc(text):
    """Escape user text for Adw rows/buttons that parse Pango markup."""
    return _html.escape(str(text if text is not None else ""), quote=False)

from .. import util  # noqa: E402
from ..artwork import default_artwork_path  # noqa: E402


def friendly_duration(ns, remaining=False):
    if remaining:
        return util.format_clock(ns, remaining=True)
    return util.format_clock(ns)


def percent_label(percent):
    return f"{percent:.0f}%"


def remaining_label(ns, speed=1.0):
    return util.format_human(util.faster_remaining(max(0, ns), speed)) + " left"


def shrinkbar(bar):
    """Give a Gtk.ProgressBar no intrinsic minimum width (its text label is a
    152 dp minimum that would force the whole window wider than a phone)."""
    bar.set_show_text(False)
    bar.set_size_request(0, -1)
    bar.set_hexpand(True)
    for cls in ("nbp-progress", "nbp-accent-bar", "nbp-book-bar"):
        bar.add_css_class(cls)
    return bar


def icon_button(icon_name, tooltip, callback=None, css=()):
    btn = Gtk.Button()
    btn.set_icon_name(icon_name)
    btn.set_tooltip_text(tooltip)
    btn.set_focus_on_click(False)
    for c in css:
        btn.add_css_class(c)
    if callback:
        btn.connect("clicked", callback)
    return btn


def label_button(text, tooltip=None, callback=None, css=()):
    btn = Gtk.Button(label=text)
    if tooltip:
        btn.set_tooltip_text(tooltip)
    for c in css:
        btn.add_css_class(c)
    if callback:
        btn.connect("clicked", callback)
    return btn


def text_label(text, css=(), wrap=False, xalign=0.0, ellipsize=None, max_lines=0,
               halign=None, valign=None, hexpand=None, vexpand=None, margin_top=None,
               margin_bottom=None, margin_start=None, margin_end=None):
    lbl = Gtk.Label(label=text, xalign=xalign)
    if halign is not None:
        lbl.set_halign(halign)
    if valign is not None:
        lbl.set_valign(valign)
    if hexpand is not None:
        lbl.set_hexpand(hexpand)
    if vexpand is not None:
        lbl.set_vexpand(vexpand)
    if margin_top is not None:
        lbl.set_margin_top(margin_top)
    if margin_bottom is not None:
        lbl.set_margin_bottom(margin_bottom)
    if margin_start is not None:
        lbl.set_margin_start(margin_start)
    if margin_end is not None:
        lbl.set_margin_end(margin_end)
    if wrap:
        lbl.set_wrap(True)
        lbl.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        if max_lines:
            lbl.set_lines(max_lines)
            lbl.set_ellipsize(Pango.EllipsizeMode.END)
    elif ellipsize:
        lbl.set_ellipsize(ellipsize)
    for c in css:
        lbl.add_css_class(c)
    return lbl


def safe_label(text, css=(), **kw):
    """Text label that tolerates markup-unsafe characters."""
    return text_label(text, css, **kw)


def card(child, spacing=8):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)
    box.add_css_class("nbp-card")
    if child:
        box.append(child)
    return box


def hbox(spacing=6, **kw):
    return Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=spacing, **kw)


def vbox(spacing=6, **kw):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing, **kw)


class Cover(Adw.Bin):
    """Rounded cover with placeholder fallback and aspect-preserving paint."""

    def __init__(self, size=72, css=("nbp-cover",)):
        super().__init__()
        self._size = size
        self._path = None
        for c in css:
            self.add_css_class(c)
        self.picture = Gtk.Picture()
        self.picture.set_can_shrink(True)
        self.picture.set_content_fit(Gtk.ContentFit.CONTAIN)
        self.picture.set_size_request(size, size)
        self._placeholder_picture = Gtk.Picture()
        self._placeholder_picture.set_can_shrink(True)
        self._placeholder_picture.set_content_fit(Gtk.ContentFit.CONTAIN)
        self._placeholder_picture.set_size_request(size, size)
        try:
            _ph = default_artwork_path()
            if _ph:
                self._placeholder_picture.set_filename(_ph)
            else:
                raise OSError
        except Exception:
            icon = Gtk.Image.new_from_icon_name("audio-x-generic-symbolic")
            icon.set_pixel_size(max(24, int(size * 0.5)))
            self._placeholder_picture.set_paintable(icon.get_paintable())
        self.set_child(self.picture)
        self.set_size_request(size, size)
        self.set_valign(Gtk.Align.CENTER)
        self.set_halign(Gtk.Align.CENTER)
        self._show_placeholder()

    def _show_placeholder(self):
        self._path = None
        try:
            if self._placeholder_picture is not self.picture:
                self.set_child(self._placeholder_picture)
            return
        except Exception:
            pass
        icon = Gtk.Image.new_from_icon_name("audio-x-generic-symbolic")
        icon.set_pixel_size(max(24, int(self._size * 0.5)))
        self.picture.set_paintable(icon.get_paintable())

    def set_cover(self, path):
        if path and os.path.isfile(path):
            try:
                self.picture.set_filename(path)
                self._path = path
                if self.get_child() is not self.picture:
                    self.set_child(self.picture)
                return
            except GLib.Error:
                pass
        self._show_placeholder()

    def set_thumbnail_path(self, path):
        self.set_cover(path)


class BookRow(Gtk.Box):
    """One audiobook in the compact list: cover, title/sub, progress, status."""

    def __init__(self, book, cover_size=72, on_activate=None, on_menu=None, thumbnail=None):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        title_text = esc(book.display_title)
        sub_text = esc(" • ".join(x for x in (book.author, book.narrator) if x))
        self.add_css_class("nbp-book-row")
        self.book = book
        self.on_activate = on_activate
        self.on_menu = on_menu
        self.cover = Cover(size=cover_size)
        self.append(self.cover)
        info = vbox(2, hexpand=True)
        title_row = hbox(6)
        title = text_label(title_text, ("nbp-book-title",), ellipsize=Pango.EllipsizeMode.END,
                           max_lines=1, hexpand=True)
        # A long title must never become the list's minimum width.
        title.set_xalign(0.0)
        title.set_width_chars(1)
        title.set_max_width_chars(1)
        title_row.append(title)
        if book.favorite:
            star = Gtk.Image.new_from_icon_name("starred-symbolic")
            star.set_pixel_size(14)
            star.add_css_class("nbp-accent")
            title_row.append(star)
        info.append(title_row)
        if sub_text:
            sub = text_label(sub_text, ("nbp-book-sub",), ellipsize=Pango.EllipsizeMode.END,
                             max_lines=1, hexpand=True)
            sub.set_xalign(0.0)
            sub.set_width_chars(1)
            sub.set_max_width_chars(1)
            info.append(sub)
        bar = shrinkbar(Gtk.ProgressBar())
        bar.set_fraction(max(0.0, min(1.0, (book.percent or 0) / 100.0)))
        bar.set_margin_top(4)
        info.append(bar)
        meta = hbox(6)
        badge = Gtk.Label(label=percent_label(book.percent or 0))
        badge.add_css_class("nbp-badge")
        meta.append(badge)
        if book.status == "new" or (book.percent or 0) <= 0:
            meta.append(text_label("New", ("nbp-book-sub",)))
        elif book.play_finished or book.status == "finished":
            meta.append(text_label("Finished", ("nbp-book-sub", "nbp-accent")))
        else:
            rem = max(0, (book.total_duration_ns or 0) - (book.book_position_ns or 0))
            meta.append(text_label(remaining_label(rem), ("nbp-book-sub",)))
        info.append(meta)
        self.append(info)
        self.set_cursor_from_name("pointer")
        gesture = Gtk.GestureClick()
        gesture.set_button(1)
        gesture.connect("released", self._on_click)
        self.add_controller(gesture)
        if on_menu:
            right = Gtk.GestureClick()
            right.set_button(3)
            right.connect("pressed", self._on_right)
            self.add_controller(right)
            longpress = Gtk.GestureLongPress()
            longpress.connect("pressed", self._on_right)
            self.add_controller(longpress)
            self._menu_gestures = (right, longpress)

    def _on_click(self, gesture, n_press, x, y):
        if n_press == 2 and self.on_activate:
            self.on_activate(self.book)
        elif n_press == 1 and self.on_activate:
            self.on_activate(self.book)

    def _on_right(self, gesture, *args):
        if self.on_menu:
            self.on_menu(self.book, gesture, self)


class BookTile(Gtk.Box):
    """Large cover tile for the grid view."""

    def __init__(self, book, size=168, on_activate=None, on_menu=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.book = book
        self.on_activate = on_activate
        self.add_css_class("nbp-book-row")
        self.cover = Cover(size=size, css=("nbp-cover", "nbp-cover-large"))
        self.append(self.cover)
        self.append(text_label(esc(book.display_title), ("nbp-book-title",),
                               ellipsize=Pango.EllipsizeMode.END, max_lines=2,
                               xalign=0.5))
        if book.author:
            self.append(text_label(esc(book.author), ("nbp-book-sub",),
                                   ellipsize=Pango.EllipsizeMode.END, max_lines=1,
                                   xalign=0.5))
        bar = shrinkbar(Gtk.ProgressBar())
        bar.set_fraction(max(0.0, min(1.0, (book.percent or 0) / 100.0)))
        self.append(bar)
        gesture = Gtk.GestureClick()
        gesture.set_button(1)
        gesture.connect("released", lambda g, n, x, y: on_activate(book) if on_activate else None)
        self.add_controller(gesture)
        if on_menu:
            right = Gtk.GestureClick()
            right.set_button(3)
            right.connect("pressed", lambda g, *a: on_menu(book, g, self))
            self.add_controller(right)
            lp = Gtk.GestureLongPress()
            lp.connect("pressed", lambda g, *a: on_menu(book, g, self))
            self.add_controller(lp)
        self.set_cursor_from_name("pointer")
        self.set_size_request(size, -1)


class SeekScale(Gtk.Box):
    """A seek bar with optional chapter/bookmark markers and time labels."""

    def __init__(self, on_change=None, on_release=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.on_change = on_change
        self.on_release = on_release
        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 0.001)
        self.scale.set_draw_value(False)
        self.scale.set_hexpand(True)
        self.scale.add_css_class("nbp-seek-scale")
        self.scale.set_increments(0.001, 0.05)
        self._adjustment = self.scale.get_adjustment()
        self._scale_adj_handler = self._adjustment.connect("value-changed", self._on_value)
        self.append(self.scale)
        # Time labels are shaped to their text (never to their full length):
        # a wide "0:00:00 • chapter 12/27" line must not set the pane minimum
        # width on a 320 dp phone.
        self.times = hbox(0)
        self.elapsed = text_label("0:00", ("nbp-time",))
        self.mid = text_label("", ("nbp-time",), xalign=0.5, hexpand=True)
        self.remaining = text_label("0:00", ("nbp-time",), xalign=1.0)
        self.mid.set_width_chars(1)
        self.mid.set_max_width_chars(1)
        self.mid.set_ellipsize(Pango.EllipsizeMode.END)
        self.times.append(self.elapsed)
        self.times.append(self.mid)
        self.times.append(self.remaining)
        self.append(self.times)
        self._dragging = False
        drag = Gtk.GestureDrag()
        drag.connect("drag-begin", self._drag_begin)
        drag.connect("drag-end", self._drag_end)
        self.scale.add_controller(drag)

    def _drag_begin(self, *a):
        self._dragging = True

    def _drag_end(self, *a):
        self._dragging = False
        if self.on_release:
            self.on_release(self._adjustment.get_value())

    def _on_value(self, adj):
        if self._dragging and self.on_change:
            self.on_change(adj.get_value())

    def set_range(self, total_ns):
        self._adjustment.set_upper(max(1, int(total_ns)))

    def set_position(self, ns):
        if not self._dragging:
            self._adjustment.set_value(int(ns))


class StatusPill(Gtk.Label):
    def __init__(self, text=""):
        super().__init__(label=text)
        self.add_css_class("nbp-badge")
        self.set_visible(bool(text))

    def set_status(self, text):
        self.set_text(text)
        self.set_visible(bool(text))


def progress_ring(fraction, size=44):
    return Adw.Bin()  # placeholder replaced by ProgressRing below


class ProgressRing(Gtk.Overlay):
    def __init__(self, size=44):
        super().__init__()
        self.drawing = Gtk.DrawingArea()
        self.drawing.set_content_width(size)
        self.drawing.set_content_height(size)
        self._fraction = 0.0
        self.drawing.set_draw_func(self._draw)
        self.set_child(self.drawing)
        self.label = Gtk.Label(label="0%")
        self.label.add_css_class("nbp-book-sub")
        self.add_overlay(self.label)
        self.label.set_halign(Gtk.Align.CENTER)
        self.label.set_valign(Gtk.Align.CENTER)
        self.set_size_request(size, size)

    def _draw(self, area, cr, w, h, data):
        import math
        cx, cy, r = w / 2, h / 2, min(w, h) / 2 - 3
        cr.set_line_width(4)
        cr.set_source_rgba(1, 1, 1, 0.12)
        cr.arc(cx, cy, r, 0, 2 * math.pi)
        cr.stroke()
        cr.set_source_rgb(0x00 / 255, 0xDF / 255, 0xF7 / 255)
        cr.arc(cx, cy, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * max(0, min(1, self._fraction)))
        cr.stroke()

    def set_fraction(self, fraction):
        self._fraction = fraction
        self.label.set_text(f"{fraction * 100:.0f}%")
        self.drawing.queue_draw()


def scrolled(child, vexpand=True, hscrollbar=False):
    sw = Gtk.ScrolledWindow()
    sw.set_policy(Gtk.PolicyType.AUTOMATIC if hscrollbar else Gtk.PolicyType.NEVER,
                  Gtk.PolicyType.AUTOMATIC)
    sw.set_child(child)
    sw.set_vexpand(vexpand)
    return sw


def confirm(parent, heading, body, accept_label="Continue", destructive=False,
            on_accept=None):
    dlg = Adw.MessageDialog(transient_for=parent, heading=heading, body=body)
    dlg.add_response("cancel", "Cancel")
    dlg.add_response("ok", accept_label)
    if destructive:
        dlg.set_response_appearance("ok", Adw.ResponseAppearance.DESTRUCTIVE)
    else:
        dlg.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)
    dlg.set_default_response("cancel")
    dlg.set_close_response("cancel")

    def on_response(d, resp):
        if resp == "ok" and on_accept:
            on_accept()
    dlg.connect("response", on_response)
    dlg.present()


def toast_overlay(window):
    return getattr(window, "toast_overlay", None)
