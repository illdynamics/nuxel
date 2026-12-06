# NUXEL PERF18U — status (agent session 1)

## DONE
- Reconcile: offline branch == parent cs/perf18o + 1 watchdog/Home commit (clean).
- Deployed offline fixes to LIVE device via canonical nuxel-deploy-live.py:
  - display_lockd.py (native 5s display-off lock watchdog) -> /usr/lib/nuxel/nuxel-bridge/
  - api.py, pwa js app.js/apps.js/launcher.js/sw.js
  - restarted nuxel-http-bridge; VERIFIED `nuxel-display-lockd` thread running.
  - rollback: /var/lib/nuxel/live-deploy/rollback-20261206T224331Z
- Fixed packaging allowlist (display_lockd.py was missing from package-live.py).
- Reconciled gpu-manifest.json nuxel-decon.c SHA256 (perf18t 41cc6c06 DECON fix).
- 29/29 perf18d + 4/4 JS regressions pass.
- GPU binaries deployed == repo SHA256SUMS (libgallium 98b7bb62 coherency generation,
  phoc ebf06fa7 with wlr_nuxel_decon_authorize). No competing fb writer (phoc only).

## IN PROGRESS
- Native WebKitGTK build: ninja -j2 at /work/perf18s/webkit-source/build-gtk3,
  detached under init (pid ~93521), ~189/1264 this session, thermal ~78C, healthy.

## DIAGNOSED (not yet fixed)
- WebKit transport still `gpu-rendered-shm-presented` (DMA-BUF candidate, not active).
  linux-dmabuf protocol None because wlr_renderer_get_drm_fd()==-1 (surfaceless kbase).
  Fix = rebuild wlroots with full 5-patch stack (incl. fd-hoist + native-producer),
  gated on finishing WebKit build (avoid CPU/mem contention).
- Stremio exits: Flatpak GNOME runtime opens /dev/dri/card0 + renderD128 (VGEM) ->
  Permission denied (0600 root-only) + no libcuda; shell starts but webkitgtk-6.0
  webview crashes ("TypeError undefined is not a function"). Root cause: Flatpak
  sandbox lacks Mali kbase EGL vendor + /dev/dri is VGEM (must not impersonate GPU).

## NEXT
1. Let WebKit build finish (critical path, several hours).
2. Rebuild+deploy wlroots (fd-hoist) to enable linux-dmabuf DMA-BUF transport.
3. Route Stremio to kbase/panfrost EGL (not /dev/dri VGEM).
4. Endurance, 100-cycle matrix, reboot persistence, Stremio owner playback.
5. Release v0.9.40-beta finalization.
