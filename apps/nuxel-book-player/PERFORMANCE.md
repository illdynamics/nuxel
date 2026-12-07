# Performance

Measured on the Samsung Galaxy S10+ (Exynos 9820, 8 cores), Fedora 43 aarch64
userspace, GTK 4.20.4, libadwaita 1.8, GStreamer 1.26.11, with synthetic
audiobooks generated on device (`ffmpeg`, tones). Only measured numbers are
listed; unmeasured items are marked as not measured.

## Measured

| Metric | Result | How |
|--------|--------|-----|
| Library scan (3 books / 12 files, first run incl. GStreamer probe) | ~0.38–0.45 s | `LibraryService.scan()` timing in device test |
| Incremental rescan (no changes) | probes 0 files, updates in place | second scan report |
| Window build + all 39 dialog/layout smoke checks | completes in < 6 s including app launch | GUI smoke run |
| Seek after DSP rebuild / speed change | immediate, position query valid | engine device test |
| Cross-file transition + resume | < 0.3 s to Playing (pre-roll) | controller device test |
| MPRIS round-trips (status/pause/seek/position/metadata) | all answered well under 1 s | gdbus device test |
| Database integrity | `ok` | `PRAGMA integrity_check` |
| Engine CPU while playing a 10-min file | ~9.4 % of one core | interval /proc stat, engine only |
| Engine CPU while paused | ~0.9 % of one core | interval /proc stat, engine only |
| Engine RSS (GStreamer + Python) | ~41 MB | /proc VmRSS |
| Full app load-to-playing (single file) | ~323 ms | timestamped device run |
| Full app CPU while playing | ~14 % of one core | interval /proc stat |
| Full app CPU while paused | ~1.5 % of one core | interval /proc stat |
| Full app RSS (idle → playing) | ~187 MB idle, ~225 MB playing | /proc VmRSS |

Note: the full-app RSS is dominated by the GTK/GDK/Adwaita Python stack on this
device; the compositor’s GPU fallback emits EGL warnings in the automated test
environment, so these are conservative figures. The engine alone is ~41 MB.

## Design measures for low-power devices

- Scanning and probing run off the GTK main thread.
- Only files whose duration is unknown/changed are probed; unchanged files are
  not re-read.
- Audio is streamed by GStreamer; no audiobook is decoded into memory.
- Library lists render rows lazily via `Gtk.ListBox`/`FlowBox`; covers are
  thumbnail-cached (96–768 px) rather than decoded at full resolution.
- Disabled DSP filters are never instantiated, so idle CPU stays at the cost of
  the codec plus the volume stage only.
- The position tick is 250 ms and pauses with playback; there is no database
  polling.
- Progress is checkpointed at a configurable interval (default 10 s) and on
  events, not on every tick.

## Not measured in this report

Idle CPU before/after a screen-off soak, resident memory over multi-hour
playback, battery drain during screen-off listening, sustained 60 FPS frame
timing under the compositor, and startup cold/warm timing with the owner's real
library. These require the physical phone in interactive use and a real
collection; see FEATURE_MATRIX.md for their status (`NOT TESTED`).
