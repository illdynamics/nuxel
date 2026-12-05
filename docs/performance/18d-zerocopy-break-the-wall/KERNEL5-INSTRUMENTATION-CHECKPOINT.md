# PERF18D — kbase import instrumentation kernel #5 (built + flashed + verified)

Date: 2026-12-04 ~22:35 CET

## Result: kernel #5 built, flashed, booted cleanly with live instrumentation.

## What changed (patch 0029)
Added distinct `PERF18D-IMPORT: ...` dev_warn_ratelimited messages at each
kbase dma-buf import failure branch in mali_kbase_mem_linux.c so the real
failing branch (previously all collapsing to -ENOMEM/EGL_BAD_ALLOC) becomes
distinguishable under the compositor workload:

- dma_buf_get(fd) failed
- dma_buf_attach failed
- kbase_alloc_free_region failed (SAME_VA/custom VA zone exhaustion — flags
  whether `same` zone was used)
- kbase_alloc_create failed
- kbase_update_region_flags failed
- map_attachment failed (dma_buf_map_attachment failed)
- no_cookie (cookie/VA-slot exhaustion)
- no_gpu_va (kbase_gpu_mmap or kbase_add_va_region failed)

No logic change. Logic-neutral diagnostic only.

## Build
- On-device native tree /root/usbc-kernel-candidate, gcc 15.3.1.
- make ARCH=arm64 CROSS_COMPILE= -j6 Image.gz dtbs (with standard -Wno-error
  KCFLAGS). Full rebuild (deps touched) completed EXIT 0 with only warnings.
- New Image 45848584 bytes (old 45783048), Image.gz 16390971, vmlinux 308552024.

## BOOT image
- Packed by swapping ONLY the kernel payload into the donor
  nuxel-vgem-render-candidate-boot.img (preserving ramdisk + no DTB tail),
  padded to sda14 partition size 57671680.
- candidate sha256 36b4241173ee059451a16f8199da61e66025a0a950b8e3e7a8cd59a7e5d2f3f5
- kernel payload sha256 4a7f97f7a0c8a57947acf62b42bbff0aa0dc3ced6f22a4f0934bc09f2196a70b
- ramdisk sha256 79d78712fceb9a825fe0299dd5b4ee5adc908abe4bbcc9fc56020cad5e9377f8
  (byte-identical to donor — only kernel changed)

## Flash + boot verify
- dd candidate -> /dev/sda14 (4096 bs, conv=fsync), readback sha256 MATCH.
- Rebooted normally. New boot id f04f4b40-5114-4d1a-87fa-04ccd8bf2095.
- Kernel: 4.14.253-g73727632c863-dirty #5 SMP PREEMPT (build 22:30:17).
- /dev/dri/renderD128 + card0 present (VGEM render node intact).
- /dev/mali0 + /dev/fb0 + /dev/fb1 present (kbase + DECON display ownership intact).
- 0 failed systemd units. nuxel-wl-fb active + phoc running (CPU bridge).

## Instrumentation verified live
- mali_kbase_mem_linux.o contains 9 "PERF18D-IMPORT" strings (all branches).
- nuxel-kbase-egl-probe: EGL 1.5, Mali-G76 MC12 (Panfrost), hardware (not llvmpipe).
- nuxel-dmabuf-render-stress fresh 50: ok=50 bad=0, GPU mem flat 271->436 pages,
  NO import failure, NO leak. Standalone probes still pass (expected).

## Key finding confirmed
Standalone DMA-BUF import/render stress does NOT reproduce EGL_BAD_ALLOC even
on the instrumented kernel — no PERF18D-IMPORT branch fires. The failure
requires the real compositor (phoc/wlroots headless) import under concurrent
WebKit kbase memory pressure, exactly as ROOT-CAUSE-EGL-BAD-ALLOC.md states.

## Recovery (verified, unchanged)
- known-good sda14 backup da02faee... intact on-device + host
  release/s10plus/nuxel-installed-s10plus-boot.img.gz.
- host-side copies in /tmp/perf18d-recovery/: known-good (da02faee),
  vgem-render #4 (6869ae07), instr #5 (36b42411).
- rollback: dd if=/root/perf18d/known-good-sda14-backup.img of=/dev/sda14 bs=4096 conv=fsync

## NEXT (still pending)
1. Reproduce EGL_BAD_ALLOC under the real compositor (phoc headless) with
   concurrent WebKit kbase load; observe which PERF18D-IMPORT branch fires.
2. Fix the failing branch (likely SAME_VA/VA-zone or kbase_gpu_mmap under
   memory pressure), NOT just log it.
3. Stage 08 sync + Stage 09 native DECON output backend (remove external
   screencopy loop that stalls CPU >5s and trips the softdog watchdog panic).
4. Stage 03 bound WebKit GPU memory retention.
