# KERNEL-CONFIG-DIFF.md — PERF18B

**Result: NO kernel configuration change was required.**

The existing 4.14.253 kernel (`4.14.253-gf7194c1d15ed-dirty`) already contains
all the infrastructure needed for the zero-copy DMA-BUF presentation path
(Route A — native vendor DECON window-config ioctl), verified live:

| CONFIG | State | Role in zero-copy path |
|---|---|---|
| CONFIG_DRM | =y | DRM core (DMA-BUF primitives) |
| CONFIG_DMA_SHARED_BUFFER | =y | dma_buf_attach/map infrastructure |
| CONFIG_SYNC_FILE | =y | fence support (acq/rel) |
| CONFIG_UDMABUF | =y | userspace DMA-BUF allocator (/dev/udmabuf) |
| CONFIG_ION | =y | ION (ion_import_dma_buf_fd in decon) |
| CONFIG_ION_EXYNOS | =y | Exynos ION (ion_iovmm_map / SYSMMU) |
| CONFIG_EXYNOS_DPU20 | =y | vendor DECON/DPU20 (panel owner) |
| CONFIG_EXYNOS_MIPI_DSIM | =y | DSIM (DMA-BUF attach device) |
| CONFIG_MALI_BIFROST_R26P0 | =y | Mali-G76 kbase GPU |
| CONFIG_MALI_DMA_BUF_LEGACY_COMPAT | =y | kbase DMA-BUF compat |

**Diff vs baseline: none.** The `decon_win_config` DMA-BUF import path
(`fd_idma[3]`, `S3CFB_WIN_CONFIG`) is already compiled into the running kernel
(the fragment `kernel/s10plus/configs/nuxel-drm-kbase.fragment` already sets all
of the above, and `live-required.config` enforces them).

## Why CONFIG_DRM_EXYNOS was NOT enabled

The repo's own fragment documents the reason precisely: the pinned 4.14 tree's
Exynos7 DECON DRM driver registers the same `exynos-decon` platform name as the
working vendor DPU20 fbdev driver, so `CONFIG_DRM_EXYNOS=y` would steal the
panel and leave it dark. Route A avoids this by using the DPU20 fbdev driver's
**native** DMA-BUF window-config ioctl instead — no DRM/KMS panel chain needed.

## Kernel flashing requirement

**Not required.** The existing known-good BOOT image provides the full API. The
mission's Stage 03/04 (kernel config + build + flash) was investigated and
found unnecessary for the chosen architecture, which is the superior outcome
(fewer risks to the known-good boot, telephony, audio, etc.).

Backups and guarded restore tooling were still prepared (see
RECOVERY-PROCEDURE.md) as required safety.
