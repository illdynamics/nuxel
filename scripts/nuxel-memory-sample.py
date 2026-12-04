#!/usr/bin/env python3
"""Opt-in, read-only memory/FD sampler. JSON lines to stdout; no daemon."""
import argparse
import json
import os
import time
from pathlib import Path

PROC = Path("/proc")
DEFAULT = ("phoc", "nuxel", "WebKit", "radiod", "pipewire", "wireplumber", "NetworkManager")
FIELDS = ("VmRSS", "RssAnon", "RssFile", "VmSwap", "Threads")
ROLLUP = ("Pss", "Private_Clean", "Private_Dirty", "SwapPss")
MEM = ("MemAvailable", "MemFree", "Cached", "SwapFree", "Slab", "SReclaimable", "SUnreclaim")

def values(path, keys):
    result = {}
    try:
        for line in path.read_text().splitlines():
            key, sep, value = line.partition(":")
            if sep and key in keys:
                try:
                    result[key] = int(value.split()[0])
                except (IndexError, ValueError):
                    pass
    except OSError:
        pass
    return result

def identity(path):
    # /proc/PID/stat field 22; comm may itself contain spaces or parentheses.
    stat = (path / "stat").read_text()
    return int(stat[stat.rfind(")") + 2:].split()[19])

def sample(prefixes, pss):
    rows = []
    for path in PROC.iterdir():
        if not path.name.isdecimal():
            continue
        try:
            start = identity(path)
            comm = (path / "comm").read_text().strip()
            if not any(comm.lower().startswith(p.lower()) for p in prefixes):
                continue
            row = {"pid": int(path.name), "start_ticks": start, "comm": comm,
                   "status": values(path / "status", FIELDS)}
            try:
                row["fds"] = len(os.listdir(path / "fd"))
            except OSError:
                row["fds"] = None
            if pss:
                row["rollup"] = values(path / "smaps_rollup", ROLLUP)
            if identity(path) == start and row["status"]:
                rows.append(row)
        except (OSError, ValueError, IndexError):
            continue
    return {"unix_time": time.time(), "monotonic_s": time.monotonic(),
            "meminfo_kib": values(PROC / "meminfo", MEM),
            "processes": sorted(rows, key=lambda row: row["pid"])}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", type=float, default=30)
    parser.add_argument("--samples", type=int, default=120)
    parser.add_argument("--prefix", action="append", help="comm prefix; repeat as needed")
    parser.add_argument("--pss", action="store_true", help="optional smaps_rollup read")
    args = parser.parse_args()
    if not 5 <= args.interval <= 3600 or not 1 <= args.samples <= 10000:
        parser.error("interval must be 5..3600 seconds; samples 1..10000")
    deadline = time.monotonic()
    try:
        for index in range(args.samples):
            if index:
                time.sleep(max(0, deadline - time.monotonic()))
            print(json.dumps(sample(args.prefix or DEFAULT, args.pss), separators=(",", ":")), flush=True)
            deadline = max(deadline + args.interval, time.monotonic())
    except (KeyboardInterrupt, BrokenPipeError):
        return 0
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
