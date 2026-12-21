#!/usr/bin/env python3
"""Per-sensor Mission 12 qualification: preview endurance (>=60s) and 10
start/stop cycles, measured at a genuine PipeWire consumer (pipecount.py).

For each sensor: acquire the runtime switch lease, run nuxel-isp for the
sensor mode (calibrated), consume org.nuxel.Camera.main via pipecount for
<seconds>, then release the lease.  Emits JSON per sensor.
"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

SENSORS = {
    "rear_main": {"sensor": "S5K2L4", "dev": "/dev/video0", "sub": "s5k2l4",
                  "w": 2016, "h": 1512, "fps": 30, "rotate": "clockwise", "mirror": False},
    "rear_wide": {"sensor": "S5K3P9", "dev": "/dev/video1", "sub": "s5k3p9",
                  "w": 2304, "h": 1728, "fps": 60, "rotate": "clockwise", "mirror": False},
    "rear_tele": {"sensor": "S5K3M3", "dev": "/dev/video2", "sub": "s5k3m3",
                  "w": 2016, "h": 1512, "fps": 30, "rotate": "clockwise", "mirror": False},
    "front_main": {"sensor": "S5K3J1", "dev": "/dev/video2", "sub": "s5k3j1",
                   "w": 1824, "h": 1368, "fps": 30, "rotate": "counterclockwise", "mirror": True},
    "front_aux": {"sensor": "S5K4HA", "dev": "/dev/video3", "sub": "s5k4ha",
                  "w": 3104, "h": 2326, "fps": 24, "rotate": "counterclockwise", "mirror": True},
}
RUNTIME = "/usr/lib/nuxel/nuxel-camera-runtime"
ISP = os.environ.get("NUXEL_ISP", "/usr/libexec/nuxel/nuxel-isp")
PIPECOUNT = str(Path(__file__).with_name("gst-count.py"))
NATIVE_COUNT = os.environ.get("NUXEL_NATIVE_COUNT")
ENV = dict(os.environ, XDG_RUNTIME_DIR="/run/nuxel-wayland",
           PIPEWIRE_RUNTIME_DIR="/run/nuxel-wayland",
           PULSE_SERVER="unix:/run/nuxel-wayland/pulse/native")


def subdev_node(role):
    name = SENSORS[role]["sub"]
    for node in sorted(os.listdir("/sys/class/video4linux")):
        if not node.startswith("v4l-subdev"):
            continue
        try:
            n = open("/sys/class/video4linux/%s/name" % node).read().strip()
        except OSError:
            continue
        if n.startswith(name + " "):
            return "/dev/" + node
    return None


def _kill_worker(marker):
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            argv = (proc / "cmdline").read_bytes().split(b"\x00")
        except OSError:
            continue
        # A wrapper may exec the installed engine, changing argv[0].  Keep the
        # unique lease marker as the guard so cleanup reaches that child.
        if argv and argv[0] in (os.fsencode(ISP), b"/usr/libexec/nuxel/nuxel-isp") and os.fsencode(marker) in argv:
            try:
                os.kill(int(proc.name), 15)
            except OSError:
                pass


def run_preview(role, spec, seconds, marker):
    dev = spec["dev"]; w = spec["w"]; h = spec["h"]; fps = spec["fps"]
    argv = [RUNTIME, "--switch", role, "--command", ISP,
            "1920", "1080", "64", "1023", "1.0", "1.0", "1.0",
            "org.nuxel.Camera.main", "0", marker, str(w), str(h), dev]
    sub = subdev_node(role)
    if sub:
        argv += ["--ae", "--subdev", sub]
    if fps > 30:
        argv += ["--src-fps", str(fps)]
    isp = subprocess.Popen(argv, env=ENV, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, text=True)
    deadline = time.monotonic() + 8
    node_ready = False
    while time.monotonic() < deadline:
        if isp.poll() is not None:
            break
        r = subprocess.run(["pw-dump"], env=ENV, capture_output=True, text=True, timeout=5)
        if "org.nuxel.Camera.main" in r.stdout:
            node_ready = True
            break
        time.sleep(0.2)
    if not node_ready:
        _kill_worker(marker)
        try:
            out, err = isp.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            isp.kill(); out, err = "", ""
        return {"role": role, "ok": False, "error": "pipewire node missing", "isp_err": err[-500:]}
    try:
        cons = subprocess.run(([NATIVE_COUNT, str(seconds)] if NATIVE_COUNT else ["python3", PIPECOUNT, str(seconds)]),
                              env=ENV, capture_output=True, text=True, timeout=seconds + 15)
    except subprocess.TimeoutExpired:
        cons = subprocess.CompletedProcess([], 124, "", "consumer timed out")
    finally:
        _kill_worker(marker)
        try:
            out, err = isp.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            isp.terminate()
            try:
                out, err = isp.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                isp.kill()
                out, err = isp.communicate(timeout=5)
    stats = {}
    for line in cons.stdout.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try: stats = json.loads(line)
            except Exception: pass
    isp_stats = ""
    for line in err.splitlines():
        if line.startswith("isp:"):
            isp_stats = line
    # The harness deliberately ends the persistent publisher with SIGTERM.
    # Its -15 exit status is expected after a successful measured interval.
    return {"role": role, "ok": bool(isp.returncode in (0, -15) and stats.get("buffers", 0) >= seconds * min(fps, 30) * 0.98 and stats.get("invalid_pts", 0) == 0 and stats.get("duplicate_pts", stats.get("dup_pts", 0)) == 0),
            "consumer": stats, "isp": isp_stats, "rc": isp.returncode, "isp_stderr": err, "consumer_stderr": cons.stderr}


def checkpoint(path, state):
    """Persist completed intervals even if the agent or later interval dies."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix="." + path.name + "-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(state, stream, indent=1)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main():
    args = sys.argv[1:]
    if args and args[0].replace(".", "", 1).isdigit():
        role, rest = None, args
    else:
        role, rest = (args[0] if args else None), args[1:]
    seconds = float(rest[0]) if len(rest) > 0 else 60.0
    cycles = int(rest[1]) if len(rest) > 1 else 0
    roles = list(SENSORS) if (role is None or role == "all") else [role]
    output = Path(os.environ.get("NUXEL_QUAL_OUTPUT", "qualsensor-%s.json" % (role or "all")))
    # An explicit output path must be new: never replace evidence from a prior run.
    if "NUXEL_QUAL_OUTPUT" in os.environ and output.exists():
        raise FileExistsError(str(output))
    out = {"results": [], "cycles": [], "complete": False,
           "requested_roles": roles, "requested_seconds": seconds,
           "requested_cycles": cycles,
           "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip()}
    checkpoint(output, out)
    for r in roles:
        spec = SENSORS[r]
        marker = "/run/nuxel-camera/qual-%s.marker" % r
        res = run_preview(r, spec, seconds, marker)
        out["results"].append(res)
        checkpoint(output, out)
        print(json.dumps({"sensor": r, "consumer": res.get("consumer", {}), "isp": res.get("isp")}, sort_keys=True), flush=True)
        if cycles:
            for i in range(cycles):
                res = run_preview(r, spec, float(os.environ.get("NUXEL_CYCLE_SECONDS", "3.0")), marker)
                out["cycles"].append({"sensor": r, "cycle": i, "ok": res["ok"], "buffers": res.get("consumer", {}).get("buffers", 0), "result": res})
                checkpoint(output, out)
                print(json.dumps({"cycle": i, "sensor": r, "ok": res["ok"],
                                  "buffers": res.get("consumer", {}).get("buffers", 0),
                                  "error": res.get("error"), "rc": res.get("rc")}), flush=True)
    out["complete"] = True  # Completed execution, not a PASS verdict.
    checkpoint(output, out)
    print("DONE")


if __name__ == "__main__":
    main()
