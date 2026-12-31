#!/usr/bin/env python3
"""Nuxel SMOOTHAGEDDON performance toolkit (read-only sampler + comparer).

Collects the real Nuxel daily-driver graphics/system signals on the S10+ and
produces a comparable baseline/candidate report.  Every value is either read
from a kernel/proc/sys file or marked unavailable; nothing is estimated or
fabricated.

Collected per sample:
  * GPU utilisation + GPU clock (/sys/devices/platform/18500000.mali/* and the
    /sys/class/misc/mali0/device fallbacks nuxel-sys-sample uses)
  * CPU utilisation (aggregate /proc/stat delta) + per-core CPU kHz
  * compositor frame presentation timing from /run/nuxel-zc-present.json:
    completed presentations, fps_1s, frame-time p50/p95/p99 (ms), max gap,
    fence timeouts, failed commits, synchronous producers
  * per-process RSS (smaps_rollup Pss/Uss fallback) and open fd count
  * open descriptor classes (dmabuf / memfd / udmabuf) per tracked process
  * thermal zones, battery capacity/status/current/voltage/temp, meminfo
  * transport classification (DMA-BUF vs SHM vs unknown) from the compositor
    surface evidence + final output telemetry
  * application startup timestamps (first observation of a tracked comm)

The sampler is intentionally passive: it never writes to /dev/fb0, never
opens /dev/video*, never changes a governor or thermal setting.  Its output is
JSON (a summary, or JSONL with --jsonl) so a baseline and a candidate run can
be diffed with --compare.

Usage (phone):
  nuxel-smooth-sample.py --seconds 60 --out /var/lib/nuxel/benchmarks/smooth.json
  nuxel-smooth-sample.py --compare baseline.json candidate.json
  nuxel-smooth-sample.py --seconds 10 --sysroot /tmp/fixture   # offline test

Exit status is 0 for a completed sample/report; non-zero if the target is not
the expected S10+ unless --allow-any-host is passed (fixtures/CI).
"""
import argparse
import glob
import json
import os
import re
import sys
import time

SCHEMA = "nuxel.smooth-sample/1"
GPU_PLATFORM = "/sys/devices/platform/18500000.mali"
GPU_MISC = "/sys/class/misc/mali0/device"
ZC_FILE = "/run/nuxel-zc-present.json"
SURFACE_EVIDENCE = "/run/nuxel-surface-evidence.json"
DEFAULT_WATCH = ("phoc", "nuxel-pwa-host", "WebKitWebProcess", "nuxel-navdock",
                 "nuxel-statusbar", "nuxel-isp", "pipewire", "wireplumber",
                 "GStreamer", "nuxel-bridge")


def _path(sysroot, p):
    return os.path.join(sysroot, p.lstrip("/")) if sysroot else p


def read(sysroot, p, limit=1 << 20):
    try:
        with open(_path(sysroot, p), "r", errors="replace") as f:
            return f.read(limit).strip()
    except OSError:
        return ""


def _int(text):
    try:
        return int(text.strip().split()[0])
    except (ValueError, IndexError):
        return None


def _float(text):
    try:
        return float(text.strip().split()[0])
    except (ValueError, IndexError):
        return None


def _json(path, sysroot):
    raw = read(sysroot, path)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return None


def is_target(sysroot):
    """True only for the S10+ (beyond2lte/Exynos9820) or an offline fixture.

    A host/dev machine that happens to be Linux with /proc is NOT accepted:
    its kernel paths differ, so a fake baseline would be misleading.
    """
    model = read(sysroot, "/proc/device-tree/model").lower()
    if model:
        return "beyond2lte" in model and "exynos9820" in model
    # No device-tree model: only an explicit offline fixture root is accepted.
    return bool(sysroot) and os.path.exists(_path(sysroot, "/proc/stat"))


def cpu_stat(sysroot):
    line = read(sysroot, "/proc/stat").splitlines()
    if not line:
        return None
    v = [int(x) for x in line[0].split()[1:9]]
    total = sum(v)
    idle = v[3] + (v[4] if len(v) > 4 else 0)
    return total, idle


def cpu_freq_khz(sysroot):
    out = {}
    for p in sorted(glob.glob(_path(sysroot, "/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq")),
                    key=lambda x: int(re.search(r"cpu(\d+)", x).group(1))):
        cpu = int(re.search(r"cpu(\d+)", p).group(1))
        v = _int(read("", p))
        if v is not None:
            out[cpu] = v
    return out


def gpu_state(sysroot):
    util = _int(read(sysroot, GPU_PLATFORM + "/utilization"))
    if util is None:
        util = _int(read(sysroot, "/sys/kernel/gpu/gpu_busy"))
    clock = _int(read(sysroot, GPU_PLATFORM + "/clock"))
    if clock is None:
        clock = _int(read(sysroot, GPU_MISC + "/clock"))
    runtime = read(sysroot, GPU_MISC + "/power/runtime_status")
    return {"util_pct": util, "clock_khz": clock, "runtime_status": runtime or None}


def thermal(sysroot):
    out = {}
    for z in sorted(glob.glob(_path(sysroot, "/sys/class/thermal/thermal_zone*"))):
        name = read("", os.path.join(z, "type")) or os.path.basename(z)
        val = _int(read("", os.path.join(z, "temp")))
        if val is not None:
            out[name] = val
    return out


def battery(sysroot):
    base = "/sys/class/power_supply/battery"
    return {
        "capacity_pct": _int(read(sysroot, base + "/capacity")),
        "status": read(sysroot, base + "/status") or None,
        "current_ua": _int(read(sysroot, base + "/current_now")),
        "voltage_uv": _int(read(sysroot, base + "/voltage_now")),
        "temp_deci_c": _int(read(sysroot, base + "/temp")),
    }


def pids_of(sysroot, comm):
    out = []
    for d in glob.glob(_path(sysroot, "/proc/[0-9]*")):
        pid = int(d.rsplit("/", 1)[1])
        if read("", os.path.join(d, "comm")) == comm:
            out.append(pid)
    return sorted(out)


def proc_stats(sysroot, pid):
    """RSS/PSS + open fds + fd classes.  Missing PSS falls back to VmRSS."""
    pss_kb = rss_kb = None
    rollup = read("", _path(sysroot, "/proc/%d/smaps_rollup" % pid))
    for line in rollup.splitlines():
        if line.startswith("Pss:"):
            pss_kb = _int(line.split(":", 1)[1])
        elif line.startswith("Rss:"):
            rss_kb = _int(line.split(":", 1)[1])
    if pss_kb is None:
        statm = read("", _path(sysroot, "/proc/%d/statm" % pid)).split()
        if len(statm) >= 2:
            page = 4096
            try:
                rss_kb = int(statm[1]) * (os.sysconf("SC_PAGE_SIZE") // 1024 or page // 1024)
            except (ValueError, OSError):
                rss_kb = None
    fds_dir = _path(sysroot, "/proc/%d/fd" % pid)
    fds = dmabuf = memfd = 0
    try:
        for name in os.listdir(fds_dir):
            fds += 1
            try:
                target = os.readlink(os.path.join(fds_dir, name))
            except OSError:
                continue
            low = target.lower()
            if "dmabuf" in low:
                dmabuf += 1
            if "memfd" in low:
                memfd += 1
    except OSError:
        fds = None
    return {"pss_kb": pss_kb, "rss_kb": rss_kb, "fds": fds,
            "dmabuf_fds": dmabuf, "memfd_fds": memfd}


def zc_telemetry(sysroot):
    doc = _json(ZC_FILE, sysroot)
    if not isinstance(doc, dict):
        return None
    keys = ("pid", "backend", "monotonic_ms", "buffers_seen", "reuse",
            "submitted", "completed", "failed_commits", "fence_timeouts",
            "synchronous_producers", "fps_1s", "fps_5s", "ft_ms_p50_5s",
            "ft_ms_p95_5s", "ft_ms_p99_5s", "max_gap_ms", "display_on",
            "secure_authorized", "wake_pending", "fatal")
    return {k: doc.get(k) for k in keys}


def surface_evidence(sysroot):
    doc = _json(SURFACE_EVIDENCE, sysroot)
    if not isinstance(doc, dict):
        return None
    return doc


def classify_transport(zc, se, fds):
    """Name the real transport; never claim DMA-BUF unless it was observed."""
    if se and se.get("qualified") and se.get("dmabuf_commits", 0) > 0 and se.get("shm_commits", 0) == 0:
        client = "dmabuf"
    elif se and se.get("shm_commits", 0) > 0 and se.get("dmabuf_commits", 0) == 0:
        client = "shm"
    elif se is not None:
        client = "mixed-or-unproven"
    else:
        client = "unknown"
    backend = (zc or {}).get("backend")
    if backend == "native-decon":
        panel = "native-decon (compositor->panel DMA-BUF)"
    elif backend == "dmabuf-screencopy-decon":
        panel = "dmabuf-screencopy-decon (GPU blit + DMA-BUF)"
    elif fds and fds.get("dmabuf_fds", 0) > 0 and backend is None:
        panel = "unknown (dmabuf fd present, no telemetry)"
    else:
        panel = "unknown"
    return {"client_to_compositor": client, "compositor_to_panel": panel,
            "zero_cpu_copy_scanout": backend == "native-decon" and bool(zc and not zc.get("fatal")),
            "dmabuf_fds_observed": bool(fds and fds.get("dmabuf_fds", 0) > 0),
            "memfd_fds_observed": bool(fds and fds.get("memfd_fds", 0) > 0)}


def percentile(values, pct):
    vals = sorted(v for v in values if v is not None)
    if not vals:
        return None
    k = (len(vals) - 1) * pct / 100.0
    lo, hi = int(k), min(int(k) + 1, len(vals) - 1)
    if lo == hi:
        return vals[lo]
    return round(vals[lo] + (vals[hi] - vals[lo]) * (k - lo), 2)


def sample_once(sysroot, watch, started):
    now = time.time()
    out = {"t": round(now, 3), "elapsed_s": round(now - started, 3)}
    cs = cpu_stat(sysroot)
    out["_cpu_stat"] = cs
    out["cpu_khz"] = cpu_freq_khz(sysroot)
    out["gpu"] = gpu_state(sysroot)
    out["thermal_mc"] = thermal(sysroot)
    out["battery"] = battery(sysroot)
    meminfo = {}
    for line in read(sysroot, "/proc/meminfo").splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            if k in ("MemTotal", "MemAvailable", "MemFree", "Cached"):
                meminfo[k] = _int(v)
    out["meminfo_kb"] = meminfo
    procs = {}
    for comm in watch:
        stats = {"pids": 0, "pss_kb": 0, "rss_kb": 0, "fds": 0,
                 "dmabuf_fds": 0, "memfd_fds": 0}
        for pid in pids_of(sysroot, comm):
            st = proc_stats(sysroot, pid)
            stats["pids"] += 1
            for k in ("pss_kb", "rss_kb", "fds", "dmabuf_fds", "memfd_fds"):
                if st.get(k) is not None:
                    stats[k] += st[k]
        if stats["pids"]:
            stats["first_seen_t"] = round(now - started, 3)
        procs[comm] = stats
    out["procs"] = procs
    out["zc"] = zc_telemetry(sysroot)
    out["surface_evidence"] = surface_evidence(sysroot)
    return out


def summarize(samples, watch):
    """Build the comparable summary: p50/p95/p99 + averages + transport."""
    if not samples:
        return {"schema": SCHEMA, "status": "empty", "samples": 0}
    cpu_pcts, gpu_utils, gpu_clocks = [], [], []
    prev = None
    for s in samples:
        cs = s.get("_cpu_stat")
        if prev and cs:
            tot = cs[0] - prev[0]
            idle = cs[1] - prev[1]
            if tot > 0:
                cpu_pcts.append(round(100.0 * (1 - idle / tot), 2))
        prev = cs
        g = s.get("gpu") or {}
        if g.get("util_pct") is not None:
            gpu_utils.append(g["util_pct"])
        if g.get("clock_khz") is not None:
            gpu_clocks.append(g["clock_khz"])
    last = samples[-1]
    zc = last.get("zc") or {}
    se = last.get("surface_evidence")
    agg_fds = {"dmabuf_fds": 0, "memfd_fds": 0, "fds": 0}
    for comm in watch:
        p = (last.get("procs") or {}).get(comm) or {}
        for k in agg_fds:
            agg_fds[k] += p.get(k, 0) or 0
    used_before = None
    for s in samples:
        z = s.get("zc")
        if z and z.get("completed") is not None:
            used_before = z["completed"]
            break
    used_after = (samples[-1].get("zc") or {}).get("completed")
    presented = None
    if used_before is not None and used_after is not None and used_after >= used_before:
        presented = used_after - used_before
    therm = {}
    for s in samples:
        for z, v in (s.get("thermal_mc") or {}).items():
            therm.setdefault(z, []).append(v)
    bat = last.get("battery") or {}
    return {
        "schema": SCHEMA,
        "status": "measured",
        "samples": len(samples),
        "window_s": round(samples[-1].get("elapsed_s", 0), 2),
        "cpu_util_pct": {"avg": round(sum(cpu_pcts) / len(cpu_pcts), 2) if cpu_pcts else None,
                          "p95": percentile(cpu_pcts, 95) if cpu_pcts else None},
        "gpu_util_pct": {"avg": round(sum(gpu_utils) / len(gpu_utils), 2) if gpu_utils else None,
                          "max": max(gpu_utils) if gpu_utils else None},
        "gpu_clock_khz": {"avg": round(sum(gpu_clocks) / len(gpu_clocks), 1) if gpu_clocks else None,
                           "max": max(gpu_clocks) if gpu_clocks else None},
        "frame_presentation": {
            "completed_delta": presented,
            "fps_1s": zc.get("fps_1s"), "fps_5s": zc.get("fps_5s"),
            "ft_ms_p50_5s": zc.get("ft_ms_p50_5s"),
            "ft_ms_p95_5s": zc.get("ft_ms_p95_5s"),
            "ft_ms_p99_5s": zc.get("ft_ms_p99_5s"),
            "max_gap_ms": zc.get("max_gap_ms"),
            "fence_timeouts": zc.get("fence_timeouts"),
            "failed_commits": zc.get("failed_commits"),
            "synchronous_producers": zc.get("synchronous_producers"),
            "backend": zc.get("backend"),
        },
        "transport": classify_transport(zc, se, agg_fds),
        "descriptor_totals": agg_fds,
        "thermal_mc": {k: {"min": min(v), "max": max(v)} for k, v in therm.items()},
        "battery": bat,
        "processes": last.get("procs"),
        "unavailable": ([] if zc else ["frame_presentation"]),
        "fabricated": False,
    }


def compare_reports(base, cand):
    """Comparable baseline vs candidate deltas.  Absent data stays absent."""
    def get(doc, *keys):
        cur = doc
        for k in keys:
            if not isinstance(cur, dict):
                return None
            cur = cur.get(k)
        return cur
    fields = [
        ("cpu_util_pct.avg", ("cpu_util_pct", "avg")),
        ("gpu_util_pct.avg", ("gpu_util_pct", "avg")),
        ("gpu_clock_khz.avg", ("gpu_clock_khz", "avg")),
        ("frame.ft_ms_p50_5s", ("frame_presentation", "ft_ms_p50_5s")),
        ("frame.ft_ms_p95_5s", ("frame_presentation", "ft_ms_p95_5s")),
        ("frame.ft_ms_p99_5s", ("frame_presentation", "ft_ms_p99_5s")),
        ("frame.fps_1s", ("frame_presentation", "fps_1s")),
        ("battery.capacity_pct", ("battery", "capacity_pct")),
    ]
    rows = []
    for name, keys in fields:
        b, c = get(base, *keys), get(cand, *keys)
        delta = None
        if isinstance(b, (int, float)) and isinstance(c, (int, float)):
            delta = round(c - b, 2)
        rows.append({"metric": name, "baseline": b, "candidate": c, "delta": delta})
    return {"schema": SCHEMA, "kind": "comparison",
            "baseline_schema": base.get("schema"), "candidate_schema": cand.get("schema"),
            "baseline_status": base.get("status"), "candidate_status": cand.get("status"),
            "metrics": rows,
            "note": "delta = candidate - baseline; null means the signal was not measured"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--interval", type=float, default=1.0)
    ap.add_argument("--out", help="write the summary JSON here")
    ap.add_argument("--jsonl", action="store_true", help="emit raw samples as JSONL to --out")
    ap.add_argument("--watch", action="append", default=[],
                    help="extra comm name to track (repeatable)")
    ap.add_argument("--sysroot", default="", help=argparse.SUPPRESS)  # offline fixture root
    ap.add_argument("--allow-any-host", action="store_true",
                    help="skip the S10+ target check (fixtures/CI)")
    ap.add_argument("--compare", nargs=2, metavar=("BASELINE", "CANDIDATE"),
                    help="compare two summary JSON files and exit")
    args = ap.parse_args(argv)

    if args.compare:
        with open(args.compare[0]) as f:
            base = json.load(f)
        with open(args.compare[1]) as f:
            cand = json.load(f)
        print(json.dumps(compare_reports(base, cand), indent=2))
        return 0

    if not args.allow_any_host and not is_target(args.sysroot):
        sys.stderr.write("nuxel-smooth-sample: not the expected S10+ target "
                         "(use --allow-any-host for fixtures)\n")
        return 2

    watch = list(DEFAULT_WATCH) + list(args.watch)
    started = time.time()
    samples = []
    deadline = started + args.seconds
    while time.time() < deadline or not samples:
        t0 = time.time()
        s = sample_once(args.sysroot, watch, started)
        if args.jsonl:
            s.pop("_cpu_stat", None)
            s.pop("surface_evidence", None)
            print(json.dumps(s, sort_keys=True))
        samples.append(s)
        if args.seconds and time.time() >= deadline:
            break
        time.sleep(max(0.02, args.interval - (time.time() - t0)))
    summary = summarize(samples, watch)
    summary["interval_s"] = args.interval
    summary["sysroot_used"] = bool(args.sysroot)
    if args.out:
        with open(args.out, "w") as f:
            json.dump(summary, f, indent=2)
            f.write("\n")
        if not args.jsonl:
            print(json.dumps(summary, indent=2))
    else:
        print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
