"""Application settings: typed defaults, JSON persistence, validation.

Settings are stored in ``XDG_CONFIG_HOME/nuxel-bookplayer/settings.json`` and
mirrored into the database ``settings_kv`` namespace for portability.  The
file remains readable/editable by users and survives DB rebuilds.
"""
import copy
import json
import os
import threading
from pathlib import Path

from .paths import ensure_private, settings_path
from .util import deep_merge

DEFAULTS = {
    "general": {
        "theme": "system",              # system | dark | light
        "accent": "#00DFF7",
        "amoled": False,
        "language": "system",
        "startup_view": "last",         # last | library | player
        "restore_last_book": True,
        "autoplay_on_start": False,
        "close_to_background": True,
        "default_library_view": "list",  # list | grid
        "mini_player_on_close": True,
        "high_contrast": False,
        "large_text": False,
        "reduced_motion": False,
    },
    "library": {
        "author_grouping": False,
        "chapter_folders": True,
        "disc_folders": True,
        "scan_hidden": False,
        "auto_refresh": True,
        "refresh_interval_s": 3600,
        "default_sort": "title",
        "sort_descending": False,
        "artwork_size": 72,
        "grid_cover_size": 168,
        "metadata_priority": "tags_then_folder",
        "online_metadata": False,
        "auto_clean_duplicates": False,
    },
    "playback": {
        "default_speed": 1.0,
        "skip_short_s": 10,
        "skip_long_s": 60,
        "smart_rewind": True,
        "smart_rewind_tiers": [[10, 0], [60, 3], [600, 10], [3600, 20], [None, 30]],
        "auto_continue_chapter": True,
        "auto_continue_file": True,
        "queue_continue": False,
        "progress_interval_s": 10,
        "resume_behavior": "remember",  # remember | restart | ask
        "on_finish": "stop",            # stop | replay | next
        "gapless": True,
        "pause_on_headphones_out": True,
        "resume_after_interruption": True,
        "quick_rewind_after_suspend_s": 20,
        "seek_mode": "file",            # chapter | file | book
    },
    "audio": {
        "volume": 0.85,
        "boost_db": 0.0,
        "boost_confirm": False,
        "preamp_db": 0.0,
        "limiter": True,
        "eq_enabled": False,
        "eq_preset": "flat",
        "eq_bands": [0] * 10,
        "eq_preamp_db": 0.0,
        "speech_enhance": False,
        "compressor": False,
        "normalize": False,
        "mono": False,
        "pan": 0.0,
        "highpass_hz": 0,
        "lowpass_hz": 0,
        "noise_reduction": False,
        "silence_skip": False,
        "pitch_preserve": True,
        "pitch_semitones": 0.0,
        "output_device": "",
        "follow_default_output": True,
        "custom_presets": {},
    },
    "sleep": {
        "default_minutes": 30,
        "fade_seconds": 10,
        "sleep_rewind": True,
        "warning_seconds": 30,
        "auto_sleep_hours": [0, 0],
        "shake_sensitivity": 5,
        "shake_enabled": False,
        "restart_on_interaction": False,
        "resume_after_sleep": False,
    },
    "interface": {
        "toolbar_items": ["sleep", "speed", "bookmarks", "chapters", "eq", "characters"],
        "control_size": "large",
        "cover_blur": True,
        "progress_format": "remaining",  # elapsed | remaining | both
        "tap_cover_plays": True,
        "orientation": "auto",
        "bookmark_confirm_delete": True,
        "session_start_bookmark": False,
        "desktop_panes": True,
    },
    "integration": {
        "mpris": True,
        "media_keys": True,
        "lockscreen": True,
        "audio_interruptions": True,
        "inhibit_sleep": True,
        "casting_enabled": True,
        "casting_interfaces": [],
        "ai_enabled": False,
        "ai_endpoint": "",
        "ai_model": "",
        "ai_spoiler_guard": True,
    },
    "privacy": {
        "statistics": True,
        "history_retention_days": 365,
        "history_enabled": True,
        "online_services": False,
        "diagnostics_redact": True,
    },
    "window": {
        "width": 1180,
        "height": 760,
        "maximized": False,
        "sidebar_visible": True,
        "now_playing_visible": True,
    },
}

SPEED_PRESETS = [0.5, 0.75, 0.9, 1.0, 1.1, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0]


def _valid_themes():
    return ("system", "dark", "light")


class Settings:
    def __init__(self, path=None, db=None):
        self.path = Path(path) if path else settings_path()
        self.db = db
        self._lock = threading.RLock()
        self._values = copy.deepcopy(DEFAULTS)
        self._load()

    def _load(self):
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                self._values = deep_merge(copy.deepcopy(DEFAULTS), raw)
        except (OSError, ValueError):
            pass
        if self.db is not None:
            try:
                stored = self.db.get_setting("app", "settings")
                if isinstance(stored, dict):
                    self._values = deep_merge(self._values, stored)
            except Exception:
                pass
        self._validate()

    def _validate(self):
        g = self._values["general"]
        if g.get("theme") not in _valid_themes():
            g["theme"] = "system"
        p = self._values["playback"]
        try:
            p["default_speed"] = max(0.5, min(3.0, float(p.get("default_speed", 1.0))))
        except (TypeError, ValueError):
            p["default_speed"] = 1.0
        for key in ("skip_short_s", "skip_long_s"):
            try:
                p[key] = max(1, min(600, int(p.get(key, 10))))
            except (TypeError, ValueError):
                p[key] = 10 if key == "skip_short_s" else 60
        try:
            p["progress_interval_s"] = max(2, min(120, int(p.get("progress_interval_s", 10))))
        except (TypeError, ValueError):
            p["progress_interval_s"] = 10
        a = self._values["audio"]
        try:
            a["volume"] = max(0.0, min(2.0, float(a.get("volume", 0.85))))
        except (TypeError, ValueError):
            a["volume"] = 0.85
        try:
            a["boost_db"] = max(0.0, min(24.0, float(a.get("boost_db", 0.0))))
        except (TypeError, ValueError):
            a["boost_db"] = 0.0
        bands = a.get("eq_bands")
        if not isinstance(bands, list) or len(bands) != 10:
            a["eq_bands"] = [0] * 10
        else:
            a["eq_bands"] = [max(-24.0, min(24.0, float(x))) for x in bands]
        try:
            a["pan"] = max(-1.0, min(1.0, float(a.get("pan", 0.0))))
        except (TypeError, ValueError):
            a["pan"] = 0.0
        i = self._values["interface"]
        if not isinstance(i.get("toolbar_items"), list):
            i["toolbar_items"] = list(DEFAULTS["interface"]["toolbar_items"])

    # ----------------------------------------------------------- accessors
    def get(self, section, key=None, default=None):
        with self._lock:
            sec = self._values.get(section, {})
            if key is None:
                return copy.deepcopy(sec)
            return copy.deepcopy(sec.get(key, default if default is not None
                                         else DEFAULTS.get(section, {}).get(key)))

    def set(self, section, key, value, save=True):
        with self._lock:
            self._values.setdefault(section, {})[key] = value
            self._validate()
        if save:
            self.save()
        return value

    def update(self, section, mapping, save=True):
        with self._lock:
            self._values.setdefault(section, {}).update(mapping)
            self._validate()
        if save:
            self.save()

    @property
    def values(self):
        with self._lock:
            return copy.deepcopy(self._values)

    def load_mapping(self, mapping):
        with self._lock:
            self._values = deep_merge(copy.deepcopy(DEFAULTS), mapping or {})
            self._validate()

    # ----------------------------------------------------------- persistence
    def save(self):
        with self._lock:
            data = copy.deepcopy(self._values)
        ensure_private(self.path.parent)
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False, sort_keys=True)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.path)
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass
        if self.db is not None:
            try:
                self.db.set_setting("app", "settings", data)
            except Exception:
                pass

    def reset_section(self, section):
        with self._lock:
            self._values[section] = copy.deepcopy(DEFAULTS.get(section, {}))
        self.save()

    def reset_all(self):
        with self._lock:
            self._values = copy.deepcopy(DEFAULTS)
        self.save()

    # ------------------------------------------------ convenience accessors
    def skip_short_ns(self):
        return self.get("playback", "skip_short_s") * 1_000_000_000

    def skip_long_ns(self):
        return self.get("playback", "skip_long_s") * 1_000_000_000

    def progress_interval_ns(self):
        return int(self.get("playback", "progress_interval_s") * 1_000_000_000)
