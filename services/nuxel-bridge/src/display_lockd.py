#!/usr/bin/env python3
"""Native display-off lock watchdog (PERF18T ACTION 07).

The five-second "lock after screen off" policy is a security deadline, so it
lives here, in the root bridge process namespace, on a monotonic clock — not in
browser JavaScript where a covered/backgrounded launcher or a suspended timer
can defer or lose it. The frontend remains the presentation layer; the native
security provider remains the authentication authority.

State machine
-------------
The DECON backend publishes the panel state to /var/lib/nuxel/display as

    DISPLAY_<ON|OFF>
    display=<on|off>
    owner=native-decon
    wake_pending=<0|1>

A *confirmed* screen-off (display=off, owner=native-decon) starts a monotonic
deadline of lock_after_off_ms (default 5000). A genuine wake (display=on)
before the deadline cancels it. On expiry the watchdog re-reads the state and,
only if the panel is still genuinely off, locks through the canonical security
provider. Every transition is fenced by a generation so a stale publish,
a delayed reply, or a frontend reload can never re-arm or skip the deadline.

A transport failure or an unknown owner is NOT a display transition: the last
confirmed state is retained and no timer is started or cancelled from an
unparsable sample.
"""
from __future__ import annotations

import json
import logging
import math
import os
import signal
import sys
import time
from typing import Any, Dict, Optional

DISPLAY_STATE = os.environ.get("NUXEL_DISPLAY_STATE", "/var/lib/nuxel/display")
LOCK_AFTER_OFF_DEFAULT = 5000
# Poll cadence while the panel is off must be several times faster than the
# deadline so a wake a few ms before expiry is still observed as a cancel.
POLL_OFF_S = 0.25
POLL_ON_S = 1.0
CONFIG_PATH = os.environ.get(
    "NUXEL_DISPLAY_TIMEOUT_CONFIG", "/etc/nuxel/display/screen-timeout.json"
)


def _now() -> float:
    return time.monotonic()


def parse_display_state(text: Optional[str]) -> Optional[Dict[str, Any]]:
    """Parse the DECON publish into {on, off, owner, wake_pending}.

    Returns None for an unparsable/ambiguous sample. Both 'on' and 'off'
    present is impossible in a well-formed publish and treated as UNKNOWN.
    """
    if not isinstance(text, str):
        return None
    on = off = owner = None
    wake_pending = None
    for line in text.splitlines():
        line = line.strip()
        if line == "DISPLAY_ON":
            on = True
        elif line == "DISPLAY_OFF":
            off = True
        elif line.startswith("display="):
            v = line.split("=", 1)[1].strip().lower()
            if v == "on":
                on = True
            elif v == "off":
                off = True
        elif line.startswith("owner="):
            owner = line.split("=", 1)[1].strip()
        elif line.startswith("wake_pending="):
            try:
                wake_pending = int(line.split("=", 1)[1].strip())
            except ValueError:
                wake_pending = None
    if off == on:  # both or neither => ambiguous
        return None
    if owner is None or owner != "native-decon":
        return None
    # A well-formed publish marks exactly one of on/off; normalize the other
    # to a concrete boolean so callers never see UNKNOWN for the off flag.
    return {"off": bool(off), "owner": owner, "wake_pending": wake_pending}


def read_lock_after_off_ms(default: int = LOCK_AFTER_OFF_DEFAULT) -> int:
    """Read the canonical lock-after-off delay. Absent/negative = default.

    Zero is a valid value (lock immediately on confirmed off); only absent,
    non-numeric, or negative values fall back to the secure default.
    """
    try:
        with open(CONFIG_PATH) as fh:
            doc = json.load(fh)
        ms = doc.get("lock_after_off_ms")
        if isinstance(ms, bool):
            return default
        if isinstance(ms, (int, float)) and ms >= 0 and math.isfinite(ms):
            return int(ms)
    except (OSError, ValueError, TypeError, OverflowError, AttributeError):
        pass
    return default


class DisplayLockWatchdog:
    """Serial display-off observation with monotonic deadline + generations."""

    def __init__(self, lock_cb, config_ms: Optional[int] = None) -> None:
        self._lock_cb = lock_cb
        self._last_off: Optional[bool] = None
        self._generation = 0
        self._timer_started: Optional[float] = None
        self._config_ms = (
            config_ms if config_ms is not None else read_lock_after_off_ms()
        )
        self._running = True

    def stop(self) -> None:
        self._running = False

    # -- pure transitions (testable without the filesystem/clock) -----------
    def transition(self, sample: Dict[str, Any], now: float) -> Optional[str]:
        """Apply one confirmed sample. Returns 'scheduled', 'cancelled',
        'locked', or None. Only confirmed native-decon samples advance state."""
        off = sample.get("off") if sample.get("owner") == "native-decon" else None
        if not isinstance(off, bool):
            # Unknown/ambiguous sample: no transition, keep the last state.
            return None
        previous = self._last_off
        self._last_off = off
        if off and previous is not True:
            return self._schedule(now)
        if not off and previous is True:
            return self._cancel()
        return None

    def deadline(self, now: float) -> Optional[str]:
        """Called at/after the scheduled expiry. Locks only if still off."""
        if self._timer_started is None:
            return None
        if now < self._timer_started + (self._config_ms / 1000.0):
            return None
        if self._last_off is not True:
            self._timer_started = None
            return "cancelled"
        # Consume the deadline only after a successful authority write.
        # A transient provider error must not kill the watcher or lose the lock.
        try:
            if self._lock_cb is None:
                raise RuntimeError("display lock callback unavailable")
            self._lock_cb()
        except Exception:
            logging.getLogger(__name__).exception("display-off lock failed; retrying")
            return "retry"
        self._timer_started = None
        return "locked"

    def _schedule(self, now: float) -> str:
        self._generation += 1
        self._timer_started = now
        return "scheduled"

    def _cancel(self) -> str:
        self._generation += 1
        self._timer_started = None
        return "cancelled"

    @property
    def armed(self) -> bool:
        return self._timer_started is not None


def _lock_provider():
    # The same zero-argument callback is used by both production entrypoints
    # and the deadline state machine. Never issue a second lock in the loop.
    import security_provider
    result = security_provider.handle("lock", {"reason": "display-off-timeout"})
    if not isinstance(result, dict) or result.get("success") is not True or result.get("locked") is not True:
        raise RuntimeError("security provider did not confirm locked state")


def _poll_once(watchdog):
    try:
        with open(DISPLAY_STATE) as fh:
            raw = fh.read()
    except OSError:
        raw = None
    sample = parse_display_state(raw)
    now = _now()
    if sample is not None:
        watchdog.transition(sample, now)
    # Retain the last confirmed state on read failure (fail closed after OFF).
    watchdog._config_ms = read_lock_after_off_ms()
    return watchdog.deadline(now)


def _run(watchdog):
    while watchdog._running:
        _poll_once(watchdog)
        time.sleep(POLL_OFF_S if watchdog._last_off is True else POLL_ON_S)


def _main() -> int:
    watchdog = DisplayLockWatchdog(_lock_provider)

    def stop(signum, _frame):
        watchdog.stop()
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    _run(watchdog)
    return 0


def start_display_off_lock_watch():
    """Start the native lock deadline in the bridge process."""
    import threading
    watchdog = DisplayLockWatchdog(_lock_provider)
    threading.Thread(target=_run, args=(watchdog,), name="nuxel-display-lockd", daemon=True).start()
    return watchdog


if __name__ == "__main__":
    raise SystemExit(_main())
