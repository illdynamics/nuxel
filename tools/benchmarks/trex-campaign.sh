#!/bin/bash
# Nuxel T-Rex 1080p offscreen official campaign on the Samsung S10+.
# Runs in the isolated /work/bench20261208 build environment, as user nuxel,
# inside the production Wayland session, with the production Panfrost/kbase EGL stack.
#
# Test selection mirrors the pinned gl_trex_off descriptor through the documented
# PlayTime override mechanism; fps_limit=-1, fsaa=0 and screenmode=1 stay unchanged.
#
# Usage: trex-campaign.sh {warmup N | measured N | sustain N}
set -euo pipefail
ROOT=/work/bench20261208
PKG=$ROOT/src/gfxbench/tfw-pkg
RUNDIR=$ROOT/run/trex-official
PHASE=$1
N=$2
CMD_FILE=$ROOT/run/gfx.sh

mkdir -p "$RUNDIR"; chown nuxel:nuxel "$RUNDIR"

tariff() {  # cumulative milliseconds per Mali clock state, run boundary deltas
  awk '{s+=$2} END{print s+0}' /sys/class/misc/mali0/device/time_in_state 2>/dev/null || echo 0
}
g3d_temp() { local t; for z in /sys/class/thermal/thermal_zone*; do t=$(cat "$z/type" 2>/dev/null); if [ "$t" = G3D ]; then cat "$z/temp"; return 0; fi; done; return 0; }

snap() {  # one hardware snapshot line
  local g3d big mid lit bat cur
  g3d=$(cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | paste -sd, -); [ -n "$g3d" ] || g3d=NA
  big=$(cat /sys/devices/system/cpu/cpu4/cpufreq/scaling_cur_freq 2>/dev/null || echo 0)
  mid=$(cat /sys/devices/system/cpu/cpu6/cpufreq/scaling_cur_freq 2>/dev/null || echo 0)
  bat=$(cat /sys/class/power_supply/battery/capacity 2>/dev/null || echo 0)
  cur=$(cat /sys/class/power_supply/battery/current_now 2>/dev/null); [ -n "$cur" ] || cur=NA
  printf '{"t":%s,"thermal":"%s","cpu_big_khz":%s,"cpu_mid_khz":%s,"battery_pct":%s,"battery_ua":"%s"}\n' \
    "$(date +%s)" "$g3d" "$big" "$mid" "$bat" $cur
}

for i in $(seq 1 "$N"); do
  d=$(printf '%s-%02d' "$PHASE" "$i")
  out=$(mktemp -d "$RUNDIR/$d-XXXXXXXX"); chown nuxel:nuxel "$out"
  te0=$(tariff); t0=$(date +%s)
  snap > "$out/before.json"
  : > "$out/telemetry.jsonl"; chown nuxel:nuxel "$out/telemetry.jsonl"
  ( # sample every 2 s while this benchmark child runs
    while :; do snap >> "$out/telemetry.jsonl"; sleep 2; done ) &
  sampler=$!
  trap 'kill "$sampler" 2>/dev/null || true; wait "$sampler" 2>/dev/null || true' EXIT
  set +e
  timeout 300 "$CMD_FILE" ./bin/testfw_app -b . --gfx eglpb --gl_api gles \
    -w 1920 -h 1080 -t gl_trex_off --resultdir "$out" > "$out/stdout.log" 2>&1
  rc=$?
  set -e
  kill "$sampler" 2>/dev/null || true
  wait "$sampler" 2>/dev/null || true
  trap - EXIT
  snap >> "$out/telemetry.jsonl"
  t1=$(date +%s); te1=$(tariff)
  snap > "$out/after.json"
  python3 - "$out" "$rc" "$((t1-t0))" "$((te1-te0))" "$PHASE" <<'PY'
import json,sys,pathlib
out,rc,wall,busy,phase=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
p=pathlib.Path(out)
score=None
try:
    d=json.loads((p/"gl_trex_off.json").read_text())
    r=[x for x in d["results"] if x["test_id"]=="gl_trex_off"][0]
    score={k:r["gfx_result"].get(k) for k in ("fps","frame_count")}
    score.update(status=r.get("status"),elapsed_ms=r.get("elapsed_time"),
                 surface=(r["gfx_result"].get("surface_width"),r["gfx_result"].get("surface_height")),
                 renderer=r["gfx_result"].get("renderer"),api=r["gfx_result"].get("graphics_version"),
                 error=r.get("error_string"),limit=r["desc"]["raw_config"].get("fps_limit"),
                 play_time=r["desc"]["raw_config"].get("play_time"),
                 screenmode=r["desc"]["raw_config"].get("screenmode"))
except Exception as e:
    score={"parse_error":str(e)}
(p/"summary.json").write_text(json.dumps({"phase":phase,"exit":rc,"wall_s":wall,"gpu_busy_ms":busy,"result":score},indent=2)+"\n")
print(phase, "exit", rc, score)
PY
  # cooldown: between measured/sustained runs wait until G3D is back to the
  # campaign floor (<=47 C) or a 120 s cap, so start temperatures stay comparable.
  if [ "$i" -lt "$N" ]; then
    for _ in $(seq 1 60); do
      g3d=$(g3d_temp)
      if [ "${g3d:-99999}" -le 47000 ]; then break; fi
      sleep 2
    done
  fi
done
