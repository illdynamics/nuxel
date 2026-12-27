# Project T-Rex — isolated native benchmark

Scope: **only** official GFXBench T-Rex 1080p Offscreen. This runbook supersedes bench.md for this mission, without deleting that broader plan.

## Verified upstream details

- Source revision: [89aa956f43836798d1eaaab8ec32d3dc8b02eead](https://github.com/Kishonti-Opensource/gfxbench/tree/89aa956f43836798d1eaaab8ec32d3dc8b02eead), product version 5.1.5.
- [Official descriptor](https://github.com/Kishonti-Opensource/gfxbench/blob/89aa956f43836798d1eaaab8ec32d3dc8b02eead/gfxbench40/resources/gfxbench_gl/config/gl_trex_off.json): gl_trex_off, Engine2, 1920x1080 offscreen, screenmode=1, play_time=56000, fps_limit=-1, fsaa=0, texture_type=Auto, original scene trex/scene_trex.xml.
- [CLI docs](https://github.com/Kishonti-Opensource/gfxbench/blob/89aa956f43836798d1eaaab8ec32d3dc8b02eead/doc/common/running_from_command_line.txt), [build docs](https://github.com/Kishonti-Opensource/gfxbench/blob/89aa956f43836798d1eaaab8ec32d3dc8b02eead/doc/gfxbench_gl_mainapp_build.txt). Upstream has eglpb in WindowFactory and an EGL pbuffer implementation. The native Linux build configuration and headless backend are candidates, NOT demonstrated on Nuxel.
- The checked-in descriptor is unmodified upstream BSD-3-Clause code/config, copyright 2005–2025 Kishonti Ltd; see upstream LICENSE. Assets are CC BY 4.0; fetch from upstream, do not duplicate them here.
- Native aarch64 uses PLATFORM=linux (upstream linux_arm64 is documented as cross-compiler-specific). Upstream Wayland CI uses ES3/system EGL configuration; the actual test descriptor requests ES2. Verify actual GLES context and effective rendering path; do not assume the compile-time flag proves the runtime API.

## Safety and preparation

Use a separate Git worktree on the Mac and an independent phone workspace. Never switch branches in an existing agent's working tree. NO REBOOT, shutdown, kernel flash, compositor restart, global package upgrades, replacement of system Mesa/EGL, clock/governor/thermal changes, or interference with existing WebKitGTK processes. Do not start a build or timed benchmark while existing builds are active. The helper is deliberately conservative; check actual memory, thermal headroom, free disk and active jobs independently. Do not run these commands as root unless an individual diagnostic genuinely needs it.

From the phone's isolated Nuxel checkout:

    bash tools/benchmarks/prepare-trex1080p.sh /work/nuxel-trex1080p --fetch-only

The upstream repository is large (GitHub reports ~1.7 GB repository size; checkout and builds can be larger). Check disk and use a safe download window. Source is pinned. Inspect local dependencies and build logs. When the phone is idle:

    bash tools/benchmarks/prepare-trex1080p.sh /work/nuxel-trex1080p --build

The helper does not install dependencies. Check cmake, C/C++, ninja/make, pkg-config, Python, SWIG, Java 17 if needed, Wayland/GL/EGL/GLES development headers, X11 headers, and upstream optional CUDA discovery; use isolated dependencies as needed. Do not install CUDA on Mali; disable unrelated optional build components only if build/source review establishes this does not change T-Rex. Inspect source and make minimal build/platform-only patches if the upstream candidate fails. Record patch files, exact commands and full receipts. Never change workload, shaders, textures, precision, duration, timing, frame count, scoring or assets. Do not use eglfbdev because the compositor owns the display. If eglpb fails, a minimal surfaceless EGL platform fix or a verified Wayland EGL context is permissible; adapt the launcher explicitly and document it, retaining the uncapped offscreen workload. Do not fake a working port.

## Execute and qualify

Set package to /work/nuxel-trex1080p/gfxbench/tfw-pkg. Use a unique evidence directory per run. Example (from the isolated checkout):

    python3 tools/benchmarks/trex1080p.py run --package /work/nuxel-trex1080p/gfxbench/tfw-pkg --phase validation --output benchmarks/results/t-rex-1080p/validation-01

Before continuing, verify actual benchmark process renderer (Mali-G76/Panfrost), OpenGL ES context and /dev/mali0 FD; verify real libraries, runtime resolution, official descriptor, original asset hashes, valid complete rendering with separately captured representative frames, no errors or cap. If the stock logs omit renderer or context, add minimal diagnostic-only logging at context creation, not a per-frame trace or workload patch. Do not claim that a separate EGL probe proves the benchmark renderer. Record qualification evidence. Keep debug tracing disabled during measured runs.

Run two warmups, ten independent measured runs with comparable start temperatures, then repeatedly run the same official test for at least 30 minutes without cooldown (gaps <=30 s between sustained runs). Use --phase warmup, measured, sustained and unique directories. Check temperatures, system workload, clocks, rendering correctness, and raw result per run; if a run is invalid retain and explain it, then replace it. The launcher records only its own child's output, official result JSON, run metadata, and lightweight telemetry. It terminates only its own benchmark child if timeout/concurrent compilation occurs. The automatic process check is not a substitute for operator monitoring or independent thermal/safety review.

The parser uses gfx_result.fps, not the frame-count score, requires test_id gl_trex_off and OK status, and checks count/FPS against the 56-second duration. Any schema differences must be investigated against upstream, never silently accepted. If official result format contains multiple rows, adapt only after verifying the primary FPS record in source and actual output.

## Report

Copy review.example.json into the evidence root as review.json. Fill each field with actual evidence paths/observations and list all attempts with valid true/false and reasons; directory paths are relative to review.json. The report generator deliberately refuses incomplete/unreviewed campaigns. Run:

    python3 tools/benchmarks/trex1080p.py report --review benchmarks/results/t-rex-1080p/review.json

This writes repository-root trex1080p-results.md. Review the report and append exact build commands, temperatures and thermal trends, frame correctness, exclusions, source/asset hashes, and a concise LinkedIn-ready score summary. Never call historical aggregate scores controlled same-phone measurements. Reference GL medians are from the committed GFXBench 5 extracts; Metal results and best scores must be separate. No ranking by the unrelated 218.8 FPS custom benchmark. No zero-copy/display or full-OS speed claim from offscreen FPS.

## Handoff

Commit the reviewed report, small raw evidence, manifest, reproducible patches and scripts to feat/benchmarks; avoid generated binaries, upstream checkout, giant assets, personal data and credentials. Leave PR draft until actual qualification. No merge or release/version bump. If blocked, preserve precise logs and update the placeholder with actual blockers.
