#!/usr/bin/env python3
"""Owner-present, bounded 1200 acceptance; never infer acoustic PASS."""
import os
import re
import shlex
import subprocess
import sys
import time
import json

OWNER_DECISION_SECONDS = 30
GUI_APPS = ("nuxel-phone",)  # Nuxel Phone is the sole persistent call presenter; legacy GNOME Calls is retired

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
    ssh = ["ssh", "-o", "ConnectTimeout=5", "-o", "BatchMode=yes",
           "-o", "StrictHostKeyChecking=yes", "nuxel-s10"]
    return subprocess.run(ssh + [shlex.join(args)], check=True, capture_output=True,
                          text=True, timeout=15).stdout.strip()

def bus(method, *args):
    if method not in {"GetVoiceStatus", "GetCalls", "AcceptanceBegin",
                      "AcceptanceEnd", "HangupCallById"}:
        raise ValueError("Method outside acceptance scope")
    endpoint = BUS
    if method in ("GetVoiceStatus", "GetCalls"):
        endpoint = ["busctl", "--system", "call", "nl.nuxel.Radio1Bridge",
                    "/nl/nuxel/Radio1", "nl.nuxel.Radio1"]
    return remote(endpoint + [method, *map(str, args)])

def require_true(method, *args):
    if bus(method, *args) != "b true":
        raise RuntimeError(method + " did not return true")

def check_receiver(app):
    status = parse_status(bus("GetVoiceStatus"))
    if (status.get("ear_guard") != "1200-only" or status.get("ear_origin") != app or
            status.get("calls") != "active" or status.get("audio_route") != "earpiece" or
            status.get("audio_route_verified") != "true" or status.get("audio_volume") != "20"):
        return False
    # Fresh independent readback. Never force a route, volume or PCM state.
    remote(["bash", "-ec", """
        test "$(cat /proc/asound/card0/id)" = beyondmadera
        check() {
            local result
            result=$(amixer -c0 cget "name=$1")
            test "$(sed -n 's/^ *: values=//p' <<<"$result")" = "$2"
        }
        check 'Left AMP Mute' 1
        check 'Right AMP Mute' 0
        check 'Left AMP Enable Switch' on
        check 'Right AMP Enable Switch' off
        check 'Left AMP PCM Gain' 4
        check 'Left Digital PCM Volume' 789
        check 'HPOUT1 Digital Switch' off,off
        check 'HPOUT2 Digital Switch' off,off
        check 'SPKDAT1 Digital Switch' on,on
        check 'ABOX RDMA1_EN' 1
        check 'ABOX NSRC0' 9
        pcm=/proc/asound/card0/pcm1p/sub0/status
        pointer() { awk '/^hw_ptr/ {print $NF}' "$pcm"; }
        before=$(pointer)
        sleep 0.25
        test "$(pointer)" -gt "$before"
    """])
    return True


def cleanup(ident, armed):
    # A failed disarm must never prevent an attempted hangup. Do not touch
    # an unrelated incoming or replacement call.
    try:
        if ident is not None:
            calls = parse_calls(bus("GetCalls"), expected_number="1200")
            if len(calls) == 1 and calls[0][0] == ident:
                require_true("HangupCallById", "u", ident)
            elif calls:
                raise RuntimeError("Call changed")
            for _ in range(10):
                if not parse_calls(bus("GetCalls")) and parse_status(
                        bus("GetVoiceStatus")).get("calls") == "idle":
                    if remote(["bash", "-c", "if test ! -e /run/nuxel-radio/call-audio.state "
                               "&& test ! -e /run/nuxel-call-audio.state; then echo cleared; fi"]) == "cleared":
                        return
                time.sleep(0.5)
            raise RuntimeError("Teardown not confirmed")
    finally:
        if armed:
            require_true("AcceptanceEnd")


def main():
    if len(sys.argv) not in (3, 4) or sys.argv[1] not in ("1", "2", "3") or sys.argv[2] != "earpiece":
        print("usage: NUXEL_OWNER_PRESENT=1 acceptance-controller.sh 1|2|3 earpiece [candidate]", file=sys.stderr)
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
    if app not in GUI_APPS:
        print("Invalid NUXEL_ACCEPTANCE_APP", file=sys.stderr)
        return 2
    candidate = base + "-" + app + "-" + str(time.time_ns())
    if len(candidate) >= 80:
        print("Candidate including app and nonce is too long; use a short commit hash.", file=sys.stderr)
        return 2
    ident = None
    armed = False
    result = "ERROR"
    try:
        status = parse_status(bus("GetVoiceStatus"))
        if status.get("registration") != "registered" or status.get("volte") != "available":
            raise RuntimeError("IMS voice is not ready")
        if parse_calls(bus("GetCalls")):
            raise RuntimeError("Existing call: refusing to dial")
        if status.get("ear_guard") != "1200-only" or status.get("calls") != "idle":
            raise RuntimeError("Guard or idle state missing")
        # A separate, owner-approved one-shot permit is required on the device.
        # This observer never creates or refreshes one.
        remote(["test", "-s", "/run/nuxel-radio/ear-allow"])
        print("Use " + app + " in foreground for the approved 1200 call. Keep the phone away from your ear. Wait for the keypad prompt.", flush=True)
        deadline = time.monotonic() + 90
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
        route_deadline = time.monotonic() + 10
        while True:
            if check_receiver(app):
                break
            if time.monotonic() >= route_deadline:
                raise RuntimeError("Active call route not confirmed")
            time.sleep(0.5)
        if parse_calls(bus("GetCalls"), expected_number="1200") != [(ident, "active", False)]:
            raise RuntimeError("Call changed before arming")
        require_true("AcceptanceBegin", "uuss", round_no, ident, route, candidate)
        armed = True
        print("Press * only for clear top receiver and silent bottom speaker, or # for failure within 30 seconds.", flush=True)
        deadline = time.monotonic() + OWNER_DECISION_SECONDS
        result = "TIMEOUT"
        while True:
            # Final poll also accepts an on-time event delivered just after the
            # local deadline; radiod rejects decisions at/after its own 30 s limit.
            # journalctl --grep returns 1 for an empty match set. Filter on the
            # handset with sed so an empty interval keeps the window open.
            lines = remote(["bash", "-o", "pipefail", "-c",
                            "journalctl -b -u nuxel-radiod --no-pager -o cat --since=-1min | "
                            "sed -n '/owner_audio_acceptance/p'"]).splitlines()
            for line in lines:
                decision = matches_event(line, ident, round_no, route, candidate)
                if decision:
                    if decision == "PASS" and (
                            parse_calls(bus("GetCalls"), expected_number="1200") != [(ident, "active", False)]
                            or not check_receiver(app)):
                        raise RuntimeError("Receiver no longer verified")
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
            cleanup(ident, armed)
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError):
            print("Cleanup not confirmed; inspect handset before retry.", file=sys.stderr)
            result = "ERROR"
    print("RESULT=" + result)
    return {"PASS": 0, "FAIL": 5, "TIMEOUT": 4}.get(result, 3)

if __name__ == "__main__":
    sys.exit(main())
