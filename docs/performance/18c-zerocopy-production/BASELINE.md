# BASELINE (PERF18C) — CPU bridge, captured live

Measured on the physical S10+ over SSH (root@10.11.12.99).

| Metric | Value |
|--------|-------|
| Kernel | `4.14.253-gf7194c1d15ed-dirty` |
| Boot ID | `1f70f99e-b6a8-4cdb-82ae-7cf3086637c5` |
| Presentation backend | `nuxel-wl-fb` (CPU SHM bridge), PID 6584 |
| Compositor | phoc 0.54.0 (wlroots 0.19.3, Mali-G76/Panfrost), PID 6177 |
| Logical resolution | 720x1520 (scale 2) |
| Physical panel | 1440x3040 AMOLED (fb0 virtual_size 1440x6080) |
| FPS target | 20 (`NUXEL_TARGET_FPS=20`) |
| Boot time | 27.841 s (kernel 4.650 s + userspace 23.190 s) |
| Failed units | 0 |
| wl-fb CPU | ~2.2% (screen-off idle) |
| phoc CPU | ~3.7% (screen-off idle) |
| WebKitWebProcess CPU | ~11.4% |
| Load average | 12.48 / 6.95 / 2.87 (post-boot settle) |
| MemTotal / MemAvailable | 7.60 GB / 5.92 GB |
| wl-fb PSS/RSS | 6.6 MB PSS / 10.4 MB RSS |
| phoc PSS/RSS | 43.5 MB PSS / 81.8 MB RSS |
| fd counts | wl-fb 6, phoc 65 |
| GPU memory | ~42 MB total; WebKit ~39.6 MB (92%), phoc ~2.8 MB |
| CPU freqs (idle) | little 1950 MHz x4, big 507/520 MHz x4 |
| Thermal | 32-41 °C |
| Battery | Full 100% (charging via USB) |

## Key baseline observations

- Presenter and compositor CPU are already modest; the bottleneck for a
  CPU-copy-free path is GPU memory, not CPU.
- GPU memory is dominated by the Home PWA (WebKit), leaving almost no headroom
  for the LINEAR udmabuf DMA-BUF import that a zero-copy path requires.
- Boot time ~27.8-29 s is the ButterSmooth baseline to preserve.
