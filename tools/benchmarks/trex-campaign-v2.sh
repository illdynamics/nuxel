#!/bin/bash
# Nuxel T-Rex 1080p Offscreen — qualified campaign harness (v2).
# Runs the pinned gl_trex_off descriptor through the production Wayland session
# (Panfrost + kbase WSI) exactly like the earlier measured runs, but writes a
# unique per-campaign root and captures full per-run telemetry (thermal zones,
# GPU clock/residency, CPU clocks, battery, memory, process renderer).
#
# Workload is UNCHANGED: fps_limit=-1, screenmode=1, fsaa=0, play_time=56000.
# Usage: TREX_RUNDIR=/abs/dir trex-campaign-v2.sh {warmup|measured|sustain} N [cooldown_c]
set -euo pipefail
ROOT=/work/bench20261208
PKG=$ROOT/src/gfxbench/tfw-pkg
RUNDIR=${TREX_RUNDIR:-$ROOT/run/trex-campaign-$(date +%Y%m%d-%H%M%S)}
PHASE=$1
N=$2
COOL_C=${3:-47000}      # start-temperature floor (milli-C) between measured runs
CMD_FILE=$ROOT/run/gfx.sh

mkdir -p "$RUNDIR"; chown nuxel:nuxel "$RUNDIR"

g3d_temp() { local t; for z in /sys/class/thermal/thermal_zone*; do t=$(cat "$z/type" 2>/dev/null); if [ "$t" = G3D ]; then cat "$z/temp"; return 0; fi; done; return 0; }
gpu_freq() { cat /sys/class/misc/mali0/device/clock 2>/dev/null || echo NA; }
gpu_resid() { cat /sys/class/misc/mali0/device/time_in_state 2>/dev/null | paste -sd',' - || echo NA; }

snap() {  # full single-line JSON hardware snapshot
  python3 - "$1" <<'PY'
import json,sys,time
def rd(p):
    try: return open(p).read().strip()
    except OSError: return ""
th={}
for z in sorted(__import__("glob").glob("/sys/class/thermal/thermal_zone*")):
    t=rd(z+"/type"); th[t]=rd(z+"/temp") if t else ""
cpu={}
for c in ("cpu0","cpu4","cpu6"):
    cpu[c]=rd(f"/sys/devices/system/cpu/{c}/cpufreq/scaling_cur_freq")
gpu={"clock":rd("/sys/class/misc/mali0/device/clock"),
     "utilization":rd("/sys/class/misc/mali0/device/utilization"),
     "power_state":rd("/sys/class/misc/mali0/device/power_state"),
     "residency":rd("/sys/class/misc/mali0/device/time_in_state")}
bat={"capacity":rd("/sys/class/power_supply/battery/capacity"),
     "status":rd("/sys/class/power_supply/battery/status"),
     "current_now":rd("/sys/class/power_supply/battery/current_now")}
mem={}
try:
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable:"): mem["available_kb"]=l.split()[1]
except OSError: pass
load=rd("/proc/loadavg")
print(json.dumps({"t":time.time(),"tag":sys.argv[1],"thermal_C":th,"cpu_khz":cpu,"gpu":gpu,
                  "battery":bat,"mem":mem,"loadavg":load}))
PY
}
cpu_util() {  # instantaneous busy% over ~2s
  read -r _ u n s i w irq sirq st g gn < /proc/stat; local t1=$((u+n+s+i+w+irq+sirq+st)) i1=$((i+w))
  sleep 2
  read -r _ u n s i w irq sirq st g gn < /proc/stat; local t2=$((u+n+s+i+w+irq+sirq+st)) i2=$((i+w))
  awk -v a="$t1" -v b="$i1" -v c="$t2" -v d="$i2" 'BEGIN{printf "%.1f",100*(1-(d-b)/(c-a))}'
}

for i in $(seq 1 "$N"); do
  d=$(printf '%s-%02d' "$PHASE" "$i")
  out="$RUNDIR/$d"; mkdir -p "$out"; chown -R nuxel:nuxel "$out"
  util0=$(cpu_util)
  t0=$(date +%s); g3d0=$(g3d_temp)
  snap pre > "$out/before.json"
  : > "$out/telemetry.jsonl"; chown nuxel:nuxel "$out/telemetry.jsonl"
  ( while :; do snap run >> "$out/telemetry.jsonl"; sleep 2; done ) & sampler=$!
  trap 'kill "$sampler" 2>/dev/null || true; wait "$sampler" 2>/dev/null || true' EXIT
  set +e
  timeout 300 "$CMD_FILE" ./bin/testfw_app -b . --gfx eglpb --gl_api gles \
    -w 1920 -h 1080 -t gl_trex_off --resultdir "$out" > "$out/stdout.log" 2>&1
  rc=$?
  set -e
  kill "$sampler" 2>/dev/null || true; wait "$sampler" 2>/dev/null || true; trap - EXIT
  t1=$(date +%s); g3d1=$(g3d_temp)
  snap post > "$out/after.json"
  python3 - "$out" "$rc" "$((t1-t0))" "$PHASE" "$util0" "$g3d0" "$g3d1" <<'PY'
import json,sys,pathlib,statistics
out,rc,wall,phase,util0,g0,g1=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4],sys.argv[5],sys.argv[6],sys.argv[7]
p=pathlib.Path(out)
score={"parse_error":"no result json"}
for cand in (p/"gl_trex_off.json",):
    try:
        d=json.loads(cand.read_text())
        r=[x for x in d["results"] if x["test_id"]=="gl_trex_off"][0]
        g=r["gfx_result"]
        score={"fps":g.get("fps"),"frame_count":g.get("frame_count"),"status":r.get("status"),
               "measured_ms":r.get("measured_time"),"elapsed_ms":r.get("elapsed_time"),
               "surface":[g.get("surface_width"),g.get("surface_height")],
               "renderer":g.get("renderer"),"vendor":g.get("vendor"),
               "api":g.get("graphics_version"),"error":r.get("error_string"),
               "fps_limit":r["desc"]["raw_config"].get("fps_limit"),
               "play_time":r["desc"]["raw_config"].get("play_time"),
               "screenmode":r["desc"]["raw_config"].get("screenmode"),
               "fsaa":r["desc"]["raw_config"].get("fsaa")}
    except Exception as e:
        score={"parse_error":str(e)}
# instantaneous telemetry summary from samples
samps=[]
try:
    for l in (p/"telemetry.jsonl").read_text().splitlines():
        try: samps.append(json.loads(l))
        except Exception: pass
except OSError: pass
gpu_clocks=[s["gpu"]["clock"] for s in samps if s.get("gpu",{}).get("clock","").isdigit()]
g3d=[s["thermal_C"].get("G3D","") for s in samps if s.get("thermal_C",{}).get("G3D","").isdigit()]
def rng(v): 
    v=[int(x) for x in v]
    return [min(v),max(v)] if v else None
summary={"phase":phase,"exit":rc,"wall_s":wall,"cpu_util_start_pct":float(util0),
         "g3d_start_mC":g0,"g3d_end_mC":g1,
         "gpu_clock_khz_observed":rng(gpu_clocks),"g3d_range_mC":rng(g3d),
         "result":score,"samples":len(samps)}
(p/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print(phase,bool(score.get("status")=="OK"),"fps",round(score.get("fps",0) or 0,3),"frames",score.get("frame_count"),"g3d",g0,"->",g1)
PY
  # cooldown between measured runs; COOL_C<=0 disables cooldown (sustained mode)
  if [ "$i" -lt "$N" ] && [ "$COOL_C" -gt 0 ]; then
    for _ in $(seq 1 150); do
      g=$(g3d_temp)
      if [ "${g:-99999}" -le "$COOL_C" ]; then break; fi
      sleep 2
    done
  fi
done
