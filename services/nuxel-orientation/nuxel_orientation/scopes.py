"""Application-scoped orientation scopes (pure model, no I/O).

A *scope* is an application's temporary claim on the device's orientation
pose.  The owner's own choice (the global ``mode`` in ``orientation.json``)
is NEVER mutated by a scope: when the last scope is released the device is
returned to exactly the policy that was active before the first scope began.

This module is the deterministic state machine behind the daemon.  It is
pure (no subprocess/file I/O) so the full lifecycle -- push, re-assert, switch,
background/foreground, crash cleanup, stale-stack drop, session restart -- is
unit-testable and is the single source of truth for the semantics:

    begin(app, pose) ->
        capture snapshot (mode, effective, auto, lock, timestamp)
        apply the scope pose

    release(app) ->
        drop this app's frame
        if scopes remain  -> the newest remaining frame (re-asserted)
        else              -> the captured snapshot (restore)

    reconcile(app, now) ->
        - app is foreground and has a frame -> keep/re-assert it
        - app is absent/misidentified        -> drop its frame
        - app is backgrounded                -> keep the frame on the stack
          (the app's own scope stays valid; when it returns foreground its
          pose is re-applied) unless the frame is stale, in which case drop.

Poses are one of the seven policy modes.  Only *fixed* poses (portrait,
landscape, reverse-portrait and reverse-landscape) are meaningful as scope
claims; an auto mode is not a fixed claim and is never pushed as a scope.
"""
from __future__ import annotations

import time

from .policy import SEVEN_MODES, is_auto, validate_mode

APP_ID_RE_ERROR = "unknown app id: %r"


class ScopeError(ValueError):
    """An app id or pose that cannot be a scope."""


def validate_app_id(app_id):
    """A scope app id is an identifier, never a path or an empty string."""
    if not isinstance(app_id, str) or not app_id or len(app_id) > 128:
        raise ScopeError(APP_ID_RE_ERROR % (app_id,))
    if app_id in (".", "..") or "/" in app_id or "\0" in app_id:
        raise ScopeError(APP_ID_RE_ERROR % (app_id,))
    return app_id


def validate_pose(pose):
    """A scope pose must be a fixed (single-orientation) policy mode."""
    pose = validate_mode(pose)
    if is_auto(pose):
        raise ScopeError("a scope pose must be fixed, got %r" % (pose,))
    return pose


def allowed_pose_for_orientation(degrees):
    """Map a discrete orientation to its fixed pose mode."""
    return {0: "portrait", 90: "landscape", 180: "reverse-portrait",
            270: "reverse-landscape"}[int(degrees)]


def _now(clock):
    return float(clock() if clock else time.time())


class OrientationScopes:
    """Ordered stack of application orientation claims + captured baseline.

    ``begin`` / ``release`` return an :class:`Action` describing what the
    caller must do with the single orientation owner:

        Action(kind="apply",    pose=..., app_id=..., reason=...)
        Action(kind="restore",  pose=..., reason=...)   # snapshot material

    A ``None`` action means nothing changed (idempotent, no duplicate
    display reconfiguration).
    """

    def __init__(self, clock=None, stale_after=60.0):
        self._clock = clock
        self._stale_after = float(stale_after)
        self._snapshot = None      # dict captured before the first scope
        self._stack = []           # list of frames, oldest first
        self._locked = set()       # app ids reported "active" this cycle
        self._backgrounded = {}    # app_id -> epoch when it went background
        self._last_foreground = frozenset()  # foreground set seen last cycle

    # ---- introspection -------------------------------------------------
    def frames(self):
        return [dict(f) for f in self._stack]

    def snapshot(self):
        return dict(self._snapshot) if self._snapshot else None

    def current(self):
        """(app_id, pose) of the newest frame, or (None, None)."""
        if not self._stack:
            return None, None
        top = self._stack[-1]
        return top["app_id"], top["pose"]

    def owns(self, app_id):
        return any(f["app_id"] == app_id for f in self._stack)

    def _remove(self, app_id):
        for i, f in enumerate(self._stack):
            if f["app_id"] == app_id:
                return self._stack.pop(i)
        return None

    # ---- lifecycle -------------------------------------------------------
    def begin(self, app_id, pose, capture, surface_id=None):
        """Push/re-assert ``app_id``'s fixed ``pose``.

        ``capture`` is a dict produced by the daemon BEFORE it applies
        anything: at minimum ``mode`` and ``effective_orientation`` of the
        owner's policy.  Captured once, only while no scope is active, so the
        restore target is the true pre-application state.
        """
        app_id = validate_app_id(app_id)
        pose = validate_pose(pose)
        if not isinstance(capture, dict):
            raise ScopeError("capture must be a dict")
        if not self._stack:
            self._snapshot = {
                "mode": capture.get("mode"),
                "effective_orientation": capture.get("effective_orientation"),
                "auto": bool(capture.get("auto")),
                "locked": bool(capture.get("locked", capture.get("mode") in (
                    "portrait", "landscape", "reverse-portrait", "reverse-landscape"))),
                "captured_epoch": _now(self._clock),
            }
        self._backgrounded.pop(app_id, None)
        existing = self._remove(app_id)
        if existing and existing.get("pose") == pose and not self._stack_pose_differs(pose):
            # Re-assert: same app, same pose, already on top -> no-op.
            self._stack.append(existing)
            return None
        self._stack.append({
            "app_id": app_id, "pose": pose,
            "surface_id": (str(surface_id) if surface_id else None),
            "started_epoch": _now(self._clock),
            "backgrounded_epoch": None,
        })
        if existing and existing.get("pose") == pose:
            return None
        return {"kind": "apply", "pose": pose, "app_id": app_id,
                "reason": "begin"}

    def retarget_snapshot(self, mode, effective_orientation=None):
        """Update the captured owner policy while a scope is already active.

        Quick Settings (or Settings) may change the GLOBAL orientation policy
        while a forced application is foreground.  The forced app keeps its
        override on screen, but the owner's new policy is what must take
        effect when the scope is released; it is therefore recorded in the
        existing snapshot rather than lost.  No snapshot exists when no scope
        is active -> no-op (the owner policy is the live state).
        """
        if not self._snapshot:
            return False
        valid = ("portrait", "reverse-portrait", "landscape", "reverse-landscape",
                 "auto", "auto-portrait", "auto-landscape")
        if mode not in valid:
            return False
        self._snapshot = {
            "mode": mode,
            "effective_orientation": effective_orientation
            if effective_orientation in (0, 90, 180, 270) else self._snapshot.get("effective_orientation"),
            "auto": mode.startswith("auto"),
            "locked": not mode.startswith("auto"),
            "captured_epoch": _now(self._clock),
            "retargeted": True,
        }
        return True

    def _stack_pose_differs(self, pose):
        """True when the NEWEST frame (other than this app) uses another pose."""
        for f in reversed(self._stack):
            return f["pose"] != pose
        return False

    def release(self, app_id):
        """Drop ``app_id``'s frame; restore the snapshot when none remain."""
        app_id = validate_app_id(app_id)
        frame = self._remove(app_id)
        self._backgrounded.pop(app_id, None)
        if frame is None:
            return None
        if self._stack:
            top = self._stack[-1]
            return {"kind": "apply", "pose": top["pose"], "app_id": top["app_id"],
                    "reason": "release-to-next"}
        snap = self._snapshot
        self._snapshot = None
        if not snap:
            return {"kind": "restore-policy", "reason": "release-no-snapshot"}
        return {"kind": "restore", "pose": snap.get("effective_orientation"),
                "mode": snap.get("mode"), "auto": snap.get("auto"),
                "reason": "release"}

    def release_all(self):
        """"Session end" style cleanup: restore the captured snapshot once."""
        dropped = [self._remove(f["app_id"]) for f in list(self._stack)]
        self._backgrounded.clear()
        dropped = [d for d in dropped if d]
        if dropped:
            return self.release_snapshot()
        return None

    def release_snapshot(self):
        snap = self._snapshot
        self._snapshot = None
        self._stack = []
        self._backgrounded.clear()
        if not snap:
            return None
        return {"kind": "restore", "pose": snap.get("effective_orientation"),
                "mode": snap.get("mode"), "auto": snap.get("auto"),
                "reason": "release-all"}

    def reconcile(self, active_app_ids, identify=None, present_app_ids=None,
                  return_active=None, return_present=None, foreground_present=False):
        """Reconcile the stack against the compositor's ACTIVE toplevels.

        ``active_app_ids``  iterable of compositor app_ids currently activated.
        ``identify``        callable(compositor_app_id) -> launcher app id or
                            None, used to bind a scope to its own surface.

        Returns a list of :class:`Action`-like dicts, oldest first, that the
        caller must perform:
            {"kind": "drop",    "app_id": ...}            (cleanup only)
            {"kind": "apply",   "pose": ..., "app_id": ...}
            {"kind": "restore", pose, mode, auto, ...}

        Rules (deterministic, no fighting the owner):
          * a frame whose app is not present in ANY toplevel (and not active)
            is DROPPED (covers termination, crash and "return to Home");
          * a frame whose app is foreground is re-asserted only if its pose
            differs from the current stack top;
          * a frame that is backgrounded is kept, but if it has been
            backgrounded for longer than ``stale_after`` it is dropped,
            guaranteeing a crashed/misidentified app can never pin the
            device forever.
        """
        now = _now(self._clock)
        active = list(active_app_ids or [])
        actions = []
        present = set()
        foreground = set()
        for raw in active:
            try:
                ident = identify(raw) if identify else raw
            except Exception:  # noqa: BLE001 -- identify must never crash tick
                ident = None
            if not ident:
                continue
            foreground.add(ident)
            present.add(ident)
            if return_active is not None:
                return_active.append(ident)
        # Presence: an absent ACTIVE list cannot tell "backgrounded" from
        # "closed", so callers that can enumerate every toplevel pass the full
        # present set.  Without it, only active surfaces count as present.
        # (The command-line compositor listing does not mark one window
        # activated between transitions, so such callers may pass
        # ``foreground_present=True``: a live toplevel IS foreground for the
        # scope's purposes, and only real disappearance/crash releases it.)
        for raw in (present_app_ids if present_app_ids is not None else []) or []:
            try:
                ident = identify(raw) if identify else raw
            except Exception:  # noqa: BLE001
                ident = None
            if ident:
                present.add(ident)
                if return_present is not None:
                    return_present.append(ident)
        present |= foreground
        reassert = True
        top_app = self._stack[-1]["app_id"] if self._stack else None
        if foreground_present and top_app and top_app in present:
            foreground = set(present)
        for frame in list(self._stack):
            app = frame["app_id"]
            if app in foreground:
                self._backgrounded.pop(app, None)
                frame["backgrounded_epoch"] = None
                continue
            if app not in present:
                self._remove(app)
                actions.append({"kind": "drop", "app_id": app})
                continue
            bg = self._backgrounded.setdefault(app, now)
            if now - bg > self._stale_after:
                self._remove(app)
                self._backgrounded.pop(app, None)
                actions.append({"kind": "drop", "app_id": app, "reason": "stale"})
        # A frame that BECAME foreground this cycle is re-asserted, even if the
        # transform is already correct, so a return from background (or from a
        # compositor restart) deterministically regains the app pose.
        if self._stack:
            top = self._stack[-1]
            fg_key = frozenset(foreground)
            if top["app_id"] in foreground and fg_key != self._last_foreground:
                actions.append({"kind": "apply", "pose": top["pose"],
                                "app_id": top["app_id"], "reason": "reconcile"})
        elif self._snapshot and not self._stack:
            r = self.release_snapshot_hint()
            if r:
                actions.append(r)
        self._last_foreground = frozenset(foreground)
        return actions

    def release_snapshot_hint(self):
        """Reference to the captured snapshot without dropping it."""
        if not self._snapshot:
            return None
        return {"kind": "restore", "pose": self._snapshot.get("effective_orientation"),
                "mode": self._snapshot.get("mode"), "auto": self._snapshot.get("auto"),
                "reason": "reconcile-empty"}

    # ---- persistence -------------------------------------------------------
    def to_document(self):
        """Serialisable state (survives daemon/bridge/compositor restarts)."""
        return {"schema_version": 1, "snapshot": self._snapshot,
                "stack": [dict(f) for f in self._stack],
                "backgrounded": dict(self._backgrounded)}

    @classmethod
    def from_document(cls, doc, clock=None, stale_after=60.0):
        obj = cls(clock=clock, stale_after=stale_after)
        if not isinstance(doc, dict):
            return obj
        snap = doc.get("snapshot")
        if isinstance(snap, dict):
            obj._snapshot = {
                "mode": snap.get("mode"),
                "effective_orientation": snap.get("effective_orientation"),
                "auto": bool(snap.get("auto")),
                "locked": bool(snap.get("locked")),
                "captured_epoch": snap.get("captured_epoch"),
            }
        for frame in doc.get("stack") or []:
            if not isinstance(frame, dict):
                continue
            try:
                app = validate_app_id(frame.get("app_id"))
                pose = validate_pose(frame.get("pose"))
            except ScopeError:
                continue
            surface = frame.get("surface_id")
            obj._stack.append({"app_id": app, "pose": pose,
                               "surface_id": str(surface) if surface else None,
                               "started_epoch": frame.get("started_epoch"),
                               "backgrounded_epoch": frame.get("backgrounded_epoch")})
        for app, when in (doc.get("backgrounded") or {}).items():
            try:
                obj._backgrounded[validate_app_id(app)] = float(when)
            except (ScopeError, TypeError, ValueError):
                continue
        return obj


__all__ = [
    "OrientationScopes", "ScopeError", "validate_app_id", "validate_pose",
    "allowed_pose_for_orientation", "SEVEN_MODES",
]
