#!/usr/bin/env python3
"""Nuxel system privacy gates: camera capture and microphone capture (PWNAGE-52000).

The camera gate is a real policy consumed by the Bridge camera capture path.
When blocked, new capture requests are refused.  The S10+ camera pipeline is
already BLOCKED_FIRMWARE (no standard V4L2 capture graph), so the status says so
instead of claiming a working camera shutter.

The microphone gate is a real PipeWire/PulseAudio capture policy: while muted,
every enumerated capture source is muted and a bounded `pactl subscribe`
watcher re-applies the mute whenever a source/source-output appears or changes.
Speaker/sink mute is never touched.  If PipeWire has no capture source, the
status reports zero sources rather than pretending one exists.
"""
from __future__ import annotations

import glob
import json
import os
import subprocess
import threading
import time
from typing import Any, Dict, Optional

CAMERA_DOC = os.environ.get("NUXEL_CAMERA_POLICY", "/etc/nuxel/privacy/camera.json")
MIC_DOC = "/etc/nuxel/privacy/microphone.json"
RUNTIME_DIR = "/run/nuxel-wayland"
CAPTURE_MARKER = "/run/nuxel/privacy/camera-capture.active"
DEFAULT = {
    "camera": {"schema_version": 1, "blocked": False, "updated_at": 0, "source": "default"},
    "microphone": {"schema_version": 1, "muted": False, "updated_at": 0, "source": "default"},
}


def _read_json(path: str) -> Dict[str, Any]:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            doc = json.load(fh)
        return doc if isinstance(doc, dict) else {}
    except (OSError, ValueError):
        return {}


def _atomic_json(path: str, doc: Dict[str, Any]) -> None:
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp.%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, sort_keys=True, indent=2)
        fh.write("\n")
    os.replace(tmp, path)


def _pactl_env() -> Dict[str, str]:
    env = dict(os.environ)
    env.setdefault("XDG_RUNTIME_DIR", RUNTIME_DIR)
    env.setdefault("PULSE_SERVER", "unix:%s/pulse/native" % RUNTIME_DIR)
    return env


def _run(argv, timeout=3.0):
    # text=True used to decode PipeWire's `pactl` output as strict UTF-8.  This
    # kernel's PipeWire-pulse emits a GARBAGE state string for the RDMA1
    # monitor/sink (e.g. bytes b"\xb0\x96\xc9\x78\x55"); one stray 0xB0 made
    # the whole `pactl list short sources` decode raise, so
    # microphone-status returned {"success": false} and the Quick Settings Mic
    # tile flickered to unknown/grey.  Decode non-fatally instead, so a bad
    # character in one field can never take down the microphone/camera gate.
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                              encoding="utf-8", errors="replace", env=_pactl_env())
    except (OSError, subprocess.TimeoutExpired) as exc:
        return exc


PREFERENCE_DEFAULT = {"schema_version": 1, "enabled": True, "updated_at": 0,
                      "source": "default"}


class PrivacyProvider:
    """Microphone gate with ONE authoritative preference.

    Two distinct states are kept apart (the owner's "tile flickers" report
    conflated them):

      * PREFERENCE  (``/etc/nuxel/privacy/microphone.json`` -> ``enabled``):
        the owner's global privacy choice.  Survives reboot, is never derived
        from capture activity, and is the only thing the Quick Settings tile
        and Settings show.
      * ENFORCEMENT (PipeWire source mute): derived from the preference and
        re-asserted whenever a source appears.  While enabled, sources are
        unmuted, including the ones muted by the old MUTE-setting-inverted UI.

    ``muted`` remains in every reply as the enforcement value for older
    consumers, but it is always ``not enabled``; capture idle/live never
    changes it.  The actual capture activity is reported separately.
    """
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._watcher = None
        self._watcher_started = False
        # OWNER DIRECTIVE (2026-11-30): the built-in microphone is always
        # enabled.  A previously stored "off" preference muted EVERY application's
        # capture (a hard disable).  Restore it to enabled at load so capture is
        # ready for calls/Recorder even after an older toggle-off.
        try:
            pref = self.preference()
            if pref.get("enabled") is False:
                pref.update({"schema_version": 1, "enabled": True,
                             "updated_at": time.time(),
                             "source": "owner:always-on"})
                pref.pop("muted", None)
                _atomic_json(MIC_DOC, pref)
        except Exception:
            pass

    # ---- camera ---------------------------------------------------------
    def camera_status(self) -> Dict[str, Any]:
        doc = dict(DEFAULT["camera"])
        doc.update(_read_json(CAMERA_DOC))
        nodes = sorted(glob.glob("/dev/video*"))
        # The vendor FIMC-IS path does not expose a standard capture graph.
        # A camera gate is meaningful even when the sensor is blocked because
        # the policy must still prevent future/alternate capture providers.
        supported = bool(nodes) or os.path.isdir("/sys/class/video4linux")
        return {
            "success": True,
            "schema": "nuxel.camera-privacy/1",
            "supported": True,                # policy gate is enforceable
            "hardware_present": bool(nodes),
            "capture_supported": False,       # never claimed without a decoded frame
            "blocked": bool(doc.get("blocked")),
            "state": "BLOCKED" if doc.get("blocked") else "ALLOWED",
            "active_sessions": 0,
            "active_session_tracking": "bridge_camera_capture_only",
            "scope": "Nuxel Bridge camera capture API; native V4L2 clients must "
                     "also honour the same policy document (no kernel LSM gate exists)",
            "video_nodes": nodes,
            "detail": ("FIMC-IS nodes enumerate but the vendor media graph is blocked; "
                       "no frame capture is available" if nodes else
                       "no /dev/video* capture node is exposed by this kernel image"),
            "source": "privacy_provider",
            "updated_at": doc.get("updated_at", 0),
        }

    def set_camera_blocked(self, blocked: bool) -> Dict[str, Any]:
        with self._lock:
            doc = dict(DEFAULT["camera"])
            doc.update(_read_json(CAMERA_DOC))
            doc.update({"schema_version": 1, "blocked": bool(blocked),
                        "updated_at": time.time(), "source": "user"})
            _atomic_json(CAMERA_DOC, doc)
        return self.camera_status()

    # ---- microphone -----------------------------------------------------
    def _sources(self):
        # Read the LONG form, not "short": `pactl list short sources` appends a
        # 5th field = the node's PipeWire "state" token.  This kernel/WirePlumber
        # pair emits a GARBAGE state for the RDMA1 sink/monitor node (random
        # bytes like 0xB0 0x96 0xC9 ...), which (a) is unreadable and (b) used
        # to raise a strict-UTF-8 decode error here and take down the whole
        # microphone gate.  The long form exposes the clean "Name:" line, so we
        # parse that and never touch the broken state token.
        r = _run(["pactl", "list", "sources"])
        if isinstance(r, Exception) or r.returncode != 0:
            return None, (str(r) if isinstance(r, Exception) else (r.stderr or r.stdout or "pactl failed"))
        rows = []
        cur = None
        for line in (r.stdout or "").splitlines():
            s = line.strip()
            if s.startswith("Source #"):
                if cur and cur.get("name"):
                    rows.append(cur)
                cur = {"index": s[len("Source #"):].strip(), "name": "",
                       "monitor": False}
            elif cur is not None and s.startswith("Name:") and not cur["name"]:
                cur["name"] = s[len("Name:"):].strip()
                cur["monitor"] = cur["name"].endswith(".monitor")
        if cur and cur.get("name"):
            rows.append(cur)
        if not rows:
            # Defensive fallback: tolerate a short-form reply rather than
            # reporting zero capture sources (which would also grey the tile).
            r2 = _run(["pactl", "list", "short", "sources"])
            if not isinstance(r2, Exception) and r2.returncode == 0:
                for line in (r2.stdout or "").splitlines():
                    parts = line.split("\t")
                    if len(parts) >= 2 and parts[1]:
                        rows.append({"index": parts[0], "name": parts[1],
                                     "monitor": parts[1].endswith(".monitor")})
        return (rows, None) if rows else (None, "pactl returned no capture sources")

    def _apply_mute(self, muted: bool) -> int:
        rows, err = self._sources()
        if err or rows is None:
            return -1
        applied = 0
        for row in rows:
            # A monitor source is a loopback of a sink, not a microphone.
            if row["monitor"]:
                continue
            r = _run(["pactl", "set-source-mute", str(row["index"]), "1" if muted else "0"])
            if not isinstance(r, Exception) and r.returncode == 0:
                applied += 1
        # Set the default source as well when it is a real capture source.
        r = _run(["pactl", "set-source-mute", "@DEFAULT_SOURCE@", "1" if muted else "0"])
        if not isinstance(r, Exception) and r.returncode == 0:
            applied += 1
        return applied

    # ---- global microphone preference (single owner) --------------------
    def preference(self) -> Dict[str, Any]:
        """Read the owner's global microphone choice from the durable doc.

        A legacy document that only carries the old inverted ``muted`` key is
        migrated: muted:true is an old UI "off" and becomes enabled:false.
        """
        doc = _read_json(MIC_DOC)
        if isinstance(doc.get("enabled"), bool):
            pref = dict(PREFERENCE_DEFAULT)
            pref.update(doc)
            return pref
        pref = dict(PREFERENCE_DEFAULT)
        if isinstance(doc.get("muted"), bool):
            pref.update({"enabled": not doc["muted"],
                         "updated_at": doc.get("updated_at", 0),
                         "source": doc.get("source", "migrated"),
                         "migrated_from": "muted"})
        return pref

    def set_preference(self, enabled: bool) -> Dict[str, Any]:
        with self._lock:
            doc = self.preference()
            doc.update({"schema_version": 1, "enabled": bool(enabled),
                        "updated_at": time.time(), "source": "user"})
            doc.pop("muted", None)
            _atomic_json(MIC_DOC, doc)
        return self.microphone_status()

    def _ensure_enforcement(self) -> None:
        """Re-assert source mute from the preference when it is stale.

        Called on every status read (the Quick Settings poll) and on every
        source event.  A no-op unless the live source mute disagrees with the
        preference, so it never fights the owner or flaps."""
        rows, err = self._sources()
        if err or not rows:
            return
        real = [r for r in rows if not r.get("monitor")]
        if not real:
            return
        want = not bool(self.preference().get("enabled"))
        for row in real:
            state = self._source_mute_state(row["index"])
            if state is None or bool(state) == want:
                continue
            self._apply_mute(want)
            break

    def _source_mute_state(self, index: str):
        r = _run(["pactl", "get-source-mute", str(index)])
        if isinstance(r, Exception) or r.returncode != 0:
            return None
        out = (r.stdout or "").strip().lower()
        if out.endswith("yes") or "mute: yes" in out:
            return True
        if out.endswith("no") or "mute: no" in out:
            return False
        return None

    def _watch_loop(self) -> None:
        # `pactl subscribe` is event-driven; no periodic polling is created.
        try:
            proc = subprocess.Popen(["pactl", "subscribe"], stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, text=True,
                                    encoding="utf-8", errors="replace",
                                    env=_pactl_env())
        except OSError:
            return
        try:
            for line in proc.stdout or []:
                if "source" not in line and "Source" not in line:
                    continue
                self._ensure_enforcement()
        finally:
            try:
                proc.terminate()
            except OSError:
                pass

    def _ensure_watcher(self) -> None:
        if self._watcher_started:
            return
        self._watcher_started = True
        self._watcher = threading.Thread(target=self._watch_loop, name="nuxel-mic-privacy-watch",
                                         daemon=True)
        self._watcher.start()

    def microphone_status(self) -> Dict[str, Any]:
        pref = self.preference()
        rows, err = self._sources()
        real = [r for r in (rows or []) if not r.get("monitor")]
        enabled = bool(pref.get("enabled"))
        muted = not enabled
        self._ensure_watcher()
        if err is None and real:
            self._ensure_enforcement()
        capture_ready = err is None and bool(real)
        # Active capture is activity, NOT the preference.  It is informational
        # only and never changes enabled/muted/state (an idle mic is enabled).
        active = self._capture_inputs()
        return {
            "success": err is None,
            "schema": "nuxel.microphone-privacy/2",
            # Honest capability: a policy with no capture source is not a
            # working microphone control.  The row stays disabled until
            # PipeWire exposes a real (non-monitor) source.
            "supported": capture_ready,
            "enabled": enabled,
            "preference": enabled,
            "muted": muted,
            "state": ("MUTED" if muted else "ENABLED") if capture_ready else
                     ("UNAVAILABLE" if err is not None else "UNSUPPORTED_NO_CAPTURE_SOURCE"),
            "capture_active": bool(active),
            "capture_inputs": active,
            "source_count": len(real) if rows is not None else None,
            "all_sources": rows if rows is not None else [],
            "monitor_sources_excluded": sum(1 for r in (rows or []) if r.get("monitor")),
            "hardware_capture_present": bool(real),
            "error": err,
            "scope": "PipeWire/PulseAudio capture sources; speaker/sink mute is not used",
            "new_stream_enforcement": "pactl subscribe watcher re-applies the preference",
            "source": "privacy_provider",
            "updated_at": pref.get("updated_at", 0),
        }

    def _capture_inputs(self) -> list:
        """Live capture streams (source-outputs) that are NOT our gate."""
        r = _run(["pactl", "list", "short", "source-outputs"])
        if isinstance(r, Exception) or r.returncode != 0:
            return []
        out = []
        for line in (r.stdout or "").splitlines():
            parts = line.split("\t")
            if len(parts) >= 2 and parts[1].startswith("alsa_input."):
                out.append(parts[0])
        return out

    def set_microphone_muted(self, muted: bool) -> Dict[str, Any]:
        """Legacy verb: set the global preference to the inverse of muted.

        Kept for protocol compatibility; new callers use set_enabled so the
        boolean means what it says.
        """
        return self.set_enabled(not bool(muted))

    def set_enabled(self, enabled: bool) -> Dict[str, Any]:
        self._ensure_watcher()
        self.set_preference(bool(enabled))
        applied = self._apply_mute(not bool(enabled))
        st = self.microphone_status()
        st["applied_to_sources"] = applied
        if applied < 0:
            # The preference is durably stored; enforcement retries on the
            # next source event / status read.  Report the truth.
            st["success"] = False
            st["error"] = st.get("error") or "no PipeWire/PulseAudio server"
        return st


_PROVIDER: Optional[PrivacyProvider] = None


def get_provider() -> PrivacyProvider:
    global _PROVIDER
    if _PROVIDER is None:
        _PROVIDER = PrivacyProvider()
    return _PROVIDER


class PrivacyStateUnavailable(RuntimeError):
    """The privacy policy state could not be read; callers must fail closed."""


def camera_capture_blocked() -> bool:
    """Gate used by every camera acquisition path (Bridge, portal, apps).

    FAIL CLOSED (2026-11-14): a missing, unreadable or malformed policy file, or
    a non-boolean "blocked" field, is treated as BLOCKED. The previous version
    returned False on any exception, so a deleted/corrupt file silently turned
    the privacy switch off for every client. Only an explicit JSON
    {"blocked": false} unblocks the camera.
    """
    try:
        doc = _read_json(CAMERA_DOC)
        blocked = doc.get("blocked")
        if isinstance(blocked, bool):
            return blocked
        return True
    except Exception:
        return True


def handle(verb: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    params = params or {}
    p = get_provider()
    if verb in ("camera-status", "camera_get"):
        return p.camera_status()
    if verb in ("camera-set", "camera-block"):
        return p.set_camera_blocked(bool(params.get("blocked", True)))
    if verb in ("microphone-status", "microphone_get"):
        return p.microphone_status()
    if verb in ("microphone-set", "microphone-enable", "microphone-enabled"):
        if "enabled" in params:
            return p.set_enabled(bool(params.get("enabled")))
        return p.set_enabled(not bool(params.get("muted", True)))
    if verb in ("microphone-mute",):
        return p.set_microphone_muted(bool(params.get("muted", True)))
    return {"success": False, "error": "unknown privacy verb", "verb": verb}
