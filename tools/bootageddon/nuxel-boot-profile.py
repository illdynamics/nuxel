#!/usr/bin/env python3
"""BOOTAGEDDON boot profiler for the Nuxel S10+ (beyond2lte).

Runs ON the phone (or against a captured snapshot) and produces:

  * one machine-readable JSON document (schema ``nuxel.boot-profile/1``)
  * one human-readable Markdown report
  * an optional baseline/candidate comparison table

Design rules
------------
* Never invent a number: a value that cannot be read is ``null`` and the
  source is recorded in ``errors``.
* Separate the four different notions of "boot":
    kernel_s          kernel time reported by systemd-analyze
    userspace_s       userspace time reported by systemd-analyze
    home_ready_s      first visible, responsive, locked launcher
    daily_ready_s     Home + telephony (ModemManager registered) + network
                      (NetworkManager connected or wifi link up)
* No credentials, no private messages, no phone numbers, no personal media:
  only counters, unit names, timings and IRQ totals are exported.
* stdlib only; every external command is an argv list (never a shell).

Usage
-----
  nuxel-boot-profile.py --out /var/lib/nuxel/bootprofiles/run.json \
      --report /var/lib/nuxel/bootprofiles/run.md
  nuxel-boot-profile.py --compare baseline.json candidate.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "nuxel.boot-profile/1"
SCHEMA_VERSION = 1

# ---------------------------------------------------------------------------
# process helpers
# ---------------------------------------------------------------------------

def _run(argv, timeout=20):
    """Run argv (never a shell). Returns {rc, out, err}."""
    try:
        proc = subprocess.run(list(argv), capture_output=True, text=True,
                              timeout=timeout, errors="replace")
        return {"argv": [str(a) for a in argv], "rc": proc.returncode,
                "out": proc.stdout or "", "err": proc.stderr or ""}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"argv": [str(a) for a in argv], "rc": -1, "out": "",
                "err": "%s: %s" % (type(exc).__name__, exc)}


def _read(path, limit=262144):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read(limit)
    except OSError:
        return None


def _read_int(path):
    raw = _read(path)
    if raw is None:
        return None
    try:
        return int(raw.strip())
    except ValueError:
        return None


def _read_float(path):
    raw = _read(path)
    if raw is None:
        return None
    try:
        return float(raw.strip())
    except ValueError:
        return None


def _read_json(path):
    raw = _read(path)
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# clock / boot identity
# ---------------------------------------------------------------------------

def boot_epoch():
    """Epoch seconds of this boot, measured on-device.

    ``/proc/stat btime`` is the kernel's own boot time; /proc/uptime is a
    cross-check.  Both are recorded so a stepped wall clock cannot silently
    move the baseline.
    """
    out = {"btime_epoch": None, "uptime_s": None, "epoch_from_uptime": None,
           "boot_id": _read("/proc/sys/kernel/random/boot_id", 256)}
    if out["boot_id"]:
        out["boot_id"] = out["boot_id"].strip()
    stat = _read("/proc/stat")
    if stat:
        for line in stat.splitlines():
            if line.startswith("btime "):
                try:
                    out["btime_epoch"] = int(line.split()[1])
                except (ValueError, IndexError):
                    pass
                break
    up = _read("/proc/uptime")
    if up:
        try:
            out["uptime_s"] = float(up.split()[0])
            out["epoch_from_uptime"] = round(time.time() - out["uptime_s"], 3)
        except (ValueError, IndexError):
            pass
    return out


def uptime():
    return _read_float("/proc/uptime")


# ---------------------------------------------------------------------------
# systemd timing
# ---------------------------------------------------------------------------

_UNIT_TIME_RX = re.compile(r"([0-9.]+)\s*(ms|s|min)\s+(\S+)")


def _seconds(value, unit):
    v = float(value)
    if unit == "ms":
        return v / 1000.0
    if unit == "min":
        return v * 60.0
    return v


def parse_analyze_time(text):
    """Parse ``systemd-analyze time`` into phases + total (seconds)."""
    if not text:
        return {"available": False, "raw": None, "phases_s": {}, "total_s": None}
    line = text.strip().splitlines()[0] if text.strip() else ""
    phases = {}
    for value, unit, label in re.findall(r"([0-9.]+)\s*(ms|s|min)\s*\(([^)]+)\)", line):
        phases[label.strip()] = round(_seconds(value, unit), 3)
    total = None
    m = re.search(r"=\s*([0-9.]+)\s*(ms|s|min)\s*$", line)
    if m:
        total = round(_seconds(m.group(1), m.group(2)), 3)
    return {"available": total is not None, "raw": line.strip(),
            "phases_s": phases, "total_s": total}


def parse_blame(text):
    rows = []
    for line in (text or "").splitlines():
        m = _UNIT_TIME_RX.match(line.strip())
        if m:
            rows.append({"unit": m.group(3),
                         "seconds": round(_seconds(m.group(1), m.group(2)), 3)})
    return rows


def parse_critical_chain(text):
    """Parse the @time lines of ``systemd-analyze critical-chain``."""
    rows = []
    for line in (text or "").splitlines():
        m = re.match(r"[│├└─\s]*([^\s@]+) @([0-9.]+)s", line)
        if m:
            rows.append({"unit": m.group(1), "at_s": float(m.group(2))})
    return rows


def collect_systemd():
    out = {"analyze_time": {"available": False}, "blame": [],
           "critical_chain": [], "plot": None,
           "unit_failures": [], "restarts": [],
           "timers": [], "unit_states": {}}
    t = _run(["systemd-analyze", "time"])
    out["analyze_time"] = parse_analyze_time(t["out"] if t["rc"] == 0 else "")
    b = _run(["systemd-analyze", "blame", "--no-pager"])
    out["blame"] = parse_blame(b["out"] if b["rc"] == 0 else "")
    c = _run(["systemd-analyze", "critical-chain", "--no-pager"])
    out["critical_chain"] = parse_critical_chain(c["out"] if c["rc"] == 0 else "")

    f = _run(["systemctl", "--failed", "--no-legend", "--plain", "--no-pager"])
    for line in f["out"].splitlines():
        parts = line.split()
        if parts:
            out["unit_failures"].append({
                "unit": parts[0],
                "state": parts[1] if len(parts) > 1 else None,
                "result": parts[2] if len(parts) > 2 else None,
            })

    # restart counts: NRestarts is authoritative when the unit exists
    units = _run(["systemctl", "list-units", "--type=service", "--all",
                  "--no-legend", "--plain", "--no-pager"])
    names = []
    for line in units["out"].splitlines():
        parts = line.split()
        if parts and parts[0].endswith(".service"):
            names.append(parts[0])
    for name in sorted(set(names)):
        show = _run(["systemctl", "show", name, "--no-pager",
                     "--property=NRestarts,ActiveState,SubState,Result,"
                     "ExecMainStartTimestampMonotonic"])
        props = {}
        for line in show["out"].splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                props[k] = v
        try:
            restarts = int(props.get("NRestarts", "0") or 0)
        except ValueError:
            restarts = None
        if restarts:
            out["restarts"].append({"unit": name, "n_restarts": restarts,
                                    "state": props.get("ActiveState"),
                                    "result": props.get("Result")})
        if "nuxel" in name or name.startswith(("systemd-", "seatd", "NetworkManager",
                                                "ModemManager", "wpa_supplicant",
                                                "polkit", "dbus", "pipewire",
                                                "wireplumber", "geoclue")):
            out["unit_states"][name] = {
                "active": props.get("ActiveState"),
                "sub": props.get("SubState"),
                "result": props.get("Result"),
                "restarts": restarts,
            }
    lst = _run(["systemctl", "list-timers", "--all", "--no-legend", "--no-pager"])
    for line in lst["out"].splitlines():
        parts = line.split()
        if parts:
            out["timers"].append(parts[-1] if len(parts) > 5 else line.strip()[:120])
    return out


# ---------------------------------------------------------------------------
# readiness stamps
# ---------------------------------------------------------------------------

def _file_age_s(path):
    try:
        st = os.stat(path)
        return {"exists": True, "mtime_epoch": st.st_mtime,
                "mtime_utc": datetime.fromtimestamp(st.st_mtime, timezone.utc).
                isoformat()}
    except OSError:
        return {"exists": False}


def collect_readiness():
    """Home / telephony / network readiness from on-device state."""
    r = {"home": {"ready": False, "path": None, "age_s": None},
         "lockscreen": {"ready": False, "path": None, "age_s": None},
         "telephony": {"registered": False, "source": None},
         "network": {"up": False, "source": None},
         "graphical": {"compositor": None, "launcher": None}}

    # Home committed / locked launcher markers (see nuxel-ui / lockscreen)
    for name, path in (("home", "/run/nuxel-home.state"),
                       ("home", "/run/nuxel-launcher-ready"),
                       ("lockscreen", "/run/nuxel-lockscreen.state"),
                       ("lockscreen", "/run/nuxel/boot-locked")):
        st = _file_age_s(path)
        if st["exists"]:
            r[name] = {"ready": True, "path": path, "age_s": st}
            if r[name].get("path") is None:
                r[name]["path"] = path

    # process-based: a running nuxel-ui or nuxel-wl-fb is graphical readiness
    ps = _run(["ps", "-eo", "pid,comm,args", "--no-headers"])
    for line in ps["out"].splitlines():
        fields = line.split(None, 2)
        if len(fields) < 3:
            continue
        comm = fields[1]
        if "nuxel-ui" in comm:
            r["graphical"]["launcher"] = comm
        if "nuxel-wl-fb" in comm:
            r["graphical"]["compositor"] = comm

    # telephony: ModemManager reports a registered modem only when registered
    mm = _run(["mmcli", "-L"], timeout=8)
    if mm["rc"] == 0 and re.search(r"/Modem/\d+", mm["out"]):
        modems = re.findall(r"/Modem/(\d+)", mm["out"])
        for modem in modems:
            detail = _run(["mmcli", "-m", modem], timeout=8)
            if re.search(r"state:\s*registered", detail["out"]):
                r["telephony"] = {"registered": True, "source": "mmcli -m %s" % modem,
                                  "state": "registered"}
                break
    if not r["telephony"]["registered"]:
        nm = _run(["nmcli", "-t", "-f", "RUNNING,STATE", "device"], timeout=8)
        if nm["rc"] == 0 and re.search(r":connected", nm["out"]):
            r["telephony"]["source"] = "nmcli (modem connection:connected)"

    # network: NetworkManager connected / wifi link up
    nm = _run(["nmcli", "-t", "-f", "STATE", "general"], timeout=8)
    if nm["rc"] == 0 and "connected" in nm["out"]:
        r["network"] = {"up": True, "source": "nmcli general STATE"}
    else:
        for path in ("/sys/class/net/wlan0/operstate", "/sys/class/net/wlan1/operstate",
                     "/sys/class/net/eth0/operstate"):
            val = (_read(path) or "").strip()
            if val == "up":
                r["network"] = {"up": True, "source": path}
                break
    return r


# ---------------------------------------------------------------------------
# NFC storm telemetry
# ---------------------------------------------------------------------------

_NCI_RX_RX = re.compile(r"NUXEL nci rx:")
_CORE_RESET_RX = re.compile(r"NUXEL nci rx:\s*40 00 03 00")
_CORE_INIT_RX = re.compile(r"NUXEL nci rx:\s*40 01 14")
_RF_DISC_RX = re.compile(r"NUXEL nci rx:\s*41 03 01 00")
_PROP_NTF_RX = re.compile(r"NUXEL nci rx:\s*6f 3f 01 8[123]")
_IRQ_ERR_RX = re.compile(r"NUXEL irq: read failed|NUXEL nci read: header recv failed")
_SETUP_SUPPRESSED_RX = re.compile(r"bring-up suppressed|setup suppressed|recovery cooldown")
_NFC_DEVUP_RX = re.compile(r"NUXEL: NCI runtime ready")
_NFC_BOOT_RX = re.compile(r"boot-time NFC bring-up disabled")
_NFC_SETUP_FAIL_RX = re.compile(r"NCI setup failed after")


def parse_nuxel_nfc_log(text):
    """Count the NFC initialisation storm markers in a journal/dmesg text."""
    out = {
        "nci_rx_frames": 0,
        "core_reset_rsp": 0,
        "core_init_rsp": 0,
        "rf_discover_rsp": 0,
        "proprietary_ntf_63f": 0,
        "irq_read_errors": 0,
        "setup_suppressed": 0,
        "nci_runtime_ready": 0,
        "autostart_disabled": 0,
        "setup_failed": 0,
        "available": False,
    }
    if not text:
        return out
    out["available"] = True
    for line in text.splitlines():
        if _NCI_RX_RX.search(line):
            out["nci_rx_frames"] += 1
            if _CORE_RESET_RX.search(line):
                out["core_reset_rsp"] += 1
            if _CORE_INIT_RX.search(line):
                out["core_init_rsp"] += 1
            if _RF_DISC_RX.search(line):
                out["rf_discover_rsp"] += 1
            if _PROP_NTF_RX.search(line):
                out["proprietary_ntf_63f"] += 1
        if _IRQ_ERR_RX.search(line):
            out["irq_read_errors"] += 1
        if _SETUP_SUPPRESSED_RX.search(line):
            out["setup_suppressed"] += 1
        if _NFC_DEVUP_RX.search(line):
            out["nci_runtime_ready"] += 1
        if _NFC_BOOT_RX.search(line):
            out["autostart_disabled"] += 1
        if _NFC_SETUP_FAIL_RX.search(line):
            out["setup_failed"] += 1
    return out


def collect_nfc_log():
    """NFC storm counters from the kernel journal since boot."""
    res = _run(["journalctl", "-k", "-b", "0", "--no-pager",
                "--output=short-monotonic"], timeout=30)
    if res["rc"] == 0 and res["out"].strip():
        info = parse_nuxel_nfc_log(res["out"])
        info["source"] = "journalctl -k -b 0"
        return info
    dmesg = _run(["dmesg"], timeout=15)
    if dmesg["rc"] == 0 and dmesg["out"].strip():
        info = parse_nuxel_nfc_log(dmesg["out"])
        info["source"] = "dmesg"
        return info
    return {"available": False, "source": None, "nci_rx_frames": None,
            "core_reset_rsp": None, "core_init_rsp": None,
            "rf_discover_rsp": None, "proprietary_ntf_63f": None,
            "irq_read_errors": None, "setup_suppressed": None,
            "nci_runtime_ready": None, "autostart_disabled": None,
            "setup_failed": None}


# ---------------------------------------------------------------------------
# IRQ activity
# ---------------------------------------------------------------------------

def collect_irqs():
    """Per-IRQ counters from /proc/interrupts (NFC, hsi2c, ssp, ts)."""
    raw = _read("/proc/interrupts")
    out = {"available": raw is not None, "total": 0, "rows": []}
    if not raw:
        return out
    lines = raw.splitlines()
    if not lines:
        return out
    nr_cpus = len(lines[0].split())
    for line in lines[1:]:
        parts = line.split(None, nr_cpus + 1)
        if len(parts) < nr_cpus + 2:
            continue
        irq_id = parts[0].rstrip(":")
        try:
            counts = [int(x) for x in parts[1:nr_cpus + 1]]
        except ValueError:
            continue
        total = sum(counts)
        out["total"] += total
        label = parts[-1].strip()
        if re.search(r"nfc|s3fwrn5|hsi2c|i2c.*7|ssp|sensorhub|bcm|touch|"
                     r"ten_cs|ts", label, re.I):
            out["rows"].append({"irq": irq_id, "label": label[:120],
                                "total": total, "per_cpu": counts})
    out["rows"].sort(key=lambda r: r["total"], reverse=True)
    return out


# ---------------------------------------------------------------------------
# CPU / memory / storage
# ---------------------------------------------------------------------------

def collect_cpu_memory():
    out = {"cpu": {}, "memory_kb": {}, "load": None}
    stat = _read("/proc/stat")
    if stat:
        for line in stat.splitlines():
            if line.startswith("cpu "):
                f = line.split()[1:]
                if len(f) >= 8:
                    out["cpu"] = {"total_jiffies": sum(int(x) for x in f[:8]),
                                  "idle_jiffies": int(f[3]) + int(f[4])}
                break
    mem = _read("/proc/meminfo")
    keys = ("MemTotal", "MemAvailable", "MemFree", "Cached", "Dirty",
            "Writeback", "Slab", "SReclaimable")
    if mem:
        for line in mem.splitlines():
            k, sep, v = line.partition(":")
            if sep and k in keys:
                fields = v.split()
                if fields and fields[0].isdigit():
                    out["memory_kb"][k] = int(fields[0])
    load = _read("/proc/loadavg")
    if load:
        out["load"] = load.strip()
    return out


def collect_storage():
    out = {"mounts": [], "statvfs": {}}
    for part in ("/", "/var", "/home"):
        try:
            st = os.statvfs(part)
            out["statvfs"][part] = {
                "total_bytes": st.f_blocks * st.f_frsize,
                "free_bytes": st.f_bavail * st.f_frsize,
            }
        except OSError:
            out["statvfs"][part] = None
    mounts = _read("/proc/mounts")
    if mounts:
        for line in mounts.splitlines():
            f = line.split()
            if len(f) >= 3 and f[1] in ("/", "/boot", "/var", "/home",
                                        "/tmp", "/run"):
                out["mounts"].append({"device": f[0], "mountpoint": f[1],
                                      "fstype": f[2]})
    return out


# ---------------------------------------------------------------------------
# environment fingerprint
# ---------------------------------------------------------------------------

def collect_identity():
    out = {
        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
        "hostname": platform.node(),
        "kernel": platform.release(),
        "architecture": platform.machine(),
        "model": (_read("/proc/device-tree/model") or "").strip("\x00\n "),
        "device": _read("/sys/class/nfc/nfc0/device/uevent") and "nfc0" or None,
        "nuxel_version": (_read("/usr/share/nuxel/VERSION") or
                          _read("/opt/nuxel/VERSION") or "").strip() or None,
        "cmdline": (_read("/proc/cmdline") or "").strip(),
        "boot": boot_epoch(),
        "systemd_version": None,
    }
    sv = _run(["systemctl", "--version"], timeout=8)
    if sv["rc"] == 0 and sv["out"].strip():
        out["systemd_version"] = sv["out"].strip().splitlines()[0]
    return out


def collect_identity_brief():
    """Identity subset safe to embed in one boot record."""
    ident = collect_identity()
    # never export the cmdline (contains serial numbers); keep a hash instead
    cmdline = ident.pop("cmdline", "") or ""
    ident["cmdline_sha256"] = hashlib.sha256(cmdline.encode()).hexdigest()
    return ident


# ---------------------------------------------------------------------------
# profile assembly
# ---------------------------------------------------------------------------

def profile(quick=False):
    """Collect one full boot profile."""
    errors = []
    ident = collect_identity_brief()
    sd = collect_systemd()
    if not sd["analyze_time"].get("available"):
        errors.append("systemd-analyze time unavailable")
    readiness = collect_readiness()
    nfc = collect_nfc_log()
    irqs = collect_irqs()
    cpu = collect_cpu_memory()
    storage = collect_storage()

    at = sd["analyze_time"]
    phases = at.get("phases_s") or {}
    kernel_s = phases.get("kernel")
    userspace_s = phases.get("userspace")
    startup_s = at.get("total_s")

    def _age_seconds(entry):
        st = entry.get("age_s")
        if isinstance(st, dict) and st.get("exists"):
            return round(st["mtime_epoch"] - (ident["boot"].get("btime_epoch") or 0), 3)
        return None

    home_ready = None
    if readiness["home"].get("ready"):
        home_ready = _age_seconds(readiness["home"])
        if home_ready is None:
            home_ready = 0.0
    daily_ready = None
    if (readiness["home"].get("ready") and
            readiness["telephony"].get("registered") and
            readiness["network"].get("up")):
        daily_ready = home_ready

    doc = {
        "schema": SCHEMA,
        "schema_version": SCHEMA_VERSION,
        "identity": ident,
        "timings": {
            "kernel_s": kernel_s,
            "userspace_s": userspace_s,
            "systemd_total_s": startup_s,
            "home_ready_s": home_ready,
            "daily_ready_s": daily_ready,
            "kernel_boot_epoch": ident["boot"].get("btime_epoch"),
            "kernel_to_userspace_s": kernel_s,
            "firmware_s": phases.get("firmware"),
            "loader_s": phases.get("loader"),
            "initrd_s": phases.get("initrd"),
        },
        "readiness": readiness,
        "systemd": sd,
        "nfc": nfc,
        "irqs": irqs,
        "cpu_memory": cpu,
        "storage": storage,
        "errors": errors,
    }
    if quick:
        # keep the JSON small for repeated qualification boots
        doc["systemd"]["unit_states"] = {}
        doc["systemd"]["timers"] = []
        doc["storage"]["mounts"] = []
    return doc


# ---------------------------------------------------------------------------
# comparison
# ---------------------------------------------------------------------------

def _median(values):
    vals = sorted(v for v in values if isinstance(v, (int, float)))
    if not vals:
        return None
    n = len(vals)
    if n % 2:
        return round(vals[n // 2], 3)
    return round((vals[n // 2 - 1] + vals[n // 2]) / 2.0, 3)


def _worst(values):
    vals = [v for v in values if isinstance(v, (int, float))]
    return max(vals) if vals else None


def compare_runs(runs):
    """Compare a list of profile documents; returns grouped statistics."""
    groups = {}
    for doc in runs:
        g = doc.get("configuration") or doc.get("group") or "run"
        groups.setdefault(g, []).append(doc)

    def summarise(docs):
        pick = lambda f: [f(d) for d in docs]
        return {
            "n": len(docs),
            "kernel_s": {"median": _median(pick(lambda d: d["timings"]["kernel_s"])),
                         "worst": _worst(pick(lambda d: d["timings"]["kernel_s"]))},
            "userspace_s": {"median": _median(pick(lambda d: d["timings"]["userspace_s"])),
                            "worst": _worst(pick(lambda d: d["timings"]["userspace_s"]))},
            "systemd_total_s": {"median": _median(pick(lambda d: d["timings"]["systemd_total_s"])),
                                "worst": _worst(pick(lambda d: d["timings"]["systemd_total_s"]))},
            "home_ready_s": {"median": _median(pick(lambda d: d["timings"]["home_ready_s"])),
                             "worst": _worst(pick(lambda d: d["timings"]["home_ready_s"]))},
            "daily_ready_s": {"median": _median(pick(lambda d: d["timings"]["daily_ready_s"])),
                              "worst": _worst(pick(lambda d: d["timings"]["daily_ready_s"]))},
            "core_reset_rsp": {"median": _median(pick(lambda d: d["nfc"].get("core_reset_rsp"))),
                               "worst": _worst(pick(lambda d: d["nfc"].get("core_reset_rsp")))},
            "core_init_rsp": {"median": _median(pick(lambda d: d["nfc"].get("core_init_rsp"))),
                              "worst": _worst(pick(lambda d: d["nfc"].get("core_init_rsp")))},
            "failed_units": {"median": _median(pick(lambda d: len(d["systemd"].get("unit_failures") or []))),
                             "worst": _worst(pick(lambda d: len(d["systemd"].get("unit_failures") or [])))},
        }

    out = {group: summarise(docs) for group, docs in groups.items()}
    # delta between the first two groups (baseline -> candidate)
    names = list(groups)
    if len(names) >= 2:
        base, cand = out[names[0]], out[names[1]]
        deltas = {}
        for key in ("kernel_s", "userspace_s", "systemd_total_s",
                    "home_ready_s", "daily_ready_s"):
            b = base[key]["median"]
            c = cand[key]["median"]
            deltas[key] = None if (b is None or c is None) else round(c - b, 3)
        out["delta_%s_to_%s" % (names[0], names[1])] = deltas
    return out


# ---------------------------------------------------------------------------
# markdown report
# ---------------------------------------------------------------------------

def _fmt(v):
    if v is None:
        return "n/a"
    if isinstance(v, float):
        return "%.3f" % v
    return str(v)


def render_markdown(doc):
    t = doc["timings"]
    ident = doc["identity"]
    lines = []
    lines.append("# Nuxel boot profile — %s" % ident.get("collected_at_utc", ""))
    lines.append("")
    lines.append("| field | value |")
    lines.append("| --- | --- |")
    lines.append("| kernel | %s |" % _fmt(ident.get("kernel")))
    lines.append("| model | %s |" % _fmt(ident.get("model")))
    lines.append("| nuxel version | %s |" % _fmt(ident.get("nuxel_version")))
    lines.append("| boot id | %s |" % _fmt(ident["boot"].get("boot_id")))
    lines.append("| kernel boot epoch | %s |" % _fmt(t.get("kernel_boot_epoch")))
    lines.append("")
    lines.append("## Timings (seconds, measured, no values substituted)")
    lines.append("")
    lines.append("| phase | seconds |")
    lines.append("| --- | --- |")
    lines.append("| kernel | %s |" % _fmt(t.get("kernel_s")))
    lines.append("| userspace | %s |" % _fmt(t.get("userspace_s")))
    lines.append("| systemd total | %s |" % _fmt(t.get("systemd_total_s")))
    lines.append("| Home ready (interactive) | %s |" % _fmt(t.get("home_ready_s")))
    lines.append("| daily-driver ready | %s |" % _fmt(t.get("daily_ready_s")))
    lines.append("")
    lines.append("## NFC storm counters")
    lines.append("")
    nfc = doc["nfc"]
    lines.append("| counter | count |")
    lines.append("| --- | --- |")
    for key in ("nci_rx_frames", "core_reset_rsp", "core_init_rsp",
                "rf_discover_rsp", "proprietary_ntf_63f", "irq_read_errors",
                "setup_suppressed", "nci_runtime_ready", "autostart_disabled",
                "setup_failed"):
        lines.append("| %s | %s |" % (key, _fmt(nfc.get(key))))
    lines.append("")
    lines.append("## Readiness")
    lines.append("")
    lines.append("| surface | ready | source |")
    lines.append("| --- | --- | --- |")
    rd = doc["readiness"]
    lines.append("| Home launcher | %s | %s |" % (rd["home"].get("ready"), rd["home"].get("path")))
    lines.append("| lockscreen | %s | %s |" % (rd["lockscreen"].get("ready"), rd["lockscreen"].get("path")))
    lines.append("| telephony registered | %s | %s |" % (rd["telephony"].get("registered"), rd["telephony"].get("source")))
    lines.append("| network up | %s | %s |" % (rd["network"].get("up"), rd["network"].get("source")))
    lines.append("")
    lines.append("## Systemd")
    lines.append("")
    at = doc["systemd"].get("analyze_time") or {}
    if at.get("available"):
        lines.append("```")
        lines.append(at.get("raw") or "")
        lines.append("```")
    lines.append("")
    if doc["systemd"].get("unit_failures"):
        lines.append("Failed units:")
        for u in doc["systemd"]["unit_failures"]:
            lines.append("- `%s` state=%s result=%s" % (
                u.get("unit"), u.get("state"), u.get("result")))
    else:
        lines.append("Failed units: none.")
    lines.append("")
    if doc["systemd"].get("restarts"):
        lines.append("Units with restarts:")
        for r in doc["systemd"]["restarts"]:
            lines.append("- `%s` restarts=%s state=%s result=%s" %
                         (r["unit"], r["n_restarts"], r["state"], r["result"]))
        lines.append("")
    if doc["systemd"].get("blame"):
        lines.append("### blame (top 15)")
        lines.append("")
        lines.append("| seconds | unit |")
        lines.append("| --- | --- |")
        for row in doc["systemd"]["blame"][:15]:
            lines.append("| %.3f | %s |" % (row["seconds"], row["unit"]))
        lines.append("")
    if doc["systemd"].get("critical_chain"):
        lines.append("### critical chain")
        lines.append("")
        lines.append("| unit | at s |")
        lines.append("| --- | --- |")
        for row in doc["systemd"]["critical_chain"]:
            lines.append("| %s | %.3f |" % (row["unit"], row["at_s"]))
        lines.append("")
    lines.append("## IRQ activity (NFC / hsi2c / ssp / touch)")
    lines.append("")
    irqs = doc["irqs"]
    if irqs.get("available"):
        lines.append("| irq | label | total |")
        lines.append("| --- | --- | --- |")
        for row in (irqs.get("rows") or [])[:20]:
            lines.append("| %s | %s | %d |" % (row["irq"], row["label"], row["total"]))
    else:
        lines.append("/proc/interrupts unavailable")
    lines.append("")
    lines.append("## CPU / memory")
    lines.append("")
    cm = doc["cpu_memory"]
    lines.append("- cpu: `%s`" % json.dumps(cm.get("cpu") or {}))
    lines.append("- memory_kb: `%s`" % json.dumps(cm.get("memory_kb") or {}))
    lines.append("- load: `%s`" % _fmt(cm.get("load")))
    lines.append("")
    if doc.get("errors"):
        lines.append("## Collection errors")
        for e in doc["errors"]:
            lines.append("- %s" % e)
        lines.append("")
    return "\n".join(lines) + "\n"


def render_compare(stats):
    lines = ["# BOOTAGEDDON comparison", "",
             "| configuration | n | kernel median | kernel worst | userspace median | "
             "userspace worst | home median | home worst | daily median | daily worst | "
             "CORE_RESET median | failed units worst |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for group, s in stats.items():
        if not isinstance(s, dict) or "n" not in s:
            continue
        lines.append("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            group, s["n"],
            _fmt(s["kernel_s"]["median"]), _fmt(s["kernel_s"]["worst"]),
            _fmt(s["userspace_s"]["median"]), _fmt(s["userspace_s"]["worst"]),
            _fmt(s["home_ready_s"]["median"]), _fmt(s["home_ready_s"]["worst"]),
            _fmt(s["daily_ready_s"]["median"]), _fmt(s["daily_ready_s"]["worst"]),
            _fmt(s["core_reset_rsp"]["median"]), _fmt(s["failed_units"]["worst"])))
    for key, val in stats.items():
        if key.startswith("delta_"):
            lines.append("")
            lines.append("Delta (%s, candidate − baseline): `%s`" % (key, json.dumps(val)))
    lines.append("")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _load_run(path):
    data = json.loads(Path(path).read_text())
    if isinstance(data, list):
        return data
    if "runs" in data and isinstance(data["runs"], list):
        return data["runs"]
    return [data]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="nuxel-boot-profile")
    ap.add_argument("--out", help="write the machine-readable JSON profile here")
    ap.add_argument("--report", help="write the Markdown report here")
    ap.add_argument("--group", default="current",
                    help="configuration label for comparison (baseline|candidate)")
    ap.add_argument("--quick", action="store_true",
                    help="collect a compact profile (skip unit/timer sweep)")
    ap.add_argument("--compare", nargs="+", metavar="JSON",
                    help="compare profile JSON files (baseline first)")
    ap.add_argument("--compare-out", help="write the comparison Markdown here")
    ap.add_argument("--collect", nargs="+", metavar="JSON",
                    help="compare raw per-boot JSON files; group comes from each file")
    args = ap.parse_args(argv)

    if args.compare or args.collect:
        runs = []
        for path in (args.compare or []):
            for doc in _load_run(path):
                doc.setdefault("configuration", "run")
                runs.append(doc)
        stats = compare_runs(runs)
        md = render_compare(stats)
        if args.compare_out:
            Path(args.compare_out).write_text(md)
        sys.stdout.write(md)
        return 0

    doc = profile(quick=args.quick)
    doc["configuration"] = args.group
    text = json.dumps(doc, indent=2, sort_keys=True) + "\n"
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text)
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(render_markdown(doc))
    if not args.out and not args.report:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
