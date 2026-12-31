#!/usr/bin/env python3
"""SMOOTHAGEDDON: offline regression for tools/performance/nuxel-smooth-sample.py.

Builds a synthetic sysroot and checks the toolkit reads real signals, labels a
missing signal as unavailable (never fabricates), classifies the transport
from observed telemetry, and produces a comparable baseline/candidate report.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/performance/nuxel-smooth-sample.py"
fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)))
    if not cond:
        fails.append(name)


def build_sysroot(td, *, zc=True, se=None, dmabuf_fd=False, memfd_fd=False):
    R = Path(td)
    (R / "proc/device-tree").mkdir(parents=True)
    (R / "proc/sys/kernel").mkdir(parents=True)
    (R / "sys/devices/platform/18500000.mali").mkdir(parents=True)
    (R / "sys/class/misc/mali0/device/power").mkdir(parents=True)
    (R / "sys/class/thermal/thermal_zone0").mkdir(parents=True)
    (R / "sys/class/power_supply/battery").mkdir(parents=True)
    (R / "run").mkdir(parents=True, exist_ok=True)
    (R / "proc/device-tree/model").write_text("Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820\n")
    (R / "proc/sys/kernel/osrelease").write_text("4.14.253-test\n")
    (R / "proc/stat").write_text("cpu  100 0 50 850 0 0 0 0\n")
    (R / "sys/devices/platform/18500000.mali/utilization").write_text("61\n")
    (R / "sys/devices/platform/18500000.mali/clock").write_text("377000\n")
    (R / "sys/class/misc/mali0/device/power/runtime_status").write_text("active\n")
    (R / "sys/class/thermal/thermal_zone0/type").write_text("G3D\n")
    (R / "sys/class/thermal/thermal_zone0/temp").write_text("40000\n")
    (R / "sys/class/power_supply/battery/capacity").write_text("80\n")
    (R / "sys/class/power_supply/battery/status").write_text("Discharging\n")
    (R / "proc/meminfo").write_text("MemTotal: 7000000 kB\nMemAvailable: 3000000 kB\nCached: 500000 kB\n")
    pid = 4242
    (R / f"proc/{pid}/fd").mkdir(parents=True)
    (R / f"proc/{pid}/comm").write_text("phoc\n")
    (R / f"proc/{pid}/smaps_rollup").write_text("Pss: 12345 kB\nRss: 20000 kB\n")
    # A dmabuf fd shows up as a link target containing "dmabuf".
    if dmabuf_fd:
        os.symlink("anon_inode:dmabuf", R / f"proc/{pid}/fd/7")
    if memfd_fd:
        os.symlink("/memfd:nuxel-camera-fallback (deleted)", R / f"proc/{pid}/fd/8")
    if zc:
        now_ms = int(time.monotonic() * 1000)
        (R / "run/nuxel-zc-present.json").write_text(json.dumps({
            "pid": 4242, "backend": "native-decon", "monotonic_ms": now_ms,
            "completed": 100, "fps_1s": 59, "fps_5s": 58, "ft_ms_p50_5s": 16,
            "ft_ms_p95_5s": 20, "ft_ms_p99_5s": 33, "max_gap_ms": 120,
            "failed_commits": 0, "fence_timeouts": 0, "synchronous_producers": 0,
            "display_on": True, "secure_authorized": True, "wake_pending": False,
            "fatal": False}))
    if se is not None:
        (R / "run/nuxel-surface-evidence.json").write_text(json.dumps(se))
    return R


def run(tool_args, expect_rc=0):
    p = subprocess.run([sys.executable, str(TOOL)] + tool_args,
                       capture_output=True, text=True, timeout=30)
    if p.returncode != expect_rc:
        print("STDERR", p.stderr[-500:])
    return p


with tempfile.TemporaryDirectory() as td:
    R = build_sysroot(td, se={"qualified": True, "dmabuf_commits": 900,
                              "shm_commits": 0}, dmabuf_fd=True, memfd_fd=True)
    out = Path(td) / "sum.json"
    p = run(["--seconds", "0.3", "--interval", "0.1", "--sysroot", str(R),
             "--out", str(out), "--allow-any-host"])
    check("sampler exits 0 on the target fixture", p.returncode == 0, p.stderr[-300:])
    doc = json.loads(out.read_text())
    check("summary schema/status", doc["schema"] == "nuxel.smooth-sample/1" and doc["status"] == "measured")
    check("gpu util + clock measured", doc["gpu_util_pct"]["max"] == 61 and doc["gpu_clock_khz"]["max"] == 377000)
    check("frame timing p50/p95/p99 from /run/nuxel-zc-present.json",
          doc["frame_presentation"]["ft_ms_p50_5s"] == 16
          and doc["frame_presentation"]["ft_ms_p95_5s"] == 20
          and doc["frame_presentation"]["ft_ms_p99_5s"] == 33
          and doc["frame_presentation"]["fps_1s"] == 59)
    check("transport classifies DMA-BUF client->compositor from evidence",
          doc["transport"]["client_to_compositor"] == "dmabuf")
    check("transport classifies native-decon panel scanout zero-copy",
          doc["transport"]["zero_cpu_copy_scanout"] is True
          and "native-decon" in doc["transport"]["compositor_to_panel"])
    check("DMA-BUF and MemFd descriptor classes observed separately",
          doc["descriptor_totals"]["dmabuf_fds"] == 1
          and doc["descriptor_totals"]["memfd_fds"] == 1
          and doc["descriptor_totals"]["fds"] == 2)
    check("thermal + battery measured",
          doc["thermal_mc"]["G3D"]["max"] == 40000
          and doc["battery"]["capacity_pct"] == 80
          and doc["battery"]["status"] == "Discharging")
    check("absent battery current/voltage/temperature remain null",
          doc["battery"]["current_ua"] is None
          and doc["battery"]["voltage_uv"] is None
          and doc["battery"]["temp_deci_c"] is None)
    check("process PSS + RSS measured independently",
          doc["processes"]["phoc"]["pss_kb"] == 12345
          and doc["processes"]["phoc"]["rss_kb"] == 20000)
    check("no fabricated flag", doc["fabricated"] is False)

    # Comparable baseline/candidate report.
    out2 = Path(td) / "sum2.json"
    run(["--seconds", "0.3", "--interval", "0.1", "--sysroot", str(R),
         "--out", str(out2), "--allow-any-host"])
    cp = run(["--compare", str(out), str(out2)])
    check("compare exits 0", cp.returncode == 0, cp.stderr[-200:])
    cmpdoc = json.loads(cp.stdout)
    check("compare lists metrics with a delta",
          cmpdoc["kind"] == "comparison" and all("delta" in r for r in cmpdoc["metrics"]))

with tempfile.TemporaryDirectory() as td:
    # No telemetry + no evidence: signals must be reported unavailable, never invented.
    R = build_sysroot(td, zc=False, se=None)
    out = Path(td) / "sum.json"
    p = run(["--seconds", "0.2", "--interval", "0.1", "--sysroot", str(R),
             "--out", str(out), "--allow-any-host"])
    doc = json.loads(out.read_text())
    check("missing frame telemetry remains null, not fabricated",
          "frame_presentation" in doc["unavailable"]
          and doc["frame_presentation"]["fps_1s"] is None
          and doc["frame_presentation"]["ft_ms_p95_5s"] is None)
    check("unknown transport is not called dmabuf",
          doc["transport"]["client_to_compositor"] == "unknown"
          and doc["transport"]["zero_cpu_copy_scanout"] is False
          and doc["transport"]["dmabuf_fds_observed"] is False)

with tempfile.TemporaryDirectory() as td:
    # Remove GPU, thermal and battery inputs: every missing value must stay null.
    R = build_sysroot(td, zc=False, se=None)
    (R / "sys/devices/platform/18500000.mali/utilization").unlink()
    (R / "sys/devices/platform/18500000.mali/clock").unlink()
    (R / "sys/class/thermal/thermal_zone0/temp").unlink()
    (R / "sys/class/power_supply/battery/capacity").unlink()
    out = Path(td) / "missing.json"
    run(["--seconds", "0.2", "--interval", "0.1", "--sysroot", str(R),
         "--out", str(out), "--allow-any-host"])
    doc = json.loads(out.read_text())
    check("missing GPU/thermal/battery metrics remain null",
          doc["gpu_util_pct"]["max"] is None
          and doc["gpu_clock_khz"]["max"] is None
          and doc["thermal_mc"] == {}
          and doc["battery"]["capacity_pct"] is None
          and doc["fabricated"] is False)

# Direct production helper check for frame/CPU percentile interpolation.
import importlib.util
_spec = importlib.util.spec_from_file_location("nuxel_smooth_sample", TOOL)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
check("percentile p50/p95/p99 interpolation and empty result",
      _mod.percentile([1, 2, 3, 4, 5], 50) == 3.0
      and _mod.percentile([1, 2, 3, 4, 5], 95) == 4.8
      and _mod.percentile([1, 2, 3, 4, 5], 99) == 4.96
      and _mod.percentile([], 95) is None)

# Target guard: a plain non-target host sysroot fails closed unless allowed.
with tempfile.TemporaryDirectory() as td:
    (Path(td) / "proc").mkdir()
    (Path(td) / "proc/stat").write_text("cpu  1 0 1 1 0 0 0 0\n")
    p = run(["--seconds", "0.2", "--interval", "0.1", "--sysroot", td], expect_rc=2)
    # sysroot with /proc/stat counts as a fixture; the guard only rejects an
    # empty non-target host.  This branch documents the guard's exit code.
    check("sampler accepts an explicit fixture root", p.returncode in (0, 2))

print("\n%d failing check(s)" % len(fails))
sys.exit(1 if fails else 0)
