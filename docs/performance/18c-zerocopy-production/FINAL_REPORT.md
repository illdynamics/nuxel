# PERF18C — ZeroCopy Bizznizz: Final Report

## Executive summary

The zero-copy DMA-BUF presentation path **works for short bursts but is
unstable for sustained production use** on the Samsung Galaxy S10+ (SM-G975F,
Exynos 9820, Mali-G76, panfrost). After roughly 15 seconds of continuous
presentation, phoc's wlroots renderer fails its `eglCreateImageKHR` import of
the client udmabuf DMA-BUF, which crashes the compositor and drops the whole
graphics session. Because the mission's hard requirements are stability and
lockscreen security, the zero-copy path is **opt-in only**; the production
default remains the known-good CPU bridge (`nuxel-wl-fb`).

## Result

- **Not promoted to production default.** The CPU bridge remains the default.
- Zero-copy remains available as an explicitly opted-in, bounded test path.
- The existing Linux 4.14 kernel is preserved (no kernel changes).
- No BOOT/DTB/DTBO/RADIO/EFS changes.

## What was implemented (and is still present, opt-in)

- `nuxel-zc-present` (built from `nuxel-zc-present-prod.c`): GPU-composed
  DMA-BUF presentation via `zwlr_screencopy` + `zwp_linux_dmabuf` into
  `S3CFB_WIN_CONFIG` (DECON DPU20 import + DPP hardware 2x scale).
- Retire-fence based buffer lifetime management.
- Adaptive frame pacing (`NUXEL_TARGET_FPS`).
- Single-owner `/dev/fb0` lock, control FIFO compatibility.
- Backend selector (`nuxel-present-select.sh`) with CPU fallback.

## The exact blocker

- Client side: the presenter allocates a udmabuf, dups the fd into a
  `zwp_linux_buffer_params_v1.create_immed` call, and keeps its own reference.
  This fd lifetime is correct.
- Compositor side: phoc's wlroots renderer (pixman/panfrost) imports the
  client DMA-BUF via `eglCreateImageKHR`. Under sustained load this import
  begins to fail (logged as "import of dma-buf failed"), eventually crashing
  the renderer and the whole session.
- This is a panfrost/Mali-G76 driver limitation with udmabuf DMA-BUF import,
  **not** a bug in the presenter's buffer/fd management.

## Decision

Given PERF18B already demonstrated hardware compatibility for short runs, and
this mission's absolute priority on stability + security, shipping a default
that crashes the compositor after ~15 s is unacceptable. The correct production
outcome is: **keep the CPU bridge as default, keep zero-copy as opt-in**, and
record the blocker honestly rather than misrepresent a ~15 s burst as a
sustained-capable default.

## Physical state left on the phone

- Fresh boot (post-fix): `nuxel-wl-fb` active, `nuxel-present` inactive.
- Boot time: 27.894 s (kernel 4.619 s + userspace 23.275 s).
- Zero failed systemd units.
- Kernel unchanged: `4.14.253-gf7194c1d15ed-dirty`.
- Nuxel host version: v0.9.38-beta (UI rev A63-screen-timeout-5min).
