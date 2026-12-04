# nuxel-present — zero-copy DMA-BUF display presentation (PERF18C)

GPU-composed, DMA-BUF-presented display output for the Samsung Galaxy S10+
(Exynos 9820 / Mali-G76). This directory ships the zero-copy presenter and its
production harness.

## Status: opt-in only (hardware limitation, re-confirmed 2026-12-04)

PERF18C re-attempted to promote the DMA-BUF path to production default and
definitively re-confirmed the blocker:

- `CONFIG_DRM is not set` (no `/dev/dri`, no render node).
- Mesa panfrost drives the Mali-G76 through kbase `/dev/mali0`; kbase exports
  only LINEAR page-backed udmabuf DMA-BUFs.
- `wlr_linux_dmabuf` advertises only (fourcc, LINEAR).
- GPU memory is ~42 MB with the Home PWA (WebKit) consuming ~92%; importing a
  LINEAR udmabuf DMA-BUF into the renderer for a second/sustained screencopy
  fails `eglCreateImageKHR` with `EGL_BAD_ALLOC`, terminating phoc.

The default therefore remains the known-good CPU bridge (`nuxel-wl-fb`). The
zero-copy path is opt-in via `/run/nuxel-zero-copy-opt-in` for bounded testing.

## Components

- `bin/nuxel-present-select.sh` — backend selector. Defaults to CPU bridge;
  runs zero-copy only when opted in; falls back to CPU and publishes
  `/run/nuxel-present-fallback` on init failure.
- `systemd/nuxel-present.service` — optional presentation owner (not enabled by
  default). `nuxel-wl-fb.service` remains the enabled default.
- `systemd/nuxel-present-fallback.service` — explicit recovery.

The presenter source is `tools/s10plus/a69-nuxel-zc-present/nuxel-zc-present-prod2.c`
(bounded pool + retire-fence sync + damage tracking; build via `build-zc-prod2.sh`).

## Control FIFO (unchanged compatibility)

`screen-off`, `screen-on`, `screen-toggle`, `repaint`, `fps N`, `status`.

## Safety

- Single `/dev/fb0` owner (`/run/nuxel-fb-owner.lock`).
- Retire-fence based buffer lifetime.
- Lockscreen safety: always presents the latest composed frame; no stale
  pre-lock buffer after lock establishment.

See `docs/performance/18c-zerocopy-production/` for measured evidence and the
exact blocker.
