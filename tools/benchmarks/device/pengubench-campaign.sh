#!/bin/bash
# PenguBench campaign driver (runs as root on S10+). Executes reviewed
# GFXBench/glmark2 invocations through pengubench-device-driver.py.
# Production graphics untouched: uses kbase EGL env in session-env.sh only.
set -uo pipefail
ROOT=${ROOT:-/work/bench-pengubench-v0970/out}
PKG=/work/bench20261208/src/gfxbench/tfw-pkg
DRV=/work/bench-pengubench-v0970/driver.py
EXE=$PKG/bin/testfw_app
COOLDOWN=${COOLDOWN:-30}
THERM_MAX_MILLI=${THERM_MAX_MILLI:-55000}   # safety: wait until G3D <= this

mkdir -p "$ROOT"; chmod 777 "$ROOT"

g3d() { cat /sys/class/thermal/thermal_zone3/temp 2>/dev/null; }

cool() {
  local max=$1 waited=0
  while :; do
    local t=$(g3d); [ -z "$t" ] && break
    [ "$t" -le "$max" ] && break
    [ "$waited" -ge 600 ] && { echo "COOL TIMEOUT G3D=$t"; break; }
    sleep 5; waited=$((waited+5))
  done
}

# gfx_run <case> <test_id> <mode:off|on> <width> <height> <warmups> <measured>
gfx_run() {
  local case=$1 test=$2 mode=$3 w=$4 h=$5 warm=$6 meas=$7
  local backend="eglpb"
  local base="$ROOT/$case"
  mkdir -p "$base"; chmod -R 777 "$base"
  local total=$((warm+meas)) i=0
  for phase in warmup measured; do
    local n=0; [ "$phase" = "warmup" ] && n=$warm || n=$meas
    for r in $(seq 1 "$n"); do
      local d="$base/${phase}-$(printf %02d $r)"
      [ -d "$d/result" ] && [ -f "$d/result/$test.json" ] && { echo "SKIP $case $phase-$r (exists)"; continue; }
      cool "$THERM_MAX_MILLI"
      rm -rf "$d"; mkdir -p "$d/result"; chmod -R 777 "$d"
      echo "START $case $phase-$r $(date +%H:%M:%S) G3D=$(g3d)"
      "$DRV" --out "$d" --label "$case-$phase-$r" -- \
        "$EXE" -b . --gfx "$backend" --gl_api gles -w "$w" -h "$h" -t "$test" --resultdir "$d/result" \
        > "$d/driver.stdout" 2>&1
      echo "END $case $phase-$r rc=$? $(date +%H:%M:%S) G3D=$(g3d)"
      sleep "$COOLDOWN"
    done
  done
}

# onscreen_run <case> <test_id> <width> <height> <warmups> <measured>
onscreen_run() {
  local case=$1 test=$2 w=$3 h=$4 warm=$5 meas=$6
  local base="$ROOT/$case"
  mkdir -p "$base"; chmod -R 777 "$base"
  for phase in warmup measured; do
    local n=0; [ "$phase" = "warmup" ] && n=$warm || n=$meas
    for r in $(seq 1 "$n"); do
      local d="$base/${phase}-$(printf %02d $r)"
      [ -f "$d/result/$test.json" ] && { echo "SKIP $case $phase-$r"; continue; }
      cool "$THERM_MAX_MILLI"
      rm -rf "$d"; mkdir -p "$d/result"; chmod -R 777 "$d"
      echo "START-ON $case $phase-$r $(date +%H:%M:%S) G3D=$(g3d)"
      # True Wayland onscreen: --gfx egl creates a real WLGraphicsWindow
      # surface on the production phoc compositor (panfrost kbase WSI).
      "$DRV" --out "$d" --label "$case-$phase-$r" -- \
        "$EXE" -b . --gfx egl --gl_api gles -w "$w" -h "$h" -t "$test" --resultdir "$d/result" \
        > "$d/driver.stdout" 2>&1
      echo "END-ON $case $phase-$r rc=$? $(date +%H:%M:%S)"
      sleep "$COOLDOWN"
    done
  done
}

case "${1:-}" in
  offscreen)
    # Phase 2/5: correct Car Chase (gl_4_off) + complete Aztec Normal (gl_5_normal_off)
    gfx_run gl_4_off gl_4_off off 1920 1080 1 5
    gfx_run gl_5_normal_off gl_5_normal_off off 1920 1080 1 2
    ;;
  onscreen)
    # Phase 3: all remaining onscreen scenes at panel size 720x1520
    onscreen_run gl_manhattan gl_manhattan 720 1520 1 5
    ;;
  *)
    echo "usage: $0 {offscreen|onscreen}"; exit 2;;
esac
echo "CAMPAIGN $1 DONE $(date)"
