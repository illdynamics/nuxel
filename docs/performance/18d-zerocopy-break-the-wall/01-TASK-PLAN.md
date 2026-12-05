# PERF18D — Structured Engineering Task Plan

Status log (latest first).

## 2026-12-05 (this session)

### Verified live on device (SSH root@10.11.12.99)
- **Mali-G76 hardware GPU is functional.** Direct kbase EGL probe (bypassing
  the graphics-safe latch):
  `GL_RENDERER=Mali-G76 MC12 (Panfrost)`, `GL_VERSION=OpenGL ES 3.2
  Mesa 26.3.0-devel (git-a5010bb447)`, real frame rendered, glGetError=0x0.
  The earlier "Mesa Wayland-WSI rebuild needed" blocker is RESOLVED — the
  patched panfrost/kbase Mesa is installed and works.
- **GPU render + DMA-BUF stress test passes** (DEFECT I fixed):
  `nuxel-dmabuf-render-stress cycle 50 720 1520` →
  `RESULT ok=50 bad=0 allocations=3 imports=3 reuse=47 fds=4`.
  Persistent bounded pool of 3; 47 reuses; no per-frame allocation; no FD leak;
  pixel verification clean. Real draws (pattern + sampling), not glFinish.
- **Canonical presenter compiles clean natively** (aarch64, -Werror):
  `nuxel-zc-present-prod2.c` + shared headers build to
  `/usr/lib/nuxel/nuxel-zc-present` with no errors (DEFECT K resolved — the
  rootfs builder already uses `build-zc-prod2.sh` → prod2.c).

### Source audit findings (DEFECT A–L)
- DEFECT A–J: already resolved in current HEAD `nuxel-zc-present-prod2.c` and
  the canonical `wlroots-kbase-linear-dmabuf.patch`. The persistent pool,
  damage-aware capture (`copy_with_damage`), real fence-status checking,
  64-byte row alignment (not 4096), atomic flock ownership, wake-generation
  gating, non-blocking prepare-read event loop, and the kbase device-selection
  fix (skip VGEM render-node discovery) are all present.
- DEFECT K: resolved (rootfs builds prod2.c → /usr/lib/nuxel/nuxel-zc-present;
  deploy script + selector + service all consistent).
- DEFECT L: RESOLVED this session — regenerated gpu-manifest.json/SHA256SUMS
  (stale wlroots patch hash), synced nuxel-wayland-gpu-wrapper.sh release copy,
  and updated the stale WebKit compositing-mode test. All graphics tests pass:
  39 passed (pwnage50000/53000/60000). Committed 4487bf74.

### Current live runtime state (SAFE / recovery)
- Kernel #5 (4.14.253-g73727632c863-dirty), boot id 4b02cc10..., 0 failed units.
- **CPU bridge active**: `nuxel-wl-fb` (pid 6011) owns /dev/fb0; phoc runs
  `WLR_BACKENDS=headless` + pixman (software) because the persistent
  `graphics-safe` latch (`/var/lib/nuxel/graphics-safe`) forces software mode.
- Panel healthy: backlight=12800, bl_power=0 (NOT white/dim).
- GPU driver stack installed but NOT loaded into phoc: `libgallium_dri.so`
  (27.5MB patched panfrost), `libEGL_mesa.so.0.0.0` (kbase patched), correct
  `/usr/lib64/dri/panfrost_dri.so` symlink, `/dev/mali0` present.

## REMAINING (production Level 4 promotion)
The hardware path is proven working but NOT yet the live default. To promote:
1. Remove the persistent `graphics-safe` latch.
2. Restart `nuxel-wayland` so phoc boots `WLR_RENDERER=gles2` with
   `MESA_KBASE_NODE=/dev/mali0` (the bounded kbase egL probe guards this:
   if it fails, pixman fallback is automatic).
3. Swap `nuxel-wl-fb.service` → `nuxel-present.service` (zero-copy presenter)
   as the display owner, so DMA-BUF frames go direct to DECON.
4. Verify NO white/dim screen BEFORE any reboot; watch for the softdog panic
   boot-loop that previously landed in TWRP (root cause: presenter darken()
   BL_POWER power-down during early boot concurrent with CP init — already
   fixed in 6acba824 to soft-darken only).
5. Sustained workload + reboot persistence + Stremio Parks&Rec demo.

## DEVICE RECOVERY (verified)
- Known-good boot image: kernel #5 g73727632c863 boots clean (the boot-loop
  was userspace, not kernel). Host backup at
  release/s10plus/nuxel-installed-s10plus-boot.img.gz.
- TWRP recovery agreement: a planned recovery entry is intentional; an
  unexpected return to TWRP after requesting normal boot = candidate FAILED.
