# ROOT-CAUSE-EGL-BAD-ALLOC.md — PERF18D

Status: INVESTIGATED (Stage 01). The single previous claim "GPU has only ~42MB"
is REFUTED. The real failure is multi-layered and is documented below with the
live evidence that supports each layer.

## 1. The previous "~42 MB GPU limit" claim is FALSE

PERF18C concluded the Mali-G76/kbase could only address ~42 MB. Live evidence
contradicts this:

- Physical RAM: 7597436 kB (~7.4 GB), ~5.8 GB available during capture.
- kbase per-context memory pool soft-cap (`KBASE_MEM_POOL_MAX_SIZE_KCTX` /
  `KBASE_MEM_POOL_MAX_SIZE_KBDEV` in mali_kbase_mem.h) = `SZ_64M >> PAGE_SHIFT`
  = 16384 pages = 64 MB. This is a FREE-PAGE CACHING cap for the kbase memory
  pool, NOT a hard GPU VA/allocation ceiling.
- CmaTotal 163840 kB (160 MB) on the live image; CmaFree 0 kB (CMA fully
  committed by the vendor display/video path), but LINEAR udmabuf import uses
  shmem/tmpfs (system RAM), NOT CMA.
- Live `/sys/kernel/debug/mali/gpu_memory` shows a single WebKit context at
  32387 -> 41655 -> 46049 pages over ~20 min (up to ~180 MB), i.e. kbase and
  the SYSMMU CAN allocate much more than 42 MB. The limit is workload/leak
  driven, not a 42 MB hardware wall.

## 2. What eglCreateImageKHR actually fails on (instrumented)

A minimal surfaceless EGL probe (nuxel-dmabuf-import-stress.c /
nuxel-dmabuf-render-stress.c, built and run on the live device with the phoc
EGL env: __EGL_VENDOR_LIBRARY_FILENAMES=/etc/nuxel/egl-kbase.json,
MESA_LOADER_DRIVER_OVERRIDE=panfrost, LIBGL_DRIVERS_PATH=/usr/lib64/dri,
MESA_KBASE_NODE=/dev/mali0):

- EGL 1.5 initializes with EGL_EXT_image_dma_buf_import and
  EGL_EXT_image_dma_buf_import_modifiers.
- 10x re-import of the SAME 720x1520 XRGB8888 LINEAR udmabuf: ok=10 bad=0.
- 50x FRESH imports kept alive: ok=50 bad=0 (GPU mem +149 pages only -> LINEAR
  import is metadata-lazy on this build despite no DMA_BUF_MAP_ON_DEMAND).
- 40x FRESH import + glEGLImageTargetTexture2DOES + glFinish, create/destroy:
  ok=40 bad=0, GPU mem flat ~292 pages.

CONCLUSION: eglCreateImageKHR of a LINEAR udmabuf does NOT deterministically
return EGL_BAD_ALLOC on the 2nd import in isolation. The PERF18C EGL_BAD_ALLOC
requires the compositor's specific import flags/stride/modifier AND the
memory-pressure context (WebKit already holding ~120-180 MB in kbase).

## 3. The kbase import failure surface (source-level)

kbase_mem_import() (drivers/gpu/arm/b_r26p0/mali_kbase_mem_linux.c) collapses
EVERY failure to `return -ENOMEM`, which Mesa maps to EGL_BAD_ALLOC. The
distinct failure points are:

1. kbase_mem_from_umm() == NULL:
   - kbase_alloc_free_region(&kctx->reg_rbtree_same/...custom) == NULL
     (no free GPU VA region; 64-bit tasks force the SAME_VA zone).
   - kbase_alloc_create(...) == NULL/ERR (physical-alloc tracking struct).
   - kbase_update_region_flags() != 0.
   - (only when !CONFIG_MALI_DMA_BUF_MAP_ON_DEMAND, which is the case here)
     kbase_mem_umm_map_attachment() != 0 -> dma_buf_map_attachment() fails or
     the sg/PA walk is invalid, logged as "Failed to map dma-buf on GPU".
2. no_cookie: bitmap_empty(kctx->cookies) (64 cookie/VA slots per context exhausted).
3. no_gpu_va: kbase_gpu_mmap()/kbase_add_va_region() fails (no SYSMMU/IOVA).

The most probable production trigger is (1)+(3): under WebKit's large kbase
footprint the SYSMMU/IOVA or SAME_VA region for a NEW import cannot be acquired,
so the compositor's panfrost renderer fails to wrap the screencopy client's
LINEAR buffer.

## 4. A SEPARATE and more serious failure: systemd reboot + watchdog panic

Controlled reproduction (stop CPU bridge, run nuxel-zc-present-prod2 under
timeout) caused the device to REBOOT (journal -b -1: 'Reached target
reboot.target', systemd-reboot.service finished). An EARLIER pstore capture
(dmesg-ramoops-0, 19:27) shows a genuine WATCHDOG PANIC:

  Panic#2 Part1
  sec_debug: sec_debug_panic_handler  (active proc: nuxel-zc-presen : 6452)
  s3c2410-wdt ... Watchdog cluster 0 keepalive!
  kernel cmdline: oops=panic  softdog.soft_panic=1  sec_watchdog.sec_pet=5

So any SYSMMU/MMU fault (oops=panic) or a >100s CPU/GPU stall (softdog) becomes
a hard reboot. The external screencopy+DECON-per-frame present loop is therefore
not merely "unstable for phoc" — it can take the whole device down.

NOTE (correction of an intermediate hypothesis): the repeated
'SysMMU alloc num ~1047/1126' lines are emitted by dhd_rpm_state_thread =
Broadcom WiFi PCIe IOMMU (drivers/net/wireless/broadcom/.../dhd_linux.c), NOT
the Mali GPU SYSMMU. They do not represent a GPU VA limit.

## 5. WebKit GPU memory retention is real and independent

During CPU-bridge NORMAL operation, the WebKitWebProcess kbase context grows
unboundedly (observed 32387 -> 46049 pages over ~20 min idle). This is a
WebKit/GTK GPU-resource retention issue (Stage 03) that increases the import
failure probability under the compositor and must be bounded regardless of the
presentation backend.

## 6. Corrected roadmap (from the corrected root cause)

- Not "give the GPU more than 42 MB" — it already has far more.
- Do "give the compositor a proper DRM render node + GPU allocator" so wlroots
  allocates/imports modifier-capable buffers instead of churning LINEAR udmabuf
  through kbase's import path (Stage 05: CONFIG_DRM_VGEM first, or Stage 06
  Panfrost DRM backport).
- Do "bound WebKit GPU memory" (Stage 03).
- Do "replace the per-frame external screencopy with a native DECON output
  backend or a bounded, watchdog-safe present path" (Stage 04 + Stage 08
  synchronization) so no >100s stall can trip softdog.
