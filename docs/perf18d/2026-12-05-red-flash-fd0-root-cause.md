# PERF18D — Red-Flash Root Cause (fd 0) — Resolved 2026-12-05 23:11 CET

## Owner symptom
"Currently we have screen but when I try to move anything I get a flashing
red colored version of the pattern lock screen for a flash... this happens at
every touch... the phone is unresponsive for the rest."

## Root cause (definitive)
The compositor process (`phoc`) runs under systemd with fd 0/1/2 closed (its
stdio slots are freed). When a Wayland client (GTK3/WebKit lockscreen) submits
a dma-buf via `zwp_linux_dmabuf_v1`, the kernel delivers the buffer fd via
SCM_RIGHTS and installs it on the LOWEST free fd — which is `0` in phoc.

Mesa panfrost's `createImageFromDmaBufs` then lseek()s fd 0 (a pipe/tty/stdin,
size 0) and fails:

    MESA: error: invalid dmabuf size
    MESA: warning: panfrost: import of dma-buf fd 0 failed
    [EGL] eglCreateImageKHR failed: EGL_BAD_ALLOC
    [types/buffer/client.c] Failed to create texture
    [types/wlr_compositor.c] Failed to upload buffer

The client surface cannot be textured, so the lockscreen flashes red and the
client stalls waiting for a frame callback (the "unresponsive" part).

This is a COMPOSITOR-side fd-numbering bug, NOT a client-side export bug and
NOT the earlier red/blue byte-order swap.

## Fixes (both deployed + committed)
1. `tools/s10plus/a67/mesa-kbase-wayland-wsi.patch` — hoist the kbase WSI
   export dma-buf fd to >=3 (`F_DUPFD_CLOEXEC` min 3) and bump any low
   UDMABUF_CREATE result. Necessary hygiene, but NOT sufficient (the received
   fd number is assigned by the compositor's own process).
2. `tools/s10plus/a67/wlroots-kbase-fd-hoist.patch` — in
   `wlr_linux_dmabuf_v1.c` `params_add()`, immediately dup any received plane
   fd < 3 up to a real slot (>2) before anything can close it. THIS is the
   actual fix.

Also `render/egl.c` was given a defensive fd-hoist in
`wlr_egl_create_image_from_dmabuf` (reports a clean error instead of a cryptic
Mesa failure if a low fd ever slips through).

## Native on-device build + verification
- Rebuilt Mesa 26.3.0-devel (git-a5010bb447) natively (meson + ninja + LLVM/SPIRV)
  into libgallium_dri.so + libEGL_mesa.so.0.0.0.
- Rebuilt wlroots 0.19.3 (incremental) with the params_add fd hoist.
- Deployed + restarted nuxel-wayland.service.
- Result on the current phoc: ZERO "fd 0" / "invalid dmabuf" / "Failed to upload"
  errors; native DECON continues completing frames (107+ completed, 0 failed).

## Remaining (separate, non-blocking to red-flash)
- Continuous frame scheduling is paced by the command-mode DSI panel's TE/vsync
  at ~1 Hz (not 60 Hz). The GTK animation test renders ~2 frames before stalling
  on frame callbacks. This is a panel power/refresh-mode (LPM/doze) issue, NOT
  the red-flash defect. Pursuing this requires Samsung panel-driver TE/refresh
  configuration; separate track.

## Physical verification still required
Remote telemetry confirms the red-flash defect is gone, but owner physical
observation is still required to confirm the lockscreen now renders in normal
colors and responds to touch without flashing.
