"""Dialogs: equalizer/audio effects, volume boost, output device, subtitles,
statistics, diagnostics, shortcuts, first-run wizard and library roots."""
import json
import os
import subprocess
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Pango, Gdk  # noqa: E402
from html import escape as esc  # noqa: E402

from . import widgets as W  # noqa: E402
from .dialog_helpers import (window_dialog, message, form_row, number_spin,  # noqa: E402
                             combo, row_list, scrolled_list, toast)
from .. import util, subtitles as subs, stats as stats_mod  # noqa: E402
from ..engine import EQ_PRESETS, EQ_FREQS  # noqa: E402
from ..scanner import discover, ScanOptions  # noqa: E402

NS = 1_000_000_000


# --------------------------------------------------------------- equalizer
def equalizer(window):
    app = window.app
    audio = window.settings.get("audio")
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    enable = Gtk.Switch()
    enable.set_active(audio.get("eq_enabled", False))
    row = Adw.ActionRow(title="Equalizer", subtitle="Multiband, 32 Hz – 16 kHz")
    row.add_suffix(enable)
    row.set_activatable_widget(enable)
    box.append(row)
    presets = list(EQ_PRESETS.keys()) + list((audio.get("custom_presets") or {}).keys())
    dd, keys = combo([(k, k.title()) for k in presets], audio.get("eq_preset", "flat"))
    box.append(form_row("Preset", widget=dd))
    scales = []
    for i, f in enumerate(EQ_FREQS):
        s = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, -24, 24, 0.5)
        s.set_value(float((audio.get("eq_bands") or [0] * 10)[i]))
        s.set_draw_value(True)
        label = f"{f} Hz" if f < 1000 else f"{f // 1000} kHz"
        s.set_tooltip_text(label)
        scales.append(s)
        box.append(form_row(label, widget=s))
    preamp = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, -24, 12, 0.5)
    preamp.set_value(float(audio.get("eq_preamp_db") or 0))
    preamp.set_draw_value(True)
    box.append(form_row("Preamp (dB)", widget=preamp))
    extra = row_list()
    comp = Gtk.Switch(); comp.set_active(audio.get("compressor", False))
    extra.append(_switch_row("Dynamic range compression", "Even out quiet and loud parts", comp))
    limiter = Gtk.Switch(); limiter.set_active(audio.get("limiter", True))
    extra.append(_switch_row("Peak limiter", "Prevent clipping when boosted", limiter))
    normalize = Gtk.Switch(); normalize.set_active(audio.get("normalize", False))
    extra.append(_switch_row("Loudness normalization", "Aim for consistent level", normalize))
    mono = Gtk.Switch(); mono.set_active(audio.get("mono", False))
    extra.append(_switch_row("Mono output", "Mix both channels together", mono))
    box.append(extra)
    hp = number_spin(audio.get("highpass_hz") or 0, 0, 400, 5, 0, "", 100)
    lp = number_spin(audio.get("lowpass_hz") or 0, 0, 20000, 100, 0, "", 110)
    hp.set_tooltip_text("High-pass cutoff (0 = off)")
    lp.set_tooltip_text("Low-pass cutoff (0 = off)")
    flt = row_list()
    flt.append(_switch_row("Low-frequency rumble filter (Hz)", "Remove hum and rumble", hp))
    flt.append(_switch_row("High-frequency hiss filter (Hz)", "Reduce tape hiss", lp))
    box.append(flt)
    save_row = W.hbox(6)
    preset_name = Gtk.Entry()
    preset_name.set_placeholder_text("Custom preset name")
    save_preset = Gtk.Button(label="Save as preset")
    save_row.append(preset_name)
    save_row.append(save_preset)
    box.append(W.text_label("Custom presets", ("nbp-section-title",)))
    box.append(save_row)
    sw = Gtk.ScrolledWindow()
    sw.set_child(box)
    sw.set_vexpand(True)
    win = window_dialog(window, "Audio & equalizer", sw, 560, 760)
    win.present()

    def apply(*a):
        bands = [s.get_value() for s in scales]
        custom = dict(window.settings.get("audio", "custom_presets") or {})
        window.settings.update("audio", {
            "eq_enabled": enable.get_active(),
            "eq_preset": keys[dd.get_selected()],
            "eq_bands": bands,
            "eq_preamp_db": preamp.get_value(),
            "compressor": comp.get_active(),
            "limiter": limiter.get_active(),
            "normalize": normalize.get_active(),
            "mono": mono.get_active(),
            "highpass_hz": int(hp.get_value()),
            "lowpass_hz": int(lp.get_value()),
            "custom_presets": custom,
        })
        app.reload_audio()
        if window.controller.book:
            window.repo.set_book_setting(window.controller.book.id, "audio",
                                         window.settings.get("audio"))

    def on_preset(*a):
        key = keys[dd.get_selected()]
        bands = EQ_PRESETS.get(key) or (window.settings.get("audio", "custom_presets") or {}).get(key)
        if bands:
            for s, v in zip(scales, bands):
                s.set_value(float(v))
        apply()

    def save_custom(*a):
        name = preset_name.get_text().strip()
        if not name:
            toast(window, "Enter a preset name")
            return
        custom = dict(window.settings.get("audio", "custom_presets") or {})
        custom[name] = [s.get_value() for s in scales]
        window.settings.update("audio", {"custom_presets": custom})
        toast(window, f"Saved preset “{name}”")

    enable.connect("notify::active", apply)
    dd.connect("notify::selected", on_preset)
    preamp.connect("value-changed", lambda *a: apply())
    for s in scales:
        s.connect("value-changed", lambda *a: apply())
    for sw_ in (comp, limiter, normalize, mono):
        sw_.connect("notify::active", apply)
    hp.connect("value-changed", lambda *a: apply())
    lp.connect("value-changed", lambda *a: apply())
    save_preset.connect("clicked", save_custom)


def _switch_row(title, subtitle, switch):
    row = Adw.ActionRow(title=esc(title or ""))
    if subtitle:
        row.set_subtitle(esc(subtitle))
    row.add_suffix(switch)
    row.set_activatable_widget(switch)
    return row


# ------------------------------------------------------------ volume boost
def volume_boost(window):
    audio = window.settings.get("audio")
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    box.set_margin_start(16)
    box.set_margin_end(16)
    box.set_margin_top(12)
    vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 200, 5)
    vol.set_value(float(audio.get("volume", 0.85)) * 100)
    vol.set_draw_value(True)
    vol.set_format_value_func(lambda s, v: f"{int(v)}%")
    box.append(W.text_label("Volume", ("nbp-section-title",)))
    box.append(vol)
    boost = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 24, 1)
    pre = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, -12, 12, 1)
    boost.set_value(float(audio.get("boost_db") or 0))
    pre.set_value(float(audio.get("preamp_db") or 0))
    for s in (boost, pre):
        s.set_draw_value(True)
        s.set_format_value_func(lambda sc, v: f"{v:+g} dB")
    box.append(W.text_label("Volume boost", ("nbp-section-title",)))
    box.append(boost)
    box.append(W.text_label("Preamp", ("nbp-section-title",)))
    box.append(pre)
    lim = Gtk.Switch(); lim.set_active(audio.get("limiter", True))
    box.append(_switch_row("Peak limiter", "Prevent clipping (recommended)", lim))
    pan = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, -100, 100, 5)
    pan.set_draw_value(True)
    pan.set_value(float(audio.get("pan", 0.0)) * 100)
    pan.set_format_value_func(lambda s, v: "center" if abs(v) < 1 else ("left" if v < 0 else "right"))
    box.append(W.text_label("Balance", ("nbp-section-title",)))
    box.append(pan)
    warn = W.text_label("Boost above 0 dB is applied before a peak limiter. Loud audiobooks "
                        "may still sound louder with distortion if pushed far.", ("nbp-muted",), wrap=True)
    box.append(warn)
    win = window_dialog(window, "Volume & boost", box, 460, 560)
    win.present()

    def changed(*a):
        window.settings.update("audio", {
            "volume": vol.get_value() / 100.0,
            "boost_db": boost.get_value(),
            "preamp_db": pre.get_value(),
            "limiter": lim.get_active(),
            "pan": pan.get_value() / 100.0,
        })
        window.controller.set_audio_settings(window.app._audio_settings())
        if window.controller.book:
            window.repo.set_book_setting(window.controller.book.id, "audio",
                                         window.settings.get("audio"))
    for w in (vol, boost, pre, pan):
        w.connect("value-changed", changed)
    lim.connect("notify::active", changed)


# ------------------------------------------------------------- output device
def audio_output(window):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    default_label = W.text_label("Loading audio devices…", ("nbp-muted",))
    box.append(default_label)
    lb = row_list()
    box.append(scrolled_list(lb))
    footer = W.hbox(6)
    refresh = Gtk.Button(label="Refresh")
    follow = Gtk.Switch()
    follow.set_active(window.settings.get("audio", "follow_default_output", True))
    footer.append(refresh)
    footer.append(W.text_label("Follow system default", ("nbp-muted",), hexpand=True))
    footer.append(follow)
    box.append(footer)
    win = window_dialog(window, "Audio output", box, 520, 600)
    win.present()

    def render():
        while lb.get_first_child():
            lb.remove(lb.get_first_child())
        try:
            out = subprocess.run(["pactl", "list", "short", "sinks"], capture_output=True,
                                 text=True, timeout=6).stdout
        except (OSError, subprocess.SubprocessError):
            out = ""
        try:
            info = subprocess.run(["pactl", "info"], capture_output=True, text=True,
                                  timeout=6).stdout
        except (OSError, subprocess.SubprocessError):
            info = ""
        for line in info.splitlines():
            if line.startswith("Default Sink:"):
                default_label.set_text("System default: " + line.split(":", 1)[1].strip())
        current = window.settings.get("audio", "output_device") or ""
        group = None
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            name, desc = parts[1], parts[1]
            if len(parts) > 2:
                desc = parts[1]
            b = Gtk.ToggleButton(label=parts[1])
            b.set_active(current == f"pulse:{parts[1]}")
            if group is None:
                group = b
            else:
                b.set_group(group)
            b.connect("toggled", lambda btn, n=parts[1]: _set_device(window, f"pulse:{n}")
                      if btn.get_active() else None)
            row = Adw.ActionRow(title=parts[1])
            row.add_suffix(b)
            lb.append(row)
        if not out.strip():
            lb.append(Adw.ActionRow(title="No PulseAudio/PipeWire devices found",
                                    subtitle="Is the audio session running?"))
    refresh.connect("clicked", lambda *a: render())
    follow.connect("notify::active", lambda *a: window.settings.set(
        "audio", "follow_default_output", follow.get_active(),
        save=True) or window.settings.set("audio", "output_device", "" if follow.get_active() else window.settings.get("audio", "output_device")))
    render()


def _set_device(window, device):
    window.settings.set("audio", "output_device", device)
    window.settings.set("audio", "follow_default_output", False)
    window.controller.set_audio_settings(window.app._audio_settings())
    toast(window, "Audio output changed")


# ------------------------------------------------------------------ subtitles
def subtitles(window):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    toolbar = W.hbox(6)
    toolbar.set_margin_start(12)
    toolbar.set_margin_end(12)
    pick = Gtk.Button(label="Choose subtitle file…")
    auto = Gtk.Button(label="Auto match")
    toolbar.append(pick)
    toolbar.append(auto)
    box.append(toolbar)
    offset_row = W.hbox(6)
    offset_row.set_margin_start(12)
    offset_row.set_margin_end(12)
    off = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, -30, 30, 0.25)
    off.set_draw_value(True)
    off.set_format_value_func(lambda s, v: f"{v:+.2f}s")
    offset_row.append(W.text_label("Timing offset", ("nbp-muted",)))
    offset_row.append(off)
    box.append(offset_row)
    view = Gtk.TextView()
    view.set_editable(False)
    view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    view.add_css_class("nbp-book-sub")
    sw = Gtk.ScrolledWindow()
    sw.set_vexpand(True)
    sw.set_child(view)
    sw.set_margin_start(12)
    sw.set_margin_end(12)
    sw.set_margin_bottom(12)
    box.append(sw)
    win = window_dialog(window, f"Subtitles — {window.controller.book.display_title if window.controller.book else ''}",
                        box, 600, 700)
    win.present()
    state = {"track": None}

    def load_track(path):
        track = subs.load_track(path)
        if not track:
            toast(window, "Subtitle file is empty or unsupported")
            return
        state["track"] = track
        window.controller.current_subtitle = track
        update_view()

    def update_view():
        track = state["track"]
        if not track:
            return
        pos = window.controller.book_ns
        text = []
        for cue in track.cues[:400]:
            mark = "▶ " if cue.start_ns <= pos and (cue.end_ns == 0 or pos <= cue.end_ns) else "  "
            text.append(f"{mark}{util.format_clock(cue.start_ns)}  {cue.text}")
        view.get_buffer().set_text("\n".join(text))

    def pick_file():
        chooser = Gtk.FileChooserNative.new("Open subtitle file", window,
                                            Gtk.FileChooserAction.OPEN, "Open", "Cancel")
        filt = Gtk.FileFilter()
        filt.set_name("Subtitles / transcripts")
        for ext in ("srt", "vtt", "lrc", "txt", "sub"):
            filt.add_suffix(ext)
        chooser.add_filter(filt)
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                load_track(c.get_file().get_path())
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def auto_match():
        book = window.controller.book
        if not book or not book.folder_path:
            return
        cur = window.controller.current_file()
        cands = subs.find_candidates(book.folder_path, cur.rel_path if cur else "")
        if not cands:
            toast(window, "No subtitle files found in the audiobook folder")
            return
        load_track(cands[0])

    off.connect("value-changed", lambda s: (state["track"] and setattr(
        state["track"], "offset_ns", int(s.get_value() * NS)), update_view()))
    pick.connect("clicked", lambda *a: pick_file())
    auto.connect("clicked", lambda *a: auto_match())
    auto_match()


# ----------------------------------------------------------------- statistics
def statistics(window, book=None):
    repo = window.repo
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    scope = Gtk.CheckButton(label="This audiobook only")
    scope.set_active(book is not None)
    box.append(scope)
    cards = Gtk.Grid(column_spacing=8, row_spacing=8)
    cards.set_column_homogeneous(True)
    box.append(cards)
    charts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.append(charts)
    footer = W.hbox(6)
    export_json = Gtk.Button(label="Export JSON")
    export_csv = Gtk.Button(label="Export CSV")
    clear = Gtk.Button(label="Clear statistics…")
    footer.append(export_json)
    footer.append(export_csv)
    footer.append(clear)
    box.append(footer)
    sw = Gtk.ScrolledWindow()
    sw.set_child(box)
    sw.set_vexpand(True)
    win = window_dialog(window, "Listening statistics", sw, 640, 740)
    win.present()
    now = util.now_ns()
    bid = book.id if book else None

    def render():
        while cards.get_first_child():
            cards.remove(cards.get_first_child())
        while charts.get_first_child():
            charts.remove(charts.get_first_child())
        use_book = bid if scope.get_active() else None
        daily = repo.daily_since("0000-00-00", use_book)
        t = stats_mod.totals(daily, now)
        sessions = repo.sessions_since(0, use_book)
        summary = stats_mod.summarize_sessions(sessions)
        books = [repo.book(bid)] if use_book else repo.books()
        books = [b for b in books if b]
        completion = stats_mod.completion_buckets(books)
        streak = stats_mod.streak_days({r["day"] for r in daily}, util.date_key(now))
        values = [
            ("Today", util.format_human(_today_ns(daily))),
            ("This week", util.format_human(t["week"])),
            ("This month", util.format_human(t["month"])),
            ("This year", util.format_human(t["year"])),
            ("Total listening", util.format_human(t["total"])),
            ("Sessions", str(summary["sessions"])),
            ("Avg session", util.format_human(summary["average_session_ns"])),
            ("Avg speed", f"{summary['average_speed']:.2f}x"),
            ("Longest session", util.format_human(summary["longest_session_ns"])),
            ("Books started", str(sum(1 for b in books if (b.percent or 0) > 0))),
            ("Books finished", str(completion["finished"])),
            ("Streak (days)", str(streak)),
            ("Library remaining", util.format_human(stats_mod.remaining_library_ns(books))),
        ]
        for i, (label, value) in enumerate(values):
            card = W.vbox(0)
            card.add_css_class("nbp-card")
            card.append(W.text_label(value, ("nbp-stat-big", "nbp-accent")))
            card.append(W.text_label(label, ("nbp-muted",)))
            cards.attach(card, i % 3, i // 3, 1, 1)
        # simple bar chart of last 14 days
        chart = Gtk.DrawingArea()
        chart.set_content_height(140)
        chart.set_hexpand(True)
        chart.add_css_class("nbp-chart-bars")
        daily_map = {r["day"]: int(r["elapsed_ns"] or 0) for r in daily}
        days = []
        import datetime
        today = datetime.date.today()
        for i in range(13, -1, -1):
            d = (today - datetime.timedelta(days=i)).isoformat()
            days.append((d, daily_map.get(d, 0)))
        maxv = max([v for _, v in days] + [1])
        def draw(area, cr, w, h, data=None):
            cr.set_source_rgb(0.05, 0.09, 0.11)
            cr.paint()
            bw = w / len(days)
            for idx, (d, v) in enumerate(days):
                bh = (v / maxv) * (h - 20)
                cr.set_source_rgb(0, 0.87, 0.97)
                cr.rectangle(idx * bw + 3, h - bh - 4, bw - 6, bh)
                cr.fill()
        chart.set_draw_func(draw)
        charts.append(W.text_label("Last 14 days (actual listening)", ("nbp-section-title",)))
        charts.append(chart)
        authors = stats_mod.top_authors(books)
        if authors:
            charts.append(W.text_label("Most listened authors", ("nbp-section-title",)))
            for a in authors[:6]:
                charts.append(form_row(a["author"], f"{a['books']} books • "
                                          f"{util.format_human(a['listened_ns'])}"))
        rows = repo.sessions_since(0, use_book)[-200:]
        charts.append(W.text_label("Recent sessions", ("nbp-section-title",)))
        for s in reversed(rows[-30:]):
            b = repo.book(s["book_id"])
            charts.append(form_row(f"{util.date_key(s['started_ns'])} — {(b.display_title if b else 'Book')}",
                                   f"{util.format_human(s['elapsed_ns'])} listening • "
                                   f"{util.format_human(s['content_ns'])} content"))

    def export(kind):
        chooser = Gtk.FileChooserNative.new("Export statistics", window,
                                            Gtk.FileChooserAction.SAVE, "Export", "Cancel")
        chooser.set_current_name("nuxel-bookplayer-statistics." + kind)
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                path = c.get_file().get_path()
                if path:
                    rows = [dict(s) for s in repo.sessions_since(0, bid if scope.get_active() else None)]
                    if kind == "csv":
                        import csv
                        with open(path, "w", newline="", encoding="utf-8") as fh:
                            w = csv.writer(fh)
                            w.writerow(["started", "ended", "elapsed_ns", "content_ns", "book_id"])
                            for s in rows:
                                w.writerow([s.get("started_ns"), s.get("ended_ns"),
                                            s.get("elapsed_ns"), s.get("content_ns"), s.get("book_id")])
                    else:
                        Path(path).write_text(json.dumps(rows, indent=2), encoding="utf-8")
                    toast(window, "Statistics exported")
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def clear_all():
        def do():
            repo.clear_statistics()
            render()
        message(window.window, "Clear listening statistics?",
                "Sessions and daily totals are removed. Progress and bookmarks stay.",
                accept_label="Clear", destructive=True, on_accept=do)

    scope.connect("toggled", lambda *a: render())
    export_json.connect("clicked", lambda *a: export("json"))
    export_csv.connect("clicked", lambda *a: export("csv"))
    clear.connect("clicked", lambda *a: clear_all())
    render()


def _today_ns(daily):
    day = util.date_key(util.now_ns())
    return sum(int(r["elapsed_ns"] or 0) for r in daily if r["day"] == day)


# ---------------------------------------------------------------- diagnostics
def diagnostics(window):
    from ..cli import diagnostics_text
    text = diagnostics_text()
    view = Gtk.TextView()
    view.set_editable(False)
    view.set_monospace(True)
    view.get_buffer().set_text(text)
    sw = Gtk.ScrolledWindow()
    sw.set_vexpand(True)
    sw.set_child(view)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    box.append(sw)
    bar = W.hbox(6)
    bar.set_margin_start(10)
    bar.set_margin_end(10)
    bar.set_margin_bottom(10)
    copy = Gtk.Button(label="Copy")
    save = Gtk.Button(label="Save report…")
    rescan = Gtk.Button(label="Rescan library")
    check = Gtk.Button(label="Check database")
    bar.append(copy)
    bar.append(save)
    bar.append(rescan)
    bar.append(check)
    box.append(bar)
    win = window_dialog(window, "Diagnostics", box, 720, 760)
    win.present()
    copy.connect("clicked", lambda *a: (window.get_clipboard().set(text), toast(window, "Copied")))
    def do_save():
        chooser = Gtk.FileChooserNative.new("Save diagnostic report", window,
                                            Gtk.FileChooserAction.SAVE, "Save", "Cancel")
        chooser.set_current_name("nuxel-bookplayer-diagnostics.json")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                path = c.get_file().get_path()
                if path:
                    Path(path).write_text(text, encoding="utf-8")
                    toast(window, "Report saved")
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()
    save.connect("clicked", lambda *a: do_save())
    rescan.connect("clicked", lambda *a: (window.start_scan(), win.close()))
    check.connect("clicked", lambda *a: toast(
        window, "Database: " + ", ".join(window.app.db.integrity())))


# ----------------------------------------------------------------- shortcuts
SHORTCUTS = [
    ("Space", "Play / Pause"),
    ("Left / Right", "Rewind / forward by the short skip"),
    ("Shift + Left / Right", "Rewind / forward by the long skip"),
    ("Ctrl + Left / Right", "Previous / next chapter"),
    ("Ctrl + B", "Create a bookmark"),
    ("Ctrl + F", "Search the library"),
    ("Ctrl + O", "Open an audiobook"),
    ("Ctrl + R", "Refresh the library"),
    ("Ctrl + Comma", "Open preferences"),
    ("Ctrl + Q", "Quit"),
    ("Escape", "Close dialog / return from fullscreen"),
]


def shortcuts(window):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    rows = row_list()
    for key, desc in SHORTCUTS:
        rows.append(form_row(desc, key))
    box.append(scrolled_list(rows))
    win = window_dialog(window, "Keyboard shortcuts", box, 480, 560)
    win.present()


# ------------------------------------------------------------ first-run wizard
def first_run_wizard(window):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    box.set_margin_start(20)
    box.set_margin_end(20)
    box.set_margin_top(16)
    box.set_margin_bottom(16)
    box.append(W.text_label("Welcome to Nuxel Book Player", ("title-1",)))
    box.append(W.text_label(
        "Select one or more folders that contain your audiobooks. Each audiobook "
        "should be in its own folder (like Smart AudioBook Player). Nuxel Book "
        "Player never changes, renames or deletes your audio files.",
        ("nbp-muted",), wrap=True))
    chosen = Gtk.ListBox()
    chosen.add_css_class("boxed-list")
    box.append(W.text_label("Folders", ("nbp-section-title",)))
    box.append(scrolled_list(chosen))
    paths = []

    def render():
        while chosen.get_first_child():
            chosen.remove(chosen.get_first_child())
        if not paths:
            chosen.append(Adw.ActionRow(title="No folders selected yet"))
        for p in paths:
            try:
                count = len(discover(p).books)
            except ValueError:
                count = 0
            chosen.append(form_row(p, f"{count} audiobook(s) detected"))
    add = Gtk.Button(label="Add folder…")
    add.add_css_class("pill")
    finish = Gtk.Button(label="Finish setup")
    finish.add_css_class("suggested-action")
    finish.add_css_class("pill")
    row = W.hbox(6)
    row.append(add)
    row.append(finish)
    box.append(row)
    win = window_dialog(window, "Set up your library", box, 560, 560)
    win.present()

    def pick():
        chooser = Gtk.FileChooserNative.new("Add audiobook folder", window,
                                            Gtk.FileChooserAction.SELECT_FOLDER, "Add", "Cancel")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                p = c.get_file().get_path()
                if p:
                    paths.append(p)
                    render()
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def done():
        for p in paths:
            window.repo.add_root(p)
        win.close()
        if paths:
            window.start_scan()
    add.connect("clicked", lambda *a: pick())
    finish.connect("clicked", lambda *a: done())
    render()


# --------------------------------------------------------------------- roots
def roots(window):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    lb = row_list()
    box.append(scrolled_list(lb))
    bar = W.hbox(6)
    add = Gtk.Button(label="Add folder…")
    excl = Gtk.Button(label="Excluded paths…")
    bar.append(add)
    bar.append(excl)
    box.append(bar)
    win = window_dialog(window, "Library roots", box, 600, 640)
    win.present()

    def render():
        while lb.get_first_child():
            lb.remove(lb.get_first_child())
        for r in window.repo.roots():
            sw = Gtk.Switch()
            sw.set_active(bool(r["enabled"]))
            sw.connect("notify::active", lambda w, rid=r["id"]:
                       window.repo.set_root_enabled(rid, w.get_active()))
            hidden = Gtk.Switch()
            hidden.set_active(bool(r["hidden"]))
            hidden.set_tooltip_text("Scan hidden directories in this root")
            hidden.connect("notify::active", lambda w, rid=r["id"]:
                           window.app.db.execute("UPDATE library_roots SET hidden=? WHERE id=?",
                                                 (int(w.get_active()), rid)))
            grp, keys = combo([("auto", "Auto"), ("author", "Author grouping")], r["grouping"])
            grp.connect("notify::selected", lambda d, rid=r["id"]:
                        window.repo.db.execute("UPDATE library_roots SET grouping=? WHERE id=?",
                                               (keys[d.get_selected()], rid)))
            remove = Gtk.Button(icon_name="user-trash-symbolic")
            remove.add_css_class("flat")
            remove.connect("clicked", lambda *a, rid=r["id"]: (window.repo.remove_root(rid), render()))
            row = Adw.ExpanderRow(title=r["path"], subtitle=f"{'enabled' if r['enabled'] else 'disabled'}")
            row.add_suffix(sw)
            row.add_suffix(remove)
            inner = row_list()
            inner.append(_switch_row("Include hidden folders", None, hidden))
            inner.append(form_row("Grouping", widget=grp))
            row.add_row(inner)
            lb.append(row)
        if not lb.get_first_child():
            lb.append(Adw.ActionRow(title=esc("No library roots"),  subtitle=esc("Add a folder to start.")))

    def add_root():
        chooser = Gtk.FileChooserNative.new("Add library root", window,
                                            Gtk.FileChooserAction.SELECT_FOLDER, "Add", "Cancel")
        def resp(c, r):
            if r == Gtk.ResponseType.ACCEPT:
                p = c.get_file().get_path()
                if p:
                    window.repo.add_root(p)
                    render()
                    window.start_scan()
            c.destroy()
        chooser.connect("response", resp)
        chooser.show()

    def exclusions():
        _exclusions(window)

    add.connect("clicked", lambda *a: add_root())
    excl.connect("clicked", lambda *a: exclusions())
    render()


def _exclusions(window):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.set_margin_start(14)
    box.set_margin_end(14)
    box.set_margin_top(10)
    lb = row_list()
    box.append(scrolled_list(lb))
    entry = Gtk.Entry()
    entry.set_placeholder_text("Path, glob:pattern or re:regex")
    add = Gtk.Button(label="Add exclusion")
    row = W.hbox(6)
    row.append(entry)
    row.append(add)
    box.append(W.text_label("Folders matching these rules are never scanned.", ("nbp-muted",), wrap=True))
    box.append(row)
    win = window_dialog(window, "Excluded paths", box, 540, 560)
    win.present()

    def render():
        while lb.get_first_child():
            lb.remove(lb.get_first_child())
        for e in window.repo.exclusions():
            r = Adw.ActionRow(title=esc(e["pattern"]),  subtitle=esc(e["kind"]))
            b = Gtk.Button(icon_name="list-remove-symbolic")
            b.add_css_class("flat")
            b.connect("clicked", lambda *a, eid=e["id"]: (window.repo.remove_exclusion(eid), render()))
            r.add_suffix(b)
            lb.append(r)
    def do_add():
        pat = entry.get_text().strip()
        if pat:
            kind = "subtree" if not pat.startswith(("glob:", "re:")) else pat.split(":", 1)[0]
            window.repo.add_exclusion(pat, kind)
            entry.set_text("")
            render()
    add.connect("clicked", lambda *a: do_add())
    entry.connect("activate", lambda *a: do_add())
    render()
