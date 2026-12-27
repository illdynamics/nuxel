# PERF18W — Final Qualification (v0.9.42-beta)

Date: 2026-12-07. Device: physical Samsung S10+ (beyond2lte), root@10.11.12.99,
Nuxel native Linux (zero Android userspace), custom kbase Mesa (Panfrost),
patched Phoc/wlroots, Native DECON.

## Live baseline preserved (Level 4)

runtime_graphics_level 4, profile `fully-accelerated`, Mali-G76 MC12 (Panfrost),
linux-dmabuf v3 (69 LINEAR formats), native DECON. Home: 8129 DMA-BUF commits /
0 SHM / cpu_readbacks 0 / buffer_releases 8144 / import_failures 0. Schema-2 Phoc
(74ada212...) deployed; three warm reboots (230/263/264 DMA-BUF, 0 SHM) recorded.

## Corrections implemented this session

1. **13.A manifest provenance** — `gen-gpu-manifest.py` and the committed
   `release/s10plus/gpu/gpu-manifest.json` now include `phoc-render-cpu-readback.diff`
   (42fc9061...), matching the 7-patch `build-phoc-native.sh` inventory. Regression
   `test_phoc_patch_inventory_matches_builder` added.
2. **Stremio black-screen launch (root cause fixed)** — `nuxel-bwrap-compat.py`
   (the `/usr/bin/bwrap` shim) dereferenced socket fds to `socket:[ino]`, aborting
   bwrap with `Can't mkdir parents for /tmp/.X11-unix: Permission denied` and
   preventing Stremio's WebKit WebProcess from spawning. Fixed to keep sockets on
   `/proc/self/fd/N`. Deployed + regression-tested; verified across Flatpak apps.
3. **13.D EGL symlink** — verified live target `/usr/lib64/libEGL_mesa.so.0 ->
   libEGL_mesa.so.0.0.0` (correct custom generation, 51911a45...); removed the stale
   documentation that claimed a `.nuxel-bak` target.

## Stremio — honest remaining status

Stremio now launches and its GTK4 shell renders on Mali-G76 with DMA-BUF buffers.
Its WebKitGTK 6.0 interface WebView still fails EGL display creation
(`EGL_BAD_PARAMETER`) because the stock GNOME Platform 50 WebKit 6.0 uses a
GBM-based `gdk_dmabuf_texture_builder` path that the Nuxel kbase Mesa
(`gbm=disabled`, surfaceless) does not provide. Correct fix: port
`webkitgtk-2.54.1-kbase-dmabuf.patch` to WebKitGTK 6.0 and build/ship a
runtime-compatible Flatpak extension. See STREMIO-1080P-QUALIFICATION.md.

## What is NOT claimed done

- No WebKitGTK 6.0 native build / extension was produced (multi-hour ARM build).
- No 1080p Parks & Recreation playback was performed (owner credentials/content).
- No cold boots, no 100 lock/wake/unlock, no 1h endurance were run this session.
- No Flatpak/Chromium/Electron/Qt/Firefox apps were promoted off software-fallback
  (they require runtime-compatible graphics extensions; the 4.14 kernel exposes no
  DRM render node, only /dev/mali0).
- Exynos MFC hardware decode remains BLOCKED_GUARDED; no HW-decode claim.

These are reported as blocked/pending, not green.
