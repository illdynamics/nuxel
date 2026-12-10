#!/bin/bash
# PenguBench offscreen campaign (eglpb pbuffer). Runs as root, execs as nuxel.
set -uo pipefail
ROOT=${ROOT:-/work/bench-pengubench-v0970/out/offscreen}
PKG=/work/bench20261208/src/gfxbench/tfw-pkg
DRV=/work/bench-pengubench-v0970/driver.py
EXE=$PKG/bin/testfw_app
COOLDOWN=${COOLDOWN:-20}
THERM_MAX_MILLI=${THERM_MAX_MILLI:-50000}
mkdir -p "$ROOT"; chmod 777 "$ROOT"
g3d() { cat /sys/class/thermal/thermal_zone3/temp 2>/dev/null; }
cool(){ local max=$1 w=0 t; while :; do t=$(g3d); [ -z "$t" ] && break; [ "$t" -le "$max" ] && break; [ "$w" -ge 600 ] && { echo "COOL TIMEOUT"; break; }; sleep 5; w=$((w+5)); done; }

off_run() {
  local case=$1 test=$2 w=$3 h=$4 warm=$5 meas=$6
  local base="$ROOT/$case"; mkdir -p "$base"; chmod -R 777 "$base"
  for phase in warmup measured; do
    local n=0; [ "$phase" = warmup ] && n=$warm || n=$meas
    for r in $(seq 1 "$n"); do
      local d="$base/${phase}-$(printf %02d $r)"
      [ -f "$d/result/$test.json" ] && { echo "SKIP $case $phase-$r"; continue; }
      cool "$THERM_MAX_MILLI"; rm -rf "$d"; mkdir -p "$d/result"; chmod -R 777 "$d"
      echo "START $case $phase-$r $(date +%H:%M:%S) G3D=$(g3d)"
      cd "$PKG"
      timeout 180 "$DRV" --out "$d" --label "$case-$phase-$r" -- \
        "$EXE" -b . --gfx eglpb --gl_api gles -w "$w" -h "$h" -t "$test" --resultdir "$d/result" \
        > "$d/driver.stdout" 2>&1
      echo "END $case $phase-$r rc=$? $(date +%H:%M:%S) G3D=$(g3d)"
      sleep "$COOLDOWN"
    done
  done
}

# Car Chase (gl_4_off) — never previously measured. Aztec Normal (gl_5_normal_off)
# — complete to 5 valid measured runs (3 already exist in final-campaign).
off_run gl_4_off gl_4_off 1920 1080 1 5
off_run gl_5_normal_off gl_5_normal_off 1920 1080 1 5
echo "OFFSCREEN CAMPAIGN DONE $(date)"
