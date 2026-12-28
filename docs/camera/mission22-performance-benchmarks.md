# Mission 22 performance benchmarks

Status: partial physical RAW qualification. The mode-level record is
`mission22b-physical-acceptance.md` §10–11 and the 61-row delta ledger is
`mission22b-r5-delta-ledger.md`. RAW sensor cadence is not a GPU, PipeWire,
application, preview, or recording result.

| Sensor / mode | Test | Measured source cadence | Gaps / errors | Evidence |
| --- | --- | ---: | --- | --- |
| 2L4-A01 4032×2268 | R4 600 s, 4 buffers, 36,004 frames | 60.04 fps | 7 steady sequence gaps, 8 driver drops; zero fatal/receiver/DMA errors | physical acceptance §10.11 |
| 2L4-A01 4032×2268 | R5 599.551 s, 8 buffers, 36,000 frames | 60.04 fps | zero sequence gaps, drops, receiver/DMA errors | physical acceptance §11, private `2l4-a01-600s.log` |
| 3P9-A13 1152×864 | R5 60.025 s, 8 buffers, 6,720 frames | 111.95 fps | zero gaps/timeouts/bad/errored buffers | physical acceptance §11 |
| 4HA-A06 768×576 | R5 59.933 s, 8 buffers, 7,200 frames | 120.13 fps | zero gaps/timeouts/bad/errored buffers | physical acceptance §11 |
| 3J1-A20 3968×2232 | R5 59.936 s, MODE_SELECT=18, 8 buffers, 3,600 frames | 60.06 fps | zero gaps/timeouts/bad/errored buffers | physical acceptance §11 |

The R5 ultrawide A13 comparison used identical mode and 6,720 frame target:
four buffers yielded five steady gaps; eight buffers yielded zero. R4 front
auxiliary A06 and front main A20 also had starvation gaps with four buffers;
their R5 eight-buffer runs were clean. This identifies inadequate queue depth
for the lightweight capture consumer in those runs. The production ISP source
requests 12 V4L2 buffers (`nuxel-isp.c` `NBUF`). R5 measured its unchanged
binary on new ultrawide A13 through GPU and PipeWire as recorded below;
other new modes still need matched measurements.

R5 rear-main eight-buffer 600 s rerun passed the strict RAW endurance subgate;
its durable device log is
`/root/m22b-r5-private-evidence/2l4-a01-600s.log`. Remaining rear-main
application and recording lifecycle gates prevent full 60 fps certification.

| New-mode 3P9-A13 stage | R5 measurement | Scope |
| --- | --- | --- |
| RAW→GPU ISP | 7,218 frames / 64.471 active s = 112.0 fps; zero sequence gaps | Isolated `wide-isp-clean.log` |
| GPU→PipeWire DMA-BUF | zero GPU drops, PipeWire no-buffer events, RAW copies or publication copies; 12 V4L2 buffers | Same isolated run; installed ISP SHA-256 `1068098a…` |
| PipeWire→GStreamer DMA-BUF client | 6,720 buffers / 64.484 s = 104.2 delivered fps, EOS | `wide-dma6720-clean.log`; delivery below sensor cadence |
| Content sample | 32/32 distinct hashes, 32/32 DMA-BUF memories, monotonic PTS | `wide-unique.log`; no whole-run uniqueness claim |
| Plain NV12 MemFd→software encode | 240 native 1152×864 MP4 frames / 4.437 s = 54.1 fps container average; 239 decoded, 236 unique decoded | `wide-240.mp4`, `wide-encode.log`; video only, NV12→I420 copy, not a 112 fps recording pass |

New-mode displayed preview, application and recording profile qualification,
stage latency, CPU/GPU utilization, complete buffer ownership and 600 s
endurance remain open. Historical M21 results apply only to their original
configuration. No 4K60 recording or universal zero-copy claim is made.

R5 also measured 2L4-A08 4032x3024@24 native input through the unchanged GPU
ISP to 1920x1080 NV12 DMA-BUF: 1,462 RAW source frames and 1,461 published
frames in 60.806 s (24.0 fps), with zero source gaps/GPU drops/PipeWire
no-buffer events/RAW or publication copies. The client consumed 1,440 frames
in 60.989 s (23.61 fps), and 32/32 separate samples were unique DMA-BUF frames
with monotonic PTS. See physical acceptance §11.4 and private `mainhi-*.log`.

The 2L4-A01 60 fps RAW input to OpenH264 probe selected MemFd fallback and
the installed 30 fps compatibility guard: 3,898 source frames/64.805 s,
1,946 processed at 30.0 fps, 1,927 encoded in 64.737 s (29.77 fps), 33/33
distinct decoded sample hashes, with one RAW and publication copy per
processed frame. It was video-only and the encoder logged an EOS warning.
1080p60 recording is not qualified; see physical acceptance §11.5.

## M22B R6 checkpoint — 2026-12-28

See [R6 delta ledger](mission22b-r6-delta-ledger.md). The MemFd 30 FPS guard is in the production ISP capture loop and remains active. R6 added CPU demosaic timing, compiled the ISP natively, and installed binary SHA-256 `216c862dcedbfb86b9642f051d86099e5b67da03bbc801206ae222c2bca52e75` with the prior binary backed up on the handset. The first two probe setups were rejected by the normal provider lease and the read-only `rear_main_60=N` gate. A guarded CIS-before-CSIS reload then ran a video-only 65-second probe: 3,900 source frames (~60.11 FPS), 1,948 processed (30.0 FPS), 1,947 PipeWire queued and 1,923 encoded (~29.66 FPS). CPU demosaic averaged 21.253 ms/frame before RAW and publication copies; three source gaps were counted. The provider was restored, both high-load gates remain `N`, and idle STREAMOFF was logged. Five post-reload 30-frame baseline regressions passed with zero steady gaps or DMA/receiver errors. No R6 high-FPS, application, or A/V recording qualification is claimed.

## R7 — GPU MemFd and software encoder measurements (2026-12-28)

The R7 continuation compiled the opt-in GPU-to-MemFd NV12 path natively on the
handset (`NUXEL_GPU_MEMFD=1` with `--dmabuf`).  The production default and the
30 FPS guard remain unchanged.  With a guarded 2L4 60 FPS source, the exact
private binary `d3b2e2dd6efe310141261caa8b74f22303a4e8a2f01b5c60a0705f28f007bdc4`
reported 897 GPU-processed and PipeWire-queued frames in 14.919 s (60.1 FPS),
zero source gaps, zero GPU drops, and 0.870 ms mean MemFd readback.  The
resulting video-only OpenH264 file decoded 614 unique frames in 14.886 s
(41.3 FPS); the same source/window with realtime VP8 decoded 492 frames in
14.735 s (33.4 FPS), and four-thread OpenH264 decoded 366 in 14.652 s
(25.0 FPS).  These are short video-only software-encoder trials, not a
sustainable 1080p60 recording qualification.  The tracked native recorder codec
was moved to realtime VP8 because OpenH264 cannot sustain the observed 1080p
source cadence; no hardware codec was used.
