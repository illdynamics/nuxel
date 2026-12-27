# Final implementation report — Nuxel Book Player 1.0.0

Branch `feature/nuxel-book-player`, based on `main` at `cb633347` / merged main
`2ffd12f7` (`cs/hotspot-connectivity-stability`). Verified on the Samsung
Galaxy S10+ at `root@10.100.10.1:2022` (Fedora 43 aarch64, GTK 4.20.4,
libadwaita 1.8, GStreamer 1.26.11, Python 3.14).

## What was delivered

A complete native application in `apps/nuxel-book-player`:

- **Application foundation** — `Adw.Application`, theme and accent handling,
  settings store, CLI, single-instance forwarding, About/credits, identity
  (`org.nuxel.BookPlayer`, executable `nuxel-bookplayer`, v1.0.0) and the owner
  icon used unmodified (1254×1254 PNG, installed at 16–512 px).
- **Data layer** — versioned SQLite schema (WAL, FULL sync, foreign keys,
  migrations) for roots, exclusions, books, files, chapters, playback state,
  bookmarks, characters, notes, history, sessions, daily stats, queue, artwork
  and migration runs; repository with transactional APIs.
- **Library** — recursive folder scanner with all specified folding/pruning
  rules, natural sorting, tag-based ordering, author grouping, exclusions,
  symlink safety, read-only and removable storage handling; GStreamer probing;
  artwork discovery/cache/thumbnails; incremental rescans; relocation helper.
- **Engine** — independent GStreamer `playbin3` engine, full state machine,
  cross-file and whole-book seeking, chapter navigation, speed with pitch
  preservation (`scaletempo`), dynamic audio-sink DSP bin (EQ, compressor,
  limiter, amplification, balance, mono filters), gapless transitions, error
  mapping with actionable codec guidance. A subtle seek-after-DSP-rebuild dead
  lock was root-caused (the playbin-created sink bin was discarded and its ghost
  pad left inactive) and fixed by owning `audio-sink` with an activated ghost pad.
- **Controller** — per-book checkpoints, smart rewind tiers, sleep timer, session
  and statistics accounting, interruptions, queue continuation, A-B repeat.
- **UI** — adaptive phone/desktop shell, library pane (tabs, search, sort, grid/
  list, context menu, drag-and-drop), player pane (cover, seek modes, transport,
  quick toolbar, lock), 25+ functional dialogs, full preferences, statistics
  chart, subtitles, migration assistant, backup/restore, Opus converter, casting.
- **Integration** — MPRIS2 over the app's GDBus connection (rewritten after the
  dbus-python name/object lifetime bug was found), media keys, close-to-background,
  call/suspend/headphone watchers, output selector.
- **Packaging** — Makefile, desktop entry, AppStream, man page, Dutch catalog,
  Fedora RPM/SRPM, Debian DEB (dpkg-deb or pure-Python builder), Flatpak manifest,
  Nuxel package metadata, launcher registration and registry entries, CI workflow.
- **Documentation** — README, ARCHITECTURE, BUILD, INSTALL, USER_GUIDE,
  MIGRATION, SECURITY, PERFORMANCE, TESTING, FEATURE_MATRIX, CHANGELOG,
  DEPLOY_NUXEL and this report.

## Evidence collected on the device

- 41 unit tests pass (`python3 -m unittest discover -s tests`).
- Library/index test: synthetic MP3/M4A books, natural order kept, GStreamer
  durations, incremental rescan probes 0 files.
- Engine test: play → seek → EOS → seek+play re-arm → speed 1.5x/0.75x →
  rebuild → seek → pause, position valid throughout.
- Controller test: whole-book seek, cross-file −60 s, next chapter, next file,
  pause, persisted checkpoint; a fresh controller restored file 2 at the exact
  saved timestamp.
- GUI smoke: phone + desktop layouts and every dialog opened → 39/39 OK,
  0 GTK criticals, 0 markup warnings.
- MPRIS: `Playing` → Pause → `Paused` → Seek → Position advanced → Play →
  `Playing`; Metadata populated, verified with `gdbus`.
- CLI: `--version`, `--diagnostics`, second-instance forwarding (`--pause` paused
  the running player and MPRIS reported `Paused`).
- RPM built on-device and installed with `dnf` (single package, no upgrades);
  desktop file validates; icon installed; existing services (audio session,
  button manager, call watcher, Nuxel Amp) untouched.
- DEB built on-device with the pure-Python builder and structure-verified.

## Not verified (honest status)

Interaction-dependent and hardware-dependent features are **NOT TESTED** or
**BLOCKED** in [FEATURE_MATRIX.md](FEATURE_MATRIX.md): touch gestures, live call
interruption, suspend/resume, Bluetooth and wired route switching, lockscreen
controls, shake sensor, DLNA/Chromecast/AirPlay, Flatpak runtime build, screen-off
battery/endurance, and automatic Smart AudioBook Player sidecar decoding (no
verified fixture — manual migration is provided instead).

## Deviations and decisions

- **Language**: PyGObject (Python) instead of Rust, because the Nuxel phone has
  the full GTK4/libadwaita/GStreamer GI stack but no Rust toolchain, matching the
  existing native Nuxel applications. All hot paths run in C libraries.
- **MPRIS**: implemented with GDBus (GLib) rather than dbus-python to avoid the
  proxy-pool lifetime bug found during testing.
- **Flatpak**: manifest provided and validated as JSON; the build is BLOCKED on
  the device because `flatpak-builder` and the GNOME SDK are not installed and
  installing a full SDK is outside this app's scope.
- **Screenshots**: the compositor build on the device does not deliver
  screencopy frames, so UI verification is structural/live rather than visual.

## Sign-off

Core acceptance criteria listed in section 45 are met for the items marked PASS
in FEATURE_MATRIX.md; no BLOCKED/NOT TESTED item is reported as PASS. The branch
is ready for review via pull request; no release tag was created from this
branch by this run.

---

## 1.0.1 live audio and stability qualification (2026-12-07)

Feature branch `cs/bookplayer-live-audio-finalization`, PR #110. Device:
Samsung Galaxy S10+ running Nuxel (Fedora 43 aarch64, kernel 4.14.253,
GTK 4.20.4, libadwaita 1.8, GStreamer 1.26.x, Python 3.14). The concurrent
WebKitGTK build (`/work/perf18s`, `ninja -j2`) stayed alive throughout; no
reboot, no service restarts while it compiled.

### Root causes fixed in 1.0.1

1. **No audio stream at all.** GStreamer had no native PipeWire sink
   (`pipewiresink` missing) and `pulsesink` produced no PipeWire node on this
   image, while the UI "Playing" timer advanced. Fixed by shipping the
   `pipewiresink` path (dependency `pipewire-gstreamer`, 73 KiB), preferring it,
   and initialising GStreamer before any element is created.
2. **UI/DBus freeze during chapter changes.** `load()` issued
   `set_state(READY)` while a live `pipewiresink` was still inside the bin;
   PipeWire's thread-loop lock then blocked every thread (GTK main loop
   included). Fixed by bringing the pipeline to NULL before switching URI/sink
   and attaching the DSP bin once per load.
3. **Process-wide sink wedges.** If a PipeWire sink wedges anyway, the engine
   requests a clean restart and the installed supervisor
   (`/usr/libexec/nuxel/nuxel-bookplayer-supervise`) resumes the player with
   playbin's own sink so the owner always gets audio.
4. **CLI forwarding silently lost.** Forwarded command lines reached the
   primary instance as empty arguments and the handler printed format strings
   as literals. Fixed with a revision-ordered pending-command queue and
   `command_line.print_literal("%s\n", ...)`.
5. **Rescan safety.** Cancelled/partially failed scans no longer mark books
   missing; changed files are re-probed; embedded chapters and resolved covers
   survive partial rescans; one bad book cannot abort a scan.
6. **Interruptions.** Call/suspend/output changes are tracked as a set (resume
   only after the last ends); a manual pause cancels automatic resume;
   telephony uses `nl.nuxel.Radio1` (`GetCalls` / `CallStateChanged`).
7. **GTK criticals.** A duplicated phone shell re-appended parented widgets
   (`gtk_box_append` assertion) and a redundant
   `gtk-application-prefer-dark-theme` assignment was removed.

### Verified on the device

| Check | Result |
|---|---|
| 96 unit/regression tests | PASS (4 engine tests skip off-device) |
| `make dist` + on-device `rpmbuild` (1.0.1-1.fc43) | PASS |
| `dnf reinstall`, `rpm -V` clean, installed sources == archive (41 files) | PASS |
| First open of never-indexed book, indexed book, spaces/apostrophes | PASS |
| Library scan of the intact `No Place to Hide` book (7 chapters, 9.8 h) | PASS |
| MPRIS play/pause/seek (absolute & relative)/rate | PASS |
| Checkpoint across chapter and app restart (file 2 @ 792.5 s) | PASS |
| App stream → `S10+ speaker (RDMA1, 48 kHz)`, unmuted, 80 % | PASS (software route) |
| Home drawer/registry entry (`org.nuxel.BookPlayer`) + original icon | PASS |
| EQ, compressor, mono/pan, band filters, boost/limiter building & playing | PASS |

BLOCKED / NOT TESTED: audible confirmation through the physical speaker (owner),
wired/USB-C/Bluetooth routes, real call interruption, suspend, touch gestures,
screenshots (compositor produces no screencopy frames).

The audiobook archive `/home/nuxel/Audiobooks.tar` is truncated (~31 MB of the
final book missing). The six chapters of the target book are complete and were
extracted individually; remaining books are incomplete and were not imported.

### 1.0.1 follow-up: real-library audio root causes

- **Pulse path unusable on this image.** `pipewire-pulse` logs
  `socket ... is in use` / `Address already in use`, and a `pulsesink` client
  hangs in its message callback (`pw_thread_loop_lock`, GDB-confirmed). The
  engine now uses GStreamer's native `pipewiresink` (plugin
  `pipewire-gstreamer`, 73 KiB, no service restart).
- **Bus handling caused the lock inversion.** Handling GStreamer bus messages on
  the GTK main loop (signal-watch or idle poll) made GStreamer send events to
  the sink from that thread, which then blocked on the sink's own thread-loop
  lock. Bus messages now run on a dedicated worker thread; UI callbacks are
  marshalled with `GLib.idle_add`.
- **Implausible clock steps.** The sink clock can jump by minutes; the
  controller ignores position steps larger than 3 s (seeks set positions
  explicitly), so checkpoints cannot run away.
- **Supervisor bugs fixed:** the `exec 9>>file` form re-executed the script
  (endless restart loop), and the private PID namespace broke PipeWire/PTY
  clients. The supervisor now uses a flock-only lock and runs the player as
  `nuxel`.
- **Verified live:** `--open` via the GApplication answers immediately, MPRIS
  `Playing`, pause holds position across 3 s, +60 s seek lands exactly, app
  stream linked to `S10+ speaker (RDMA1, 48 kHz)`, checkpoint matches MPRIS.
  A 30-minute endurance run is recorded in `docs/media-player-finalization/`.
