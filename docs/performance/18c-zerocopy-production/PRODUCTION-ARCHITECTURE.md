# PRODUCTION-ARCHITECTURE (PERF18C)

## Active production path (default)

```
Native apps -> GPU render -> phoc (pixman/gles2) -> nuxel-wl-fb (CPU SHM
screencopy + NEON 2x scale + XRGB->ABGR) -> /dev/fb0 (AMOLED 1440x3040)
```

Stable. `NUXEL_TARGET_FPS=20`. Idle-friendly. This is the known-good months-old
backbone.

## Opt-in zero-copy path (bounded)

```
Native apps -> GPU render -> phoc -> zwlr_screencopy linux_dmabuf ->
nuxel-zc-present-prod2 -> S3CFB_WIN_CONFIG (DECON import + DPP 2x) -> AMOLED
```

Uses a bounded DMA-BUF pool + retire-fence synchronization + damage tracking.
Not the default: sustained use fails the compositor-side panfrost import (see
ZERO-COPY-PROOF.md).

## Why not direct scanout

- No DRM/KMS (`CONFIG_DRM not set`, no `/dev/dri`).
- `zwlr_export_dmabuf_v1` is advertised but `capture_output` returns
  `INVALID_METHOD`; the headless output has no exportable front buffer.
- Therefore maximum achievable is GPU-composed, DMA-BUF-presented (a GPU-to-GPU
  blit remains inside phoc), NOT direct scanout.
