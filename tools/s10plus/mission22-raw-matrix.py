#!/usr/bin/env python3
"""Resumable, device-side M22 RAW gates. No camera state is changed in plan mode.

Run only under an exclusive maintenance handover, with the mode's authorized
kernel gate already armed. Results are append-only JSONL; failures stop that
mode and leave subsequent modes available for a later invocation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
MATRIX = ROOT / "docs/camera/mission22-capability-matrix.json"
R5 = ROOT / "docs/camera/mission22b-r5-delta-ledger.md"
ORDER = ("rear_main", "rear_wide", "rear_tele", "front_main", "front_aux")
SHORT = (1, 8, 30, 120, 300)
R5_RAW_HASHES = {"s5k-cis": "c329e07d496e9d6dbdd51973d975b5be59cb33464ecdfa3756368b250d06c623",
                 "exynos9820-csis": "29bd4fcdc0c61f259ff466b867a6970df658d67094ddedc8e058a7650a94d01f"}
# R7's bounded A06 first light used these exact experimental modules.  The
# historical A06 FAIL describes the old VC1 geometry, not this candidate.
R7_A06_HASHES = {"s5k-cis": "4d3c3bc33f6f109c756e3274a70962e8ec3ae4066b8d05f6f5b8163ab59ef0f9",
                 "exynos9820-csis": "06833864f276f9ab0b77d5c386016c13a28d75e83342db725658ba256a4920df"}
R5_FIRMWARE_HASHES = {
    "s5k2l4.s5k": "4293e0b9f1f66833368e30739be468509e300882a74479f68aad354a94185f62",
    "s5k3p9.s5k": "496c10f6e4c6b6e85c8b9f3a68212a3244a57d3aca3a8e4019c83b0a29fd9ec7",
    "s5k3m3.s5k": "a81850194e95b5e9f072f16d500a174ad305585af418e1bca00c26dd92422814",
    "s5k3j1.s5k": "882507b778ab9361301e2a45b848c9aef515f0fd5e5db6c11f0560b099eac910",
    "s5k4ha.s5k": "07cb8b887dd8bef20594874d7e37b2ffd07869d5911694978b839536720ac48d",
}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def artifacts():
    paths = ["/usr/libexec/nuxel/nuxel-isp"]
    for module in ("s5k-cis", "exynos9820-csis"):
        p = subprocess.run(["modinfo", "-n", module], capture_output=True, text=True, check=False)
        paths.append(p.stdout.strip() if p.returncode == 0 else "/unresolved/" + module)
    paths.extend("/lib/firmware/samsung/s10/" + name for name in R5_FIRMWARE_HASHES)
    return {p: sha(p) if Path(p).is_file() else None for p in paths}


def history():
    # R5's concise ledger cites R4 §10.7 for the complete RAW short/cycle/60s
    # set. This is a reuse hint, never a PASS without matching live artifacts.
    rows = {}
    for line in R5.read_text().splitlines():
        m = re.match(r"\| ([234][A-Z0-9]+-A\d\d) \| (\w+) \| .*? \| (\w+) \| (.*) \|", line)
        if m:
            rows[m[1]] = {"status": m[3], "reference": "R5 delta ledger: " + m[1],
                          "raw_set_claimed": "R4 §10.7: 1/8/30/120/300, 10 cycles, 60 s" in m[4]}
    return rows


def records(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def append(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(record, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def gates(mode):
    if "BURST" in mode.get("stream_state", ""):
        return []  # Burst contracts need their own source-specific runner.
    out = [f"capture_{n}" for n in SHORT] + ["cycles_10", "sustain_60s"]
    if mode["nominal_fps"] >= 59.5:
        out += ["cycles_20", "immediate_restarts_10", "transitions_30_60", "lens_transitions"]
    if mode["id"] == "2L4-A01":
        out.append("sustain_600s")
    return out


def parse_result(output, frames, nominal, w, h, min_seconds=0):
    fmt = re.search(r"^FMT (\d+)x(\d+) ", output, re.M)
    values = {}
    for line in output.splitlines():
        if line.startswith("RESULT "):
            values.update(dict(re.findall(r"([a-z_0-9]+)=([^ ]+)", line)))
    required = ("measured", "timeouts", "badbuf", "errbuf", "gaps_steady", "steady_fps",
                "steady_elapsed", "sampled", "distinct_first64")
    if not fmt or any(k not in values for k in required):
        return False, values, "incomplete rawcap output"
    ok = (tuple(map(int, fmt.groups())) == (w, h) and
          int(values["measured"]) == frames and
          all(int(values[k]) == 0 for k in ("timeouts", "badbuf", "errbuf", "gaps_steady")) and
          (frames < 8 or float(values["steady_fps"]) >= nominal * 0.90) and
          float(values["steady_elapsed"]) >= min_seconds and
          int(values["sampled"]) >= min(frames, 8) and
          int(values["distinct_first64"]) >= min(frames, 64))
    return ok, values, "" if ok else "RAW count/geometry/cadence/error gate failed"


def run(cmd, timeout):
    return subprocess.run(cmd, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, timeout=timeout, check=False)


def snapshot():
    out = {"boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
           "kernel": os.uname().release, "artifacts": artifacts()}
    for name, path in (("cma", "/proc/meminfo"), ("thermal", "/sys/class/thermal")):
        if name == "cma":
            out[name] = {k: v.strip() for k, v in re.findall(r"^(Cma\w+):\s*(.*)$", Path(path).read_text(), re.M)}
        else:
            out[name] = {p.parent.name: p.read_text().strip() for p in Path(path).glob("thermal_zone*/temp")}
    return out


def same_artifacts(a, b):
    if not a.get("kernel") or a.get("kernel") != b.get("kernel"):
        return False
    names = [name + ".ko" for name in R5_RAW_HASHES] + list(R5_FIRMWARE_HASHES)
    for name in names:
        left = next((v for k, v in a.get("artifacts", {}).items() if k.endswith("/" + name)), None)
        right = next((v for k, v in b.get("artifacts", {}).items() if k.endswith("/" + name)), None)
        if not left or left != right:
            return False
    return True


def r5_raw_matches(live):
    for module, digest in R5_RAW_HASHES.items():
        if not any(k.endswith("/" + module + ".ko") and v == digest
                   for k, v in live["artifacts"].items()):
            return False
    for name, digest in R5_FIRMWARE_HASHES.items():
        if live["artifacts"].get("/lib/firmware/samsung/s10/" + name) != digest:
            return False
    return True


def module_hashes_match(live, expected):
    return all(any(k.endswith("/" + module + ".ko") and v == digest
                   for k, v in live["artifacts"].items())
               for module, digest in expected.items())


def safe_resources(state):
    free = state["cma"].get("CmaFree", "0 kB").split()[0]
    if int(free) < 16384:
        return False, "CMA below 16 MiB"
    for zone, raw in state["thermal"].items():
        value = int(raw)
        celsius = value / 1000 if value > 1000 else value
        if celsius >= 75:
            return False, zone + " at " + str(celsius) + " C"
    return True, ""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", required=True, help="exact matrix mode ID")
    ap.add_argument("--evidence", type=Path, required=True, help="append-only JSONL result file")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--exclusive-handover", action="store_true")
    ap.add_argument("--video", help="live video node, explicitly selected by role")
    ap.add_argument("--sensor-subdev", help="live sensor subdevice")
    ap.add_argument("--csis-subdev", help="live receiver subdevice")
    ap.add_argument("--subfmt", default="/root/cam-m07-final/subfmt")
    ap.add_argument("--vfmt", default="/root/cam-m07-final/vfmt")
    ap.add_argument("--rawcap", default="/root/cam-m07-final/rawcap3")
    args = ap.parse_args()
    modes = {m["id"]: m for m in json.loads(MATRIX.read_text())["modes"]}
    mode = modes.get(args.mode)
    if not mode:
        ap.error("mode absent from matrix")
    hist = history().get(args.mode, {})
    if hist.get("status") == "SOURCE_GATED" or (hist.get("status") == "FAIL" and args.mode != "3M3-A06"):
        ap.error("mode is failed or source gated; no capture authorized")
    needed = gates(mode)
    if not needed:
        ap.error("burst or noncontinuous mode requires its source-specific contract")
    live = snapshot() if args.run else None
    if args.run and args.mode == "3M3-A06" and not module_hashes_match(live, R7_A06_HASHES):
        ap.error("A06 requires the exact R7 experimental CIS and CSIS artifacts")
    done = {r["gate"] for r in records(args.evidence)
            if r.get("mode") == args.mode and r.get("pass") and live and
            same_artifacts(r.get("identity", {}), live) and r.get("gate") in needed}
    reused = set()
    if live and r5_raw_matches(live):
        if hist.get("raw_set_claimed"):
            reused.update([f"capture_{n}" for n in SHORT] + ["cycles_10", "sustain_60s"])
        if args.mode == "2L4-A01":
            reused.update(["sustain_600s", "cycles_20", "immediate_restarts_10"])
    if live and args.mode == "3M3-A06" and module_hashes_match(live, R7_A06_HASHES):
        reused.update(f"capture_{n}" for n in SHORT)
    done.update(reused)
    missing = [g for g in needed if g not in done]
    print(json.dumps({"mode": args.mode, "role": mode["role"], "historical": hist,
                      "verified_done": sorted(done), "reused_r5": sorted(reused), "missing": missing}, sort_keys=True))
    if not args.run:
        return 0
    if not args.exclusive_handover or os.geteuid() != 0:
        ap.error("device root and --exclusive-handover required")
    if not all((args.video, args.sensor_subdev, args.csis_subdev)):
        ap.error("--video, --sensor-subdev and --csis-subdev required for live run")
    ok_resources, why = safe_resources(live)
    if not ok_resources:
        ap.error("unsafe resource state: " + why)
    # The caller selects exact live nodes. Never stop the provider or arm a
    # kernel gate implicitly; both are explicit guarded maintenance actions.
    width, height = map(int, mode["resolution"].split("x"))
    for path in (args.video, args.sensor_subdev, args.csis_subdev, args.subfmt, args.vfmt, args.rawcap):
        if not Path(path).exists():
            ap.error("missing device/tool: " + path)
    owner = subprocess.run(["fuser", args.video, args.sensor_subdev, args.csis_subdev],
                           capture_output=True, text=True, check=False)
    if owner.returncode == 0:
        ap.error("camera nodes still owned: " + owner.stdout.strip())
    if owner.returncode != 1:
        ap.error("cannot verify exclusive camera ownership: " + owner.stderr[-300:])
    for subdev in (args.sensor_subdev, args.csis_subdev):
        p = run([args.subfmt, "set", subdev, str(width), str(height), "0x300a"], 10)
        if p.returncode:
            ap.error("S_FMT failed: " + p.stdout[-500:])
    p = run([args.vfmt, "set", args.video, str(width), str(height), "BA10"], 10)
    if p.returncode:
        ap.error("video S_FMT failed: " + p.stdout[-500:])
    for gate in missing:
        if gate.startswith("capture_"):
            count, iterations = int(gate.split("_")[1]), 1
        elif gate in ("cycles_10", "cycles_20", "immediate_restarts_10"):
            count, iterations = 8, int(gate.rsplit("_", 1)[1])
        elif gate == "sustain_60s":
            count, iterations = round(mode["nominal_fps"] * 66), 1
        elif gate == "sustain_600s":
            count, iterations = round(mode["nominal_fps"] * 660), 1
        else:
            print("requires controlled physical sequence:", gate)
            continue
        before = snapshot()
        ok_resources, why = safe_resources(before)
        if not ok_resources:
            ap.error("unsafe resource state before " + gate + ": " + why)
        passed, summaries = True, []
        for _ in range(iterations):
            try:
                p = run([args.rawcap, str(count), "8", args.video, "4", "1"], max(15, count / mode["nominal_fps"] * 2 + 10))
                minimum = 600 if gate == "sustain_600s" else 60 if gate == "sustain_60s" else 0
                ok, values, reason = parse_result(p.stdout, count, mode["nominal_fps"], width, height, minimum)
                ok = ok and p.returncode == 0
                summaries.append({"result": values, "reason": reason or ("rawcap rc=" + str(p.returncode) if p.returncode else ""),
                                  "output_tail": p.stdout[-600:] if not ok else None})
                if not ok:
                    passed = False
                    break
            except subprocess.TimeoutExpired as e:
                summaries.append({"reason": "rawcap timeout", "output_tail": str(e)[-300:]})
                passed = False
                break
        after = snapshot()
        passed &= before["boot_id"] == after["boot_id"] and before["artifacts"] == after["artifacts"]
        record = {"mode": args.mode, "gate": gate, "pass": passed, "identity": before,
                  "after": after, "results": summaries, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                  "matrix_sha256": sha(MATRIX), "tool_sha256": sha(args.rawcap)}
        append(args.evidence, record)
        print(json.dumps({"gate": gate, "pass": passed, "result": summaries[-1]}))
        if not passed:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
