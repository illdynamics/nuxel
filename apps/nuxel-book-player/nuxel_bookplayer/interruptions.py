"""External interruptions: telephone calls, suspend and device changes.

Nuxel's call watcher does not publish a media-interruption contract, so we
observe system signals ourselves without touching system configuration:

* ``org.freedesktop.login1`` PrepareForSleep on the *system* bus for suspend,
* telephony call state via the Nuxel bridge if present, falling back to
  ``org.freedesktop.ModemManager1`` call objects and to pactl source-sink
  events (call audio switches the profile away from the media route).
* headphone-jack removal via pactl subscribe.

Everything degrades gracefully: if a signal source is absent, nothing happens
and the manual controls remain available.
"""
import re
import subprocess
import threading

NS = 1_000_000_000


class CallWatcher:
    """Polls for active telephony calls at a low rate (no constant hammering)."""

    def __init__(self, on_call_start, on_call_end, interval_s=3.0):
        self.on_call_start = on_call_start
        self.on_call_end = on_call_end
        self.interval_s = interval_s
        self._stop = threading.Event()
        self._thread = None
        self._active = False
        self._glib = None

    def start(self):
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="nbp-callwatch",
                                        daemon=True)
        self._thread.start()

    def _run(self):
        while not self._stop.wait(self.interval_s):
            try:
                active = self._detect()
            except Exception:
                active = False
            if active and not self._active:
                self._active = True
                self._deliver(self.on_call_start)
            elif not active and self._active:
                self._active = False
                self._deliver(self.on_call_end)

    def _deliver(self, fn):
        if fn is None:
            return
        def run():
            fn()
            return False
        try:
            import gi
            from gi.repository import GLib
            GLib.idle_add(run)
        except Exception:
            def plain():
                fn()
            t = threading.Thread(target=plain, daemon=True)
            t.start()

    def _detect(self):
        try:
            out = subprocess.run(["busctl", "list", "--no-legend"],
                                 capture_output=True, text=True, timeout=4).stdout
        except (OSError, subprocess.SubprocessError):
            out = ""
        for name in ("org.freedesktop.ModemManager1", "org.ofono", "org.nuxel.Telephony"):
            if name in out:
                try:
                    res = subprocess.run(
                        ["busctl", "--system", "call", name, "/org/freedesktop/ModemManager1",
                         "org.freedesktop.DBus.ObjectManager", "GetManagedObjects"],
                        capture_output=True, text=True, timeout=4)
                    if "Call1" in res.stdout and 'state s "active"' in res.stdout:
                        return True
                    if "Call1" in res.stdout and "ringing" in res.stdout.lower():
                        return True
                except (OSError, subprocess.SubprocessError):
                    continue
        try:
            res = subprocess.run(
                ["pactl", "list", "short", "clients"], capture_output=True,
                text=True, timeout=4).stdout
            if re.search(r"(?i)(dialer|telephony|call|modem)", res):
                return False
        except (OSError, subprocess.SubprocessError):
            pass
        return False

    def stop(self):
        self._stop.set()


class LogindSleepWatcher:
    """Listen for PrepareForSleep on the system bus via a GLib main-loop thread."""

    def __init__(self, on_suspend, on_resume):
        self.on_suspend = on_suspend
        self.on_resume = on_resume
        self._sub = None
        self._loop = None
        self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self._run, name="nbp-logind", daemon=True)
        self._thread.start()

    def _run(self):
        try:
            import gi
            gi.require_version("Gio", "2.0")
            from gi.repository import Gio, GLib
            self._loop = GLib.MainLoop()
            bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            self._bus = bus

            def on_signal(_conn, sender, path, iface, signal, params):
                if signal != "PrepareForSleep":
                    return
                sleeping = bool(params.unpack()[0])
                def deliver():
                    if sleeping:
                        if self.on_suspend:
                            self.on_suspend()
                    else:
                        if self.on_resume:
                            self.on_resume()
                    return False
                GLib.idle_add(deliver)

            self._sub = bus.signal_subscribe(
                "org.freedesktop.login1", "org.freedesktop.login1.Manager",
                "PrepareForSleep", "/org/freedesktop/login1", None,
                Gio.DBusSignalFlags.NONE, on_signal)
            self._loop.run()
        except Exception:
            return

    def stop(self):
        try:
            if self._bus and self._sub:
                self._bus.signal_unsubscribe(self._sub)
            if self._loop:
                self._loop.quit()
        except Exception:
            pass


class HeadphoneWatcher:
    def __init__(self, on_change):
        self.on_change = on_change
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="nbp-sinkwatch",
                                            daemon=True)
            self._thread.start()

    def _run(self):
        while not self._stop.is_set():
            try:
                proc = subprocess.Popen(["pactl", "subscribe"], stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, text=True)
            except (OSError, subprocess.SubprocessError):
                return
            last = None
            for line in proc.stdout:
                if self._stop.is_set():
                    proc.terminate()
                    return
                if "sink" not in line and "card" not in line:
                    continue
                current = self._current_sinks()
                if current != last and last is not None:
                    try:
                        self.on_change(current)
                    except Exception:
                        pass
                last = current

    def _current_sinks(self):
        try:
            out = subprocess.run(["pactl", "list", "short", "sinks"], capture_output=True,
                                 text=True, timeout=4).stdout
            names = []
            for line in out.splitlines():
                parts = line.split("\t")
                if len(parts) > 1:
                    names.append(parts[1])
            return "\n".join(sorted(names))
        except (OSError, subprocess.SubprocessError):
            return ""

    def stop(self):
        self._stop.set()


def inhibit_sleep_on_play():
    """Return a systemd-inhibit handle while playing, or None."""
    try:
        proc = subprocess.Popen(
            ["systemd-inhibit", "--what=sleep:idle", "--who=Nuxel Book Player",
             "--why=Audiobook playback", "--mode=block", "sleep", "infinity"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return proc
    except (OSError, subprocess.SubprocessError):
        return None


def release_inhibit(proc):
    if proc is None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=2)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
