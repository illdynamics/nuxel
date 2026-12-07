# Changelog

## 1.0.0 — 2026-12-07

First production release.

### Library
- Folder-based audiobook library with multiple roots, recursive scanning,
  single-file and multi-file books, disc/chapter folder folding, author grouping,
  natural numeric sorting, disc/track metadata ordering, Unicode paths,
  symlink-loop prevention, exclusion rules, hidden-directory option, removable
  and read-only storage, drag-and-drop importing.
- Smart AudioBook Player layouts recognised; administrative and statistics
  directories ignored. Files are never renamed, moved or modified.
- Incremental GStreamer-based metadata probing and cached thumbnails.

### Playback
- Independent GStreamer `playbin3` engine with a proper state machine and a
  dynamic audio-sink DSP bin (scaletempo, equalizer, compressor, limiter,
  amplification, balance, mono). Disabled filters are not instantiated.
- Whole-book timeline, cross-file and whole-book seeking, chapter navigation,
  file transitions, EOS re-arm, gapless transitions, A-B repeat.
- Speed 0.5x–3x with pitch preservation; remaining time adjusted for speed.
- Per-book progress with periodic/event checkpoints, restart and crash-safe
  database, exact resume across books and restarts.
- Smart automatic rewind tiers, sleep timer with fade and end-of-chapter/file/
  book conditions, telephone/suspend/headphone interruption handling.

### Audiobook tools
- Unlimited bookmarks, characters with spoiler control, notes, manual chapters,
  playback history with undo, listening statistics with charts and CSV/JSON
  export, queue and favorites, metadata and cover editing (database only),
  subtitles/transcripts, backup/restore, Opus conversion.

### Integration & packaging
- MPRIS2 (`org.mpris.MediaPlayer2.NuxelBookPlayer`), media keys, background
  playback, output device selection, CLI with single-instance forwarding.
- Adaptive phone/desktop UI in the Nuxel dark/cyan theme with light, AMOLED,
  large-text, high-contrast and reduced-motion options.
- Fedora RPM + SRPM, Debian package, Flatpak manifest, Nuxel launcher entry and
  registration helper, desktop entry, AppStream metadata, man page, Dutch
  translation and documentation.

## 0.1.0 — 2026-12-06 (development candidate, superseded)
- Early PyGObject sketch: scanning, SQLite progress, basic player and MPRIS.
  Replaced by the 1.0.0 implementation.
