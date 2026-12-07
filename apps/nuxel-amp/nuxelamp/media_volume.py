"""Nuxel-system media-volume client for Nuxel Amp (0-250% logical).

The authoritative state lives in /var/lib/nuxel/audio/media-volume.json and is
owned by services/nuxel-sound/nuxel_media_volume.py.  This client never keeps
its own volume authority: it reads the shared snapshot, writes through the
shared state (single canonical PipeWire sink value), and applies the software
gain ONCE in the audio pipeline.

Gain staging (single source of truth): the PipeWire default sink carries the
full 0..250% logical level (sink volume = pct%).  There is no separate player
gain; the player follows the sink, so music, notification cues and pow sounds
all obey the same level and never double-amplify.

The state directory is writable by the session user on the handset
(/var/lib/nuxel/audio is group-writable to nuxel-notifications, of which the
session user is a member).  If it is not writable (desktop/VM), the client
keeps a local mirror in NUXEL_AMP_DATA_DIR so the UI still works there; the
filesystem is the capability, no privilege escalation.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

SYSTEM_DIR = Path(os.environ.get("NUXEL_MEDIA_VOLUME_DIR", "/var/lib/nuxel/audio"))
STATE = SYSTEM_DIR / "media-volume.json"
CONSENT = SYSTEM_DIR / "volume-consent.json"
PROMPT = SYSTEM_DIR / "boost-prompt.json"
CONTROL = SYSTEM_DIR / "media-gain.ctl"
NORMAL_MAX = 100
MAX_VOLUME = 250
STEP = 5

# The single authoritative volume authority on the handset.  It owns the
# PipeWire default sink volume (the 0..250% gain element) in the same way the
# hardware volume keys do.  The Amp UI must call it whenever the requested
# level changes, otherwise the state file and the GStreamer pipeline move but
# the actual sink volume stays where it was (the exact regression that made
# >100% playback silent).  Absent in a desktop/VM checkout: silently no-op.
MEDIA_VOLUME_BIN = "/usr/bin/nuxel-media-volume"

# The same validation the authoritative module and the bridge apply.  Kept in
# sync by tests/apps/nuxel-amp-multimedia/test_media_volume.py.
def normalize(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(f):
        return None
    return max(0, min(MAX_VOLUME, int(round(f))))


def gain_db(percent):
    p = normalize(percent) or 0
    return 20.0 * math.log10(p / 100.0) if p > 0 else -144.0


def _model():
    """The shared Nuxel gain model (services/nuxel-sound), when installed.

    APP-AMP-MULTIMEDIA-07: the hardware keys, the DSP and this player must split
    a logical volume the same way.  If the system module is not next to the app
    (desktop/VM checkout) the identical math below is used; tests prove both.
    """
    if _model.cached is None:
        try:
            import media_volume_model as m  # noqa: F401
            _model.cached = m
        except ImportError:
            _model.cached = False
    return _model.cached


_model.cached = None


def sink_fraction(percent):
    m = _model()
    if m:
        return m.split(percent, True)["sink_gain"]
    return min(normalize(percent) or 0, NORMAL_MAX) / 100.0


def app_gain(percent):
    m = _model()
    if m:
        return m.split(percent, True)["app_gain"]
    p = normalize(percent) or 0
    return 1.0 if p <= NORMAL_MAX else p / 100.0


def _read_json(path):
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else {}
    except (OSError, ValueError):
        return {}


def _atomic_write(path, doc):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + path.name + f".tmp{os.getpid()}")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        os.write(fd, (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode())
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp, path)


class MediaVolumeState:
    """Reads the shared snapshot; edits it via the canonical owned file."""

    def __init__(self, data_dir=None, system_dir=None):
        self.system_dir = Path(system_dir or SYSTEM_DIR)
        self.path = self.system_dir / "media-volume.json"
        self.consent = self.system_dir / "volume-consent.json"
        self.local_path = None
        self.local_consent = None
        if data_dir is not None:
            data_dir = Path(data_dir)
            self.local_path = data_dir / "media-volume.json"
            self.local_consent = data_dir / "volume-consent.json"
        self._ensure_local_seed()

    # ---- which files back the state -----------------------------------
    def _ensure_local_seed(self):
        if not self.local_path:
            return
        if not self.local_path.exists() and not self.path.exists():
            try:
                _atomic_write(self.local_path, {"schema": "nuxel.media-volume/1",
                                               "volume_percent": 80, "updated": time.time()})
            except OSError:
                pass

    def _writable_target(self):
        if self.local_path is not None and not _dir_writable(self.system_dir):
            return self.local_path, self.local_consent
        return self.path, self.consent

    def _state_target(self):
        if self.local_path is not None and not _dir_writable(self.system_dir):
            return self.local_path
        return self.path

    def _consent_target(self):
        if self.local_consent is not None and not _dir_writable(self.system_dir):
            return self.local_consent
        return self.consent

    def _system_capable(self):
        return _dir_writable(self.system_dir)

    # ---- reads ---------------------------------------------------------
    def authorized(self):
        """Standing consent.  Written once by a confirmation and never cleared
        by ordinary volume changes, so dropping below 100% and back up is
        never asked again."""
        doc = _read_json(self._consent_target()) or _read_json(self.system_dir / "volume-consent.json")
        return bool(doc.get("extended_volume_authorized", False))

    def publish_control(self):
        """Make the DSP follow the player's change (keys/UI stay in lockstep)."""
        snap = self.snapshot()
        try:
            _atomic_write(self.system_dir / "media-gain.ctl",
                          {"schema": "nuxel.media-gain/1",
                           "id": "%d-%d" % (int(time.time() * 1000), os.getpid()),
                           "volume_percent": snap["effective_percent"],
                           "gain": snap["app_gain"], "active": snap["boost"],
                           "authorized": snap["extended_volume_authorized"],
                           "ts": time.time()})
            return True
        except OSError:
            return False

    def requested(self):
        doc = _read_json(self._state_target())
        v = normalize(doc.get("volume_percent", 80))
        return 80 if v is None else v

    def effective(self):
        v = self.requested()
        return v if self.authorized() else min(v, NORMAL_MAX)

    def snapshot(self, route=""):
        req = self.requested()
        auth = self.authorized()
        eff = req if auth else min(req, NORMAL_MAX)
        return {
            "schema": "nuxel.media-volume/1",
            "volume_percent": req,
            "effective_percent": eff,
            "extended_volume_authorized": auth,
            "max_media_volume": MAX_VOLUME if auth else NORMAL_MAX,
            "consent_required": req > NORMAL_MAX and not auth,
            "boost": eff > NORMAL_MAX,
            "gain_db": round(gain_db(eff), 2),
            "sink_fraction": sink_fraction(eff),
            "app_gain": app_gain(eff),
            "route": route,
        }

    # ---- apply the real sink through the shared authority ------------
    def apply_system(self):
        """Drive the PipeWire sink from the stored level.

        The Amp UI's volume slider previously only wrote media-volume.json and
        moved the GStreamer pipeline, while nuxel-media-volume (invoked by the
        hardware keys and the boot restore) is the only thing that actually
        writes the default sink volume.  That split made every above-100% boost
        from the slider inaudible: playbin saturates at 1.0 and the sink never
        left its last level.  Delegating to the same CLI keeps one canonical
        apply path (codec + sink 0..250%), so music, notification cues and pow
        sounds all follow one gain.  Best-effort: never fail a UI interaction
        because the authority is absent on a non-handset checkout.
        """
        if not os.path.exists(MEDIA_VOLUME_BIN):
            return False
        try:
            proc = subprocess.run(
                [MEDIA_VOLUME_BIN, "set", str(self.effective())],
                capture_output=True, text=True, timeout=5,
            )
            return proc.returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    def refresh_sink(self):
        """Re-assert the canonically stored level on the default sink.

        Used after a jack re-insert: the 3.5 mm route change can leave the
        PipeWire sink at another level (or the codec at its headphone gain), so
        the resumed stream must follow the level the owner last selected.
        Read-only with respect to the stored state; best-effort."""
        if not os.path.exists(MEDIA_VOLUME_BIN):
            return False
        try:
            proc = subprocess.run([MEDIA_VOLUME_BIN, "restore"],
                                  capture_output=True, text=True, timeout=8)
            return proc.returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    # ---- writes --------------------------------------------------------
    def set_requested(self, percent):
        v = normalize(percent)
        if v is None:
            return False
        try:
            _atomic_write(self._state_target(),
                          {"schema": "nuxel.media-volume/1",
                           "volume_percent": v, "updated": time.time()})
        except OSError:
            return False
        self.apply_system()
        return True

    def step(self, direction, step=STEP):
        """One 5% step with the SAME consent machine as the hardware keys: at
        100% without consent this writes the one-time prompt and does not boost.
        Returns (ok, transition)."""
        d = 1 if direction in (1, "up", True) else -1
        cur = self.requested()
        if d > 0 and cur == NORMAL_MAX and not self.authorized():
            if not self.prompt_pending():
                self.open_prompt()
            return True, "prompt"
        return self.set_requested(max(0, min(MAX_VOLUME, self.effective() + d * step))), "step"

    # ---- one-time confirmation (shared prompt file) ----------------------
    def prompt_pending(self):
        doc = _read_json(self.system_dir / "boost-prompt.json")
        return doc.get("state") == "pending"

    def open_prompt(self):
        try:
            _atomic_write(self.system_dir / "boost-prompt.json",
                          {"schema": "nuxel.volume-consent/1",
                           "extended_volume_authorized": False,
                           "prompt": "enable-extended-volume"})
            return True
        except OSError:
            return False

    def confirm_prompt(self, enable):
        ok = self.authorize() if enable else True
        try:
            _atomic_write(self.system_dir / "boost-prompt.json",
                          {"schema": "nuxel.volume-consent/1",
                           "extended_volume_authorized": bool(enable),
                           "prompt": "answered"})
        except OSError:
            ok = False
        return ok

    def authorize(self):
        try:
            _atomic_write(self._consent_target(),
                          {"extended_volume_authorized": True,
                           "max_media_volume": MAX_VOLUME})
        except OSError:
            return False
        self.apply_system()
        return True

    def revoke(self):
        try:
            _atomic_write(self._consent_target(),
                          {"extended_volume_authorized": False,
                           "max_media_volume": MAX_VOLUME})
        except OSError:
            pass
        cur = self.requested()
        if cur > NORMAL_MAX:
            self.set_requested(NORMAL_MAX)
        else:
            self.apply_system()
        return True


def _dir_writable(path):
    try:
        path = Path(path)
        if path.is_dir():
            return os.access(str(path), os.W_OK | os.X_OK)
        parent = path.parent
        return parent.is_dir() and os.access(str(parent), os.W_OK | os.X_OK)
    except OSError:
        return False


if __name__ == "__main__":
    # tiny CLI for diagnostics: python3 -m nuxelamp.media_volume get|set N
    argv = sys.argv[1:]
    mk = MediaVolumeState(data_dir=os.environ.get("NUXEL_AMP_DATA_DIR"))
    if argv and argv[0] == "set" and len(argv) > 1:
        mk.set_requested(argv[1])
    elif argv and argv[0] == "step" and len(argv) > 1:
        mk.step(argv[1])
    elif argv and argv[0] == "authorize":
        mk.authorize()
    elif argv and argv[0] == "revoke":
        mk.revoke()
    print(json.dumps(mk.snapshot(), sort_keys=True))
