# PERF18C — ZeroCopy Bizznizz: Final Report

## Summary

This mission re-attempted to turn the PERF18B DMA-BUF proof-of-concept into a
stable, production-default graphics pipeline on the Samsung Galaxy S10+
(SM-G975F / Exynos 9820 / Mali-G76 / Linux 4.14.253-gf7194c1d15ed-dirty).

**Result: the zero-copy path is NOT production-stable on this hardware and
remains opt-in.** The production default remains the known-good CPU bridge
(`nuxel-wl-fb`). This is a genuine, measured hardware/driver limitation, not an
incomplete implementation.

## What was done this mission

1. Verified rollback readiness with timestamped, checksummed backups and a
   guarded, independently-supervised rollback script
   (`/usr/local/bin/nuxel-perf18c-rollback.sh`).
2. Captured the real CPU-bridge baseline (20 FPS target, ~27.9 s boot,
   0 failed units, `nuxel-wl-fb` owner).
3. Diagnosed the prior PERF18C failure at the kernel/protocol level (strace):
   the second `zwlr_screencopy` `linux_dmabuf` capture causes phoc to close the
   Wayland connection (`recvmsg()=0` immediately after the 2nd copy).
4. Implemented `nuxel-zc-present-prod2.c`: a bounded buffer pool + correct
   retire-fence synchronization + damage-aware capture + adaptive pacing +
   single-owner lock + backlight/blank integration, replacing the per-frame
   udmabuf allocation of the earlier PoC.
5. Confirmed the improvement is real (single owner, correct fences, bounded
   allocation) but does not eliminate the underlying barrier: the compositor's
   panfrost renderer (`eglCreateImageKHR`) cannot import LINEAR udmabuf
   DMA-BUFs for the second and subsequent captures without GPU memory
   exhaustion (`EGL_BAD_ALLOC`).

## The exact blocker (measured)

- `CONFIG_DRM is not set`: no `/dev/dri`, no render node.
- Mesa panfrost is driven through the kbase `/dev/mali0` node (Nuxel patches);
  kbase exports only LINEAR, page-backed udmabuf DMA-BUFs.
- `wlr_linux_dmabuf` advertises only (fourcc, LINEAR) pairs.
- GPU memory is ~42 MB total; the Home PWA (WebKitWebProcess) consumes ~92%.
- Importing another LINEAR udmabuf DMA-BUF into the renderer fails with
  `EGL_BAD_ALLOC ("createImageFromDmaBufs failed")` on the 2nd/sustained use,
  terminating the compositor session.
- `zwlr_export_dmabuf_v1` (direct compositor-output scanout) is advertised but
  `capture_output` is rejected (`INVALID_METHOD`) because the headless output
  is not exportable.

The only stable path requires a DRM render node or kernel DRM support, which
the mission explicitly forbids (no kernel flashing).

## Production architecture (final)

- Default: CPU bridge `nuxel-wl-fb` (SHM screencopy + NEON 2x scale + XRGB->ABGR
  into `/dev/fb0`). Stable, 20 FPS target, idle-friendly.
- Opt-in: `nuxel-zc-present` via `nuxel-present-select.sh` + `/run/nuxel-zero-copy-opt-in`.
  GPU-composed, DMA-BUF-presented; zero CPU full-frame copy/scaling for the
  bounded interval it runs, with correct retire-fence synchronization.

## Physical state left on the phone

- `nuxel-wl-fb` active; `nuxel-present` inactive (CPU default).
- Kernel unchanged: `4.14.253-gf7194c1d15ed-dirty`.
- 0 failed systemd units.
- phoc + nuxel-wayland healthy.
- Boot ID (current test boot): `1f70f99e-b6a8-4cdb-82ae-7cf3086637c5`.

## Decision

Shipping a default that terminates the compositor after one captured frame is
unacceptable for stability and lockscreen security. The correct production
outcome is: CPU bridge default, zero-copy opt-in only, blocker recorded
honestly. The zero CPU-copy claim is accurate for the bounded interval it runs;
it is NOT a sustained capability on this hardware.
