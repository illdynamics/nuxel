# NUXEL — PROJECT BENCHMARK BIZZ NIZZ
## Ultimate native Linux vs Stock Android graphics performance showdown

**Repository:** https://github.com/illdynamics/nuxel
**Branch:** main
**Starting version:** v0.9.42-beta (verify current source and live version)
**Target:** Physical Samsung Galaxy S10+ SM-G975F / beyond2lte
**Processor:** Samsung Exynos 9820
**GPU:** ARM Mali-G76 MP12
**Architecture:** Native Linux aarch64
**Mandatory final deliverable:** `./scores.md`

> **Status at v0.9.70-beta:** the campaign is finalized. Official measured
> results and methodology live in [`scores.md`](../scores.md); completed vs.
> intentionally deferred tests are tracked in
> [`benchmarks/REMAINING-QUALIFICATION.md`](../benchmarks/REMAINING-QUALIFICATION.md).
> The reference tables and instructions below are retained as the campaign
> specification, not as a claim that every listed test was executed.

## 1. PRIMARY MISSION

Execute a complete, professional, reproducible graphics and system responsiveness benchmark campaign on our physical Nuxel S10+.

We have reached the reported PERF18V Level 4 graphics acceleration milestone, including native DECON presentation, hardware GPU rendering, DMA-BUF buffer transport and persistent acceleration across warm reboots.

Now we need to establish how fast Nuxel actually is.

Our primary objective is to compare Nuxel against published stock Samsung Android benchmark results on identical Exynos 9820 hardware, alongside other smartphones and native Linux mobile operating systems.

This is an ACTION AND RESULTS mission.

Do not merely produce an audit, theoretical performance estimates, installation instructions or a future testing plan. Actually download, build, install where necessary, execute and measure every applicable benchmark on the physical phone.

Save every measured score, comparison, qualification and outstanding limitation in the root-level `./scores.md`.

Do not stop the entire mission if one individual benchmark encounters a compatibility issue. Resolve it where safely possible, document any remaining blocker, and continue with all other benchmarks.

## 2. REPOSITORY AND LIVE DEVICE RECONCILIATION

Deep-analyze the current main branch and establish the actual installed device state.

Read and reuse the existing implementations, especially:

- `docs/perf18s/perf18v-live-checkpoint.md`
- `docs/perf18s/perf18v-final-boss-0.9.42.md`
- `PERF18-graphics-presentation.md`
- `tools/s10plus/a67/nuxel-gles-bench.c`
- `tools/s10plus/a67/nuxel-gpu-status`
- `tools/s10plus/a67/nuxel-graphics-profile` if present at that location; otherwise resolve its canonical path.
- `tools/s10plus/a67/wayland-surface-trace.py`
- `tools/s10plus/a69-nuxel-zc-present/diag/nuxel-dmabuf-import-stress.c`
- `tools/s10plus/a69-nuxel-zc-present/diag/nuxel-dmabuf-render-stress.c`
- `tools/s10plus/a69-nuxel-zc-present/phoc-integration/nuxel-surface-evidence.h`
- `tools/diagnostics/nuxel-perf-sample.py`
- `release/s10plus/gpu/graphics-profile.json`
- Existing benchmark scripts, release manifests and performance evidence.

Use the established SSH connection and existing native build environment on the S10+.

Run all actual benchmark workloads on the physical S10+, NOT on the MacBook, Fedora workstation, development container, GitHub runner or emulated hardware.

Verify:

- Repository commit SHA.
- Installed Nuxel version.
- Installed kernel version.
- Physical hardware model and SoC.
- Boot ID.
- Actual Mesa, EGL, GLES, WebKitGTK, JavaScriptCore, Phoc and wlroots versions and hashes.
- Installed graphics profile.
- Actual runtime graphics acceleration level.
- Actual panel resolution and refresh rate.
- Native DECON presentation backend.
- Actual Mali GPU device.
- RAM, storage, battery and thermal condition.

Use the actual installed `nuxel-gpu-status --json` and `--deep` diagnostics where applicable.

IMPORTANT: `/dev/mali0` is the actual GPU device. Do not mistake the VGEM render node at `/dev/dri/renderD128` for the physical Mali GPU.

If source and installed graphics components differ, report the discrepancy. Do not silently benchmark one generation while claiming results for another.

## 3. HARD SAFETY AND NON-REGRESSION RULES

Nuxel is finally running with hardware-accelerated graphics and DMA-BUF presentation. Preserve this working state.

This is fundamentally a benchmark mission, not a graphics redesign mission.

You are authorized to download, compile and run benchmark software, install necessary isolated dependencies, collect diagnostics and perform reversible benchmark-specific configuration.

You are NOT authorized by this prompt to:

- Flash or replace the kernel, BOOT, DTB, DTBO, modem firmware or recovery.
- Introduce Android userspace, Waydroid, libhybris or Android vendor graphics libraries.
- Replace our working Mesa, WebKit, Phoc or wlroots stack with incompatible distribution packages.
- Disable thermal protection, overclock hardware or modify voltage limits.
- Disable authentication, SELinux, application permissions or other security mechanisms.
- Interrupt our only management connection.
- Make permanent system changes merely to obtain higher benchmark scores.
- Merge, publish a release or version-bump Nuxel without separate authorization.

Preserve mobile networking, LTE, SIPC5, Wi-Fi, hotspot, Bluetooth, audio, touch, lockscreen, pattern unlock, PIN fallback, USB networking, SSH and all existing applications.

Never create a competing framebuffer owner.

Build benchmark-specific adaptations in an isolated directory and use scoped environment variables. Preserve our known-good production graphics stack.

## 4. SCIENTIFIC BENCHMARK METHODOLOGY

All results must be reproducible and honest.

For each benchmark:

1. Record the benchmark name, exact version, upstream commit and workload.
2. Record the graphics API and actual renderer.
3. Record rendering resolution, display resolution, fullscreen/windowed mode, VSync and frame-limiting behavior.
4. Perform at least one warm-up run followed by five measured runs where practical.
5. Record all individual scores, minimum, maximum, median, mean and variability.
6. Use the median as the headline result.
7. Monitor temperatures, CPU/GPU clocks, utilization, battery and throttling.
8. Return to comparable starting temperatures between runs.
9. Preserve actual benchmark output, screenshots where useful, and exit statuses.
10. Check visual rendering correctness and GL/EGL errors.

Ensure no unrelated compilation workloads, software updates or heavy background jobs distort the measurements.

Use the normal production configuration for headline results.

Any additional performance-tuned configuration must be separately labeled and must not replace the ordinary production results.

Disable verbose diagnostic tracing during timed benchmark runs unless its overhead has been measured and accounted for.

Never extrapolate FPS between resolutions. Never convert unrelated benchmark scores into equivalent GFXBench FPS.

A software-rendered result must never be reported as a hardware-accelerated result.

## 5. BENCHMARK 01 — GFXBENCH NATIVE ARM64

This is the highest-priority external benchmark.

Kishonti has released the actual GFXBench source code and assets:

https://github.com/Kishonti-Opensource/gfxbench

Historical results:

https://github.com/Kishonti-Opensource/GFXBench_and_CompuBench_results

Command-line documentation:

https://github.com/Kishonti-Opensource/gfxbench/blob/main/doc/common/running_from_command_line.txt

Download the official upstream source and determine the supported Linux build configurations, dependencies, benchmark IDs and required data assets.

Build a native aarch64 Linux executable compatible with Nuxel's Mesa/Panfrost/kbase EGL implementation.

Prefer a minimal command-line benchmark executable if the full Qt GUI introduces unnecessary dependencies.

Use the appropriate supported EGL/Wayland, pbuffer or surfaceless offscreen implementation.

If required, implement a minimal benchmark-specific Linux EGL platform adaptation without modifying the workload, shaders, scene complexity, assets, precision, frame sequence or scoring algorithm.

Any adaptation must preserve workload equivalence and be documented.

Actually execute the following benchmarks:

| Benchmark | API | Mode | Stock Android reference |
|---|---|---|---:|
| T-Rex | OpenGL ES 2.0 | 1920×1080 Offscreen | 96 FPS |
| T-Rex | OpenGL ES 2.0 | Onscreen | 58 FPS |
| Manhattan | OpenGL ES 3.0 | 1920×1080 Offscreen | 67 FPS |
| Manhattan ES 3.1 | OpenGL ES 3.1 | 1920×1080 Offscreen | 67 FPS |
| Manhattan | OpenGL ES 3.0 | Onscreen | 53 FPS |
| Manhattan ES 3.1 | OpenGL ES 3.1 | Onscreen | 37 FPS |
| Car Chase | Matching upstream API | 1920×1080 Offscreen | 43 FPS |
| Car Chase | Matching upstream API | Onscreen | 23 FPS |
| Aztec Ruins Normal Tier | Matching upstream API | Offscreen | Verify reference |
| Aztec Ruins High Tier | Matching upstream API | 2560×1440 Offscreen | 17 FPS |

The first four benchmarks are mandatory priority targets. The remaining benchmarks provide additional graphics coverage.

Source for stock Android references:

https://www.notebookcheck.nl/Kort-testrapport-Samsung-Galaxy-S10-Smartphone.410671.0.html

Check exact benchmark variants, graphics APIs and historical workload equivalence before calculating percentages.

For onscreen comparisons, check the original Android rendering resolution against the actual Nuxel rendering resolution. Do not call them directly comparable when the resolutions differ materially.

Record:

- Total frames rendered.
- Official benchmark FPS.
- Total benchmark duration.
- Frame-time distributions if available.
- Rendering dimensions.
- GPU renderer.
- Rendering correctness.
- Thermal behavior.
- All five individual measured runs.

Calculate comparable improvement percentages using:

`Improvement % = ((Nuxel FPS / Android FPS) - 1) × 100`

If the native ARM64 build proves impossible despite reasonable implementation effort, document the exact blocker, failed commands, error messages and missing capability.

Do not substitute an imitation T-Rex workload and call it GFXBench.

## 6. BENCHMARK 02 — HISTORICAL SMARTPHONE SHOWDOWN

Create a dedicated leaderboard in `./scores.md` using the actual measured GFXBench T-Rex 1080p Offscreen result.

Starting historical references:

| Phone | SoC | T-Rex 1080p Offscreen |
|---|---|---:|
| Apple iPhone XS Max | Apple A12 Bionic | 226 FPS |
| OnePlus 7 Pro | Snapdragon 855 | 166 FPS |
| OnePlus 6T | Snapdragon 845 | 152 FPS |
| Samsung Galaxy S9+ | Exynos 9810 | 147 FPS |
| Google Pixel 3 XL | Snapdragon 845 | 140 FPS |
| Huawei Mate 20 Pro | Kirin 980 | 120 FPS |
| Samsung Galaxy S10+ Stock Android | Exynos 9820 | 96 FPS |
| Samsung Galaxy S10+ Nuxel | Exynos 9820 | ACTUALLY MEASURE |

Verify every historical reference against its original source before publishing.

Record benchmark version, API, test variant and device chipset. Distinguish cross-API results, such as Metal versus OpenGL ES, from strictly equivalent GLES comparisons.

Sort the final comparable leaderboard from fastest to slowest.

Calculate:

- Nuxel percentage of stock Android performance.
- Nuxel performance improvement or regression.
- Nuxel position among comparable historical devices.
- Absolute FPS difference versus each reference device.

Do not rank Nuxel using the unrelated 218.8 FPS custom GLES2 benchmark.

## 7. BENCHMARK 03 — GLMARK2 ES2 WAYLAND

Official source:

https://github.com/glmark2/glmark2

Determine whether a compatible native Fedora aarch64 package is available.

If necessary, build directly from upstream using the Wayland GLES2 flavor.

Example build configuration, adjusted to the actual upstream version:

```bash
meson setup build -Dflavors=wayland-glesv2
ninja -C build
```

Execute the complete standard benchmark suite through the actual Nuxel Wayland compositor.

Required variants:

- Default standard benchmark configuration.
- 800×600 onscreen.
- 1280×720 onscreen, if supported.
- 1920×1080 offscreen.
- Native display fullscreen.
- A 1920×1080 onscreen render target where technically supported.

Use documented benchmark flags and inspect `--help` before execution.

Verify actual drawable pixel dimensions because Wayland scaling or fullscreen constraints may alter requested dimensions.

Collect:

- Overall GLMark2 score.
- Every individual scene score.
- Individual scene FPS.
- Renderer and API.
- Presentation mode.
- Actual resolution.
- VSync behavior.
- CPU/GPU utilization.
- Thermal and sustained performance.

Compare results against publicly documented native Linux results where benchmark versions, backends, workloads and resolutions match.

Search relevant results for:

- postmarketOS.
- Mobian.
- Ubuntu Touch.
- Sailfish OS.
- Other Exynos Linux mobile implementations.
- Other Panfrost-powered devices.

Prioritize same-device and same-GPU comparisons.

Mark missing or incompatible reference results explicitly.

## 8. BENCHMARK 04 — NUXEL RAW GLES2 GPU THROUGHPUT

Reuse the existing benchmark:

`tools/s10plus/a67/nuxel-gles-bench.c`

Our historical result is 218.8 FPS.

Find the original benchmark evidence and recover the exact command, duration, resolution, source revision and renderer used for that result.

The existing benchmark accepts:

```bash
nuxel-gles-bench --seconds N --size N --label TEXT
```

It renders an offscreen fullscreen shader into a square FBO with `glFinish()` per frame. It is not a GFXBench or panel FPS measurement.

Compile the benchmark natively if the installed executable is unavailable or stale.

Run:

- 256×256.
- 512×512.
- 1024×1024.
- 1536×1536.
- 1920×1920.
- 2048×2048.

At each resolution, run a suitable warm-up followed by five measured runs of 30 seconds.

Additionally, run the exact historical configuration and a sustained series of up to 120-second runs at the historical resolution.

Use the actual production Mali EGL environment.

Verify that the output identifies Mali-G76/Panfrost and contains:

- `gl_error=0x0`.
- Valid rendered pixel output.
- Correct measured duration.
- Actual frame count.
- Actual measured FPS.

If safe, perform a separately scoped llvmpipe software-rendering control at a reasonable resolution.

Calculate the hardware-versus-software rendering speedup only for identical workloads and dimensions.

Do not change the production compositor to software rendering to perform this control.

Report whether the previous 218.8 FPS result was reproduced, exceeded or not comparable.

## 9. BENCHMARK 05 — SPEEDOMETER 3

Official benchmark:

https://browserbench.org/Speedometer3.1/

Also test the original Speedometer 3.0 version if available for historical comparability.

Run the benchmark inside Nuxel's actual production WebKitGTK browser or production-equivalent WebKit host.

Verify that the process is using the correct installed WebKit and JavaScriptCore libraries, not an unrelated system or development build.

Run:

- Speedometer 3.0.
- Speedometer 3.1.
- Any newer stable version separately if available.

Never mix scores from different benchmark versions.

Run each selected version five times under comparable conditions.

Record:

- Official overall score.
- All individual benchmark results where available.
- Mean and median.
- Run-to-run variation.
- JavaScriptCore version.
- WebKit version.
- Viewport dimensions.
- GPU acceleration state.
- CPU utilization.
- Memory usage.
- Temperature.

If Firefox or Chromium is already supported on Nuxel, optionally run the same benchmark there for comparison.

Do not present an alternative browser result as the Nuxel production WebKit result.

Speedometer measures actual web application responsiveness, not pure GPU performance.

## 10. BENCHMARK 06 — WEBGL AQUARIUM

Use the original WebGL Aquarium benchmark:

https://webglsamples.org/aquarium/aquarium.html

Download a pinned copy of the benchmark and required assets when practical, then serve them locally to remove network variability.

Run it in our actual production WebKitGTK graphics environment.

Verify that WebGL uses the real Mali GPU and does not fall back to a software renderer.

Test:

- 100 fish.
- 500 fish.
- 1,000 fish.
- 5,000 fish.
- 10,000 fish.
- 20,000 fish.
- Higher supported fish counts where stable.

Use the original benchmark controls or a separately documented reproducible harness.

Keep resolution, canvas pixel size, DPR, scene settings and rendering quality consistent.

Perform at least 60 seconds of measurement per fish-count configuration after warm-up.

Record:

- Average FPS.
- Median frame time.
- 1% low FPS, using a documented calculation.
- p95 and p99 frame times.
- GPU utilization.
- CPU utilization.
- Memory consumption.
- Thermal behavior.
- Dropped or missed frames.
- Actual WebGL renderer.

Determine the maximum supported fish count at which Nuxel maintains approximately:

- 60 FPS.
- 45 FPS.
- 30 FPS.

Distinguish browser `requestAnimationFrame` timing from actual display presentation.

Also perform a sustained 15-minute Aquarium workload at the highest practical stable configuration.

## 11. BENCHMARK 07 — NUXEL BUTTERSMOOTH SUSTAINED FRAME PACING

This is one of the most important parts of the mission.

We need to establish that the smoothness of our new graphics stack persists, instead of being smooth for the first few seconds and becoming sluggish later.

Measure actual presented frames through the production Phoc/wlroots/native DECON pipeline.

Reuse the existing runtime evidence sources:

- `/run/nuxel-surface-evidence.json`
- `/run/nuxel-zc-present.json`
- Existing GPU status and native DECON diagnostics.
- `tools/diagnostics/nuxel-perf-sample.py`
- Existing Wayland presentation diagnostics.
- Relevant kernel and compositor error counters.

Run a minimum one-hour sustained workload that includes:

- Repeatedly opening and closing the application drawer.
- Repeated vertical drawer scrolling.
- Horizontal swipes where supported.
- Opening and closing applications.
- Switching between applications.
- WebKit-based interface animations.
- Native GTK3 applications.
- Native GTK4 applications.
- Web browsing and scrolling.
- Continuous animation workloads.
- Idle periods and subsequent resumption.
- Repeated rendering load changes.

Use reproducible automation through supported mechanisms. Do not bypass the lockscreen or authentication to automate tests.

Run shorter dedicated tests for each individual workload in addition to the one-hour combined endurance test.

Collect measurements for:

- First 5 seconds.
- First 30 seconds.
- First minute.
- 5 minutes.
- 10 minutes.
- 15 minutes.
- 30 minutes.
- 45 minutes.
- 60 minutes.

Record actual:

- Presented FPS.
- Client-generated FPS.
- Compositor-completed output frames.
- p50, p90, p95 and p99 frame times.
- 1% low and 0.1% low FPS.
- Missed presentation deadlines.
- Jank events.
- Longest frame time.
- CPU utilization.
- GPU utilization.
- GPU and CPU frequencies.
- Process PSS and USS.
- DMA-BUF counts and buffer lifetimes where observable.
- GPU allocation behavior.
- File descriptor counts.
- Thermal throttling.

For a verified 60 Hz panel, use 16.67 ms as the nominal frame-time budget.

Use 33.33 ms, 50 ms and 100 ms as additional stutter thresholds.

For any other verified refresh rate, calculate the appropriate frame budget.

IMPORTANT: Our existing per-surface evidence snapshots are periodically flushed aggregate counters. They are excellent for DMA-BUF provenance but cannot independently establish accurate per-frame p99 latency or 1% lows.

Use actual timestamped presentation feedback or verified native DECON completion instrumentation for those metrics.

Do not fabricate frame-time percentiles by treating one-second aggregate counter changes as individual frame timings.

Determine whether performance remains stable throughout the entire hour.

Explicitly compare early and late performance under the SAME repeated workload.

If sustained performance degrades, report the first point of degradation and correlate it with memory, buffer reuse, GPU clocks, CPU clocks, thermals, compositor state and presentation errors.

## 12. BENCHMARK 08 — DMA-BUF AND ZERO-COPY ENDURANCE

Prove that our acceleration stack remains active while running the benchmark suite.

Inspect generation-bound evidence using the actual boot ID, compositor PID, client PID, surface ID and surface generation.

Record per-surface deltas for:

- `dmabuf_commits`
- `shm_commits`
- `unknown_commits`
- `imported_commits`
- `import_failures`
- `draws`
- `completed`
- `discarded`
- `dmabuf_draws`
- `dmabuf_completed`

Run the existing native DMA-BUF import and rendering stress tools using their actual supported arguments.

Target at least:

- 3,000 cycles.
- 10,000 cycles.
- 50,000 cycles where safe and stable.
- Cross-process export/import pixel correctness.
- Buffer allocation and reuse stress.
- Long-duration resource stability.

Verify:

- Correct buffer contents.
- Correct synchronization.
- No unexpected EGL errors.
- No SYSMMU/IOMMU faults.
- No GPU resets.
- No unbounded memory growth.
- No file descriptor leaks.
- No competing framebuffer writers.
- No unexpected fallback to software rendering or CPU presentation.

Separately qualify the Home interface, native GTK3/GTK4 applications, browser workloads and applicable Flatpak applications.

Do not infer that every application uses zero-copy simply because Home qualifies at Level 4.

Separate:

- GPU hardware rendering.
- Client-side buffer transport.
- Compositor import and drawing.
- Native DECON presentation.
- Additional GPU blits.
- CPU pixel copies.
- Hardware video decoding.

The existing surface-evidence implementation reports CPU readbacks and buffer releases as null when they are not instrumented.

Treat null as UNKNOWN, never as zero.

Where safe and practical, use additional bounded measurements to establish the remaining copy-path evidence.

SHM used for cursors, software-only applications or unrelated IPC must be distinguished from SHM used for the accelerated application's main frame buffers.

## 13. BENCHMARK 09 — REAL-WORLD STREMIO PERFORMANCE

Use the installed Stremio application as our practical multimedia graphics workload.

Test authorized playback of Parks and Recreation at 1080p if available.

Alternatively, use an authorized, known-good local 1080p media file with documented codec, bitrate and frame rate to establish a controlled baseline.

Test for at least 30 minutes.

Measure:

- Actual source video resolution.
- Source frame rate.
- Codec.
- Decoder implementation.
- Hardware versus software decoding.
- Actual rendered and presented frames.
- Dropped video frames.
- Audio/video synchronization.
- CPU utilization.
- GPU utilization.
- Memory consumption.
- Thermal behavior.
- Seeking responsiveness.
- Fullscreen transitions.
- Wayland transport.
- DMA-BUF usage where applicable.

Verify the actual Flatpak runtime, WebKitGTK ABI, EGL provider and libmpv behavior.

Do not assume the host's qualified graphics stack automatically applies to every Flatpak process.

Hardware-accelerated presentation does not prove hardware video decoding.

Preserve the existing MFC firmware and hardware decoding safety guards.

If Stremio requires user authentication, do not access or expose credentials. Complete the other benchmarks and mark the owner-dependent test appropriately.

## 14. ADDITIONAL BENCHMARKS

Where safely supported, also execute:

**MotionMark:** Web animation and graphics responsiveness.

https://browserbench.org/MotionMark/

**JetStream 2:** JavaScript and WebAssembly performance.

https://browserbench.org/JetStream/

**vkmark:** Only if a real hardware Vulkan implementation is available. A software Vulkan implementation must be reported separately.

**Idle resource benchmark:** Five minutes of ordinary Home-screen idle CPU, GPU, PSS and battery consumption.

**Application launch responsiveness:** Cold and warm launch times for representative native, WebKit and Flatpak applications.

**Thermal endurance benchmark:** Repeat a selected high-load GPU workload over a 30-minute period and compare initial performance against sustained performance.

These are supplemental benchmarks and must not delay or replace the mandatory primary benchmarks.

## 15. MANDATORY REPORT — ROOT-LEVEL ./scores.md

Create the following file in the actual repository root:

`./scores.md`

Title:

# Nuxel Performance & Graphics Benchmark Results

Include the actual testing date, source commit, installed version, device identity and complete test methodology.

Required sections:

### A. Executive summary

Headline performance scores, graphics acceleration qualification, Android comparison and overall benchmark verdict.

### B. Hardware and software configuration

Complete relevant hardware and software provenance.

### C. Nuxel vs Stock Samsung Android

| Benchmark | Android FPS | Nuxel median FPS | Difference | Improvement % | Comparable? |
|---|---:|---:|---:|---:|---|
| T-Rex 1080p Offscreen | 96 | | | | |
| T-Rex Onscreen | 58 | | | | |
| Manhattan 1080p Offscreen | 67 | | | | |
| Manhattan ES 3.1 Offscreen | 67 | | | | |
| Manhattan Onscreen | 53 | | | | |
| Manhattan ES 3.1 Onscreen | 37 | | | | |
| Car Chase Offscreen | 43 | | | | |
| Car Chase Onscreen | 23 | | | | |
| Aztec Ruins | Verify | | | | |

Populate every cell with measured information or an explicit unavailable status.

### D. Historical smartphone leaderboard

Verified T-Rex results, ranked according to comparable scores.

### E. Native Linux graphics comparison

GLMark2 results compared against relevant native Linux devices.

### F. Raw Nuxel GPU benchmark

All custom GLES2 scores and comparison against our historical 218.8 FPS result.

### G. Browser performance

Speedometer, MotionMark, JetStream and applicable browser comparisons.

### H. WebGL performance

Aquarium fish-count scaling and sustained performance results.

### I. ButterSmooth endurance

Actual frame-time distributions and performance over the full one-hour test.

### J. DMA-BUF and zero-copy qualification

Per-application transport, rendering, presentation and available copy-path evidence.

### K. Multimedia performance

Stremio and controlled media playback results.

### L. Thermal, battery and resource usage

Initial versus sustained performance, clocks, temperatures, utilization, memory and power measurements.

### M. Individual benchmark runs

Every individual measured score, not just the headline median.

### N. Graphics capability matrix

| Application | Hardware GPU | DMA-BUF | SHM main frames | Native DECON | CPU pixel copy evidence | Persistent |
|---|---|---|---|---|---|---|
| Nuxel Home | | | | | | |
| GTK3 | | | | | | |
| GTK4 | | | | | | |
| WebKit Browser | | | | | | |
| WebGL Aquarium | | | | | | |
| GLMark2 Wayland | | | | | | |
| GFXBench Onscreen | | | | | | |
| Stremio | | | | | | |

Use measured values and explicit qualification statuses.

### O. Final benchmark verdict

State explicitly:

- Did Nuxel beat the published stock Android T-Rex reference?
- Did Nuxel beat the published stock Android Manhattan references?
- Which comparable historical phones did Nuxel outperform?
- How does Nuxel compare against other native Linux implementations?
- Is Nuxel achieving sustained 60 FPS-class UI responsiveness?
- Is Level 4 acceleration still active after sustained workloads?
- Is DMA-BUF presentation persistent?
- Which paths have independently verified zero CPU pixel copying?
- Is there any remaining sustained performance degradation?
- What remains the primary measured performance bottleneck?

Use these statuses consistently:

- PASS
- FAIL
- BLOCKED
- NOT TESTED
- NOT COMPARABLE

Do not claim universal superiority over Android from one benchmark.

## 16. RAW EVIDENCE AND REPRODUCIBILITY

In addition to `./scores.md`, create an organized evidence directory:

`./benchmarks/results/<date>-<commit>/`

Recommended contents:

- `environment.json`
- `hardware.json`
- `results.json`
- `gfxbench/`
- `glmark2/`
- `gles2/`
- `speedometer/`
- `aquarium/`
- `frame-pacing/`
- `dmabuf/`
- `media/`
- `thermal/`
- `regression/`
- `SHA256SUMS`

Save sanitized raw outputs, CSV or JSON measurements, command logs and reproducibility instructions.

Create lightweight reusable benchmark scripts under `./tools/benchmarks/` where appropriate.

Do not commit enormous third-party build trees, credentials, personal media, private traces, subscriber identifiers or unnecessary binary assets.

Keep large or sensitive evidence local and reference its sanitized manifest.

The root-level `./scores.md` must remain a complete, readable report suitable for eventual publication on GitHub.

## 17. FINAL NON-REGRESSION VERIFICATION

After all benchmarks:

- Stop benchmark processes.
- Remove temporary overrides.
- Restore original screen timeout and brightness settings.
- Verify the original production graphics configuration.
- Confirm Level 4 status using fresh runtime evidence.
- Confirm normal UI operation and touch responsiveness.
- Confirm Wi-Fi, mobile networking and SSH remain operational.
- Check for new failed systemd services.
- Check for compositor crashes and GPU faults.
- Verify no unexpected software-rendering fallback.
- Verify no uncontrolled benchmark services remain running.
- Verify the normal lockscreen and secure unlock mechanisms remain intact.

If a reboot is separately authorized, repeat essential graphics qualification and a representative benchmark after reboot.

Do not report reboot persistence as newly measured if no reboot was actually performed during this mission.

## 18. FINAL DELIVERY

Finish the actual benchmark campaign.

Write and verify `./scores.md`.

Copy the results from the live device back into the real development repository if the workloads were executed remotely.

Ensure the final report contains real measurements rather than placeholders or estimated scores.

Inspect the repository diff and ensure all generated changes are limited to benchmark tooling, benchmark reports and sanitized evidence.

Do not overwrite existing unrelated modifications.

Leave the benchmark deliverables ready for Git review. Do not push or merge into main without authorization.

Finish your response with the following concise scorecard:

- GFXBench T-Rex Offscreen: ___ FPS
- GFXBench T-Rex Onscreen: ___ FPS
- GFXBench Manhattan Offscreen: ___ FPS
- GFXBench Manhattan ES 3.1 Offscreen: ___ FPS
- GLMark2 ES2 Wayland: ___
- Nuxel raw GLES2: ___ FPS at ___ resolution
- Speedometer 3.1: ___
- WebGL Aquarium 1,000 fish: ___ FPS
- WebGL Aquarium 10,000 fish: ___ FPS
- Maximum fish count at 60 FPS: ___
- Sustained Nuxel UI presented FPS: ___
- Sustained UI p99 frame time: ___ ms
- DMA-BUF stress cycles passed: ___
- Home SHM frame commits: ___
- Stremio dropped frames: ___
- Stock Android relative performance: ___%
- Final graphics acceleration level: ___/4
- Final verdict: ___

Replace every blank with actual measured results or the appropriate explicit unavailable status.

The goal is not to manufacture impressive numbers. The goal is to establish exactly how impressive Nuxel really is.

ONE MISSION. REAL HARDWARE. REAL BENCHMARKS. REAL SCORES.

LET'S GET THIS BENCHMARK BIZZ NIZZ DONE. 🐧
