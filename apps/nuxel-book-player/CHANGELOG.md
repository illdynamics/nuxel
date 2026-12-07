# Changelog

## 1.0.1 — 2026-12-07

Bug-fix release focused on first-open reliability, rescan safety and
interruption correctness. Version synchronized across packaging, source,
metadata, CI and documentation. The application icon is unchanged.

### Library & scanning
- First open of a never-indexed audiobook now reliably indexes and starts
  playback; a book already indexed is opened directly without rescanning.
- Opening folders with spaces, apostrophes and Unicode names, libraries with
  several books and multiple roots registered together are covered by tests.
- A second scan request during an active scan is coalesced; a scan started
  while one is running reports `busy` instead of corrupting state.
- A cancelled scan, an inaccessible root or a partially failed scan never marks
  existing books missing; missing is only reconciled after every enabled root
  was scanned to completion.
- One failing audiobook no longer aborts the whole scan; failures are reported.
- Files whose size or modification time changed are re-probed (updated
  duration/tags); unchanged files are not re-probed.
- Embedded/TOC chapters and the resolved cover survive partial rescans; the
  one-chapter-per-file fallback never replaces richer chapter data.
- Artwork is resolved once instead of reopening the first audio files on every
  scan.

### Playback & interruptions
- Overlapping interruptions (call, suspend, audio-output change) are tracked as
  a set: playback resumes only after the last one ends.
- A manual pause during an interruption cancels the automatic resume.
- Telephony interruption now uses Nuxel's real service `nl.nuxel.Radio1`
  (`GetCalls` + `CallStateChanged`) on the Nuxel system bus instead of guessing
  from ModemManager/oFono; suspend and sink changes share the same bus handling.
- Headphone removal pauses playback through the existing sink watcher.

### Command line
- Non-finite or out-of-range numeric parameters (`--seek-relative`,
  `--seek-absolute`, `--set-speed`) are rejected with a clear usage error.
- Repeated/forwarded commands keep their order; playback commands never resume
  a previously selected book when a new path is opened.
- A failing command action is logged and does not terminate the running app.

### Packaging & launcher
- Launcher registration helper publishes the original logo into the Home asset
  tree, writes the runtime registry copy when present, and never touches other
  apps.
- New regression tests for library scanning, CLI validation/targeting,
  interruptions and playback policy.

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
