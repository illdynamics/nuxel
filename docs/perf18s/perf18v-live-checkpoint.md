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

## Session progress (resume, 2026-12-07 CET)

### Done this session
- Reconcile: HEAD == task commit; +1 new commit (stage-gpu-egl-flatpak.sh portable
  atomic install fix). Origin/main is 3 merge commits ahead (PR #98/#99/#100),
  merge-base 3dcb953f already in main => merge will be clean.
- Rollback manifest captured: /var/lib/nuxel/perf18v-rollback-manifest/pre-*.sha256
  (libgallium 98b7bb62, libEGL 51911a45, phoc ebf06fa7, wlroots 95e039a7,
  webkit 15e6dc25, jsc c0af9802 — all stock/prior generation).
- Regression: fixed stage-gpu-egl-flatpak.sh GNU-only `mv -T` (used portable
  install(1)). 33 perf18d + 26 pwnage + 4 JS regressions ALL PASS.
- Bridge: nuxel-http-bridge active (MainPID 7244), nuxel-display-lockd thread
  (SPID 7554) running. phoc PID 6055. nuxel-bridge inactive (correct).
- Truthful GPU baseline: profile gpu-rendered-shm-presented, linux-dmabuf=None,
  WebKit transport=dmabuf-candidate (NOT active), Mali-G76 rendering PASS.
- App inventory enumerated (11 Flatpak + full native/PWA matrix).

### Remaining (gated on WebKit build)
- WebKit build at [232/1043] when paused; 2x clang++ workers active, thermal 69-79C.
- Next: finish build -> stage -> rebuild wlroots(5-patch)+Phoc(kbase-dmabuf) ->
  deploy -> verify linux-dmabuf != None -> activate profile -> qualify.
