"""Shared dialog helpers."""
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib  # noqa: E402

from . import widgets as W  # noqa: E402


def e(text):
    """Escape a title/subtitle for Adw rows that parse Pango markup."""
    return W.esc(text)


def window_dialog(parent, title, content, width=520, height=620, close_label=None):
    win = Adw.Window(transient_for=parent, modal=True)
    win.set_title(title)
    win.set_default_size(width, height)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    hb = Adw.HeaderBar()
    hb.set_title_widget(Adw.WindowTitle(title=e(title)))
    if close_label:
        btn = Gtk.Button(label=close_label)
        hb.pack_end(btn)
        btn.connect("clicked", lambda *a: win.close())
    box.append(hb)
    box.append(content)
    win.set_content(box)
    return win


def message(parent, heading, body="", accept_label=None, on_accept=None,
            destructive=False):
    dlg = Adw.MessageDialog(transient_for=parent, heading=heading, body=body)
    dlg.add_response("close", "Close")
    if accept_label:
        dlg.add_response("ok", accept_label)
        dlg.set_response_appearance("ok", Adw.ResponseAppearance.DESTRUCTIVE if destructive
                                    else Adw.ResponseAppearance.SUGGESTED)
    dlg.set_close_response("close")

    def on_resp(d, resp):
        if resp == "ok" and on_accept:
            on_accept()
    dlg.connect("response", on_resp)
    dlg.present()
    return dlg


def form_row(title, subtitle=None, widget=None):
    from html import escape
    row = Adw.ActionRow(title=escape(str(title or ""), quote=False))
    if subtitle:
        row.set_subtitle(escape(str(subtitle), quote=False))
    if widget is not None:
        row.add_suffix(widget)
        row.set_activatable_widget(widget)
    return row


def number_spin(value, low=0, high=100000, step=1, digits=0, suffix="", width=120):
    adj = Gtk.Adjustment(value=value, lower=low, upper=high, step_increment=step,
                         page_increment=step * 10)
    spin = Gtk.SpinButton(adjustment=adj, climb_rate=step, digits=digits)
    spin.set_numeric(True)
    if suffix:
        spin.set_property("width-chars", 8)
    spin.set_size_request(width, -1)
    return spin


def combo(options, active_key=None):
    keys = [k for k, _ in options]
    labels = [l for _, l in options]
    dd = Gtk.DropDown.new_from_strings(labels)
    if active_key in keys:
        dd.set_selected(keys.index(active_key))
    return dd, keys


def time_spin(ns, max_hours=99):
    """Time entry widget with separate h/m/s spin buttons; returns (widget, getter)."""
    total = max(0, int(ns or 0)) // 1_000_000_000
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    box = W.hbox(2)
    hs = number_spin(h, 0, max_hours, 1, 0, "h", 64)
    ms = number_spin(m, 0, 59, 1, 0, "m", 64)
    ss = number_spin(s, 0, 59, 1, 0, "s", 64)
    for w in (hs, ms, ss):
        box.append(w)
    def getter():
        return (int(hs.get_value()) * 3600 + int(ms.get_value()) * 60 + int(ss.get_value())) * 1_000_000_000
    return box, getter


def row_list():
    lb = Gtk.ListBox()
    lb.set_selection_mode(Gtk.SelectionMode.NONE)
    lb.add_css_class("boxed-list")
    return lb


def scrolled_list(lb):
    sw = Gtk.ScrolledWindow()
    sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    sw.set_vexpand(True)
    sw.set_child(lb)
    return sw


def toast(window, text):
    try:
        window.window.toast(text)
    except Exception:
        pass
