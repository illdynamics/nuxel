#!/usr/bin/env python3
"""Run manually as root on the handset after approval. Never dials."""
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

APPS = ("nuxel-phone", "gnome-calls")
DIRECTORY = Path("/run/nuxel-radio")


def service_pid(unit):
    pid = int(subprocess.check_output(
        ["systemctl", "show", "-p", "MainPID", "--value", unit]))
    if pid <= 1:
        raise RuntimeError("Missing service owner")
    env = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
    if b"NUXEL_EAR_TEST=1" not in env:
        raise RuntimeError("Missing test guard")
    if unit == "nuxel-radiod" and (
            b"NUXEL_CALL_DEFAULT_ROUTE=earpiece" not in env or
            any(e.partition(b"=")[0] in (b"NUXEL_SIP_TRACE", b"NUXEL_DUMP_SDP",
                                         b"NUXEL_VOICE_FIXTURE", b"NUXEL_NSRC0_DUPLEX_CANDIDATE")
                for e in env)):
        raise RuntimeError("Unsafe route or diagnostic settings")
    return pid


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in APPS or not sys.stdin.isatty():
        raise SystemExit("Interactive usage after carrier and owner checks: permit.py nuxel-phone|gnome-calls")
    app = sys.argv[1]
    info = DIRECTORY.lstat()
    if os.geteuid() or info.st_uid or not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o077:
        raise SystemExit("Private root runtime required")
    phrase = f"approve one {app} 1200"
    if input(f"After confirming voicemail, cost and fresh owner consent, type '{phrase}': ") != phrase:
        raise SystemExit("No approval")
    pid = service_pid("nuxel-radiod")
    service_pid("nuxel-radio-bridge")
    if app == "gnome-calls":
        service_pid("nuxel-ofono-bridge")
    calls = subprocess.check_output(
        ["busctl", "--address=unix:path=/run/nuxel-wayland/bus", "call",
         "nl.nuxel.Radio1", "/nl/nuxel/Radio1", "nl.nuxel.Radio1", "GetCalls"])
    if calls.strip() != b"a(ussb) 0" or (DIRECTORY / "call-audio.state").exists():
        raise SystemExit("Handset not idle")
    fd = os.open(DIRECTORY / "ear-allow", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w") as out:
        out.write(f"{time.monotonic_ns() // 1_000_000} {pid} {app}\n")
    print("One GUI attempt permitted for 90 seconds. Start the observer before dialing.")


if __name__ == "__main__":
    main()
