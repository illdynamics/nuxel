# Mission 21 GPU camera backend

`nuxel-isp.c --gpu` selects the **Mali-G76 MC12 (Panfrost/kbase)** GLES2
shader-ISP path. It keeps the qualified native V4L2/CSIS capture, 12-slot
MMAP ring, AE/AWB control plane, calibration profile and PipeWire node.

Data path:

1. V4L2 `SGRBG10`/BA10 frame is copied once from the write-combining MMAP into
   a bounded 4-slot cached raw ring (also used for the per-frame RAW SHA-256
   marker and AE statistics).
2. The raw ring is uploaded once as packed RGBA texels (two 10-bit pixels per
   texel) to a GLES2 texture. This is the measured MMAP staging boundary: the
   `exynos9820-csis` driver still exposes VB2 MMAP only.
3. GLES2 shaders perform GRBG demosaic, black/white normalisation, WB gains,
   gamma-2.2 tone mapping, aspect-preserving centre crop, source rotation,
   mirror, scaling and BT.601 limited-range NV12 conversion.
4. Eight linear udmabuf-backed NV12 targets are imported as R8 EGLImage/FBO
   (Y plane + half-size UV plane, pitch rounded to 64 B). PipeWire receives real
   `SPA_DATA_DmaBuf` plane descriptors with `PW_STREAM_FLAG_ALLOC_BUFFERS |
   PW_STREAM_FLAG_TRIGGER` and the linear modifier (`DRM_FORMAT_MOD_LINEAR`).
   A plain NV12 `SPA_DATA_MemFd` offer provides compatibility for GStreamer/GTK
   consumers that cannot import DMABUF; that fallback intentionally uses the
   CPU demosaic in the PipeWire process callback.
5. `nuxel_camera_provider.py` passes `--gpu` only when `NUXEL_CAMERA_GPU=1`.
   `NUXEL_CAMERA_FULL_FPS=1` additionally asks for the native 60 FPS S5K3P9
   cadence without decimation when the GPU path is enabled. Default production
   remains the CPU path unless explicitly enabled.

The camera driver still advertises VB2 MMAP only; this is not universal
end-to-end zero-copy. The measured copy ledger and qualification results are
in `docs/camera/mission21-buffer-copy-ledger.md` and
`docs/camera/mission21-accelerated-pipeline-acceptance.md`.

`nuxel-g2d-probe.c` is deliberately not built or deployed: the FIMG2D
DMA-BUF IOMMU path panicked the kernel on this rev26 handset (evidence in
`evidence/mission21-gpu-dmabuf/g2d-kernel-crash-notes.md`).
