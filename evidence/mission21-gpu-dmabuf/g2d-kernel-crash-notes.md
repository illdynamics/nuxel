# Mission 21 — F2: G2D DMA-BUF probe crash (2026-12-25)

The first G2D UAPI probe was rejected with `-EINVAL` for an invalid stride and was
then adjusted to stride=0 for NV12. The next attempt reached the kernel and
panicked in `__ion_iovmm_map` -> `ion_iovmm_map` -> `g2d_get_dmabuf` ->
`g2d_get_buffer` -> `g2d_get_userdata` -> `g2d_ioctl` (pstore ramoops,
`g2d_raw`, PID 3298693, kernel #18).

Evidence: `/sys/fs/pstore/dmesg-ramoops-0` on the handset (not copied into Git).
The only kernel source-level explanation available without changing the kernel
is that the G2D driver maps a DMABUF through its private `ion_iovmm_map`
path and its `g2d_get_dmabuf` type/ownership checks are insufficient for the
generic udmabuf objects used by the camera pipeline. The probe did not touch
the camera; the handset rebooted as a panic/watchdog consequence and returned
with a new boot ID. F2 is therefore **BLOCKED**; no further G2D DMA-BUF
submission is made without a qualified kernel/IOMMU path.
