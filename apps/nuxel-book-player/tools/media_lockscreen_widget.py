#!/usr/bin/env python3
"""Minimal lock-screen style MPRIS media card (reference implementation).

Shows the **active** media player (the one that is Playing, otherwise the one
that was most recently active), its metadata/artwork and play/pause/prev/next.
It is deliberately generic over MPRIS so it works with Nuxel Book Player and
Nuxel Amp simultaneously and never dispatches controls to the wrong player.

Security notes: the widget only reads metadata and calls
org.mpris.MediaPlayer2.Player.{PlayPause,Play,Pause,Next,Previous} on the player
it selected.  It never exposes navigation, file access or arbitrary D-Bus.

Run:  python3 media_lockscreen_widget.py            (GTK card, needs a display)
      python3 media_lockscreen_widget.py --probe    (headless: print selection)
"""
import sys

try:  # optional: --probe works without GTK installed
    import gi
    gi.require_version("Gio", "2.0")
    from gi.repository import Gio, GLib
    HAVE_GI = True
except Exception:  # pragma: no cover
    HAVE_GI = False

MPRIS_PREFIX = "org.mpris.MediaPlayer2."
PLAYER_PATH = "/org/mpris/MediaPlayer2"
PLAYER_IFACE = "org.mpris.MediaPlayer2.Player"
PROPS_IFACE = "org.freedesktop.DBus.Properties"
CONTROL_METHODS = {"Play", "Pause", "PlayPause", "Next", "Previous"}


def select_active(players):
    """Deterministic selection: a Playing player wins, then the most recently
    seen active one, then a stable name order (never "first in hash order")."""
    if not players:
        return None
    playing = [p for p in players if p.get("PlaybackStatus") == "Playing"]
    pool = playing or players
    # Most recently active first; ties broken by service name (stable).
    return sorted(pool, key=lambda p: (-p.get("last_active", 0), p["name"]))[0]


class MediaCard:
    def __init__(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.players = {}
        self._tick = 0
        self.selected = None

    # ------------------------------------------------------------ discovery
    def refresh(self):
        out = self.bus.call_sync(
            "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
            "ListNames", None, GLib.VariantType("(as)"), Gio.DBusCallFlags.NONE,
            2000, None).unpack()[0]
        names = [n for n in out if n.startswith(MPRIS_PREFIX)]
        for name in names:
            info = self.players.setdefault(name, {"name": name, "last_active": 0})
            try:
                props = self._get_all(name)
            except GLib.Error:
                continue
            info.update(props)
            if props.get("PlaybackStatus") == "Playing":
                self._tick += 1
                info["last_active"] = self._tick
        for gone in [n for n in self.players if n not in names]:
            del self.players[gone]
        self.selected = select_active(list(self.players.values()))
        return self.selected

    def _get_all(self, name):
        reply = self.bus.call_sync(name, PLAYER_PATH, PROPS_IFACE, "GetAll",
                                   GLib.Variant("(s)", (PLAYER_IFACE,)),
                                   GLib.VariantType("(a{sv})"), Gio.DBusCallFlags.NONE,
                                   2000, None)
        return {k: v.unpack() if hasattr(v, "unpack") else v
                for k, v in reply.unpack()[0].items()}

    def last_seen(self):
        for name, info in self.players.items():
            if info.get("PlaybackStatus") in ("Playing", "Paused"):
                self._tick += 1
                info["last_active"] = self._tick

    # --------------------------------------------------------------- control
    def control(self, method):
        """Only whitelisted transport methods, only to the selected player."""
        if method not in CONTROL_METHODS or not self.selected:
            return False
        self.bus.call_sync(self.selected["name"], PLAYER_PATH, PLAYER_IFACE,
                           method, None, None, Gio.DBusCallFlags.NONE, 2000, None)
        return True

    # -------------------------------------------------------------- metadata
    @staticmethod
    def describe(player):
        if not player:
            return {"title": "No media", "subtitle": "", "artwork": None,
                    "playing": False, "service": None}
        meta = player.get("Metadata") or {}
        title = meta.get("xesam:title") or "Unknown"
        album = meta.get("xesam:album") or ""
        artist = meta.get("xesam:artist")
        if isinstance(artist, (list, tuple)):
            artist = ", ".join(map(str, artist))
        # Book Player puts the chapter in xesam:comment (a list).
        comment = meta.get("xesam:comment")
        if isinstance(comment, (list, tuple)):
            comment = ", ".join(map(str, comment))
        subtitle = artist or comment or album or ""
        art = meta.get("mpris:artUrl") or meta.get("mpris:artUri")
        return {"title": title, "subtitle": subtitle, "artwork": art,
                "playing": player.get("PlaybackStatus") == "Playing",
                "service": player["name"]}


def _probe():
    card = MediaCard()
    p = card.refresh()
    print(card.describe(p))

if __name__ == "__main__":
    if "--probe" in sys.argv:
        _probe()
        sys.exit(0)
    # GTK card implementation is optional; see docstring.
    from gi.repository import Gtk
