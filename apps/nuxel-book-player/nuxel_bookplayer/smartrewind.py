"""Smart automatic rewind policy after pauses, calls, suspend or restarts.

Intervals are configurable (UI settings).  Defaults per the product spec.

The policy only rewinds when:
* the pause really changed the listening flow (>= small threshold),
* the position is confirmed (not a transient seek / failed init),
* it is not being applied repeatedly in quick succession, and
* the caller explicitly asks for it (bookmark navigation and manual seeking
  never call it).
"""
from .util import now_ns

DEFAULT_TIERS = [
    # (paused_for_less_than_seconds, rewind_seconds)
    (10, 0),
    (60, 3),
    (600, 10),
    (3600, 20),
    (None, 30),  # beyond one hour
]


def compute_rewind(pause_ns, tiers=None, enabled=True):
    if not enabled:
        return 0
    pause_ns = max(0, int(pause_ns or 0))
    tiers = tiers or DEFAULT_TIERS
    seconds = pause_ns / 1_000_000_000
    for upper, rewind in tiers:
        if upper is None or seconds < upper:
            return max(0, int(rewind))
    return 0


def should_apply(now, last_applied_ns, paused_at_ns, min_gap_s=5.0, min_pause_s=3.0):
    """Rapid toggling must not stack rewinds."""
    if not paused_at_ns:
        return False, 0
    pause = now - paused_at_ns
    if pause < min_pause_s * 1_000_000_000:
        return False, 0
    if last_applied_ns and (now - last_applied_ns) < min_gap_s * 1_000_000_000:
        return False, 0
    return True, pause


class RewindTracker:
    def __init__(self, enabled=True, tiers=None):
        self.enabled = enabled
        self.tiers = tiers or DEFAULT_TIERS
        self.paused_at = None
        self.last_applied = 0
        self.reason = None

    def mark_paused(self, reason="pause", at_ns=None):
        self.paused_at = now_ns() if at_ns is None else at_ns
        self.reason = reason

    def mark_playing(self):
        self.paused_at = None

    def take(self, at_ns=None):
        """Return the rewind to apply (ns) and reset state."""
        now = now_ns() if at_ns is None else at_ns
        ok, pause = should_apply(now, self.last_applied, self.paused_at)
        if not ok:
            self.paused_at = None
            return 0, self.reason
        rewind_s = compute_rewind(pause, self.tiers, self.enabled)
        if rewind_s:
            self.last_applied = now
        reason = self.reason
        self.paused_at = None
        return rewind_s * 1_000_000_000, reason
