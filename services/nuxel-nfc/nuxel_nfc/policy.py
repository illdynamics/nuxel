"""Per-app NFC authorization against the shared permD grant store.

The daemon owns the root-only controller socket, so it is the enforcement
point for the ``nfc`` capability: every scan/read/write/enable request carries
the caller's ``app_id`` and is checked against the same JSON store the
Settings app and the Permission Manager read and write.

Rules (fail closed):
  * ``status``/``diagnostics`` are not gated - they only report hardware and
    firmware inventory, never tag data.
  * ``read``/``clear``/``cancel`` need the stored ``nfc`` grant for the app.
  * ``scan`` and ``write`` are the actions that touch the owner's tags, so
    they require an explicit grant; an absent record is a deny.
  * an explicit ``decision: deny`` record always wins; an app may not
    switch the controller on if the owner has denied it.

Owner surfaces (Settings, Home, Permission Manager) are allowed to toggle the
controller on/off without a per-app grant, because they are the surface the
owner uses to manage the exact same policy.  They still need a grant to read
tag contents through the same socket.
"""
from __future__ import annotations

import json
import os
import re
import time

PERMISSIONS_DIR = os.environ.get("NUXEL_PERMISSIONS_DIR") or "/var/lib/nuxel/permissions"
CAPABILITY = "nfc"

OWNER_SURFACES = frozenset((
    "org.nuxel.Settings", "nuxel-settings", "org.nuxel.Home", "org.nuxel.Shell",
    "org.nuxel.Permissions",
))

# Verbs that only change controller power state (no tag data crosses the bus).
# These stay usable by the owner UI even before an NFC grant exists so the
# user can turn the radio on and then grant access to their tag app.
POWER_VERBS = frozenset(("enable", "set-enabled", "disable", "off"))
# Verbs that expose or mutate tag contents, or observe tag presence.
TAG_VERBS = frozenset(("scan", "read", "read-tag", "write", "write-tag", "clear",
                       # bridge-side alias for a one-shot scan
                       "test-tag",
                       # abort an in-flight scan (tag data never crosses the bus)
                       "cancel"))
TAG_READ_VERBS = frozenset(("scan", "read", "read-tag", "test-tag"))
TAG_WRITE_VERBS = frozenset(("write", "write-tag"))


def _safe(app_id):
    return str(app_id).replace("/", "_").replace("..", "_")


def _grants(app_id):
    if not isinstance(app_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,255}", app_id) or ".." in app_id:
        return {}
    base = PERMISSIONS_DIR
    for name in (_safe(app_id),):
        path = os.path.join(base, name + ".json")
        try:
            with open(path, "r", encoding="utf-8") as fh:
                doc = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(doc, dict):
            return doc
    return {}


def _records(grants):
    """Every nfc-shaped grant record in an app's store file.

    permD writes capability records at the top level; the bridge/portal store
    wraps them in a ``grants`` object.  Both are accepted, and aliases
    (nfc:read, portal_type=nfc, delegate records) count for the same resource.
    """
    candidates = []
    for key in (CAPABILITY, "nfc:read", "nfc:scan", "nfc:tag", "tag:read"):
        rec = grants.get(key)
        if isinstance(rec, dict):
            candidates.append(rec)
    for value in grants.values():
        if isinstance(value, dict) and value.get("portal_type") == CAPABILITY:
            candidates.append(value)
    nested = grants.get("grants")
    if isinstance(nested, dict):
        rec = nested.get(CAPABILITY)
        if isinstance(rec, dict):
            candidates.append(rec)
    return candidates


def _expired(rec, now=None):
    """Check optional absolute expiry metadata without inventing one."""
    now = time.time() if now is None else now
    for key in ("expires_at", "expiry", "expires"):
        value = rec.get(key)
        if isinstance(value, (int, float)) and value > 0 and value <= now:
            return True
        if isinstance(value, str) and value:
            try:
                # ISO-8601 UTC emitted by permD/bridge is accepted when present.
                parsed = time.strptime(value.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")
                import calendar
                if calendar.timegm(parsed) <= now:
                    return True
            except (ValueError, OverflowError):
                pass
    return False


def authorize(app_id, verb, scope=TAG_VERBS, consume_once=False):
    """Decide whether ``app_id`` may perform ``verb``.

    Returns ``{"allowed": bool, "reason": str, "source": str}``.  Pending,
    revoked, denied, consumed and expired records all fail closed.  One-shot
    records are accepted only by an explicit ``consume_once=True`` request
    (the daemon consumes them through nuxel-permd's atomic CLI before using
    the answer).
    """
    scope = TAG_VERBS if scope is None else scope
    if verb in POWER_VERBS and (app_id in OWNER_SURFACES or app_id is None):
        return {"allowed": True, "reason": "owner-surface", "source": "policy"}
    if verb not in scope and verb not in POWER_VERBS:
        return {"allowed": False, "reason": "unknown verb", "source": "policy"}
    if not app_id:
        return {"allowed": False,
                "reason": "no app_id: unidentifiable caller cannot read tags",
                "source": "policy"}
    grants = _grants(app_id)
    records = _records(grants)
    # An explicit deny always wins over any allow record for the same app.
    if any(rec.get("decision") == "deny" or rec.get("granted") is False
           for rec in records):
        return {"allowed": False, "reason": "explicit deny", "source": "explicit-deny"}
    # permD grants use granted_at/duration/portal_type; explicit legacy
    # granted=True and decision=allow are also accepted. A pending/unknown
    # decision is never an allow.
    def positive(rec, allow_once=False):
        if rec.get("decision") not in (None, "allow"):
            return False
        if rec.get("consumed") is True:
            return False
        if _expired(rec):
            return False
        if rec.get("duration") == "once":
            return bool(allow_once)
        if rec.get("duration") == "session" and rec.get("state") not in (None, "active"):
            return False
        return (rec.get("granted") is True or rec.get("decision") == "allow" or
                (bool(rec.get("granted_at")) and rec.get("duration") in ("always", "session")
                 and rec.get("portal_type") == CAPABILITY))
    if not any(positive(rec, consume_once) for rec in records):
        reason = "capability not explicitly granted"
        if any(rec.get("consumed") is True for rec in records):
            reason = "one-time grant already consumed"
        elif any(_expired(rec) for rec in records):
            reason = "grant expired"
        elif any(rec.get("duration") == "once" for rec in records):
            reason = "one-time grant requires atomic consumption"
        return {"allowed": False, "reason": reason, "source": "not-granted"}
    if any(rec.get("duration") == "once" for rec in records):
        return {"allowed": True, "reason": "one-time grant", "source": "one-shot"}
    return {"allowed": True, "reason": "grant", "source": "grant"}
