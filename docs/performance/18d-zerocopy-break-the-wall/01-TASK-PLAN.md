# PERF18D — Structured Engineering Task Plan

Status log (latest first).

## DONE
- Stage 01: root cause investigation (refuted 42MB myth, kbase import surface,
  watchdog evidence, corrected DRM claim).
- Stage 05: CONFIG_DRM_VGEM render node live (#4) — WebKit drmMainDevice resolves.
- Stage 07: kernel build infra verified; built #5 (kbase import instrumentation,
  patch 0029 — 9 distinct PERF18D-IMPORT branch markers). Built on-device, BOOT
  packed (kernel-only swap, ramdisk byte-identical), dd-flashed to sda14,
  readback-verified, normal-rebooted. Booted clean: renderD128 + card0 + mali0 +
  fb0/fb1, 0 failed units.
- Standalone EGL/DMA-BUF import+render stress on #5: ok=50 bad=0, flat GPU mem,
  NO import failure (expected — failure needs the real compositor).

## DEFINITIVE NEW ROOT CAUSE (strace, kernel #5)
The GPU (gles2) compositor NEVER initialises; phoc falls back to pixman:
- /dev/mali0 is NEVER opened even with MESA_KBASE_NODE=/dev/mali0 set.
- kbase handshake ioctls (VERSION_CHECK 0x80/0, GET_GPUPROPS 0x80/3) are issued
  against the VGEM DRM node (renderD128/card0), which answers DRM_IOCTL_VERSION
  but not kbase, so they return ENOTTY and panfrost screen init aborts.
- The patched wayland_kbase_probe() "nuxel: kbase=..." log is ABSENT, i.e. the
  Wayland WSI kbase path is not taken by the deployed EGL lib (surfaceless build).
- Documented in ROOT-CAUSE-GPU-COMPOSITOR-GET_GPUPROPS.md +
  ROOT-CAUSE-VGEM-STEALS-RENDER-NODE.md.

## PRIMARY NEXT ACTION (single, concrete)
Rebuild + deploy the Experimental Wayland-WSI Mesa
(tools/s10plus/a67/build-mesa-kbase-wayland.sh, -Dplatforms=wayland,
pinned a5010bb447 + mesa-kbase-wayland-wsi.patch) so the compositor's GLES2
renderer opens /dev/mali0 and kbase GET_GPUPROPS succeeds. Requires the aarch64
podman build container (llvm/clang + meson) on the arm64 macOS host — podman
machine is currently NOT running / not connectable (infra prerequisite).
Verify phoc WLR_RENDERER=gles2 boots (mali0 opened, gles2 renderer up, no
pixman fallback) BEFORE returning to EGL_BAD_ALLOC / watchdog / native DECON.

## BLOCKERS / RISKS
- Mesa Wayland-WSI rebuild needs the podman aarch64 build env (currently down).
- Do NOT run the per-frame zero-copy DECON presenter against production until
  the watchdog root cause (CPU stall >5s, softdog panic) is understood+fixed.
- VGEM is required for WebKitGTK drmMainDevice but now shadows mali0 in the
  compositor render-device selection; the Mesa fix must keep both working.

## DEVICE STATE (safe, known-good)
- Kernel #5 (4.14.253-g73727632c863-dirty), 0 failed units, CPU bridge
  nuxel-wl-fb + phoc pixman. RenderD128/card0/mali0/fb0 intact.
- Recovery verified: known-good sda14 da02faee... on-device + host
  release/s10plus/nuxel-installed-s10plus-boot.img.gz + /tmp/perf18d-recovery/.
