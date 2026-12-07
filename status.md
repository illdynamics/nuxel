# NUXEL PERF18W — status (Operation ButterSmooth Immortal, v0.9.42-beta)

## DONE (schema-2 native generation + PERF18W live fixes, 2026-12-07)
- Reconcile: feature branch cs/perf18w-buttersmooth-final-qualification at 0601703e
  (4 commits on top of base main 0bf90aba); PR #108 exists (DRAFT). Device
  reachable root@10.11.12.99, v0.9.42-beta aarch64.
- Schema-2 Phoc NATIVELY built + deployed on S10+ (sha256 74ada212..., BuildID
  64ab3e59), 7-patch stack incl. phoc-render-cpu-readback.diff (cpu_readback /
  buffer_releases instrumentation). Three warm reboots passed.
- FIXED (13.A): gen-gpu-manifest.py + release gpu-manifest.json now record the full
  7-patch Phoc inventory incl. phoc-render-cpu-readback.diff (42fc9061...). Added
  test_gpu_manifest.py::test_phoc_patch_inventory_matches_builder regression.
- FIXED (Stremio black-screen launch): tools/s10plus/nuxel-bwrap-compat.py now keeps
  socket fds on /proc/self/fd/N instead of dereferencing to magic `socket:[ino]`,
  which aborted bwrap ("Can't mkdir parents for /tmp/.X11-unix: Permission denied")
  and prevented Stremio's WebKit WebProcess from spawning. Deployed to /usr/bin/bwrap
  (backup /usr/bin/bwrap.bak-20261207T165015Z). Added test_perf18d/test_bwrap_compat.py.

## VERIFIED LIVE (Level 4, schema 2, fresh evidence)
- runtime_graphics_level 4; profile fully-accelerated; Mali-G76 MC12 (Panfrost);
  linux-dmabuf v3 (69 LINEAR formats); native DECON zero-copy output.
- Home: 8129 DMA-BUF commits, 0 SHM, imported==dmabuf, cpu_readbacks 0,
  buffer_releases 8144, import_failures 0.
- EGL symlink RECONCILED (13.D): /usr/lib64/libEGL_mesa.so.0 -> libEGL_mesa.so.0.0.0
  (custom kbase generation, sha256 51911a45...); phoc maps load the custom
  libEGL_mesa.so.0.0.0 + libgallium_dri.so. Prior stale `.nuxel-bak` doc corrected.

## STREMIO (diagnosed, launch fixed, UI accel pending native build)
- Stremio now LAUNCHES via canonical nuxel-flatpak-stremio (no bwrap abort);
  window maps (app_id=com.stremio.Stremio, fullscreen); GTK4 shell renders on
  Mali-G76 (holds /dev/mali0 + /dev/udmabuf + dmabuf_udmabuf fds).
- WebKitGTK 6.0 WebProcess aborts "Could not create default EGL display:
  EGL_BAD_PARAMETER" — stock GNOME Platform 50 WebKit 6.0 (gdk_dmabuf_texture_builder
  / GBM path) is incompatible with the Nuxel kbase Mesa (gbm=disabled, surfaceless).
  Correct fix = port webkitgtk-2.54.1-kbase-dmabuf.patch to WebKitGTK 6.0 + native
  build + runtime-compatible Flatpak extension. Multi-hour ARM build, tracked open;
  NOT faked as done. See docs/perf18w/STREMIO-1080P-QUALIFICATION.md.

## REMAINING (owner-gated physical; recorded blocked, not passed)
- WebKitGTK 6.0 kbase patch port + native build + Flatpak extension (Stremio UI accel).
- 2 owner-approved COLD boots; 100 secure lock/wake/unlock; 1h endurance.
- Stremio Parks&Rec 1080p playback (owner credentials/content), 30min.
- Full native GTK3/GTK4 per-app qualification (gtk3_accelerated/gtk4_gsk still UNTESTED).
- Flatpak/Chromium/Electron/Qt/Firefox runtime-compatible graphics extensions.
- PR #108 ready/merge + release workflow + actual v0.9.42-beta publication.

## HONEST LIMITATIONS
- Exynos MFC hardware decode firmware-guarded (BLOCKED_GUARDED); no HW-decode claim.
- Flatpak apps (Firefox/VLC/mpv/Telegram/Signal/Electron/QtWebEngine) remain truthful
  software-fallback: the 4.14 kernel exposes no DRM render node (only /dev/mali0), and
  the kbase Mesa (gbm=disabled) is not ABI-compatible with their runtimes. Promotion
  requires runtime-compatible graphics extensions, never a flag flip.
- Unrelated pwnage52000 status-bar cellular FSM tests out of scope (pre-existing).
