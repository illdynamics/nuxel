# Changelog

## 1.0.4 — 2026-12-08

### Fixed: "plays but is silent" (live S10+)
- The output limiter used `audiodynamic` mode=1 (soft-knee), which outputs
  **digital silence** on this GStreamer 1.26 image. Every book reported PLAYING
  with an advancing position while the speaker got nothing. Now uses the
  verified compressor settings (mode 0, ratio 4, threshold 0.30), which pass
  narration bit-identically to the unlimited stream (measured: speaker monitor
  peak 4094-4095 sustained vs 0 before).
- Render `pipewiresink` unsynchronised: the RDMA1 sink exposes no usable
  playback clock until warm, and a synced sink starved silently at start.
- Verified live: Book Player audible, pause -> silence, resume -> audible.

### Fixed: launch hang / no window
- The single-instance control D-Bus name is now acquired **before**
  `GApplication.run()`. Previously `startup()` pre-registered an application
  whose loop was not running, so `run()` saw "already started" and returned
  without ever activating (no window). Repeated launcher taps now present the
  existing window; a relayed command is marshalled onto the main loop.
- Removed manual `set_parent()` on `Gtk.PopoverMenu`s: on GTK 4.20 that raises
  `gtk_widget_set_parent` criticals plus "Child name 'phone' not found in
  GtkStack", which aborted layout passes during construction.

### Mobile-first player
- Compact single-line chapter overview; chapter navigation inside the metadata
  block; a compact book-summary row (percent, remaining book time, seek mode,
  speed); slim 28 dp seek-mode strip.
- One pinned, touch-sized transport dock (previous chapter, rewind, 64 dp
  play/pause, fast-forward, next chapter) that never scrolls off screen.
- Cover height derived from the real width (max 252 dp) so the transport, seek
  bar and speed/sleep/bookmark access all fit a 360x760 viewport without
  scrolling; landscape moves the cover beside the metadata.
- Library "view" mode is no longer overwritten with layout names.

### Tests
- 130 headless tests pass on the device (aarch64/Python 3.14/PyGObject),
  including new `tests/test_media_root_causes.py` (silent limiter, sink naming,
  popover parenting, primary-name-before-run, forwarded-command marshalling,
  pinned transport, touch sizes, library view regression).


## 1.0.3 — 2026-12-07

### Lockscreen / stream identity
- Name the PipeWire output stream `Nuxel Book Player` (matching the Amp's
  `Nuxel Amp` stream) so lockscreen media widgets and PipeWire clients can
  deterministically identify and prioritize the audiobook stream alongside the
  music player.

### Audio reliability (live S10+)
- Replace playbin3 (with a DSP `audio-sink`/`audio-filter` override) with an
  explicit `uridecodebin -> DSP -> pipewiresink` pipeline. playbin3 + any
  override stalls at PAUSED with PLAYING forever pending on GStreamer 1.26.11,
  which was the launch "hang" and the silent-playback root cause.
- Issue all blocking GStreamer state changes, loads and seeks from a worker
  thread so the GTK main loop never blocks on PipeWire's thread loop.
- Track position from monotonic time (`base + rate * elapsed`) because
  `pipewiresink` does not provide a clock: GStreamer `query_position` stays 0
  while `query_duration` succeeds.
- Remove the redundant bus signal-watch that raced with the timed_pop worker.

## 1.0.2 — 2026-12-07

Media-stabilization release: launch reliability, mobile-first layout and
standards-correct lockscreen (MPRIS) control.

### Startup and activation
- A second launcher tap (or `org.freedesktop.Application.Activate`) now
  presents the running window again. `HANDLES_COMMAND_LINE` kept GIO from
  activating the primary instance, so a hidden/backgrounded player appeared
  "hung" and a stale visible window could not be raised.
- Window creation and the first paint no longer depend on the session bus,
  MPRIS export, D-Bus interrupt watchers or playback restoration: all of those
  run from idle callbacks after the window is on screen.
- A corrupt/blocking saved playback checkpoint can no longer delay startup;
  restoration runs deferred and failures only show a toast.
- A session-build failure or a window that never maps now shows a visible
  error dialog instead of a silent blank launch (6 s watchdog).
- The toplevel reports the `org.nuxel.BookPlayer` WM class so the launcher and
  compositor can always find and raise it.

### Mobile layout
- Phone header is now a compact Library / Player switch instead of a
  back-arrow + title layout; all four library tabs and the search field fit
  320–412 dp without horizontal overflow.
- Player: transport bar is pinned below the scrolling content so play/pause
  and skip buttons are always visible; cover height adapts to the real viewport
  (never a fixed size that pushes controls off-screen).
- New quick-action row (speed, sleep timer, add bookmark, chapters, bookmarks)
  with 44+ dp touch targets and a whole-book progress footer showing the
  remaining audiobook duration.
- Portrait and landscape phone layouts (`nbp-portrait`/`nbp-landscape`);
  long titles/author wrap and are capped to a few lines.

### Lockscreen / MPRIS
- MPRIS `Position`, `mpris:length`, `Seeked` and `SetPosition` now describe
  the current chapter track (the item being played) instead of the whole book.
- `PropertiesChanged` is emitted only for real changes and no longer includes
  the dead `Position` property; `Seeked` is emitted after user seeks.
- Chapter title is part of the metadata (album suffix + comment) with artwork.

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
