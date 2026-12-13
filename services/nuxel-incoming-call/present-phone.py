#!/usr/bin/env python3
"""Present the native Phone through the authenticated Home launcher.

Run only as the incoming-call watcher child. Never answer, unlock, or
launch via a raw systemd-run. No caller number, token or secret is logged.
"""
import json
import sys
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8080/api/v1"
LOCK = Path("/run/nuxel/security/lock-state.json")
SECRET = Path("/etc/nuxel/keyring-launcher.secret")
RADIO_BUS = "unix:path=/run/nuxel-wayland/bus"


def unlocked():
    try:
        return json.loads(LOCK.read_text()).get("locked") is False
    except (OSError, ValueError, AttributeError):
        return False


def offered(call_id):
    import dbus
    bus = dbus.bus.BusConnection(RADIO_BUS)
    try:
        radio = dbus.Interface(bus.get_object("nl.nuxel.Radio1",
                             "/nl/nuxel/Radio1", introspect=False), "nl.nuxel.Radio1")
        return any(int(c[0]) == call_id and bool(c[3]) and
                   str(c[1]) in ("incoming", "ringing", "waiting")
                   for c in radio.GetCalls(timeout=2))
    finally:
        bus.close()


def post(path, body, headers, timeout):
    request = urllib.request.Request(BASE + path, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", **headers}, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read(65536))


def main():
    try:
        call_id = int(sys.argv[1])
        if call_id <= 0 or not unlocked() or not offered(call_id):
            return 2
        secret = SECRET.read_text().strip()
        if len(secret) != 64:
            return 1
        mint = post("/auth/app-token", {"app_id": "org.nuxel.Home"},
                    {"X-Nuxel-Launcher-Secret": secret}, 3)
        token = mint.get("token")
        if not isinstance(token, str) or not token:
            return 1
        # The offer may have vanished during token minting. The launcher
        # additionally checks the authoritative lock provider before focus.
        if not unlocked() or not offered(call_id):
            return 2
        result = post("/apps/exec",
                      {"app_id": "org.nuxel.Home", "target": "org.nuxel.Dialer"},
                      {"Authorization": "Bearer " + token}, 12)
        if result.get("success") is True:
            print("incoming Phone presentation requested", flush=True)
            return 0
    except Exception as exc:
        # Class only: HTTP bodies and exception messages may contain data.
        print("incoming Phone presentation unavailable: " + type(exc).__name__,
              file=sys.stderr, flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
