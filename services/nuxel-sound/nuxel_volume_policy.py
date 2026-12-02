"""Extended media-volume consent policy (0-200%) — APP-AMP-MULTIMEDIA-05.

Single authoritative logical media volume and one-time explicit consent.

Do NOT try to create a second volume authority.  This module only records the
owner's explicit, persistent consent to allow the logical media volume range to
extend above 100%.  The actual gain is applied by the player's F32
gain + soft-knee limiter stage (see nuxel-amp engine.py); the PipeWire sink
stays 0..100% so there is no compounded double amplification and no raw codec
register writes.

Consent persists in /var/lib/nuxel/audio/volume-consent.json (atomic write) and
therefore survives Nuxel Amp restart, session restart and device reboot.
"""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

DEFAULT_PATH = "/var/lib/nuxel/audio/volume-consent.json"
MAX_VOLUME = 200
NORMAL_MAX = 100


class VolumePolicy:
    def __init__(self, path: str = DEFAULT_PATH):
        self.path = Path(path)
        self.lock = threading.RLock()
        self._extended = False
        self._max = MAX_VOLUME
        self.load()

    def load(self) -> None:
        with self.lock:
            try:
                doc = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(doc, dict):
                    raise ValueError("not an object")
                self._extended = bool(doc.get("extended_volume_authorized", False))
                try:
                    self._max = int(doc.get("max_media_volume", MAX_VOLUME))
                except (TypeError, ValueError):
                    self._max = MAX_VOLUME
                self._max = max(NORMAL_MAX, min(MAX_VOLUME, self._max))
            except (OSError, ValueError):
                # Absent/invalid -> safe default: normal 0..100% only.
                self._extended = False
                self._max = MAX_VOLUME

    def _save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        doc = {
            "extended_volume_authorized": self._extended,
            "max_media_volume": self._max,
        }
        tmp.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp, self.path)

    def is_authorized(self) -> bool:
        with self.lock:
            return self._extended

    def max_media_volume(self) -> int:
        with self.lock:
            return self._max

    def authorize(self) -> dict:
        """Grant one-time consent; do not jump to 200%, just unlock the range."""
        with self.lock:
            if not self._extended:
                self._extended = True
                try:
                    self.path.parent.mkdir(parents=True, exist_ok=True)
                    self._save()
                except OSError as exc:
                    self._extended = False
                    return {"success": False, "error": "CONSENT_PERSIST_FAILED",
                            "detail": str(exc)}
            return {"success": True, "extended_volume_authorized": self._extended,
                    "max_media_volume": self._max}

    def revoke(self) -> dict:
        """Revoke consent; caller must clamp active boosted volume to <=100%."""
        with self.lock:
            self._extended = False
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self._save()
            except OSError as exc:
                return {"success": False, "error": "CONSENT_PERSIST_FAILED",
                        "detail": str(exc)}
            return {"success": True, "extended_volume_authorized": False}

    def clamp(self, percent) -> int:
        """Clamp a requested logical 0..200% value to the authorized range."""
        with self.lock:
            try:
                v = int(round(float(percent)))
            except (TypeError, ValueError):
                return NORMAL_MAX
            ceiling = self._max if self._extended else NORMAL_MAX
            return max(0, min(ceiling, v))

    def as_dict(self) -> dict:
        with self.lock:
            return {
                "extended_volume_authorized": self._extended,
                "max_media_volume": self._max,
                "normal_max_percent": NORMAL_MAX,
            }
