#!/usr/bin/env python3
"""PenguBench device driver (runs as root ON the S10+, execs workload as nuxel).

Wraps a single GFXBench / glmark2 / native executable invocation with:
  * pre/post machine snapshots (thermal zones, GPU DVFS, CPU clocks, battery,
    memory, loadavg, Mali G3D thermal state, kbase fault counters);
  * a background telemetry sampler (thermal + CPU clocks + mem + pressure);
  * Mali GPU-memory residency deltas (debugfs gpu_memory) and job-fault
    counters, proving the workload touched the hardware Mali path;
  * per-process renderer/provenance capture.

It NEVER changes clocks, governors, thermal policy, EGL selection or the
compositor. It only reads sysfs/debugfs and runs the given command in the
live production Wayland session as user nuxel.

Usage (as root):
  pengubench-device-driver.py --out DIR --label L [--sample-hz 2] -- CMD...
"""
import argparse, json, os, pathlib, subprocess, sys, time

MALI = "/sys/devices/platform/18500000.mali"
G3D_ZONE = "/sys/class/thermal/thermal_zone3"
SESSION_ENV = "/work/bench20261208/run/session-env.sh"
BENCH_USER = "nuxel"

def read(p):
    try:
        return pathlib.Path(p).read_text(errors="replace").strip()
    except OSError:
        return None

def thermal():
    out = {}
    for z in sorted(pathlib.Path("/sys/class/thermal").glob("thermal_zone*")):
        t = read(str(z / "type"))
        v = read(str(z / "temp"))
        if t and v:
            try: out[t] = int(v)
            except ValueError: pass
    return out

def cpu_khz():
    out = {}
    for c in sorted(pathlib.Path("/sys/devices/system/cpu").glob("cpu[0-9]*")):
        v = read(str(c / "cpufreq/scaling_cur_freq"))
        if v:
            try: out[c.name] = int(v)
            except ValueError: pass
    return out

def mem_available_kb():
    for line in (read("/proc/meminfo") or "").splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1])
    return None

def mali_gpu_memory():
    # debugfs gpu_memory lists per-context resident pages; sum them.
    txt = read("/sys/kernel/debug/mali/gpu_memory") or ""
    total = 0
    lines = 0
    for line in txt.splitlines():
        parts = line.split()
        for tok in parts:
            if tok.isdigit():
                total += int(tok); lines += 1
                break
    return {"text_len": len(txt), "sum_numeric_first": total, "lines": lines}

def mali_faults():
    g = read(f"{MALI}/gpu_status") or ""
    out = {}
    for line in g.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            v = v.strip()
            if v.isdigit():
                out[k.strip()] = int(v)
    out["job_fault_dmesg_size"] = len(read("/sys/kernel/debug/mali/job_fault") or "")
    return out

def snapshot(label):
    return {
        "label": label,
        "t": int(time.time()),
        "thermal_c": thermal(),
        "g3d_cur_state": read(f"{G3D_ZONE}/cooling_device0/cur_state"),
        "g3d_max_state": read(f"{G3D_ZONE}/cooling_device0/max_state"),
        "gpu_governor": read(f"{MALI}/dvfs_governor"),
        "gpu_min_lock": read(f"{MALI}/dvfs_min_lock"),
        "gpu_max_lock": read(f"{MALI}/dvfs_max_lock"),
        "gpu_dvfs_table": read(f"{MALI}/dvfs_table"),
        "gpuinfo": read(f"{MALI}/gpuinfo"),
        "mif_khz": read("/sys/class/devfreq/17000010.devfreq_mif/cur_freq"),
        "disp_khz": read("/sys/class/devfreq/17000040.devfreq_disp/cur_freq"),
        "cpu_cur_khz": cpu_khz(),
        "battery_pct": read("/sys/class/power_supply/battery/capacity"),
        "battery_status": read("/sys/class/power_supply/battery/status"),
        "battery_temp_c": read("/sys/class/power_supply/battery/temp"),
        "mem_available_kb": mem_available_kb(),
        "loadavg": read("/proc/loadavg"),
        "uptime_s": read("/proc/uptime"),
        "boot_id": read("/proc/sys/kernel/random/boot_id"),
        "gpu_memory": mali_gpu_memory(),
        "mali_faults": mali_faults(),
    }

def sampler(outdir, hz, stop_flag, pid_holder):
    cols = ["t", "G3D", "BIG", "MID", "LITTLE", "ISP", "battery", "cpu_c0", "cpu_c4", "cpu_c6",
            "mif_khz", "mem_available_kb", "psi_cpu", "gpu_mem_lines"]
    with open(outdir / "telemetry.csv", "w") as f:
        f.write(",".join(cols) + "\n")
        while not stop_flag.exists():
            th = thermal(); ck = cpu_khz()
            psi = read("/proc/pressure/cpu") or ""
            pcpu = ""
            for line in psi.splitlines():
                if line.startswith("some"):
                    pcpu = (line.split("avg10=")[1].split()[0] if "avg10=" in line else "")
            row = [str(int(time.time())), th.get("G3D",""), th.get("BIG",""), th.get("MID",""),
                   th.get("LITTLE",""), th.get("ISP",""), th.get("battery",""),
                   ck.get("cpu0",""), ck.get("cpu4",""), ck.get("cpu6",""),
                   read("/sys/class/devfreq/17000010.devfreq_mif/cur_freq") or "",
                   mem_available_kb() or "", pcpu, mali_gpu_memory()["lines"]]
            f.write(",".join(str(x) for x in row) + "\n"); f.flush()
            time.sleep(1.0 / hz)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--sample-hz", type=float, default=2.0)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        ap.error("no command")
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    # The benchmark runs as nuxel and must be able to write its --resultdir
    # under OUT; the driver (root) owns the dir before this point.
    subprocess.run(["chown", "-R", f"{BENCH_USER}:{BENCH_USER}", str(out)], check=False)
    before = snapshot("before")
    (out / "before.json").write_text(json.dumps(before, indent=1) + "\n")
    stop_flag = out / ".sampler.stop"
    if stop_flag.exists(): stop_flag.unlink()
    sp = subprocess.Popen([sys.executable, __file__, "--sampler-child", str(out), str(a.sample_hz), str(stop_flag)], start_new_session=True)
    # Onscreen Wayland surface presentation is paced by the compositor; the
    # benchmark build exposes NUXEL_BENCH_NO_VSYNC to request swap-interval 0
    # so the render loop can run at GPU speed instead of blocking on the
    # 60 Hz panel. Offscreen (eglpb) is unaffected. This changes frame pacing
    # only, never the rendered workload.
    envprefix = f"source {SESSION_ENV} && export NUXEL_BENCH_NO_VSYNC=1 && exec "
    # exec the given command as the benchmark user inside the live session
    inner = " ".join(shquote(x) for x in cmd)
    runcmd = ["su", "-s", "/bin/bash", BENCH_USER, "-c", envprefix + inner]
    t0 = time.time()
    with open(out / "stdout.log", "w") as log:
        p = subprocess.Popen(runcmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        rc = p.wait()
    wall = time.time() - t0
    stop_flag.write_text("stop\n")
    try: sp.wait(timeout=10)
    except subprocess.TimeoutExpired: sp.kill()
    after = snapshot("after")
    (out / "after.json").write_text(json.dumps(after, indent=1) + "\n")
    deltas = {
        "gpu_memory_lines_before": before["gpu_memory"]["lines"],
        "gpu_memory_lines_after": after["gpu_memory"]["lines"],
        "gpu_memory_sum_before": before["gpu_memory"]["sum_numeric_first"],
        "gpu_memory_sum_after": after["gpu_memory"]["sum_numeric_first"],
        "mali_faults_before": before["mali_faults"],
        "mali_faults_after": after["mali_faults"],
        "g3d_before": before["thermal_c"].get("G3D"),
        "g3d_after": after["thermal_c"].get("G3D"),
    }
    (out / "gpu_deltas.json").write_text(json.dumps(deltas, indent=1) + "\n")
    meta = {"label": a.label, "cmd": cmd, "exit": rc, "wall_s": round(wall, 2), "t0": t0}
    (out / "driver.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(json.dumps(meta))
    sys.exit(rc)

def shquote(s):
    return "'" + s.replace("'", "'\"'\"'") + "'"

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--sampler-child":
        # child sampler mode: argv = --sampler-child OUTDIR HZ STOPFLAG
        out = pathlib.Path(sys.argv[2]); hz = float(sys.argv[3]); stop = pathlib.Path(sys.argv[4])
        sampler(out, hz, stop, None)
    else:
        main()
