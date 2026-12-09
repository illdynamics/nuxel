#!/usr/bin/env python3
"""PenguBench candidate runner. Exit success never implies qualification."""
import argparse
import fcntl
import hashlib
import math
import json
import os
import pathlib
import platform
import re
import shutil
import signal
import statistics
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
PLAN = HERE / "pengubench-plan.json"
BUILD = re.compile(r"^(ninja(-build)?|g?make|cmake|cc1(plus)?|clang(\+\+)?(-[0-9]+)?|gcc(-[0-9]+)?|g\+\+(-[0-9]+)?|rustc|ld(\.lld)?|lto1)$")

def read(p):
    try:
        return pathlib.Path(p).read_text(errors="replace").strip().replace("\x00", "")
    except OSError:
        return None

def write(p, data):
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    tmp.replace(p)

def busy():
    return any(BUILD.fullmatch(read(p) or "") for p in pathlib.Path("/proc").glob("[0-9]*/comm"))

def temp():
    for z in pathlib.Path("/sys/class/thermal").glob("thermal_zone*"):
        if (read(z / "type") or "").upper() == "G3D":
            return int(read(z / "temp"))
    raise RuntimeError("G3D thermal sensor unavailable")

def identity():
    return {"model":read("/proc/device-tree/model"), "kernel":platform.release(),
            "boot":read("/proc/sys/kernel/random/boot_id"),
            "version":read("/usr/share/nuxel/VERSION")}

def guard():
    ident = identity()
    model = (ident["model"] or "").lower()
    if platform.machine() != "aarch64" or "beyond2lte" not in model or "exynos9820" not in model:
        raise RuntimeError("Not verified target S10+")
    if not pathlib.Path("/dev/mali0").exists() or busy():
        raise RuntimeError("Mali unavailable or compilation active")
    for k in ("LIBGL_ALWAYS_SOFTWARE","GALLIUM_DRIVER","MESA_GL_VERSION_OVERRIDE","MESA_GLES_VERSION_OVERRIDE","WAYLAND_DEBUG","LD_PRELOAD"):
        if os.environ.get(k):
            raise RuntimeError("Review inherited override: " + k)

def cool(limit, wait):
    end = time.monotonic() + wait
    while temp() > limit:
        if time.monotonic() >= end:
            raise RuntimeError("Cooldown timeout; no timed run started")
        time.sleep(3)

def stop(proc):
    if proc.poll() is None:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()

def measure(case, argv, directory, args):
    guard()
    cool(args.start_temp, args.cool_timeout)
    directory.mkdir(parents=True, exist_ok=False)
    meta = {"id":case["id"], "argv":argv, "identity":identity(), "started":time.time(),
            "state":"interrupted", "config":case["config"]}
    write(directory/"run.json",meta)
    proc = sampler = None
    with (directory/"stdout.log").open("w") as log, (directory/"sampler.log").open("w") as slog:
        try:
            sampler = subprocess.Popen([sys.executable,str(HERE/"nuxel-sys-sample.py"),
                "--seconds",str(case["timeout"]+20),"--interval","2","--out",str(directory/"telemetry.csv")],
                stdout=slog,stderr=subprocess.STDOUT,start_new_session=True)
            env = os.environ.copy()
            env["PENGUBENCH_RUN_DIR"] = str(directory)
            proc = subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
            start = time.monotonic()
            while proc.poll() is None:
                if busy():
                    raise RuntimeError("Concurrent compilation")
                if temp() >= args.stop_temp:
                    raise RuntimeError("Configured GPU thermal stop")
                if sampler.poll() is not None:
                    raise RuntimeError("Telemetry sampler stopped early")
                if time.monotonic()-start >= case["timeout"]:
                    raise RuntimeError("Benchmark timeout")
                time.sleep(1)
            meta["state"] = "candidate" if proc.returncode == 0 else "failed"
            meta["exit"] = proc.returncode
        except BaseException as e:
            meta["state"] = "interrupted" if isinstance(e,(KeyboardInterrupt,SystemExit)) else "failed"
            meta["error"] = str(e)
            raise
        finally:
            for p in (proc,sampler):
                if p is not None:
                    stop(p)
            meta["ended"] = time.time()
            write(directory/"run.json",meta)
    return meta["state"]

def summary(root):
    rows = []
    for p in sorted(root.glob("*/*/run.json")):
        m = json.loads(p.read_text())
        rows.append({"directory":str(p.parent.relative_to(root)),"id":m["id"],"state":m["state"],"exit":m.get("exit"),"error":m.get("error")})
    write(root/"attempts.json",rows)
    return rows

def stats(values):
    if len(values)<2 or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in values):
        raise ValueError("Need at least two finite positive reviewed values")
    mean=statistics.mean(values)
    sd=statistics.stdev(values)
    return {"n":len(values),"min":min(values),"max":max(values),"median":statistics.median(values),"mean":mean,"sample_sd":sd,"cv_pct":100*sd/mean}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("list","run","summary"))
    p.add_argument("--root",type=pathlib.Path)
    p.add_argument("--config",type=pathlib.Path,help="JSON object mapping case IDs to reviewed argv arrays")
    p.add_argument("--case",action="append",default=[])
    p.add_argument("--execute",action="store_true",help="Explicit device execution authorization")
    p.add_argument("--source",help="Exact deployed source/component identity receipt hash")
    p.add_argument("--lock",type=pathlib.Path,default=pathlib.Path("/work/pengubench-device.lock"))
    p.add_argument("--start-temp",type=int,default=47000)
    p.add_argument("--stop-temp",type=int,help="Required conservative stop threshold in millidegrees; verify device policy")
    p.add_argument("--cool-timeout",type=int,default=600)
    a=p.parse_args()
    cases=json.loads(PLAN.read_text())
    ids={c["id"] for c in cases}
    if set(a.case)-ids: p.error("Unknown case")
    selected=[c for c in cases if not a.case or c["id"] in a.case]
    cfg=json.loads(a.config.read_text()) if a.config else {}
    if not isinstance(cfg,dict) or set(cfg)-ids or any(not isinstance(v,list) or not v or any(not isinstance(x,str) or not x for x in v) for v in cfg.values()):
        p.error("Invalid adapter config")
    def resolve(c):
        argv=cfg.get(c["id"],c["command"])
        if argv and argv[0]=="@gfx":
            return [sys.executable,str(HERE/"pengubench-gfx.py"),argv[1]]
        return argv
    if a.action=="list" or (a.action=="run" and not a.execute):
        for c in selected:
            print(c["id"],c["runs"],"measured",resolve(c) or "ADAPTER REQUIRED")
        return
    if not a.root: p.error("--root required")
    root=a.root.resolve()
    if a.action=="summary":
        print(json.dumps(summary(root),indent=2)); return
    if not a.source or a.stop_temp is None or not 0<a.start_temp<a.stop_temp<=85000:
        p.error("Require source receipt and reviewed conservative thermal thresholds")
    guard()
    root.mkdir(parents=True,exist_ok=True)
    with a.lock.open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        manifest={"identity":identity(),"source":a.source,"plan_sha256":hashlib.sha256(PLAN.read_bytes()).hexdigest(),
                  "adapters":cfg,"gfx_env":{k:os.environ.get(k) for k in ("PENGUBENCH_GFX_PACKAGE","PENGUBENCH_GFX_LAUNCHER","PENGUBENCH_GFX_ONSCREEN_BACKEND","PENGUBENCH_GFX_ONSCREEN_SIZE","WAYLAND_DISPLAY","EGL_PLATFORM","MESA_KBASE_NODE")},"start_temp":a.start_temp,"stop_temp":a.stop_temp}
        mp=root/"campaign.json"
        if mp.exists() and json.loads(mp.read_text())!=manifest:
            raise RuntimeError("Campaign identity changed; use a new root")
        if not mp.exists(): write(mp,manifest)
        pending=[]
        for c in selected:
            argv=resolve(c)
            if c["kind"]=="gfxbench" and c["id"] not in cfg and (not os.environ.get("PENGUBENCH_GFX_PACKAGE") or not os.environ.get("PENGUBENCH_GFX_LAUNCHER") or (c["config"]["mode"]=="onscreen" and (not os.environ.get("PENGUBENCH_GFX_ONSCREEN_BACKEND") or not os.environ.get("PENGUBENCH_GFX_ONSCREEN_SIZE")))):
                argv=None
            if not argv or not shutil.which(argv[0]):
                pending.append(c["id"])
                write(root/"pending.json",pending)
                print(c["id"],"PENDING: missing reviewed adapter/executable",flush=True); continue
            base=root/c["id"]
            base.mkdir(exist_ok=True)
            for phase,count in (("warmup",c["warmup"]),("measured",c["runs"])):
                for i in range(1,count+1):
                    prefix=f"{phase}-{i:02d}-"
                    prior=list(base.glob(prefix+"*/run.json"))
                    if any(json.loads(f.read_text())["state"]=="candidate" for f in prior):
                        continue
                    d=base/(prefix+str(time.time_ns()))
                    try:
                        state=measure(c,argv,d,a)
                    finally:
                        summary(root)
                    if state!="candidate":
                        print(c["id"],"FAILED; review before resuming",flush=True)
                        break
                else:
                    continue
                break
        write(root/"pending.json",pending)
        print("Candidate execution only; review all attempts and missing adapters before release.")
        summary(root)

if __name__=="__main__":
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(143))
    main()
