#!/usr/bin/env python3
"""Bounded local trial supervisor. NOT an independent recovery authority.

The caller must separately qualify systemd/cgroup containment and independent
on-device cleanup for supervisor SIGKILL, kernel failure, or SSH loss. All
GNSS/SSP owners must be excluded before use. No firmware operation is started
unless the operator has explicitly authorized the specific command.
"""
import fcntl
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

DEFAULT_RAIL = "/sys/devices/virtual/sec/gps/GPS_PWR_EN/value"
CLEANUP_FAILED = 74
CANCELLED = 70
GRACE = 0.5
POLL = 0.025


def log(message):
    print("watchdog: " + message, file=sys.stderr, flush=True)


def read_rail(path):
    return path.read_text().strip()


def write_rail(path, value):
    path.write_text(value)
    if read_rail(path) != value:
        raise OSError("rail readback mismatch for requested state " + value)


def kill_group(child, sig):
    try:
        os.killpg(child.pid, sig)
    except ProcessLookupError:
        pass


def stop_group(child):
    # The leader has its own session/process group. A signalled or exited leader
    # does not prove that its descendants are gone.
    kill_group(child, signal.SIGKILL)
    try:
        child.wait(timeout=2)
        return True
    except subprocess.TimeoutExpired:
        log("child did not terminate after SIGKILL; independent recovery required")
        return False


def main(argv):
    if not argv:
        log("usage: watchdog <trial-command> [args...]")
        return 64
    try:
        deadline_seconds = int(os.environ.get("DEADLINE_SECS", "30"))
        if not 1 <= deadline_seconds <= 1800:
            raise ValueError()
    except ValueError:
        log("DEADLINE_SECS must be an integer from 1 through 1800")
        return 64

    rail = Path(os.environ.get("RAIL", DEFAULT_RAIL))
    lock_path = Path(os.environ.get(
        "NUXEL_TRIAL_LOCK",
        "/run/lock/nuxel-bbd-trial.lock" if str(rail) == DEFAULT_RAIL
        else str(rail) + ".lock"))
    try:
        lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(lock_fd)
            raise
    except OSError as exc:
        log("exclusive trial lock unavailable: " + str(exc))
        return 2

    received = []
    def on_signal(signum, _frame):
        if not received:
            received.append(signum)

    old_handlers = {}
    child = None
    owns_rail = False
    result = 2
    try:
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            old_handlers[sig] = signal.signal(sig, on_signal)
        if read_rail(rail) != "0":
            # Never run cleanup against a rail that another owner may hold.
            log("refusing nonzero or unknown initial rail; left untouched")
            return 2
        if received:
            return 128 + received[0]
        deadline = time.monotonic() + deadline_seconds
        # A failed write/readback can still have changed the rail: own cleanup
        # before the write, but only after the zero initial state was verified.
        owns_rail = True
        write_rail(rail, "1")
        log("rail energized")
        if received:
            result = 128 + received[0]
        elif time.monotonic() >= deadline:
            result = 124
        else:
            child = subprocess.Popen(argv, start_new_session=True)
            while True:
                if received:
                    sig = received[0]
                    kill_group(child, sig)
                    try:
                        child.wait(timeout=GRACE)
                    except subprocess.TimeoutExpired:
                        pass
                    result = 128 + sig
                    break
                if time.monotonic() >= deadline:
                    result = 124
                    break
                rc = child.poll()
                if rc is not None:
                    result = rc if rc >= 0 else 128 - rc
                    break
                time.sleep(POLL)
    except (OSError, ValueError) as exc:
        log("trial aborted: " + str(exc))
        result = 2
    finally:
        if child is not None:
            try:
                if not stop_group(child):
                    result = CLEANUP_FAILED
            except OSError as exc:
                log("group termination failed: " + str(exc))
                result = CLEANUP_FAILED
        if owns_rail:
            try:
                write_rail(rail, "0")
                log("rail restored and read back as 0")
            except OSError as exc:
                log("RAIL RESTORE FAILED; operator recovery required: " + str(exc))
                result = CLEANUP_FAILED
        for sig, old in old_handlers.items():
            signal.signal(sig, old)
        os.close(lock_fd)
    return result


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
