#!/usr/bin/env python3
"""Nuxel benchmark system sampler (runs on the phone).

Samples thermal zones, CPU/GPU clocks, GPU utilisation, battery, memory, and
per-process PSS/USS/FDs at a fixed interval and writes CSV.  Read-only except
for writing the CSV; it never changes clocks, governors or thermal policy.
"""
import argparse
import glob
import os
import time


def read(path):
    try:
        with open(path, "r", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return ""


def cpu_ticks():
    line = read("/proc/stat").splitlines()[0].split()[1:]
    v = [int(x) for x in line[:8]]
    total = sum(v)
    idle = v[3] + v[4]
    return total, idle


def pss(pid):
    pss_kb = uss_kb = 0
    try:
        with open(f"/proc/{pid}/smaps_rollup") as f:
            for line in f:
                if line.startswith("Pss:"):
                    pss_kb = int(line.split()[1])
                elif line.startswith("Private_Clean:") or line.startswith("Private_Dirty:"):
                    uss_kb += int(line.split()[1])
    except OSError:
        pass
    return pss_kb, uss_kb


def fds(pid):
    try:
        return len(os.listdir(f"/proc/{pid}/fd"))
    except OSError:
        return -1


def pids_of(names):
    out = []
    for d in glob.glob("/proc/[0-9]*"):
        pid = int(d.rsplit("/", 1)[1])
        comm = read(f"{d}/comm")
        if comm in names:
            out.append(pid)
    return sorted(out)


def thermal():
    t = {}
    for z in sorted(glob.glob("/sys/class/thermal/thermal_zone*")):
        t[read(f"{z}/type") or z.rsplit("/", 1)[1]] = read(f"{z}/temp")
    return t


def clocks():
    # /sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq (kHz)
    cpu = []
    for c in sorted(glob.glob("/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq"),
                    key=lambda p: int(p.split("cpu")[-1].split("/")[0])):
        cpu.append(read(c))
    dev = "/sys/class/misc/mali0/device"
    gpu = {
        "clock": read(f"{dev}/clock"),
        "util": read(f"{dev}/utilization"),
        "power_state": read(f"{dev}/power_state"),
        "runtime_status": read(f"{dev}/power/runtime_status"),
    }
    return cpu, gpu


def battery():
    return {
        "capacity": read("/sys/class/power_supply/battery/capacity"),
        "status": read("/sys/class/power_supply/battery/status"),
        "temp": read("/sys/class/power_supply/battery/temp"),
        "current": read("/sys/class/power_supply/battery/current_now"),
        "voltage": read("/sys/class/power_supply/battery/voltage_now"),
    }


def meminfo():
    keys = ("MemTotal", "MemAvailable", "MemFree", "Cached", "SwapTotal", "SwapFree")
    out = {}
    for line in read("/proc/meminfo").splitlines():
        k = line.split(":", 1)[0]
        if k in keys:
            out[k] = line.split()[1]
    return out


def pressure():
    out = {}
    for kind in ("cpu", "io", "memory"):
        out[kind] = read(f"/proc/pressure/{kind}").replace("\n", ";")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=60)
    ap.add_argument("--interval", type=float, default=1.0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pids", default="phoc,nuxel-pwa-host,WebKitWebProcess,nuxel-dmabuf-re,nuxel-dmabuf-im")
    ap.add_argument("--watch", action="append", default=[],
                    help="extra comm name to track PSS/USS/FD for")
    args = ap.parse_args()
    names = set(args.pids.split(",")) | set(args.watch)

    cols = ["t_epoch", "elapsed", "cpu_busy_pct"]
    zones = thermal()
    cols += [f"tz_{k}" for k in zones]
    n_cpu = len(glob.glob("/sys/devices/system/cpu/cpu[0-9]"))
    cols += [f"cpu{i}_khz" for i in range(n_cpu)]
    cols += ["gpu_clock", "gpu_util", "gpu_power", "gpu_runtime"]
    cols += ["bat_cap", "bat_status", "bat_temp", "bat_current", "bat_voltage",
             "mem_available_kb", "cached_kb", "psi_cpu", "psi_io", "psi_mem"]
    for n in sorted(names):
        cols += [f"{n}_pids", f"{n}_pss_kb", f"{n}_uss_kb", f"{n}_fds", f"{n}_cpu_pct"]

    start = time.time()
    prev = {}
    with open(args.out, "w") as f:
        f.write(",".join(cols) + "\n")
        end = start + args.seconds
        while time.time() < end:
            t0 = time.time()
            tot0, idle0 = cpu_ticks()
            row = {"t_epoch": f"{t0:.3f}", "elapsed": f"{t0 - start:.3f}"}
            th = thermal()
            for k in zones:
                row[f"tz_{k}"] = th.get(k, "")
            cpuclk, gpu = clocks()
            for i, v in enumerate(cpuclk):
                row[f"cpu{i}_khz"] = v
            row["gpu_clock"] = gpu["clock"]
            row["gpu_util"] = gpu["util"]
            row["gpu_power"] = gpu["power_state"]
            row["gpu_runtime"] = gpu["runtime_status"]
            b = battery()
            row["bat_cap"] = b["capacity"]; row["bat_status"] = b["status"]
            row["bat_temp"] = b["temp"]; row["bat_current"] = b["current"]
            row["bat_voltage"] = b["voltage"]
            m = meminfo()
            row["mem_available_kb"] = m.get("MemAvailable", "")
            row["cached_kb"] = m.get("Cached", "")
            p = pressure()
            row["psi_cpu"] = p["cpu"]; row["psi_io"] = p["io"]; row["psi_mem"] = p["memory"]
            for n in sorted(names):
                ps = pids_of({n})
                pss_kb = uss_kb = fd_total = 0
                cpu_ticks_sum = 0
                for pid in ps:
                    a, c = pss(pid)
                    pss_kb += a; uss_kb += c
                    fd_total += max(0, fds(pid))
                    st = read(f"/proc/{pid}/stat")
                    try:
                        fields = st[st.rfind(")") + 2:].split()
                        cpu_ticks_sum += int(fields[11]) + int(fields[12])
                    except (ValueError, IndexError):
                        pass
                row[f"{n}_pids"] = len(ps)
                row[f"{n}_pss_kb"] = pss_kb
                row[f"{n}_uss_kb"] = uss_kb
                row[f"{n}_fds"] = fd_total
                row[f"{n}_cpu_pct"] = ""
                prev[n] = cpu_ticks_sum
            time.sleep(max(0.05, args.interval - (time.time() - t0)))
            tot1, idle1 = cpu_ticks()
            busy = 0.0 if tot1 == tot0 else 100.0 * (1 - (idle1 - idle0) / (tot1 - tot0))
            row["cpu_busy_pct"] = f"{busy:.2f}"
            f.write(",".join(str(row.get(c, "")) for c in cols) + "\n")
            f.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
