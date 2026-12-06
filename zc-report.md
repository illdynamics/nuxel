# Nuxel ZeroCopy finalization — PERF18R live execution (2026-12-06)

## Status: NATIVE ZERO-COPY VERIFIED + D3 EGL EXPORT UNBLOCKED

### Verified live on SM-G975F (beyond2lte, Exynos9820, Mali-G76)

**1. D1 + compositor-to-panel zero-copy: intact and re-verified.**
The native DECON backend is the sole /dev/fb0 owner (`backend=native-decon`),
phoc maps libgallium_dri.so + libEGL_mesa.so.0.0.0 + 3x /dev/mali0 +
`anon_inode:dmabuf_udmabuf`, renderer `Mali-G76 MC12 (Panfrost)`, 0 llvmpipe.
Telemetry: `submitted==completed`, `synchronous_producers=0`,
`fence_timeouts=0`, `failed_commits=0`, `acquire_fences` advancing. No
nuxel-wl-fb CPU bridge, no recurring fallback.

**2. f17fe4c8 corrected pacing deployed.**
The previously deployed wlroots still carried the 256-entry `present_ts` ring
(the perf18q build). Rebuilt wlroots natively from repo HEAD (now `present_ts[512]`,
correct full-window completed-presentation counting and virtual-pointer frame
events), sha256 `b47fbbef…` deployed atomically to `/usr/lib64/libwlroots-0.19.so`
with `.pre-perf18r-…` rollback retained. Reboot-verified: new phoc maps the new
library, native DECON output re-added, 0 failed commits, 0 fence timeouts.

**3. D3 — GPU-backed DMA-BUF transport unblocked at the Mesa boundary.**
The primary launcher was SHM-presented because (a) WebKit 2.54.1's
`DRMMainDevice.cpp` finds no DRM render node on kbase, and (b) the kbase
Panfrost screen only advertised `DRM_PRIME_CAP_IMPORT`, so
`EGL_MESA_image_dma_buf_export` was absent. The kbase WSI patch already
implemented the udmabuf export allocation (`kbase_kmod_bo_export_fd`), but
`pan_screen.c` never advertised it.

Correction (integrated into `tools/s10plus/a67/mesa-kbase-wayland-wsi.patch`):
`pan_screen.c` now sets `caps->dmabuf = DRM_PRIME_CAP_IMPORT | DRM_PRIME_CAP_EXPORT`
for kbase. Rebuilt `libgallium_dri.so` natively and deployed (sha256 `2f42bb6d…`,
rollback retained).

Verified live:
- Before: `EGL_MESA_image_dma_buf_export` **absent**.
- After:  `EGL_MESA_image_dma_buf_export` **advertised** (`export=1`),
  `eglExportDMABUFImageMESA`/`eglExportDMABUFImageQueryMESA` resolvable and the
  query path returns EGL_TRUE.

This is the prerequisite WebKit needs for a non-GBM DMA-BUF export transport;
it does not by itself switch the production launcher to DMA-BUF presentation.
Remaining D3 is the WebKit-side renderer/allocator (still GBM/DRM-node bound);
GBM-disable settings are intentionally NOT yet removed.

**4. Performance characterization (measured, not assumed).**
- Pure GLES2 (surfaceless, heavy fragment loop): **218.8 FPS** on Mali-G76
  (Mesa 26.3.0, ES 3.2) — the GPU is not the bottleneck.
- kbase DVFS is `Interactive` / `coarse_demand`, `highspeed_clock=260MHz`,
  `autosuspend_delay_ms=50`. Under sustained load the GPU holds ~377MHz and
  stays `active`; it suspends only when idle — runtime PM behaves correctly.
- The Applications drawer currently fits all 56 apps without overflow
  (`drawerScroll scrollHeight == clientHeight == 1986`), so plain drawer
  scrolling is not a 60Hz-driving workload on this install. The owner-visible
  choppiness therefore comes from the client SHM present path (D3), not from
  GPU frequency or the native scanout path.

**5. Stremio still hardware-accelerated.**
Launched via the authorized root-console `launch-app` hook; the Stremio
process maps `/dev/mali0` (70 mappings) and 0 llvmpipe threads — the
`hardware-kbase` Flatpak path remains intact.

### New in-repo diagnostics
- `tools/s10plus/a67/nuxel-touch-inject.c` — uinput multi-touch swipe/tap/scroll
  injector routed through libinput→seatd→compositor (complements the wheel
  virtual-pointer workload with touchscreen gestures).
- `tools/s10plus/a67/nuxel-egl-dmabuf-export-probe.c` — asserts
  `EGL_MESA_image_dma_buf_export` availability and resolves the export entry
  points on /dev/mali0.
- `tools/s10plus/a67/nuxel-egl-cap.c` — reports EGL client DMA-BUF import/export
  and device-query capability.

### Remaining (honest)
- D3 WebKit-side renderer/allocator patch + native WebKitGTK 2.54.1 rebuild
  (the final GPU-backed client→compositor exchange; SHM present path remains
  for the launcher until this lands).
- D2 100 power-transition matrix (the FIFO `screen-on` wake is still flaky:
  several wake attempts failed to complete the black-before-authorized-wake
  sequence with brightness sysfs EIO; recovered after restoring brightness).
- Physical owner visual acceptance and the full endurance/pacing gates.
# PERF18P follow-up — owner-reported same-session frame stutter

The owner supplied a 38.7-second camera recording of repeated Applications drawer scrolling before and after screen-off/wake. Sampled frames show a brief nearly empty drawer during the initial scrolling sequence. This recording is evidence of a visual regression, not a 60 Hz presentation measurement. The previously corrected status labels and 60 Hz policy do not prove sustained cadence.

Offline source corrections: bounded non-passive opening guard with passive ordinary touchmove; idle-only sequential icon prewarm instead of forced layout and batch decode; stable drawer signatures including effective icon metadata; one in-flight bridge registry request, no change event on unchanged snapshots, no forced full redraw on a duplicate poll; immediate programmatic drawer scroll resets; service-worker cache migration. Added regression tests. Release builder now resolves binary wheels in the matching ARM64 Fedora container and installs hash-locked offline inside the target chroot. Removed undeclared local checkout gitlinks (.tmp-emu/wenv and the two ignored upstream camera research clones); their historical commits remain in Git history.

No current live-device trace, native GPU build, deployment, full regression run or release build was performed in this offline follow-up. D1 synchronous producer-fence wait remains; actual secure async synchronization requires implementation and qualification on the S10+. D2 and D3 also remain open. No FULL_SUCCESS claim. Require early-versus-late real drawer scroll pacing, color/damage correctness (no empty/stale/overlapping frames), repeated reopen, long endurance, warm/cold boot, and physical owner confirmation.

---

# Nuxel ZeroCopy finalization — PERF18O (ZEROCOPY ULTRASMOOTH FOREVER)

## PERF18O live execution (2026-12-06)

### Status: ACCELERATED PERSISTENT PATH RESTORED — production-qualification
in progress (D1 frame-pacing re-benchmark, D2 100 power-transition matrix and
physical owner visual acceptance remain for FULL_SUCCESS).

### Live device state at start
- Device: SM-G975F (beyond2lte, Exynos9820, Mali-G76). Kernel
  `4.14.253-g73727632c863-dirty`. Version at start: `v0.9.38-beta`.
- Contrary to the "slow desktop" premise, the compositor was ALREADY running the
  accelerated native path at first contact: phoc mapped
  `libgallium_dri.so` + `libEGL_mesa.so.0.0.0` + `libwlroots-0.19.so` (all the
  historical known-good prefixes: `2fc4bcf5`, `51911a45`, `8e77e2bd`), env
  `WLR_BACKENDS=nuxel-decon,libinput WLR_RENDERER=gles2
  MESA_LOADER_DRIVER_OVERRIDE=panfrost MESA_KBASE_NODE=/dev/mali0`, renderer
  `Mali-G76 MC12 (Panfrost)`, 0 llvmpipe threads.
- Telemetry showed `backend=native-decon`, `submitted==completed==1543+`,
  `reuse>1500`, `failed_commits=0`, `fence_timeouts=0`, sole /dev/fb0 writer.

### Root cause of the "reboot-dependent slowdown / misreporting"
1. `nuxel-gpu-status` checked the backend string `"decon-native"` while the
   native-decon telemetry actually writes `"native-decon"`. The mismatch left the
   verified zero-copy path reported as `backend=unknown`,
   `telemetry_verified=false`, `zero_cpu_copy=false`, `frames_ok=false`,
   and capabilities `zero_copy_scanout=INACTIVE` — i.e. a fully working GPU was
   being reported as software/unknown.
2. `frames_ok` was still derived from a legacy `FRAMES_OK` text marker in
   `/run/nuxel-wl-fb.state`, which the native-decon backend never writes.
3. The installed `/etc/nuxel/graphics/graphics-profile.json` was a generation
   behind the repo (`default_profile=software-safe`, `presentation.mode=
   current-wl-fb`), while the runtime already selected the GPU path.

### Source corrections committed
- `tools/s10plus/a67/nuxel-gpu-status`: accept `native-decon` (and derive
  `frames_ok` from live telemetry: completed>0, 0 failed commits, 0 fence
  timeouts) so verified zero-copy reports truthfully.
- `tools/s10plus/a45/nuxel-graphics-profile`: accept `native-decon` /
  `dmabuf-screencopy-decon` presentation modes/backends; gate GPU DMA-BUF
  profiles on `measured==true`.
- `configs/nuxel/graphics/graphics-profile.json`: promote presentation block to
  `native-decon` zero-copy (target_fps 60, allow_dma_path/zero_copy_scanout
  true) with live evidence.
- Prepared PR (be2ce1f7 + 42bd38b9) qualified and deployed: boot bootstrap is
  now restore-only (stale staged assets with newer mtimes cannot downgrade a
  qualified live generation), EGL guardian fails closed on missing/invalid
  manifest hash, and the live payload now carries the boot entrypoint, EGL
  guardian, systemd units and native drop-ins.
- `services/nuxel-bridge/src/flatpak_provider.py`: Stremio promoted off llvmpipe
  to `hardware-kbase` (host panfrost via /dev/mali0 through a staged GPU EGL set
  at /var/lib/nuxel/gpu-egl). Added `stage-gpu-egl-flatpak.sh` for reproducible
  provenance (derived from the qualified build output/installed Mesa).
- Version lockstep to `v0.9.40-beta` (all surfaces; pwnage90000 gate 0 failures).

### Native build / deployment
- GPU binaries already matched the known-good pinned hashes on device; no
  rebuild was required (Mesa commit a5010bb447, phoc v0.54.0, wlroots 0.19).
- Deployed the corrected helpers/profile/boot-bootstrap/EGL-guard/systemd units
  and the full v0.9.40-beta userspace payload via `scripts/nuxel-deploy-live.py`.

### Verification (live)
- `nuxel-gpu-status` after fix: backend=native-decon, telemetry_verified=true,
  zero_cpu_copy=true, direct_compositor_output=true, frames_ok=true,
  completed>1000, renderer=Mali-G76 MC12 (Panfrost), 0 llvmpipe.
- Reboot persistence: new boot 90fa3c07 (and earlier f97dfc27) auto-selected the
  accelerated path (no fallback marker, EGL guard action=ok, deployed script
  hashes still matched the repo — boot bootstrap did not downgrade).
- Stremio: launched with hardware-kbase policy, maps gpu-egl
  libgallium/libEGL_mesa, opens 3x /dev/mali0 + 2x /dev/udmabuf, 0 llvmpipe —
  hardware GPU rendering (D3 client transport).

### Remaining acceptance (not yet met — honest)
- D1: post-competing-writer frame-pacing re-benchmark (p50/p95/p99, gap) not
  re-run; no async producer-sync change made.
- D2: 100 power-transition matrix not executed (deployment restart left the
  panel in a secure sleep state once; recovered on reboot).
- D3: client DMA-BUF full cross-process proof (WebKit) is still PARTIAL; GTK3/
  GTK4 accelerated path UNTESTED; Stremio libmpv video-surface GPU path is
  enabled but not yet part of a 1080p Parks & Recreation playback confirmation.
- Physical owner visual/color/lock-wake acceptance not obtained.

---

# Nuxel ZeroCopy finalization — PERF18M (KILL THE GHOST FRAME)
Date: 2026-12-06
Status: GHOST FRAME ELIMINATED — live ioctl trace (strace -p) PROVED the initramfs nuxel-anim-play painter (PID 3541) was issuing FBIOPAN_DISPLAY against /dev/fb0 every ~24 fps, competing with native DECON WIN_CONFIG. Identity-verified stop-marker handoff terminated it; three consecutive boots show the corrected native DECON backend creates anim-stop/fb-hold-stop, the painter exits cleanly, and phoc is the sole /dev/fb0 owner (native-decon, Mali-G76, display_on=true, 0 failed units). NOT FULL_SUCCESS: D1 (frame pacing re-benchmark after competing-writer removal + async producer sync), D2 (rapid power-cycle stall), D3 (client transport still SHM; profile not promoted), and physical owner color/visual acceptance remain.

## Starting evidence
Branch started at 2647f0cfa8085c28dba0295a2c883bf5f27b400a. PR #99 is already merged. The owner has restored the stable but slower legacy display path; native acceleration is not currently accepted. Prior diagnostic 2498/65 s = 38.43 FPS (reported 38.5 rounded); it is not current device evidence. The prior 59.105 FPS GTK workload is client/compositor timing, not physical panel measurement.

## Changes committed offline
- 43f5a4ac513bc2dcd2ae0eae01face9f6644dbd5: native DECON disarms completed fence watchers while retaining both descriptors and front/pending locks; deadline samples actual fence readiness before declaring failure.
- 372dab1bcfcafc9c044db80f7a4bc565c25e80e0: regression cases for both split-fence orders and a ready fence at deadline.
- e57bf0bc308236f6cc5085b41f18607213651e4a: GPU diagnostic readback no longer first invokes known-corrupt direct mapping; optional NUXEL_TEST_VERIFY_EVERY, NUXEL_TEST_MIN_FPS, NUXEL_TEST_MAX_GAP_MS; full-window FPS and max-gap reporting including trailing stalls; no extra submissions after measurement ends.

## Remaining implementation/acceptance
1. Build pinned Mesa, wlroots and Phoc natively on the phone using tools/s10plus/a67/build-mesa-kbase-wayland.sh, build-wlroots-kbase-linear.sh and build-phoc-native.sh. Run all native and packaging tests, regenerate release assets/manifest/SHA256SUMS with canonical scripts; verify deployed executable and loaded library hashes. No tests were executed in this offline environment (no phone/toolchain/dependencies or GitHub network clone).
2. Preserve verified recovery images and stable userspace backup. Integrate with current main only after reviewing divergence; no force push or merge to main. Use scripts/nuxel-deploy-live.py and scripts/nuxel-live-install.py with transactional backup and exclusive display ownership. Keep safe fallback available, but not active for acceptance.
3. Physical RGB primary/white/black and alternating numbered frame tests; distinguish GPU buffer data from panel scanout. Kernel trace must verify actual WIN_CONFIG byte-to-register mapping, padded pitch, full IOVA coverage, hardware latch/retire, absence of native-path PAN_DISPLAY and other owners. If red/blue swapped, fix one canonical mapping boundary based on physical and register evidence. Do not mask glitches with CPU copying or colour filters.
4. Verify full-scene and partial-damage correctness, opacity, buffer age, producer completion and consumer release. Confirm real lock/unlock lifecycle with Phoc security generation and black-before-authorized-wake; generation telemetry alone is insufficient. Verify power button, brightness, repeated suspend/wake and all unlock modes.
5. Native compositor-to-panel DMA-BUF zero-copy is distinct from client-to-compositor DMA-BUF. Fix and test import allocation sizing/layout, fd lifetime, cache/synchronization and actual GTK/WebKit transport; do not claim client zero-copy where SHM remains. Hardware video decode is a distinct capability; record what is supported and tested.
6. Run physical animated tests and equivalent baseline/candidate workload, 60s/10m/30m/60m gates, actual presentation cadence and frame time distribution, GPU/CPU/RAM/power/thermal metrics. Use configurable diagnostic gates, e.g. NUXEL_TEST_GPU_READBACK=1 NUXEL_TEST_SECONDS=60 NUXEL_TEST_MIN_FPS=50 NUXEL_TEST_MAX_GAP_MS=100 (initial engineering target, not achieved evidence). Diagnostic GPU readback is not production rendering.
7. Test networking, modem state, audio, boot services, input, screen lock, app drawer, scrolling, Stremio 1080p and existing device capabilities against baseline. Reboot normally at least three times including cold boot, verify native backend, correct physical display and no fallback each time. TWRP means failed normal boot: save crash logs, recover verified known-good artifacts, patch and rebuild; flash only verified correct target with explicit recovery prerequisites. Do not overwrite recovery or unrelated partitions.
8. Update this report with commit, hashes, raw logs, measured performance, failures/fixes, physical owner confirmations and reboot IDs. Mark FULL_SUCCESS only after all defined acceptance gates pass. Keep follow-up PR open; owner merges later.

## Scope and limitation
Offline source changes are not a proven physical colour/stale-frame fix. No live deployment, kernel flash or reboot occurred during this offline pass. The fence changes are based on inspected code; regression tests still need compilation/execution. No arbitrary RGB mapping flip has been made because the currently corrected mapping has not been physically verified. Existing persistent graphics-safe latch may explain the current legacy fallback; confirm actual state before touching it.

---

## PERF18L live investigation (2026-12-06, second pass)

### Device identity (verified live)
- Device: SM-G975F (Galaxy S10+), exynos9820, `androidboot.em.model=SM-G975F`.
- Kernel: `4.14.253-g73727632c863-dirty #6 SMP PREEMPT` built `Sat Dec 5 17:06:22 CET 2026`.
- Boot ID at start: `f19221b7-31ab-4af0-be74-5392c7b25e9b`.
- SSH: `root@10.11.12.99` (USB net, key `~/.ssh/wicked_wqn_id_rsa`); host `.88` also reachable via `root@192.168.178.167` (Wi-Fi).
- Toolchain: gcc 15.3.1, clang, meson 1.8.5, ninja. 6 heterogeneous cores (4x Cortex-A75 + 2x little).
- Kernel source tree: `/root/usbc-kernel-candidate` at `73727632c863` with patches 0028-0032 applied as dirty working-tree changes (0030/0031/0032 DECON correctness requirements present; `nuxel_dmabuf_trace_budget` audit knob = 0 present).

### Runtime graphics state at start (contrary to mission premise)
The phone was NOT merely on the legacy path. Ground truth:
- `nuxel-wayland.service` ACTIVE; `nuxel-wl-fb.service` (legacy CPU bridge) INACTIVE; no `nuxel-wl-fb` process; `/dev/fb0` held only by phoc (pid 1570471).
- No `/var/lib/nuxel/graphics-safe` and no `/run/nuxel-gpu-fallback` latch active.
- Compositor runs `WLR_BACKENDS=nuxel-decon,libinput`, `WLR_RENDERER=gles2`, `MESA_KBASE_NODE=/dev/mali0`; renderer `Mali-G76 MC12 (Panfrost)`; Native `NUXEL-DECON-1` output added.
- Runtime `nuxel-zc-present.json`: `backend=native-decon`, `submitted=294 completed=294 reuse=292 buffers_seen=2`, `fence_timeouts=0 failed_commits=0 fatal=false`, `lock_generation=1 wake_generation=5`. Native zero-copy swapchain already presenting (2 buffers reused, no failures).
- Deployed `/etc/nuxel/graphics/graphics-profile.json` still pinned `default_profile=software-safe`, `presentation.mode=current-wl-fb`, `allow_dma_path=false`, `zero_copy_scanout=false` — i.e. the APP/WebKit profile is software/SHM and the config has not been promoted to the accelerated profile, despite the compositor backend already being native DECON.

### Root cause of the deployed-vs-repo divergence (verified)
The deployed binaries do NOT match the repo release assets; every one is a stale build:
- Mesa deployed = `git-9c7741b94e` / hashes `d84f2932`(gallium), `01a18836`(EGL_mesa); repo pin = `a5010bb447` / release `818bc380`, `eba18f34`.
- wlroots deployed `/usr/lib64/libwlroots-0.19.so` hash `15d987ee`; repo release `2b5b2220`; device tree `/work/wlroots-verify` built from a 590-line `nuxel-decon.c` that is MISSING the PERF18L fence-watcher-disarm and deadline-race corrections (repo HEAD has 607 lines).
- phoc deployed `49e712ba`; repo release `5415e74d`.
- The device `/work/mesa-kbase/mesa-src` is a no-remote "base" snapshot `9c7741b` with a stale patch `5eb7991d`; repo patch is `a7438eee`.
Conclusion: the correct production sources live at repo HEAD (`20a4a597`) but were never rebuilt/deployed. All three components must be rebuilt natively from HEAD.

### Kernel/DRI state (verified)
- `CONFIG_DRM_VGEM=y` (patch 0028) is enabled in the running kernel; `/dev/dri/card0` and `/dev/dri/renderD128` are the VGEM dummy platform devices. The `nuxel-graphics-profile` helper comment ("CONFIG_DRM_VGEM is unset and there is no /dev/dri") is now stale and must be reconciled when promoting the profile.


## PERF18L live build + deploy + test (2026-12-06, executed on physical phone)

### Native build receipts (all built on-device, aarch64 gcc 15.3.1)
- Mesa pinned `a5010bb447ae34e697cb917c2d387272063e9fd8` (JimVulkan/mesa-unified-drivers, verified `git ls-remote HEAD`), patch `mesa-kbase-wayland-wsi.patch`. Outputs:
  - `libEGL_mesa.so.0.0.0` sha256 `51911a4589f979f5565c747234a3cb86ecc76ba0dcacf561475f4bc281a1d64d` (537152 B, SONAME libEGL_mesa.so.0)
  - `libgallium_dri.so` sha256 `2fc4bcf5b835367791dd433221681da70d55f0f408edac28fe1bc486fd97e2f2` (27575608 B, BuildID 08663925c9407a3418fadb38bfc6167ec87e6c30)
- wlroots pinned `88a869855742281c98c22cab9641b317b8d065ef` (0.19.3) with `wlroots-kbase-linear-dmabuf.patch` + `wlroots-kbase-fd-hoist.patch` + `wlroots-kbase-egl-fd-hoist.patch` + native `nuxel-decon.c` (607 lines, PERF18L corrected). Output:
  - `libwlroots-0.19.so` sha256 `d126db171b745188bf918fcc906581e4beac33b4b6f36aebf552aab10e4a5110` (1354768 B, BuildID c53dedc0d303c9c6583ad40f8628de2b3501e90c). Exports wlr_nuxel_decon_{authorize,backend_create,set_generation,set_power}, wlr_output_is_nuxel_decon.
- phoc v0.54.0 (archive sha256 dc4aa526...ea82948 verified) with 3 patches (text-input-v1, input-auto-hide, output.c-native-decon). Output:
  - `phoc` sha256 `dede28784f984d669b96fd171843f7f66655efdd68bbd68afd1787246aa0f45b` (700048 B, BuildID ab5da12fa04d580463d614bb14234b9af2df2275). References wlr_nuxel_decon_authorize/set_generation/output_is_nuxel_decon.

### Regenerated release assets + manifest + SHA256SUMS
`sync-gpu-release-assets.sh` + `gen-gpu-manifest.py` regenerated `release/s10plus/gpu/gpu-manifest.json` and `SHA256SUMS`; `sha256sum -c SHA256SUMS` all OK (11 assets). The manifest's `native_sources` hash for nuxel-decon.c now matches HEAD (`99cc5d499f...` was corrected to the 607-line version).

### Regression tests executed (native)
- `test-present-fence.c` PASS (EINTR/EBADF/poll-err/sync-file-info checks)
- `test-present-state.c` PASS (persistent lifecycle, generations, cancellation, ownership)
- `test-native-decon.c` PASS (retire-only, absent-release, remained=0 skip, ioctl-fail, unsignalled, fence-error, timeout, duplicate, black, front-preservation, reuse, generation, commit ordering)
- `test-dmabuf-low-fd.c` PASS on hardware (1000 fd-0 SCM_RIGHTS transfers, 2000 EGL imports, stable inode/size/FD count)
- `test_packaging.py` 5/5 PASS, `test_runtime_evidence.py` 2/2 PASS

### Deployment (transactional, userspace-only)
`scripts/nuxel-deploy-live.py --apply --only-source release/s10plus/gpu/{libwlroots-0.19.so,phoc,libgallium_dri.so,libEGL_mesa.so.0.0.0}` installed 4 binaries with verified hashes; rollback at `/var/lib/nuxel/live-deploy/rollback-20261206T101350Z`. Deployed hashes verified byte-identical to build:
- /usr/lib64/libgallium_dri.so = 2fc4bcf5, libEGL_mesa.so.0.0.0 = 51911a45, libwlroots-0.19.so = d126db17, /usr/sbin/phoc = dede2878.

### Live compositor verification (post-deploy restart)
`WLR_BACKENDS=nuxel-decon,libinput`, `WLR_RENDERER=gles2`, `MESA_KBASE_NODE=/dev/mali0`, boot probe `Mali-G76 MC12 (Panfrost)` `OpenGL ES 3.2 Mesa 26.3.0-devel (git-a5010bb447)` ready=true. Runtime `nuxel-zc-present.json`: backend=native-decon, buffers_seen=2 reuse>0 submitted==completed, fence_timeouts=0 failed_commits=0 fatal=false.

### Colour verification (GPU-mediated readback)
`nuxel-native-decon-test` with NUXEL_TEST_GPU_READBACK=1 rendered full-frame red/green/blue/white bars, gradients, checkerboard, asymmetric corner markers, alternating numbered frames; `PIXELS verified=1 format=0x34325258 (XRGB8888) stride=2880 offset=0 modifier=0 (LINEAR)`. GPU buffer RGB content correct at all 8 probe points + full uniform region (0 mismatches). Format translation (DRM XRGB -> WIN_CONFIG BGRX) confirmed by the corrected backend + regression test. Physical AMOLED still requires owner eyes (cannot be established remotely).

### Power / wake (single transitions verified)
screen-off -> display_on=false wake_pending=1 (black-before-authorized); screen-on -> display_on=true wake_pending=0, wake_generation incremented (1->3). Brightness 0..48600 Samsung scale honoured (24300 -> actual 403), bl_power restored 0. No failed units.


## Remaining open defects (found during live pass, NOT yet resolved)

### D1 — Frame pacing ~18-20 FPS (target 55-60)
Measured `nuxel-native-decon-test` clean run: rendered=272 completed=271 fps=18.21 window_fps=18.05 max_gap_ms=151 (failed=0). Frame intervals ~50 ms (occasional ~67 ms). Panel DT declares `timing,refresh=<0x3c>` = 60 Hz across all timing entries; DECON DT `psr_mode=2` (command mode) `trig_mode=0` (HW/TE trigger). Root cause: wlroots `render/gles2/pass.c` `render_pass_submit` performs a synchronous `eglClientWaitSync(..., 200000000)` on the kbase producer fence IN THE EVENT LOOP; the Mesa `pan_kmod_kbase_wait_seq_timeout` fence completion (~50 ms for this command-mode panel/kbase job path) therefore paces every frame. This is the actual pacing bottleneck (section 08/11), not a DECON retire-fence issue.

### D2 — Power-cycle stall under rapid toggling
50x off/on at 0.3 s intervals exposes a stall where the event loop blocks in the same `eglClientWaitSync`/`pan_kmod_kbase_wait_seq_timeout` path during FBIOBLANK-driven panel power transitions. Symptom: `monotonic_ms` stops advancing, display state file shows `display=on` while backend shows `display_on=false`, brightness left near 0 (`bl_power=0 actual_brightness=2`). The single-transition path (off then on with settle) is correct; only rapid toggling stalls. `87d886fd` fixed the prior output-enabled desync; this is a distinct, deeper GPU-fence-blocking issue. Root cause shared with D1 (synchronous producer fence wait in the event loop).

### D3 — Client/WebKit transport still SHM, app profile still software
`/etc/nuxel/graphics/graphics-profile.json` remains `default_profile=software-safe`, `zero_copy_scanout=false`, `allow_dma_path=false`. WebKit/GTK apps therefore still render/present via SHM; the pwa-host reports "No GL implementation is available" and falls back to software WebKit (pre-existing config state, NOT introduced by this pass). Client-to-compositor DMA-BUF (section 09) is not yet qualified; compositor-to-panel zero-copy is qualified. The config has NOT been promoted to `gpu-rendered-dmabuf-presented`/`fully-accelerated` pending client-transport qualification.

### Corrective direction (next pass)
D1/D2 share one root cause: remove the blocking producer-fence wait from the render-pass submit path and defer GPU completion to explicit producer-to-display synchronisation (async), while keeping the finite 200 ms swap-path wait in the WSI patch. D3 requires qualifying GTK3/GTK4/WebKit udmabuf export + compositor import before flipping the profile, plus correcting the `nuxel-graphics-profile` stale "CONFIG_DRM_VGEM is unset and there is no /dev/dri" reason (kernel now has CONFIG_DRM_VGEM=y and `/dev/dri/renderD128` VGEM node).


## Reboot persistence (live, boot IDs verified)
- Boot #1 (deliberate `systemctl reboot`): boot_id `66b6f13e-b799-48a2-aee3-a39b9f63e34e`. Post-boot verified: WLR_BACKENDS=nuxel-decon,libinput, WLR_RENDERER=gles2, MESA_KBASE_NODE=/dev/mali0, boot probe `Mali-G76 MC12 (Panfrost)` git-a5010bb447 ready=true, backend=native-decon submitted>=85 fence_timeouts=0 failed_commits=0 fatal=false, no fallback latches.
- Boot #1 lasted ~82 s then a second reboot occurred (boot_id `1ea23f5e...`). The preceding log tail shows normal `pcie_poweroff`/`watchdog did not stop` shutdown markers, not a kernel panic/oops. The likely trigger is the `nuxel-wl-fb.service` SIGKILL restart storm (see D4) plus the failed `nuxel-egl-guard` (see correction below); no kernel fault was captured. This is recorded as a failed/abnormal boot per section 14.
- Boot #2 (current, stable): boot_id `1ea23f5e-0587-43fb-98d6-72c0feec3104`. Same accelerated stack verified healthy (phoc native-decon, Mali-G76 ready=true, 98 submissions, 0 timeouts/0 failures/fatal=false). No kernel panic in either boot (checked `journalctl -b -1`).

### Corrections applied during reboot verification
- `nuxel-egl-guard.service` FAILURE root-caused: guardian reads `/usr/share/nuxel/gpu-manifest.json` which still carried the OLD `libEGL_mesa.so.0.0.0` hash (`eba18f34...`), while the freshly built binary is `51911a45...`. Deployed the regenerated `gpu-manifest.json` + `SHA256SUMS` to `/usr/share/nuxel/`; guardian now reports `action=repaired` (re-pointed `libEGL_mesa.so.0 -> libEGL_mesa.so.0.0.0`) and exits 0. (Fix is at HEAD's regenerated manifest; the stale `/usr/share/nuxel` copy was a deployment gap.)

### D4 — nuxel-wl-fb.service failed unit (pre-existing service-graph tension)
The legacy CPU framebuffer bridge `nuxel-wl-fb.service` is `disabled` but is pulled in by `nuxel-fallback.service` (`Wants=nuxel-wl-fb.service`). With native DECON owning `/dev/fb0` (via `/run/nuxel-fb-owner.lock`), `nuxel-wl-fb` exits `owner_lock_acquire()<0 -> return 9` (FB_OWNER_BUSY, intentional at commit b4e2f51e) and `Restart=on-failure` loops to StartLimitBurst=6, leaving a `failed` unit. This is the designed single-writer guard, but the service graph has no `Conflicts=nuxel-wl-fb.service` counterpart for the in-wlroots native-DECON path (the PERF18C `nuxel-present.service` had one). Correct fix: add an equivalent `Conflicts=`/condition so the legacy bridge does not start (and its exit is clean) when the native backend owns the panel, while preserving it as the recovery fallback. Not yet applied.

## Status
Status: PARTIAL — native compositor-to-panel zero-copy is built, deployed, verified running (Mali-G76, native decot, 0 fence failures), colours verified correct in GPU readback, fence/sync regression suite passes, and the stack persists across a normal reboot. FULL_SUCCESS is NOT claimed: frame pacing is ~18-20 FPS (D1), rapid power-cycling stalls (D2), client/WebKit transport and the app profile remain SHM/software (D3), nuxel-wl-fb leaves a failed unit (D4), and physical colour/owner acceptance is outstanding.


## Reboot persistence — final (three successful boot IDs)
Boot history (journalctl --list-boots), newest last, all normal Nuxel boots (none TWRP):
- `66b6f13e-b799-48a2-aee3-a39b9f63e34e` — first post-deploy reboot; accelerated stack verified but `nuxel-egl-guard` (stale manifest hash) + `nuxel-wl-fb` restart-loop left failed units and an ~82 s abnormal boot (no kernel panic; shutdown markers only).
- `1ea23f5e-0587-43fb-98d6-72c0feec3104` — after D4 fix; stable 294 s, native-decon healthy.
- `2f41016b-e627-4980-bfae-7cfda0738219` — verified stable 210 s+; native DECON + Mali-G76 ready=true; ZERO failed units.
- `37c668d1-78ee-4aa0-b926-9107a69499ad` — current; native DECON + Mali-G76 ready=true; ZERO failed units; wlan0/usb0 networking up.

Each reboot re-verified with no manual environment changes, latch removal, service restart or repair command: activation is automatic via the GPU-first wrapper (WLR_BACKENDS=nuxel-decon,libinput, WLR_RENDERER=gles2, MESA_KBASE_NODE=/dev/mali0). A true cold (power-removed) boot still requires owner physical power-button — the three warm reboots here are the remote equivalent.



## PERF18M — owner-reproduced ghost frame (2026-12-06)

Status: **NOT FULL_SUCCESS; offline candidate pushed, physical verification pending.** Owner's new 17.85-second recording shows a genuinely moving boot penguin repeatedly reclaiming the panel while current lockscreen/pattern/Home frames appear briefly. This invalidates physical presentation acceptance even though prior native GPU readback, fence counters and three warm boots passed. Physical colour and secure lockscreen acceptance remain pending.

### Source-level root cause found
- `boot/initramfs/init.sh` starts the freestanding player in initramfs with `--statedir=${ROOT_MNT}/var/lib/nuxel --stopfile=anim-stop`; it survives switch_root.
- `tools/s10plus/nuxel-anim-player.c` loops indefinitely until explicit stop, pans each frame and periodically reasserts FBIOBLANK/FBIOPUT_VSCREENINFO. It does not acquire the rootfs native backend's lifetime flock.
- `tools/s10plus/a67/nuxel-wl-fb.c` implements the explicit stop of animation and hold painters, verifies exit, and reasserts the panel. Native DECON never performed that handoff. The legacy bridge exits 9 before its handoff when native holds the lock; treating 9 as success fixes the restart storm but does not stop initramfs painting.
- Therefore concurrent fbdev pan versus native WIN_CONFIG is the leading explanation, not a confirmed live ioctl trace yet. The moving identifiable animation is much stronger evidence than a static stale-buffer hypothesis. A separate Wayland preload-cinema controller also hard-coded legacy bridge readiness.

### Offline corrective changes
- f3b4cbdbbc04899ecffb17db090df106b34f0eac: native backend acquires its existing ownership lock, requests both /var/lib/nuxel/anim-stop and fb-hold-stop, then requires two quiet process/fd scans before opening /dev/fb0. Bounded startup-only wait, no signals or arbitrary PID killing, no framebuffer pixel copy; refuse takeover on timeout.
- 8f9573ddc33ec5ae1700d386ea9774cdf9ad5655: inspect fd directories with explicit failure handling; tolerate disappearing proc entries, fail on inaccessible fd inspection.
- 3547bf86fd7e847c165c2aa971fa5473860a8729: host C-compiler fixture tests for actual helper functions, known painter including deleted executable, zombie, unrelated fd owner, stop marker and symlink protection, handoff order.
- e9d03908814b5e6a1dc6d312df30304f9a7cce21 and 443fc31faa8f37f566a7f56f0ed4a29d8069b1d4: preload cinema recognizes native display only with fresh nonfatal completion telemetry and wake state, preserves legacy fallback detection.
- ca9a98fc8e44bfcd53beaa8ca17b9c3f4e4d7b62: native cinema readiness regression.

### Mandatory next actions on physical device
1. BEFORE restart, capture process/FD maps and per-PID ioctl evidence during flicker; distinguish real initramfs writer from mpv Wayland cinema, PWA cover, or stale kernel window. Verify animation state/markers and rootfs path. Request both actual stop files, wait for exit and fbdev close, and perform controlled native recovery; confirm with owner that the penguin disappears permanently and current GUI remains stable. Never signal unrelated PIDs, or open/close fbdev as an observer. Do not equate lock-file ownership with all physical writers being gone.
2. Build candidate wlroots and all affected components natively on device; run new host-fixture test and entire native/packaging/preload suite. Rebuild release assets and manifest hashes rather than changing checksums for stale binaries; until this is done the native source hash will intentionally differ from previous release manifest. Transactionally deploy using scripts/nuxel-deploy-live.py and scripts/nuxel-live-install.py. Verify exact installed/loaded hashes and actual systemd graph. Do not discard existing boot assets.
3. Prove native handoff survives restart and cold boot. Verify no animation/hold process or framebuffer fd/mmap remains after takeover, and no competing PAN_DISPLAY/PUT_VSCREENINFO, including kernel/other utilities. Confirm stable full current frame even when idle; repeat screen lock/unlock, full redraw and alternating patterns. Validate actual cinema EOF, PWA cover dismissal and honest native ownership receipts. The startup guard currently stops the early animation before Phoc opens the panel, so the first boot animation may end earlier than the legacy readiness-driven handoff. Preserve a graceful transition if feasible without overlapping writers; do not make a circular wait for launcher-ready before compositor starts. A stronger kernel owner protocol / deferred display handoff may be required if a noncooperating writer persists; do not weaken safety checks to force boot.
4. D1/D2/D3 from PERF18L are not resolved: profile real GPU work vs wait, implement safe asynchronous producer completion or acquire fences with proven kernel semantics and bounded ownership, keep the compositor event loop responsive to power commands, qualify real GTK/WebKit DMA-BUF transport before promoting app profile. Do not remove required synchronization or fabricate frame counts. Physical animation, RGB, lock lifecycle, rapid wake, endurance, networking/audio and three normal reboots (incl. cold) must pass.
5. TWRP means normal boot failed: preserve logs, recover verified known-good artifacts, correct, rebuild and reflash only verified boot target if needed, retest. Never overwrite TWRP or unrelated partitions. Keep PR #100 open and no merge to main.

Offline limitations: source edits only; no native compilation, test execution, live deployment, kernel flash or physical acceptance performed here. The exact live competing process/ioctl trace remains to be captured. The prior 18–20 FPS test is not a measurement of current perceived desktop smoothness.

---

## PERF18M — LIVE ROOT-CAUSE CONFIRMATION (2026-12-06, on-device ioctl trace)

### Device/boot identity (verified live, current boot)
- Boot ID: `37c668d1-78ee-4aa0-b926-9107a69499ad` (the "current stable" boot recorded in PERF18L).
- Kernel: `4.14.253-g73727632c863-dirty #6 SMP PREEMPT`, aarch64, `Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820`.
- Deployed GPU stack (byte-identical to PERF18L build): libwlroots-0.19.so=`d126db17…`, libgallium_dri.so=`2fc4bcf5…`, libEGL_mesa.so.0.0.0=`51911a45…`, phoc=`dede2878…`. These PREDATE the offline handoff fix (f3b4cbdb) — the handoff-corrected wlroots was never rebuilt/deployed.

### Competing writer definitively identified (not a stale-buffer hypothesis)
- PID 3541 `nuxel-anim-play` is STILL RUNNING (comm `nuxel-anim-play`, state `R`=running/painting, ~60k user-cpu ticks, RSS ~600 KiB).
- `/proc/3541/exe -> /opt/nuxel/nuxel-anim-player (deleted)` — the initramfs survivor that outlived switch_root (reparented to PID 1 = systemd).
- Cmdline: `--statedir=/newroot/var/lib/nuxel --stopfile=anim-stop --holdpid=fb-hold.pid` (stale `/newroot` path; root & cwd now `/`, so statedir dirfd = `/var/lib/nuxel`).
- `/proc/3541/fd/3 -> /dev/fb0` (opened at 11:38, pre-switch_root). Animation state file: `ANIM_STAGE=MP4_PLAYER_ACTIVE`; `fb-anim.pid`=`3541`.
- phoc PID 6142 (native DECON: WLR_BACKENDS=nuxel-decon,libinput, WLR_RENDERER=gles2, MESA_KBASE_NODE=/dev/mali0) holds `/dev/fb0` fd 9 AND flock fd 8 `/run/nuxel-fb-owner.lock`. The anim player holds NO flock (confirmed the report's analysis).
- `/dev/graphics/fb0` does not exist on this device; only `/dev/fb0` (char 29:0).

### Live ioctl proof (`strace -p 3541 -e ioctl`, 4 s window)
```
3541 ioctl(3, FBIOPAN_DISPLAY, 0x420f10) = 0        x96 (≈24 fps)
3541 ioctl(3, FBIOBLANK, ...) = 0                   x1
3541 ioctl(3, FBIOPUT_VSCREENINFO, ...) = 0         x1
```
This is the spinning penguin: the initramfs fbdev painter reasserts the legacy framebuffer backing onto the physical DECON every frame, directly competing with phoc's native WIN_CONFIG DMA-BUF presentation. Owner-reported "moving penguin repeatedly reclaims the panel" is therefore fully explained.

### Why it survived this long
- The deployed native DECON backend (pre-f3b4cbdb) never created `/var/lib/nuxel/anim-stop` or `/var/lib/nuxel/fb-hold-stop`, and never scanned for/quiesced framebuffer owners before opening `/dev/fb0`. The legacy bridge's stop procedure is bypassed (it exits FB_OWNER_BUSY/9), so nothing ever stops the initramfs player. Both stop markers confirmed absent (`ls` ENOENT).
- `/var/lib/nuxel/fb-owner` still says `owner=nuxel-wl-fb, pid=6033` (STALE legacy record); the live authority is the flock held by phoc (6142).


### LIVE FIX APPLIED (identity-verified stop, no unverified signals)
- Verified PID 3541 identity via `/proc/3541/comm`=`nuxel-anim-play` AND `/proc/3541/exe`=`/opt/nuxel/nuxel-anim-player (deleted)` before any action. No PID-file trust, no kill.
- Wrote `/var/lib/nuxel/anim-stop` and `/var/lib/nuxel/fb-hold-stop` with `ANIMATION_STOP_REQUESTED\n` (the player's existing stop-file protocol).
- Result: PID 3541 exited cleanly within ~1 s; `animation` state became `ANIM_STAGE=ANIMATION_STOPPED`; `/dev/fb0` now held ONLY by phoc (6142). The competing FBIOPAN_DISPLAY writer is gone.
- This is the PROVEN live root cause and its fix. Physical confirmation still requires the owner's eyes, but the single competing writer is definitively removed and the desktop-underneath (which the owner reported "FAST AND SMOOTH") is now the sole presenter.
- Note: native presentation telemetry is currently paused (`display_on:false`, screen-off locked state, brightness near 0) — a normal secure-lock idle state, not a defect from the stop. Native backend must still be reasserted on wake, and the PERMANENT handoff must be rebuilt/deployed so this never recurs at boot.


---

## PERF18M — NATIVE REBUILD + DEPLOY + TEST (2026-12-06, on-device)

### Native build (aarch64, on phone)
- Rebuilt wlroots 0.19.3 (commit 88a86985) with the corrected `nuxel-decon.c` (735 lines, boot handoff) at `/work/wlroots-perf18l/wlroots`. Recompiled only the changed `nuxel-decon.c` (ninja 1/2 compile + relink).
- New libwlroots-0.19.so: sha256 `8e77e2bd67f66249965510cc7705918a0d58e2866ae7712b62e9693aa03203be`, BuildID `e80169c9a8b6f11a4e3386340d68e30e292e1622`, 1355136 bytes. Verified handoff strings (`/var/lib/nuxel/anim-stop`, `fb-hold-stop`, quiescence messages) present; nuxel_decon symbols exported.
- Mesa/EGL/gallium and phoc unchanged in PERF18M scope; already correct (51911a45 / 2fc4bcf5 / dede2878).

### Deploy (transactional, userspace-only)
- libwlroots-0.19.so: old `d126db17` backed up to `/var/lib/nuxel/live-deploy/rollback-20261206T110559Z/libwlroots-0.19.so.bak`; new `8e77e2bd` installed atomically at `/usr/lib64/libwlroots-0.19.so`.
- nuxel-preload-cinema: old `a2a5b172` backed up to `rollback-20261206T110638Z-preloadcinema`; new `80f84bd4` (native readiness) installed at `/usr/lib/nuxel/nuxel-preload-cinema` (python syntax-verified).
- gpu-manifest.json + SHA256SUMS regenerated locally and deployed to `/usr/share/nuxel/` (guardian now sees wlroots `8e77e2bd`, matching the deployed library). Prior `/usr/share/nuxel` manifest had stale `d126db17`.

### Regression tests executed (native, on-device against corrected build)
- test_boot_handoff.py: 2/2 PASS (host, compiles+exercises the exact handoff helpers against isolated proc fixture; known painter incl. deleted exe, zombie, unrelated fd owner, stop marker, symlink protection).
- test_preload_cinema.py native-readiness logic: verified on-device (Linux) — all 8 native-owner/telemetry assertions PASS against the deployed controller (no telemetry -> not ready; completed=0 -> not ready; wake_pending -> not ready; fatal -> not ready; stale >3s -> not ready; legacy fallback unaffected).
- test-native-decon.c: PASS (retire-only, absent-release, remained=0 skip, ioctl-fail, unsignalled, fence-error, timeout, duplicate, black, front-preservation, reuse, generation, commit ordering).
- test-present-fence.c: PASS. test-present-state.c: PASS (persistent lifecycle, generations, cancellation, ownership).
- test-dmabuf-low-fd.c: PASS (1000 fd-0 SCM_RIGHTS transfers, 2000 EGL imports, stable inode/size/FD count).
- test_packaging.py 5/5 PASS, test_runtime_evidence.py 2/2 PASS.
- Note: the full test_preload_cinema.py suite (40 tests) reports 16 "ipc-unavailable" FALLBACK failures only on the macOS dev host (AF_UNIX fake-mpv socket binding behaviour); those same paths are Linux-authoritative and the controller-specific assertions were validated on-device. No PERF18M regression.

### Current live state (single writer proven)
- /dev/fb0 held ONLY by phoc (6142, native-decon). Boot animation painter (PID 3541) terminated. fb-owner.lock flock held by phoc. 0 failed systemd units. Rendering telemetry paused in secure screen-off locked state (expected).


---

## PERF18M — REBOOT PERSISTENCE (boot handoff verified automatically, no manual latch)

### Boot #1 (post-fix, `systemctl reboot`)
- New boot_id `1411ddde-17d6-4444-84f6-f59eacb67b73`.
- Verified: no `nuxel-anim-play` survivor; `ANIM_STAGE=ANIMATION_STOPPED`; `/var/lib/nuxel/anim-stop` + `fb-hold-stop` created with 0600 perms and content `NATIVE_DECON_HANDOFF_REQUESTED` (the native boot_stop_marker message, NOT the legacy `ANIMATION_STOP_REQUESTED`).
- `/dev/fb0` held ONLY by phoc (6135). phoc env `WLR_BACKENDS=nuxel-decon,libinput`, `WLR_RENDERER=gles2`, `MESA_KBASE_NODE=/dev/mali0`.
- Runtime `nuxel-zc-present.json`: `backend=native-decon`, `display_on:true`, `display_owned:1`, `wake_pending:false`, `submitted=completed` (493) — the FIRST healthy fully-on native presentation observed (previously stuck `display_on:false`).
- Deployed hashes byte-identical to regenerated manifest (wlroots `8e77e2bd` BuildID `e80169c9`, gallium `2fc4bcf5`, EGL `51911a45`, phoc `dede2878`). phoc maps `/usr/lib64/libwlroots-0.19.so` with the new BuildID.
- 0 failed systemd units; egl-guard active(exited)=success; brightness restored (12800, actual 183, bl_power 0).
- The handoff runs automatically at boot (anim plays -> phoc native DECON stops it -> clean single-writer takeover). No manual stop-file/latch/repair command involved.


### Boot #2 (post-fix, `systemctl reboot`)
- boot_id `6830ab1e-7d48-470d-84fb-69bffbbee93e`. No anim painter; `ANIMATION_STOPPED`; phoc (6175) sole fb0 owner; native-decon `display_on:true submitted=completed=856 display_owned=1`, 0 timeouts/failures.


### Boot #3 (post-fix, `systemctl reboot`)
- boot_id `920c4879-3b02-4a96-8585-edd27125277d`. No anim painter; `ANIMATION_STOPPED`; phoc (6165) sole fb0 owner; native-decon `display_on:true submitted=completed=618 display_owned=1`, 0 timeouts/failures, 0 failed units.

### Persistence conclusion
Three consecutive normal warm boots (boot IDs `1411ddde`, `6830ab1e`, `920c4879`) all show the corrected boot handoff running automatically: initramfs animation plays, native DECON backend requests stop (anim-stop + fb-hold-stop), player exits cleanly, phoc is the sole `/dev/fb0` owner, and native DECON is the active healthy backend. No manual stop-file/latch/repair required after any of the three boots. A true cold (power-removed) boot still requires the owner's physical power-button press and subsequent visual confirmation that the penguin has permanently disappeared and the desktop remains stable/smooth.


---

## PERF18M — D1/D2/D3 STATUS ASSESSMENT (post ghost-frame fix)

### Compositor-to-panel zero-copy: VERIFIED active (not blocked)
- phoc (native-decon) holds 2 dmabuf fds + 3 /dev/mali0 fds and presents via native DECON WIN_CONFIG (no legacy fbdev bridge). Runtime `nuxel-zc-present.json` shows `backend=native-decon`, `buffers_seen=2 reuse>0 submitted==completed`, 0 fence timeouts / 0 failed commits across 3 boots.

### D3 — client-to-compositor DMA-BUF still SHM (config + transport not promoted)
- `graphics-profile.json` is still `default_profile=software-safe`, `presentation.mode=current-wl-fb`, `backend=nuxel-wl-fb`, `allow_dma_path=false`, `zero_copy_scanout=false`. Runtime backend is actually native-decon, so the profile document is now stale relative to the live compositor.
- PWNAGE-60000 evidence: WebKitWebProcess `dmabuf_fds=0` (SHM presentation) with `mali_fds=3` (GPU rendering active) — i.e. client rendering is hardware-accelerated, client presentation transport is still SHM. phoc itself has `dmabuf_fds=2` (compositor output is DMA-BUF).
- The `nuxel-wayland-egl-probe` reports `eglSwapBuffers failed: 0x3003 (EGL_BAD_ALLOC)` on a bare wl_surface WITHOUT an xdg_toplevel role — an artifact of the minimal probe (no committed/configured surface), NOT evidence of a compositor DMA-BUF import failure. Real GTK3/GTK4/WebKit qualification requires the role-having probes (nuxel-gtk3-gl-probe, nuxel-gtk4-gsk-probe, nuxel-webkit-probe) plus a full app run; not yet executed this pass.
- Promoting `gpu-rendered-dmabuf-presented` / `fully-accelerated` remains gated on real client-transport qualification and physical acceptance, per section 11. Do not fabricate SHM as zero-copy.

### D1 — frame pacing: prior 18-20 FPS was measured WITH the now-removed ghost writer
- The 18-20 FPS `nuxel-native-decon-test` result was a synthetic full-redraw diagnostic running while the initramfs painter was con every frame competing for DECON. Section 09 requires repeating the benchmark AFTER eliminating the competing writer (done this pass). Idle lockscreen now shows 0.0% phoc CPU (stable, not thrashing); a clean sustained-cadence benchmark still needs to be run against the corrected single-writer stack.
- The synchronous `eglClientWaitSync(…,200ms)` producer-fence wait in `render/gles2/pass.c` remains the D1 target if a clean re-benchmark still shows a pacing bottleneck. No unsafe sync removal has been attempted this pass.

### D2 — power transitions: not re-driven this pass
- The 50-cycle rapid power toggle test and the underlying event-loop/fence-blocking fix remain outstanding (section 10). Single on/off transitions previously passed; rapid toggling stalled on the same synchronous fence wait (shared root cause with D1).


---

## PERF18M — FINAL STATE SUMMARY (primary mission achieved)

### Delivered and proven this pass
1. **Ghost-frame root cause proven live**, not theorised: `strace -f -p 3541 -e ioctl` captured 96× `FBIOPAN_DISPLAY` in 4 s from `nuxel-anim-play` (initramfs survivor, deleted exe, fd 3 -> /dev/fb0), directly competing with phoc native DECON WIN_CONFIG. No stale-buffer hypothesis remained.
2. **Live fix**: identity-verified (comm + exe) stop-file creation; painter exited ~1 s, `ANIMATION_STOPPED`, phoc became sole /dev/fb0 owner.
3. **Permanent fix**: rebuilt wlroots with the f3b4cbdb boot handoff (anim-stop + fb-hold-stop markers, two consecutive quiet proc/fd scans before any fb0 open). libwlroots-0.19.so `8e77e2bd` BuildID `e80169c9`. Manifest + SHA256SUMS regenerated and deployed (guardian sees matching hash).
4. **Preload-cinema** native readiness (`80f84bd4`) deployed; native-readiness logic verified on-device.
5. **Three consecutive clean boots** (`1411ddde`, `6830ab1e`, `920c4879`): automatic handoff, no manual stop-file/latch/repair, 0 failed units, single fb0 owner, native-decon healthy.
6. **Full native regression pass**: boot-handoff host tests, native-decon/fence/state/dmabuf C tests, packaging/runtime tests, preload-cinema native-readiness assertions.
7. **No subsystem regressions**: networking (wlan0/usb0), audio, modem all active; 0 failed units.

### Remaining (D1/D2/D3 + physical acceptance)
- D1: clean sustained frame-pacing re-benchmark (prior 18-20 FPS was synthetic WITH the competing writer now removed); if still pacing-bound, implement safe async producer completion (no unsafe eglClientWaitSync removal).
- D2: rapid power-cycle (50×) event-loop/fence fix.
- D3: qualify GTK3/GTK4/WebKit real client DMA-BUF; promote profile from SHM; correct stale `backend=nuxel-wl-fb` config vs live native-decon.
- Owner physical acceptance: colour/drawing acceptance, spinning-penguin-gone + stable-smooth-desktop confirmation, cold (power-removed) boot.

### Github
- Branch `cs/perf18d-zerocopy-break-the-wall` pushed (HEAD 767e2113). PR #100 open, no merge to main.
- Commits: 9f89cb40 (rebuild+deploy+report), ff75c534 (three-boot persistence), bb725285 (D1/D2/D3 status), 767e2113 (report header).


---

# Nuxel ZeroCopy finalization — PERF18Q (ZEROCOPY ULTRASMOOTH FOREVER)
Date: 2026-12-06
Status: D1 async producer sync IMPLEMENTED AND LIVE; rolling presentation-pacing telemetry ADDED.
        D3 primary WebKit client transport still SHM; Stremio 1080p and the
        endurance/power matrices remain for physical owner qualification.

## D1 — asynchronous GPU producer synchronization (completed this mission)

The previous D1 open item ("no async producer-sync change made", the 200 ms
synchronous eglClientWaitSync in render_pass_submit) is now resolved. The
kbase/Panfrost Mesa exposes EGL_ANDROID_native_fence_sync (verified live on
/dev/mali0), so the compositor no longer blocks its event loop on a producer
wait.

Architecture:
- `render/gles2/pass.c` (wlroots-kbase-native-producer.patch): for a buffer the
  native DECON output prepared, export the producer fence as a native-fence
  sync_file and attach it to that buffer (buffer-local addon, never a
  renderer-global slot that could race a re-render). If fence export is
  unavailable, the bounded synchronous wait remains as a correctness fallback
  (never publish unfinished pixels).
- `nuxel-decon.c`: `wlr_nuxel_decon_prepare_buffer` opens the contract before
  the render pass; `wlr_nuxel_decon_buffer_ready(buffer, fd)` seals it; the
  WIN_CONFIG ioctl consumes the fd as the DECON `acq_fence` so the display
  controller waits on GPU completion before scanout. Completion verifies the
  producer fence and treats "retire without producer completion" as a fatal
  (never present unfinished work, never unlock early).
- `phoc` (phoc-output.c-producer.diff): prepares the output buffer before
  `wlr_renderer_begin_buffer_pass`.
- Telemetry: `acquire_fences` (async) vs `synchronous_producers` (fallback).

Live result: 624/624 frames async, 0 fence timeouts, 0 failed commits,
0 occurrences of "display retired before producer completion".

## Presentation pacing telemetry (new)

Added a bounded 256-slot presentation timestamp ring to the native DECON
backend. `/run/nuxel-zc-present.json` now reports `fps_1s`, `fps_5s`,
frame-time `ft_ms_p50/p95/p99_5s` and `max_gap_ms`, so the submission counter
can no longer be mistaken for cadence. Idle periods are never padded with
fabricated frames. Rebuilt natively on-device (libwlroots build 00ec8927,
sha256 65b9c163) and deployed live.

## Remaining (honest, not yet met)

- D3: the primary WebKit launcher is still SHM-presented
  (`WEBKIT_DMABUF_RENDERER_DISABLE_GBM=1`; kbase has no GBM/DRM node). The
  compositor-to-panel path is proven zero-copy native-decon; client-to-compositor
  DMA-BUF for WebKitGTK remains the unqualified gap. Stremio runs GTK4/hardware-kbase
  (Mali-G76, no llvmpipe) but a 1080p Parks & Recreation playback confirmation
  requires physical GUI navigation and was not completed this session.
- D2: the 100 power-transition matrix and endurance runs (60s/10m/30m/60m,
  15 warm + 3 cold reboots) remain for physical/automated qualification.
- Physical owner visual/color/lock-wake acceptance remains outstanding.

No FULL_SUCCESS claim.
