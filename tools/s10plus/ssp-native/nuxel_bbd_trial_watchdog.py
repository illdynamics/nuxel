#!/usr/bin/env python3
"""Experimental supervised trial wrapper, NOT an authorization mechanism.

Explicit rail and deadline required; use fixture files in tests. Caller must
coordinate exclusive shared ownership before invoking. SIGKILL of this wrapper,
kernel I/O stalls, machine loss and escaped child sessions cannot be made safe
by this program alone. Independently supervised recovery is mandatory.
"""
import argparse
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def run_trial(rail, deadline, command):
    # Rejected preconditions are read-only, especially rail already owned ON.
    if not command or not 1 <= deadline <= 3600:
        return 64
    try:
        if rail.read_text().strip() != "0":
            return 2
    except OSError:
        return 2
    cancelled = 0
    attempted_on = False
    child = None
    status = 2

    def request_stop(signum, _frame):
        nonlocal cancelled
        cancelled = signum

    def stop_group():
        if child is None:
            return
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        child.wait(timeout=5)

    signals = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)
    previous = {sig: signal.signal(sig, request_stop) for sig in signals}
    try:
        if cancelled:
            return 128 + cancelled
        # Treat even a failed write as potentially applied; restore only after
        # the successful initial OFF check and an actual energization attempt.
        attempted_on = True
        rail.write_text("1")
        if rail.read_text().strip() != "1":
            raise OSError("rail ON readback failed")
        if cancelled:
            status = 128 + cancelled
        else:
            end = time.monotonic() + deadline
            child = subprocess.Popen(command, start_new_session=True)
            while True:
                if cancelled:
                    status = 128 + cancelled
                    break
                if time.monotonic() >= end:
                    status = 124
                    break
                rc = child.poll()
                if rc is not None:
                    status = 128 - rc if rc < 0 else rc
                    break
                time.sleep(0.02)
    except (OSError, ValueError) as exc:
        print(f"trial failed: {exc}", file=sys.stderr)
        status = 2
    finally:
        try:
            # Always terminate the isolated process group before rail cleanup.
            # Native trial command must not create another session.
            stop_group()
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f"child termination UNCONFIRMED: {exc}", file=sys.stderr)
            status = 74
        if attempted_on:
            try:
                rail.write_text("0")
                if rail.read_text().strip() != "0":
                    raise OSError("rail OFF readback failed")
            except OSError as exc:
                print(f"rail restoration UNCONFIRMED: {exc}; operator recovery required", file=sys.stderr)
                status = 74
        for sig, old in previous.items():
            signal.signal(sig, old)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rail", required=True, type=Path)
    parser.add_argument("--deadline-secs", required=True, type=int)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command
    if command[:1] == ["--"]:
        command = command[1:]
    return run_trial(args.rail, args.deadline_secs, command)


if __name__ == "__main__":
    sys.exit(main())
