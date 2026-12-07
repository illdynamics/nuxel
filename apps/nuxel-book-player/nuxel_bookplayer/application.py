"""Adw.Application shell for Nuxel Book Player."""
import os
import subprocess
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gst", "1.0")
from gi.repository import Gtk, Adw, Gdk, Gio, GLib, Gst  # noqa: E402

from . import APP_ID, APP_NAME, APP_VERSION, locale  # noqa: E402
from .db import Database  # noqa: E402
from .repository import Repository  # noqa: E402
from .settings import Settings  # noqa: E402
from .paths import (database_path, artwork_cache_dir, thumbnail_cache_dir,  # noqa: E402
                    log_dir, ensure_private)
from .artwork import ArtworkCache  # noqa: E402
from .library import LibraryService  # noqa: E402
from .engine import PlaybackEngine, AudioSettings  # noqa: E402
from .controller import PlaybackController, ControllerCallbacks  # noqa: E402
from . import interruptions  # noqa: E402

CSS_FILE = Path(__file__).resolve().parent.parent / "data" / "nuxel-bookplayer.css"


def _css_path():
    env = os.environ.get("NUXEL_BOOKPLAYER_CSS")
    if env and os.path.isfile(env):
        return env
    candidates = [
        Path("/usr/share/nuxel-bookplayer/nuxel-bookplayer.css"),
        Path("/usr/share/nuxel-bookplayer/data/nuxel-bookplayer.css"),
        CSS_FILE,
        Path(__file__).resolve().parent / "nuxel-bookplayer.css",
    ]
    for c in candidates:
        if c.is_file():
            return c
    return None


class BookPlayerApplication(Adw.Application):
    def __init__(self, argv=None):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE
                         | Gio.ApplicationFlags.HANDLES_OPEN)
        GLib.set_application_name(APP_NAME)
        GLib.set_prgname("nuxel-bookplayer")
        Gst.init(None)
        self.db = None
        self.repo = None
        self.settings = None
        self.artwork = None
        self.library = None
        self.engine = None
        self.controller = None
        self.mpris = None
        self.window = None
        self.main_window_cls = None
        self._inhibit = None
        self._inhibit_timer = None
        self._callwatcher = None
        self._sleepwatch = None
        self._headphone = None
        self._background = False
        self._quitting = False
        self._pending_args = {}
        self._pending_revision = 0
        self._cli_revision = 0
        self._last_sink_signature = None
        self.set_accels_for_action("app.quit", ["<Control>q"])
        # ``handle-local-options`` does not receive argv[0]; the forwarding
        # instance packs this variable with the environment so the primary can
        # reproduce the full command line identically.
        try:
            import sys as _sys
            os.environ["NUXEL_BOOKPLAYER_ARGV0"] = _sys.argv[0] or "nuxel-bookplayer"
        except Exception:
            pass
        self._register_actions()
        self._register_remap_listener()

    # ------------------------------------------------------------- actions
    def _register_actions(self):
        simple = {
            "play-pause": lambda *a: self.controller.toggle() if self.controller else None,
            "play": lambda *a: self.controller.play() if self.controller else None,
            "pause": lambda *a: self.controller.pause("action") if self.controller else None,
            "rewind-short": lambda *a: self._seek(-self.settings.skip_short_ns()),
            "forward-short": lambda *a: self._seek(self.settings.skip_short_ns()),
            "rewind-long": lambda *a: self._seek(-self.settings.skip_long_ns()),
            "forward-long": lambda *a: self._seek(self.settings.skip_long_ns()),
            "prev-chapter": lambda *a: self.controller.previous_chapter(),
            "next-chapter": lambda *a: self.controller.next_chapter(),
            "prev-file": lambda *a: self.controller.previous_file(),
            "next-file": lambda *a: self.controller.next_file(),
            "bookmark": lambda *a: self._quick_bookmark(),
            "search": lambda *a: self.window.activate_search() if self.window else None,
            "refresh": lambda *a: self.window.start_scan() if self.window else None,
            "preferences": lambda *a: self.window.open_preferences() if self.window else None,
            "open-file": lambda *a: self.window.open_file_dialog() if self.window else None,
            "quit": lambda *a: self.quit_app(),
            "minimize-player": lambda *a: self.window.toggle_mini_player() if self.window else None,
            "speed-up": lambda *a: self._nudge_speed(0.1),
            "speed-down": lambda *a: self._nudge_speed(-0.1),
            "sleep-timer": lambda *a: self.window.show_sleep_dialog() if self.window else None,
            "toggle-lock": lambda *a: self.window.toggle_control_lock() if self.window else None,
        }
        for name, fn in simple.items():
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", fn)
            self.add_action(action)
        self.set_accels_for_action("app.play-pause", ["space"])
        self.set_accels_for_action("app.rewind-short", ["Left"])
        self.set_accels_for_action("app.forward-short", ["Right"])
        self.set_accels_for_action("app.rewind-long", ["<Shift>Left"])
        self.set_accels_for_action("app.forward-long", ["<Shift>Right"])
        self.set_accels_for_action("app.bookmark", ["<Control>b"])
        self.set_accels_for_action("app.search", ["<Control>f"])
        self.set_accels_for_action("app.refresh", ["<Control>r"])
        self.set_accels_for_action("app.preferences", ["<Control>comma"])
        self.set_accels_for_action("app.open-file", ["<Control>o"])
        self.set_accels_for_action("app.prev-chapter", ["<Control>Left"])
        self.set_accels_for_action("app.next-chapter", ["<Control>Right"])

    def _seek(self, delta):
        if self.controller:
            self.controller.seek_relative(delta)

    def _nudge_speed(self, delta):
        if self.controller:
            self.controller.set_speed(round(min(3.0, max(0.5, self.controller.speed + delta)), 2))

    def _quick_bookmark(self):
        if self.window:
            self.window.quick_bookmark()

    # ------------------------------------------------------------- lifecycle
    def _register_remap_listener(self):
        """Accept a second invocation's command line and forward it to the
        running instance instead of starting a competing player."""
        try:
            hold = self.register(None)
            hold.hold()
            self._name_hold = hold
        except Exception:
            self._name_hold = None
        try:
            self.connect("command-line", self._on_remap_command_line)
        except TypeError:
            pass

    def _on_remap_command_line(self, app, command_line):
        return self._handle_command_line(command_line)

    def _run_detached(self, fn, *args):
        """Run a long operation in its own process (never on the app's loop)."""
        import multiprocessing
        import sys
        try:
            ctx = multiprocessing.get_context("fork")
            proc = ctx.Process(target=fn, args=args, daemon=False,
                               name="nbp-pipeline-test")
            proc.start()
            return proc
        except Exception as exc:
            print(f"DETACHED_FAILED {exc!r}", file=sys.stderr, flush=True)
            return None

    def _handle_command_line(self, command_line):
        """Handle a (forwarded) command line identically in both instances.

        A secondary invocation is forwarded to this primary instance through
        ``org.gtk.Application.CommandLine``; the same options also reach
        ``handle-local-options``.  Either way the *last* forwarded command line
        wins, so a slow/stale forward can never act after a newer one.
        """
        argv = list(command_line.get_arguments())
        opts = self._parse_args(argv[1:])
        if opts.get("version"):
            command_line.print_literal("%s\n", APP_VERSION)
            return 0
        if opts.get("help"):
            from .cli import HELP_TEXT
            command_line.print_literal("%s\n", HELP_TEXT)
            return 0
        if opts.get("diagnostics"):
            from .cli import diagnostics_text
            command_line.print_literal("%s\n", diagnostics_text())
            return 0
        if opts.get("play_pipeline_test"):
            from .cli import pipeline_test
            self._run_detached(pipeline_test, opts["play_pipeline_test"])
            command_line.print_literal("pipeline test started in a separate process\n")
            return 0
        self._cli_revision += 1
        self._pending_args = opts
        if self.window is None:
            self.activate()
        else:
            self._raise()
        GLib.idle_add(self._consume_pending_args)
        return 0

    def do_handle_local_options(self, options):
        """CLI bridge for a running instance (GTK4/GIO does not deliver
        ``command-line`` to the primary instance here).

        ``options`` carries the caller's argv after ``argv[0]``; ``argv[0]``
        comes from the environment the caller packed.  -1 means "not handled,
        continue normal startup"; anything else is the process exit status.
        """
        try:
            args = list(options.get_value("argv").unpack()) if options.contains("argv") else []
        except Exception:
            args = []
        # A bare activation (Home tap / ``Activate`` without arguments) is not
        # a command line: let the default handler present the window.
        if not args:
            return -1
        opts = self._parse_args([str(a) for a in args])
        if not opts:
            return -1
        if opts.get("version"):
            print(APP_VERSION, flush=True)
            return 0
        if opts.get("help"):
            from .cli import HELP_TEXT
            print(HELP_TEXT, flush=True)
            return 0
        if opts.get("diagnostics"):
            from .cli import diagnostics_text
            print(diagnostics_text(), flush=True)
            return 0
        if opts.get("play_pipeline_test"):
            from .cli import pipeline_test
            self._run_detached(pipeline_test, opts["play_pipeline_test"])
            return 0
        self._cli_revision += 1
        revision = self._cli_revision
        self._pending_args = opts
        self._pending_revision = revision
        if self.window is not None:
            self._raise()
        GLib.idle_add(self._consume_pending_args)
        return 0

    def do_startup(self):
        Adw.Application.do_startup(self)
        locale.init()
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.PREFER_DARK)
        # Do not touch GtkSettings:gtk-application-prefer-dark-theme: libadwaita
        # reports it as unsupported and it overrides the user's theme choice.
        self._install_css()
        self._ensure_icon_theme()
        ensure_private(log_dir())
        try:
            self.db = Database(database_path())
        except Exception as exc:
            self._fatal_db(exc)
            return
        self.repo = Repository(self.db)
        self.settings = Settings(db=self.db)
        self.artwork = ArtworkCache(artwork_cache_dir(), thumbnail_cache_dir())
        self.library = LibraryService(self.repo, self.artwork)
        self._apply_theme()
        self.initial_volume_cache = self.settings.get("audio", "volume")

    def _ensure_icon_theme(self):
        """Regenerate the hicolor icon cache quietly when our icon was installed
        after the cache was built (fresh package install in a running session)."""
        icon = "/usr/share/icons/hicolor/512x512/apps/org.nuxel.BookPlayer.png"
        try:
            if os.path.isfile(icon) and os.access("/usr/share/icons/hicolor", os.W_OK):
                subprocess.run(["gtk-update-icon-cache", "-q", "-t",
                                "/usr/share/icons/hicolor"],
                               capture_output=True, timeout=10)
        except Exception:
            pass

    def _fatal_db(self, exc):
        dlg = Adw.MessageDialog(heading="Database could not be opened",
                                body=str(exc))
        dlg.add_response("quit", "Quit")
        dlg.connect("response", lambda *a: self.quit())
        dlg.present()
        self.db = None

    def do_activate(self):
        if self.db is None:
            return
        if self.window is None:
            self._build_session()
        self._background = False
        self.window.present()

    def _build_session(self):
        if getattr(self, "_building_session", False):
            return
        self._building_session = True
        try:
            self._build_session_inner()
        finally:
            self._building_session = False

    def _build_session_inner(self):
        from .ui.main_window import MainWindow
        self.engine = PlaybackEngine(settings=self._audio_settings())
        cbs = ControllerCallbacks()
        self.controller = PlaybackController(self.engine, self.repo, self.settings, cbs)
        self.main_window_cls = MainWindow
        self.window = MainWindow(self)
        cbs.on_state = self.window.on_engine_state
        cbs.on_progress = self.window.on_progress
        cbs.on_event = self.window.on_controller_event
        cbs.on_error = self.window.on_error
        cbs.on_book_changed = self.window.on_book_changed
        self._start_mpris()
        self._start_interruptions()
        self.window.connect("close-request", self._on_close_request)
        self._maybe_restore_last()
        if self.settings.get("library", "auto_refresh"):
            GLib.timeout_add(800, self._auto_scan)
        if self._pending_args:
            GLib.idle_add(self._consume_pending_args)
        self.db.set_app_stat("last_launch_ns", __import__("time").time_ns())

    def _auto_scan(self):
        if self.repo.roots():
            self.window.start_scan(quiet=True)
        return False

    def _maybe_restore_last(self):
        if not self.settings.get("general", "restore_last_book"):
            return
        last = self.db.app_stat("last_book_id")
        if last and self.repo.book(last):
            autoplay = self.settings.get("general", "autoplay_on_start")
            self.controller.open_book(last, autoplay=autoplay)
            self.window.show_player(animate=False)
            if self.settings.get("general", "startup_view") == "library":
                self.window.show_library()

    # ------------------------------------------------------------- command line
    def do_command_line(self, command_line):
        return self._handle_command_line(command_line)

    def _parse_args(self, args):
        from .cli import coerce_options, parse_arguments
        try:
            ns = parse_arguments(args)
        except SystemExit:
            return {}
        return coerce_options(ns.__dict__)

    def _consume_pending_args(self):
        opts = self._pending_args or {}
        revision = getattr(self, "_pending_revision", 0)
        self._pending_args = {}
        if revision and revision != self._cli_revision:
            # A newer command line superseded this one before it ran.
            return False
        c = self.controller
        if not c:
            return False
        from .cli import pending_options
        for action, value in pending_options(opts):
            try:
                self._run_cli_action(action, value)
            except Exception as exc:  # a bad command must never kill the app
                print(f"CLI_ACTION_FAILED {action}: {exc!r}", file=__import__("sys").stderr)
        return False

    def _run_cli_action(self, action, value):
        c = self.controller
        NS = 1_000_000_000
        if action == "add_roots":
            for folder in value:
                self.repo.add_root(folder)
        elif action == "scan":
            self.window.start_scan()
        elif action == "open":
            self.window.open_path(value)
        elif action == "play":
            c.play()
        elif action == "pause":
            c.pause("cli")
        elif action == "resume":
            c.play()
        elif action == "seek_relative":
            c.seek_relative(int(round(value * NS)))
        elif action == "seek_absolute":
            c.seek_book(int(round(value * NS)))
        elif action == "bookmark":
            self.window.quick_bookmark()
        elif action == "set_speed":
            c.set_speed(float(value))
        elif action == "minimize":
            self.window.step_down()

    def do_open(self, files, n_files, hint):
        if self.window is None:
            self.activate()
        for gfile in files:
            path = gfile.get_path()
            if path:
                self.window.open_path(path)
        return 0

    # ------------------------------------------------------------- MPRIS/inhibit
    def _start_mpris(self):
        if not self.settings.get("integration", "mpris"):
            return
        try:
            from .mpris import MprisService
            self.mpris = MprisService(self.controller, on_quit=self.quit_app,
                                      bus=Gio.bus_get_sync(Gio.BusType.SESSION, None))
            self.mpris.raise_callback = self._raise
        except Exception as exc:
            import sys
            print("MPRIS_FAIL", repr(exc), file=sys.stderr)
            self.window.toast(f"Media integration unavailable: {exc}")

    def _raise(self):
        self._background = False
        if self.window:
            self.window.present()

    def _start_interruptions(self):
        integ = self.settings.get("integration")
        if integ.get("audio_interruptions", True):
            self._callwatcher = interruptions.CallWatcher(
                on_call_start=lambda: self.controller.interrupt("call"),
                on_call_end=lambda: self.controller.resume_after_interruption("call"))
            self._callwatcher.start()
            self._sleepwatch = interruptions.LogindSleepWatcher(
                on_suspend=lambda: self.controller.handle_suspend(),
                on_resume=lambda: self.controller.handle_resume_from_suspend())
            self._sleepwatch.start()
            self._headphone = interruptions.HeadphoneWatcher(self._sink_changed)
            self._headphone.start()

    def _sink_changed(self, signature):
        if signature == self._last_sink_signature:
            return
        previous = self._last_sink_signature
        self._last_sink_signature = signature
        if previous is not None and self.settings.get("playback", "pause_on_headphones_out") \
                and self.window is not None:
            GLib.idle_add(self._after_sink_change)

    def _after_sink_change(self):
        if self.controller and self.controller.engine.state == "playing":
            self.window.toast("Audio output changed — playback paused")
            self.controller.interrupt("output_change")
        return False

    def _update_inhibit(self, playing):
        if not self.settings.get("integration", "inhibit_sleep"):
            interruptions.release_inhibit(self._inhibit)
            self._inhibit = None
            return
        if playing and self._inhibit is None:
            self._inhibit = interruptions.inhibit_sleep_on_play()
        elif not playing and self._inhibit is not None:
            interruptions.release_inhibit(self._inhibit)
            self._inhibit = None

    # ----------------------------------------------------------------- theme
    def _install_css(self):
        path = _css_path()
        self._css_provider = Gtk.CssProvider()
        if path:
            try:
                self._css_provider.load_from_path(str(path))
            except GLib.Error:
                pass
        display = Gdk.Display.get_default()
        if display:
            Gtk.StyleContext.add_provider_for_display(
                display, self._css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def _apply_theme(self):
        general = self.settings.get("general")
        sm = Adw.StyleManager.get_default()
        theme = general.get("theme", "system")
        sm.set_color_scheme({"dark": Adw.ColorScheme.FORCE_DARK,
                             "light": Adw.ColorScheme.FORCE_LIGHT}.get(
                                 theme, Adw.ColorScheme.DEFAULT))
        accent = general.get("accent") or "#00DFF7"
        try:
            self._css_provider.load_from_data(
                (":root { --nbp-accent: %s; }" % accent).encode()
                if not _css_path() else
                (":root { --nbp-accent: %s; }" % accent).encode(),
                -1)
        except Exception:
            pass
        if self.window is not None:
            self.window.refresh_theme_classes()

    def refresh_accent_css(self):
        """Reload the base CSS and override the accent variable."""
        self._install_css()
        accent = self.settings.get("general", "accent") or "#00DFF7"
        try:
            p = Gtk.CssProvider()
            p.load_from_data((":root { --nbp-accent: %s; }" % accent).encode(), -1)
            display = Gdk.Display.get_default()
            if display:
                Gtk.StyleContext.add_provider_for_display(
                    display, p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
            self._accent_provider = p
        except Exception:
            pass

    def _audio_settings(self):
        a = self.settings.get("audio")
        return AudioSettings(
            speed=1.0,
            pitch_preserve=a.get("pitch_preserve", True),
            pitch_semitones=a.get("pitch_semitones", 0.0),
            volume=a.get("volume", 0.85),
            boost_db=a.get("boost_db", 0.0),
            preamp_db=a.get("preamp_db", 0.0),
            eq_enabled=a.get("eq_enabled", False),
            eq_bands=a.get("eq_bands"),
            eq_preamp_db=a.get("eq_preamp_db", 0.0),
            compressor=a.get("compressor", False),
            limiter=a.get("limiter", True),
            normalize=a.get("normalize", False),
            pan=a.get("pan", 0.0),
            mono=a.get("mono", False),
            output_device=a.get("output_device") or None,
            gapless=a.get("gapless", True),
            highpass_hz=a.get("highpass_hz", 0),
            lowpass_hz=a.get("lowpass_hz", 0),
            silence_skip=a.get("silence_skip", False),
        )

    def reload_audio(self):
        if self.controller:
            self.controller.set_audio_settings(self._audio_settings())

    # ------------------------------------------------------------- close/quit
    def _on_close_request(self, window):
        if self.settings.get("general", "close_to_background") and \
                self.controller and self.controller.engine.state in ("playing", "buffering"):
            self._background = True
            window.set_visible(False)
            self.window.toast_background()
            return True
        self.quit_app()
        return True

    def quit_app(self):
        if self._quitting:
            return
        self._quitting = True
        try:
            if self.controller:
                self.controller.finalize()
        except Exception:
            pass
        for obj in (self._callwatcher, self._sleepwatch, self._headphone):
            try:
                if obj:
                    obj.stop()
            except Exception:
                pass
        interruptions.release_inhibit(self._inhibit)
        if self.mpris:
            try:
                self.mpris.shutdown()
            except Exception:
                pass
        if self.db:
            try:
                self.db.checkpoint()
                self.db.close()
            except Exception:
                pass
        self.quit()

    def show_window_from_background(self):
        self._background = False
        if self.window:
            self.window.present()
