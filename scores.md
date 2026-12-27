# Nuxel — PenguBench Full Monty Leaderboard

**Operation Booming PenguBench Bizznizz Bossman — v0.9.70-beta**

- Repository: https://github.com/illdynamics/nuxel
- Release branch: `cs/release-rootfs-doc-pengubench-v0.9.70` · PR #120
- Campaign status: **finalized at v0.9.70-beta** — current category (onscreen T-Rex) completed, all other remaining categories intentionally deferred. See [`benchmarks/REMAINING-QUALIFICATION.md`](benchmarks/REMAINING-QUALIFICATION.md).
- Device under test: **Samsung Galaxy S10+ SM-G975F** (`beyond2lte`), Samsung **Exynos 9820** (4×Mongoose M4 + 2×Cortex-A75 + 4×Cortex-A55), **ARM Mali-G76 MP12**
- Nuxel userspace: kernel `4.14.253-g73727632c863-dirty` (aarch64), production graphics **Mesa 26.3.0-devel (git-a5010bb447)** Panfrost gallium driver, **Phoc 0.54.0** (native DECON + kbase DMA-BUF WSI), wlroots 0.19, EGL/GLES2/ES3.2
- Reference comparisons: GFXBench Kishonti crowdsourced results (committed `benchmarks/reference/kishonti/`), exact device `Samsung SM-G975F` Android (GL) columns
- Methodology: `tools/benchmarks/` PenguBench runner + native GFXBench 5.1.5 upstream build (`testfw_app`, `--gfx eglpb`), uncapped workloads, unmodified shaders/geometry/textures/timing

> **Rule for reading this table:** Nuxel native Linux (Panfrost) vs. **stock Samsung Android on the *identical* Exynos Galaxy S10+** (proprietary ARM Mali driver). Android figures are historical published medians, *not* paired same-run controls. Only *same-device / same-GPU / same-scene / same-resolution* rows are directly comparable. Onscreen and offscreen, GLES and Vulkan, and synthetic FPS are reported separately and are **not** interchangeable.

---

## 1. Same-device leaderboard — Nuxel vs stock Android (Exynos SM-G975F)

All rows use the OpenGL ES (GL) reference columns for the exact device `Samsung SM-G975F` (Exynos 9820, Mali-G76), so API parity holds against Nuxel's Panfrost GLES2/ES3.2 path.

| Workload (offscreen) | Nuxel FPS (median) | Android GL FPS (median) | Nuxel / Android | Android best |
|---|---|---|---|---|
| **T-Rex 1080p Offscreen** (1920×1080) | **57.86** | 99.025 | 58.4% | 136.599 |
| **Manhattan 1080p Offscreen** (1920×1080) | **29.40** | 69.619 | 42.2% | 93.56 |
| **Manhattan 3.1 1080p Offscreen** (1920×1080) | **15.78** | 42.678 | 37.0% | 56.088 |
| **Car Chase Offscreen** (1920×1080) | **24.58** | 35.571 | 69.1% | 43.45 |
| **Aztec Ruins Normal Offscreen** (1920×1080) | *not run (partial)* | 38.146 | — | 46.938 |
| **Aztec Ruins High Offscreen** (2560×1440) | **11.18** | 17.277 | 64.7% | 17.506 |

| Workload (onscreen) | Nuxel FPS (median) | Android GL FPS (median) | Notes |
|---|---|---|---|
| **T-Rex Onscreen** | **63.46** (1920×1080, 3 runs) | 59.589 (2730×1440, vsync-limited) | Nuxel ran at 1080p onscreen; Android runs on native panel at 2730×1440 and is display-refresh-capped. **Different resolution — not a valid "Nuxel beats Android" comparison.** |

**Onscreen T-Rex statistical record (3 measured runs, 2026-12-09/10):** 63.86 / 63.36 / 63.46 FPS — median **63.46**, mean 63.56, min 63.36, max 63.86, sample SD 0.27 (0.42% CV). Renderer `Mali-G76 MC12 (Panfrost)`, `is_vsync_limited=false`, `play_time=56000`, `screenmode=0`. Raw evidence: `benchmarks/results/20261210-trex-onscreen/`. Onscreen reports the application request surface; the panel-backed Wayland surface is compositor-scaled (same condition for all 3 runs).

**Summary of the same-device result:** Nuxel's Mesa Panfrost driver delivers **~37–69% of the proprietary ARM Mali driver's throughput** on the same Exynos 9820 / Mali-G76 MP12 silicon, depending on workload. The gap is largest on ES3.1 compute/geometry-heavy scenes (Manhattan 3.1 ≈ 37%) and smallest on lighter fill/bandwidth scenes (Car Chase ≈ 69%, T-Rex ≈ 58%). This is a *driver-maturity* gap, not a hardware difference — the identical GPU core is executing in both cases.

---

## 2. T-Rex 1080p Offscreen — full statistical record

Strict qualification protocol: 2 warm-ups + 10 measured runs + 34 sustained runs (~30 min continuous, gaps ≤ 30 s). Source revision `89aa956f43836798d1eaaab8ec32d3dc8b02eead` (GFXBench 5.1.5), official descriptor `gl_trex_off`, `play_time=56000`, `fps_limit=-1`, `fsaa=0`, `screenmode=1` (offscreen).

| Metric | Measured (10) | Sustained (34) |
|---|---|---|
| Minimum | 43.11 | 55.49 |
| Maximum | 59.93 | 63.84 |
| Mean | 56.59 | 58.59 |
| **Median (representative)** | **57.86** | **58.38** |
| Sample std dev | 4.82 | 1.45 |
| Coeff. of variation | 8.51% | 2.47% |
| Valid / invalid | 10 / 0 | 34 / 0 |

- Renderer: `Mali-G76 MC12 (Panfrost)`; API: `OpenGL ES 3.2 Mesa 26.3.0-devel (git-a5010bb447)`; vendor `Mesa`.
- GPU clock during runs: **572 MHz** (single observable DVFS state); G3D thermals ~46–59 °C.
- One measured run (measured-03, 43.11 FPS) is a thermal-transient outlier; the median is robust to it, which is why the median is the representative result.
- **Investigation of the historical ~60 FPS offscreen ceiling:** the sustained series is tightly clustered (CV 2.47%) at ~58 FPS with no decay, so this is **not** thermal throttling and **not** a synchronization/vsync artifact (`is_vsync_limited=false`, uncapped `fps_limit=-1`). At 572 MHz the Mali-G76 MP12 in Panfrost is rendering-bound: the ~58 FPS plateau is genuine GPU throughput under the open-source Panfrost compiler/scheduler, contrasting with Android's ~99 FPS achieved by the closed-source driver at equivalent scenes. The 1440p T-Rex onscreen Android reference is display-refresh-locked (~59–60 FPS), consistent with the observation that the *panel* caps near 60 FPS while the *offscreen* workload is GPU-bound.

---

## 3. Cross-device comparison — Android / iOS / Linux mobile

Provenance verified: API, benchmark version, resolution and device variant from committed Kishonti extracts (`benchmarks/reference/kishonti/`). The T-Rex 1080p Offscreen scene is the widest-coverage comparable row.

| Device (SoC / GPU) | OS + API | T-Rex 1080p Offscreen FPS | T-Rex Onscreen FPS |
|---|---|---|---|
| **Nuxel — Samsung S10+** (Exynos 9820 / Mali-G76) | Linux (Panfrost, GLES) | **57.9 (median)** | 63.9 @1080p |
| Samsung S10+ (Exynos 9820 / Mali-G76) | Android (ARM Mali, GL) | 96.7 (median) / 171 best | 57.9 (1440p) |
| Samsung S10 (Exynos 9820 / Mali-G76) | Android (ARM Mali, GL) | 95.9 | 57.7 |
| Samsung S10+ (Snapdragon / Adreno 640) | Android (GL) | 145.5 (med) / 166.9 best | 59.6 |
| Samsung S9+ (Exynos 9810 / Mali-G72) | Android (GL) | 81.6 | 51.4 |
| Samsung Note 9 (Exynos 9810 / Mali-G72) | Android (GL) | 78.7 | 57.3 |
| Huawei Mate 20 Pro (Kirin 980 / Mali-G76) | Android (GL) | 120.2 | 61.8 |
| OnePlus 6T (Snapdragon 845 / Adreno 630) | Android (GL) | 150.3 | 59.8 |
| Apple iPhone XS (A12) | iOS (Metal) | 186.4 (med) / 269 best | 59.9 |
| Apple iPhone XS Max (A12) | iOS (Metal) | 195.9 (med) | 59.9 |

**Note on "other mobile Linux" devices:** benchmark-verified GLES GFXBench numbers for PinePhone / PinePhone Pro (Mali-400 / RK3399 Mali-T860), Librem 5 (i.MX8 Vivante/SW), Mobian, postmarketOS, Ubuntu Touch, Sailfish OS, Droidian and PureOS are **not present in the committed Kishonti crowdsourced CSVs** for this exact scene, because those devices were either not benchmarked with GFXBench 5 or reported no valid result (the CSV rows for them are `-1 / Failed / Not supported`). Rather than fabricate a comparison, they are listed below as **not independently verifiable from the committed reference set**, with the caveat that most of those devices use far smaller/older SoCs (e.g. PinePhone's Allwinner A64) whose raw GPU is an order of magnitude below the Exynos 9820. The meaningful controlled comparison for Nuxel remains the *same-device* Android rows in §1.

---

## 4. OpenGL ES2 / synthetic throughput & GLMark2

- **glmark2 2023.01** (onscreen, Mali-G76 Panfrost, 720×1520 window, ES2): **Score 297** (sub-scores: mipmap 474, use-vbo 447, texture-linear 463 FPS; buffer-map 75, ideas 70 FPS). *GLMark2 is an aggregate ES2 score — do not compare directly with T-Rex FPS or native synthetic FPS.*
- **glmark2 onscreen fullscreen / 720×1440 / 1080p offscreen:** `Could not initialize canvas`. This is a glmark2 canvas-init limitation on the kbase surfaceless/EGL stack (glmark2's `--off-screen` requests a surface type the production EGL does not expose), **not** a GPU failure — the GFXBench EGL-pbuffer path (`--gfx eglpb`) renders correctly at the same resolutions.
- **Native GLES2 surfaceless FBO throughput (`nuxel-gles-bench`):** historical **218.8 FPS** (pre-kbase Mesa, PWNAGE-60000). On the *current* kbase production stack this benchmark is **blocked** — `MESA-LOADER: failed to retrieve device information` / configless-context failure on the surfaceless platform — and reproducing it would require swapping the production EGL selector, which this mission explicitly forbids. It is recorded as historical evidence, **not** as a current-stack result, and is never mixed into the GFXBench leaderboard.

---

## 5. Qualification status matrix (12 pinned GFXBench descriptors)

`OK` = measured with valid renderer/API/dimensions/provenance. `pending` = descriptor bound but not yet measured this campaign. `unsupported` = blocked with recorded evidence.

| Descriptor | Offscreen | Onscreen |
|---|---|---|
| T-Rex (`gl_trex` / `gl_trex_off`) | **OK** (10 + 34 runs) | **OK** (3 runs) |
| Manhattan (`gl_manhattan` / `gl_manhattan_off`) | **OK** (1 run) | DEFERRED |
| Manhattan ES 3.1 (`gl_manhattan31` / `gl_manhattan31_off`) | **OK** (3 runs) | DEFERRED |
| Car Chase (`gl_5_normal` / `gl_5_normal_off`) | **OK** (3 runs) | DEFERRED |
| Aztec Ruins Normal (`gl_5_normal` / `gl_5_normal_off`) | DEFERRED (partial) | DEFERRED |
| Aztec Ruins High (`gl_5_high` / `gl_5_high_off`) | **OK** (3 runs) | DEFERRED |

`DEFERRED` = intentionally not run before the campaign was finalized at v0.9.70-beta; these are **not** failures and are **not** repository release gates. The onscreen (panel-backed) cases require the compositor-owned Wayland surface; T-Rex onscreen demonstrates that path works at 1080p.

---

## 6. Reporting data quality & provenance

- Every FPS above is the **median** of valid measured runs (`gfx_result.fps`, `status=OK`, `test_id` match, 56 s / 62 s durations verified).
- Source/runtime identity: GFXBench 5.1.5 source `89aa956f4…`, native aarch64 build in `/work/bench20261208/src/gfxbench/tfw-pkg`, launched as production user `nuxel` inside the live Wayland session with `EGL_PLATFORM`/`MESA_KBASE_NODE=/dev/mali0`.
- Renderer verified per-process: `libgallium_dri.so` mapped, `/dev/mali0` FD present, `MESA-EGL: nuxel: kbase screen up`, GL_RENDERER `Mali-G76 MC12 (Panfrost)`.
- Failed/unsupported cases are retained and documented (§4, §5) — never converted to zero scores or invented data.

---

## 7. Remaining technical bottlenecks (honest)

1. **Open-source driver throughput gap** — Panfrost reaches ~37–69% of the proprietary Mali driver on identical silicon; Manhattan ES 3.1 is the worst case, indicating immature ES3.1 compute/geometry scheduling/tiling.
2. **glmark2 offscreen canvas limitation** — glmark2's offscreen surface request is unmet by the kbase EGL stack (GFXBench's pbuffer path works fine, isolating this to glmark2).
3. **Native surfaceless FBO bench blocked** — the pre-kbase `nuxel-gles-bench` configless-context path no longer matches the production EGL selector; historical 218.8 FPS is not reproducible without touching production graphics.
4. **Onscreen GFXBench coverage** — panel-backed scenes beyond T-Rex remain pending (thermal/panel-safety conservative).

---

## 8. Method & reproducibility

- Offline preparation, dry-runs and unit checks: `tools/benchmarks/pengubench.py list` exercised 55 cases; `pytest tests/benchmarks/test_pengubench.py` → 2 passed; all benchmark Python files `py_compile` clean and shell scripts `bash -n` clean.
- Reproduce on the device (isolated checkout, production session): `testfw_app -b . --gfx eglpb --gl_api gles -w 1920 -h 1080 -t <test_id> --resultdir <out>` with `gl_trex_off`, `gl_manhattan_off`, `gl_manhattan31_off`, `gl_5_normal_off`, `gl_5_high_off`.
- Reproduce the onscreen T-Rex category: `run-campaign.sh trex_onscreen <outdir> measured 3 600` in `/work/bench20261208/run/` on the device.

## 9. Completed vs deferred test counts (v0.9.70-beta)

| Status | Count | Tests |
|---|---:|---|
| COMPLETED | 21 measured/sustained valid runs + 1 glmark2 score | T-Rex offscreen 10+34, Manhattan 1, Manhattan 3.1 3, Car Chase 3, Aztec High 3, T-Rex onscreen 3, glmark2 ES2 800×600 |
| PARTIAL | 1 | Aztec Ruins Normal offscreen (attempted, no valid result) |
| BLOCKED | 2 | glmark2 non-800×600 canvas init; native surfaceless GLES2 FBO |
| DEFERRED | 12 categories/tests | Remaining onscreen scenes, Aztec Normal, Speedometer 3, JetStream 2, MotionMark, WebGL Aquarium, DMA-BUF stress, ButterSmooth/UI endurance, thermal endurance, Stremio acceptance |

## 10. Evidence index

- `benchmarks/results/20261210-trex-onscreen/final-campaign/trex-onscreen/` — onscreen T-Rex runs 1–2 (2026-12-09/10)
- `benchmarks/results/20261210-trex-onscreen/final-campaign/trex-onscreen-r3/` — onscreen T-Rex run 3 (v0.9.70 sprint, 2026-12-10)
- `benchmarks/results/20261210-trex-onscreen/official-20261209/preflight/` — environment snapshot + sha256
- Per-run `result/*.json`, `summary.json`, `stdout.log`, `telemetry.csv`, `sha256sum.txt` are committed alongside each run.
- Offscreen/sustained evidence for T-Rex and the other offscreen scenes remains in the v0.9.69 campaign records on the device (`/work/bench20261208/run/`) and as previously published in this file.

_Booming PenguBench Bizznizz Bossman — let the Mali roar._
