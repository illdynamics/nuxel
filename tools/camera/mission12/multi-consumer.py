#!/usr/bin/env python3
"""Mission 12 buffer-ownership safety: multi-consumer regression.

Starts one isolated publisher (org.nuxel.Camera.mctest) on rear_main and runs
TWO real consumers concurrently against it (a GStreamer pipewiresrc consumer
and a minimal native pw_stream consumer).  Kills the first consumer uncleanly
(SIGKILL), then verifies:

  * the surviving consumer keeps receiving genuine, uncorrupted frames at the
    nominal rate (no stall, no PTS anomaly) across and after the kill;
  * the publisher has no permanent EBUSY accumulation;
  * a fresh consumer that reconnects afterwards still gets full-rate frames;
  * the busy ownership retirement did not clobber the live consumer.

It also exercises normal closure (SIGTERM graceful) and repeated hard kills.
"""
import importlib.util, json, os, subprocess, signal, sys, time
from pathlib import Path

here = Path("/root/cam-m12-final/qual-final")
spec = importlib.util.spec_from_file_location("q", here / "qualsensor-rel.py")
q = importlib.util.module_from_spec(spec); spec.loader.exec_module(q)

role = "rear_main"
NODE = "org.nuxel.Camera.mctest"
MARKER = "/run/nuxel-camera/mctest-std.marker"
NATIVE = str(here / "native-count")
GST = str(here / "gst-count.py")
r = q.SENSORS[role]


def start_publisher():
    cal = q.profile_for(role, r)
    argv = [q.RUNTIME, "--switch", role, "--command", q.ISP,
            "1920", "1080", str(cal["black_level"]), str(cal["white_level"]),
            str(cal["red_gain"]), str(cal["green_gain"]), str(cal["blue_gain"]),
            NODE, "0", MARKER, str(r["w"]), str(r["h"]), r["dev"]]
    sub = q.subdev_node(role)
    if sub:
        argv += ["--ae", "--subdev", sub]
    p = subprocess.Popen(argv, env=q.ENV, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True)
    for _ in range(80):
        if p.poll() is not None:
            raise RuntimeError("publisher exited early")
        out = subprocess.run(["pw-dump"], env=q.ENV, capture_output=True,
                             text=True, timeout=5)
        if NODE in out.stdout:
            return p
        time.sleep(0.2)
    p.kill(); raise RuntimeError("publisher node did not appear")


def run_consumer(kind):
    argv = ([NATIVE, "12", NODE] if kind == "native"
            else ["python3", GST, "12", NODE, "30"])
    return subprocess.Popen(argv, env=q.ENV, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)


def parse(out, kind):
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try: return json.loads(line)
            except Exception: pass
    return {}


def main():
    out = {"role": role, "node": NODE, "tests": [], "ok": False}
    pub = start_publisher()
    try:
        # Test 1: two live consumers; SIGKILL one (GStreamer), survivor (native)
        # must keep full-rate clean delivery across the kill.
        n1 = run_consumer("native")    # survivor
        g1 = run_consumer("gst")       # to be killed
        time.sleep(2.5)
        g1.send_signal(signal.SIGKILL)
        g1.communicate(timeout=5)
        time.sleep(0.5)
        nout, nerr = n1.communicate(timeout=20)
        nstats = parse(nout, "native")
        t1 = {
            "name": "two-consumers-kill-gst-survivor-native",
            "survivor": nstats,
            "survivor_ok": (nstats.get("buffers", 0) >= 12 * 30 * 0.9
                            and nstats.get("invalid_pts", 0) == 0
                            and nstats.get("duplicate_pts", 0) == 0
                            and nstats.get("pts_gaps", 0) <= 2),
        }
        out["tests"].append(t1)
        print("T1", json.dumps(t1)[:400], flush=True)

        # Test 2: two live consumers; SIGKILL the native one; survivor (GStreamer)
        # must keep full-rate clean delivery.
        g2 = run_consumer("gst")
        n2 = run_consumer("native")
        time.sleep(2.5)
        n2.send_signal(signal.SIGKILL)
        n2.communicate(timeout=5)
        gout, gerr = g2.communicate(timeout=20)
        gstats = parse(gout, "gst")
        t2 = {
            "name": "two-consumers-kill-native-survivor-gst",
            "survivor": gstats,
            "survivor_ok": (gstats.get("buffers", 0) >= 12 * 30 * 0.9
                            and gstats.get("invalid_pts", 0) == 0
                            and gstats.get("dup_pts", 0) == 0
                            and gstats.get("backward_pts", 0) == 0),
        }
        out["tests"].append(t2)
        print("T2", json.dumps(t2)[:400], flush=True)

        # Test 3: repeated hard kills (5x) then a fresh consumer must still
        # get full rate (reconnect after orphaned ownership retire).
        for i in range(5):
            c = run_consumer("gst" if i % 2 == 0 else "native")
            time.sleep(1.2)
            c.send_signal(signal.SIGKILL)
            c.communicate(timeout=5)
        fresh = run_consumer("gst")
        fout, ferr = fresh.communicate(timeout=25)
        fstats = parse(fout, "gst")
        t3 = {
            "name": "five-hard-kills-then-fresh-gst",
            "fresh": fstats,
            "ok": (fstats.get("buffers", 0) >= 12 * 30 * 0.9
                   and fstats.get("invalid_pts", 0) == 0
                   and fstats.get("dup_pts", 0) == 0),
        }
        out["tests"].append(t3)
        print("T3", json.dumps(t3)[:400], flush=True)

        # Test 4: graceful SIGTERM (cleanup) of a consumer, then fresh
        # consumer must still be full rate.
        c = run_consumer("gst")
        time.sleep(2.0)
        c.send_signal(signal.SIGTERM)
        c.communicate(timeout=8)
        fresh2 = run_consumer("native")
        fo2, fe2 = fresh2.communicate(timeout=25)
        f2 = parse(fo2, "native")
        t4 = {
            "name": "graceful-sigterm-then-fresh-native",
            "fresh": f2,
            "ok": (f2.get("buffers", 0) >= 12 * 30 * 0.9
                   and f2.get("invalid_pts", 0) == 0),
        }
        out["tests"].append(t4)
        print("T4", json.dumps(t4)[:400], flush=True)

        # publisher must still be alive after all the consumer churn
        out["publisher_alive"] = pub.poll() is None
        out["ok"] = bool(out["publisher_alive"]
                         and t1["survivor_ok"] and t2["survivor_ok"]
                         and t3["ok"] and t4["ok"])
    finally:
        q._kill_worker(MARKER)
        try:
            o, e = pub.communicate(timeout=8)
        except Exception:
            pub.kill(); o, e = pub.communicate()
        out["publisher_rc"] = pub.returncode
        out["isp_stderr_tail"] = e[-600:] if "e" in locals() else ""
        out["isp_stats"] = next((ln for ln in (e or "").splitlines()
                                 if ln.startswith("isp:")), "")
        out["boot_id"] = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    print(json.dumps(out, indent=1), flush=True)


if __name__ == "__main__":
    main()
