# Mission 22 performance benchmarks

Status: partial physical RAW qualification. The mode-level record is
`mission22b-physical-acceptance.md` §10–11 and the 61-row delta ledger is
`mission22b-r5-delta-ledger.md`. RAW sensor cadence is not a GPU, PipeWire,
application, preview, or recording result.

| Sensor / mode | Test | Measured source cadence | Gaps / errors | Evidence |
| --- | --- | ---: | --- | --- |
| 2L4-A01 4032×2268 | R4 600 s, 4 buffers, 36,004 frames | 60.04 fps | 7 steady sequence gaps, 8 driver drops; zero fatal/receiver/DMA errors | physical acceptance §10.11 |
| 3P9-A13 1152×864 | R5 60.025 s, 8 buffers, 6,720 frames | 111.95 fps | zero gaps/timeouts/bad/errored buffers | physical acceptance §11 |
| 4HA-A06 768×576 | R5 59.933 s, 8 buffers, 7,200 frames | 120.13 fps | zero gaps/timeouts/bad/errored buffers | physical acceptance §11 |
| 3J1-A20 3968×2232 | R5 59.936 s, MODE_SELECT=18, 8 buffers, 3,600 frames | 60.06 fps | zero gaps/timeouts/bad/errored buffers | physical acceptance §11 |

The R5 ultrawide A13 comparison used identical mode and 6,720 frame target:
four buffers yielded five steady gaps; eight buffers yielded zero. R4 front
auxiliary A06 and front main A20 also had starvation gaps with four buffers;
their R5 eight-buffer runs were clean. This identifies inadequate queue depth
for the lightweight capture consumer in those runs. The production ISP source
currently requests 12 V4L2 buffers (`nuxel-isp.c` `NBUF`); that pipeline still
needs its own matched high-resolution/high-FPS measurement.

R5 rear-main eight-buffer 600 s rerun is in progress at the §11 partial
checkpoint, with a durable device log at
`/root/m22b-r5-private-evidence/2l4-a01-600s.log`.

No matched RAW→GPU→PipeWire→DMA-BUF/MemFd→application→display→software encode
profile has yet been measured for the new modes. Latency, unique frames per
stage, CPU/GPU usage, copies, buffer lifetime and software recording limits
remain open. Historical M21 results apply only to their original configuration.
No 4K60 recording or universal zero-copy claim is made.
