# ARCHITECTURE.md — PERF18B Zero-Copy Presentation Path (S10+ / Exynos 9820)

**Status:** INVESTIGATION COMPLETE — Route A confirmed viable (native DECON DMA-BUF path).

## Current (pre-change) presentation path

```
GTK/WebKit app (GPU-rendered via Mali-G76 Panfrost EGL)
  → wlroots/Phoc compositor (headless backend, pixman/GL renderer)
    → zwlr_screencopy_manager_v1 (SHM readback)          <-- CPU boundary
      → nuxel-wl-fb: damage coalesce + NEON 2× scale     <-- CPU copy+scale
        → ABGR8888 byte-order conversion (XRGB→ABGR)     <-- CPU swap
          → FBIOPAN_DISPLAY /dev/fb0                      <-- kernels enters
            → DECON/DPU20 hardware (fbdev panning)
              → AMOLED panel (1440×3040)
```

**The CPU-mediated full-frame copy+scale is `nuxel-wl-fb`, confirmed live:**
`tools/s10plus/a67/nuxel-wl-fb.c` (2030 lines) does wlr-screencopy readback →
damage coalescing → NEON 2× (720×1520→1440×3040) → XRGB→ABGR swap → pan.

## The zero-copy route (ROUTE A — native vendor DECON DMA-BUF)

The **vendor DPU20 DECON driver** (`drivers/video/fbdev/exynos/dpu20/` in the
Linux 4.14.253 downstream tree at commit `f7194c1d15ed`) **already implements
full DMA-BUF import** through its native window-config ioctl. This is NOT the
broken Exynos7 DECON DRM driver (`CONFIG_DRM_EXYNOS`, which would steal the
panel from DPU20); it is the *working* fbdev DECON that currently owns
`/dev/fb0`.

### The ioctl (verified in source)

```c
// drivers/video/fbdev/exynos/dpu20/decon.h:1903
#define S3CFB_WIN_CONFIG  _IOW('F', 209, struct decon_win_config_data)

struct decon_win_config_data {
    int retire_fence;
    int fd_odma;
    struct decon_win_config config[MAX_DECON_WIN + 1];
    struct decon_win_config_extra extra;
};

struct decon_win_config {
    enum decon_win_state state;          // DECON_WIN_STATE_BUFFER
    union {
        u32 color;
        struct {
            int fd_idma[3];              // DMA-BUF fds (up to 3 planes)
            int acq_fence;               // acquire fence
            int rel_fence;               // release fence
            int plane_alpha;
            enum decon_blending blending;
            enum decon_idma_type idma_type;  // IDMA_G0
            enum decon_pixel_format format;  // e.g. ABGR_8888 = 1
            struct dpp_params dpp_parm;      // hardware DPP scaling
            struct decon_win_rect block_area, transparent_area, opaque_area;
            struct decon_frame src;          // source rect (for scaling)
        };
    };
    struct decon_frame dst;              // destination rect
    bool protection, compression;
};
```

### Kernel import path (verified in source, no CPU copy)

`decon_set_win_config()` → for each plane `i`:
1. `ion_import_dma_buf_fd(ion_client, fd_idma[i])`
2. `dma_buf_get(fd_idma[i])`
3. `dma_buf_attach(buf, dev)` (dev = DSIM for the DSI panel)
4. `dma_buf_map_attachment(..., DMA_TO_DEVICE)`
5. `ion_iovmm_map(...)` → returns **DVA (Device Virtual Address)**
6. DVA written to `config->dpp_parm.addr[i]` → programmed into DPP SFR

Fences: `decon_wait_fence(decon, fence, acq_fence)` before submitting, and
`decon_signal_fence()` / retire fence after the frame completes.

**This is genuine hardware presentation:** the GPU-produced DMA-BUF is attached
to the display controller's IOMMU/SYSMMU and the DPP consumes it directly. No
memcpy, no CPU scaling — the DPP does scaling in hardware.

### Pixel formats supported (verified)

`enum decon_pixel_format` (cal_9820/decon_cal.h): ARGB_8888=0, **ABGR_8888=1**
(matches live `abgr8888_override=1`), RGBA/BGRA/XRGB/XBGR/RGBX/BGRX_8888,
RGB_565, and YUV NV12/NV21/etc.

The panel scans out **ABGR8888** byte order (R@0 G@8 B@16). The GPU must render
(or the DPP must be configured to consume) a matching linear format.

## Implementation target

Replace the CPU bridge with a native presentation path that:
1. Obtains the compositor's GPU-rendered output buffer as a **DMA-BUF**
   (via wlr-screencopy dmabuf / drm-export-dmabuf / a GBM/Udmabuf allocator).
2. Passes that DMA-BUF fd directly to DECON via `S3CFB_WIN_CONFIG` with
   `state=DECON_WIN_STATE_BUFFER`, `format=ABGR_8888`, `idma_type=IDMA_G0`,
   `src=full`, `dst=1440×3040`, and `dpp_parm` hardware scale 720→1440.
3. Uses the acq/rel fences for GPU↔display synchronization.

### Why not `CONFIG_DRM_EXYNOS`?

The repo's own fragment documents: "Exynos7 DECON DRM driver ... registers the
same 'exynos-decon' platform driver name as the working vendor fbdev driver.
It wins that registration and removes /dev/fb0, leaving the panel dark."
Route A avoids this entirely — we keep DPU20 (fbdev) as sole panel owner and use
its native DMA-BUF window-config ioctl.

## Remaining integration questions (to resolve in implementation)

1. Does kbase (Mali R26P0) export DMA-BUF that DECON can attach to? (kbase has
   `CONFIG_MALI_DMA_BUF_LEGACY_COMPAT=y` and `CONFIG_MALI_SEC_...`; panfrost Mesa
   allocates via kbase; need to verify the DMA-BUF is SYSMMU-mappable.)
2. Does the compositor's surfaceless backend actually produce a DMA-BUF, or do
   we need a GBM/udmabuf allocator for the presentation buffer?
3. Can the compositor render directly in ABGR8888 (or does DPP accept the
   compositor's native format without a swap)?

## Integration path CONFIRMED (Stage 07 investigation)

The live compositor (Phoc/wlroots 0.19.3 patched) supports **DMA-BUF screencopy
export**, proven by a live probe (2026-12-04):

```
screencopy_manager version=3
wl_output bound name=50
DMABUF event: format=0x34325258 720x1520
{"saw_shm_buffer":1,"saw_linux_dmabuf":1,"ready":0,"failed":0,"event":"linux_dmabuf"}
```

`0x34325258` = DRM_FORMAT_XRGB8888 ('XR24'), 720×1520 — the compositor's
logical resolution. The `zwp_linux_dmabuf_v1` global (v3) advertises XRGB8888 +
LINEAR modifier.

### Final zero-copy data flow (target)

```
Phoc/wlroots compositor (Mali render, 720×1520 XRGB8888)
  → zwlr_screencopy linux_dmabuf (DMA-BUF fd, zero copy)
    → nuxel-zc-present: S3CFB_WIN_CONFIG
      → DECON/DPU20 import (dma_buf_attach + ion_iovmm_map)
        → DPP hardware 2× scale (720→1440), XRGB→ABGR in HW
          → DSIM → AMOLED 1440×3040
```

Both the CPU copy and the CPU NEON 2× scale are eliminated: GPU renders at the
compositor resolution, the DPP scales in hardware, and the DECON consumes the
DMA-BUF directly. (XRGB→ABGR byte swap is either avoided by DPP config or done
in hardware; the CPU path's explicit swap is gone.)
