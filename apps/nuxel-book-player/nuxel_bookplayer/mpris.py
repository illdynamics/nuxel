"""MPRIS2 media-player interface.

Uses the application's own session-bus connection (the same one GLib/GIO uses),
so any process that starts the app and every exported object share one
connection that lives as long as the application.  This avoids the two classic
failure modes: objects dropped with a short-lived connection, and a second bus
connection competing for the same name/object path.
"""
import os

from . import APP_NAME, MPRIS_NAME, MPRIS_PATH, ICON_NAME

ROOT_IFACE = "org.mpris.MediaPlayer2"
PLAYER_IFACE = "org.mpris.MediaPlayer2.Player"
PROPS_IFACE = "org.freedesktop.DBus.Properties"
FREEDESKTOP_PROPS_XML = f"""<?xml version="1.0" encoding="UTF-8"?>
<node>
  <interface name="{PROPS_IFACE}">
    <method name="Get"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="out"/></method>
    <method name="GetAll"><arg type="s" direction="in"/><arg type="a{{sv}}" direction="out"/></method>
    <method name="Set"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="v" direction="in"/></method>
    <signal name="PropertiesChanged">
      <arg type="s"/><arg type="a{{sv}}"/><arg type="as"/>
    </signal>
  </interface>
</node>
"""

ROOT_XML = f"""<?xml version="1.0" encoding="UTF-8"?>
<node>
  <interface name="{ROOT_IFACE}">
    <method name="Raise"/>
    <method name="Quit"/>
    <method name="OpenUri"><arg type="s" direction="in"/></method>
    <property name="Identity" type="s" access="read"/>
    <property name="DesktopEntry" type="s" access="read"/>
    <property name="CanQuit" type="b" access="read"/>
    <property name="CanRaise" type="b" access="read"/>
    <property name="HasTrackList" type="b" access="read"/>
    <property name="SupportedUriSchemes" type="as" access="read"/>
    <property name="SupportedMimeTypes" type="as" access="read"/>
  </interface>
</node>
"""

PLAYER_XML = f"""<?xml version="1.0" encoding="UTF-8"?>
<node>
  <interface name="{PLAYER_IFACE}">
    <method name="Next"/>
    <method name="Previous"/>
    <method name="Pause"/>
    <method name="PlayPause"/>
    <method name="Stop"/>
    <method name="Play"/>
    <method name="Seek"><arg type="x" direction="in"/></method>
    <method name="SetPosition"><arg type="o" direction="in"/><arg type="x" direction="in"/></method>
    <method name="OpenUri"><arg type="s" direction="in"/></method>
    <signal name="Seeked"><arg type="x"/></signal>
    <property name="PlaybackStatus" type="s" access="read"/>
    <property name="LoopStatus" type="s" access="readwrite"/>
    <property name="Rate" type="d" access="readwrite"/>
    <property name="Shuffle" type="b" access="readwrite"/>
    <property name="Metadata" type="a{{sv}}" access="read"/>
    <property name="Volume" type="d" access="readwrite"/>
    <property name="Position" type="x" access="read"/>
    <property name="MinimumRate" type="d" access="read"/>
    <property name="MaximumRate" type="d" access="read"/>
    <property name="CanGoNext" type="b" access="read"/>
    <property name="CanGoPrevious" type="b" access="read"/>
    <property name="CanPlay" type="b" access="read"/>
    <property name="CanPause" type="b" access="read"/>
    <property name="CanSeek" type="b" access="read"/>
    <property name="CanControl" type="b" access="read"/>
  </interface>
</node>
"""


class MprisService:
    def __init__(self, controller, bus=None, app_path=None, on_quit=None):
        from gi.repository import Gio, GLib
        self.Gio = Gio
        self.GLib = GLib
        self.controller = controller
        self.on_quit = on_quit
        self.path = app_path or MPRIS_PATH
        self._bus = bus or Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self._owner = None
        self.raise_callback = None
        self._name_id = None
        self._last_publish = None
        self._register()

    # ------------------------------------------------------------- registration
    def _register(self):
        Gio = self.Gio
        node = Gio.DBusNodeInfo.new_for_xml(ROOT_XML)
        self._root_info = node.interfaces[0]
        node_p = Gio.DBusNodeInfo.new_for_xml(PLAYER_XML)
        self._player_info = node_p.interfaces[0]
        try:
            props_node = Gio.DBusNodeInfo.new_for_xml(FREEDESKTOP_PROPS_XML)
            props_iface = props_node.interfaces[0]
            for iface in (self._root_info, self._player_info):
                if iface.lookup_method("Get") is None:
                    iface.methods.append(props_iface.lookup_method("Get"))
                    iface.methods.append(props_iface.lookup_method("GetAll"))
                    iface.methods.append(props_iface.lookup_method("Set"))
                    iface.signals.append(props_iface.lookup_signal("PropertiesChanged"))
        except Exception:
            pass
        self._owner = None
        self._name_id = Gio.bus_own_name_on_connection(
            self._bus, MPRIS_NAME, Gio.BusNameOwnerFlags.NONE, None, None)
        self._reg_root = self._bus.register_object(
            self.path, self._root_info, self._root_call, self._root_get, None)
        self._reg_player = self._bus.register_object(
            self.path, self._player_info, self._player_call, self._player_get,
            self._player_set)

    def _emit(self, iface_name, changed):
        try:
            self._bus.emit_signal(None, self.path, PROPS_IFACE, "PropertiesChanged",
                                  self.GLib.Variant("(sa{sv}as)", (
                                      iface_name, changed, [])))
        except Exception:
            pass

    # ------------------------------------------------------------ root iface
    def _root_method(self, name):
        if name == "Raise":
            if self.raise_callback:
                self.raise_callback()
        elif name == "Quit":
            if self.on_quit:
                self.on_quit()
        elif name == "OpenUri":
            return "OpenUri"
        return None

    def _root_call(self, conn, sender, path, iface, method, params, invocation):
        try:
            if method == "Raise":
                if self.raise_callback:
                    self.raise_callback()
                invocation.return_value(None)
            elif method == "Quit":
                invocation.return_value(None)
                if self.on_quit:
                    self.on_quit()
            elif method == "OpenUri":
                uri = params.unpack()[0]
                self._open_uri(uri)
                invocation.return_value(None)
            else:
                invocation.return_value(None)
        except Exception as exc:
            invocation.return_dbus_error("org.nuxel.BookPlayer.Error", str(exc))

    def _root_get(self, conn, sender, path, iface, prop):
        values = {
            "Identity": self.GLib.Variant("s", APP_NAME),
            "DesktopEntry": self.GLib.Variant("s", ICON_NAME),
            "CanQuit": self.GLib.Variant("b", True),
            "CanRaise": self.GLib.Variant("b", True),
            "HasTrackList": self.GLib.Variant("b", False),
            "SupportedUriSchemes": self.GLib.Variant("as", ["file"]),
            "SupportedMimeTypes": self.GLib.Variant("as", [
                "audio/mpeg", "audio/mp4", "audio/ogg", "audio/flac",
                "audio/x-wav", "audio/aiff", "audio/opus"]),
        }
        return values.get(prop, self.GLib.Variant("s", ""))

    # ----------------------------------------------------------- player iface
    def _playback_status(self):
        from . import engine as eng_mod
        state = self.controller.engine.state
        if state in (eng_mod.PLAYING, eng_mod.BUFFERING, eng_mod.SEEKING):
            return "Playing"
        if state in (eng_mod.PAUSED, eng_mod.INTERRUPTED):
            return "Paused"
        return "Stopped"

    def _track_path(self):
        c = self.controller
        if not c.book:
            return "/org/mpris/MediaPlayer2/TrackList/NoTrack"
        ch = c.current_chapter()
        ordinal = int(ch.get("ordinal", 0)) if ch else 0
        return f"/org/nuxel/BookPlayer/track/{c.book.uuid.replace('-', '_')}/ch{ordinal}"

    def _metadata_variant(self):
        GLib = self.GLib
        c = self.controller
        if not c.book:
            return GLib.Variant("a{sv}", {})
        book = c.book
        ch = c.current_chapter()
        meta = {
            "mpris:trackid": GLib.Variant("o", self._track_path()),
            "mpris:length": GLib.Variant("x", int(c.total_ns // 1000)),
            "xesam:title": GLib.Variant("s", book.display_title or ""),
            "xesam:album": GLib.Variant("s", book.display_title or ""),
        }
        artists = [book.author] if book.author else []
        if book.narrator:
            artists.append(f"Narrator: {book.narrator}")
        if artists:
            meta["xesam:artist"] = GLib.Variant("as", artists)
        if book.genre:
            meta["xesam:genre"] = GLib.Variant("as", [book.genre])
        if ch and ch.get("title"):
            meta["xesam:comment"] = GLib.Variant("as", [ch["title"]])
            meta["xesam:album"] = GLib.Variant("s", f"{book.display_title} — {ch['title']}")
        # Length/position advertised below must describe the *chapter*, not
        # the whole book: the lockscreen shows elapsed/remaining of the
        # item being played and validates SetPosition against these values.
        chapter_len = int(ch.get("duration_ns") or 0) if ch else 0
        if chapter_len > 0:
            meta["mpris:length"] = GLib.Variant("x", chapter_len // 1000)
        art = self._artwork_path()
        if art:
            meta["mpris:artUrl"] = GLib.Variant("s", "file://" + art)
        return GLib.Variant("a{sv}", meta)

    def _artwork_path(self):
        c = self.controller
        if c.book:
            for candidate in (c.book.cover_file, c.book.cover_embedded_cache,
                              c.book.cover_online_cache):
                if candidate and os.path.isfile(candidate):
                    return os.path.abspath(candidate)
        try:
            from .artwork import default_artwork_path
            return default_artwork_path()
        except Exception:
            return None

    def _player_get(self, conn, sender, path, iface, prop):
        GLib = self.GLib
        c = self.controller
        getters = {
            "PlaybackStatus": lambda: GLib.Variant("s", self._playback_status()),
            "LoopStatus": lambda: GLib.Variant("s", self._loop_status()),
            "Rate": lambda: GLib.Variant("d", float(c.speed)),
            "Shuffle": lambda: GLib.Variant("b", False),
            "Metadata": self._metadata_variant,
            "Volume": lambda: GLib.Variant("d", float(c.settings.get("audio", "volume"))),
            "Position": lambda: GLib.Variant("x", int(self._position_us())),
            "MinimumRate": lambda: GLib.Variant("d", 0.5),
            "MaximumRate": lambda: GLib.Variant("d", 3.0),
            "CanGoNext": lambda: GLib.Variant("b", True),
            "CanGoPrevious": lambda: GLib.Variant("b", True),
            "CanPlay": lambda: GLib.Variant("b", c.book is not None),
            "CanPause": lambda: GLib.Variant("b", c.book is not None),
            "CanSeek": lambda: GLib.Variant("b", c.book is not None),
            "CanControl": lambda: GLib.Variant("b", True),
        }
        fn = getters.get(prop)
        return fn() if fn else GLib.Variant("b", False)

    def _chapter_start_ns(self):
        ch = self.controller.current_chapter()
        return int(ch.get("book_start_ns") or 0) if ch else 0

    def _position_us(self):
        """MPRIS Position is the position *within the current track*."""
        c = self.controller
        if not c.book:
            return 0
        return max(0, int((c.book_ns - self._chapter_start_ns()) // 1000))

    def _loop_status(self):
        mapping = {"off": "None", "chapter": "Track", "file": "Track", "book": "Playlist"}
        return mapping.get(self.controller.repeat_mode, "None")

    def _player_set(self, conn, sender, path, iface, prop, value):
        c = self.controller
        if prop == "Volume":
            c.set_volume(float(value.unpack()))
        elif prop == "Rate":
            c.set_speed(float(value.unpack()))
        elif prop == "LoopStatus":
            rev = {"None": "off", "Track": "chapter", "Playlist": "book"}
            c.set_repeat(rev.get(str(value.unpack()), "off"))
        return True

    def _player_call(self, conn, sender, path, iface, method, params, invocation):
        c = self.controller
        try:
            if method == "Play":
                c.play()
            elif method == "Pause":
                c.pause("mpris")
            elif method == "PlayPause":
                c.toggle()
            elif method == "Stop":
                c.stop()
            elif method == "Next":
                c.next_chapter()
            elif method == "Previous":
                c.previous_chapter()
            elif method == "Seek":
                c.seek_relative(int(params.unpack()[0]) * 1000)
            elif method == "SetPosition":
                track, pos = params.unpack()
                if str(track) == self._track_path():
                    pos = max(0, int(pos))
                    # MPRIS speaks microseconds within the current track.
                    c.seek_book(self._chapter_start_ns() + pos * 1000)
            elif method == "OpenUri":
                self._open_uri(str(params.unpack()[0]))
            invocation.return_value(None)
        except Exception as exc:
            invocation.return_dbus_error("org.nuxel.BookPlayer.Error", str(exc))

    def _open_uri(self, uri):
        if uri.startswith("file://"):
            from urllib.parse import unquote, urlparse
            path = unquote(urlparse(uri).path)
            if self.controller.callbacks and self.controller.callbacks.on_event:
                self.controller.callbacks.on_event("open_path", path)

    # -------------------------------------------------------------- publishing
    def publish(self):
        """Emit PropertiesChanged for the values the spec says to signal.

        Position is deliberately excluded (MPRIS 2.2 dead-property rule); a
        Seeked signal is emitted when the position changed by more than a
        second without playback advancing.  Unchanged state is not re-emitted
        so idle players never spam the bus.
        """
        try:
            changed = {
                "PlaybackStatus": self.GLib.Variant("s", self._playback_status()),
                "Metadata": self._metadata_variant(),
                "Rate": self.GLib.Variant("d", float(self.controller.speed)),
            }
            if self._last_publish is not None:
                changed = {k: v for k, v in changed.items()
                           if not (self._last_publish.get(k) is not None
                                   and v.equal(self._last_publish[k]))}
            self._last_publish = {
                "PlaybackStatus": self.GLib.Variant("s", self._playback_status()),
                "Metadata": self._metadata_variant(),
                "Rate": self.GLib.Variant("d", float(self.controller.speed)),
            }
            if changed:
                self._emit(PLAYER_IFACE, changed)
        except Exception:
            pass

    def seeked(self, position_us):
        try:
            self._bus.emit_signal(None, self.path, PLAYER_IFACE, "Seeked",
                                  self.GLib.Variant("(x)", (int(position_us),)))
        except Exception:
            pass

    def shutdown(self):
        try:
            if self._reg_root:
                self._bus.unregister_object(self._reg_root)
            if self._reg_player:
                self._bus.unregister_object(self._reg_player)
            if self._name_id:
                self.Gio.bus_unown_name(self._name_id)
        except Exception:
            pass
