# PERF18U — LIVE CHECKPOINT (agent session 1)

Timestamp: 2026-12-06 ~23:48 CET

## Device identity (HONEST)
- Host `WIN-CLIENT` (spoofed hostname per owner note; device-model tree reports
  "Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820").
- kernel 4.14.253-g73727632c863-dirty #6 SMP PREEMPT aarch64.
- VERSION v0.9.40-beta (repo VERSION agrees).
- 7.4GB RAM (VM-class, not 8GB phone), 111GB root on /dev/sda31, no swap.

## COMPLETED THIS SESSION
1. Reconciled branch: offline HEAD e1a19d11 == parent cs/perf18o e3030c23 + 1 commit
   (watchdog lock-callback repair + launcher inventory preservation). Clean.
2. Deployed offline fixes to LIVE device via canonical nuxel-deploy-live.py:
   - display_lockd.py (native 5s display-off lock watchdog) -> /usr/lib/nuxel/nuxel-bridge/
   - api.py, pwa js app.js/apps.js/launcher.js/sw.js -> correct paths
   - rollback: /var/lib/nuxel/live-deploy/rollback-20261206T224331Z
   - restarted nuxel-http-bridge (NOT nuxel-bridge): api.py PID carries watchdog.
   - VERIFIED: `nuxel-display-lockd` thread running; display state owner=native-decon.
3. Fixed packaging allowlist gap: display_lockd.py was NOT in package-live.py
   allowlist -> added (commit 595eccd3).
4. Reconciled gpu-manifest.json wlroots native_sources SHA256 for nuxel-decon.c
   (changed by perf18t 41cc6c06 DECON fix). All 29 tests/perf18d pass now.
5. JS regressions pass (registry_noop, display_off_race, drawer_viewport_noop,
   drawer_scroll_guard).

## LIVE GRAPHICS STATE (nuxel-gpu-status, honest)
- profile active: `gpu-rendered-shm-presented` (GPU rasterization but SHM client
  transport — DMA-BUF NOT yet active).
- WebKit GPU rendering: True; transport: `dmabuf-candidate`.
- linux-dmabuf protocol: None (wlr_renderer_get_drm_fd()==-1 blocker persists).
- phoc: native-decon, frames_ok, one writer (pid 6244), DISPLAY_ON, 0 failures.
- /dev/dri/renderD128 = VGEM (NOT Mali). Mali = /dev/mali0 (0666) + panfrost/kbase.
- WebKit WebProcess FD pool: 158 fds / 117 dmabuf, STABLE (bounded pool, no idle leak).
- MFC (hw video decode): BLOCKED_GUARDED (separate, not done).

## STREMIO ROOT CAUSE (diagnosed)
- `flatpak run com.stremio.Stremio` exits 1 silently when run as root (no env).
- Correct launch (uid=1000 via systemd-run, WAYLAND_DISPLAY=wayland-0) gets further:
  - tray icon: StatusNotifierWatcher service unknown (non-fatal).
  - MESA: Opening /dev/dri/card0 + /dev/dri/renderD128 -> Permission denied (0600 root-only).
  - Cannot load libcuda.so.1; MESA-LOADER failed device info.
  - `webview` failed: "TypeError: undefined is not a function" then "stream ended".
- Root causes: (a) /dev/dri/* nodes are 0600 root-only (no udev rule), (b) renderD128
  is VGEM not Mali, (c) Stremio Flatpak GNOME runtime uses stock Mesa/vaapi path that
  expects /dev/dri/renderD128 (VGEM) rather than Nuxel kbase/panfrost.

## BUILD STATE
- Native WebKitGTK build running: ninja -C /work/perf18s/webkit-source/build-gtk3 -j2
  (nice -10, pid 93521). At ~173/1264 WebCore steps this session (progressing).
- Earlier `nuxel-perf18s-webkit-build.service` marked failed = OLD invocation (PCH OOM
  code=137); current ninja is a fresh healthy -j2 run. Do NOT kill it.
- 33GB free disk. Memory ~953MB free, load 15 (build contention, expected).

## NEXT (ordered)
1. Let WebKit build finish; do not compete with it.
2. ACTION 02: finish DMA-BUF transport (wlr_renderer_get_drm_fd / linux-dmabuf init).
3. ACTION 04: rebuild+deploy final wlroots/Phoc.
4. ACTION 03: verify Mesa coherency binary (SHA256SUMS libgallium=98b7bb62...) actually
   deployed vs golden-baseline rollback (phoc currently dede2878 golden, SHA256SUMS says
   ebf06fa7 — reconcile).
5. Stremio: fix /dev/dri exposure (udev) and/or route Stremio through kbase/panfrost.
6. Reboot persistence + endurance + 100-cycle matrix + Stremio owner playback.
