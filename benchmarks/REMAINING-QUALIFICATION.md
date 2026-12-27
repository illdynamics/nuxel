# PenguBench — Remaining Qualification Status (v0.9.70-beta)

Status of the PenguBench campaign at the **v0.9.70-beta** final sprint.
Machine-readable scores, statistics and per-run measurements live in the root
[`scores.md`](../scores.md); this file tracks *what is done, what was finished
in the last sprint, and what is intentionally deferred*.

- Device under test: Samsung Galaxy S10+ SM-G975F (`beyond2lte`, Exynos 9820, Mali-G76 MP12)
- Benchmark environment on device: `/work/bench20261208/`
- Kernel: `4.14.253-g73727632c863-dirty` (aarch64)
- Graphics: Mesa 26.3.0-devel (git-a5010bb447) Panfrost, Phoc 0.54.0 (kbase DMA-BUF WSI)
- Workloads: GFXBench 5.1.5 native aarch64 build (`tfw-pkg/bin/testfw_app`), glmark2 2023.01

## 1. Campaign scope decision

The owner closed the extended PenguBench campaign at v0.9.70-beta. Only the
category that was in progress — **GFXBench onscreen, T-Rex @ 1920×1080** — was
finished (one additional measured run, within the 30-minute sprint budget).
Every other category was **deferred by decision**, not failed. Deferred tests
are not repository release gates.

## 2. Completed categories

| Category | Status | Evidence |
|---|---|---|
| GFXBench offscreen — T-Rex 1080p | COMPLETED (10 measured + 34 sustained + 2 warmup) | v0.9.69 record, see `scores.md` §2 |
| GFXBench offscreen — Manhattan 1080p | COMPLETED (1 measured) | `scores.md` §1 |
| GFXBench offscreen — Manhattan ES 3.1 1080p | COMPLETED (3 measured) | `scores.md` §1 |
| GFXBench offscreen — Car Chase 1080p | COMPLETED (3 measured) | `scores.md` §1 |
| GFXBench offscreen — Aztec Ruins High 2560×1440 | COMPLETED (3 measured) | `scores.md` §1 |
| glmark2 ES2 onscreen 800×600 | COMPLETED (Score 297) | `scores.md` §4 |
| GFXBench onscreen — T-Rex 1920×1080 | COMPLETED in v0.9.70 sprint (3 measured runs) | `benchmarks/results/20261210-trex-onscreen/` |

## 3. Category finished in the v0.9.70 sprint

- **Detected current category:** `final-campaign/trex-onscreen` under
  `/work/bench20261208/run/` (most recent campaign activity: 2026-12-09 23:56
  → 2026-12-10 00:08). Two measured onscreen T-Rex runs had completed; the
  device then rebooted and no benchmark process was running.
- **Work performed:** one additional measured run
  (`run-campaign.sh trex_onscreen … measured 1 600`), no warmup/interleaving,
  matching the protocol used for the two existing 2026-12-09 runs.
- **Final status: COMPLETED** — 3 valid measured runs.

| Run | Date | FPS | Surface | Vsync-limited |
|---|---|---:|---|---|
| trex-onscreen measured-01 | 2026-12-09 23:57 | 63.86 | 1920×1080 | no |
| trex-onscreen measured-02 | 2026-12-10 00:08 | 63.36 | 1920×1080 | no |
| trex-onscreen-r3 measured-01 | 2026-12-10 14:08 | 63.46 | 1920×1080 | no |

Median of the three runs: **63.46 FPS** (min 63.36, max 63.86). No thermal
decay observed; G3D stayed ≤ ~55 °C.

**Methodology caveat:** onscreen GFXBench reports the application request
surface (1920×1080) while the panel-backed Wayland surface is compositor-scaled;
the same condition applies to all three runs, so they are mutually comparable,
but they are *not* interchangeable with offscreen rows, and are not evidence
that Nuxel beats Android onscreen (Android onscreen numbers are native-panel,
refresh-capped results at a different resolution).

## 4. Deferred tests (not run, not failed)

| Test | Status |
|---|---|
| GFXBench onscreen — Manhattan, Manhattan ES 3.1, Car Chase, Aztec Normal, Aztec High | DEFERRED |
| GFXBench offscreen — Aztec Ruins Normal 1080p | DEFERRED (partial historically) |
| glmark2 onscreen fullscreen / 720×1440 / 1080p-offscreen | DEFERRED — known canvas-init blocker |
| Native GLES2 surfaceless reproduction (`nuxel-gles-bench`) | DEFERRED — blocked on current kbase EGL stack |
| Speedometer 3, JetStream 2, MotionMark, WebGL Aquarium | DEFERRED |
| DMA-BUF extended stress tests | DEFERRED |
| ButterSmooth / UI endurance | DEFERRED |
| Thermal endurance (beyond T-Rex sustained series) | DEFERRED |
| Stremio playback acceptance | DEFERRED |

## 5. Existing blockers (unchanged, no production graphics modified)

1. **glmark2 canvas init:** `--fullscreen`, `--size 720x1440` and
   `--off-screen --size 1920x1080` report `Could not initialize canvas` on the
   kbase EGL stack. 800×600 onscreen ES2 works (Score 297). GFXBench's
   EGL-pbuffer path works at 1080p, isolating the issue to glmark2's surface
   request.
2. **Native surfaceless FBO bench:** configless-context failure on the current
   kbase stack (`MESA-LOADER: failed to retrieve device information`). Historical
   218.8 FPS (pre-kbase) retained as historical evidence only.
3. **Onscreen scenes beyond T-Rex** were never forced in this campaign.

## 6. Raw evidence locations

Repo (committed):

- `benchmarks/results/20261210-trex-onscreen/final-campaign/trex-onscreen/` — the 2 runs from 2026-12-09
- `benchmarks/results/20261210-trex-onscreen/final-campaign/trex-onscreen-r3/` — the v0.9.70 sprint run
- `benchmarks/results/20261210-trex-onscreen/official-20261209/preflight/` — environment + sha256 manifest
- Each run dir has `result/<test>.json`, `summary.json`, `stdout.log`, `telemetry.csv`, `sha256sum.txt`, GPU deltas and provenance capture.

On device (not committed, full campaign): `/work/bench20261208/run/`
(`final-campaign/`, `official-20261209/`, `final-20261209/`),
`/work/bench20261208/src/gfxbench/tfw-pkg`.

## 7. Resume commands

Everything runs on the device as root; workloads execute as `nuxel` in the live
production Wayland session (no production graphics changes).

```bash
# Onscreen T-Rex (repeat of the completed category — adds measured runs)
ssh nuxel-s10
cd /work/bench20261208/run
./run-campaign.sh trex_onscreen /work/bench20261208/run/<outdir> measured 3 600

# Offscreen scenes (strict protocol; N measured runs)
./run-campaign.sh trex       /work/bench20261208/run/<outdir> measured 10 600
./run-campaign.sh manhattan  /work/bench20261208/run/<outdir> measured 3 600
./run-campaign.sh manhattan31 /work/bench20261208/run/<outdir> measured 3 600

# Single ad-hoc workload through the provenance driver
/work/bench20261208/run/gfx.sh testfw_app -b . --gfx eglpb --gl_api gles \
  -w 1920 -h 1080 -t <test_id> --resultdir <out>

# glmark2 (only the working configuration)
glmark2-es2-wayland --size 800x600
```

Before any run, wait for `cat /sys/class/thermal/thermal_zone3/temp` to be
≤ 55 °C. Do not rerun already-qualified tests without a specific reason.

_Booming PenguBench Bizznizz Bossman — let the Mali roar._
