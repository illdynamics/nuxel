# PERF18V — LIVE CHECKPOINT (agent session, resume)

Timestamp: 2026-12-07 (CET)

## Device identity (verified hardware)
- Host `WIN-CLIENT` (spoofed hostname); device model tree: "Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820".
- kernel 4.14.253-g73727632c863-dirty #6 SMP PREEMPT aarch64.
- 7.4GB RAM, 111GB root /dev/sda31, no swap. 76G used / 32G avail.
- Mali = /dev/mali0; /dev/dri/renderD128 = VGEM (NOT Mali).

## Branch state
- HEAD 740dc7b7 == origin/cs/perf18v-butter-smooth-final == task-pinned commit.
- parent lineage clean (f0f80791 perf18u, no divergent work on main fetched).

## WebKit native build (CRITICAL PATH — RUNNING, HEALTHY)
- ninja -C /work/perf18s/webkit-source/build-gtk3 -j2 (nice -10), PID 5525(sh)->5624(ninja).
- Progress: [224/1043] at resume. Compiling WebCoreJSBindings UnifiedSource-*.cpp.
- 1x clang++ worker at ~99% CPU, ~20% mem. Thermal zone1 ~84C (monitored, not throttling).
- No lock file (.webkit-native-build.lock absent) => legacy/manual run, does NOT hold new flock.
- Historical log errors are stale (old PCH OOM code=137 + old 4535/6032, 77/1264 steps). Current run clean.
- Do NOT kill ninja. Do NOT start competing build. Worker count verified = 1 clang++ (j2 but WebCore PCH-heavy serializes).

## Planned sequence (STRICT ORDER)
1. Finish WebKit compile+link (let ninja complete; monitor).
2. Run staging cleanly via build-webkit-native.sh staging (after ninja exits => lock free).
3. Build wlroots 0.19.3 (build-wlroots-kbase-linear.sh, 5-patch stack) => libwlroots with fd-hoist + LINEAR + native DECON.
4. Build Phoc 0.54.0 against that wlroots (build-phoc-native.sh) => kbase-dmabuf server patch + wlr_nuxel_decon_authorize + wlr_linux_dmabuf_v1_create_with_formats.
5. Deploy coherent generation (nuxel-deploy-live.py / package-live.py / sync-gpu-release-assets.sh / gen-gpu-manifest.py).
6. Activate profile; qualify DMA-BUF transport; Stremio; endurance/reboot matrix.
7. Version v0.9.41-beta; commit/push; PR #104; main merge; release.

## Rollback manifest (capture BEFORE any production binary change)
- To be captured in next step before deployment.
