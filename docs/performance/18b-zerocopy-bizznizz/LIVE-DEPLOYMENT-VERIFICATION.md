# LIVE-DEPLOYMENT-VERIFICATION.md — PERF18B

**Status: zero-copy path PROVEN on live device; PRODUCTION deployment NOT yet performed.**

## Proven live (physical phone, boot_id 4c2d1993)

- `nuxel-zc-firstlight`: DECON DMA-BUF import via `S3CFB_WIN_CONFIG` → ret=0,
  SYSMMU `fault:0` (single static frame)
- `nuxel-zc-present`: 225 frames GPU-composed→DMA-BUF→DECON, `failed=0`,
  `fault:0`, ~37 FPS, DPP hardware 2× scale

## NOT yet done (production integration)

The active session still uses `nuxel-wl-fb` (CPU bridge). Promoting
`nuxel-zc-present` to the default requires:

1. Damage tracking + unchanged-frame skip (avoid 37 FPS redraw when static)
2. acq/rel fence plumbing (currently `-1`; correct GPU↔display sync)
3. Screen off/on (backlight) integration (match `nuxel-wl-fb`'s control FIFO)
4. Lockscreen security re-validation (Stage 11 — no stale frame leak on lock)
5. systemd unit + feature detection + fallback selection (Stage 13)
6. Canonical build integration + persistence across reboots (Stage 15)

These are the remaining gated steps; the underlying zero-copy mechanism is
already demonstrated working on the hardware.
