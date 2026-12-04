# nuxel-present — zero-copy DMA-BUF display presentation (PERF18C)

Production display presentation for the Samsung Galaxy S10+ (Exynos 9820 /
Mali-G76). Presents the compositor's GPU-rendered output as a DMA-BUF directly
into the vendor Samsung DECON display controller — no CPU copy, no CPU scaling,
no CPU colour conversion of the final framebuffer.

## Architecture

```
Phoc/wlroots (Mali GPU render, 720x1520 XRGB8888)
  -> zwlr_screencopy linux_dmabuf (compositor GPU-blits into our client DMA-BUF)
    -> S3CFB_WIN_CONFIG (DECON DPU20 DMA-BUF import + DPP hardware 2x scale)
      -> AMOLED 1440x3040
```

This is "GPU-composed, DMA-BUF-presented". A GPU-to-GPU blit remains inside
Phoc's headless backend (it does not expose `zwlr_export_dmabuf_v1` true
scanout). It is NOT pure direct scanout; it IS zero CPU copy of the final
framebuffer. The old `nuxel-wl-fb` CPU bridge (SHM screencopy + NEON 2x scale +
XRGB->ABGR swap + `FBIOPAN_DISPLAY`) is retired to a recovery fallback only.

## Components

- `bin/nuxel-present-select.sh` — backend selector. Runs `nuxel-zc-present`
  (zero-copy) by default; runs `nuxel-wl-fb` (CPU) if the zero-copy path cannot
  initialize, and publishes `/run/nuxel-present-fallback` so diagnostics never
  mislabel CPU presentation as zero-copy.
- `systemd/nuxel-present.service` — the presentation owner (replaces
  `nuxel-wl-fb.service` in `multi-user.target`).
- `systemd/nuxel-present-fallback.service` — explicit recovery; not enabled by
  default.

The presenter binary source lives at
`tools/s10plus/a69-nuxel-zc-present/nuxel-zc-present-prod.c` and is built into
`/usr/lib/nuxel/nuxel-zc-present` by `images/s10plus/build-phone-rootfs-inside-fedora.sh`.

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
