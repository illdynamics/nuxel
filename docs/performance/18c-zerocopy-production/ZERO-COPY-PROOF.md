# ZERO-COPY-PROOF (PERF18C) — Definitive

## Proven working

- Native Samsung DECON/DPU20 DMA-BUF import (`S3CFB_WIN_CONFIG`) works on the
  preserved Linux 4.14 kernel (no kernel changes).
- `fd_idma[]` DMA-BUF import + IOMMU/SYSMMU mapping works.
- Native DPP hardware scaling works (720x1520 -> 1440x3040, 2x).
- GPU-composed Wayland screencopy into a client DMA-BUF works for the **first**
  captured frame (proven live, `presented=1`).

## What was NOT provable (and why it is a genuine blocker)

- **Sustained zero-CPU-copy presentation is not stable on this hardware.**
  A second screencopy `linux_dmabuf` capture causes phoc/wlroots to terminate
  the Wayland connection (strace: `recvmsg() = 0` immediately after the 2nd
  `copy` request). The compositor renderer (Mesa panfrost speaking to the
  kbase `/dev/mali0` node, no DRM render node) fails `eglCreateImageKHR`
  importing the client's LINEAR udmabuf DMA-BUF with
  `EGL_BAD_ALLOC ("createImageFromDmaBufs failed")`.

## Root cause (measured)

1. **No DRM/EGL device.** `CONFIG_DRM is not set`: no `/dev/dri`, no render
   node. Mesa panfrost is driven through the ARM kbase `/dev/mali0` node via
   the Nuxel `mesa-kbase-wayland-wsi.patch`.
2. **kbase has no GEM handle namespace and exports ONLY linear, page-backed
   udmabuf DMA-BUFs.** `wlr_linux_dmabuf` therefore advertises only
   (fourcc, LINEAR) pairs (see `wlroots-kbase-linear-dmabuf.patch`).
3. **GPU memory is severely constrained.** `/sys/kernel/debug/mali/gpu_memory`
   showed ~42 MB total, of which the WebKitWebProcess (Home PWA) consumed
   ~92%. Importing an additional LINEAR udmabuf DMA-BUF into the panfrost
   renderer exhausts the available GPU VM and fails with `EGL_BAD_ALLOC`.
4. Import churn is worse with a fresh udmabuf per frame (PERF18B/PoC) and still
   fatal-on-2nd-frame even with a bounded reuse pool (PERF18C retry): the
   import itself is the failure point, not the fd lifetime.

## Buffers/synchronization implemented (and correct)

The `nuxel-zc-present-prod2.c` presenter implements:
- retire-fence based buffer lifetime (`S3CFB_WIN_CONFIG` returns a sync_file
  `retire_fence`, polled with a bounded timeout before release);
- correct client fd ownership (`dup` into `create_immed`, close our fd only
  after submit; kernel keeps its own dma_buf ref via `fd_idma`);
- a bounded buffer pool (double/triple buffering) with non-blocking retire reaping;
- damage-aware capture (`copy_with_damage`, v2+).

The synchronization and fd lifecycle are correct. The blocker is NOT a buffer/fd
bug: it is the compositor-side panfrost `eglCreateImageKHR` import of a LINEAR
udmabuf DMA-BUF under sustained load.

## Distinction

- Zero CPU-copy presentation: DEMONSTRATED for a bounded single-frame capture;
  NOT production-stable.
- GPU-to-GPU composition/blit: REMAINS inside phoc's headless compositor.
- Direct compositor-output scanout: NOT achieved (`zwlr_export_dmabuf_v1` is
  advertised but `capture_output` is rejected with `INVALID_METHOD` because the
  headless output is not exportable).
- Direct per-app scanout: NOT achieved (no DRM/KMS).

## Honest verdict

The production default remains the known-good CPU bridge (`nuxel-wl-fb`, 20 FPS
target, idle-friendly). The zero-copy path is available as an explicitly
opt-in, bounded test path. Eliminating the CPU full-frame copy/scaling in a
sustained, stable way requires a DRM render node or kernel DRM support, both of
which are outside this mission's authorized scope (kernel flashing forbidden).
