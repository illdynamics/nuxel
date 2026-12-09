# PERF18W — ButterSmooth Endurance (v0.9.42-beta)

Status: **NOT RUN this session** (recorded as pending, not fabricated).

The one-hour representative endurance run and the frame-time percentile
measurements (P50/P95/P99, missed-frame deadlines, longest stalls, GPU/CPU
frequency, RSS/PSS and DMA-BUF/FD growth) remain to be executed against the
final deployed generation. They are required before the release acceptance gate
and are tracked as owner/physical-gated work.

The prior "extremely smooth for a few seconds, then sluggish" symptom is still
treated as OPEN until sustained measurements prove otherwise.

## What is measured to date (Level 4 Home, live)

- runtime_graphics_level 4; zero SHM; cpu_readbacks 0; buffer_releases 8144;
  import_failures 0; 8129 DMA-BUF commits over the current boot.
- No evidence of DMA-BUF descriptor leak in the Home compositor path (bounded
  buffer_releases tracked per imported buffer).

## What remains

- 1h endurance: repeated drawer open/close, continuous scroll, app launch/switch,
  browser navigation, WebKit animation, Flatpak interaction, video playback,
  background apps, lock/wake, display suspend/resume.
- Before/after frame-time capture with counter deltas (not stale cumulative files).
- Buffer/FD/DMA-BUF growth stability check over the one-hour window.
