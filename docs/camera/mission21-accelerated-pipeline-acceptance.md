# Mission 21 — accelerated pipeline acceptance

Date: 2026-12-25 CET. Branch: `cs/pwn-cam-final`, PR #126 (open/unmerged),
HEAD before this commit: `6afcf999`.  Target: SM-G975F beyond2lte rev26,
kernel `4.14.253-g73727632c863-dirty #18`.

## Verdict

**MISSION_21_BLOCKED.**  A real Mali-G76 MC12 (Panfrost/kbase) GLES2 shader
ISP and linear udmabuf DMA-BUF PipeWire path was implemented and exercised,
and the existing CPU path remains the safe default.  The full Mission 21
acceptance gate is not satisfied: hardware MFC is unavailable, FIMG2D
DMA-BUF is unsafe/blocked after a kernel panic, 60 FPS end-to-end cadence is
not achieved, and the mandatory 60 FPS stop/restart/application/recording
regression matrix is incomplete.  Nothing in this document labels the
pipeline as universal zero-copy.

## Implemented architecture

`/usr/libexec/nuxel/nuxel-isp` now contains two selectable backends:

- **CPU default (unchanged production):** V4L2 `SGRBG10` MMAP -> cached raw
  copy -> calibrated integer-LUT demosaic/crop/rotation/mirror/NV12 -> PipeWire
  `SPA_DATA_MemFd`.  This remains the default because it is the qualified
  compatibility path for GStreamer/GTK and portal consumers.
- **GPU opt-in (`--gpu`, provider env `NUXEL_CAMERA_GPU=1`):** Mali-G76
  Panfrost GLES2 vertex/fragment shaders perform GRBG demosaic, black/white
  level, WB gains, gamma-2.2 tone curve, aspect-preserving centre crop,
  orientation/mirror, scaling and BT.601 limited-range NV12 conversion.  Eight
  fixed linear udmabuf targets are imported as R8 EGLImage/FBOs (Y and UV
  planes), advertised to PipeWire with the linear modifier and
  `SPA_DATA_DmaBuf`.  A plain NV12 `SPA_DATA_MemFd` offer is retained as the
  explicit compatibility fallback.

The raw BA10 frame is uploaded once as packed RGBA texels (two 10-bit pixels
per texel); raw SHA-256 marker and AE/AWB statistics continue to use the same
per-frame cached raw bytes.  `nuxel-isp` reports the active backend in its
stats line (`gpu_backend=...`).  A failed GPU initialization returns an error
rather than silently selecting CPU.

## Runtime capability evidence (live)

- GPU: `/dev/mali0` ARM kbase + Mesa Panfrost userspace.  Probe
  `/tmp/nuxel-camera-gpu-probe` reported `Mali-G76 MC12 (Panfrost)`,
  GLES 3.2, `glGetError=0`, EGL surfaceless, EGL DMA-BUF import and export
  working.
- Shader benchmark: 50 complete color pass + Y + UV sequence on a
  2016x1512 -> 1080x1920 target averaged **4.01 ms/frame** (probe-only,
  without the production MMAP staging and PipeWire scheduling).
- Production GPU DMA-BUF test (`rear_main`): `camera-gpu: negotiated DmaBuf`;
  EGLImage import of 8 linear udmabufs succeeded; luma readback was nonzero
  (16 in the dark scene) after fixing the FBO target binding; PipeWire
  descriptors were delivered as `SPA_DATA_DmaBuf` type 3 with Y plane 2088960
  bytes, UV plane 1044480 bytes, stride 1088 for 1080x1920.
- Production GStreamer test (`pipewiresrc ! videoconvert`): selected the
  explicit `MemFd-fallback` and delivered frames; `pipewiresrc ! fakesink`
  selected DMA-BUF and delivered frames.  The common GStreamer/GTK path
  therefore remains on the CPU fallback unless a consumer imports DMA-BUF.
- Raw performance limitation: GPU production cadence measured ~17-25
  processed FPS under the loaded handset (GL upload ~2-8 ms, render ~11-13 ms,
  plus scheduling contention), not a qualified 30/60 FPS improvement over the
  ~29-30 FPS CPU path.  No before/after speedup is claimed.
- CPU fallback regression after deployment: `rear_main` 30 FPS direct engine
  test delivered ~30.2 processed FPS and 147/147 PipeWire queue events;
  GStreamer consumer received 60 frames and exited 0; provider remained
  active with one engine.
- 60 FPS source lifecycle: 20/20 direct start/stop cycles (0.7 s each) exited
  cleanly; 62.3 s source-rate run delivered 1781 processed frames (28.6 FPS)
  from 3562 RAW frames (57.1 source FPS), `gaps=177`; 10/10 consumer SIGKILL
  reconnect cycles left the provider active and one engine.

## Hardware capability matrix

| Subsystem | Actual hardware / interface | Status | Evidence / limitation |
| --- | --- | --- | --- |
| Mali GPU | ARM Mali-G76 MC12, `/dev/mali0`, Panfrost kbase userspace | **VERIFIED** | EGL probe, DMA-BUF import/export, shader readback |
| Camera capture | `exynos9820-csis` V4L2 RAW10 MMAP | **VERIFIED** | 5 sensors, 12-slot ring; VB2 MMAP only |
| V4L2 DMA-BUF export | `VIDIOC_EXPBUF` | **SOURCE SUPPORT VERIFIED; RUNTIME OPEN** | CSIS registers `vb2_ioctl_expbuf`; matching VB2 DMA-contiguous memops provide `get_dmabuf`. `VB2_MMAP` is required by `vb2_core_expbuf`. No exclusive-handset export/import test yet. |
| FIMG2D | `/dev/g2d` | **BLOCKED / UNSAFE** | `g2d_get_dmabuf -> ion_iovmm_map` kernel panic on udmabuf; evidence `evidence/mission21-gpu-dmabuf/g2d-kernel-crash-notes.md` |
| Exynos MFC | `/dev/video6..11`, kernel `CONFIG_VIDEO_EXYNOS_MFC` | **BLOCKED** | qualified `mfc_fw.bin` absent; open logs `mfc_load_firmware: mfc_fw.bin unavailable (-2)`; no approved firmware |
| Native ISP | no usable userspace ISP node on this stack | **UNSUPPORTED in M21** | did not bypass; GPU shader is the implemented image path |
| PipeWire DMA-BUF | 1.4.11 PipeWire, GStreamer `pipewiresrc`, portal unchanged | **PARTIAL** | DMA-BUF negotiated and delivered for modifier-capable consumers; GStreamer videoconvert uses MemFd fallback |

## Per-sensor and per-application status

Five physical sensors remain registered and the existing CPU provider path
supports all five: S5K2L4 `rear_main`, S5K3P9 `rear_wide` (60 source,
30 decimated), S5K3M3 `rear_tele`, S5K3J1 `front_main`, S5K4HA `front_aux`
(24).  Mission 21 did not re-run full five-sensor physical preview, still,
recording and lens-switch qualification on the new accelerated backend; this
is a required M21 gate and remains open.

| Application path | Transport actually selected | Status |
| --- | --- | --- |
| Nuxel Camera GTK (`pipewiresrc ! videoconvert ! gtk4paintablesink`) | NV12 MemFd fallback | Existing functional path preserved; GPU DMA-BUF not qualified in GTK |
| Nuxel Camera Web / WebKitGTK | portal/PipeWire existing path | Not changed or re-qualified in M21 |
| GNOME Snapshot | portal/PipeWire existing path | Not changed or re-qualified in M21 |
| DMA-BUF-capable PipeWire client (probe / `pipewiresrc ! fakesink`) | `SPA_DATA_DmaBuf`, linear modifier | Transport verified; full visual/color acceptance open |
| Still capture | RAW -> `raw2jpeg.py` CPU reference | existing path preserved; no accelerated still claimed |
| Video recording | `openh264enc` software path | existing path preserved; MFC unavailable |

## Before/after comparison (matched where measured)

| Metric | CPU pipeline (baseline/current) | GPU opt-in path |
| --- | ---: | ---: |
| rear_main processed cadence | ~29-30 unique FPS | ~17-25 unique FPS under current load |
| GPU work | CPU integer-LUT demosaic | Panfrost GLES2 shader; 4.01 ms probe average |
| PipeWire output | MemFd NV12 | DMA-BUF NV12 for modifier-capable consumer; MemFd fallback otherwise |
| CPU full-frame copies | 2 (MMAP->cached, publish) | DMA: 1 CPU staging copy + raw upload; fallback: 2 |
| CPU utilization | ~90% of one core during 60 source test | not qualified end-to-end for all apps; no unsupported speedup claim |
| Latency | CPU pipeline historically ~11-13 ms demosaic in cached path | production GPU upload+render ~18-35 ms measured, not an improvement |
| Thermal / power | existing session baseline (load ~14, thermal sensors within baseline) | not separately qualified |
| Hardware encode | software OpenH264 | unavailable (no MFC firmware) |

## Buffer-copy and ownership gate

See `docs/camera/mission21-buffer-copy-ledger.md`.  The camera driver still
has a VB2 MMAP boundary, so the implementation is **GPU-processed and
DMA-BUF-delivered**, not end-to-end zero-copy.  The GPU path uses fixed
8-slot ownership, EGL-imported linear udmabufs, explicit linear modifier,
and bounded raw queue; `glFinish()` precedes PipeWire publication.

## 60 FPS stop/restart investigation

See `docs/camera/mission21-60fps-lifecycle-investigation.md`.  The mandatory
matrix is incomplete; `MISSION_21_BLOCKED` is required and no proven
root-cause fix for the historical 60 FPS failure is claimed.

## Artifacts, rollback, and gates

Installed artifacts:

- `/usr/libexec/nuxel/nuxel-isp` SHA-256 `d6fbc7cf09e1e0ef54b906f6a5cd1919288e01efbe39f845613c84a814a11390`
- `/usr/libexec/nuxel/nuxel_camera_provider.py` SHA-256 `36636a916f0e97b4f34cc227d5ba81c227da4bdf4e385244af901fb5a6e49596`

Rollback (no reboot/flash required):

```sh
systemctl stop nuxel-camera-provider
install -m 0755 /root/nuxel-camera-rollback/mission21-20261225/nuxel-isp /usr/libexec/nuxel/nuxel-isp
install -m 0755 /root/nuxel-camera-rollback/mission21-20261225/nuxel_camera_provider.py /usr/libexec/nuxel/nuxel_camera_provider.py
systemctl start nuxel-camera-provider
```

Deferred/M21-open gates: all five-sensor accelerated physical preview, still,
recording and lens-switch qualification; visual color/orientation comparison
against the CPU reference; 60 FPS 20/10/10/10 matrix and 10-minute load;
DMA-BUF preview in each named application; hardware encoder qualification
(after qualified MFC firmware is supplied); FIMG2D kernel fix and rollback
validation; final acceptance is Mission 17 and final packaging Mission 20.

## Session accounting

Reboots during this mission: **2 observed** (G2D IOMMU panic reboot and a
second reboot after a later MFC/probe sequence; final live boot ID
`d824eff0-fff9-4a04-bbbc-b7c4b26b097e`).  Flashes: **0**.  Final camera state:
provider active, healthy, rear_wide role, no test consumers or orphan camera
children; `/run/nuxel-camera/provider-verified.json` fresh.

## 2026-12-26 offline correction

In isolated worktree `cs/m21-finish-offline`, source audit found that the
original UV shader rendered RG into an R8 target of half the required NV12
byte width. Source now renders a full-pitch R8 UV plane and selects U/V by
byte parity. This is a correctness candidate, not a measured performance win;
GPU chroma work may increase. The installer now links EGL and GLESv2, and
the DMA-BUF publication counter no longer counts fd passing as a CPU copy.
Exit statistics now separate CPU time spent uploading RAW, submitting the
three render passes, and waiting in `glFinish`; these are CPU wall times,
not GPU hardware timestamps.
No device artifact was replaced and no camera test was run in this pass.

The matching kernel source at `/root/usbc-kernel-candidate` shows
`vb2_core_expbuf` requires an MMAP queue, the CSIS ioctl table already has
`vb2_ioctl_expbuf`, and `vb2_dma_contig_memops.get_dmabuf` is present.
Prior “MMAP only” reasoning did not establish lack of export. A runtime
REQBUFS/EXPBUF test and GPU import/ownership qualification remain open.
`MISSION_21_BLOCKED` remains the verdict.
