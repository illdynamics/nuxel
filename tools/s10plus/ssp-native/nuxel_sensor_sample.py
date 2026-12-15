#!/usr/bin/env python3
"""Sample the live BCM47752 accelerometer/gyroscope sysfs nodes.

Reads ``/sys/class/sensors/accelerometer_sensor/raw_data`` and
``/sys/class/sensors/gyro_sensor/raw_data`` (the kernel SSP stream) at a fixed
cadence and prints a JSON summary: mean vector, magnitude, spread, sample
count and per-sample series.  Used for owner-assisted mount-matrix
calibration and for fresh-sample evidence — it never fabricates a value.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time

ACCEL = "/sys/class/sensors/accelerometer_sensor/raw_data"
GYRO = "/sys/class/sensors/gyro_sensor/raw_data"
ENABLE = "/sys/class/sensors/ssp_sensor/enable"


def read_vec(path):
    try:
        with open(path) as f:
            raw = f.read().strip()
        vals = [int(v) for v in raw.split(",")]
    except (OSError, ValueError):
        return None
    if len(vals) < 3:
        return None
    return vals[:3]


def summary(rows, key):
    vals = [r[key] for r in rows if r.get(key)]
    if not vals:
        return {"n": 0}
    n = len(vals)
    mean = [sum(v[i] for v in vals) / n for i in range(3)]
    mag = math.sqrt(sum(x * x for x in mean))
    return {
        "n": n,
        "mean": [round(x, 2) for x in mean],
        "magnitude": round(mag, 2),
        "first": vals[0],
        "last": vals[-1],
        "distinct": len({tuple(v) for v in vals}),
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=10.0)
    ap.add_argument("--interval", type=float, default=0.05)
    ap.add_argument("--series", action="store_true")
    args = ap.parse_args(argv)
    rows = []
    t0 = time.monotonic()
    end = t0 + args.seconds
    while time.monotonic() < end:
        a = read_vec(ACCEL)
        g = read_vec(GYRO)
        rows.append({"t": round(time.monotonic() - t0, 3), "accel": a, "gyro": g})
        time.sleep(args.interval)
    try:
        with open(ENABLE) as f:
            enable = f.read().strip()
    except OSError:
        enable = ""
    out = {
        "seconds": args.seconds,
        "enable": enable,
        "accel": summary(rows, "accel"),
        "gyro": summary(rows, "gyro"),
    }
    if args.series:
        out["series"] = rows
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
