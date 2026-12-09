#!/usr/bin/env python3
"""Bind a pinned GFXBench descriptor to an existing native package/launcher."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

def main():
    case = next(c for c in json.loads(Path(__file__).with_name("pengubench-plan.json").read_text()) if c["id"] == sys.argv[1])
    cfg=case["config"]
    upstream=cfg["upstream"]
    package=Path(os.environ["PENGUBENCH_GFX_PACKAGE"]).resolve(strict=True)
    launcher=Path(os.environ["PENGUBENCH_GFX_LAUNCHER"]).resolve(strict=True)
    out=Path(os.environ["PENGUBENCH_RUN_DIR"]).resolve()
    exe=package/"bin/testfw_app"
    descriptor=package/"config"/(upstream["id"]+".json")
    raw=descriptor.read_bytes()
    blob=hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()
    if blob!=upstream["sha"]:
        raise RuntimeError("Descriptor differs from pinned upstream; review before execution")
    if not exe.is_file() or not os.access(exe,os.X_OK):
        raise RuntimeError("Native benchmark executable missing")
    if cfg["mode"]=="offscreen":
        backend="eglpb"
        w,h=upstream["width"],upstream["height"]
    else:
        backend=os.environ["PENGUBENCH_GFX_ONSCREEN_BACKEND"]
        if backend not in ("glfw","egl"):
            raise RuntimeError("Need verified production Wayland-compatible onscreen backend")
        w,h=map(int,os.environ["PENGUBENCH_GFX_ONSCREEN_SIZE"].split("x"))
        if min(w,h)<1: raise RuntimeError("Invalid surface size")
    resultdir=out/"official"
    resultdir.mkdir()
    cmd=[str(launcher),str(exe),"-b",str(package),"--gfx",backend,"--gl_api","gles",
         "-w",str(w),"-h",str(h),"-t",upstream["id"],"--resultdir",str(resultdir)]
    (out/"gfx-invocation.json").write_text(json.dumps({"argv":cmd,"descriptor_sha":blob,"upstream":upstream},indent=2)+"\n")
    subprocess.run(cmd,cwd=package,check=True)
    result=json.loads((resultdir/(upstream["id"]+".json")).read_text())
    rows=[r for r in result["results"] if r.get("test_id")==upstream["id"]]
    if len(rows)!=1 or rows[0].get("status")!="OK":
        raise RuntimeError("Missing or failed upstream result")
    g=rows[0]["gfx_result"]
    print("CANDIDATE:",json.dumps(g))
    # Final renderer, frame counts, correct effective dimensions, shader output,
    # actual loaded libraries and thermal review remain mandatory.
if __name__=="__main__":
    main()
