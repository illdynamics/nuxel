# nuxel-present — zero-copy DMA-BUF display presentation (PERF18C)

GPU-composed, DMA-BUF-presented display output for the Samsung Galaxy S10+
(Exynos 9820 / Mali-G76). This directory ships the zero-copy presenter and its
production harness.

## Status: NOT promoted to default (hardware limitation)

The zero-copy path works for short bursts (PERF18B measured ~37 FPS and a later
isolated test reached ~60 FPS with 0 SYSMMU faults), but it is **unstable for
sustained production use** on this hardware: the compositor's wlroots renderer
fails its `eglCreateImageKHR` import of the client udmabuf DMA-BUF after
roughly 15 seconds of continuous presentation, which crashes the compositor and
drops the entire graphics session (and, on this image, network access with it).

Because the mission's hard requirements are stability and lockscreen security,
the zero-copy path is **opt-in only**. The production default remains the
known-good CPU bridge (`nuxel-wl-fb`), which has been stable for months.

See `docs/performance/18c-zerocopy-production/` for the measured evidence,
before/after data, and the exact blocker.

## Architecture (of the opt-in path)

```
Phoc/wlroots (Mali GPU render, 720x1520 XRGB8888)
  -> zwlr_screencopy linux_dmabuf (compositor GPU-blits into our client DMA-BUF)
    -> S3CFB_WIN_CONFIG (DECON DPU20 DMA-BUF import + DPP hardware 2x scale)
      -> AMOLED 1440x3040
```

This is "GPU-composed, DMA-BUF-presented": a GPU-to-GPU blit remains inside
Phoc's headless backend (it does not expose `zwlr_export_dmabuf_v1` true
scanout). It is NOT pure direct scanout; it IS zero CPU copy of the final
framebuffer.

## Components

- `bin/nuxel-present-select.sh` — backend selector. **Defaults to the CPU
  bridge** (`nuxel-wl-fb`). The zero-copy path (`nuxel-zc-present`) runs only
  when the operator explicitly opts in via `/run/nuxel-zero-copy-opt-in` for a
  bounded test. On a genuine zero-copy init failure it falls back to CPU and
  publishes `/run/nuxel-present-fallback` so diagnostics never mislabel CPU
  presentation as zero-copy.
- `systemd/nuxel-present.service` — optional presentation owner. NOT enabled in
  `multi-user.target` by default; `nuxel-wl-fb.service` remains the enabled
  default.
- `systemd/nuxel-present-fallback.service` — explicit recovery; not enabled by
  default.

The presenter binary source lives at
`tools/s10plus/a69-nuxel-zc-present/nuxel-zc-present-prod.c` and is built into
`/usr/lib/nuxel/nuxel-zc-present` by
`images/s10plus/build-phone-rootfs-inside-fedora.sh`.

## Control FIFO (unchanged compatibility)

The presenter owns `/run/nuxel-wl-fb.cmd` with the same command set as the old
`nuxel-wl-fb`, so the button manager and PWA host are unchanged:

- `screen-off`, `screen-on`, `screen-toggle`
- `repaint`
- `fps N`
- `status`

## Safety

- Single `/dev/fb0` owner via `/run/nuxel-fb-owner.lock`.
- Retire-fence based buffer lifetime (`S3CFB_WIN_CONFIG` returns a sync_file
  `retire_fence`; the kernel import path holds its own DMA-BUF reference).
- Lockscreen safety: the presenter always presents the latest composed frame
  (which includes the lockscreen overlay); on `repaint`/lock transitions it
  drains in-flight frames and forces a fresh capture.
- Screen off/on via backlight + `bl_power` + blank, two-phase zero-flash wake.

## The blocker (recorded, not worked around)

The compositor-side `eglCreateImageKHR` DMA-BUF import is the failure point.
This is the same udmabuf import that PERF18B demonstrated working for a short
isolated run; under sustained load the panfrost import path degrades and
eventually returns `EGL_BAD_ALLOC`/`EGL_BAD_PARAMETER` (logged by phoc as
"import of dma-buf failed"), crashing the renderer. This is a driver/hardware
limitation, not a bug in the presenter's fd lifetime (the presenter correctly
keeps the DMA-BUF alive via `create_immed` consuming the dup'd fd and the
kernel import path holding its own reference).
