# Architecture

Nuxel Book Player is a native GTK4/libadwaita application written in Python
(PyGObject) on top of GStreamer 1.x and SQLite. The same code base runs on the
Nuxel S10+ phone (aarch64, Fedora 43 userspace, GTK 4.20, libadwaita 1.8,
GStreamer 1.26) and on conventional desktops.

## Why Python/PyGObject

Nuxel's existing native applications (Nuxel Amp, Performance Center) are
PyGObject/GTK4 applications. The phone ships Python 3, GTK4, libadwaita and
GStreamer GI bindings but no Rust toolchain, so a Rust implementation would
either need a large new build chain on the device or ship pre-built binaries for
its architecture. PyGObject keeps one reviewed source tree for phone and
desktop, needs no compilation step, and gives direct access to GStreamer,
GIO/DBus, MPRIS and the GTK4 scene graph. Performance-sensitive work is done
inside GStreamer (C) and SQLite (C), not in Python loops.

## Layers

```
 nuxel_bookplayer/
 ├── cli.py            argument parsing, --diagnostics (no GTK needed)
 ├── application.py    Adw.Application, session build, theme, MPRIS, interruptions
 ├── settings.py       typed defaults + JSON persistence (XDG config)
 ├── db.py             versioned SQLite schema, migrations, transactions
 ├── repository.py     entity CRUD, progress, bookmarks, statistics, bundles
 ├── scanner.py        folder discovery, folding rules, natural sort (pure)
 ├── library.py        scan/index pipeline, incremental probing, artwork resolution
 ├── metadata.py       GStreamer tag/duration/chapter probing, local artwork
 ├── artwork.py        validated image cache, thumbnails, default placeholder
 ├── timeline.py       whole-book timeline, cross-file seeking, chapters (pure)
 ├── engine.py         GStreamer playbin3 engine + dynamic audio-sink DSP bin
 ├── controller.py     book playback, checkpoints, smart rewind, sessions, sleep
 ├── smartrewind.py    pause-tier policy (pure)
 ├── sleeptimer.py    sleep timer math + fade envelope (pure)
 ├── stats.py          statistics math (pure)
 ├── subtitles.py      SRT/VTT/LRC/plain parser and matcher (pure)
 ├── migration.py      Smart AudioBook Player sidecar analysis + manual import
 ├── backup.py         versioned JSON backup/restore
 ├── converter.py      background Opus conversion (GStreamer/ffmpeg)
 ├── casting.py        DLNA/UPnP discovery + token-scoped range HTTP server
 ├── mpris.py          MPRIS2 exports over the app's GDBus connection
 ├── interruptions.py  call/suspend/headphone watchers
 └── ui/               GTK4 widgets, panes, dialogs, preferences
```

Pure modules (scanner, timeline, smartrewind, sleeptimer, stats, subtitles,
util) have no GUI or GStreamer dependency and are covered by fast unit tests.

## Playback data flow

1. `LibraryService.scan()` walks each root, groups files into books
   (`scanner.discover`), probes changed files with the GStreamer Discoverer, and
   writes books/files/chapters/artwork through `Repository` in transactions.
2. `PlaybackController.open_book()` loads the book, its files and chapters, and
   restores the saved `playback_state` (file index + position).
3. `PlaybackEngine.load()` points the `playbin3` element at the file. The
   `audio-sink` is a bin `audioconvert ! <active DSP> ! <sink>`; disabled filters
   are not instantiated.
4. The controller receives positions from the engine's 250 ms tick, converts
   them into whole-book time, drives the UI, and checkpoints to SQLite every
   configured interval, on pause, chapter/file change, interruption and
   shutdown.
5. Cross-file and whole-book seeks resolve in `timeline` and either seek within
   the current file or transition to another file with an initial position.

## Threading model

- The GTK main thread owns all widgets.
- Library scanning/probing runs in a worker thread; results are applied to the
  database there and the UI is refreshed on the main thread (SQLite uses WAL and
  a per-call lock).
- Opus conversion runs in a worker thread with GLib idle progress callbacks.
- Interruption watchers are low-frequency polling threads (calls every 3 s,
  pactl subscribe for sinks, logind D-Bus for suspend).

## Persistence guarantees

- WAL journal + `synchronous=FULL`; every multi-row change uses `BEGIN IMMEDIATE`.
- Progress upserts are single-row and only happen from confirmed engine
  positions; a `LOADING` state never writes zero over a valid position.
- The database schema is versioned (`PRAGMA user_version`) and migrations run
  inside a transaction.
- Stable book identity is a UUID; folder path is kept for relocation and a
  future fingerprint pass. Whole audio files are never hashed.

## System integration

- MPRIS2 is exported on the application's session connection (one lifetime,
  one owner), advertising `org.mpris.MediaPlayer2.NuxelBookPlayer`.
- The user configuration is never modified; no system-wide services, daemons,
  kernel features or audio routing changes are required or performed.
