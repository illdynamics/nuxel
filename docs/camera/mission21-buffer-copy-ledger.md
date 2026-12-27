# Mission 21 — buffer copy ledger

Date: 2026-12-25 CET.  Target: SM-G975F beyond2lte rev26, native kernel
`4.14.253-g73727632c863-dirty #18`.
The ledger is measured on the deployed `nuxel-isp` (`--gpu` opt-in) and the
default CPU pipeline.  It deliberately distinguishes "GPU process" from
"zero-copy".

## End-to-end copy count

| Path / stage | Sensor RAW10 | RAW -> cached scratch | GPU raw upload | GPU NV12 render | PipeWire transport | Consumer mapping | Total full-frame CPU copies |
| --- | ---: | ---: | ---: | ---: | --- | --- | ---: |
| CPU default (`nuxel-isp`, production) | V4L2 MMAP | 1 | — | — | MemFd | GStreamer/SwiftShader copy into system memory | **2 CPU copies** (MMAP->scratch, MemFd publish); PipeWire GStreamer adds its own transport copy |
| GPU shader-ISP + DMA-BUF consumer (`--gpu`, modifier accepted) | V4L2 MMAP | 1 | 1 CPU->GPU upload (packed RGBA) | GPU writes directly into EGL-imported linear udmabuf R8 targets | `SPA_DATA_DmaBuf` (Y + UV plane descriptors, fd/mapoffset) | Consumer imports the DMA-BUF; no CPU publish copy | **0 CPU NV12 copies**; **1 measured MMAP staging copy + 1 raw upload** |
| GPU shader-ISP + incompatible consumer (`--gpu`, plain NV12 selected) | V4L2 MMAP | 1 | — (CPU fallback selected) | CPU integer-LUT demosaic in PipeWire process callback | `SPA_DATA_MemFd` | Consumer copies/free resource | **2 CPU copies** (MMAP->cached, process->MemFd), same as CPU path plus callback context |
| Still capture (`raw2jpeg.py`) | V4L2 MMAP | 1 | — | — | — | JPEG writer | outside Mission 21 accelerated preview path |
| Video encoding (software `openh264enc`) | PipeWire source | — | — | — | consumer reads source buffer | OpenH264 reads/copies frames into encoded packets | existing software encoder; hardware MFC unavailable |

## Ownership and synchronization

- The `exynos9820-csis` V4L2 driver exposes `VB2_MMAP` only.  The BA10 frame is
  first copied into the cached 4-slot raw ring because the MMAP is
  write-combining and random reads from it are pathological on this handset.
  This is the measured staging boundary, not hidden as zero-copy.
- `--gpu` uploads the raw ring as packed RGBA texels (two 10-bit pixels per
  RGBA texel) to a GLES2 texture.  Eight fixed linear `udmabuf` NV12 targets
  are imported as R8 EGLImage/FBO render targets with Y pitch rounded to 64 B
  and UV at `pitch * height`.
- `PW_STREAM_FLAG_ALLOC_BUFFERS | PW_STREAM_FLAG_TRIGGER` is used for the GPU
  offer.  `add_buffer` assigns each PipeWire output buffer one fixed DMA-BUF
  fd; the producer only renders after `pw_stream_dequeue_buffer`, and the
  buffer is queued with `spa_meta_header` PTS/seq and plane chunks.  The
  consumer's return is the `pw_stream_queue_buffer` path; no GPU write happens
  while a buffer is still owned downstream.
- Explicit linear modifier (`DRM_FORMAT_MOD_LINEAR`) is advertised in the
  DMA-BUF format.  A second plain NV12 `SPA_DATA_MemFd` offer is advertised for
  GStreamer `pipewiresrc ! videoconvert ! gtk4paintablesink` and other
  consumers that cannot import DMABUF.
- `glFinish()` completes the render before queueing; no stale or partially
  written frame is published.  Normal stop closes the stream, destroys the
  PipeWire loop and exits; failure paths unmap/close `MemFd` buffers and free
  ring scratch.  Descriptor ownership remains with the producer while
  queued; the consumer receives descriptors through PipeWire's normal
  fd-passing protocol, never through an unrestricted device node grant.
- Permissions, portal consent, revocation, privacy indicators and global
  camera disable are unchanged; `nuxel-isp` is still started only behind the
  provider/portal gate.

## Unsupported or unqualified paths

- Source audit on 2026-12-26 shows the installed-driver source already
  registers `vb2_ioctl_expbuf`, and the matching VB2 DMA-contiguous allocator
  implements `get_dmabuf`. `vb2_core_expbuf` specifically requires an MMAP
  queue. Runtime export, attachment and GPU RAW import remain unqualified;
  the current engine still stages MMAP RAW and uploads it to a texture.

The 2026-12-26 offline chroma fix changes the UV EGL R8 view to full byte
width with U/V selected by byte parity. It does not remove a copy. The GPU
DMA-BUF publication counter now excludes fd passing from CPU copy counts.
- Exynos FIMG2D is disabled for this mission: the supplied UAPI probe reached
  `g2d_get_dmabuf -> ion_iovmm_map` and panicked the kernel on a udmabuf; see
  `evidence/mission21-gpu-dmabuf/g2d-kernel-crash-notes.md`.  No further G2D
  submissions were made.
- Exynos MFC is blocked by absent qualified `mfc_fw.bin`; `/dev/video7` open
  logs `mfc_load_firmware: mfc_fw.bin unavailable` and `nuxel-mfc-diag`
  reports no approved node/firmware.  Recording remains software OpenH264.
- CPU-side linear-format access through GStreamer `videoconvert` requires the
  MemFd fallback; the fallback is explicitly visible in
  `camera-gpu: negotiated MemFd-fallback` diagnostics.

## 2026-12-26 — zero-copy RAW path (measured)

`--dmabuf` re-opens the RAW boundary: `VIDIOC_EXPBUF` on the CSIS VB2 MMAP
buffer returns a DMA-BUF (proven live); EGL imports it as `DRM_FORMAT_GR88`
and the shader reads RAW10 directly.  Measured on rear_wide 60 fps:
`copy_raw=0`, `upload=0.000ms` — the 21.4 ms write-combining staging copy and
the GL upload are gone.

| Stage | CPU default | GPU `--gpu` (copied RAW) | GPU `--dmabuf` (zero-copy RAW) |
| --- | --- | --- | --- |
| V4L2 capture | VB2 MMAP | VB2 MMAP | VB2 MMAP + **EXPBUF DMA-BUF** |
| RAW to GPU | – | 1 CPU copy (WC→cached) + GL upload | **0 — EGL GR88 import of the V4L2 DMA-BUF** |
| Render | integer-LUT CPU | Panfrost shader → 12 linear udmabuf R8 targets | same |
| Publish | NV12 MemFd copy | `SPA_DATA_DmaBuf` (linear) + MemFd fallback | same |
| Consumer | MemFd | DMABUF (modifier-capable) / MemFd fallback | same |
| CPU full-frame copies | 2 | 1 (staging) | **0** |
| GPU copies | 0 | 1 upload | **0** |

Ownership/synchronisation for the zero-copy path:
- The exported V4L2 buffer stays leased to the GPU (not re-queued) until its
  render fence signals (`gpu_dmabuf_pending`, cleared by the data-loop
  thread via `gpu_retire_fences`); `STREAMOFF`/stop drains and requeues.
- Fences (`EGL_KHR_fence_sync`) are created, waited and destroyed only on
  the EGL-context (data-loop) thread.
- The integrity-marker worker hashes directly from the dmabuf mapping while
  the buffer is held (`marker_hold_idx`); off hot path.
- `glFinish` removed from the hot path (double-buffered raw textures for the
  copied path; per-V4L2-buffer fences for the dmabuf path).

Remaining CPU reads (not full-frame copies): AE AWB sampled grid
(`frame_stats_sampled`, 1/64) every 15th frame; integrity marker SHA-256 of
one real RAW frame ~every 4 s.  No CPU NV12 copy for DMA-BUF-capable
consumers.

## 2026-12-26 final-finisher source audit (hardware qualification pending)

The accelerated provider can negotiate a plain NV12 MemFd format while RAW
capture still uses exported DMA-BUFs.  In that combination, the existing
callback read its unused scratch slot instead of the exported RAW mapping and
never marked the V4L2 buffer ready to requeue.  The source now reads the
mapped RAW buffer, releases it only after CPU demosaic, and leaves the
integrity worker's separate hold in force.  This compatibility path performs
a CPU demosaic and CPU write into MemFd; it is **not** end-to-end accelerated
or zero-copy.  Live output and copy counts still require qualification.
## 2026-12-26 R4 live copy checkpoint

Installed ISP SHA-256 `031947ef7b3650809996726f42ff9484216b5ab18e44a3a7dbf4be78c4be802c`. A fresh rear_wide PipeWire DmaBuf client consumed 60 buffers; on engine exit counters were 61 GPU frames, `copy_raw=0`, `copy_pub=0`, `upload=0.000ms`. These counters describe the sensor-to-PipeWire path only. GTK, PWA and Snapshot application copies and rendering passes remain unmeasured; no end-to-end zero-copy claim. Idle reacquisition currently times out after STREAMOFF, so these are not sustained-rate measurements.

## 2026-12-26 — M21 R5 r5 artifact (SHA-256 `18d0e5e8…`)

DmaBuf path: 600 s sustained rear_wide 36 000 frames at 60.0 FPS with
`copy_raw=0`, `copy_pub=0`, `upload=0.000ms`, `gpu_dropped=0`, zero source
gaps, zero `pw_nobuf`; five sensors all on the exported-RAW GPU import
(copy_raw=0). The MemFd-fallback path (GStreamer `pipewiresrc` with plain
NV12 caps) is BROKEN on this artifact: the producer demosaics into the
MemFd data pointer, but the GStreamer consumer never reaches PLAYING
(`rc=124`), so no application-side copies can be measured for GTK/PWA/
recorder yet. That boundary is CPU demosaic + MemFd (not zero-copy) and must
be re-qualified after the MemFd-fallback negotiation fix.

## R7 compatibility accounting

The first NV12 client reached EOS, but the second link never acquired a format and delivered no buffer. No new MemFd copy count is claimed from this run. The prior direct GPU copy count applies only to its measured DMA-BUF path. Evidence: target `/tmp/m21-r7-repro-20261226/`.
# R8 transport accounting — 2026-12-27

On final ISP `1068098a…`, ten one-buffer NV12 clients negotiated `memory=fd`. The 1,1,60,60 MemFd matrix delivered exact counts and EOS, with the two 60-frame rates 29.523 and 30.020 FPS. The 1,1,60,60 direct clients negotiated `memory=dmabuf`, with the two 60-frame rates 59.057 and 56.274 FPS. No new application copy count or 600-second zero-copy claim follows from these short transport checks. Evidence: `evidence/mission21-r8/`.
