#!/usr/bin/env python3
"""Owner-present, bounded 1200 acceptance; never infer acoustic PASS."""
import os
import re
import shlex
import subprocess
import sys
import time
import json
from pathlib import Path

OWNER_DECISION_SECONDS = 30
GUI_APPS = ("nuxel-phone", "gnome-calls")

BUS = ["busctl", "--system", "call", "nl.nuxel.Radio1Control",
       "/nl/nuxel/Radio1Control", "nl.nuxel.Radio1"]

def parse_calls(raw, expected_number=None):
    a = shlex.split(raw)
    if len(a) < 2 or a[0] != "a(ussb)" or not a[1].isdigit():
        raise ValueError("unexpected GetCalls signature")
    count = int(a[1])
    if len(a) != 2 + 4 * count:
        raise ValueError("invalid GetCalls length")
    calls = []
    for i in range(2, len(a), 4):
        ident, state, who, incoming = a[i:i+4]
        if not ident.isdigit() or int(ident) == 0 or incoming not in ("true", "false"):
            raise ValueError("invalid GetCalls row")
        if expected_number is not None and (incoming != "false" or who != expected_number):
            raise ValueError("unexpected test call destination")
        calls.append((int(ident), state, incoming == "true"))
    return calls

def parse_status(raw):
    a = shlex.split(raw)
    if len(a) < 2 or a[0] != "a{ss}" or not a[1].isdigit() or len(a) != 2 + 2 * int(a[1]):
        raise ValueError("unexpected status signature")
    return dict(zip(a[2::2], a[3::2]))

def matches_event(line, ident, round_no, route, candidate):
    try:
        # journalctl -o cat may include a non-JSON prefix.
        e = json.loads(line[line.index("{"):])
    except (ValueError, TypeError):
        return None
    if not isinstance(e, dict):
        return None
    if (e.get("event") == "owner_audio_acceptance" and
            e.get("call_id") == ident and e.get("round") == round_no and
            e.get("route") == route and e.get("route_confirmed") == route and
            e.get("candidate") == candidate and e.get("result") in ("PASS", "FAIL")):
        return e["result"]
    return None

def remote(args):
    ssh = ["ssh", "-i", os.getenv("NUXEL_SSH_KEY", str(Path.home() / ".ssh/nuxel-tri-link_ed25519")),
           "-o", "ConnectTimeout=8", "-o", "BatchMode=yes",
           "-o", "StrictHostKeyChecking=yes",
           os.getenv("NUXEL_SSH_USER", "root") + "@" + os.getenv("NUXEL_SSH_HOST", "10.11.12.99")]
    return subprocess.run(ssh + [shlex.join(args)], check=True, capture_output=True,
                          text=True, timeout=15).stdout.strip()

def bus(method, *args):
    endpoint = BUS
    if method in ("GetVoiceStatus", "GetCalls"):
        endpoint = ["busctl", "--system", "call", "nl.nuxel.Radio1Bridge",
                    "/nl/nuxel/Radio1", "nl.nuxel.Radio1"]
    return remote(endpoint + [method, *map(str, args)])

def require_true(method, *args):
    if bus(method, *args) != "b true":
        raise RuntimeError(method + " did not return true")

def main():
    if len(sys.argv) not in (3, 4) or sys.argv[1] not in ("1", "2", "3") or sys.argv[2] not in ("speaker", "earpiece"):
        print("usage: NUXEL_OWNER_PRESENT=1 acceptance-controller.sh 1|2|3 speaker|earpiece [candidate]", file=sys.stderr)
        return 2
    if os.getenv("NUXEL_OWNER_PRESENT") != "1":
        print("Owner must be present for acoustic acceptance.", file=sys.stderr)
        return 2
    round_no, route = int(sys.argv[1]), sys.argv[2]
    base = sys.argv[3] if len(sys.argv) == 4 else "unknown"
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,48}", base):
        print("Invalid candidate token (max 48 characters).", file=sys.stderr)
        return 2
    app = os.getenv("NUXEL_ACCEPTANCE_APP", "")
    if app and app not in GUI_APPS:
        print("Invalid NUXEL_ACCEPTANCE_APP", file=sys.stderr)
        return 2
    candidate = base + "-" + (app + "-" if app else "") + str(time.time_ns())
    if len(candidate) >= 80:
        print("Candidate including app and nonce is too long; use a short commit hash.", file=sys.stderr)
        return 2
    ident = None
    armed = False
    dial_attempted = False
    result = "ERROR"
    try:
        status = parse_status(bus("GetVoiceStatus"))
        if status.get("registration") != "registered" or status.get("volte") != "available":
            raise RuntimeError("IMS voice is not ready")
        if parse_calls(bus("GetCalls")):
            raise RuntimeError("Existing call: refusing to dial")
        if app:
            print("Owner/agent: open " + app + " in foreground and dial 1200 from its UI now. Do not select Speaker.", flush=True)
        else:
            dial_attempted = True
            require_true("Dial", "s", "1200")
        deadline = time.monotonic() + (90 if app else 40)
        while time.monotonic() < deadline:
            calls = parse_calls(bus("GetCalls"), expected_number="1200")
            if len(calls) > 1 or (calls and calls[0][2]):
                raise RuntimeError("Unexpected call; refusing ambiguous operations")
            if calls:
                cid, state, _ = calls[0]
                if ident is not None and ident != cid:
                    raise RuntimeError("Call ID changed")
                ident = cid
                if state == "active":
                    break
                if state in ("ended", "failed"):
                    raise RuntimeError("Call ended before activation")
            elif ident is not None:
                raise RuntimeError("Call disappeared")
            time.sleep(1)
        else:
            raise RuntimeError("Timed out waiting for active call")
        # GUI acceptance must prove the default; forcing it would mask a bug.
        if not app:
            require_true("SetAudioRoute", "s", route)
        # Async media open may still be completing. Observe, never force a GUI default.
        route_deadline = time.monotonic() + 10
        while True:
            status = parse_status(bus("GetVoiceStatus"))
            if (status.get("audio_route") == route and status.get("calls") == "active"
                    and status.get("audio_route_verified") == "true"):
                break
            if time.monotonic() >= route_deadline:
                raise RuntimeError("Active call route not confirmed")
            time.sleep(0.5)
        require_true("AcceptanceBegin", "uuss", round_no, ident, route, candidate)
        armed = True
        print("Owner: listen on " + route + "; press * for PASS or # for FAIL within 30 seconds; silence/timeout is not a PASS.", flush=True)
        deadline = time.monotonic() + OWNER_DECISION_SECONDS
        result = "TIMEOUT"
        while True:
            # Final poll also accepts an on-time event delivered just after the
            # local deadline; radiod rejects decisions at/after its own 30 s limit.
            lines = remote(["journalctl", "-u", "nuxel-radiod", "--no-pager", "-o", "cat", "--since=-5min"]).splitlines()
            for line in lines:
                decision = matches_event(line, ident, round_no, route, candidate)
                if decision:
                    result = decision
                    break
            if result != "TIMEOUT" or time.monotonic() >= deadline:
                break
            calls = parse_calls(bus("GetCalls"), expected_number="1200")
            if len(calls) != 1 or calls[0] != (ident, "active", False):
                raise RuntimeError("Test call no longer exclusively active")
            time.sleep(min(1, max(0, deadline - time.monotonic())))
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
        # Never print raw D-Bus or journal data (may contain subscriber identity).
        print("Acceptance stopped: " + type(exc).__name__, file=sys.stderr)
        result = "ERROR"
    finally:
        try:
            if armed:
                require_true("AcceptanceEnd")
            if dial_attempted and ident is None:
                if parse_calls(bus("GetCalls")):
                    raise RuntimeError("Unidentified call after dial; inspect handset")
            if ident is not None:
                calls = parse_calls(bus("GetCalls"))
                if len(calls) == 1 and calls[0][0] == ident and not calls[0][2]:
                    require_true("HangupCallById", "u", ident)
                elif any(c[0] == ident for c in calls):
                    raise RuntimeError("Ambiguous cleanup: owner intervention required")
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError):
            print("Cleanup not confirmed; inspect handset before retry.", file=sys.stderr)
            result = "ERROR"
    print("RESULT=" + result)
    return {"PASS": 0, "FAIL": 5, "TIMEOUT": 4}.get(result, 3)

if __name__ == "__main__":
    sys.exit(main())
