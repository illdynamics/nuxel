#!/bin/bash
# PenguBench onscreen campaign (true Wayland surfaces via --gfx egl).
# Runs as root; execs as nuxel in the production phoc session.
set -uo pipefail
ROOT=${ROOT:-/work/bench-pengubench-v0970/out/onscreen}
PKG=/work/bench20261208/src/gfxbench/tfw-pkg
DRV=/work/bench-pengubench-v0970/driver.py
EXE=$PKG/bin/testfw_app
COOLDOWN=${COOLDOWN:-20}
THERM_MAX_MILLI=${THERM_MAX_MILLI:-50000}
LOGDIR=/work/bench-pengubench-v0970/out
mkdir -p "$ROOT" "$LOGDIR"; chmod 777 "$ROOT" "$LOGDIR"

g3d() { cat /sys/class/thermal/thermal_zone3/temp 2>/dev/null; }

cool() {
  local max=$1 waited=0 t
  while :; do
    t=$(g3d); [ -z "$t" ] && break
    [ "$t" -le "$max" ] && break
    [ "$waited" -ge 600 ] && { echo "COOL TIMEOUT G3D=$t"; break; }
    sleep 5; waited=$((waited+5))
  done
}

# onscreen_run <case> <test_id> <warmups> <measured>
onscreen_run() {
  local case=$1 test=$2 warm=$3 meas=$4
  local base="$ROOT/$case"
  mkdir -p "$base"; chmod -R 777 "$base"
  for phase in warmup measured; do
    local n=0; [ "$phase" = "warmup" ] && n=$warm || n=$meas
    [ "$n" -eq 0 ] && continue
    for r in $(seq 1 "$n"); do
      local d="$base/${phase}-$(printf %02d $r)"
      if [ -f "$d/result/$test.json" ]; then echo "SKIP $case $phase-$r"; continue; fi
      cool "$THERM_MAX_MILLI"
      rm -rf "$d"; mkdir -p "$d/result"; chmod -R 777 "$d"
      echo "START $case $phase-$r $(date +%H:%M:%S) G3D=$(g3d)"
      cd "$PKG"
      timeout 180 "$DRV" --out "$d" --label "$case-$phase-$r" -- \
        "$EXE" -b . --gfx egl --gl_api gles -w 720 -h 1520 -t "$test" --resultdir "$d/result" \
        > "$d/driver.stdout" 2>&1
      echo "END $case $phase-$r rc=$? $(date +%H:%M:%S) G3D=$(g3d)"
      sleep "$COOLDOWN"
    done
  done
}

ALL=${*:-"manhattan manhattan31 car-chase aztec-normal aztec-high trex"}
for scene in $ALL; do
  case "$scene" in
    trex)         onscreen_run gl_trex gl_trex 1 3 ;;
    manhattan)    onscreen_run gl_manhattan gl_manhattan 1 5 ;;
    manhattan31)  onscreen_run gl_manhattan31 gl_manhattan31 1 5 ;;
    car-chase)    onscreen_run gl_4 gl_4 1 5 ;;
    aztec-normal) onscreen_run gl_5_normal gl_5_normal 1 5 ;;
    aztec-high)   onscreen_run gl_5_high gl_5_high 1 5 ;;
    *) echo "unknown scene $scene" ;;
  esac
done
echo "ONSCREEN CAMPAIGN DONE $(date)"
