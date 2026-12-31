# MISSION 06 — CMA/DMA allocation root cause and permanent resolution

## Status at analysis time
HEAD `b3f5dd0c` (cs/pwn-cam-final), kernel `4.14.253-g73727632c863-dirty #13`,
beyond2lte SM-G975F rev26, Exynos 9820, 8 GiB RAM (MemTotal 7610400 kB).

## Observed symptom (pre-fix)
`cma: cma_alloc: alloc failed, req-size: 1489 pages, ret: -12`
`exynos9820-csis ... dma_alloc_coherent of size 6098944 failed`
`insufficient CMA for 3 buffers: {'total_kb': 163840, 'free_kb': 0, 'cma_reserved_used_pages': 11631, 'cma_reserved_maxchunk_pages': 4704}`
`CmaTotal 163840 kB / CmaFree 0 kB`; `nr_free_cma = 3` pages (from /proc/zoneinfo).

## Definitive root cause (evidence-backed)

### 1. Allocation path
The native driver allocates capture buffers with
`vb2_dma_contig_memops` (`exynos9820-csis.c` `c->queue.mem_ops`), `c->queue.dev =
&pdev->dev` and `dma_set_mask_and_coherent(dev, DMA_BIT_MASK(32))`. The chain is:

`vb2_dma_contig` -> `dma_alloc_coherent(dev)` ->
`__dma_alloc_coherent` (`arch/arm64/mm/dma-mapping.c:94`, since
`coherent_dma_mask <= 32-bit`) -> `dma_alloc_from_contiguous(dev, ...)` ->
`cma_alloc(dev_get_cma_area(dev), ...)`.

`dev_get_cma_area()` (`include/linux/dma-contiguous.h`) returns `dev->cma_area`
when set, else `dma_contiguous_default_area`. The CSIS platform device is
created by the *runtime* device-tree overlay and is never associated with a
reserved-memory region, so `dev->cma_area == NULL` and the allocation falls
back to the **global default CMA** pool.

### 2. The global default CMA is exhausted at boot — not by camera
`CONFIG_CMA_SIZE_MBYTES=64` / `CONFIG_CMA_SIZE_SEL_MBYTES=y`,
`CONFIG_CMA_ALIGNMENT=8`, `CONFIG_CMA_AREAS=7` (`/proc/config.gz`).

Three CMA areas exist (`/sys/kernel/debug/cma/`):
- `cma-reserved`     base_pfn 10452992 count 16384 (64 MiB) used **11631**  -> global default pool; EXHAUSTED
- `cma-crypto_heap`  base_pfn 10469376 count  6144 (24 MiB) used **0**
- `cma-vstream_hea`  base_pfn   944128 count 18432 (72 MiB) used **0**

`/proc/zoneinfo` `nr_free_cma = 3` confirms global CMA is essentially fully
allocated at boot. `maxchunk=4704 pages` in debugfs counts *free bitmap bits*;
those pages are pinned by **unmovable** consumers and cannot migrate, so the
`1489-page` camera request returns `-ENOMEM` (`ret: -12`) despite a nominal
`maxchunk` larger than the request. Bitmap availability is not equivalent to
migratable physical memory — exactly the distinction the mission warns about.

### 3. What consumed the 64 MiB global CMA
`/sys/kernel/debug/dma_buf/bufinfo` lists **160 udmabuf objects, ~1838 MiB
total, largest ~99.6 MiB**. `udmabuf` (userspace DMA-BUF, used by the Nuxel
DRM/compositor/GPU stack) allocates via `dma_alloc_coherent`, i.e. from the
global default CMA. The display/GPU legitimately owns this allocation; it must
not be disabled to free camera memory (mission constraint).

### 4. The camera-dedicated contiguous pool is ION, not DMA-CMA, and idle
reserved-memory (live DT):
- `camera_contig`  0x98200000 0xe00000  (14 MiB)  `exynos9820-ion`, `ion,secure` prot id 0x0a
- `camera`         0x99000000 0x1b800000 (440 MiB) `exynos9820-ion`, `ion,recyclable`
- `secure_camera`  0x96000000 0x2200000  (34 MiB)  `exynos9820-ion`, `ion,secure` prot id 0x0b
- `ion_crypto`     (24 MiB) `ion,reusable` (non-secure)
- `ion_video_stream` (72 MiB) `ion,reusable` + `ion,secure` prot id 3

`/sys/kernel/debug/ion/heaps/*` shows every dedicated heap `TOTAL 0 kb`
(`camera_contig_heap`, `camera_heap`, `secure_camera_heap`, `crypto_heap`,
`vstream_heap`, `vframe_heap`, ... all 0). Only `ion_system_heap` has 37752 kB.
These legacy Android-era ION reservations have **zero runtime users** in the
native Linux Nuxel stack, but they are ION `struct ion_cma_heap`, not
`shared-dma-pool` CMA regions, so `dma_alloc_coherent` cannot reach them, and
the `ion,secure` ones are hardware-protected (do not touch).

### 5. Why runtime overlay cannot fix it (exhausted SSH-only phase)
`s10-dt-overlay.ko` applies the camera DT via `of_overlay_create()` *after*
boot. Reserved-memory/CMA setup runs only at early boot through
`RESERVEDMEM_OF_DECLARE` callbacks (`rmem_cma_setup`, `dma-contiguous.c`); a
runtime overlay cannot instantiate a new `shared-dma-pool` CMA region or bind a
device to one. So a correct dedicated-camera-CMA requires a boot-time DT/config
change (BOOT image), which is why the global-CMA exhaustion could not be
resolved SSH-only by the previous agent.

## Selected permanent architecture
Reserve a **dedicated reusable CMA pool for the native camera** and associate
the CSIS DMA devices with it, so camera allocations are isolated from the
display/GPU global-CMA contention and sized to cover Missions 06-20 (see
sizing below). This is the standard upstream embedded-camera pattern
(`shared-dma-pool` reserved-memory + `memory-region` + `dma_alloc_from_contiguous(dev)`),
fully supported by this downstream 4.14 tree (verified symbols: `dma_alloc_from_contiguous`,
`cma_alloc`, `dev_get/set_cma_area`, `of_reserved_mem_device_init_by_idx`,
`rmem_cma_device_init` -> `dev_set_cma_area`).

## Sizing basis (Phase 3 audit, Missions 06-20)
Current rear-main RAW10 2016x1512 BA10: stride 4032 B, payload 6,096,384 B
(~5.82 MiB) per buffer; 3 buffers ~17.45 MiB + allocator overhead.

Future requirements (aggregate peak, simultaneous capture/ISP/encode):
- Five sensors; full-res still modes: 2L4 4032x3024 RAW10 ~24.4 MiB/frame,
  3P9 4608x3456 ~31.8 MiB, 3M3/3J1 similar; 4HA depth.
- Sustained preview + RAW capture queue (>=3 buffers each) + ISP RGB/YUV
  working buffers (1080p NV12/planar) + DMA-BUF share for PipeWire + MFC
  encode reference/recon frames.
- Camera switching requires per-receiver buffer sets to be resident.

Reserve **96 MiB** dedicated camera CMA (25% headroom over the ~72 MiB peak
estimate from full-res multi-sensor + ISP + encode). This is a target to be
finalized at implementation; it deliberately avoids touching the
`ion,secure`/`protection_id` regions and the display/GPU pool.

## Correction to SSH-only assessment (verified 2026-12-18)

A pure loadable-module redirection is **not possible** on this kernel:

- `mm/cma.c` has **no `EXPORT_SYMBOL`** for `cma_alloc`/`cma_release`/
  `cma_for_each_area`/`cma_get_base`/`cma_get_size`/`cma_get_name` (they appear
  as `T` in `/proc/kallsyms` only as built-in linkage).
- `dma_contiguous_default_area` is **not** in `Module.symvers`.
- `dev_set_cma_area()` is `static inline` (usable, but there is no exported way
  to *obtain* a `struct cma *` to set).
- `arch/arm64/mm/dma-mapping.c` does not export a coherent-alloc redirect either.

Therefore the only correct, non-hacky correction is a **boot-time change**
(kernel `.config` CMA size and/or reserved-memory + `memory-region`), which is a
BOOT-image rebuild + reflash. This is the Phase-4 fallback and is genuinely
necessary given the evidence, not a speculative change.

## Final selected correction

Enlarge the global default CMA (`CONFIG_CMA_SIZE_MBYTES`) from 64 to a value
sized from measured requirements (see sizing below). The default pool is what
the CSIS `vb2_dma_contig` path already flows through (`dev->cma_area == NULL`
-> `dma_contiguous_default_area`); growing it is the smallest, upstream-aligned
correction that also leaves the display/GPU allocation model untouched.

Measured inputs:
- Global CMA boot allocation: 11631/16384 pages = ~45.4 MiB (`cma-reserved used`).
- Camera current mode (2016x1512 RAW10): 6,096,384 B (~5.82 MiB) per buffer,
  3 buffers ~17.5 MiB.
- Future full-res peaks (Phase 3): 3P9 4608x3456 RAW10 ~19.9 MiB, 2L4
  4032x3024 RAW10 ~15.2 MiB; 3-buffer queues + ISP RGB/YUV working buffers +
  PipeWire DMA-BUF shared buffers + MFC encode reference/recon frames aggregate
  to roughly 70-80 MiB worst case for a single active sensor pipeline.
- Display/GPU udmabuf: 160 objects, largest ~99.6 MiB (mixed ION/CMA ownership).

Sizing decision (see implementation plan for final value): the default CMA must
accommodate display/GPU (>= ~46 MiB) plus camera (>= ~18 MiB now, ~80 MiB later)
plus contiguous-fragmentation headroom. A 2x-4x increase of the current 64 MiB
(128-256 MiB) is justified; final value recorded in the implementation plan.

## Final artifacts (qualified, ready for owner flash authorization)

Built natively on-device from `/root/usbc-kernel-candidate` (== running #13
tree, commit `73727632c863`, `CONFIG_MODVERSIONS=y`) with a single config
change: `CONFIG_CMA_SIZE_MBYTES 64 -> 128`. Verified:

- New kernel `Image`: 43,831,304 B, SHA256
  `b32cfbd52821098a09ce9895eae90790105ad98eecfa2a10ae239d9dcb006817`.
- VERMAGIC unchanged: `4.14.253-g73727632c863-dirty SMP preempt mod_unload
  modversions aarch64` (= running #13), so all existing camera modules
  (CSIS v12 `c1a50173…`, s5k-cis `0940d56d…`) remain loadable with no rebuild.
- BOOT candidate `/root/cam-m06-cma128/boot-cma128.img`, 57,671,680 B, SHA256
  `7a3c9c581059cdd5e81308aa74c789853476e86a866a20f6eb455aabe4643ba8`.
  Byte-diff vs the known-good BOOT is confined to the kernel payload
  (offsets 16,779,543..37,334,210); header, ramdisk (2,424,832 B), dtb (1 B)
  and zero padding are byte-identical.
- Rollback `/root/cam-m06-cma128/boot-rollback.img` SHA256
  `7565422bf0a454f2385a04d0cdaeac7020e8fd472bdc19afdd1050d0df9f7c20`
  == live `sda14` (dd-verified). DTB (`sda12`) and DTBO (`sda13`) untouched.
- Target partition: `sda14` (`boot`), PARTNAME `boot`, confirmed via sysfs
  uevent; base DTB `sda12`, DTBO `sda13`, recovery `sda15`.
- Device identity re-verified: BEYOND2LTE EUR OPEN 26 / EXYNOS9820; battery
  100% Full.

## Expected impact after flash + reboot
`/proc/meminfo` `CmaTotal` becomes 131072 kB (128 MiB); `dma_alloc_coherent` of
6,096,384 B (3 camera buffers) then succeeds against the default CMA, and the
Mission 05 physical first-light procedure is repeatable. No other kernel
behaviour changes (single config integer; no exported-symbol CRC change, no
vermagi change, no DTB/DTBO change). CMA memory is reusable, so the extra
64 MiB is not removed from the system RAM budget.

## Update 2026-12-18 ~17:00 CET — owner target 256 MiB (supersedes 128)

Owner selected 256 MiB default CMA instead of the 128 MiB sizing recorded above. The 128 MiB
candidate was not flashed. A 256 MiB candidate was built from the verified `/root/usbc-kernel-candidate`
tree with a single config delta (`CONFIG_CMA_SIZE_MBYTES 64->256`) and staged at
`/root/cam-m06-cma256/` (copied to Mac `/tmp/cma256-staging/`). Size basis: 256 MiB default covers
display/GPU (~46 MiB) + five-sensor full-res RAW + ISP/encode working buffers + DMA-BUF/PipeWire +
MFC with substantial headroom for Missions 07-20. Aggregate CMA becomes ~352 MiB (256 default +
24 crypto + 72 vstream), matching the owners requested layout. Memory-layout safety: 256 MiB is
3.4% of ~7.2 GiB available RAM, carved from the top of the Normal zone, clear of all fixed DT
reserved-memory carveouts and the 32-bit DMA window.

Final artifacts:
- Image-cma256  `3f3af3fcd05a8262e99e3036f254170b08977dcb0df42f67ef1ee2b966c9e602` (43,831,304 B)
- boot-cma256.img `7d25e1ff6efae58a29f6b3249259225eaf1e11e304d1ae6fcc8693f45070ba96` (57,671,680 B)
- boot-rollback.img `7565422bf0a454f2385a04d0cdaeac7020e8fd472bdc19afdd1050d0df9f7c20`
Target partition `sda14` (boot), 57,671,680 B. Awaiting owner approval before flash.


## 2026-12-18 — RESOLVED (CMA256 deployed, verified)

The root cause (64 MiB default CMA exhausted at boot by the display/GPU udmabuf stack,
so the CSIS `vb2_dma_contig` 6 MiB RAW allocation returned `-ENOMEM`) is **resolved**.

256 MiB default CMA is now live (`CONFIG_CMA_SIZE_MBYTES=256`, `CmaTotal=360448 kB` =
352 MiB aggregate). The four 6,098,944 B CSIS DMA buffers (3 hardware slots + 1 queued
replacement) allocate cleanly. Physical RAW acceptance (single through 60 s sustained
@ ~30 FPS, 10× STREAMON/OFF) all capture with `gaps=0`, `dma_errors=0`, `receiver_errors=0`.
Reboot-persistent. No module rebuild was needed.
