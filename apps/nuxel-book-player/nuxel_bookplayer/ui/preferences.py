"""Preferences window: every setting category from the specification, wired to
real behaviour in the settings store."""
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Gio  # noqa: E402

from . import widgets as W  # noqa: E402
from .dialog_helpers import form_row, number_spin, combo, toast, message, e  # noqa: E402
from .. import APP_VERSION, util  # noqa: E402
from .. import converter  # noqa: E402

PRESET_COLORS = ["#00DFF7", "#7CF6C4", "#A78BFA", "#FFB86B", "#FF5D6C", "#5AA9FF"]


def _switch(value, callback):
    sw = Gtk.Switch()
    sw.set_active(bool(value))
    sw.connect("notify::active", lambda s: callback(s.get_active()))
    sw.set_valign(Gtk.Align.CENTER)
    return sw


class PreferencesWindow(Adw.PreferencesWindow):
    def __init__(self, window):
        super().__init__(transient_for=window, modal=False)
        self.window = window
        self.settings = window.settings
        self.repo = window.repo
        self.set_title("Preferences")
        self.set_default_size(620, 820)
        self.set_search_enabled(True)
        self._build()
        self.connect("close-request", lambda *a: self._on_close())

    # ------------------------------------------------------------------ build
    def _build(self):
        self._general()
        self._library()
        self._playback()
        self._audio()
        self._sleep()
        self._interface()
        self._integration()
        self._privacy()
        self._troubleshooting()
        self._about()

    def _page(self, title, icon):
        page = Adw.PreferencesPage(title=e(title), icon_name=icon)
        self.add(page)
        return page

    def _group(self, page, title, description=None):
        group = Adw.PreferencesGroup(title=e(title), description=e(description) if description else None)
        page.add(group)
        return group

    def _row(self, group, title, subtitle=None):
        title = e(title)
        row = Adw.ActionRow(title=title)
        if subtitle:
            row.set_subtitle(e(subtitle))
        group.add(row)
        return row

    def _set(self, section, key, value):
        self.settings.set(section, key, value)

    # ----------------------------------------------------------------- general
    def _general(self):
        page = self._page("General", "emblem-system-symbolic")
        g = self._group(page, "Appearance")
        dd, keys = combo([("system", "Follow system"), ("dark", "Dark"),
                          ("light", "Light")], self.settings.get("general", "theme"))
        dd.set_valign(Gtk.Align.CENTER)
        dd.connect("notify::selected", lambda d: self._theme(keys[d.get_selected()]))
        row = self._row(g, "Theme")
        row.add_suffix(dd)
        accent_row = self._row(g, "Accent color")
        colors = W.hbox(4)
        colors.set_valign(Gtk.Align.CENTER)
        for color in PRESET_COLORS:
            b = Gtk.Button()
            b.add_css_class("circular")
            b.add_css_class("flat")
            b.set_tooltip_text(color)
            sw = Gtk.DrawingArea()
            sw.set_content_width(22)
            sw.set_content_height(22)
            sw.set_draw_func(lambda area, cr, w, h, c=color: _paint_color(cr, w, h, c))
            b.set_child(sw)
            b.connect("clicked", lambda *a, c=color: self._accent(c))
            colors.append(b)
        accent_row.add_suffix(colors)
        self._row(g, "True black (AMOLED)").add_suffix(_switch(
            self.settings.get("general", "amoled"), lambda v: self._flags()))
        self._row(g, "Large text").add_suffix(_switch(
            self.settings.get("general", "large_text"), lambda v: self._flags()))
        self._row(g, "High contrast").add_suffix(_switch(
            self.settings.get("general", "high_contrast"), lambda v: self._flags()))
        self._row(g, "Reduced motion").add_suffix(_switch(
            self.settings.get("general", "reduced_motion"), lambda v: self._set(
                "general", "reduced_motion", v)))
        lang_dd, lang_keys = combo([("system", "System default"), ("en", "English"),
                                    ("nl", "Nederlands")], self.settings.get("general", "language"))
        lang_dd.connect("notify::selected", lambda d: self._set(
            "general", "language", lang_keys[d.get_selected()]))
        self._row(g, "Language", "Applies at next start; English and Dutch included").add_suffix(lang_dd)

        b = self._group(page, "Startup & window")
        start_dd, start_keys = combo([("last", "Where I left off"), ("library", "Library"),
                                      ("player", "Player")], self.settings.get("general", "startup_view"))
        start_dd.connect("notify::selected", lambda d: self._set(
            "general", "startup_view", start_keys[d.get_selected()]))
        self._row(b, "Startup view").add_suffix(start_dd)
        self._row(b, "Restore last audiobook").add_suffix(_switch(
            self.settings.get("general", "restore_last_book"),
            lambda v: self._set("general", "restore_last_book", v)))
        self._row(b, "Start playing automatically", "Disabled by default").add_suffix(_switch(
            self.settings.get("general", "autoplay_on_start"),
            lambda v: self._set("general", "autoplay_on_start", v)))
        self._row(b, "Close to background", "Keep playing when the window is closed").add_suffix(
            _switch(self.settings.get("general", "close_to_background"),
                    lambda v: self._set("general", "close_to_background", v)))
        lb_dd, lb_keys = combo([("list", "Compact list"), ("grid", "Large grid")],
                               self.settings.get("general", "default_library_view"))
        lb_dd.connect("notify::selected", lambda d: self._set(
            "general", "default_library_view", lb_keys[d.get_selected()]))
        self._row(b, "Default library view").add_suffix(lb_dd)

    def _theme(self, value):
        self.settings.set("general", "theme", value)
        self.window.app._apply_theme()

    def _accent(self, color):
        self.settings.set("general", "accent", color)
        self.window.app.refresh_accent_css()

    def _flags(self):
        self.window.refresh_theme_classes()

    # ----------------------------------------------------------------- library
    def _library(self):
        page = self._page("Library", "view-grid-symbolic")
        g = self._group(page, "Scanning")
        self._row(g, "Author-based grouping", "Treat Root/Author/Book as one book per Book").add_suffix(
            _switch(self.settings.get("library", "author_grouping"),
                    lambda v: self._set("library", "author_grouping", v)))
        self._row(g, "Group disc folders", "CD 1, Disc 2, Part 3 …").add_suffix(
            _switch(self.settings.get("library", "disc_folders"),
                    lambda v: self._set("library", "disc_folders", v)))
        self._row(g, "Group chapter folders", "").add_suffix(
            _switch(self.settings.get("library", "chapter_folders"),
                    lambda v: self._set("library", "chapter_folders", v)))
        self._row(g, "Scan hidden folders", "").add_suffix(
            _switch(self.settings.get("library", "scan_hidden"),
                    lambda v: self._set("library", "scan_hidden", v)))
        self._row(g, "Automatic refresh").add_suffix(
            _switch(self.settings.get("library", "auto_refresh"),
                    lambda v: self._set("library", "auto_refresh", v)))
        interval = number_spin(self.settings.get("library", "refresh_interval_s") // 60,
                               5, 1440, 5, 0, "", 90)
        interval.connect("value-changed", lambda s: self._set(
            "library", "refresh_interval_s", int(s.get_value()) * 60))
        self._row(g, "Automatic refresh interval (minutes)").add_suffix(interval)
        roots_btn = Gtk.Button(label="Manage roots…")
        roots_btn.add_css_class("flat")
        roots_btn.connect("clicked", lambda *a: self.window.dialogs.roots())
        self._row(g, "Library roots").add_suffix(roots_btn)
        excl_btn = Gtk.Button(label="Excluded paths…")
        excl_btn.add_css_class("flat")
        excl_btn.connect("clicked", lambda *a: self.window.dialogs.roots())
        self._row(g, "Exclusions").add_suffix(excl_btn)

        d = self._group(page, "Display & metadata")
        sort_dd, sort_keys = combo([("title", "Title"), ("author", "Author"),
                                    ("recent", "Recently played"), ("added", "Recently added")],
                                   self.settings.get("library", "default_sort"))
        sort_dd.connect("notify::selected", lambda x: self._set(
            "library", "default_sort", sort_keys[x.get_selected()]))
        self._row(d, "Default sorting").add_suffix(sort_dd)
        art = number_spin(self.settings.get("library", "artwork_size"), 48, 160, 8, 0, "", 90)
        art.connect("value-changed", lambda s: self._set("library", "artwork_size",
                                                         int(s.get_value())))
        self._row(d, "List cover size").add_suffix(art)
        grid = number_spin(self.settings.get("library", "grid_cover_size"), 120, 320, 8, 0, "", 90)
        grid.connect("value-changed", lambda s: self._set("library", "grid_cover_size",
                                                          int(s.get_value())))
        self._row(d, "Grid cover size").add_suffix(grid)
        online = self._row(d, "Allow online metadata / cover search",
                           "External searches only on explicit request")
        online.add_suffix(_switch(self.settings.get("library", "online_metadata"),
                                  lambda v: self._set("library", "online_metadata", v)))

    # ---------------------------------------------------------------- playback
    def _playback(self):
        page = self._page("Playback", "media-playback-start-symbolic")
        g = self._group(page, "Playback")
        speed = number_spin(self.settings.get("playback", "default_speed"), 0.5, 3.0, 0.05, 2, "", 100)
        speed.connect("value-changed", lambda s: self._set("playback", "default_speed",
                                                           round(s.get_value(), 2)))
        self._row(g, "Default playback speed").add_suffix(speed)
        s1 = number_spin(self.settings.get("playback", "skip_short_s"), 2, 120, 1, 0, "", 90)
        s1.connect("value-changed", lambda s: self._set("playback", "skip_short_s", int(s.get_value())))
        self._row(g, "Short skip (seconds)").add_suffix(s1)
        s2 = number_spin(self.settings.get("playback", "skip_long_s"), 10, 600, 5, 0, "", 90)
        s2.connect("value-changed", lambda s: self._set("playback", "skip_long_s", int(s.get_value())))
        self._row(g, "Long skip (seconds)").add_suffix(s2)
        pi = number_spin(self.settings.get("playback", "progress_interval_s"), 2, 120, 1, 0, "", 90)
        pi.connect("value-changed", lambda s: self._set("playback", "progress_interval_s",
                                                        int(s.get_value())))
        self._row(g, "Save progress every (seconds)").add_suffix(pi)
        self._row(g, "Continue to next chapter automatically").add_suffix(
            _switch(self.settings.get("playback", "auto_continue_chapter"),
                    lambda v: self._set("playback", "auto_continue_chapter", v)))
        self._row(g, "Continue to next file automatically").add_suffix(
            _switch(self.settings.get("playback", "auto_continue_file"),
                    lambda v: self._set("playback", "auto_continue_file", v)))
        self._row(g, "Continue with queued audiobook", "Off by default").add_suffix(
            _switch(self.settings.get("playback", "queue_continue"),
                    lambda v: (self._set("playback", "queue_continue", v),
                               self.window.controller.set_queue_continue(v))))
        self._row(g, "Gapless transitions").add_suffix(
            _switch(self.settings.get("playback", "gapless"),
                    lambda v: self._set("playback", "gapless", v)))
        finish_dd, finish_keys = combo([("stop", "Stop"), ("replay", "Replay audiobook"),
                                        ("next", "Play next queued")],
                                       self.settings.get("playback", "on_finish"))
        finish_dd.connect("notify::selected", lambda d: self._set(
            "playback", "on_finish", finish_keys[d.get_selected()]))
        self._row(g, "When an audiobook finishes").add_suffix(finish_dd)
        resume_dd, resume_keys = combo([("remember", "Resume where I stopped"),
                                        ("restart", "Restart from the beginning"),
                                        ("ask", "Ask me")],
                                       self.settings.get("playback", "resume_behavior"))
        resume_dd.connect("notify::selected", lambda d: self._set(
            "playback", "resume_behavior", resume_keys[d.get_selected()]))
        self._row(g, "When opening a started audiobook").add_suffix(resume_dd)

        r = self._group(page, "Smart rewind",
                        "Applied when resuming after a pause, call or suspend.")
        self._row(r, "Enable smart rewind").add_suffix(
            _switch(self.settings.get("playback", "smart_rewind"),
                    lambda v: (self._set("playback", "smart_rewind", v),
                               setattr(self.window.controller.rewind, "enabled", v))))
        tiers = self.settings.get("playback", "smart_rewind_tiers") or []
        labels = ["Paused &lt; 10 s", "10 s – 1 min", "1 – 10 min", "10 – 60 min", "Over 1 hour"]
        for i, label in enumerate(labels):
            spin = number_spin(int(tiers[i][1]) if i < len(tiers) else 0, 0, 120, 1, 0, "", 90)
            spin.connect("value-changed", lambda s, idx=i: self._rewind_tier(idx, int(s.get_value())))
            self._row(r, label).add_suffix(spin)
        sus = number_spin(self.settings.get("playback", "quick_rewind_after_suspend_s"),
                          0, 300, 5, 0, "", 90)
        sus.connect("value-changed", lambda s: self._set(
            "playback", "quick_rewind_after_suspend_s", int(s.get_value())))
        self._row(r, "Rewind after system suspend (seconds)").add_suffix(sus)

    def _rewind_tier(self, idx, value):
        tiers = [list(t) for t in self.settings.get("playback", "smart_rewind_tiers")]
        tiers[idx][1] = value
        self._set("playback", "smart_rewind_tiers", tiers)
        self.window.controller.rewind.tiers = [(t[0], t[1]) for t in tiers]

    # ------------------------------------------------------------------- audio
    def _audio(self):
        page = self._page("Audio", "audio-speakers-symbolic")
        a = self.settings.get("audio")
        g = self._group(page, "Output")
        dev_row = self._row(g, "Audio output",
                            self.settings.get("audio", "output_device") or "System default")
        btn = Gtk.Button(label="Choose…")
        btn.add_css_class("flat")
        btn.connect("clicked", lambda *a: self.window.dialogs.audio_output())
        dev_row.add_suffix(btn)
        self._row(g, "Follow system default output").add_suffix(
            _switch(a.get("follow_default_output"), lambda v: (self._set(
                "audio", "follow_default_output", v),
                self.window.controller.set_audio_settings(self.window.app._audio_settings()))))
        self._row(g, "Pause when headphones disconnect").add_suffix(
            _switch(self.settings.get("playback", "pause_on_headphones_out"),
                    lambda v: self._set("playback", "pause_on_headphones_out", v)))
        self._row(g, "Resume after interruptions").add_suffix(
            _switch(self.settings.get("playback", "resume_after_interruption"),
                    lambda v: self._set("playback", "resume_after_interruption", v)))

        e = self._group(page, "Enhancement")
        self._row(e, "Volume boost, equalizer and effects",
                  "Open the full audio panel").add_suffix(_flat_button("Open…", lambda: self.window.dialogs.equalizer()))
        self._row(e, "Equalizer").add_suffix(_switch(
            a.get("eq_enabled"), lambda v: self._audio_apply({"eq_enabled": v})))
        self._row(e, "Dynamic range compression").add_suffix(_switch(
            a.get("compressor"), lambda v: self._audio_apply({"compressor": v})))
        self._row(e, "Peak limiter").add_suffix(_switch(
            a.get("limiter"), lambda v: self._audio_apply({"limiter": v})))
        self._row(e, "Loudness normalization").add_suffix(_switch(
            a.get("normalize"), lambda v: self._audio_apply({"normalize": v})))
        self._row(e, "Mono output").add_suffix(_switch(
            a.get("mono"), lambda v: self._audio_apply({"mono": v})))
        self._row(e, "Low-frequency noise filter").add_suffix(_switch(
            bool(a.get("highpass_hz")), lambda v: self._audio_apply(
                {"highpass_hz": 80 if v else 0})))
        self._row(e, "High-frequency noise filter").add_suffix(_switch(
            bool(a.get("lowpass_hz")), lambda v: self._audio_apply(
                {"lowpass_hz": 16000 if v else 0})))
        self._row(e, "Silence skipping", "Experimental: skips long silent gaps").add_suffix(_switch(
            a.get("silence_skip"), lambda v: self._audio_apply({"silence_skip": v})))
        self._row(e, "Preserve pitch at other speeds").add_suffix(_switch(
            a.get("pitch_preserve"), lambda v: self._audio_apply({"pitch_preserve": v})))

    def _audio_apply(self, mapping):
        self.settings.update("audio", mapping)
        self.window.controller.set_audio_settings(self.window.app._audio_settings())

    # ------------------------------------------------------------------- sleep
    def _sleep(self):
        page = self._page("Sleep timer", "alarm-symbolic")
        s = self.settings.get("sleep")
        g = self._group(page, "Defaults")
        mins = number_spin(s.get("default_minutes"), 1, 240, 5, 0, "", 90)
        mins.connect("value-changed", lambda x: self._set("sleep", "default_minutes",
                                                          int(x.get_value())))
        self._row(g, "Default duration (minutes)").add_suffix(mins)
        fade = number_spin(s.get("fade_seconds"), 0, 60, 1, 0, "", 90)
        fade.connect("value-changed", lambda x: self._set("sleep", "fade_seconds", int(x.get_value())))
        self._row(g, "Fade-out (seconds)").add_suffix(fade)
        warn = number_spin(s.get("warning_seconds"), 0, 300, 5, 0, "", 90)
        warn.connect("value-changed", lambda x: self._set("sleep", "warning_seconds",
                                                          int(x.get_value())))
        self._row(g, "Warning before the timer ends (seconds)").add_suffix(warn)
        self._row(g, "Apply smart rewind after the timer").add_suffix(_switch(
            s.get("sleep_rewind"), lambda v: self._set("sleep", "sleep_rewind", v)))
        self._row(g, "Restart timer on interaction").add_suffix(_switch(
            s.get("restart_on_interaction"), lambda v: self._set(
                "sleep", "restart_on_interaction", v)))

        h = self._group(page, "Automatic sleep", "Start a sleep timer at night")
        start = number_spin(s.get("auto_sleep_hours", [0, 0])[0], 0, 23, 1, 0, "", 80)
        end = number_spin(s.get("auto_sleep_hours", [0, 0])[1], 0, 23, 1, 0, "", 80)
        start.connect("value-changed", lambda x: self._sleep_hours(start, end))
        end.connect("value-changed", lambda x: self._sleep_hours(start, end))
        self._row(h, "From (hour)").add_suffix(start)
        self._row(h, "To (hour, 0 = disabled)").add_suffix(end)

        k = self._group(page, "Shake to continue",
                        "Only on devices with a verified motion sensor.")
        self._row(k, "Enable shake detection").add_suffix(_switch(
            s.get("shake_enabled"), lambda v: self._set("sleep", "shake_enabled", v)))
        sens = number_spin(s.get("shake_sensitivity"), 1, 10, 1, 0, "", 90)
        sens.connect("value-changed", lambda x: self._set("sleep", "shake_sensitivity",
                                                          int(x.get_value())))
        self._row(k, "Shake sensitivity").add_suffix(sens)
        self._row(k, "Open sleep timer").add_suffix(_flat_button("Set timer…", lambda: self.window.dialogs.sleep_timer()))

    def _sleep_hours(self, start, end):
        self._set("sleep", "auto_sleep_hours", [int(start.get_value()), int(end.get_value())])

    # --------------------------------------------------------------- interface
    def _interface(self):
        page = self._page("Interface", "applications-graphics-symbolic")
        i = self.settings.get("interface")
        g = self._group(page, "Player")
        self._row(g, "Quick toolbar", "Show, hide and choose actions").add_suffix(
            _flat_button("Configure…", lambda: self.window.dialogs.toolbar_config()))
        size_dd, size_keys = combo([("compact", "Compact"), ("large", "Large touch")],
                                   i.get("control_size"))
        size_dd.connect("notify::selected", lambda d: self._set(
            "interface", "control_size", size_keys[d.get_selected()]))
        self._row(g, "Control size").add_suffix(size_dd)
        fmt_dd, fmt_keys = combo([("remaining", "Remaining"), ("elapsed", "Elapsed"),
                                  ("both", "Both")], i.get("progress_format"))
        fmt_dd.connect("notify::selected", lambda d: self._set(
            "interface", "progress_format", fmt_keys[d.get_selected()]))
        self._row(g, "Progress display").add_suffix(fmt_dd)
        self._row(g, "Tap the cover to play/pause").add_suffix(_switch(
            i.get("tap_cover_plays"), lambda v: self._set("interface", "tap_cover_plays", v)))
        self._row(g, "Confirm before deleting bookmarks").add_suffix(_switch(
            i.get("bookmark_confirm_delete"), lambda v: self._set(
                "interface", "bookmark_confirm_delete", v)))
        self._row(g, "Automatic bookmark at session start").add_suffix(_switch(
            i.get("session_start_bookmark"), lambda v: self._set(
                "interface", "session_start_bookmark", v)))
        orient_dd, orient_keys = combo([("auto", "Automatic"), ("portrait", "Portrait"),
                                        ("landscape", "Landscape")], i.get("orientation"))
        orient_dd.connect("notify::selected", lambda d: self._set(
            "interface", "orientation", orient_keys[d.get_selected()]))
        self._row(g, "Orientation preference").add_suffix(orient_dd)

    # --------------------------------------------------------------- integration
    def _integration(self):
        page = self._page("Integration", "preferences-desktop-symbolic")
        i = self.settings.get("integration")
        g = self._group(page, "Media integration")
        self._row(g, "MPRIS2 media controls", "Lockscreen, GNOME/KDE, media keys").add_suffix(
            _switch(i.get("mpris"), lambda v: (self._set("integration", "mpris", v),
                                               toast(self.window, "Restart to apply MPRIS change"))))
        self._row(g, "Hardware media keys").add_suffix(_switch(
            i.get("media_keys"), lambda v: self._set("integration", "media_keys", v)))
        self._row(g, "Lockscreen controls").add_suffix(_switch(
            i.get("lockscreen"), lambda v: self._set("integration", "lockscreen", v)))
        self._row(g, "Pause during phone calls").add_suffix(_switch(
            i.get("audio_interruptions"), lambda v: self._set(
                "integration", "audio_interruptions", v)))
        self._row(g, "Prevent system sleep while playing").add_suffix(_switch(
            i.get("inhibit_sleep"), lambda v: self._set("integration", "inhibit_sleep", v)))
        c = self._group(page, "Casting")
        self._row(c, "Enable casting", "DLNA/UPnP renderers").add_suffix(_switch(
            i.get("casting_enabled"), lambda v: self._set("integration", "casting_enabled", v)))
        self._row(c, "Open casting panel").add_suffix(_flat_button(
            "Open…", lambda: self.window.dialogs.casting()))
        a = self._group(page, "Optional intelligence", "Disabled by default; never uploads automatically")
        self._row(a, "Enable local AI assistant adapter").add_suffix(_switch(
            i.get("ai_enabled"), lambda v: self._set("integration", "ai_enabled", v)))
        ep = Gtk.Entry()
        ep.set_text(i.get("ai_endpoint") or "")
        ep.set_placeholder_text("http://localhost:PORT/v1")
        ep.set_width_chars(24)
        ep.connect("changed", lambda e: self._set("integration", "ai_endpoint", e.get_text()))
        self._row(a, "Local AI endpoint").add_suffix(ep)
        model = Gtk.Entry()
        model.set_text(i.get("ai_model") or "")
        model.set_placeholder_text("model name")
        model.set_width_chars(16)
        model.connect("changed", lambda e: self._set("integration", "ai_model", e.get_text()))
        self._row(a, "Model").add_suffix(model)

    # ----------------------------------------------------------------- privacy
    def _privacy(self):
        page = self._page("Privacy & storage", "security-high-symbolic")
        p = self.settings.get("privacy")
        g = self._group(page, "Data")
        self._row(g, "Collect listening statistics").add_suffix(_switch(
            p.get("statistics"), lambda v: self._set("privacy", "statistics", v)))
        self._row(g, "Record playback history").add_suffix(_switch(
            p.get("history_enabled"), lambda v: self._set("privacy", "history_enabled", v)))
        days = number_spin(p.get("history_retention_days"), 7, 3650, 30, 0, "", 90)
        days.connect("value-changed", lambda s: self._set("privacy", "history_retention_days",
                                                          int(s.get_value())))
        self._row(g, "History retention (days)").add_suffix(days)
        prune = Gtk.Button(label="Apply retention now")
        prune.add_css_class("flat")
        prune.connect("clicked", lambda *a: self._prune())
        self._row(g, "Remove old history").add_suffix(prune)
        self._row(g, "Allow explicit online searches").add_suffix(_switch(
            p.get("online_services"), lambda v: self._set("privacy", "online_services", v)))
        self._row(g, "Redact paths in shared diagnostics").add_suffix(_switch(
            p.get("diagnostics_redact"), lambda v: self._set("privacy", "diagnostics_redact", v)))
        s = self._group(page, "Backup &amp; cache")
        self._row(s, "Backup & restore").add_suffix(_flat_button(
            "Open…", lambda: self.window.dialogs.backup()))
        cache = self._row(s, "Artwork cache", "Thumbnails and downloaded covers")
        cache.add_suffix(_flat_button("Clear…", self._clear_cache))
        clear = self._row(s, "Clear all application data",
                          "Removes library index, progress, bookmarks and notes")
        clear.add_suffix(_flat_button("Clear…", self._clear_data, destructive=True))

    def _prune(self):
        days = self.settings.get("privacy", "history_retention_days")
        cutoff = util.now_ns() - days * 86400 * 1_000_000_000
        removed = self.repo.prune_history(cutoff)
        toast(self.window, f"Removed {removed} history entries")

    def _clear_cache(self):
        def do():
            n = self.window.app.artwork.prune(0)
            toast(self.window, f"Removed {n} cached items")
        message(self.window, "Clear artwork cache?",
                "Covers will be regenerated on the next scan.", accept_label="Clear",
                destructive=True, on_accept=do)

    def _clear_data(self):
        def do():
            for b in self.repo.books(include_excluded=True):
                self.repo.delete_book(b.id)
            toast(self.window, "Application library data cleared (audio files untouched)")
            self.window.reload_library()
        message(self.window, "Clear all application data?",
                "This removes the library index, progress, bookmarks, characters and "
                "notes. Your audio files are NOT deleted.", accept_label="Clear everything",
                destructive=True, on_accept=do)

    # ----------------------------------------------------------- troubleshooting
    def _troubleshooting(self):
        page = self._page("Troubleshooting", "dialog-warning-symbolic")
        g = self._group(page, "Diagnostics")
        self._row(g, "Audio backend &amp; codecs").add_suffix(_flat_button(
            "View report…", lambda: self.window.dialogs.diagnostics()))
        self._row(g, "Check database integrity").add_suffix(_flat_button(
            "Check", lambda: toast(self.window, "Database: " + ", ".join(
                self.repo.db.integrity()))))
        self._row(g, "Rebuild artwork cache").add_suffix(_flat_button(
            "Rebuild", self._clear_cache))
        self._row(g, "Rescan library").add_suffix(_flat_button(
            "Rescan", lambda: self.window.start_scan()))
        self._row(g, "Convert audiobooks to Opus").add_suffix(_flat_button(
            "Open…", lambda: self.window.dialogs.convert()))
        info = self._group(page, "Build")
        for label, value in (("Application", f"Nuxel Book Player {APP_VERSION}"),
                             ("Executable", "nuxel-bookplayer"),
                             ("Data directory", str(getattr(self.window.app.db, "path", ""))),
                             ("Settings file", str(self.settings.path))):
            self._row(info, label, str(value))

    def _about(self):
        page = self._page("About", "help-about-symbolic")
        g = self._group(page, "Nuxel Book Player")
        row = Adw.ActionRow(title="Nuxel Book Player", subtitle=f"Version {APP_VERSION}")
        row.add_suffix(_flat_button("About…", lambda: self.window.dialogs.about()))
        g.add(row)
        for label, value in (
                ("License", "MIT"),
                ("Developer", "Nuxel"),
                ("Website", "https://github.com/illdynamics/nuxel"),
                ("Runtime", "PyGObject • GTK 4 • libadwaita • GStreamer • SQLite"),
                ("Architecture", "Native Linux, offline-first, no telemetry")):
            self._row(g, label, value)

    def _on_close(self):
        self.window.reload_library()
        return False


def _flat_button(label, callback, destructive=False):
    b = Gtk.Button(label=label)
    b.add_css_class("flat")
    if destructive:
        b.add_css_class("destructive-action")
    b.connect("clicked", lambda *a: callback())
    return b


def _paint_color(cr, w, h, color):
    r = int(color[1:3], 16) / 255
    g = int(color[3:5], 16) / 255
    b = int(color[5:7], 16) / 255
    cr.set_source_rgb(r, g, b)
    cr.arc(w / 2, h / 2, min(w, h) / 2 - 1, 0, 6.283)
    cr.fill()
