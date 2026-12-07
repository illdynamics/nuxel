"""MPRIS2 media-player interface over the session D-Bus.

Implements org.mpris.MediaPlayer2 and org.mpris.MediaPlayer2.Player with the
methods/properties that lockscreens, notification daemons, GNOME/KDE media
controls and hardware media keys expect.  Also owns the media-key action
routing (play/pause/next/previous/stop) via org.mpris.MediaPlayer2.
"""
import dbus
import dbus.service
import dbus.mainloop.glib

from . import APP_NAME, MPRIS_NAME, MPRIS_PATH, ICON_NAME

ROOT_IFACE = "org.mpris.MediaPlayer2"
PLAYER_IFACE = "org.mpris.MediaPlayer2.Player"
PROPS_IFACE = "org.freedesktop.DBus.Properties"

NS = 1_000_000_000


class MprisService:
    """Bridges the controller to MPRIS2.  ``bus`` defaults to the session bus."""

    def __init__(self, controller, bus=None, app_path=None, notify=None, on_quit=None):
        dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
        self.controller = controller
        self.bus = bus or dbus.SessionBus()
        self.object_path = app_path or MPRIS_PATH
        self.notify = notify
        self.on_quit = on_quit
        self._object = None
        self._toc_generation = 0
        self.register()

    def register(self):
        service = self

        class Root(dbus.service.Object):
            def __init__(self, bus, path):
                super().__init__(bus, path)
                self._last_position = 0

            @dbus.service.method(ROOT_IFACE, in_signature="", out_signature="")
            def Raise(self):
                service._raise()

            @dbus.service.method(ROOT_IFACE, in_signature="", out_signature="")
            def Quit(self):
                if service.on_quit:
                    service.on_quit()

            @dbus.service.method(ROOT_IFACE, in_signature="s", out_signature="")
            def OpenUri(self, uri):
                service._open_uri(str(uri))

            @dbus.service.method("org.freedesktop.DBus.Properties", in_signature="ss",
                                 out_signature="v")
            def Get(self, interface, prop):
                return service._get_root_prop(str(prop))

            @dbus.service.method("org.freedesktop.DBus.Properties", in_signature="",
                                 out_signature="a{sv}")
            def GetAll(self, interface):
                names = ["Identity", "DesktopEntry", "CanQuit", "CanRaise",
                         "HasTrackList", "SupportedUriSchemes", "SupportedMimeTypes"]
                return dbus.Dictionary({n: service._get_root_prop(n) for n in names},
                                       signature="sv")

            @dbus.service.signal("org.freedesktop.DBus.Properties",
                                 signature="sa{sv}as")
            def PropertiesChanged(self, interface, changed, invalidated):
                return None

        class Player(dbus.service.Object):
            def __init__(self, bus, path):
                super().__init__(bus, path)

            @dbus.service.method(PLAYER_IFACE, in_signature="", out_signature="")
            def Play(self):
                service.controller.play()

            @dbus.service.method(PLAYER_IFACE, in_signature="", out_signature="")
            def Pause(self):
                service.controller.pause("mpris")

            @dbus.service.method(PLAYER_IFACE, in_signature="", out_signature="")
            def PlayPause(self):
                service.controller.toggle()

            @dbus.service.method(PLAYER_IFACE, in_signature="", out_signature="")
            def Stop(self):
                service.controller.stop()

            @dbus.service.method(PLAYER_IFACE, in_signature="x", out_signature="")
            def Seek(self, offset):
                service.controller.seek_relative(int(offset) * 1000, record=True)

            @dbus.service.method(PLAYER_IFACE, in_signature="ox", out_signature="")
            def SetPosition(self, track_id, position):
                if service._track_matches(str(track_id)):
                    service.controller.seek_book(int(position) * 1000)

            @dbus.service.method(PLAYER_IFACE, in_signature="s", out_signature="")
            def OpenUri(self, uri):
                service._open_uri(str(uri))

            @dbus.service.method(PLAYER_IFACE, in_signature="", out_signature="")
            def Next(self):
                service.controller.next_chapter()

            @dbus.service.method(PLAYER_IFACE, in_signature="", out_signature="")
            def Previous(self):
                service.controller.previous_chapter()

            @dbus.service.method("org.freedesktop.DBus.Properties", in_signature="ss",
                                 out_signature="v")
            def Get(self, interface, prop):
                return service._get_player_prop(str(prop))

            @dbus.service.method("org.freedesktop.DBus.Properties", in_signature="",
                                 out_signature="a{sv}")
            def GetAll(self, interface):
                names = ["PlaybackStatus", "LoopStatus", "Rate", "Shuffle", "Metadata",
                         "Volume", "Position", "MinimumRate", "MaximumRate",
                         "CanGoNext", "CanGoPrevious", "CanPlay", "CanPause",
                         "CanSeek", "CanControl"]
                return dbus.Dictionary({n: service._get_player_prop(n) for n in names},
                                       signature="sv")

            @dbus.service.method("org.freedesktop.DBus.Properties", in_signature="ssv",
                                 out_signature="")
            def Set(self, interface, prop, value):
                service._set_player_prop(str(prop), value)

            @dbus.service.signal("org.freedesktop.DBus.Properties",
                                 signature="sa{sv}as")
            def PropertiesChanged(self, interface, changed, invalidated):
                return None

            @dbus.service.signal(PLAYER_IFACE, signature="x")
            def Seeked(self, position):
                return None

        try:
            name = dbus.service.BusName(MPRIS_NAME, bus=self.bus,
                                        allow_replacement=True,
                                        replace_existing=True, do_not_queue=False)
        except dbus.exceptions.DBusException as exc:
            if "Name already taken" in str(exc) or "RequestName" in str(exc):
                raise RuntimeError("another MPRIS instance is already running") from exc
            raise
        self._name = name
        self._root = Root(self.bus, self.object_path)
        self._player = Player(self.bus, self.object_path)
        self._root_iface = p_root = self._root
        self._player_iface = self._player
        self._signals = (Root, Player)

    # ----------------------------------------------------------- properties
    def _root_props(self):
        return {
            "Identity": APP_NAME,
            "DesktopEntry": ICON_NAME,
            "CanQuit": True,
            "CanRaise": True,
            "HasTrackList": False,
            "SupportedUriSchemes": dbus.Array(["file"], signature="s"),
            "SupportedMimeTypes": dbus.Array(
                ["audio/mpeg", "audio/mp4", "audio/ogg", "audio/flac",
                 "audio/x-wav", "audio/aiff", "audio/opus"], signature="s"),
        }

    def _get_root_prop(self, name):
        props = self._root_props()
        return props.get(name, dbus.String(""))

    def _playback_status(self):
        from . import engine as eng_mod
        state = self.controller.engine.state
        if state in (eng_mod.PLAYING, eng_mod.BUFFERING, eng_mod.SEEKING):
            return "Playing"
        if state in (eng_mod.PAUSED, eng_mod.INTERRUPTED):
            return "Paused"
        return "Stopped"

    def _track_id(self):
        c = self.controller
        if not c.book:
            return "/org/mpris/MediaPlayer2/TrackList/NoTrack"
        from .db import new_uuid  # noqa: F401  (kept for signature stability)
        return f"/org/nuxel/BookPlayer/track/{c.book.uuid}"

    def _metadata(self):
        c = self.controller
        if not c.book:
            return dbus.Dictionary({}, signature="sv")
        book = c.book
        ch = c.current_chapter()
        meta = {
            "mpris:trackid": dbus.ObjectPath(self._track_id()),
            "mpris:length": dbus.Int64(int(c.total_ns // 1000)),
            "xesam:title": dbus.String(book.display_title),
            "xesam:album": dbus.String(book.display_title),
        }
        artists = [book.author] if book.author else []
        if book.narrator:
            artists.append(f"Narrator: {book.narrator}")
        if artists:
            meta["xesam:artist"] = dbus.Array([dbus.String(a) for a in artists],
                                              signature="s")
        if book.genre:
            meta["xesam:genre"] = dbus.Array([dbus.String(book.genre)], signature="s")
        if ch and ch.get("title"):
            meta["xesam:comment"] = dbus.Array([dbus.String(ch["title"])], signature="s")
        art = self.artwork_path()
        if art:
            from pathlib import Path
            meta["mpris:artUrl"] = dbus.String(Path(art).resolve().as_uri())
        if book.series:
            meta["xesam:contentCreated"] = dbus.String(book.year or "")
        return dbus.Dictionary(meta, signature="sv")

    def artwork_path(self):
        from .artwork import default_artwork_path
        book = self.controller.book
        if book:
            for candidate in (book.cover_file, book.cover_embedded_cache,
                              book.cover_online_cache):
                if candidate:
                    import os
                    if os.path.isfile(candidate):
                        return candidate
        try:
            return default_artwork_path()
        except Exception:
            return None

    def _get_player_prop(self, name):
        c = self.controller
        from . import engine as eng_mod
        if name == "PlaybackStatus":
            return dbus.String(self._playback_status())
        if name == "LoopStatus":
            mapping = {"off": "None", "chapter": "Track", "file": "Track", "book": "Playlist"}
            return dbus.String(mapping.get(c.repeat_mode, "None"))
        if name == "Rate":
            return dbus.Double(float(c.speed))
        if name == "Shuffle":
            return dbus.Boolean(False)
        if name == "Metadata":
            return self._metadata()
        if name == "Volume":
            return dbus.Double(float(self.controller.settings.get("audio", "volume")))
        if name == "Position":
            return dbus.Int64(int(c.book_ns // 1000))
        if name == "MinimumRate":
            return dbus.Double(0.5)
        if name == "MaximumRate":
            return dbus.Double(3.0)
        if name == "CanGoNext":
            return dbus.Boolean(True)
        if name == "CanGoPrevious":
            return dbus.Boolean(True)
        if name == "CanPlay":
            return dbus.Boolean(c.book is not None)
        if name == "CanPause":
            return dbus.Boolean(c.book is not None)
        if name == "CanSeek":
            return dbus.Boolean(c.book is not None)
        if name == "CanControl":
            return dbus.Boolean(True)
        return dbus.Boolean(False)

    def _set_player_prop(self, name, value):
        c = self.controller
        if name == "Volume":
            c.set_volume(float(value))
        elif name == "Rate":
            c.set_speed(float(value))
        elif name == "LoopStatus":
            values = {v: k for k, v in {"off": "None", "chapter": "Track",
                                        "book": "Playlist"}.items()}
            c.set_repeat(values.get(str(value), "off"))

    # --------------------------------------------------------------- actions
    def _track_matches(self, track_id):
        return track_id == self._track_id()

    def _raise(self):
        if hasattr(self, "raise_callback") and self.raise_callback:
            self.raise_callback()

    def _open_uri(self, uri):
        if uri.startswith("file://"):
            from urllib.parse import unquote, urlparse
            path = unquote(urlparse(uri).path)
            if self.controller.callbacks and self.controller.callbacks.on_event:
                self.controller.callbacks.on_event("open_path", path)

    def _notify(self, prop, value):
        try:
            self._player.PropertiesChanged(PLAYER_IFACE,
                                          dbus.Dictionary({prop: value}, signature="sv"),
                                          dbus.Array([], signature="s"))
        except Exception:
            pass

    def publish(self, changed=None):
        """Push a property change to observers (state/progress/metadata/volume)."""
        try:
            status = dbus.String(self._playback_status())
            meta = self._metadata()
            pos = dbus.Int64(int(self.controller.book_ns // 1000))
            rate = dbus.Double(float(self.controller.speed))
            self._player.PropertiesChanged(
                PLAYER_IFACE,
                dbus.Dictionary({"PlaybackStatus": status, "Metadata": meta,
                                 "Position": pos, "Rate": rate}, signature="sv"),
                dbus.Array([], signature="s"))
        except Exception:
            pass

    def seeked(self, position_us):
        try:
            self._player.Seeked(dbus.Int64(int(position_us)))
        except Exception:
            pass

    def shutdown(self):
        try:
            self._player.remove_from_connection()
            self._root.remove_from_connection()
        except Exception:
            pass
