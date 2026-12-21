#!/usr/bin/env python3
"""Final native publisher consumer-disconnect/reconnect regression."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import time

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("qualification", here / "qualsensor-rel.py")
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)


def main():
    role = "rear_main"
    node_name = os.environ.get("NUXEL_RECONNECT_NODE", "org.nuxel.Camera.main")
    s = q.SENSORS[role]
    cal = q.profile_for(role, s)
    marker = "/run/nuxel-camera/reconnect-final.marker"
    argv = [q.RUNTIME, "--switch", role, "--command", q.ISP,
            "1920", "1080", str(cal["black_level"]), str(cal["white_level"]),
            str(cal["red_gain"]), str(cal["green_gain"]), str(cal["blue_gain"]),
            node_name, "0", marker, str(s["w"]), str(s["h"]), s["dev"],
            "--ae", "--subdev", q.subdev_node(role)]
    isp = subprocess.Popen(argv, env=q.ENV, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, text=True)
    killed = []
    native = os.environ.get("NUXEL_RECONNECT_NATIVE")
    def consumer_argv(duration):
        return ([native, str(duration), node_name] if native else
                ["python3", str(here / "gst-count.py"), str(duration), node_name, "30"])
    try:
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if isp.poll() is not None:
                raise RuntimeError("publisher exited before node appeared")
            dump = subprocess.run(["pw-dump"], env=q.ENV, capture_output=True, text=True, timeout=5)
            if node_name in dump.stdout:
                break
            time.sleep(0.2)
        else:
            raise RuntimeError("PipeWire camera node missing")
        for i in range(int(os.environ.get("NUXEL_RECONNECT_KILLS", "3"))):
            consumer = subprocess.Popen(consumer_argv(30), env=q.ENV,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            time.sleep(3)
            consumer.terminate()
            consumer.communicate(timeout=5)
            killed.append({"iteration": i, "consumer_rc": consumer.returncode,
                           "publisher_alive": isp.poll() is None})
            if isp.poll() is not None:
                raise RuntimeError("publisher exited after consumer disconnect")
        final = subprocess.run(consumer_argv(10), env=q.ENV,
            capture_output=True, text=True, timeout=25)
        stats = next((json.loads(line) for line in final.stdout.splitlines()
                      if line.startswith("{")), {})
        print(json.dumps({"node_name": node_name, "killed": killed, "reconnected": stats,
                          "consumer_rc": final.returncode,
                          "consumer_stderr": final.stderr[-500:],
                          "publisher_alive": isp.poll() is None}, sort_keys=True), flush=True)
        assert final.returncode == 0 and stats.get("buffers", 0) > 0
        assert stats.get("fps", stats.get("delivered_fps_wall", 0)) >= 29.4
        assert stats.get("invalid_pts", 0) == stats.get("dup_pts", 0) == stats.get("backward_pts", 0) == 0
    finally:
        q._kill_worker(marker)
        try:
            _, stderr = isp.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            isp.terminate()
            _, stderr = isp.communicate(timeout=5)
        print(json.dumps({"publisher_rc": isp.returncode,
                          "publisher_stderr": stderr[-2000:]}, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
