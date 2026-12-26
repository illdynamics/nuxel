# Mission 22 sensor timing and bandwidth

| Sensor mode | Source | Pixel clock / line / frame | Calculated FPS | MIPI | RAW16 DMA bytes/frame | Three buffers |
| --- | --- | --- | ---: | --- | ---: | ---: |
| 2L4 4032×2268 candidate | `fimc-is-cis-2l4-setA.h` mode 1; `fimc-is-device-module-2l4.c` config 1 | 4,321,776,000 / 14,880 / 4,836 (vendor PLL is 1,080,444,000 and native driver scales line count by 4) | 60.06 | 4 × 2177.5 Mbit/s | 18,289,152 | 54,867,456 |
| 2L4 2016×1512 existing | setA mode 5 | 4,321,776,000 / 5,696 / 25,280 | 30.02 | 4 × 1352 Mbit/s | 6,096,384 | 18,289,152 |
| 3P9 2304×1728 existing | setA mode 10 | 559,619,048 / 5,088 / 1,832 | 60.04 | 4 × 2054 Mbit/s | 7,962,624 | 23,887,872 |

The 2L4 60 stream requires about 1.10 GB/s of unpacked RAW16 DMA bandwidth. Four-lane RAW10 payload is about 5.49 Gbit/s, below the source lane aggregate of 8.71 Gbit/s; this arithmetic does not establish receiver or memory stability. Existing CMA is 256 MiB configured with 352 MiB observed total in prior mission evidence. No global memory or clock increase is part of this candidate. 3840×2160 is a possible crop of the 4032×2268 sensor stream, not a separately evidenced native setfile or qualified recording mode.

| Additional candidate | Source clock / line / frame | Expected FPS | Three RAW16 buffers | Receiver tail |
| --- | --- | ---: | ---: | --- |
| 3P9 4608×3456 | 559,619,048 / 5,088 / 3,666 | 30.00 | 95,551,488 bytes | VC_ONLY/PD_NONE |
| 3M3 4032×3024 | 481,000,000 / 4,712 / 3,400 | 30.02 | 73,156,608 bytes | VC1 128×736 |
| 3J1 3648×2736 | 807,720,000 / 9,384 / 2,864 | 30.05 | 59,885,568 bytes | VC1 3648×684 |
| 4HA 768×576 | 278,200,000 / 3,688 / 628 | 120.12 | 2,654,208 bytes | VC_ONLY/PD_NONE |

These are geometry and source timing estimates. No new mode has physical sustained-cadence or allocation evidence.
