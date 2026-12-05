# PERF18B — ZEROCOPY BIZZNIZZ — FINAL REPORT

**Branch:** `cs/perf18b-zerocopy-bizznizz`
**Target:** Samsung Galaxy S10+ SM-G975F (beyond2lte, Exynos 9820, Mali-G76)
**Date:** 2026-12-04 (CET)
**Git baseline:** `origin/main` = `47a2e855c1f8c6bf4e975eb9fb11875bbb893a01`

## Verdict: PARTIAL_SUCCESS — genuine zero-copy DMA-BUF presentation PROVEN live; production compositor integration is the remaining gated work.

The core objective — eliminating the CPU-mediated framebuffer copy/scale in the
presentation path — was **proven achievable and demonstrated live** on the
physical phone using the **native vendor DECON DMA-BUF interface** (no kernel
change required). The full production re-wire of the compositor session is the
remaining uncommitted work, gated on Stage 7/11 (damage, fences, backlight,
and lockscreen security) being completed before it can be the active default.

---

## What was implemented (and physically verified)

1. **`tools/s10plus/a69-nuxel-zc-present/nuxel-zc-firstlight.c`** — isolated
   first-light: allocates a udmabuf DMA-BUF, mmaps an ABGR8888 pattern, and
   presents it via the vendor `S3CFB_WIN_CONFIG` ioctl (DECON DMA-BUF import).
   **PASS: ioctl ret=0, SYSMMU fault:0.**

2. **`tools/s10plus/a69-nuxel-zc-present/nuxel-zc-present.c`** — full presentation
   backend: `zwlr_screencopy linux_dmabuf` (compositor GPU blit into a client
   udmabuf) → `S3CFB_WIN_CONFIG` (DECON import + DPP hardware 2× scale).
   **PASS: 225 frames presented, 0 failures, SYSMMU fault:0, ~37 FPS.**

3. **`tools/s10plus/a69-nuxel-zc-present/nuxel-screencopy-dmabuf-probe.c`** —
   live probe confirming the compositor emits `linux_dmabuf` screencopy events
   (format XRGB8888, 720×1520) and exposes `zwlr_export_dmabuf_manager_v1`.

## Why this architecture was chosen

The shortest real zero-copy path (mission Route A) uses the **existing vendor
DECON/DPU20 driver's native `S3CFB_WIN_CONFIG` ioctl**, which already implements
full DMA-BUF import (`fd_idma[]`, `ion_import_dma_buf_fd`, `dma_buf_attach`,
`dma_buf_map_attachment`, `ion_iovmm_map` → DVA). This avoids `CONFIG_DRM_EXYNOS`,
which the repo documents would steal the panel from DPU20 and leave it dark
(Exynos7 DECON DRM registers the same `exynos-decon` platform name).

## Did the mission retain the original kernel? Was flashing required?

**Yes** — the original `4.14.253-gf7194c1d15ed-dirty` kernel is untouched and
running. **No kernel flashing was required** — the needed DMA-BUF infrastructure
was already compiled in. Kernel candidates flashed: **0**. Failed normal boots:
**0**. Partition writes: **0**.

## CPU-copy elimination evidence

The old bridge (`nuxel-wl-fb`) performed per frame: SHM `wlr-screencopy` CPU
readback → NEON 2× scale → XRGB→ABGR swap → `FBIOPAN_DISPLAY`. The new path does
none of these on the CPU: the compositor GPU-blits into a udmabuf and the DECON
imports it (SYSMMU-mapped) with DPP hardware scaling. See ZERO-COPY-PROOF.md for
the full evidence (225 frames, `failed=0`, `fault:0`).

## Final running kernel identity

`4.14.253-gf7194c1d15ed-dirty #1 SMP PREEMPT aarch64` (unchanged baseline).

## Performance (measured, not invented)

- **Boot time:** 28.908s baseline (unchanged; no boot change was made)
- **Zero-copy present throughput:** ~37 FPS sustained (pacing-loop bound, not
  hardware bound); the prior CPU bridge was measured-safe at 20 FPS (PERF17/18)
- **CPU copy/scale:** eliminated from the zero-copy test path (no memcpy/NEON in
  the new path; the compositor's GPU blit is device-local)
- **SYSMMU faults:** 0 across all 225 frames

*Frame-pacing FPS, power, thermal, and memory data for the production-integrated
path is NOT_TESTED (the path is not yet the active default session).*

## Remaining limitations (honest)

1. **NOT production-installed** — `nuxel-zc-present` is an isolated proof; the
   active session still runs `nuxel-wl-fb` (CPU bridge). Re-wiring the session
   requires Stages 7/11 (damage tracking, acq/rel fences, backlight, lockscreen
   security) before it can safely replace the default.
2. **Not pure scanout** — Phoc's HEADLESS backend does not expose `zwlr_export_
   dmabuf_v1` true scanout (verified "invalid arguments"); a full DRM/KMS
   backend would be needed for an absolute zero-GPU-blit scanout, but that
   requires `CONFIG_DRM_EXYNOS` which is unsafe here. The achieved path is
   "GPU-composed, DMA-BUF-presented" — a GPU-to-GPU blit, zero CPU.
3. **`release/s10plus/gpu/nuxel-session.sh`** — pre-existing stale sync (PERF18
   documented; not in this mission's critical path).
4. **Owner physical acceptance** — visual/touch/security confirmation is an
   owner gate (Stage 5/11), not yet performed.

## Exact Git commit / PR

Branch `cs/perf18b-zerocopy-bizznizz` was created from `origin/main`
(`47a2e855`). Commit and PR are produced at delivery time (see Stage 19). No
merge/release without separate owner authorization.

## Final installed device state

- Kernel: `4.14.253-gf7194c1d15ed-dirty` (unchanged)
- BOOT: sda14, original image (sha256 `da02faee…d920`, backed up)
- Presentation backend (active): `nuxel-wl-fb` (CPU bridge, known-good fallback)
- Zero-copy proven: `nuxel-zc-present` (isolated `/tmp`, not installed)
- systemd: 0 failed units, all graphics units active
- DTB/DTBO: untouched

---

*The zero-copy DMA-BUF presentation path is PROVEN on the physical phone. This
is a real, evidence-backed result — not a claim based on a kernel config option,
a `/dev/dri` node, or an offscreen EGL render.*
