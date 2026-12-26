# Mission 21 — 60 FPS / STREAMON / STREAMOFF lifecycle investigation

## Reproduction and scope

The only native 60 FPS sensor mode currently present is S5K3P9 `rear_wide`
(2304x1728, `line_length=5088`, `frame_length=1832`, `src_fps=60`).  The
pre-existing product path deliberately decimates 60 -> 30 (`--src-fps 60`
sets `step=2`) and is therefore not a 60 FPS processed output mode.

Controls run on 2026-12-25 with the handset idle and SSH healthy:

1. Repeated stop/restart of the real engine directly (each start:
   `--switch rear_wide --src-fps 60`, 0.7 s run, SIGTERM, wait): **20/20
   clean exits** (`rc=0`), no orphan engine, no STREAMOFF hang.
2. Provider service restart loop (start/stop, 1.2 s each): clean restarts
   observed, but the test script counted helper processes and is not used as
   a 20/20 gate.
3. 60-second source-rate run with `pipewiresrc ! fakesink`:
   `src_frames=3562` in `62.337 s` = **57.1 source RAW FPS**; processed
   frames `1781` = **28.6 FPS**; `gaps=177`, `converted=1781`.  The engine
   streamed and stopped cleanly.
4. Repeated application consumer SIGKILL/reopen: 10/10 provider remained
   active with one engine and no leaked camera children after the loop.
5. Full 20 start/stop + 10 immediate + 10 application cycles with recording
   start/stop and all 5-lens transitions were **not** completed in this
   session; fresh Mission 21 proof of a historically failing 60 FPS scenario
   is therefore not claimed.

## Evidence-backed findings

- **60 FPS source is real but not sustained end-to-end.** V4L2 source delivers
  ~57-59 FPS; CPU demosaic uses ~28-29 ms/frame, leaving the 12-slot ring to
  accumulate and then reporting sequence gaps (`gaps=177`).  This is
  processing saturation, not a V4L2/CSIS STREAMOFF defect.
- **Stop/restart** previously failed under close timing when the Python
  runtime wrapper was killed without forwarding TERM to the engine: the
  engine became an orphan and held `/dev/video1`, and the next runtime
  correctly failed `camera busy: another streaming client owns the stack`.
  Normal systemd service stops kill the whole control group and are clean.
  The engine now also checks `stop` before/inside the per-row MMAP copy
  (`copy_raw_stoppable`) and immediately after DQBUF, preventing a long
  write-combining memcpy from delaying STREAMOFF.
- **No kernel fault** was observed in this lifecycle window: `dmesg` had no
  new camera panic/oops/BUG and `SysMMU` remained fault-free.  The prior G2D
  panic and its reboot are separate evidence in
  `evidence/mission21-gpu-dmabuf/g2d-kernel-crash-notes.md`.
- **GPU shader 60 FPS output was not achieved.**  A native GPU DMA-BUF test
  at S5K3P9 60 FPS moved ~17-25 processed frames/s under the current loaded
  handset (`up=2-8 ms`, `render=11-13 ms` per frame plus scheduling
  contention); it was not qualified for 60 FPS, and production 60 FPS
  remains decimated to 30.

## Implemented changes

- Added stoppable chunked MMAP copy and stop checks in `nuxel-isp.c` so stop
  is bounded even if a write-combining memcpy is slow.
- Added GPU DMA-BUF path with fixed-buffer ownership and explicit
  `DRM_FORMAT_MOD_LINEAR` offer, plus the plain NV12 MemFd fallback.
- Added `NUXEL_CAMERA_GPU` / `NUXEL_CAMERA_FULL_FPS` provider switches; the
  default remains the qualified CPU path and 30 FPS decimation.

## Remaining blockers / gates

The full mandatory 60 FPS regression matrix (20 start/stop, 10 immediate,
10 application close/reopen, 10 recording start/stop, 30/60 transitions, all
lens transitions, 10-minute load) and a fresh proven historically failing
scenario are not complete.  Until they are, the 60 FPS stop/restart bug
cannot be reported as root-cause-fixed; `MISSION_21_BLOCKED` applies.
# 2026-12-26 offline continuation

No physical lifecycle campaign was run because exclusive handset ownership
had not transferred. The 20/20 direct start/stop and 10/10 consumer reconnect
results remain historical evidence only. The full 60 FPS matrix is open.

## 2026-12-26 — zero-copy 60 fps lifecycle + starvation root cause

Root cause of the earlier low provider rates and `pw_nobuf_busy` starvation:
the GPU stream was activated (`pw_stream_set_active(1)`) at startup, so it
went STREAMING with no consumer, the data loop dequeued and queued all 16
PipeWire buffers into an undrained graph; when a consumer finally linked the
pool was exhausted (`pw_nobuf_busy`).  Also, raw frames were enqueued into
the raw queue while the stream was paused (stale V4L2 indices → DMA/GPU
race).  Fix: deferred activation (only after a consumer negotiates the
format, from the loop timer) + no enqueue while paused.

Second root cause: EGL sync objects were destroyed on the capture thread
(not the EGL-context thread) → Mesa dri2 heap corruption
(`free(): chunks in smallbin corrupted`, core dump backtrace
`dri2_destroy_sync ← eglDestroySyncKHR ← main`).  Fix: all EGL sync
create/wait/destroy on the data-loop thread.

Measured after fixes (rear_wide 60 fps, zero-copy `--dmabuf`):
- direct engine 59.8–60.8 fps processed, gaps=0, drops=0, `pw_nobuf=0`;
- 20/20 direct start/stop cycles clean (no corruption, stats printed);
- 10/10 consumer SIGKILL reconnect cycles: engine alive, no corruption;
- provider-driven 56–57 fps processed, gaps=0, `pw_nobuf_busy=0`;
- five-sensor role smoke: all five stream on the zero-copy GPU path.

Still open: app close/reopen (10), recording start/stop (10), 30/60
transitions, lens transitions, 600 s high-load run; no claim of permanent
fix for the full matrix beyond the measured cycles above.

## 2026-12-26 final-finisher source audit

The MemFd fallback had a second, independent capture-ring starvation path:
when RAW DMA-BUF export remained enabled, CPU fallback consumed the wrong
scratch pointer and left `gpu_dmabuf_pending` set forever.  A source fix now
uses the exported RAW mapping and releases that pending reference after the
CPU read.  No live regression result is claimed yet.

The current idle-resume `v4l2_recycle` closes and remaps capture buffers, but
does not recreate RAW exports or EGL imports.  The accelerated idle shutdown
and reacquisition gate therefore remains open; stale imports must be removed
before this path can be qualified.
## 2026-12-26 R4 installed candidate reproduction

Deployed `2449fbea` candidate SHA-256 `031947ef7b3650809996726f42ff9484216b5ab18e44a3a7dbf4be78c4be802c`. A consumer linked within one second of provider start obtained 60 rear_wide DmaBuf buffers and exited 0. A longer fresh-generation request obtained 3,600 buffers; engine counters showed 3,613 processed in 66.111 seconds = 54.7 FPS, zero source gaps and zero PipeWire no-buffer events. Once the five-second idle STREAMOFF occurred, an identical consumer linked to node 69 but timed out after nine seconds (`rc=124`, zero buffers). The engine detected that the old RAW exports/EGLImages cannot survive REQBUFS and exited the generation. The provider restarted after two seconds, replacing the node and stranding the old link. Fresh capture works; the first failing boundary is idle V4L2 buffer generation renewal coupled to PipeWire node continuity. A safe permanent fix must retire old GPU work and create fresh exports/imports while keeping the consumer's published node available, or establish a real reconnect contract. R4 gate 04/12 BLOCKED; no 60 FPS sustained application PASS.
## Subsequent correction and ten-cycle retest

The installed second candidate (`52ef327bf042bf2643405624e0c1795dedf396559ab62541b59984fe885f7c5a`) renews V4L2 RAW exports and EGL imports within the same PipeWire node. The first version passed one cycle but failed on cycle two because the EGL context was still owned by the data thread; the corrected version explicitly detaches there before recycle. Ten successive post-idle generic client cycles on node 71 each delivered 60 buffers. Teardown showed 600 GPU frames, no sequence gaps or PipeWire no-buffer events. Full-rate and graphical application acceptance remain open.
