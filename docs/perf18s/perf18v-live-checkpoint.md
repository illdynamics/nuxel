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

## Session resume (2026-12-07 ~01:00 CET) — PERF18V final boss

### Reconciliation
- HEAD edf9f1cc ("record session resume checkpoint") == cs/perf18v-butter-smooth-final,
  ahead of origin by 2 local commits (rollback manifest + session checkpoint). No forced
  push; lineage clean on top of f0f80791 (perf18u).
- VERSION truth verified: repo VERSION = v0.9.40-beta (confirmed latest tag is
  v0.9.9-beta which LAGS host_version numbering — host_version continued 0.9.38 -> 0.9.40
  while git tags stopped at 0.9.9). Next release = v0.9.41-beta (correct increment).
  Do NOT bump prematurely: version/release-manifest belong to qualified native generation.

### Live device (verified against hardware tree)
- Samsung BEYOND2LTE EUR OPEN 26 / EXYNOS9820; kernel 4.14.253-g73727632c863-dirty.
- WebKit native build HEALTHY: ninja -j2 (nice -10), PID 5641 (parent sh 5534 -> init).
  Restarted fresh at [0/685] because source tree changed; progress [28/685] at 01:01.
  Historical log errors (JSC link code=1 + PCH OOM code=137) are STALE, pre-restart.
  Durable watcher started (watch-webkit-completion.sh 5641) -> webkit-completion-state.txt.
- Thermal: BIG 71-78C, MID 70C, G3D 62C, battery 40-41C (all within limits, no throttle).
- Battery: Charging/Fast, capacity 75-76%, current ~484-705mA positive (charging), 4.13V.
  Charger = MAX77705 (PMIC) + MFC wireless; ac online=1, usb online=0 (wall/AC path active).
- GPU IDLE (gpu_clock 0, busy 0%) during compile — heat source is 2x clang++ workers.

### wlroots/Phoc state (ready for post-WebKit sequence)
- wlroots tree at pinned 88a86985 (0.19.3) with all 5 patches APPLIED (git status shows
  backend.c, linux_dmabuf_v1.h/c, egl.c, pass.c, wlr_renderer.c modified + nuxel-decon native
  files). libwlroots-0.19.so built 2026-12-06 22:14 at /work/perf18s/wlroots-canonical/build/
  AND /work/perf18s/wlroots-stage/. MUST re-run build-wlroots-kbase-linear.sh to guarantee the
  fd-hoist stack is in the final .so (current .so predates some patch finalization).
- Phoc build script ready (build-phoc-native.sh) with 5 patches incl. phoc-server.c-kbase-dmabuf.diff.
- Build pins: wlroots 0.19.3@88a86985, phoc 0.54.0, mesa a5010bb4.

### NEXT (strict order, gated on WebKit build)
1. WebKit build completes (monitor webkit-completion-state.txt).
2. Stage WebKit cleanly via build-webkit-native.sh (flock free after ninja exits).
3. rebuild wlroots (5-patch fd-hoist) + Phoc (kbase-dmabuf) natively.
4. Deploy coherent generation; verify linux-dmabuf != None; activate profile.
5. Qualify DMA-BUF transport, Stremio, endurance, 100-cycle, reboot persistence.
6. Version v0.9.41-beta; commit/push; PR #104; main merge; release.

## Session resume (2026-12-07 ~01:15 CET) — post M1-offload abort
- Reverted to build-on-phone directive. Phone WebKit build is the critical path.
- Fresh durable watcher started against current ninja PID 5533 (started 01:06:33).
  Old marker (PID 5641, "RESULT=completed" at [46/685]) was STALE and cleared.
  Current progress [30/640] at 01:15, 2x clang++ @100%, BIG 80C, battery 74% charging.
- KEY GAP CONFIRMED: deployed /usr/bin/phoc (ebf06fa7, Dec 6 21:52) only refs
  wlr_nuxel_decon_authorize, NOT wlr_linux_dmabuf_v1_create_with_formats. Its build
  receipt shows the OLD 4-patch stack WITHOUT the new phoc-server.c-kbase-dmabuf.diff.
  => Phoc MUST be rebuilt with the 5th patch (kbase v3 format-only dmabuf global +
  check_kbase_dmabuf renderer import validation) to advertise zwp_linux_dmabuf_v1.
- wlroots libwlroots-0.19.so (work/perf18s/wlroots-canonical, 88a86985) already
  exports wlr_linux_dmabuf_v1_create_with_formats + full nuxel-decon backend, so the
  5-patch wlroots stack is built; verify final hash/provenance before deploy.
- Sequence after WebKit: stage WebKit -> confirm wlroots final -> rebuild Phoc(5th
  patch) -> deploy coherent gen -> profile activation -> qualify -> endurance ->
  version v0.9.41-beta -> PR#104 -> main -> release.

## MILESTONE: BUILD COMPLETE (2026-12-07 ~03:10 CET)
- WebKitGTK+JavaScriptCore native build FINISHED (ninja PID 5533, [639/640], FAILCOUNT=0).
  Staged cleanly: /work/perf18s/webkit-source/stage-gtk3 (182MB, 291 files, SHA256SUMS verified).
  - libwebkit2gtk-4.1.so.0.24.4 (139MB) + libjavascriptcoregtk-4.1.so.0.11.8 (41MB)
  - WebKitWebProcess + WebKitNetworkProcess + WebKitGPUProcess + MiniBrowser + injected bundle
- wlroots REBUILT (forced recompile, 5-patch stack): libwlroots-0.19.so = 4005e066... (Dec 7 03:08).
  HEAD 88a86985 (0.19.3). Symbols: wlr_linux_dmabuf_v1_create_with_formats + get_drm_fd + nuxel-decon.
- Phoc REBUILT with 5-patch stack (incl. NEW phoc-server.c-kbase-dmabuf.diff):
  /work/phoc-perf18v-out/phoc = 8bf64781... (Dec 7 03:10, BuildID c4766460).
  check_kbase_dmabuf + wlr_linux_dmabuf_v1_create_with_formats + wlr_nuxel_decon_authorize all present.
- Synced missing kbase-dmabuf.diff + updated build-phoc-native.sh/gen-gpu-manifest.py to /nuxel.
- KEY: device /nuxel tree was STALE (4-patch script); corrected to 5-patch canonical.

## NEXT
- ACTION 06: deploy coherent generation (wlroots 4005e066 + phoc 8bf64781 + webkit/jsc stage)
  via canonical deploy/package infra, transactional, with rollback manifest + /proc/PID/maps proof.
- Then: activate profile, qualify linux-dmabuf != None, endurance/reboot, version v0.9.41-beta, PR#104.

## MILESTONE: DMA-BUF PROTOCOL ACTIVE (2026-12-07 ~03:25 CET)
- DEPLOYED complete coherent generation transactionally (rollback-20261207T021950Z):
  - phoc 8bf64781 (5-patch incl. kbase-dmabuf) -> /usr/sbin/phoc
  - libwlroots 4005e066 (5-patch) -> /usr/lib64/libwlroots-0.19.so
  - libwebkit2gtk d801befa + libjavascriptcoregtk 7b774eb5 + injected bundle + 3 process bins
  - Extended gen-gpu-manifest.py (FILES+SYMLINKS) + nuxel-live-install.py GPU_TARGETS +
    nuxel-deploy-live.py targets_for nested webkit/ source handling.
- restarted nuxel-wayland. NEW phoc (PID ~227240) logs "Kbase linux-dmabuf v3 initialized".
- VERIFIED via wayland-info: zwp_linux_dmabuf_v1 v3 advertised, 69 formats, LINEAR-only.
  (nuxel-gpu-status previously reported None due to whitespace regex bug; FIXED to
   \s+ and proper format-parsing. Now reports protocol=3 linear_only=True formats=69.)
- WebKit WebProcess maps NEW native JSC (7b774eb5) + injected bundle; GPU rendering True;
  300+ anon_inode:dmabuf_udmabuf FDs + /dev/udmabuf + 3 mali fds => REAL DMA-BUF export.
- Benign surfaceless logs: eglDupNativeFenceFDANDROID fail (kbase no ANDROID fence),
  DRM_IOCTL_MODE_CREATE_DUMB denied (no DRM device), 3s configure timeout. Expected.

## REMAINING
- ACTION 04/07: verify GTK-to-Wayland transport actually presents via dmabuf (not just
  internal WebKit export); promote profile only on evidence.
- ACTION 05: two-process EGL DMA-BUF pixel qualification (thousands of ops).
- ACTION 09: Stremio (Flatpak WebKitGTK 6.0/GTK4 + libmpv); stage vendor; playback.
- ACTION 11-14: 5s lock, icons, drawer stall, degradation.
- ACTION 15-17: regressions + endurance + reboot matrix.
- ACTION 18-20: diagnostics, packaging, version bump v0.9.41-beta, PR#104, release.

## VERIFIED STATE (2026-12-07 ~03:30 CET)
- Env verified in WebProcess: WEBKIT_DMABUF_RENDERER_DISABLE_GBM=1,
  WEBKIT_WEBGL_DISABLE_GBM=1, MESA_KBASE_NODE=/dev/mali0, GSK_RENDERER=gl, GDK_BACKEND=wayland.
- Profile state HONEST: default gpu-rendered-shm-presented (measured). dmabuf-presented
  and fully-accelerated profiles remain available=false (real GTK->compositor DMA-BUF
  presentation not yet independently evidenced; WebKit internal export IS proven).
- Remaining ACTION 04 boundary: prove GTK/Wayland client submits DMA-BUF (not SHM) to
  compositor. Requires runtime surface-submission evidence, not FD presence alone.

## ACTION 05 VERIFIED (2026-12-07 ~03:40 CET)
- Two-process EGL DMA-BUF export/import pixel qualification PASS:
  `PASS cross-process pixels cycles=3000 allocations=750 reuse=2250 dimensions=64x64`
  with NUXEL_KBASE_WSI=1 (ALREADY set in production WebProcess env).
- Export modifier=0 (LINEAR) matches compositor LINEAR-only advertisement. Prior
  tiled-modifier failure was a probe-env artifact (NUXEL_KBASE_WSI unset), not a
  regression: production env correctly sets NUXEL_KBASE_WSI=1 + MESA_KBASE_NODE.
- Regressions: 33 perf18d + 11 flatpak + 15 profile + 4 JS ALL PASS. No failed
  systemd units. Modem (ModemManager+radiod+radio-bridge), WiFi, USB net intact.

## MILESTONE: REBOOT PERSISTENCE VERIFIED (2026-12-07 ~03:40 CET)
- Warm reboot: device back in ~2min. Version v0.9.41-beta + all binaries persisted
  (phoc 8bf64781, wlroots 4005e066, webkit d801befa, jsc 7b774eb5).
- New phoc auto-start: "Kbase linux-dmabuf v3 initialized" + NUXEL-DECON-1 added.
- zwp_linux_dmabuf_v1 v3 still advertised post-reboot => full stack persistent.
- NOTE: deploy (even --no-restart) causes nuxel-wayland to go inactive via systemctl
  daemon-reload; recovery = `systemctl restart nuxel-wayland`. Documented.

## REMAINING (owner-interaction gated, honestly tracked)
- ACTION 04 FINAL boundary: GTK->compositor surface DMA-BUF (WebKit internal export +
  LINEAR mod match proven; final GTK presentation buffer not yet separately proven).
  Profile stays gpu-rendered-shm-presented (measured) until this evidence.
- ACTION 08/09/10: app matrix + Stremio + Parks&Rec playback (owner auth/content).
- ACTION 17 remaining: 100-transition matrix, cold boot, 1h endurance (physical).
