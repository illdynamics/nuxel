# PERF18D — Working State Capture (continuation point)

## Branch
`cs/perf18d-zerocopy-break-the-wall` (branched from `cs/perf18c-zerocopy-production` @ 3262a32b,
which is 6 commits ahead of origin/main and includes PERF18B + PERF18C work).

## Physical device (live, verified 2026-12-04)
- Kernel: `4.14.253-gf7194c1d15ed-dirty #1 SMP PREEMPT aarch64` (Nov 23 2026 build)
- Hostname (SSH banner): `WIN-CLIENT` — NOTE: banner hostname differs from real hostname; cosmetically odd but SSH works with verified host key.
- RAM: 7597436 kB total (~7.4 GB), ~5.8 GB available. NOT a physical RAM limit.
- Active backend: CPU bridge `nuxel-wl-fb` + `phoc --no-xwayland -C /etc/nuxel/phoc-phone.ini`.
- Boot: system up 39 min at capture, loadavg ~12.6 (needs investigation).

## Versions (verified)
- Phoc 0.54.0, wlroots 0.19.3-1, Mesa 25.3.6-3, WebKitGTK 2.52.5 (webkitgtk6.0) / 2.54.1 (webkit2gtk4.1)
- Fedora 43 aarch64 (fc43)
- DRI: /usr/lib/dri/exynos_dri.so -> ../libgallium_dri.so (panfrost masquerading as "exynos" for kbase)

## Kernel config (LIVE, /proc/config.gz — CORRECTION of PERF18C claim)
PERF18C claimed "CONFIG_DRM is not set". This is WRONG. The live kernel HAS:
- CONFIG_DRM=y, CONFIG_DRM_KMS_HELPER=y, CONFIG_DRM_FBDEV_EMULATION=y
- CONFIG_DRM_EXYNOS is NOT set (correct — avoids stealing the panel)
- CONFIG_DRM_VGEM is NOT set  <-- this is the gap: no /dev/dri render node
- CONFIG_UDMABUF=y, CONFIG_SYNC_FILE=y
- CONFIG_ION=y + SYSTEM/CARVEOUT/CMA/HPA/RBIN heaps
- CONFIG_CMA_SIZE_MBYTES=64 (only 64 MB CMA)
- CONFIG_MALI_BIFROST_R26P0=y, CONFIG_MALI_MIDGARD=y, CONFIG_MALI_PLATFORM_THIRDPARTY=y (name "exynos")
- CONFIG_MALI_2MB_ALLOC is NOT set
- CONFIG_MALI_DEBUG_SYS=y

So: DRM CORE present, but NO DRM DRIVER registered -> no /dev/dri, no render node.

## Device nodes (live)
/dev/fb0, /dev/fb1, /dev/ion, /dev/ionfd2phys, /dev/mali0, /dev/udmabuf. NO /dev/dri.

## GPU memory (live, /sys/kernel/debug/mali/gpu_memory, at capture)
mali0 total 35570 units (units TBD, looks like KiB):
  kctx WebKitWebProcess  32387  (tgid 53842)
  kctx nuxel-pwa-host      293  (tgid 52917)
  kctx phoc               2890  (tgid 52903)

kbase mem pool (debugfs /sys/kernel/debug/mali/mem/<tgid>_<n>):
  mem_pool_max_size = 16384 x16 (per-context/growth, 16 entries; 16384 pages = 64 MB)
  mem_pool_size phoc = 2272, WebKit = 11163 (pages)
  lp_mem_pool_max_size = 32 x16

## Root-cause hypotheses (to be instrumented)
1. kbase per-context memory pool (64 MB) exhaustion: WebKit + phoc + imported LINEAR udmabuf
   DMA-BUFs exceed the pool, so the 2nd eglCreateImageKHR (DMA-BUF import into panfrost)
   fails with EGL_BAD_ALLOC.
2. LINEAR (shmem/tmpfs non-contiguous) udmabuf import requires SYSMMU/IOMMU mappings that
   kbase's bounded import cache cannot service repeatedly (import-cache churn).
3. wlroots linux_dmabuf only advertises LINEAR (no modifiers); imported LINEAR buffers
   can't be used as render targets repeatedly.

## graphics-profile.json (live) key facts
- default_profile = "gpu-rendered-shm-presented" (WebKit GPU-renders into SHM, no DMA-BUF)
- "gpu-rendered-dmabuf-presented" unavailable: "WebKit 2.54.1 requires drmMainDevice() for
  RendererBufferTransportMode::Hardware; CONFIG_DRM_VGEM is unset and /dev/dri is absent.
  Phoc can import LINEAR DMA-BUF; WebKit cannot allocate/export one."
- presentation.target_fps = 20, allow_dma_path = false (CPU bridge default)

## The two blockers (both in scope now)
A. Phoc/wlroots panfrost import of LINEAR udmabuf fails on 2nd import (EGL_BAD_ALLOC) — kills phoc.
B. WebKit needs a DRM device (drmMainDevice()) for hardware DMA-BUF transport.
   -> enabling CONFIG_DRM_VGEM (dummy render node) gives /dev/dri/renderD128, satisfying the
      wlroots/WebKit drmMainDevice() probe WITHOUT a real GPU DRM driver.
   -> BUT mission notes VGEM is not a render driver; it only satisfies the render-node probe.

## Next actions
1. Reproduce EGL_BAD_ALLOC in a controlled way (fresh-boot, before WebKit starts, minimal clients).
2. Instrument exact Mesa/panfrost/kbase call path returning EGL_BAD_ALLOC.
3. Determine whether kbase mem pool (64MB) / 2MB-alloc / CMA / SYSMMU import is the origin.
4. Implement fix (kernel allocator flag / kbase pool / VGEM render node / wlroots allocator).

## CRITICAL FINDING (2026-12-04 ~20:26 CET) — zero-copy presenter causes REBOOT, not just EGL_BAD_ALLOC

A controlled reproduction was attempted: stop CPU bridge (`nuxel-wl-fb.service`),
run `nuxel-zc-present-prod2` (PERF18C bounded-pool presenter) under `timeout 45`
with dmesg/kbase sampling. Result: the device REBOOTED (uptime went 39min -> 0min).
SSH dropped mid-test, then the device came back ~1min later on a fresh boot,
then rebooted again ~2 more times before stabilizing on CPU bridge.

Evidence collected:
- `/proc/last_kmsg` (prev boot) ends with `systemd-shutdown[1]: Rebooting.` +
  `debug-snapshot: normal reboot starting` — a CLEAN systemd reboot, NOT a hard
  kernel panic. This suggests the presenter's failure triggered a service-level
  reboot (systemd watchdog/restart storm) rather than an immediate kernel oops.
- `/sys/fs/pstore/dmesg-ramoops-0` (from an EARLIER 19:27 test) shows
  "Panic#2 Part1" + `sec_debug: sec_debug_panic_handler` with process
  `nuxel-zc-presen : 6452`, `s3c2410-wdt Watchdog cluster 0 keepalive!`,
  `irq-169/171 18500000.mali` (Mali IRQs), heavy iowait. THIS earlier run DID
  hit a watchdog-panic (softdog.soft_panic=1 + oops=panic).
- Kernel cmdline: `softdog.soft_panic=1`, `oops=panic`, `sec_watchdog.sec_pet=5`,
  `reset_reason=7`. Any kernel oops/SYSMMU fault becomes a PANIC, and the
  software watchdog panics on long stalls.

CORRECTION of my earlier SysMMU interpretation: the "SysMMU alloc num ~1047/1126"
lines are from `dhd_rpm_state_thread` = the Broadcom WiFi PCIe IOMMU (drivers/
net/wireless/broadcom/.../dhd_linux.c), NOT the Mali GPU SYSMMU. Not the limiter.

## Revised root-cause hypothesis chain (evidence-backed)
1. The DECON `S3CFB_WIN_CONFIG` DMA-BUF import path (present_to_decon) is NOT
   the immediate crash; rather the sustained zero-copy capture loop (screencopy
   linux_dmabuf + DECON present) eventually stalls the GPU display pipe long
   enough to trip the software watchdog (softdog.soft_panic=1) OR causes a
   SYSMMU fault that `oops=panic` turns into a reboot.
2. The `EGL_BAD_ALLOC` (PERF18C) is a SEPARATE, earlier, more-graceful failure
   mode in the compositor's panfrost renderer importing LINEAR udmabuf; my
   minimal EGL import stress probe (same/fresh/cycle, 40-50 iters) did NOT
   reproduce it — imports + glEGLImageTargetTexture2DOES all succeed with flat
   GPU memory. So the EGL_BAD_ALLOC needs the compositor's exact import flags/
   stride/modifier + memory-pressure context to reproduce.
3. WebKit GPU memory GROWS UNBOUNDEDLY even in CPU-bridge state: observed
   WebKit kctx pages 32387 -> 46049 (+13.6k pages / ~53MB) over ~20 min idle.
   This is a real WebKit GPU-memory retention/leak (Stage 03 target).

## Device state after reproduction
- Recovered to known-good CPU bridge (phoc + nuxel-wl-fb), 0 failed units.
- New boot IDs each reboot; last stable boot 20:30, settled by 20:32.
- The zero-copy presenter must NOT be run against the production session until
  the watchdog/SYSMMU-fault root cause is understood and fixed (kernel or
  driver change, now in scope).

## Next actions (revised priority)
1. Capture the EXACT panic/oops from a FRESH controlled run using pstore
   (dmesg-ramoops-0) immediately AFTER the reboot, mapping reset_reason/panic.
2. Determine whether the reboot is a SYSMMU fault (oops=panic) or softdog timeout.
3. Instrument kbase + DECON present path to find the stall/fault.
4. Fix WebKit GPU-memory growth (bounded cache/retention) — independent win.
