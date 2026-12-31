"""Read-only beyond2lte sampler. Stream JSONL via SSH. No service changes."""

import glob
import json
import os
import subprocess
import sys
import time

LOCK = "/run/lock/nuxel-handset.lock/owner"
GPU = "/sys/class/misc/mali0/device/"
CPU = "/sys/devices/system/cpu/"
DEBUG = "/sys/kernel/debug/"
SUPPLY = "/sys/class/power_supply/"


def read(path):
    try:
        with open(path, errors="replace") as f:
            return f.read().strip().rstrip("\0")
    except OSError:
        return None


def fields(root, names):
    return {name: read(root + name) for name in names.split()}


def sample():
    return dict(
        t=time.monotonic(),
        boot=time.clock_gettime(time.CLOCK_BOOTTIME),
        utc=time.time(),
        owner=read(LOCK),
        battery=fields(
            SUPPLY + "battery/",
            "status current_now current_avg "
            "voltage_now temp capacity charge_counter charge_full online",
        ),
        power=fields(SUPPLY, "ac/online usb/online wireless/online"),
        panel=fields(
            "/sys/class/backlight/panel/", "brightness actual_brightness bl_power"
        ),
        gpu=fields(GPU, "power_state clock utilization"),
    )


def processes():
    result = {}
    for path in glob.glob("/proc/[0-9]*/stat"):
        stat = read(path)
        if not stat:
            continue
        name, _, rest = stat.rpartition(")")
        parts = rest.split()
        result[name + ") " + parts[19]] = int(parts[11]) + int(parts[12])
    return result


def radio(method):
    try:
        value = (
            subprocess.check_output(
                [
                    "busctl",
                    "call",
                    "nl.nuxel.Radio1Bridge",
                    "/nl/nuxel/Radio1",
                    "nl.nuxel.Radio1",
                    method,
                ],
                timeout=3,
            )
            .decode()
            .split()
        )
        if method == "GetCalls":
            return int(value[1])  # Retain only the count.
        return value[1:] if value[0] == "iiib" else None
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


def snapshot():
    paths = [CPU + "cpu[0-9]*/cpuidle/state*/" + n for n in ("name", "time", "usage")]
    paths += [
        CPU + "cpufreq/policy*/" + n
        for n in ("stats/time_in_state", "scaling_governor")
    ]
    paths += [
        "/sys/class/rfkill/rfkill*/type",
        "/sys/class/rfkill/rfkill*/state",
        "/sys/class/devfreq/*/cur_freq",
        "/sys/bus/platform/devices/*/power/runtime_status",
    ]
    try:
        link = subprocess.check_output(
            ["iw", "dev", "wlan0", "link"], timeout=3
        ).decode()
        signal = next((s.strip() for s in link.splitlines() if "signal:" in s), None)
    except (OSError, subprocess.SubprocessError):
        signal = None
    return dict(
        signal=signal,
        calls=radio("GetCalls"),
        cellular=radio("GetSignalInfo"),
        processes=processes(),
        hz=os.sysconf("SC_CLK_TCK"),
        gauge=fields(SUPPLY + "battery/", "current_now batt_current_ua_now"),
        devices={p: read(p) for pattern in paths for p in glob.glob(pattern)},
        gpu_states=read(GPU + "time_in_state"),
        debug=fields(DEBUG, "wakeup_sources suspend_stats"),
        proc=fields(
            "/proc/", "stat interrupts vmstat diskstats meminfo net/dev pressure/memory"
        ),
        t=time.monotonic(),
    )


def emit(**data):
    print(json.dumps(data), flush=True)


if __name__ == "__main__":
    scenario, duration, interval = sys.argv[1:]
    duration, interval = int(duration), int(interval)
    model = read("/proc/device-tree/model")
    if (
        not model
        or "BEYOND2LTE" not in model
        or interval < 2
        or duration < interval
        or duration % interval
    ):
        sys.exit("Check model and timing")
    if scenario != "diagnostic" and read(LOCK) != "BATTERYAGEDDON-R1":
        sys.exit("Exclusive ownership required")
    if scenario != "diagnostic" and (
        scenario not in ("on", "off") or radio("GetCalls") != 0
    ):
        sys.exit("Use on/off with confirmed idle telephony")
    emit(
        model=model,
        kernel=os.uname().release,
        scenario=scenario,
        duration=duration,
        interval=interval,
        start=snapshot(),
    )
    start = time.monotonic()
    for i in range(duration // interval + 1):
        time.sleep(max(0, start + i * interval - time.monotonic()))
        point = sample()
        emit(sample=point)
        if scenario != "diagnostic" and point["owner"] != "BATTERYAGEDDON-R1":
            sys.exit("Lock lost")
    emit(end=snapshot())
