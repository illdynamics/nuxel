"""Single authoritative media-volume state for Nuxel (0-200%).

APP-AMP-MULTIMEDIA-05.  Every media-volume consumer resolves to this module:

  * Nuxel Amp (sandboxed uid 1000, via /usr/lib/nuxel/nuxel_media_volume.py)
  * the restricted `lock-controls` bridge namespace (lockscreen card, the
    Quick Settings media card *and* the Quick Settings volume slider)
  * the root hardware-volume-key path in nuxel-button-manager, which shells
    out to `/usr/bin/nuxel-media-volume` (this module) instead of touching
    the audio sink directly.

State is one atomically written JSON file.  The *requested* logical volume
(`volume_percent`, 0..200) is what every surface displays; the *effective*
logical volume is minted through the Nuxel extended-volume consent policy so a
request above 100% is impossible without the owner's explicit, persistent
consent.  The requested value is kept even while consent is missing, so that

    raise above 100% -> consent dialog -> approve -> the +5% step lands

works (SPEC phase 06) without the key handler ever writing >100% first.

Gain staging (documented in docs/apps/nuxel-amp-multimedia/EXTENDED_VOLUME.md):
the PipeWire sink stays at the 0..100% part (no double amplification) and the
player applies the 100..200% part ONCE as F32 gain + soft-knee limiter.  A
consumer that cannot apply gain itself (e.g. the volume-key cue) just sees the
normalized sink value.

This module is deliberately dependency-free (stdlib only) so it can run as
root (button manager), as uid 1000 (Nuxel Amp, bridge user) and off-device in
the offline tests.
"""
from __future__ import annotations

import json
import math
import os
import threading
import time
from pathlib import Path

try:  # the consent policy lives next to this module in the repo
    from .nuxel_volume_policy import VolumePolicy, NORMAL_MAX, MAX_VOLUME
except (ImportError, ValueError):  # pragma: no cover - flat import fallback
    import importlib.util as _ilu
    _p = Path(__file__).resolve().parent / "nuxel_volume_policy.py"
    _spec = _ilu.spec_from_file_location("nuxel_volume_policy", _p)
    _mod = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    VolumePolicy, NORMAL_MAX, MAX_VOLUME = (
        _mod.VolumePolicy, _mod.NORMAL_MAX, _mod.MAX_VOLUME)

DEFAULT_PATH = "/var/lib/nuxel/audio/media-volume.json"
DEFAULT_CONSENT = "/var/lib/nuxel/audio/volume-consent.json"
NORMAL_STEP = 5


def normalize_percent(value):
    """Validate an external volume request. Returns int 0..200 or None."""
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
    """Linear-amplitude logical mapping: 200% == +6.02 dB."""
    p = normalize_percent(percent) or 0
    if p <= 0:
        return -144.0
    return 20.0 * math.log10(p / 100.0)


def sink_fraction(percent):
    """The 0..100% part of the logical volume (PipeWire sink / stream)."""
    return min(normalize_percent(percent) or 0, NORMAL_MAX) / 100.0


def app_gain(percent):
    """The single software gain applied by the player (1.0 at <=100%)."""
    p = normalize_percent(percent) or 0
    return 1.0 if p <= NORMAL_MAX else p / 100.0


class MediaVolume:
    """Authoritative media-volume state.

    All mutations go through `request()` (absolute percent) or `step()`
    (+/- one volume step).  `snapshot()` is what every UI surface displays.
    """

    def __init__(self, path=DEFAULT_PATH, consent_path=DEFAULT_CONSENT, policy=None):
        self.path = Path(path)
        self.lock = threading.RLock()
        self.policy = policy or VolumePolicy(consent_path)
        self._volume = 0
        self._updated = 0.0
        self.load()

    # ---- persistence ---------------------------------------------------
    def load(self):
        with self.lock:
            try:
                doc = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(doc, dict):
                    raise ValueError("not an object")
            except (OSError, ValueError):
                doc = {}
            v = doc.get("volume_percent", 80 if not self.path.exists() else 0)
            self._volume = normalize_percent(v)
            if self._volume is None:
                self._volume = 0
            try:
                self._updated = float(doc.get("updated", 0.0))
            except (TypeError, ValueError):
                self._updated = 0.0

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        doc = {"schema": "nuxel.media-volume/1",
               "volume_percent": self._volume,
               "updated": self._updated}
        fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
        try:
            os.write(fd, (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode())
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(tmp, self.path)

    # ---- reads ---------------------------------------------------------
    def effective(self):
        with self.lock:
            return self.policy.clamp(self._volume)

    def snapshot(self, route=None):
        with self.lock:
            authorized = bool(self.policy.is_authorized())
            effective = self.policy.clamp(self._volume)
            requested = self._volume
            return {
                "schema": "nuxel.media-volume/1",
                "volume_percent": requested,
                "effective_percent": effective,
                "extended_volume_authorized": authorized,
                "max_media_volume": MAX_VOLUME if authorized else NORMAL_MAX,
                "consent_required": bool(requested > NORMAL_MAX and not authorized),
                "boost": effective > NORMAL_MAX,
                "gain_db": round(gain_db(effective), 2),
                "sink_fraction": sink_fraction(effective),
                "app_gain": app_gain(effective),
                "route": route or "",
                "updated": self._updated,
            }

    # ---- writes --------------------------------------------------------
    def request(self, percent, route=None, user_initiated=True):
        """Request an absolute logical volume.

        When the request exceeds 100% without consent the value is held at the
        requested level (so a pending consent can apply the step) but the
        *effective* volume stays clamped; `consent_required` reports that.
        """
        v = normalize_percent(percent)
        if v is None:
            return {"success": False, "error": "invalid_volume",
                    "snapshot": self.snapshot(route)}
        with self.lock:
            self._volume = v
            self._updated = time.time()
            try:
                self._save()
            except OSError as exc:
                return {"success": False, "error": "VOLUME_PERSIST_FAILED",
                        "detail": str(exc), "snapshot": self.snapshot(route)}
            snap = self.snapshot(route)
            snap["success"] = True
            return snap

    def step(self, direction, route=None, step=NORMAL_STEP):
        if direction not in (1, -1, "up", "down"):
            return {"success": False, "error": "invalid_direction",
                    "snapshot": self.snapshot(route)}
        d = 1 if direction in (1, "up") else -1
        with self.lock:
            target = self._volume + d * int(step)
            target = max(0, min(MAX_VOLUME, target))
            return self.request(target, route, user_initiated=True)

    def authorize(self, route=None):
        res = self.policy.authorize()
        snap = self.snapshot(route)
        snap["success"] = bool(res.get("success")) and bool(
            res.get("extended_volume_authorized", True))
        if not snap["success"]:
            snap["error"] = res.get("error", "CONSENT_FAILED")
        return snap

    def revoke(self, route=None):
        self.policy.revoke()
        with self.lock:
            # Revoke clamps active boosted volume to 100% immediately.
            if self._volume > NORMAL_MAX:
                self._volume = NORMAL_MAX
                self._updated = time.time()
                try:
                    self._save()
                except OSError:
                    pass
            snap = self.snapshot(route)
            snap["success"] = True
            return snap


def default_volume():
    try:
        return MediaVolume()
    except Exception:  # pragma: no cover - never break the volume key path
        return MediaVolume(path="/dev/null/media-volume.json")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Nuxel authoritative media volume (0-200%)")
    ap.add_argument("verb", choices=["get", "set", "step", "authorize", "revoke"])
    ap.add_argument("value", nargs="?", type=float)
    ap.add_argument("--route", default="")
    ap.add_argument("--step", type=int, default=NORMAL_STEP)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    mv = MediaVolume()
    if a.verb == "get":
        out = mv.snapshot(a.route)
    elif a.verb == "set":
        out = mv.request(a.value, a.route) if a.value is not None else \
            {"success": False, "error": "value_required"}
    elif a.verb == "step":
        out = mv.step(int(a.value) if a.value is not None else 1, a.route, a.step)
    elif a.verb == "authorize":
        out = mv.authorize(a.route)
    else:
        out = mv.revoke(a.route)
    print(json.dumps(out, sort_keys=True))
    raise SystemExit(0 if out.get("success", True) else 1)
