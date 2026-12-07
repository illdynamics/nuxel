#!/usr/bin/env python3
"""Run the pinned upstream T-Rex workload; report only reviewed measurements."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import statistics
import subprocess
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
DESCRIPTOR = ROOT / "benchmarks/trex1080p/gl_trex_off.json"
PIN = "89aa956f43836798d1eaaab8ec32d3dc8b02eead"
BUILD_NAMES = re.compile(r"^(ninja(-build)?|g?make|cmake|cc1(plus)?|clang(\\+\\+)?(-[0-9]+)?|gcc|g\\+\\+|rustc|ld(\\.lld)?|lto1)$")
REFERENCES = [
    ("Galaxy S10+ SM-G975F", 99.025, "exact model, median"),
    ("Galaxy S10+ SM-G975F", 106.684, "exact model, mean"),
    ("Galaxy S10+ SM-G975F", 136.599, "exact model, best"),
    ("Galaxy S10+ Mali-G76", 96.672, "grouped model, median"),
    ("Galaxy S10+ Mali-G76", 171.126, "grouped model, best"),
]
LEADERBOARD = [
    ("iPhone XS Max", 210.285, "iOS GL (API caveat)"),
    ("OnePlus 6T A6010", 150.3, "Android GL"),
    ("Galaxy S9+ Snapdragon", 146.545, "Android GL"),
    ("Galaxy S10+ Snapdragon", 145.517, "Android GL"),
    ("Huawei Mate 20 Pro", 120.179, "Android GL"),
    ("Galaxy S10+ SM-G975F", 99.025, "Android GL, exact model"),
    ("Galaxy S10+ Mali-G76 grouped", 96.672, "Android GL, grouped"),
    ("Galaxy S9+ Exynos", 81.635, "Android GL"),
    ("Galaxy Note 9 Exynos", 78.654, "Android GL"),
]

def read(path):
    try:
        return Path(path).read_text(errors="replace").strip()
    except OSError:
        return ""

def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")

def build_busy():
    return any(BUILD_NAMES.fullmatch(read(p)) for p in Path("/proc").glob("[0-9]*/comm"))

def guard():
    if platform.machine() != "aarch64":
        raise RuntimeError("Not native aarch64")
    model = read("/proc/device-tree/model").lower()
    if not ("beyond2lte" in model and "exynos9820" in model):
        raise RuntimeError("Device tree does not identify target S10+: " + model)
    if not Path("/dev/mali0").exists():
        raise RuntimeError("Real Mali device missing")
    if build_busy():
        raise RuntimeError("Concurrent compilation detected; no timed run")

def check_descriptor(path):
    if json.loads(Path(path).read_text()) != json.loads(DESCRIPTOR.read_text()):
        raise ValueError("Packaged descriptor differs from pinned upstream gl_trex_off")

def parse_result(path):
    obj = json.loads(Path(path).read_text())
    rows = [r for r in obj["results"] if r.get("test_id") == "gl_trex_off"]
    if len(rows) != 1 or rows[0].get("status") != "OK":
        raise ValueError("Expected exactly one successful gl_trex_off result")
    row = rows[0]
    gfx = row["gfx_result"]
    fps, frames = gfx["fps"], gfx["frame_count"]
    if type(fps) not in (int, float) or not math.isfinite(fps) or fps <= 0:
        raise ValueError("Invalid official FPS")
    if type(frames) is not int or frames <= 0:
        raise ValueError("Invalid frame count")
    # FPS and count must describe a roughly 56 s workload; this is a sanity
    # check, not a replacement for reviewing the official result/config.
    if not 50 <= frames / fps <= 65:
        raise ValueError("Unexpected frame count / FPS duration")
    return {"fps": fps, "frames": frames}

def telemetry():
    data = {"epoch": time.time(), "build_busy": build_busy()}
    for p in sorted(Path("/sys/class/thermal").glob("thermal_zone*")):
        data[p.name + ":" + read(p / "type")] = read(p / "temp")
    for p in sorted(Path("/sys/devices/system/cpu").glob("cpu[0-9]*/cpufreq/scaling_cur_freq")):
        data[str(p)] = read(p)
    for name in ("clock", "utilization", "power_state", "power/runtime_status"):
        data["mali_" + name] = read("/sys/class/misc/mali0/device/" + name)
    for name in ("capacity", "status", "temp", "current_now", "voltage_now"):
        data["battery_" + name] = read("/sys/class/power_supply/battery/" + name)
    return data

def run(args):
    guard()
    pkg = args.package.resolve()
    exe = pkg / "bin/testfw_app"
    check_descriptor(pkg / "config/gl_trex_off.json")
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    env = os.environ.copy()
    # Do not silently inherit benchmark-distorting debug/software overrides.
    for key in ("LIBGL_ALWAYS_SOFTWARE", "MESA_LOADER_DRIVER_OVERRIDE",
                "GALLIUM_DRIVER", "MESA_GL_VERSION_OVERRIDE",
                "MESA_GLES_VERSION_OVERRIDE", "WAYLAND_DEBUG", "LD_PRELOAD"):
        if env.get(key):
            raise RuntimeError("Review/unset inherited override: " + key)
    env.update(EGL_PLATFORM="surfaceless", MESA_KBASE_NODE="/dev/mali0", NUXEL_KBASE_WSI="1")
    cmd = [str(exe), "-b", str(pkg), "--gfx", "eglpb", "--gl_api", "gles",
           "-w", "1920", "-h", "1080", "-t", "gl_trex_off",
           "--resultdir", str(out / "official")]
    info = {"command": cmd, "phase": args.phase, "upstream_expected": PIN,
            "model": read("/proc/device-tree/model").replace("\x00", ""),
            "kernel": platform.release(), "boot_id": read("/proc/sys/kernel/random/boot_id"),
            "nuxel_version": read("/usr/share/nuxel/VERSION"),
            "binary_sha256": digest(exe), "descriptor_sha256": digest(pkg / "config/gl_trex_off.json"),
            "egl_env": {k: env[k] for k in ("EGL_PLATFORM", "MESA_KBASE_NODE", "NUXEL_KBASE_WSI")},
            "started_epoch": time.time()}
    dump(out / "run.json", info)
    with (out / "stdout.log").open("w") as log, (out / "telemetry.jsonl").open("w") as samples:
        proc = subprocess.Popen(cmd, cwd=pkg, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            while proc.poll() is None:
                s = telemetry()
                # Only record hardware evidence for this benchmark's PID.
                s["mali_fd"] = any(os.path.realpath(p) == "/dev/mali0" for p in Path(f"/proc/{proc.pid}/fd").glob("*"))
                samples.write(json.dumps(s) + "\n")
                samples.flush()
                if s["build_busy"]:
                    raise RuntimeError("Build started during timed run")
                if time.time() - info["started_epoch"] > 300:
                    raise RuntimeError("Benchmark timed out")
                time.sleep(2)
        finally:
            # Only terminate this benchmark child, never a build or compositor.
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            info["exit_code"] = proc.returncode
            info["ended_epoch"] = time.time()
            dump(out / "run.json", info)
    if proc.returncode:
        raise RuntimeError("Upstream exited nonzero; see raw log")
    score = parse_result(out / "official/gl_trex_off.json")
    dump(out / "parsed.json", score)
    print("Candidate only (needs live renderer/correctness review):", score)

def report(args):
    # Explicit human/agent review is required; the parser cannot prove rendering
    # correctness or equivalence merely from an OK status and a numerical score.
    manifest = json.loads(args.review.read_text())
    if manifest.get("upstream_commit") != PIN:
        raise ValueError("Unexpected upstream revision")
    if manifest.get("workload_equivalent") is not True:
        raise ValueError("Workload equivalence not qualified")
    for key in ("renderer", "api", "correctness_evidence", "build_receipt", "thermal_review"):
        if not isinstance(manifest.get(key), str) or not manifest[key].strip():
            raise ValueError("Missing review evidence: " + key)
    if "mali-g76" not in manifest["renderer"].lower() or "panfrost" not in manifest["renderer"].lower():
        raise ValueError("Unexpected GPU renderer")
    if not manifest["api"].lower().startswith("opengl es"):
        raise ValueError("Expected GLES")
    entries = manifest["runs"]
    rows = []
    seen = set()
    fingerprints = set()
    for entry in entries:
        if entry.get("valid") is not True:
            continue
        path = (args.review.parent / entry["directory"]).resolve()
        if path in seen:
            raise ValueError("Duplicate run")
        seen.add(path)
        meta = json.loads((path / "run.json").read_text())
        if meta["exit_code"] != 0 or meta["upstream_expected"] != PIN:
            raise ValueError("Invalid run metadata")
        samples = [json.loads(l) for l in (path / "telemetry.jsonl").read_text().splitlines()]
        if not samples or any(s["build_busy"] for s in samples) or not any(s["mali_fd"] for s in samples):
            raise ValueError("Missing Mali FD evidence or concurrent build")
        if not entry.get("evidence"):
            raise ValueError("Missing individual run review")
        phase = meta["phase"]
        if phase not in ("validation", "warmup", "measured", "sustained"):
            raise ValueError("Invalid phase")
        score = parse_result(path / "official/gl_trex_off.json")
        fingerprints.add((meta["boot_id"], meta["nuxel_version"], meta["kernel"], meta["binary_sha256"], meta["descriptor_sha256"]))
        rows.append((entry["directory"], phase, score["fps"], score["frames"], meta["started_epoch"], meta["ended_epoch"]))
    if len(fingerprints) != 1:
        raise ValueError("Mixed device/software generation")
    measured = [r[2] for r in rows if r[1] == "measured"]
    if len(measured) != 10 or sum(r[1] == "warmup" for r in rows) < 2 or not any(r[1] == "validation" for r in rows):
        raise ValueError("Require validation, two warmups and exactly ten valid measurements")
    ordered = sorted(rows, key=lambda r: r[4])
    if any(a[5] > b[4] for a, b in zip(ordered, ordered[1:])):
        raise ValueError("Overlapping runs")
    sustained = sorted([r for r in rows if r[1] == "sustained"], key=lambda r: r[4])
    if not sustained or sustained[-1][5] - sustained[0][4] < 1800 or any(b[4] - a[5] > 30 for a,b in zip(sustained,sustained[1:])):
        raise ValueError("Need at least 30 minutes of repeated sustained runs, gaps <=30 s")
    med = statistics.median(measured)
    avg = statistics.mean(measured)
    sd = statistics.stdev(measured)
    lines = ["# Nuxel — GFXBench T-Rex 1080p Offscreen", "",
             "Status: device measurements supplied and reviewed; independent reproduction not implied.", "",
             f"- Median: **{med:.3f} FPS**", f"- Mean: {avg:.3f} FPS",
             f"- Minimum / maximum: {min(measured):.3f} / {max(measured):.3f} FPS",
             f"- Sample standard deviation: {sd:.3f} FPS; CV: {100*sd/avg:.2f}%",
             f"- Repeated 30-minute median: {statistics.median(r[2] for r in sustained):.3f} FPS",
             f"- Renderer: {manifest['renderer']}; API: {manifest['api']}",
             f"- Source: https://github.com/Kishonti-Opensource/gfxbench/tree/{PIN}",
             "", "## Reference comparison", "",
             "Historical GFXBench 5 dataset, 1080p T-Rex Offscreen, GL; not a controlled paired Android test.", "",
             "| Reference | Statistic | FPS | Difference | Ratio |", "|---|---|---:|---:|---:|"]
    for name, val, label in REFERENCES:
        lines.append(f"| {name} | {label} | {val:.3f} | {100*(med/val-1):+.2f}% | {med/val:.3f}x |")
    lines += ["", "## Selected historical GL medians (API/platform caveats apply)", "",
              "| Device | API/OS | FPS |", "|---|---|---:|"]
    for name,val,label in sorted(LEADERBOARD+[("Nuxel S10+",med,"Linux GLES, local median")], key=lambda x:-x[1]):
        lines.append(f"| {name} | {label} | {val:.3f} |")
    lines += ["", "Sources: [exact device](benchmarks/reference/kishonti/exynos9820_reference.txt) and [historical devices](benchmarks/reference/kishonti/historical_devices_reference.txt); [upstream dataset](https://github.com/Kishonti-Opensource/GFXBench_and_CompuBench_results).",
              "", "## Individual valid runs", "", "| Run directory | Phase | FPS | Frames |", "|---|---|---:|---:|"]
    for name,phase,fps,frames,_,_ in ordered:
        lines.append(f"| {name} | {phase} | {fps:.3f} | {frames} |")
    lines += ["", "## Qualification", "", *[f"- {k}: {manifest[k]}" for k in ("correctness_evidence","build_receipt","thermal_review")],
              "", "Excluded attempts and original raw results: see review manifest and evidence directories.",
              "", "Offscreen rendering does not measure display scanout, zero-copy presentation, or full system responsiveness.", ""]
    args.output.write_text("\n".join(lines))
    print(args.output)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    r = sub.add_parser("run")
    r.add_argument("--package", type=Path, required=True)
    r.add_argument("--output", type=Path, required=True)
    r.add_argument("--phase", choices=("validation","warmup","measured","sustained"), required=True)
    r = sub.add_parser("report")
    r.add_argument("--review", type=Path, required=True)
    r.add_argument("--output", type=Path, default=ROOT / "trex1080p-results.md")
    args = p.parse_args()
    (run if args.action == "run" else report)(args)

if __name__ == "__main__":
    main()
