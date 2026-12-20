# PipeWire camera-delivery wedge — permanent correction evidence

Date 2026-12-20 ~20:10-20:40 CET. Boot `25f346df-7bc4-4b4a-b511-b4f7c117e7c7`,
kernel `4.14.253-g73727632c863-dirty #17`. System PipeWire 1.4.11 unmodified
(`/usr/lib64/libpipewire-0.3.so.0.1411.0`, sha256 `14f7aa4e2650f10b0e11a7442fc40f5a320fd1333f8caa1eaf9c4062a5ac8530`).

## Result

The intermittent permanent consumer-delivery wedge of the GStreamer
`pipewiresink mode=provide` camera publisher is eliminated by replacing the
publisher with the native `pw_stream` DRIVER|RT_PROCESS publisher in
`shell/nuxel-camera-portal/nuxel-isp.c` (already present in the repo tree),
deployed as `/usr/libexec/nuxel/nuxel-isp` (sha256
`f87de537fb65c20cac1206a9e11f0f968b5b0ccba46d9225431b4ba2d2c6b425`, built by
`install-camera-provider.sh`).

## Baseline reproduction (same session, stock daemon)

- Installed GStreamer publisher (`appsrc ! pipewiresink mode=provide`), front_main:
  409 buffers delivered, last at **13.6 s** of a 60 s window, while ISP
  processed 1828 frames / 0 source gaps / 30.3 fps. Permanent stall.
- Native publisher, front/rear, stock daemon: 6 x 60 s, no stall, ~30 fps,
  0 EBUSY (`pw_nobuf_busy=0`), ~1800 consumer buffers each.

## Files

- `prod-final-60s.jsonl` — 3 x front_main + 3 x rear_main 60 s, installed
  native publisher, stock daemon, GStreamer `pipewiresrc` consumer.
  Front: 1816 / 1816 / 1810 buffers at 30.28 / 30.28 / 30.18 fps.
  Rear: 1799 / 1795 / 1801 buffers at 30.03 / 30.00 / 30.03 fps.
  All full 60 s; 0 EBUSY; PTS jumps only where ISP source `gaps` > 0
  (front run 3: gaps=5 -> consumer pts_missing=6; rear run 2: 2/2).
- `prod-qual-60s.jsonl` — first qualification of the same publisher
  (pre-install build, same source): front 1816/1815/1812, rear
  1795/1799/1799, all full 60 s, 0 EBUSY.
- `endurance600-front_main.json` — 600 s front_main 1080p NV12:
  18157 consumer buffers, 30.26 fps, 30.26 pts fps, 0 invalid pts, 0 dup pts,
  4 pts jumps / 4 missing frames; ISP 18171 frames, 3 source gaps, 30.3 fps;
  `pw_triggers=18158 pw_queued=18158 pw_nobuf=0 pw_nobuf_busy=0
  pw_nobuf_empty=0`; max wall gap 106.5 ms (Python/GStreamer harness timing).
  ISP VmRSS 64 MB (VmHWM 64.3 MB), 3 threads, no OOM, temp 48-59 C.

## Other gates verified same session

- Consumer disconnect/reconnect: 3 x 10 s consumer runs with an unclean
  SIGTERM-killed consumer after each; 302 buffers/run at 30.37 fps, 0 PTS
  jumps, provider kept running (marker seq 1221).
- Switching: rear_tele -> front_main -> rear_main -> front_main -> rear_tele ->
  rear_main, all 10-15 s at ~30 fps, 0 EBUSY, 0 source gaps.
- Audio: `pw-play` + monitor capture playback_rc=0, capture_peak=400.
- 0 failed units, no OOM, no camera/orphan processes, `owner.json` cleared.

## Architecture

`nuxel-isp` captures V4L2 RAW10 on the acquisition thread, runs the native
integer-LUT ISP, and copies finished NV12 frames into an 8-slot bounded SPSC
ring. The PipeWire data-loop process callback (`RT_PROCESS`, `DRIVER`,
`MAP_BUFFERS`) moves one frame per trigger into a dequeued `pw_buffer` and
queues it. `pw_stream_dequeue_buffer()` returning NULL/EBUSY is counted and
retried on the next trigger - never a blocking wait; no busy check is
bypassed, no reference count is forced, no buffer is reused while owned.
