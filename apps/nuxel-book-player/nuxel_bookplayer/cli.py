"""Command-line entry point.

``nuxel-bookplayer --version`` / ``--help`` / ``--diagnostics`` run without a
display.  All other commands talk to an already-running instance over the
GApplication/DBus single-instance channel (no duplicate players).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

from . import APP_ID, APP_NAME, APP_VERSION, EXECUTABLE, MPRIS_NAME

HELP_TEXT = f"""{APP_NAME} {APP_VERSION}

Usage: {EXECUTABLE} [OPTIONS]

Options:
  --open PATH              Open an audiobook folder or audio file
  --add-library PATH       Add an audiobook root directory (repeatable)
  --scan                   Re-scan the library now
  --play                   Start or resume playback
  --pause                  Pause playback
  --resume                 Resume playback (applies smart rewind)
  --seek-relative SECONDS  Seek by a relative number of seconds (e.g. -10)
  --seek-absolute SECONDS  Seek to an absolute whole-book position in seconds
  --set-speed RATE         Set the playback rate (0.5 - 3.0)
  --bookmark               Create a bookmark at the current position
  --minimize               Start in the compact mini-player
  --diagnostics            Print an audio/database diagnostic report
  --version                Print the version and exit
  --help                   Show this help and exit

Running as a normal user is required; no root privileges are ever needed.
"""


def parse_arguments(argv):
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--help", action="store_true")
    p.add_argument("--version", action="store_true")
    p.add_argument("--diagnostics", action="store_true")
    p.add_argument("--open")
    p.add_argument("--import", dest="open")
    p.add_argument("--add-library", action="append")
    p.add_argument("--scan", action="store_true")
    p.add_argument("--play", action="store_true")
    p.add_argument("--pause", action="store_true")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--seek-relative", type=float)
    p.add_argument("--seek-absolute", type=float)
    p.add_argument("--set-speed", type=float)
    p.add_argument("--bookmark", action="store_true")
    p.add_argument("--minimize", action="store_true")
    p.add_argument("paths", nargs="*")
    ns = p.parse_args(argv)
    if getattr(ns, "open", None) is None and ns.paths:
        ns.open = ns.paths[0]
    return ns


def _run(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return (out.stdout or out.stderr or "").strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return f"<unavailable: {exc}>"


def diagnostics_text():
    from .paths import data_dir, config_dir, cache_dir, database_path, settings_path
    report = {
        "application": {"name": APP_NAME, "id": APP_ID, "version": APP_VERSION,
                        "python": sys.version.split()[0],
                        "executable": shutil.which(EXECUTABLE) or sys.argv[0]},
        "paths": {
            "data": str(data_dir()), "config": str(config_dir()),
            "cache": str(cache_dir()),
            "database_exists": os.path.isfile(database_path()),
            "settings_exists": os.path.isfile(settings_path()),
        },
        "mpris_name": MPRIS_NAME,
    }
    try:
        import gi
        gi.require_version("Gst", "1.0")
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gst, Gtk
        Gst.init(None)
        report["gstreamer"] = {"version": ".".join(str(x) for x in Gst.version()),
                               "plugins": {}}
        for name in ("playbin3", "playbin", "scaletempo", "scaletempo2",
                     "equalizer-nbands", "audioamplify", "audiodynamic",
                     "audiopanorama", "pulsesink", "pipewiresink", "alsasink",
                     "mpegaudioparse", "mpg123audiodec", "vorbisdec", "opusdec",
                     "flacdec", "wavparse", "aiffparse", "faad", "avdec_aac",
                     "qtdemux", "matroskademux", "opusenc", "lamemp3enc",
                     "audiocheblimit", "audiomixer"):
            report["gstreamer"]["plugins"][name] = Gst.ElementFactory.find(name) is not None
        report["gtk"] = {"gtk": f"{Gtk.get_major_version()}.{Gtk.get_minor_version()}."
                                f"{Gtk.get_micro_version()}"}
        try:
            gi.require_version("Adw", "1")
            from gi.repository import Adw
            report["gtk"]["libadwaita"] = f"{Adw.MAJOR_VERSION}.{Adw.MINOR_VERSION}"
        except Exception:
            report["gtk"]["libadwaita"] = None
    except Exception as exc:
        report["gstreamer"] = {"error": str(exc)}
    report["database"] = _db_health()
    report["audio_server"] = _run(["pactl", "info"])[:400]
    report["sinks"] = _run(["pactl", "list", "short", "sinks"])
    report["sink_inputs"] = _run(["pactl", "list", "short", "sink-inputs"])
    report["mpris_available"] = _mpris_present()
    return json.dumps(report, indent=2, ensure_ascii=False)


def _db_health():
    from .paths import database_path
    path = database_path()
    if not os.path.isfile(path):
        return {"present": False}
    try:
        from .db import Database
        db = Database(path)
        result = {"present": True, "integrity": db.integrity(),
                  "schema": db.one("PRAGMA user_version")[0],
                  "books": db.one("SELECT COUNT(*) FROM books")[0],
                  "size_bytes": os.path.getsize(path)}
        db.close()
        return result
    except Exception as exc:
        return {"present": True, "error": str(exc)}


def _mpris_present():
    try:
        out = subprocess.run(["busctl", "--user", "list", "--no-legend"],
                             capture_output=True, text=True, timeout=5).stdout
        return MPRIS_NAME in out
    except (OSError, subprocess.SubprocessError):
        return None


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ns = parse_arguments(argv)
    if ns.version:
        print(APP_VERSION)
        return 0
    if ns.help:
        print(HELP_TEXT)
        return 0
    if ns.diagnostics:
        print(diagnostics_text())
        return 0
    try:
        gi_ok = True
        import gi  # noqa: F401
    except ImportError:
        gi_ok = False
    if not gi_ok:
        print("Nuxel Book Player needs PyGObject. Install python3-gobject (Fedora) or "
              "python3-gi (Debian/Ubuntu).", file=sys.stderr)
        return 2
    from .application import BookPlayerApplication
    app = BookPlayerApplication()
    return app.run(argv)
