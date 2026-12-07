"""Command-line entry point.

``nuxel-bookplayer --version`` / ``--help`` / ``--diagnostics`` run without a
display.  All other commands talk to an already-running instance over the
GApplication/DBus single-instance channel (no duplicate players).
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys

from . import APP_ID, APP_NAME, APP_VERSION, EXECUTABLE, MPRIS_NAME


def finite_float(text):
    """argparse type: a finite float, otherwise a clean usage error."""
    try:
        value = float(text)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError(f"not a number: {text!r}")
    if not math.isfinite(value):
        raise argparse.ArgumentTypeError(f"must be a finite number: {text!r}")
    return value


def speed_float(text):
    value = finite_float(text)
    if not 0.5 <= value <= 3.0:
        raise argparse.ArgumentTypeError(f"speed must be between 0.5 and 3.0: {text!r}")
    return value


#: Reasons the controller treats as "do not auto-resume".
INTERRUPT_REASONS = ("interrupt", "suspend", "output_change", "call")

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
    p.add_argument("--play-pipeline-test", metavar="FILE",
                   help="decode FILE for a few seconds through the playback pipeline "
                        "and print the measured position (diagnostic)")
    p.add_argument("--open")
    p.add_argument("--import", dest="open")
    p.add_argument("--add-library", action="append")
    p.add_argument("--scan", action="store_true")
    p.add_argument("--play", action="store_true")
    p.add_argument("--pause", action="store_true")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--seek-relative", type=finite_float)
    p.add_argument("--seek-absolute", type=finite_float)
    p.add_argument("--set-speed", type=speed_float)
    p.add_argument("--bookmark", action="store_true")
    p.add_argument("--minimize", action="store_true")
    p.add_argument("paths", nargs="*")
    ns = p.parse_args(argv)
    if getattr(ns, "open", None) is None and ns.paths:
        ns.open = ns.paths[0]
    return ns


def coerce_options(opts):
    """Normalise a parsed command-line namespace/defaults dict.

    Guards the values again for command lines forwarded to a *running*
    instance, where argparse already validated them but the dict is consumed
    directly.  Invalid values disable that option instead of crashing.
    """
    out = dict(opts or {})
    for key in ("seek_relative", "seek_absolute"):
        value = out.get(key)
        if value is None:
            continue
        try:
            value = float(value)
        except (TypeError, ValueError):
            out[key] = None
            continue
        out[key] = value if math.isfinite(value) else None
    value = out.get("set_speed")
    if value is not None:
        try:
            value = float(value)
        except (TypeError, ValueError):
            out["set_speed"] = None
        else:
            out["set_speed"] = value if math.isfinite(value) and 0.5 <= value <= 3.0 else None
    return out


def pending_options(opts):
    """Map parsed options to the controller actions a command line requests.

    Returned as a list of ``(action, argument)`` so it can be unit tested
    without GTK.  ``open``/``play`` are deliberately exclusive: opening a book
    already requests playback and must never resume the previously selected
    book first.
    """
    opts = coerce_options(opts)
    actions = []
    folders = opts.get("add_library") or []
    if folders:
        actions.append(("add_roots", list(folders)))
    if folders or opts.get("scan"):
        actions.append(("scan", None))
    if opts.get("open"):
        actions.append(("open", opts["open"]))
    # Playback commands never target another book implicitly.
    has_open = bool(opts.get("open"))
    if opts.get("play") and not has_open:
        actions.append(("play", None))
    if opts.get("pause"):
        actions.append(("pause", None))
    if opts.get("resume") and not has_open:
        actions.append(("resume", None))
    if opts.get("seek_relative") is not None:
        actions.append(("seek_relative", opts["seek_relative"]))
    if opts.get("seek_absolute") is not None:
        actions.append(("seek_absolute", opts["seek_absolute"]))
    if opts.get("bookmark"):
        actions.append(("bookmark", None))
    if opts.get("set_speed") is not None:
        actions.append(("set_speed", opts["set_speed"]))
    if opts.get("minimize"):
        actions.append(("minimize", None))
    return actions


def pipeline_test(path, seconds=6.0):
    """Play ``path`` through the real engine for ``seconds`` without a display.

    Returns a JSON-ready dict with the observed state, position progress and the
    audio sink that was used.  Used to prove real decoding/audio routing.
    """
    import time as _time
    import gi
    gi.require_version("Gst", "1.0")
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gst, GLib
    from .engine import PlaybackEngine, AudioSettings
    Gst.init(None)
    states = []
    errors = []
    engine = PlaybackEngine(settings=AudioSettings())
    engine.callbacks.on_state_change = lambda s, d: states.append((s, d))
    engine.callbacks.on_error = lambda m, a: errors.append(m)
    engine.load(path, autoplay=True)
    ctx = GLib.MainContext.default()
    first = last = None
    t0 = _time.time()
    while _time.time() - t0 < float(seconds):
        ctx.iteration(False)
        _time.sleep(0.05)
        pos = engine.query_position()
        if pos is not None:
            if first is None:
                first = pos
            last = pos
    sink = getattr(engine, "dsp_sink", None)
    result = {
        "file": path,
        "state": engine.state,
        "detail": engine.detail,
        "sink": type(sink).__name__ if sink is not None else None,
        "sink_factory": getattr(engine, "_sink_factory", None),
        "first_position_ns": first,
        "last_position_ns": last,
        "advanced_ns": (last - first) if (first is not None and last is not None) else 0,
        "errors": errors[-3:],
        "states": [s for s, _ in states][-5:],
    }
    try:
        engine.shutdown()
    except Exception:
        pass
    return result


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
    if ns.play_pipeline_test:
        print(json.dumps(pipeline_test(ns.play_pipeline_test), indent=2))
        return 0
    try:
        __import__("gi")
        gi_ok = True
    except ImportError:
        gi_ok = False
    if not gi_ok:
        print("Nuxel Book Player needs PyGObject. Install python3-gobject (Fedora) or "
              "python3-gi (Debian/Ubuntu).", file=sys.stderr)
        return 2
    import faulthandler
    fh = None
    if os.environ.get("NUXEL_BOOKPLAYER_STARTUP_TRACE"):
        fh = open(os.path.join("/tmp", "nbp-fault-%d.log" % os.getpid()), "w")
        faulthandler.enable(file=fh, all_threads=True)
    try:
        from . import single_instance
        return single_instance.run(argv)
    finally:
        if fh:
            faulthandler.dump_traceback(file=fh, all_threads=True)
            fh.close()
