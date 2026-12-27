"""External interruptions: telephone calls, suspend and device changes.

We observe Nuxel's own signals without touching system configuration:

* telephony call state from Nuxel's telephony owner ``nl.nuxel.Radio1``
  (``GetCalls`` + ``CallStateChanged``) on the Nuxel system bus.  This is the
  real service Nuxel uses; ModemManager/oFono are not assumed to exist.
* ``org.freedesktop.login1`` ``PrepareForSleep`` on the *system* bus for
  suspend/resume.
* audio sink/card changes (e.g. headphone removal) via ``pactl subscribe``.

Everything degrades gracefully: if a signal source is absent, nothing happens
and the manual controls remain available.
"""
import subprocess
import threading

NS = 1_000_000_000


RADIO1_SERVICE = "nl.nuxel.Radio1"
RADIO1_PATH = "/nl/nuxel/Radio1"
RADIO1_IFACE = "nl.nuxel.Radio1"
# Nuxel's own telephony owner publishes GetCalls()/CallStateChanged through the
# Radio1 bridge.  These states mean "audio must be yielded to the call".
ACTIVE_CALL_STATES = frozenset(("incoming", "ringing", "active", "dialing",
                                "alerting", "held"))
INACTIVE_CALL_STATES = frozenset(("idle", "ended", "failed", "disconnected"))


def parse_call_states(value):
    """Normalise GetCalls()/CallStateChanged payloads into a state list.

    The signal carries ``a(ussb)`` on Nuxel (id, state, number, conference)
    while older/foreign implementations may send ``a(uss)`` or ``a(us)``.
    Returns a list of lowercase state strings.
    """
    states = []
    if value is None:
        return states
    if isinstance(value, str):
        return [value.casefold()]
    if isinstance(value, (list, tuple)):
        items = value
    else:
        try:
            items = value.unpack()
        except Exception:
            return states
    if isinstance(items, str):
        return [items.casefold()]
    for item in items:
        if isinstance(item, str):
            states.append(item.casefold())
            continue
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            states.append(str(item[1]).casefold())
    return states


class CallWatcher:
    """Event-driven telephony observer for Nuxel's real telephony service.

    Subscribes to ``nl.nuxel.Radio1`` ``CallStateChanged`` on the system bus and
    reads the current state with ``GetCalls`` at start-up.  Selection of the
    system bus follows ``NUXEL_SYSTEM_BUS`` / the same default the rest of Nuxel
    uses (``unix:path=/run/nuxel-wayland/bus``), falling back to the standard
    system bus.  If Radio1 is unavailable nothing is reported: we never guess
    from ModemManager/oFono presence, which would pause playback on phones
    without those daemons.
    """

    def __init__(self, on_call_start, on_call_end, interval_s=3.0):
        self.on_call_start = on_call_start
        self.on_call_end = on_call_end
        self.interval_s = interval_s
        self._stop = threading.Event()
        self._thread = None
        self._active = False
        self._loop = None
        self._bus = None
        self._sub = None
        self._retry_timer = None

    def start(self):
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="nbp-callwatch",
                                        daemon=True)
        self._thread.start()

    # -- bus ---------------------------------------------------------------
    @staticmethod
    def _system_bus():
        import os
        from gi.repository import Gio
        address = os.environ.get("NUXEL_SYSTEM_BUS")
        candidates = [address] if address else []
        candidates += ["unix:path=/run/nuxel-wayland/bus", None]
        for addr in candidates:
            try:
                if addr:
                    return Gio.DBusConnection.new_for_address_sync(
                        addr, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT |
                        Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
                        None, None)
                return Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            except Exception:
                continue
        return None

    def _run(self):
        from gi.repository import GLib
        self._loop = GLib.MainLoop()
        try:
            self._bus = self._system_bus()
            if self._bus is None:
                return
            self._sub = self._bus.signal_subscribe(
                RADIO1_SERVICE, RADIO1_IFACE, "CallStateChanged", RADIO1_PATH,
                None, 0, self._on_signal)
            self._refresh_initial()
            self._loop.run()
        except Exception:
            return

    def _refresh_initial(self):
        try:
            result = self._bus.call_sync(
                RADIO1_SERVICE, RADIO1_PATH, RADIO1_IFACE, "GetCalls",
                None, None, 0, 4000, None)
            self._apply(parse_call_states(result.unpack()[0]))
        except Exception:
            # Service not up yet; the signal subscription will cover it.
            pass

    def _on_signal(self, _conn, sender, path, iface, signal, params):
        if signal != "CallStateChanged":
            return
        try:
            states = parse_call_states(params.unpack()[0])
        except Exception:
            return

        def deliver():
            self._apply(states)
            return False
        try:
            from gi.repository import GLib
            GLib.idle_add(deliver)
        except Exception:
            pass

    def _apply(self, states):
        active = any(s in ACTIVE_CALL_STATES for s in states)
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
            from gi.repository import GLib
            GLib.idle_add(run)
        except Exception:
            t = threading.Thread(target=fn, daemon=True)
            t.start()

    def stop(self):
        self._stop.set()
        try:
            if self._bus and self._sub is not None:
                self._bus.signal_unsubscribe(self._sub)
        except Exception:
            pass
        try:
            if self._loop:
                self._loop.quit()
        except Exception:
            pass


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
            bus = CallWatcher._system_bus()
            self._bus = bus
            if bus is None:
                return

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
