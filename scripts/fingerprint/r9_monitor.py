#!/usr/bin/env python3
"""R9 foreground transition monitor (runs on the handset as root).

Records, at 50 ms cadence:
  - fresh accelerometer vector (raw LSB) + gyro
  - kernel SSP sample-delivery evidence count (freshness)
  - classified pose (real production Orientator + orientation.json)
  - effective orientation + policy from nuxel-orientationd status.json
  - live compositor transform + logical geometry
  - touch calibration state (/run/nuxel-orientation/input.json)
  - transition latency (pose-stable -> verified transform change)
  - duplicate/unexpected transitions
  - MCU supervisor/service health

It only READS hardware/state: it never forces, fakes or writes orientation.
"""
import json, os, sys, time

sys.path.insert(0, "/usr/libexec/nuxel")
from nuxel_orientation.policy import Orientator
from nuxel_orientation.sensors import apply_mount_matrix, gravity_magnitude, G_MS2

CFG = json.load(open("/etc/nuxel/orientation/orientation.json"))
STATUS = "/run/nuxel-orientation/status.json"
INPUT = "/run/nuxel-orientation/input.json"
ACCEL = "/sys/class/sensors/accelerometer_sensor/raw_data"
GYRO = "/sys/class/sensors/gyro_sensor/raw_data"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/root/r9-transitions.jsonl"
DURATION = float(sys.argv[2]) if len(sys.argv) > 2 else 0  # 0 = until SIGTERM


def read_vec(path):
    try:
        v = [int(x) for x in open(path).read().strip().split(",")]
        return v if len(v) >= 3 else None
    except Exception:
        return None


def dmesg_sample_count():
    try:
        out = os.popen("dmesg | grep -cE '\\[SSP\\] [01] : -?[0-9]+,'").read().strip()
        return int(out or 0)
    except Exception:
        return None


def supervisor_health():
    try:
        st = os.popen("systemctl is-active nuxel-ssp-bridge").read().strip()
        diag = open("/sys/class/sensors/ssp_sensor/nuxel_hub_diag").read().strip()
        return {"service": st, "diag": diag}
    except Exception as e:
        return {"service": "unknown", "error": str(e)}


def main():
    orientator = Orientator("auto", CFG)
    matrix = CFG["sensor"]["mount_matrix"]["matrix"]
    out = open(OUT, "a", buffering=1)
    start = time.monotonic()
    last = {}
    stable_since = None
    stable_pose = None
    log = {"event": "start", "epoch": time.time(), "config": {
        "gravity_reference": CFG["sensor"].get("gravity_reference"),
        "mount_matrix": matrix,
        "transform_map": CFG["compositor"].get("transform_map"),
        "default_mode": CFG.get("default_mode")}}
    out.write(json.dumps(log) + "\n")
    kprev = dmesg_sample_count()
    last_periodic = 0.0
    while True:
        now = time.monotonic()
        if DURATION and now - start > DURATION:
            break
        raw = read_vec(ACCEL)
        gyro = read_vec(GYRO)
        st = {}
        try:
            st = json.load(open(STATUS))
        except Exception:
            pass
        inp = {}
        try:
            inp = json.load(open(INPUT))
        except Exception:
            pass
        pose = None
        quality = None
        if raw:
            vec = apply_mount_matrix(raw, matrix)
            mag = gravity_magnitude(vec)
            if mag > 0:
                vec = tuple(v * G_MS2 / mag for v in vec)
            pose, quality = orientator.classify(vec)
        kcount = dmesg_sample_count()
        fresh = (kprev is not None and kcount is not None and kcount > kprev)
        kprev = kcount
        # stability: track how long the classified pose has been steady+good
        if quality == "good" and pose is not None:
            if stable_pose != pose:
                stable_pose = pose
                stable_since = now
        else:
            stable_pose = None
            stable_since = None
        rec = {
            "t": round(now - start, 3),
            "epoch": round(time.time(), 3),
            "accel": raw, "gyro": gyro,
            "classified": pose if quality == "good" else None,
            "quality": quality,
            "kernel_fresh": fresh,
            "kernel_samples": kcount,
            "mode": st.get("mode"),
            "global_mode": st.get("global_mode"),
            "effective": st.get("effective_orientation"),
            "auto": st.get("auto"),
            "auto_state": st.get("auto_state"),
            "applied": st.get("applied"),
            "transform": (st.get("display") or {}).get("transform"),
            "logical": [(st.get("display") or {}).get("logical_width"),
                        (st.get("display") or {}).get("logical_height")],
            "touch": {"transform": inp.get("transform"), "matrix": inp.get("matrix"),
                      "applied": inp.get("applied"), "effective": inp.get("effective_orientation")},
            "stable_pose": stable_pose,
            "stable_ms": round((now - stable_since) * 1000) if stable_since else None,
        }
        # detect changes
        changed = []
        for k in ("mode", "effective", "transform", "logical"):
            if last.get(k) != rec.get(k):
                changed.append(k)
        if changed:
            ev = dict(rec)
            ev["event"] = "transition"
            ev["changed"] = changed
            ev["prev"] = {k: last.get(k) for k in changed}
            ev["latency_ms"] = rec.get("stable_ms")
            ev["health"] = supervisor_health()
            out.write(json.dumps(ev) + "\n")
            last = {k: rec.get(k) for k in ("mode", "effective", "transform", "logical")}
        # periodic fresh evidence (every 0.5 s) even without a transition
        if not changed and (now - last_periodic) >= 0.5:
            last_periodic = now
            ev = dict(rec); ev["event"] = "sample"
            out.write(json.dumps(ev) + "\n")
        time.sleep(0.05)


if __name__ == "__main__":
    main()
