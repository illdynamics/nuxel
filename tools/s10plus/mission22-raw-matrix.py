#!/usr/bin/env python3
"""Resumable, device-side M22 RAW gates. No camera state is changed in plan mode.

Run only under an exclusive maintenance handover, with the mode's authorized
kernel gate already armed. Results are append-only JSONL; failures stop that
mode and leave subsequent modes available for a later invocation.
"""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
MATRIX = ROOT / "docs/camera/mission22-capability-matrix.json"
R5 = ROOT / "docs/camera/mission22b-r5-delta-ledger.md"
R4_ACCEPTANCE = ROOT / "docs/camera/mission22b-physical-acceptance.md"
ORDER = ("rear_main", "rear_wide", "rear_tele", "front_main", "front_aux")
TRANSITION_30 = {
    "2L4-A01": "2L4-A02", "3P9-A10": "3P9-A03", "3P9-A11": "3P9-A03",
    "3P9-A12": "3P9-A03", "3P9-A13": "3P9-A03",
    "3M3-A07": "3M3-A05", "3J1-A19": "3J1-A14",
    "3J1-A20": "3J1-A02", "4HA-A06": "4HA-A01",
}
ROLE_NODES = {
    "rear_main": ("s5k2l4 0-0010", "17030000"),
    "rear_wide": ("s5k3p9 1-002d", "17040000"),
    "rear_tele": ("s5k3m3 6-002d", "17050000"),
    "front_main": ("s5k3j1 2-0010", "17050000"),
    "front_aux": ("s5k4ha 6-0010", "17090000"),
}
SHORT = (1, 8, 30, 120, 300)
VB2_BUFFERS = 8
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

# s10-compat.h: S10_CID_MODE_SELECT. V4L2 control is an eight-byte id/value
# pair; these ioctl numbers are the Linux arm64 _IOWR encodings.
MODE_SELECT_CID = 0x00982382
VIDIOC_G_CTRL = 0xC008561B
VIDIOC_S_CTRL = 0xC008561C


def control(fd, request, value=0):
    data = bytearray(struct.pack("=Ii", MODE_SELECT_CID, value))
    fcntl.ioctl(fd, request, data, True)
    cid, readback = struct.unpack("=Ii", data)
    if cid != MODE_SELECT_CID:
        raise ValueError("MODE_SELECT control ID changed")
    return readback


@contextmanager
def selected_mode(sensor_subdev, mode):
    """Pin the exact source slot and restore the previous control on exit."""
    desired = mode["slot"] + 1
    fd = os.open(sensor_subdev, os.O_RDWR | os.O_NONBLOCK)
    try:
        previous = control(fd, VIDIOC_G_CTRL)
        try:
            control(fd, VIDIOC_S_CTRL, desired)
            if control(fd, VIDIOC_G_CTRL) != desired:
                raise ValueError("MODE_SELECT readback differs from requested source slot")
            yield desired
        finally:
            control(fd, VIDIOC_S_CTRL, previous)
            if control(fd, VIDIOC_G_CTRL) != previous:
                raise ValueError("MODE_SELECT restoration failed")
    finally:
        os.close(fd)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def rawcap_supports_unique_samples(path):
    candidate = Path(path)
    return (candidate.is_file() and os.access(candidate, os.X_OK) and
            b"distinct_first64" in candidate.read_bytes())


def artifacts():
    paths = ["/usr/libexec/nuxel/nuxel-isp"]
    for module in ("s5k-cis", "exynos9820-csis"):
        p = subprocess.run(["modinfo", "-n", module], capture_output=True, text=True, check=False)
        paths.append(p.stdout.strip() if p.returncode == 0 else "/unresolved/" + module)
    paths.extend("/lib/firmware/samsung/s10/" + name for name in R5_FIRMWARE_HASHES)
    return {p: sha(p) if Path(p).is_file() else None for p in paths}


def history():
    # R4 §10.7 records short captures and ten cycles for every streamable row.
    # Three sustained runs had gaps and require the specific R5 clean rerun.
    # This is a reuse hint, never a PASS without matching live artifacts.
    section = R4_ACCEPTANCE.read_text().split("### 10.7 ", 1)[1].split("### 10.8 ", 1)[0]
    groups = re.split(r"\n\*\*([234][A-Z0-9]+) [^\n]*?\*\*", section)
    swept = {sensor + "-" + suffix
             for sensor, body in zip(groups[1::2], groups[2::2])
             for suffix in re.findall(r"\bA\d\d\b", body)}
    bad_sustain = {"3P9-A13", "3J1-A20", "4HA-A06"}
    rows = {}
    for line in R5.read_text().splitlines():
        m = re.match(r"\| ([234][A-Z0-9]+-A\d\d) \| (\w+) \| .*? \| (\w+) \| (.*) \|", line)
        if m:
            mode_id, status, evidence = m[1], m[3], m[4]
            claimed = set()
            if mode_id in swept and status not in ("FAIL", "SOURCE_GATED"):
                claimed.update(f"capture_{n}" for n in SHORT)
                claimed.add("cycles_10")
                if mode_id not in bad_sustain or ("R5" in evidence and "zero gaps" in evidence):
                    claimed.add("sustain_60s")
            if (mode_id == "2L4-A01" and "36000 frames/599.551 s" in evidence and
                    "zero gaps/drops/errors" in evidence):
                claimed.add("sustain_600s")
            if mode_id == "2L4-A01" and "20 cycles/restarts reused" in evidence:
                claimed.update(("cycles_20", "immediate_restarts_10"))
            if mode_id == "2L4-A01" and "30↔60" in section:
                claimed.add("transitions_30_60")
            rows[m[1]] = {"status": m[3], "reference": "R5 delta ledger: " + m[1],
                          "raw_set_claimed": "sustain_60s" in claimed,
                          "raw_gates_claimed": sorted(claimed)}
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
    # This kernel's default DMA area is cma-reserved.  Its bitmap can have
    # allocatable space even when /proc/meminfo reports CmaFree=0 because
    # movable pages occupy the area.  Check the actual DMA pool as well.
    area = Path("/sys/kernel/debug/cma/cma-reserved")
    try:
        out["cma_pool"] = {key: int((area / key).read_text().strip())
                           for key in ("count", "used", "maxchunk")}
    except (OSError, ValueError):
        out["cma_pool"] = None
    return out


def receiver_state(role, debugfs=Path("/sys/kernel/debug")):
    bus = ROLE_NODES[role][1]
    path = debugfs / (bus + ".camera-csis") / "regs"
    line = next((line for line in path.read_text().splitlines() if line.startswith("running=")), "")
    values = dict(re.findall(r"(\w+)=(\d+)", line))
    required = ("running", "fatal", "reason", "dma_errors", "receiver_errors")
    if any(key not in values for key in required):
        raise ValueError("receiver counters unavailable for " + role)
    return {key: int(values[key]) for key in required}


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


def loaded_modules_match_files(live):
    """Reject an installed .ko replaced after its different image was loaded."""
    for module in R5_RAW_HASHES:
        path = next((p for p in live["artifacts"] if p.endswith("/" + module + ".ko")), None)
        note = Path("/sys/module/" + module.replace("-", "_") + "/notes/.note.gnu.build-id")
        if not path or not note.is_file():
            return False
        file_note = subprocess.run(["readelf", "-n", path], capture_output=True, text=True, check=False)
        match = re.search(r"Build ID: ([0-9a-f]{40})", file_note.stdout)
        if file_note.returncode or not match or note.read_bytes()[-20:].hex() != match.group(1):
            return False
    return True


def gate_armed(mode):
    state = mode.get("stream_state", "")
    match = re.fullmatch(r"(?:STREAM_GATED|ENUM_ARMED)\(([a-z_0-9]+)\)", state)
    if not match:
        return state == "STREAM_ORDINARY"
    gate = Path("/sys/module/s5k_cis/parameters") / match.group(1)
    return gate.is_file() and gate.read_text().strip() in ("Y", "1")


def live_nodes_match(role, video, sensor, csis, sysfs=Path("/sys/class/video4linux")):
    """Subdevice numbers change after CSIS reload; match names and bus."""
    sensor_name, bus = ROLE_NODES[role]
    try:
        names = [Path(p).name for p in (video, sensor, csis)]
        if not (re.fullmatch(r"video\d+", names[0]) and
                all(re.fullmatch(r"v4l-subdev\d+", name) for name in names[1:])):
            return False, "unexpected V4L2 node names"
        if (sysfs / names[1] / "name").read_text().strip() != sensor_name:
            return False, "sensor node does not match " + role
        if (sysfs / names[2] / "name").read_text().strip() != "csis-" + bus + ".camera-csis":
            return False, "receiver node does not match " + role
        if (sysfs / names[0] / "device").resolve(strict=True).name != bus + ".camera-csis":
            return False, "video node does not match " + role
    except (OSError, ValueError):
        return False, "cannot verify live V4L2 node identities"
    return True, ""


def camera_nodes_idle(paths, allowed=()):
    owner = subprocess.run(["fuser", *paths], capture_output=True, text=True, check=False)
    if owner.returncode == 1:
        return True, set()
    if owner.returncode != 0:
        raise ValueError("cannot verify exclusive camera ownership: " + owner.stderr[-300:])
    pids = {int(pid) for pid in re.findall(r"\b\d+\b", owner.stdout)}
    return bool(pids) and pids <= set(allowed), pids


def safe_resources(state, frame_bytes=0):
    # The rawcap invocation below requests eight VB2 buffers.  Reserve all
    # eight while retaining at least 16 MiB of headroom.
    required = VB2_BUFFERS * frame_bytes + 16 * 1024 * 1024
    pool = state.get("cma_pool")
    if pool is not None:
        count, used, maxchunk = (pool.get(key, -1) for key in ("count", "used", "maxchunk"))
        if not (0 <= used <= count and 0 <= maxchunk <= count - used):
            return False, "invalid default CMA pool counters"
        if (count - used) * 4096 < required or maxchunk * 4096 < max(frame_bytes, 16 * 1024 * 1024):
            return False, "default CMA pool lacks buffer space or a contiguous chunk"
    elif int(state["cma"].get("CmaFree", "0 kB").split()[0]) * 1024 < required:
        return False, "CMA below required buffer space and headroom"
    for zone, raw in state["thermal"].items():
        value = int(raw)
        celsius = value / 1000 if value > 1000 else value
        if celsius >= 75:
            return False, zone + " at " + str(celsius) + " C"
    return True, ""


def cma_recovered(before, after):
    first, last = before.get("cma_pool"), after.get("cma_pool")
    if first is None or last is None:
        return True  # The existing CmaFree safety gate remains authoritative.
    return first["count"] == last["count"] and last["used"] <= first["used"] + 1024


def set_formats(args, mode):
    width, height = map(int, mode["resolution"].split("x"))
    for subdev in (args.sensor_subdev, args.csis_subdev):
        p = run([args.subfmt, "set", subdev, str(width), str(height), "0x300a"], 10)
        if p.returncode and "Operation not supported" in ((p.stdout or "") + (p.stderr or "")):
            print("note  " + subdev + " S_FMT " + str(width) + "x" + str(height) +
                  " unsupported; attempting format query/fallback", flush=True)
            q = run([args.subfmt, "get", subdev], 10)
            print("note  " + subdev + " format query: " + (q.stdout or q.stderr)[-300:], flush=True)
        if p.returncode:
            raise ValueError("S_FMT failed: " + p.stdout[-500:])
    p = run([args.vfmt, "set", args.video, str(width), str(height), "BA10"], 10)
    if p.returncode:
        raise ValueError("video S_FMT failed: " + p.stdout[-500:])


def transition_gate(args, mode, selected_slot):
    counterpart_id = TRANSITION_30.get(mode["id"])
    modes = {m["id"]: m for m in json.loads(MATRIX.read_text())["modes"]}
    if not counterpart_id or counterpart_id not in modes:
        raise ValueError("no source-backed 30 FPS transition control")
    counterpart = modes[counterpart_id]
    if counterpart["role"] != mode["role"] or not gate_armed(counterpart):
        raise ValueError("30 FPS transition control is unavailable")
    before = snapshot()
    frame_bytes = max(int(m["resolution"].split("x")[0]) *
                      int(m["resolution"].split("x")[1]) * 2
                      for m in (mode, counterpart))
    safe, reason = safe_resources(before, frame_bytes)
    if not safe:
        raise ValueError("unsafe resource state before transition: " + reason)
    phases = []
    passed = True

    def capture(phase):
        set_formats(args, phase)
        p = run([args.rawcap, "30", str(VB2_BUFFERS), args.video, "4", "1"], 20)
        width, height = map(int, phase["resolution"].split("x"))
        ok, values, failure = parse_result(p.stdout, 30, phase["nominal_fps"], width, height)
        receiver = receiver_state(mode["role"])
        cleanup, owners = camera_nodes_idle(
            (args.video, args.sensor_subdev, args.csis_subdev), allowed=(os.getpid(),))
        ok = ok and p.returncode == 0 and cleanup and all(v == 0 for v in receiver.values())
        phases.append({"mode": phase["id"], "mode_select": phase["slot"] + 1,
                       "result": values, "receiver": receiver,
                       "node_cleanup": cleanup, "remaining_owners": sorted(owners - {os.getpid()}),
                       "reason": failure, "output_tail": p.stdout[-500:] if not ok else None})
        return ok

    try:
        passed = capture(mode)
        if passed:
            with selected_mode(args.sensor_subdev, counterpart):
                passed = capture(counterpart)
        if passed:
            passed = capture(mode)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        phases.append({"reason": str(exc)})
        passed = False
    after = snapshot()
    recovered, resource_reason = safe_resources(after, frame_bytes)
    recovered = recovered and cma_recovered(before, after)
    if not recovered and not resource_reason:
        resource_reason = "default CMA pool did not recover"
    passed = passed and recovered and before["boot_id"] == after["boot_id"] and before["artifacts"] == after["artifacts"]
    append(args.evidence, {"mode": mode["id"], "gate": "transitions_30_60", "pass": passed,
                           "identity": before, "after": after, "results": phases,
                           "resource_reason": resource_reason, "matrix_sha256": sha(MATRIX),
                           "tool_sha256": sha(args.rawcap), "mode_select": selected_slot,
                           "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    print(json.dumps({"gate": "transitions_30_60", "pass": passed,
                      "phases": [{"mode": p.get("mode"), "fps": p.get("result", {}).get("steady_fps"),
                                  "reason": p.get("reason")} for p in phases]}))
    return passed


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
    ap.add_argument("--rawcap", required=True, help="tracked camera-rawcap build with distinct-frame output")
    ap.add_argument("--gate", choices=[f"capture_{n}" for n in SHORT] +
                    ["cycles_10", "sustain_60s", "cycles_20", "immediate_restarts_10",
                     "transitions_30_60", "lens_transitions", "sustain_600s"],
                    help="run only this gate")
    ap.add_argument("--revalidate", action="store_true", help="repeat the selected historical gate")
    ap.add_argument("--gate-armed-at-entry", action="store_true",
                    help="parent sequence verified the kernel gate at entry; the read-only parameter latches")
    args = ap.parse_args()
    if args.revalidate and not args.gate:
        ap.error("--revalidate requires --gate")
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
    if args.gate and args.gate not in needed:
        ap.error("selected gate does not apply to mode")
    live = snapshot() if args.run else None
    if args.run and not loaded_modules_match_files(live):
        ap.error("loaded CIS/CSIS build IDs do not match installed modules")
    if args.run and not rawcap_supports_unique_samples(args.rawcap):
        ap.error("RAW capture tool cannot report distinct_first64 samples")
    if args.run and args.mode == "3M3-A06" and not module_hashes_match(live, R7_A06_HASHES):
        ap.error("A06 requires the exact R7 experimental CIS and CSIS artifacts")
    if args.run and not gate_armed(mode) and not args.gate_armed_at_entry:
        ap.error("mode's source-defined kernel gate is not armed")
    done = {r["gate"] for r in records(args.evidence)
            if r.get("mode") == args.mode and r.get("pass") and live and
            same_artifacts(r.get("identity", {}), live) and r.get("gate") in needed}
    reused = set()
    if live and r5_raw_matches(live):
        reused.update(hist.get("raw_gates_claimed", []))
    if live and args.mode == "3M3-A06" and module_hashes_match(live, R7_A06_HASHES):
        reused.update(f"capture_{n}" for n in SHORT)
    done.update(reused)
    missing = [g for g in needed if g not in done]
    if args.gate:
        missing = [args.gate] if args.revalidate or args.gate in missing else []
    print(json.dumps({"mode": args.mode, "role": mode["role"], "historical": hist,
                      "verified_done": sorted(done), "reused_r5": sorted(reused), "missing": missing}, sort_keys=True))
    if not args.run:
        return 0
    if not args.exclusive_handover or os.geteuid() != 0:
        ap.error("device root and --exclusive-handover required")
    if not all((args.video, args.sensor_subdev, args.csis_subdev)):
        ap.error("--video, --sensor-subdev and --csis-subdev required for live run")
    width, height = map(int, mode["resolution"].split("x"))
    ok_resources, why = safe_resources(live, width * height * 2)
    if not ok_resources:
        ap.error("unsafe resource state: " + why)
    # The caller selects exact live nodes. Never stop the provider or arm a
    # kernel gate implicitly; both are explicit guarded maintenance actions.
    for path in (args.video, args.sensor_subdev, args.csis_subdev, args.subfmt, args.vfmt, args.rawcap):
        if not Path(path).exists():
            ap.error("missing device/tool: " + path)
    nodes_ok, node_reason = live_nodes_match(mode["role"], args.video, args.sensor_subdev,
                                             args.csis_subdev)
    if not nodes_ok:
        ap.error(node_reason)
    idle, owners = camera_nodes_idle((args.video, args.sensor_subdev, args.csis_subdev))
    if not idle:
        ap.error("camera nodes still owned: " + repr(sorted(owners)))
    if not missing:
        return 0
    with selected_mode(args.sensor_subdev, mode) as selected_slot:
        return capture_gates(args, mode, missing, width, height, selected_slot)


def capture_gates(args, mode, missing, width, height, selected_slot):
    set_formats(args, mode)
    for gate in missing:
        if gate == "transitions_30_60":
            if not transition_gate(args, mode, selected_slot):
                return 1
            continue
        if gate.startswith("capture_"):
            count, iterations = int(gate.split("_")[1]), 1
        elif gate in ("cycles_10", "cycles_20", "immediate_restarts_10"):
            count, iterations = 8, int(gate.rsplit("_", 1)[1])
        elif gate == "sustain_60s":
            count, iterations = round(mode["nominal_fps"] * 66), 1
        elif gate == "sustain_600s":
            count, iterations = round(mode["nominal_fps"] * 660), 1
        else:
            raise ValueError(f"{gate} requires the guarded mission22-raw-group.py sequence")
        before = snapshot()
        ok_resources, why = safe_resources(before, width * height * 2)
        if not ok_resources:
            sys.exit("unsafe resource state before " + gate + ": " + why)
        passed, summaries = True, []
        last_end_ns = None
        for _ in range(iterations):
            try:
                started_ns = time.monotonic_ns()
                p = run([args.rawcap, str(count), str(VB2_BUFFERS), args.video, "4", "1"], max(15, count / mode["nominal_fps"] * 2 + 10))
                ended_ns = time.monotonic_ns()
                restart_gap_ms = ((started_ns - last_end_ns) / 1e6
                                  if last_end_ns is not None else None)
                last_end_ns = ended_ns
                minimum = 600 if gate == "sustain_600s" else 60 if gate == "sustain_60s" else 0
                ok, values, reason = parse_result(p.stdout, count, mode["nominal_fps"], width, height, minimum)
                ok = ok and p.returncode == 0
                if gate == "immediate_restarts_10" and restart_gap_ms is not None:
                    if restart_gap_ms > 1000:
                        reason = "restart exceeded 1000 ms"
                    ok = ok and restart_gap_ms <= 1000
                try:
                    receiver = receiver_state(mode["role"])
                    ok = ok and all(receiver[key] == 0 for key in receiver)
                except (OSError, ValueError) as e:
                    receiver = {"error": str(e)}
                    ok = False
                cleanup_ok, owners = camera_nodes_idle(
                    (args.video, args.sensor_subdev, args.csis_subdev), allowed=(os.getpid(),))
                ok = ok and cleanup_ok
                summaries.append({"result": values, "reason": reason or ("rawcap rc=" + str(p.returncode) if p.returncode else ""),
                                  "receiver": receiver, "node_cleanup": cleanup_ok,
                                  "remaining_owners": sorted(owners - {os.getpid()}),
                                  "restart_gap_ms": restart_gap_ms,
                                  "output_tail": p.stdout[-600:] if not ok else None})
                if not ok:
                    passed = False
                    break
            except subprocess.TimeoutExpired as e:
                summaries.append({"reason": "rawcap timeout", "output_tail": str(e)[-300:]})
                passed = False
                break
        after = snapshot()
        resources_recovered, resource_reason = safe_resources(after, width * height * 2)
        resources_recovered = resources_recovered and cma_recovered(before, after)
        if not resources_recovered and not resource_reason:
            resource_reason = "default CMA pool did not recover"
        passed &= (before["boot_id"] == after["boot_id"] and
                   before["artifacts"] == after["artifacts"] and resources_recovered)
        record = {"mode": args.mode, "gate": gate, "pass": passed, "identity": before,
                  "after": after, "results": summaries, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                  "resource_reason": resource_reason, "matrix_sha256": sha(MATRIX),
                  "tool_sha256": sha(args.rawcap), "mode_select": selected_slot}
        append(args.evidence, record)
        print(json.dumps({"gate": gate, "pass": passed, "result": summaries[-1]}))
        if not passed:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
