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

## 2026-12-26 CET — GPUBAMAGEDDON finisher: sensor DMA-BUF export + zero-copy GPU path

Branch `cs/pwn-cam-final` (PR #126 open/unmerged), target beyond2lte rev26,
kernel `4.14.253-g73727632c863-dirty #18`, boot `d824eff0-…` (unchanged).

### Breakthrough: `VIDIOC_EXPBUF` is supported (the earlier "MMAP-only" conclusion was wrong)

The `exynos9820-csis` queue sets `io_modes = VB2_MMAP` and registers
`vb2_ioctl_expbuf`; the VB2 DMA-contiguous memops provide `get_dmabuf`.
`vb2_core_expbuf` *requires* VB2_MEMORY_MMAP, so the MMAP queue is exactly what
makes export possible.  A live probe (`VIDIOC_EXPBUF` on the 2016x1512 BA10
buffers) returned `rc=0`, fd valid for every buffer; the exported DMA-BUF was
imported into EGL as `DRM_FORMAT_GR88` (byte0 = RAW10 low byte, byte1 = high
byte) with a complete FBO and a non-zero RAW readback.  No kernel change was
needed and none was made (flash count 0, reboot count 0 this session).

### Engine changes (`shell/nuxel-camera-portal/nuxel-isp.c`)

- **`--dmabuf` zero-copy RAW**: every V4L2 MMAP buffer is exported with
  `VIDIOC_EXPBUF` after REQBUFS and imported lazily as `DRM_FORMAT_GR88` on
  the PipeWire data-loop thread (the EGL context owner).  The GR88 colour
  shader reads one RAW10 pixel per texel.  **No per-frame RAW CPU copy and no
  GL texture upload** (`copy_raw=0`, `upload=0.000ms` in the stats line).
  The exported fd is also mapped cached and used only for AE / integrity
  reads (the write-combining V4L2 mmap is ~10× slower to read).
- **GPU geometry correction**: the shader `main()` now reproduces the CPU
  `demosaic_nv12_scaled()` mapping exactly for all four rotations + mirror
  (it previously produced a dark/incorrect image; a CPU-vs-GPU same-frame
  comparison now gives mean abs Y diff ≈ 3.3 on rear_main and ≈ 4.5 on
  rear_wide, i.e. the float gamma vs the integer tone-curve LUT).
- **Range fix**: the luma/chroma passes now emit the same full-range +16/128
  offsets as the CPU reference (they previously collapsed toward the black
  floor because the `16` was added in 0..255 units before dividing by 255).
- **Deferred GPU completion**: `glFinish()` on the data-loop thread was
  replaced by `EGL_KHR_fence_sync` fences on per-slot/per-texture state, a
  double-buffered RAW texture (upload for frame N never waits for frame N-1),
  and cached uniform locations.  GPU completion is retired on the EGL-context
  thread only (`eglClientWaitSyncKHR`/`eglDestroySyncKHR`/`eglVerifySync` off
  that thread corrupted Mesa dri2's heap — root cause of the earlier
  `free(): chunks in smallbin corrupted` aborts).
- **Async integrity marker**: SHA-256 of 8 MB RAW is off-loaded to a worker
  thread; the capture thread hands it the dmabuf mapping and keeps that V4L2
  buffer leased (`marker_hold_idx`) until hashing completes.  The marker is
  refreshed every ~4 s (bridge TTL is 20 s), keeping a genuine fresh RAW hash.
  Previously the per-frame WC-mmap SHA-256 cost 18–127 ms and starved the ring.
- **Consumer-gated streaming for the GPU stream**: `pw_stream_set_active(1)`
  happens only after a consumer negotiates the format (deferred to the loop
  timer), and the capture thread does not enqueue raw frames while the stream
  is paused.  This removes the `pw_nobuf_busy` pool starvation when no
  consumer is linked for a while (the root cause of the low provider rates).
- **Gap counter guard**: a V4L2 sequence reset no longer underflows the
  unsigned gap counter.
- **MESA_KBASE_NODE** is set by the engine when `/dev/mali0` exists, so the
  accelerated backend does not depend on a caller environment.

### Provider changes (`nuxel_camera_provider.py`)

- Capability-aware accelerated default: `NUXEL_CAMERA_GPU` unset → GPU path
  when `/dev/mali0` + `/dev/udmabuf` exist (explicit `0` forces CPU, `1`
  forces GPU).  `NUXEL_CAMERA_FULL_FPS` defaults on when the GPU path is
  active (qualified 60 fps), explicit `0` disables.
- Deterministic fallback: `--dmabuf` → `--gpu` (copied-RAW upload) →
  CPU pipeline (on `backend init failed`); no silent downgrade from a working
  accelerated session.

### Measured results (same handset, direct engine + real consumer, unless noted)

| Metric | CPU pipeline | GPU (copied RAW) | GPU zero-copy (`--dmabuf`) |
| --- | ---: | ---: | ---: |
| rear_main 2016x1512 → 1080x1920 | 29.0–30.2 fps, 13 gaps/20 s | 30.0 fps, 0 gaps | **30.0 fps, 0 gaps** |
| rear_wide 2304x1728 60 fps mode | ~28.6 fps (decimated), gaps=177/60 s | 42–59 fps, gaps | **59.8–60.8 fps, 0 gaps** |
| engine CPU (rear_main) | ~101 % of one core | ~97 % | **10.3 %** |
| engine CPU (rear_wide 60) | ~90 % | – | **15.9 %** |
| `copy_raw` / GL upload | – | 1 copy + 1 upload | **0 / 0.000 ms** |
| GPU submit (CPU wall) | – | 0.9–1.1 ms | 0.6–0.9 ms |

- **Source parity**: CPU-vs-GPU same-frame Y mean abs diff 3.3 (rear_main) /
  4.5 (rear_wide); both GPU paths (GR88 and RGBA) identical math.
- **Provider-driven**: rear_wide 60 fps mode 56–57 fps processed with
  `gaps=0`, `pw_nobuf_busy=0`; `nuxel-camera-set-role` five-sensor smoke all
  stream on the zero-copy GPU path (rear_main/wide/tele/front_main/front_aux,
  pitch 4032/3648/4032/3648/6208).
- **Lifecycle (direct engine, 60 fps wide)**: 20/20 start/stop, 10/10
  consumer-kill reconnect; no corruption, `pw_nobuf_busy=0`.
- **Known residual**: the async marker worker's SHA-256 over the dmabuf
  mapping is still ~100 ms per hash (off hot path, ~0.5/s).  Provider-driven
  processed rate is slightly lower than the direct bench (56–57 vs 60) —
  not yet fully explained; no gaps reported.

### Verdict

`MISSION_21_IMPLEMENTATION_COMPLETE_PENDING_FINAL_QUALIFICATION` for the
acceleration path: the sensor-side DMA-BUF export → GPU import → shader ISP →
NV12 DMA-BUF → PipeWire chain is proven end-to-end with genuine zero-copy on
the RAW boundary and on the output boundary for DMA-BUF-capable consumers.
Not complete for `MISSION_21_PASS`: FIMG2D (unsafe, unchanged), MFC encoder
(no qualified firmware), full five-sensor/application visual acceptance,
60-min load, and the remaining lifecycle matrix (app close/reopen,
recording start/stop, 30/60 transitions, 600 s run).

## 2026-12-26 final-finisher qualification status

The historical direct GPU and RAW DMA-BUF measurements above remain valid
for their installed artifact. The current source has a newly corrected
MemFd fallback ownership defect and marker-worker teardown; this revision
has been built as an uninstalled candidate, not deployed. Graphical GTK/PWA/Snapshot acceptance,
idle GPU reacquisition and the 600-second load remain pending. The revised
scope cannot be marked PASS on the historical direct tests alone.

Under owner-approved R4, MFC encoding and hardware decoding are
`DEFERRED_OUTSIDE_CAMAGEDDON`, not Mission 21 gates. The older broader-contract
list above is historical. The candidate still needs physical qualification.
## 2026-12-26 R4 installed-artifact checkpoint

ISP source at `2449fbea` was installed on the handset as SHA-256 `031947ef7b3650809996726f42ff9484216b5ab18e44a3a7dbf4be78c4be802c` with exact rollback at `/root/nuxel-camera-rollback/mission21-r4-20261226/`. Fresh rear_wide PipeWire consumption completed 60 buffers with DmaBuf negotiation and `copy_raw=0`, `copy_pub=0`. After idle STREAMOFF, the same authorized consumer timed out without a frame. Thus GPU acceleration and RAW export are preserved on fresh generations, while sustained application and idle reacquisition qualification remains BLOCKED. See final lifecycle acceptance for exact reproduction. Codec capability is `DEFERRED_OUTSIDE_CAMAGEDDON`.
