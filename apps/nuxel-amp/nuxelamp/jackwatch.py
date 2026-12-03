"""Jack/headphone insertion watch for Nuxel Amp (read-only extcon poll).

The S10+ CS47L93 (Madera) codec publishes the 3.5 mm jack through the
``madera-extcon`` node at ``/sys/class/extcon/<node>/state`` with the lines::

    MECHANICAL=1      # connector physically present
    MICROPHONE=0      # TRRS microphone ring grounded => no headset mic
    HEADPHONE=1       # left/right audio present

A microphone-free headphone set is ``(mechanical=True, mic=False, hp=True)``.

This module only *reads* that file (it is world-readable) and reports the
boolean "headphones are now plugged in".  It never writes audio routing: the
OS's nuxel-soundd already routes the codec; Amp only pauses/resumes playback.
"""
from gi.repository import GLib

EXTCON = "/sys/class/extcon"

def _read_jack(path):
    """Return True when headphones are mechanically plugged AND HP output present.

    Read defensively: a missing read or a malformed state is "not plugged" only
    when we cannot prove otherwise; on the very first read we return None so the
    caller does not mistake boot state for an unplug event.
    """
    try:
        raw = open(path, "r", encoding="utf-8").read()
    except OSError:
        return None
    vals = {}
    for line in raw.splitlines():
        if "=" in line:
            key, _, val = line.partition("=")
            vals[key.strip()] = val.strip()
    mechanical = vals.get("MECHANICAL")
    hp = vals.get("HEADPHONE")
    if mechanical is None and hp is None:
        return None
    return mechanical == "1" and hp == "1"

def find_extcon_state():
    """Locate the madera-extcon state file (first matching node wins)."""
    import os
    try:
        entries = sorted(os.listdir(EXTCON))
    except OSError:
        return None
    for name in entries:
        node = os.path.join(EXTCON, name)
        namef = os.path.join(node, "name")
        statef = os.path.join(node, "state")
        try:
            if "madera-extcon" not in open(namef, "r", encoding="utf-8").read():
                continue
            if os.path.exists(statef):
                return statef
        except OSError:
            continue
    return None

class JackWatch:
    """Polls the extcon headphone state on a GLib timer.

    callback(plugged: bool|None) is invoked once initially (with the current
    state, or None when it cannot be read) and then only when the boolean state
    changes, so the app sees a single unplug/replug edge without doing its own
    state comparison.
    """

    def __init__(self, callback, interval_ms=1000):
        self.callback = callback
        self.interval_ms = interval_ms
        self.path = find_extcon_state()
        self._last = None
        self._source = None
        if self.path:
            self._last = _read_jack(self.path)
            self.callback(self._last)
            self._source = GLib.timeout_add(self.interval_ms, self._poll)

    def _poll(self):
        if self.path is None:
            return False
        now = _read_jack(self.path)
        if now is not None and now != self._last:
            self._last = now
            self.callback(now)
        return True

    def close(self):
        if self._source:
            GLib.source_remove(self._source)
            self._source = None

    @property
    def available(self):
        return self.path is not None
