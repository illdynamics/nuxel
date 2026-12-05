# PERF18D Status — continuation, full live-state audit complete

## Live state (verified 2026-12-05 ~12:24, boot `ad905040`)
- Kernel: `4.14.253-g73727632c863-dirty` (expected, matches decon-uapi.h)
- Boot OK, 0 failed systemd units, uptime healthy
- **Renderer: `WLR_RENDERER=pixman` (CPU/software) — hardware path is LATENT OFF**
  - Cause: `/var/lib/nuxel/graphics-safe` (persistent latch) + `/run/nuxel-gpu-fallback`
  - phoc (pid 5729) on pixman; `nuxel-wl-fb` (CPU bridge, pid 6032) owns the display
  - Mali `gpu_memory=0` (nothing hardware-rendering)
- `nuxel-zc-present` (zero-copy presenter) NOT running; `nuxel-present.service` disabled
- WebKit STABLE (WebKitWebProcess + NetworkProcess + pwa-host running)
- Mali nodes present and 0666: `/dev/mali0`, `/dev/udmabuf`

## Source state (branch `cs/perf18d-zerocopy-break-the-wall` @ `dc289a71`)
- Committed source is AHEAD of the independent audit snapshot in most respects.
- DEFECT A (persistent pool): FIXED — `prod2.c` uses `pool_create()` once, reuses slots.
- DEFECT B (damage-aware): FIXED — uses `copy_with_damage` when not full.
- DEFECT C (fence check): FIXED — `nuxel_fence_status()` via `SYNC_IOC_FILE_INFO` + poll err/EINTR.
- DEFECT D (stride): FIXED — `nuxel_dmabuf_alloc` 64-byte (DPP) align, NOT 4096; `src.f_w = pitch/4`.
- DEFECT E (atomic ownership): FIXED — `flock()` on `/run/nuxel-fb-owner.lock`, never unlinked.
- DEFECT F (wake generation): FIXED — `slot_wake_confirmed()` requires `frame >= wake_first_frame`.
- DEFECT G (secure frame): compositor-as-content-authority model (documented); `lock_generation` invalidations.
- DEFECT H (blocking dispatch): FIXED — `pump()` uses `wl_display_prepare_read`/poll/read_events/cancel.
- DEFECT I (GPU stress test): FIXED — real shader draw + sample + render-target + readback verify.
- DEFECT J (canonical wlroots patch): FIXED — `wlroots-kbase-linear-dmabuf.patch` contains device-selection fix.
- DEFECT K (canonical presenter): FIXED — rootfs/deploy use `build-zc-prod2.sh` -> `nuxel-zc-present`.

## Remaining real work (verified this session)
1. **Boot-crash-loop**: presenter `darken()` wrote `BL_POWER=4` (panel POWERDOWN) during early boot
   -> full `decon_disable` sequence concurrent with CP modem init -> crash-loop.
   **FIXED in prod2.c this session**: `darken()` is now backlight-only; panel power-down only on explicit screen-off.
   - Built cleanly on-phone with `-Werror` -> `/tmp/zcbuild/nuxel-zc-present-new`.
2. **DEFECT L drift**: installed `/usr/lib/nuxel/nuxel-wayland-gpu-wrapper.sh` has 3 uncommitted changes
   (persistent-safe latch, shader-cache re-enable, minor comment) vs source `tools/s10plus/a67/`.
   - Must reconcile source <-> installed, then regenerate manifest/SHA256.
3. **Operational promotion**: clear `graphics-safe` latch to re-enable Mali GLES2, enable
   `nuxel-present.service`, verify zero-copy presenter stable across reboots.

## Recovery
- Full working generation backed up to `/var/lib/nuxel/recovery/perf18d-baseline-20261205T122417/`
  (binaries + systemd units + wrapper + SHA256SUMS). SSH intact.

## Session 2 progress (2026-12-05 ~12:25-12:30)
### Hardware GLES2 compositor RESTORED
- Cleared runtime fallback + moved `graphics-safe` latch aside, restarted nuxel-wayland.
- phoc now: `WLR_RENDERER=gles2`, `MESA_KBASE_NODE=/dev/mali0`, 3x mali0 fd + udmabuf + dmabuf_udmabuf.
- Boot probe: `renderer=Mali-G76 MC12 (Panfrost)`, `gl_version=GLES 3.2`, `ready=true`.
- Mali gpu_memory=3253 (phoc 2960 + pwa-host 293) -> hardware rendering ACTIVE.
- 0 failed units.

### Fixed presenter VERIFIED live (non-boot, controlled)
- Deployed fixed binary (docken soft, no panel powerdown at boot).
- Ran 12s foreground: allocations=3 imports=3 reuse=1 buffer_generations=1 completed=2
  capture=2 gpu_owned=1 display_owned=1 fence_timeouts=0 failed_imports=0 failed_commits=0
  damage_frames=1 secure_authorized=true wake_pending=false fatal=false.
- WAKE_COMPLETED generation=2 frame=1. No crash. Persistent pool + correct sync proven live.

### Remaining confirmed defect (Stage 12 app transport)
- WebKitWebProcess opens `/dev/dri/renderD128` (VGEM) NOT `/dev/mali0`, despite
  MESA_KBASE_NODE + panfrost override env. VGEM shadows mali0 for drmMainDevice()
  in WebKit's GBM/Wayland path -> WebKit web content is software/SHM, not
  hardware DMA-BUF transport. phoc compositor itself is correct (direct mali0).

### Next decisive step
- Install fixed binary as canonical `/usr/lib/nuxel/nuxel-zc-present`.
- Enable nuxel-present.service (zero-copy default), disable nuxel-wl-fb (CPU bridge).
- Reboot and verify zero-copy presenter survives as production default.
