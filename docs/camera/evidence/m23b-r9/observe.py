"""Collect one read-only handset observation. No media or new camera stream.

Compare multiple samples with the visible app and the STREAMOFF log. The
provider retains its last frame marker at idle. A marker alone proves neither
freshness nor delivery to a consumer.
"""
import datetime
import json
import os
from pathlib import Path
import subprocess
import time


ROOT = Path("/run/nuxel-camera")
SOURCE = "org.nuxel.Camera.main"


def read(name):
    try:
        return json.loads((ROOT / (name + ".json")).read_bytes())
    except FileNotFoundError:
        return {}


def sample():
    role, owner = read("role-switch"), read("owner")
    graph = json.loads(subprocess.check_output(
        ["pw-dump"], timeout=5,
        env=dict(os.environ, XDG_RUNTIME_DIR="/run/nuxel-wayland",
                 PIPEWIRE_RUNTIME_DIR="/run/nuxel-wayland")))
    nodes = {obj["id"]: obj["info"]["props"] for obj in graph
             if obj["type"] == "PipeWire:Interface:Node"}
    sources = {i: p["object.serial"] for i, p in nodes.items()
               if p.get("node.name") == SOURCE}
    peers = []
    for obj in graph:
        if obj["type"] != "PipeWire:Interface:Link":
            continue
        link = obj["info"]
        source = sources.get(link["output-node-id"])
        if source is not None:
            peer = nodes[link["input-node-id"]]
            peers.append([source, peer.get("node.name"), peer["object.serial"], link["state"]])
    model = subprocess.check_output(
        ["journalctl", "-k", "--no-pager", "-o", "cat", "-n1", "-g", "s5k-cis .*model 0x"],
        text=True, timeout=5).strip()
    csis = sorted(Path("/sys/bus/platform/devices").glob("*.camera-csis/power/runtime_status"))
    statuses = [path.read_text().strip() for path in csis]
    frame = read("provider-verified")
    now = time.monotonic_ns()
    if read("role-switch") != role or read("owner") != owner:
        raise SystemExit("Camera owner or role changed during observation")
    return {
        "time": datetime.datetime.now().astimezone().isoformat(timespec="milliseconds"),
        "boot": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        "role": role.get("role"), "generation": role.get("runtime_generation"),
        "sensor": owner.get("sensor"), "owner_pid": owner.get("pid"),
        "serial": role.get("node_serial"), "source_serials": list(sources.values()),
        "last_kernel_model": model, "peers": peers, "csis": statuses,
        "marker_node": frame.get("node"), "verified": frame.get("verified"),
        "seq": frame.get("seq"), "digest": frame.get("sha256"),
        "marker_age_ms": round((now - frame["monotonic_ns"]) / 1e6) if frame else None,
    }


if __name__ == "__main__":
    print(json.dumps(sample()))
