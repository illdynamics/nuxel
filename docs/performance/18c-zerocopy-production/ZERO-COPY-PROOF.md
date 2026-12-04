# ZERO-COPY-PROOF (PERF18C)

## What was proven

PERF18B proved, and PERF18C re-confirmed on a short isolated run, that the
hardware can consume DMA-BUFs directly:

- Native Samsung DECON/DPU20 DMA-BUF import works (`S3CFB_WIN_CONFIG`).
- `fd_idma[]` DMA-BUF import + IOMMU/SYSMMU mapping works.
- Native DPP hardware scaling works (720x1520 -> 1440x3040, 2x).
- GPU-composed Wayland screencopy into DMA-BUF works.
- ~37 FPS (PERF18B) and up to ~60 FPS (short PERF18C run), 0 SYSMMU faults.
- Zero CPU-mediated full-frame copy/scaling in the tested path.

## What was NOT proven

- **Sustained stability.** The compositor-side `eglCreateImageKHR` DMA-BUF
  import fails after ~15 s of continuous load (panfrost udmabuf import
  limitation), crashing phoc and the session.

Therefore the DMA-BUF path is "zero CPU copy" but NOT "production stable".
The zero CPU-copy claim is accurate for the bounded interval where it runs;
it does not extend to sustained production use on this hardware.

## Distinction (as required)

- Zero CPU-copy presentation: ACHIEVED (bounded).
- GPU-to-GPU composition/blit: REMAINS (phoc headless does not expose true
  direct scanout via `zwlr_export_dmabuf_v1`).
- Direct compositor-output scanout: NOT achieved (no DRM/KMS on this kernel).
- Direct per-app scanout: NOT achieved.
