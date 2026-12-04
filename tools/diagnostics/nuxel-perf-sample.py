#!/usr/bin/env python3
"""PERF13: bounded, opt-in Linux runtime diagnostics; stdout JSON only."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import time

MAX_PIDS = 4096
MAX_READ = 256 * 1024
MEM_KEYS = ("MemTotal", "MemAvailable", "MemFree", "Cached", "SwapTotal", "SwapFree",
            "Dirty", "Writeback", "Slab", "SReclaimable")


def read(path):
    try:
        with path.open(encoding="utf-8", errors="replace") as stream:
            value = stream.read(MAX_READ + 1)
        return value if len(value) <= MAX_READ else None
    except OSError:
        return None


def ints(value):
    try:
        return [int(x) for x in value.split()]
    except ValueError:
        return None


def cpu_stat(raw):
    for line in (raw or "").splitlines():
        if line.startswith("cpu "):
            fields = ints(line[4:])
            if fields and len(fields) >= 8 and min(fields[:8]) >= 0:
                return {"total": sum(fields[:8]), "idle": fields[3] + fields[4]}
    return None


def memory(raw):
    result = {}
    for line in (raw or "").splitlines():
        key, sep, value = line.partition(":")
        fields = value.split()
        if sep and key in MEM_KEYS and len(fields) == 2 and fields[1] == "kB":
            if fields[0].isdigit():
                result[key] = int(fields[0])
    return {key: result.get(key) for key in MEM_KEYS}


def process_stat(raw, pid, page_size):
    # comm can contain spaces, newlines and parentheses; use the last ')'.
    if not raw:
        return None
    left, right = raw.find("("), raw.rfind(")")
    if left < 0 or right <= left or raw[:left].strip() != str(pid):
        return None
    fields = raw[right + 1:].split()
    try:
        ticks = int(fields[11]) + int(fields[12])
        start = int(fields[19])
        rss = int(fields[21])
        if min(ticks, start, rss) < 0:
            return None
        name = re.sub(r"[\x00-\x1f\x7f]", "?", raw[left + 1:right])[:64]
        return {"pid": pid, "comm": name, "start_ticks": start,
                "cpu_ticks": ticks, "rss_kib": rss * page_size // 1024}
    except (IndexError, ValueError):
        return None


def network(raw):
    if raw is None:
        return None
    result = {}
    for line in raw.splitlines()[2:]:
        name, sep, values = line.rpartition(":")
        fields = ints(values)
        if sep and fields and len(fields) == 16 and min(fields) >= 0:
            result[name.strip()] = [fields[i] for i in (0, 1, 2, 3, 8, 9, 10, 11)]
    return result


def disks(raw):
    if raw is None:
        return None
    result = {}
    for line in raw.splitlines():
        f = line.split()
        if len(f) < 14:
            continue
        v = ints(" ".join(f[3:14]))
        if v and min(v) >= 0:
            result[":".join(f[:3])] = [v[i] for i in (0, 2, 4, 6, 9)]
    return result


def delta_map(before, after, keys):
    if before is None or after is None:
        return None
    result = {}
    for name in sorted(before.keys() & after.keys()):
        pairs = zip(before[name], after[name])
        result[name] = {key: b - a if b >= a else None
                        for key, (a, b) in zip(keys, pairs)}
    return result


def snapshot(proc=Path("/proc")):
    begin = time.monotonic()
    cpu = cpu_stat(read(proc / "stat"))
    mem = memory(read(proc / "meminfo"))
    net = network(read(proc / "net/dev"))
    disk = disks(read(proc / "diskstats"))
    processes = {}
    page_size = os.sysconf("SC_PAGE_SIZE")
    seen = skipped = 0
    truncated = False
    process_error = False
    try:
        with os.scandir(proc) as entries:
            for entry in entries:
                if not entry.name.isascii() or not entry.name.isdigit():
                    continue
                if seen >= MAX_PIDS:
                    truncated = True
                    break
                seen += 1
                pid = int(entry.name)
                row = process_stat(read(proc / entry.name / "stat"), pid,
                                   page_size)
                if row is None:
                    skipped += 1
                else:
                    processes[(pid, row["start_ticks"])] = row
    except OSError:
        process_error = True
    end = time.monotonic()
    return {"at": (begin + end) / 2, "scan_s": end - begin, "cpu": cpu,
            "memory_kib": mem, "network": net, "disks": disk, "processes": processes,
            "seen": seen, "skipped": skipped, "truncated": truncated,
            "process_error": process_error}


def interval(before, after, hz, top):
    elapsed = after["at"] - before["at"]
    cpu = None
    a, b = before["cpu"], after["cpu"]
    if a is not None and b is not None:
        total, idle = b["total"] - a["total"], b["idle"] - a["idle"]
        if total > 0 and 0 <= idle <= total:
            cpu = round(100 * (total - idle) / total, 3)
    old, new = before["processes"], after["processes"]
    rows = []
    for identity, row in new.items():
        previous = old.get(identity)
        ticks = row["cpu_ticks"] - previous["cpu_ticks"] if previous else -1
        rows.append(dict(row, cpu_one_core_pct=round(100 * ticks / hz / elapsed, 3)
                         if ticks >= 0 and elapsed > 0 else None,
                         rss_delta_kib=row["rss_kib"] - previous["rss_kib"] if previous else None))
    stable = [r for r in rows if r["cpu_one_core_pct"] is not None]
    growth = [r for r in rows if r["rss_delta_kib"] is not None]
    # RSS is not PSS; shared memory must not be summed across processes.
    return {"elapsed_s": round(elapsed, 6), "scan_s": round(after["scan_s"], 6),
            "cpu_busy_pct": cpu, "memory_kib": after["memory_kib"],
            "process_coverage": {k: after[k] for k in ("seen", "skipped", "truncated", "process_error")},
            "matched_processes": len(old.keys() & new.keys()),
            "new_observed_processes": len(new.keys() - old.keys()),
            "disappeared_observed_processes": len(old.keys() - new.keys()),
            "top_cpu": sorted(stable, key=lambda r: (-r["cpu_one_core_pct"], r["pid"]))[:top],
            "top_rss": sorted(rows, key=lambda r: (-r["rss_kib"], r["pid"]))[:top],
            "top_rss_growth": sorted(growth, key=lambda r: (-r["rss_delta_kib"], r["pid"]))[:top],
            "network_delta": delta_map(before["network"], after["network"],
                ("rx_bytes", "rx_packets", "rx_errors", "rx_drops", "tx_bytes", "tx_packets", "tx_errors", "tx_drops")),
            "disk_delta": delta_map(before["disks"], after["disks"],
                ("reads", "sectors_read", "writes", "sectors_written", "io_ms"))}


def command(argv):
    try:
        result = subprocess.run(argv, capture_output=True, text=True, errors="replace",
                                timeout=5, env=dict(os.environ, LC_ALL="C", SYSTEMD_COLORS="0",
                                                   SYSTEMD_PAGER="cat"))
        return {"returncode": result.returncode, "stdout": result.stdout[:MAX_READ],
                "truncated": len(result.stdout) > MAX_READ}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"returncode": None, "stdout": None, "error": type(exc).__name__}


def thermal():
    zones = {}
    for zone in sorted(Path("/sys/class/thermal").glob("thermal_zone*"))[:128]:
        kind, value = read(zone / "type"), read(zone / "temp")
        try:
            value = int(value.strip()) if value is not None else None
        except ValueError:
            value = None
        zones[zone.name] = {"type": kind.strip()[:128] if kind else None, "millidegrees_c": value}
    return zones


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", type=int, default=2, choices=range(1, 61), metavar="1..60")
    parser.add_argument("--samples", type=int, default=5, choices=range(1, 61), metavar="1..60")
    parser.add_argument("--top", type=int, default=15, choices=range(1, 101), metavar="1..100")
    parser.add_argument("--systemd", action="store_true", help="read boot timing and failed units after sampling")
    parser.add_argument("--thermal", action="store_true", help="read thermal zones before and after sampling")
    args = parser.parse_args()
    if args.interval * args.samples > 300:
        parser.error("interval * samples must not exceed 300 seconds")
    hz = os.sysconf("SC_CLK_TCK")
    boot_id = read(Path("/proc/sys/kernel/random/boot_id"))
    report = {"schema": 1, "kernel": os.uname().release, "machine": os.uname().machine,
              "boot_id": boot_id.strip() if boot_id else None, "clock_ticks_per_second": hz,
              "collector_pid": os.getpid(), "requested_interval_s": args.interval,
              "requested_samples": args.samples, "top_limit": args.top, "samples": []}
    if args.thermal:
        report["thermal_before"] = thermal()
    before = snapshot()
    for _ in range(args.samples):
        time.sleep(args.interval)
        after = snapshot()
        report["samples"].append(interval(before, after, hz, args.top))
        before = after
    if args.thermal:
        report["thermal_after"] = thermal()
    if args.systemd:
        report["systemd"] = {
            "time": command(["systemd-analyze", "time"]),
            "critical_chain": command(["systemd-analyze", "critical-chain"]),
            "failed_units": command(["systemctl", "--failed", "--no-legend", "--no-pager", "--plain"]),
            "state": command(["systemctl", "is-system-running"])}
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
