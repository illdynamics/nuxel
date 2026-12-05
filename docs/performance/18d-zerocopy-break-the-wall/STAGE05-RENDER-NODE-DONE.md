# PERF18D — Stage 05 Render Node (DONE, verified live)

Date: 2026-12-04 ~21:20 CET

## Result
VGEM DRM render node is LIVE and WebKitGTK drmMainDevice() now resolves.

## Live verification (post-flash, kernel 4.14.253-g73727632c863-dirty #4)
- /dev/dri/renderD128 present (minor 226,128) + /dev/dri/card0 (226,0).
- /sys/class/drm/renderD128 -> .../platform/vgem/drm/renderD128.
- nuxel-drm-main-device-probe (read-only reproduction of WebKitGTK 2.54.1
  drmMainDevice()):
    drm_devices=1  device[0] primary=/dev/dri/card0 render=/dev/dri/renderD128
    render_nodes=1 webkit_drmMainDevice_is_null=false
  -> RendererBufferTransportMode::Hardware is no longer blocked by a missing
     DRM device (was render_nodes=0 / is_null=true before VGEM).
- nuxel-kbase-egl-probe (MESA_LOADER_DRIVER_OVERRIDE=panfrost, /dev/mali0):
    GL_RENDERER=Mali-G76 MC12 (Panfrost)   (NOT llvmpipe — real HW)
    GL_VERSION=OpenGL ES 3.2
    EGL_EXT_image_dma_buf_import + dma_buf_import_modifiers present
    frames=1 glGetError=0x0
- /dev/fb0 (29,0) present -> EXYNOS_DPU20 still owns panel (decon dmesg normal).
- /dev/mali0 (10,121) present -> Mali kbase unchanged.
- 0 failed systemd units.

## Vendor VGEM difference (root cause of the card0-only first attempt)
The vendor 4.14 tree's drivers/gpu/drm/vgem/vgem_drv.c had:
    .driver_features = DRIVER_GEM | DRIVER_PRIME   (NO DRIVER_RENDER)
so drm_dev_register(dev, 0) created only /dev/dri/card0 (primary), NOT the
render node. Upstream vgem includes DRIVER_RENDER. Fix = add DRIVER_RENDER:
    .driver_features = DRIVER_GEM | DRIVER_PRIME | DRIVER_RENDER
This instructs drm_dev_register() to allocate DRM_MINOR_RENDER -> renderD128.
One-line source change in vgem_drv.c (line 405); rebuilt as #4.

## What VGEM is NOT
VGEM is a resource-sharing node, NOT a Mali render driver. Mesa/WebKit still
render through kbase /dev/mali0 (Panfrost). This only unblocks the drmMainDevice
probe so WebKit can ATTEMPT hardware DMA-BUF transport. The EGL_BAD_ALLOC /
compositor-import defect (Stage 04/06/08) is a separate, still-open fix.

## Next (still pending)
- Stage 04/06: fix the real EGL_BAD_ALLOC (kbase import of LINEAR udmabuf under
  compositor memory pressure) + allocator architecture.
- Stage 08: correct synchronization / bounded swapchain.
- Stage 03: bound WebKit GPU memory retention (32k->46k pages idle).
- Stage 09: native DECON output backend (or bounded watchdog-safe present path).
