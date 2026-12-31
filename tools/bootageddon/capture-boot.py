#!/usr/bin/env python3
"""Read-only, private host capture of a single already-running beyond2lte boot."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import time

PROFILER = Path(__file__).with_name("nuxel-boot-profile.py")
SSH = ["ssh", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes", "-oConnectTimeout=5",
       "-oLogLevel=ERROR", "nuxel-s10"]
CLOCK = """python3 -c 'import json,time
from pathlib import Path
read=lambda p:Path(p).read_text().strip()
assert "BEYOND2LTE" in read("/proc/device-tree/model").upper()
cmd=read("/proc/cmdline").split()
assert "androidboot.em.model=SM-G975F" in cmd and "androidboot.revision=26" in cmd
print(json.dumps([read("/proc/sys/kernel/random/boot_id"),time.monotonic_ns()]))'"""


def clock_sample():
    # The remote sample happened inside this host interval. Keep the bounds
    # instead of assuming SSH takes equal time in both directions.
    start = time.monotonic_ns()
    result = subprocess.check_output(SSH + [CLOCK], timeout=15)
    end = time.monotonic_ns()
    boot_id, device = json.loads(result)
    return dict(boot_id=boot_id, device_ns=device, host_before_ns=start,
                host_after_ns=end, offset_min_ns=start-device, offset_max_ns=end-device)


def kernel_markers(log):
    """First occurrence on the original dmesg clock, never journal ingestion time."""
    markers = {
        "nuxel-init: NUXEL_MARKER INITRAMFS_EXECUTED": "initramfs",
        "nuxel-init: NUXEL_MARKER ROOTFS_MOUNTED": "root_mounted",
        "nuxel-console: /dev/ttyGS0 ready - live channel UP": "console_ready",
        "nuxel-init: NUXEL_MARKER LIVE_CONSOLE_TTY_READY": "console_observed",
        "NUXEL_ANIM_MARKER FIRST_FRAME_COMMITTED": "animation_commit",
        "nuxel-init: NUXEL_MARKER MP4_FIRST_FRAME_READY": "animation_observed",
        "NUXEL_ANIM_MARKER ANIMATION_STOPPED": "animation_stopped",
    }
    found = {}
    for line in log.splitlines():
        match = re.fullmatch(r"\[\s*(\d+\.\d+)\]\s+(.+)", line)
        if match and match[2] in markers:
            found.setdefault(markers[match[2]], float(match[1]))
    return found


def attach_markers(doc, log):
    markers = doc["kernel_markers_s"] = kernel_markers(log)
    # A committed animation frame does not establish a visible T7.
    for point, key in (("T3", "initramfs"), ("T4", "root_mounted")):
        if key in markers:
            doc["timeline"][point] = dict(seconds=markers[key], clock="device-monotonic",
                                          source="dmesg nuxel-init " + key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new private directory outside the repo")
    parser.add_argument("--group", choices=["diagnostic", "baseline", "candidate"], default="diagnostic")
    parser.add_argument("--kind", choices=["cold", "warm"])
    parser.add_argument("--previous-id")
    args = parser.parse_args()
    if args.group != "diagnostic" and not (args.kind and args.previous_id):
        parser.error("matrix captures require --kind and --previous-id")
    out = args.directory
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    first = clock_sample()
    if first["boot_id"] == args.previous_id:
        raise SystemExit("unchanged boot ID")
    (out / "start.json").write_text(json.dumps(first))
    failures = []
    for name, command in [
        ("kernel.log", "dmesg"),
        ("journal.log", "journalctl -b -o short-monotonic --no-pager"),
        ("time.txt", "systemd-analyze time"),
        ("blame.txt", "systemd-analyze blame --no-pager"),
        ("chain.txt", "systemd-analyze critical-chain --no-pager"),
        ("wayland.txt", "systemd-analyze critical-chain nuxel-wayland.service --no-pager"),
        ("plot.svg", "systemd-analyze plot"),
        ("profile.json", "python3 - --group " + args.group),
    ]:
        with (out / name).open("wb") as stream:
            try:
                subprocess.run(SSH + ["LC_ALL=C " + command], check=True, stdout=stream,
                               input=PROFILER.read_bytes() if name == "profile.json" else None,
                               timeout=120)
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                failures.append(name)
    last = clock_sample()
    (out / "end.json").write_text(json.dumps(last))
    if first["boot_id"] != last["boot_id"] or failures:
        raise SystemExit(f"incomplete capture, check boot IDs and failed reads {failures}")
    doc = json.loads((out / "profile.json").read_text())
    if doc["identity"]["boot"]["boot_id"] != first["boot_id"]:
        raise SystemExit("profile boot ID mismatch")
    attach_markers(doc, (out / "kernel.log").read_text(errors="replace"))
    doc.update(boot_kind=args.kind, previous_id=args.previous_id, clock_samples=[first, last])
    (out / "profile.json").write_text(json.dumps(doc, indent=2) + "\n")
    print(first["boot_id"], "captured; external timing and readiness evidence required")


if __name__ == "__main__":
    main()
