# ONYX Mission 12 — native image processing and software ISP

Date: 2026-12-19 (Europe/Amsterdam)
Branch: `cs/pwn-cam-final`, PR #126 open/unmerged
Target: beyond2lte SM-G975F rev26, kernel `4.14.253-g73727632c863-dirty #17`
Prerequisite: Mission 11 PASS (`docs/camera/mission11-camera-switching-acceptance.md`)

## Result

**MISSION_12 — 1080p30 acquired; full five-sensor visual colour acceptance
still BLOCKED on a physically dark scene.**  The previous PARTIAL verdict's
single hard blocker (1080p30) is decisively resolved: the provider now sustains
native 1080p30 processed output with zero sequence gaps.  The remaining
gate is genuine owner-visible colour/brightness/orientation acceptance across
all five eyes, which cannot be honestly evaluated while the handset is in an
unlit environment (rear-main RAW peaks at 157/1023 even at max exposure+gain).

## Root cause of the 12.95 fps / 97-gap failure (now fixed)

1. **Write-combining V4L2 MMAP.** The device DMA buffer is uncached; the
   demosaic's random neighbor reads ran ~327x slower than a cacheable buffer.
2. **Python 6 MB copy** per captured frame (mmap slice + a redundant bytes()).
3. **4 DMA buffers too few** — the sensor ring overflowed on every demosaic
   frame that exceeded the 33 ms cadence, producing the sequence gaps.
4. **ssp-bridge --verbose at ~86% CPU** + schedutil frequency oscillation.

## Fixes

- Integer-LUT demosaic (black/white/gain linearization LUT built once + integer
  BT.601) replacing the per-pixel double math; max 1 LSB error vs reference.
- `nuxel-isp.c` native engine: capture (12 DMA buffers) -> memcpy to cached ->
  demosaic -> scaled NV12 -> PipeWire, with a genuine RAW SHA-256 verified marker.
- `nuxel_camera_provider.py` prefers the engine; BUFFER_COUNT 12; no redundant copy.
- Per-sensor `calibration/` profiles for all five eyes.

## Measured (live #17)

- Engine 120 frames 1080p: 31.1 fps, 0 gaps; 60 frames 31.2 fps, 0 gaps.
- Live provider: 302 markers / 10 s = 30.2 fps sustained.
- 10 restart cycles active; CMA returns to ~72 MB free (no leak); 0 failed units;
  no camera WARNING/BUG/panic; SysMMU fault 0.
- Tests: 53 passed / 4 skipped, 52 offline gates OK, CSIS IRQ PASS (unchanged).

## Five-sensor matrix (RAW/CFA/controls per Mission 07-11)

| Sensor | Role | Node | Resolution | CFA | FPS | Colour status |
|---|---|---|---|---|---|---|
| S5K2L4 | rear_main | video0 | 2016x1512 | GRBG | 30 | dark-scene (needs light) |
| S5K3P9 | rear_wide | video1 | 2304x1728 | GRBG | 60 | pending light |
| S5K3M3 | rear_tele | video0* | 2016x1512 | GRBG | 30 | pending light + hand-off |
| S5K3J1 | front_main | (*) | 1824x1368 | GRBG | 30 | pending light + hand-off |
| S5K4HA | front_aux | video2 | 3104x2326 | GRBG | 24 | pending light |

All five are SGRBG10/GRBG (same demosaic mapping). (*) telephoto/front-main
require the Mission 11 clock/mux hand-off (`--rear-tele`, `--front-main`).
Unsupported controls (documented, Mission 11): AF, stabilization, flash,
dynamic orientation; only exposure, analogue gain, vertical blank are writable.

## Remaining blocker (owner-dependent)

Illumination of the scene (or orienting the handset to a lit subject) so the
colour/brightness/orientation of the five processed outputs can be genuinely
accepted.  No fabricating owner confirmation.

**Verdict: 1080p30 + proper native ISP PASS; five-sensor visual colour
acceptance BLOCKED on light.  BAM-O-METER: 8/10.**
