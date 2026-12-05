# FLASH-HISTORY.md — PERF18B

| # | UTC | Action | Destination | Result |
|---|---|---|---|---|
| 0 | 2026-12-04T18:42Z | Baseline boot from TWRP → Nuxel (initial state was TWRP) | normal Nuxel | Outcome A (success) |
| 1 | 2026-12-04T18:49Z | Isolated first-light DECON DMA-BUF test (S3CFB_WIN_CONFIG) | n/a (no reboot) | PASS (ret=0, fault:0) |
| 2 | 2026-12-04T18:55Z | Isolated zero-copy present test (225 frames) | n/a (no reboot) | PASS (failed=0, fault:0) |

**Kernel candidates flashed:** 0 (no kernel change required).
**Failed normal boots:** 0.
**Partition writes:** 0 (none). DTB/DTBO untouched.
**Recovery actions:** none required (all tests were isolated, device returned to
known-good `nuxel-wl-fb` cleanly after each).
