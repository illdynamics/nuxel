#!/usr/bin/env python3
"""Mission 12 ownership safety: link removal while the consumer stays alive,
buffer renegotiation, repeated reconnect generations, then fresh consumer."""
import importlib.util, json, subprocess, time
from pathlib import Path
here = Path("/root/cam-m12-final/qual-final")
spec = importlib.util.spec_from_file_location("q", here / "qualsensor-rel.py")
q = importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
role = "rear_main"
NODE = "org.nuxel.Camera.linktest"
MARKER = "/run/nuxel-camera/linktest.marker"
r = q.SENSORS[role]

def start_pub():
    cal = q.profile_for(role, r)
    argv = [q.RUNTIME, "--switch", role, "--command", q.ISP,
            "1920", "1080", str(cal["black_level"]), str(cal["white_level"]),
            str(cal["red_gain"]), str(cal["green_gain"]), str(cal["blue_gain"]),
            NODE, "0", MARKER, str(r["w"]), str(r["h"]), r["dev"]]
    sub = q.subdev_node(role)
    if sub: argv += ["--ae", "--subdev", sub]
    p = subprocess.Popen(argv, env=q.ENV, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True)
    for _ in range(80):
        if p.poll() is not None: raise RuntimeError("publisher exited")
        o = subprocess.run(["pw-dump"], env=q.ENV, capture_output=True, text=True, timeout=5)
        if NODE in o.stdout: return p
        time.sleep(0.2)
    p.kill(); raise RuntimeError("node missing")

def main():
    out = {"role": role, "node": NODE}
    pub = start_pub()
    try:
        n = subprocess.run([str(here / "native-reconnect"), NODE, "3"],
                           env=q.ENV, capture_output=True, text=True, timeout=60)
        out["native_reconnect_rc"] = n.returncode
        out["native_reconnect_stderr"] = n.stderr[-800:]
        try:
            out["native_reconnect"] = json.loads(n.stdout)
        except Exception:
            out["native_reconnect"] = {"parse_error": n.stdout[-400:]}
        gens = out["native_reconnect"].get("per_generation", [])
        out["all_generations_delivered"] = bool(gens) and all(
            g.get("frames", 0) >= 20 and g.get("invalid", 0) == 0
            and g.get("duplicates", 0) == 0 for g in gens)
        # fresh GStreamer consumer after the link-removal/renegotiation churn
        g = subprocess.run(["python3", str(here / "gst-count.py"), "10", NODE, "30"],
                           env=q.ENV, capture_output=True, text=True, timeout=25)
        stats = {}
        for line in g.stdout.splitlines():
            if line.strip().startswith("{"):
                stats = json.loads(line)
        out["fresh_gst"] = stats
        out["fresh_gst_ok"] = bool(g.returncode == 0
            and stats.get("buffers", 0) >= 10 * 30 * 0.98
            and stats.get("invalid_pts", 0) == 0 and stats.get("dup_pts", 0) == 0)
        out["publisher_alive"] = pub.poll() is None
        out["ok"] = bool(out["all_generations_delivered"] and out["fresh_gst_ok"]
                         and out["publisher_alive"])
    finally:
        q._kill_worker(MARKER)
        try: o, e = pub.communicate(timeout=8)
        except Exception: pub.kill(); o, e = pub.communicate()
        out["isp_stats"] = next((ln for ln in e.splitlines() if ln.startswith("isp:")), "")
        out["publisher_rc"] = pub.returncode
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
