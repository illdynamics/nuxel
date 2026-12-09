# PERF18W — Stremio black-screen root cause + qualification (v0.9.42-beta)

Date: 2026-12-07. Device: physical Samsung S10+ (beyond2lte), root@10.11.12.99.
Target: `com.stremio.Stremio` Flatpak 1.2.2 (`org.gnome.Platform/aarch64/50`).

## Root cause of the black screen — FIXED

The owner-reported black screen had a single, reproducible launch root cause and
one graphics-layer incompatibility. Both were diagnosed with live process /
Wayland / file-descriptor evidence, not inferred.

### 1. bwrap launch failure (the primary black screen) — FIXED

`nuxel-bwrap-compat.py` (installed as `/usr/bin/bwrap`) is a shim that rewrites
Flatpak's `--ro-bind-fd`/`--bind-fd` options to `--ro-bind`/`--bind` for the
4.14 Samsung kernel (bwrap 0.12 closes the source fd before resolving it).

The shim dereferenced every fd with `os.readlink("/proc/self/fd/N")`. For a
**socket** fd — specifically the X11 socket that Flatpak exports for
`sockets=fallback-x11` — `readlink` returns the magic value `socket:[ino]`, not
a filesystem path. Passing `socket:[ino]` back to bwrap as a `--ro-bind` source
aborts the sandbox with:

```
bwrap: Can't mkdir parents for /tmp/.X11-unix: Permission denied
```

Stremio's finish-args (`sockets=wayland;pulseaudio;fallback-x11`) always export
that socket, so Stremio's sandbox aborted before the GTK4 shell could spawn its
WebKit WebProcess. The result was an empty/black window: the `stremio` process
ran, `WebKitNetworkProcess` ran, but `WebKitWebProcess` never launched, so the
WebKit WebView (Stremio's entire UI) had no renderer.

Fix (`tools/s10plus/nuxel-bwrap-compat.py`): keep `/proc/self/fd/N` for sockets
and other special files instead of dereferencing to `socket:[ino]`/`pipe:[ino]`.
Only regular files and directories are still dereferenced to their real path.

Verified live: Stremio and every other Flatpak launch cleanly with the fixed
shim; the `Can't mkdir parents for /tmp/.X11-unix` error is gone and
`/usr/bin/flatpak run org.gnome.TextEditor` also launches (regression check).

### 2. WebKitGTK 6.0 EGL display init — diagnosed, requires native build

Even after the launch fix, Stremio's interface WebView still cannot render its
content: the stock WebKitGTK 6.0 WebProcess (GNOME Platform 50,
`libwebkitgtk-6.0.so.4.19.4`) fails EGL display creation:

```
Could not create default EGL display: EGL_BAD_PARAMETER. Aborting...
```

Why: the custom Nuxel Mesa is built with `gbm=disabled` and a native
`EGL_MESA_platform_surfaceless` kbase path (used by the Home WebKitGTK **4.1**
build, which is Nuxel-patched: `webkitgtk-2.54.1-kbase-dmabuf.patch`). The stock
WebKitGTK 6.0 uses GDK 4's `gdk_dmabuf_texture_builder` / `epoxy_eglExportDMABUFImageMESA`
GBM DMA-BUF path, which the GBM-disabled custom Mesa does not provide — so
`eglGetDisplay`/`eglGetPlatformDisplay` returns `EGL_BAD_PARAMETER` inside the
sandbox. This is the mission's "do not inject host Mesa into an incompatible
runtime" case.

**Correct fix:** port the existing `webkitgtk-2.54.1-kbase-dmabuf.patch`
(DMA-BUF fence/surfaceless handling) to a source tree compatible with
WebKitGTK 6.0 (`libwebkitgtk-6.0`), build it natively, and ship it as a
runtime-compatible Flatpak extension (not by injecting the host 4.1 pair).
This is a multi-hour ARM WebKitGTK build and is tracked as the remaining
Stremio UI-acceleration work item.

## What still works today (verified)

- Stremio **launches** via the canonical `nuxel-flatpak-stremio` launcher
  (no more bwrap abort); window maps as a fullscreen toplevel
  `app_id=com.stremio.Stremio`.
- Stremio's **GTK4 shell** renders on the **Mali-G76 (Panfrost)**: the `stremio`
  process holds `/dev/mali0`, `/dev/udmabuf` and `anon_inode:dmabuf_udmabuf`
  file descriptors (GPU-rendered DMA-BUF buffers).
- Home Level 4 is unaffected: 8129 DMA-BUF commits / 0 SHM / cpu_readbacks 0,
  runtime_graphics_level 4, Mali-G76 MC12 (Panfrost).

## Not yet achieved (honest status)

- Stremio UI content (login/browse/1080p Parks & Rec) renders only once the
  WebKitGTK 6.0 kbase patch is built and shipped; it is **not** faked as done.
- Exynos MFC hardware decode remains `BLOCKED_GUARDED` (firmware-guarded); any
  playback today would be CPU-decoded + GPU-rendered, never mislabelled.
- 1080p Parks & Recreation acceptance is **pending** the WebKitGTK 6.0 build and
  owner-credential/content availability; recorded blocked, not passed.
