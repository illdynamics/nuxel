"""Nuxel Book Player — native GTK4 audiobook player.

Package-level identity constants.  Importing this module has no side effects:
GObject/GTK/GStreamer are only initialised by the entry points.
"""

APP_ID = "org.nuxel.BookPlayer"
APP_NAME = "Nuxel Book Player"
APP_VERSION = "1.0.0"
EXECUTABLE = "nuxel-bookplayer"
MPRIS_NAME = "org.mpris.MediaPlayer2.NuxelBookPlayer"
MPRIS_PATH = "/org/mpris/MediaPlayer2"
DBUS_PATH = "/org/nuxel/BookPlayer"
DBUS_IFACE = "org.nuxel.BookPlayer"
ICON_NAME = APP_ID

__all__ = [
    "APP_ID", "APP_NAME", "APP_VERSION", "EXECUTABLE", "MPRIS_NAME",
    "MPRIS_PATH", "DBUS_PATH", "DBUS_IFACE", "ICON_NAME",
]
