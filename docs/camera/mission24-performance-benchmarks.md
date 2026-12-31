# Mission 24 — Performance Benchmarks (offline state)

## Host-synthetic evidence (real, offline)

- Capability model encodes exact source-backed timing per mode: pixel_rate,
  link_freq, line_length, frame_length, native_sensor_fps. Owner-pinned rear
  ultrawide 3P9-A10: 2304×1728, **native readout 60.04 fps** (pixel-rate math),
  processed/preview output 60 fps — the distinction is preserved in every field.
- Transactional switching latency orchestration is deterministic under fault
  injection (32 tests); no wall-clock claims are made from mocked hardware.
- Software recording path: VP8+Opus native host encode verified structurally;
  genuine frame progression/timestamp checks run through the bridge suite.

## Pending M24B physical measurements (NOT claimed offline)

- Throughput: DMA-BUF → GPU vs CPU fallback per sensor/mode (M21 acceleration
  paths preserved, not replaced).
- Real FPS under load per mode incl. gated rows after arming.
- Recording endurance and thermal behaviour (no safeguard bypass attempted).
- Max-still capture→preview restoration cycle timing (10 cycles/sensor).
- S5K4HA optical FOV measurements (M23 owns physical optics).

Universal zero-copy is NOT claimed: known copy boundaries remain documented in
`mission21-buffer-copy-ledger.md`; software codec paths and unsupported app
interfaces are not zero-copy.
