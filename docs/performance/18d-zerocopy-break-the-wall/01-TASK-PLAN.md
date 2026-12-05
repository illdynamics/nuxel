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

## 2026-12-05 (FULL SEND session — major progress, white screen remains)

### Completed and verified live
- Kernel patches 0030 (fbdev backing) + 0031 (udmabuf iovmm) built on Apple
  Silicon host (aarch64-linux-gnu-gcc 15.2), packaged into BOOT candidate via
  boot/s10plus/build-candidate.sh, and flashed to /dev/sda14 (BOOT).
  - 0031 got a required compile fix: extern declaration for ion_dma_buf_ops
    (a global in ion.c exported by no header).
  - live-required.config corrected: CONFIG_DRM_VGEM=y (was stale 'n'; the live
    kernel #5 has VGEM providing /dev/dri/renderD128 for WebKit enumeration).
  - New kernel boots clean: boot_id 26ded4a9-dd3b-..., 4.14.253-gf7194c1d15ed-dirty #2.
  - Known-good kernel #5 boot (36b42411...) backed up on-device + host.
- Native DECON backend activation (kernel #2 + cleared graphics-safe latch):
  - WLR_BACKENDS=nuxel-decon,libinput, WLR_RENDERER=gles2, MESA_KBASE_NODE=/dev/mali0.
  - native-decon stats: submitted>0, completed>0, display_owned=1,
    secure_authorized=true, lock_generation=1, fatal=false, buffer reuse.
  - Fixed TWO live defects (commit e3afa9ca):
    a) synchronous retire-fence probe (command-mode panel returns an
       already-signalled retire fence for COLOR/black frames → the 250ms
       deadline spuriously failed the backend).
    b) Phoc now calls wlr_nuxel_decon_set_generation() at output init so
       b->generation is non-zero and authorize() succeeds.
  - Rebuilt libwlroots (ninja) + phoc 0.54 (meson+ninja) on-device.
- DEFECT Q partial: removed un-gated GSK_RENDERER=cairo + LIBGL_ALWAYS_SOFTWARE=1
  from nuxel-session.sh (commit 0a8c1e14). PWA host now runs GSK_RENDERER=gl,
  GDK_GL=gles, no software forcing.

### REMAINING BLOCKER (DEFECT Q — white compositor content)
Native DECON transport is CORRECT (frames submit+complete, HW scaling, reuse,
secure generation), but the composite OUTPUT is uniformly white and freezes
after ~8 frames. WebKitWebProcess runs at ~56% CPU (actively rendering) with
kbase/panfrost EGL up; phoc has /dev/mali0 open and no llvmpipe/softpipe.
The white is either (a) a pixel-format/byte-order mismatch in the native
backend's DECON format mapping, or (b) Home/WebKit not committing real surface
content (white clear color + no damage). This is the documented white-screen
failure signature. NOT yet root-caused. Do NOT reboot — the white screen would
be treated as a failed candidate.

## 2026-12-05 (FINISH HIM session — WHITE SCREEN RESOLVED, Level 4 active)

### Root causes of the white screen (BOTH fixed)
1. **Kernel non-ION IOVA mapping (patch 0031).** udmabuf's dma_buf_map_attachment()
   yields a per-page (~4KB) scatterlist (~1100 entries for 720x1520x4).
   sg_dma_address(sgl) passed DECON only the FIRST segment; it scanned out garbage
   after that page (uniform white) while submit/complete counters kept working.
   Fix: iovmm_map() maps the whole buffer to one contiguous device IOVA (same API
   ion's ion_buffer_iova_create uses). Rebuilt + flashed as kernel #3
   (4.14.253-gf7194c1d15ed-dirty #3, boot 666b4347). A complete 0032 patch
   (udmabuf dma_map_sg(orig_nents)+dma_unmap_sg symmetry, full-SG coverage audit,
   -EHOSTDOWN instead of a fake fence on the off-state skip, full error cleanup)
   is committed.

2. **Stale deployed nuxel-graphics-profile.** Missing
   WEBKIT_DMABUF_RENDERER_DISABLE_GBM=1 and WEBKIT_WEBGL_DISABLE_GBM=1, so
   WebKitGTK 2.54 bound VGEM (/dev/dri/renderD128) instead of Mali kbase,
   constructed AcceleratedSurface (needs drmMainDevice()/GBM), painted white and
   spun ~56% CPU while the compositor saw no damage (white Home + ~8-frame stall).
   Deployed the canonical profile. Also deployed the native wrapper
   (WLR_BACKENDS=nuxel-decon,libinput) that was still the stale headless copy.

### Verified live (kernel #3)
- WLR_BACKENDS=nuxel-decon,libinput; WLR_RENDERER=gles2; MESA_KBASE_NODE=/dev/mali0.
- native-decon: buffers_seen=2, reuse=72+, display_owned=1, secure_authorized=true,
  lock_generation=1, fence_timeouts=0, failed_commits=0, fatal=false.
- Home renders 14k+ distinct colors (dark navy theme), no white, 0 failed units.
- GTK GLArea: GL_RENDERER=Mali-G76 MC12 (Panfrost), OpenGL ES 3.2, kbase udmabuf
  export path works. (GLArea's DMA-BUF client transport then hits the documented
  kbase re-import limit: eglCreateImageKHR EGL_BAD_ALLOC "invalid dmabuf size".)

### Architecture (shipped)
GTK/WebKit (Mali EGL render, SHM client transport) -> Phoc gles2/panfrost ->
persistent udmabuf DMA-BUF swapchain -> native nuxel-decon -> S3CFB_WIN_CONFIG
(fd_idma, zero CPU copy) -> DPP scale 720x1520->1440x3040 -> AMOLED.
Compositor->panel is zero-copy. Client->compositor is SHM (kbase re-import limit).

### Remaining (not FULL_SUCCESS)
Sustained animated workload + endurance (60s/10m/30m/60m), full regression
(connectivity/audio/security), 3 consecutive healthy reboots with native default,
Stremio acceptance, and explicit lock/unlock generation producers (initial
generation wired; secure lockscreen producers/transitions still to verify).
