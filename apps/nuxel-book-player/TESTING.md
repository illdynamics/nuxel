# Testing

## Automated tests

```sh
make check                     # unit tests + byte-compile
make test                      # verbose unit tests
```

The suite (`tests/`) covers, without any GUI or audio device:

- natural filename sorting (2 before 10, leading zeros, Unicode),
- clock/timestamp formatting and parsing (including > 24 h and SRT/LRC times),
- whole-book timeline resolution, cross-file relative seeking in both
  directions, clamping, embedded chapters → book offsets, chapter lookup,
- folder scanner rules: single-file books, disc and chapter folding, admin
  directories, hidden folders, exclusions, symlink loops, read-only folders,
  Unicode paths, author grouping, tag-based ordering, partial-file skipping,
- smart rewind tiers and the rapid-toggle guard,
- sleep-timer countdown, fade envelope, end-of-chapter condition,
- statistics summarisation and remaining-at-speed math.

Live device results (S10+, 2026-12-07): **41 unit tests pass** on Python 3.14.

## Device integration tests (run over USB SSH to the S10+)

Scripted, repeatable checks were executed on the device:

- **Library/index**: synthetic MP3/M4A books built with `ffmpeg`; books found,
  natural order kept, durations probed with GStreamer, incremental rescan.
- **Playback**: play → seek → EOS → seek+play re-arm; speed changes while
  playing; transition between three files; resume at a saved position after a
  fresh controller instance.
- **Controller**: whole-book seek, cross-file −60 s, next chapter, next file,
  pause and persisted checkpoint, restart same position.
- **GUI smoke**: instantiate the window in phone and desktop layouts and open
  every dialog (details, metadata, cover, bookmarks, characters, notes,
  chapters, history, statistics, queue, roots, migration, backup, conversion,
  casting, subtitles, diagnostics, about, shortcuts, sleep timer, speed, EQ,
  volume, output, toolbar, preferences) → 39/39 OK, 0 GTK criticals.
- **MPRIS**: `gdbus` against the live session bus: GetAll/Get properties,
  Pause → `Paused`, Seek, position advanced, Play → `Playing`, Metadata present.
- **CLI**: `--version`, second-instance forwarding (`--version`, `--pause` affect
  the running instance), `--diagnostics` JSON.
- **Packaging**: RPM built and installed with `dnf` (single package), desktop
  file validated, icon installed at all sizes; DEB built and structure-verified.

## Manual tests still required (not claimed as passed)

Touch interaction (long-press menus, slider drag on the 6.1" screen), lockscreen
media controls, Bluetooth/USB/3.5 mm route switching, incoming-call interruption
on a live call, suspend/resume, shake-to-extend sensor, DLNA renderer and
Chromecast, Flatpak runtime build, and an endurance soak. See
[FEATURE_MATRIX.md](FEATURE_MATRIX.md).

## Fixtures

Audio fixtures are synthetic tones generated locally with `ffmpeg`; no
copyrighted audiobooks are stored in the repository. Smart AudioBook Player
sidecar fixtures, if added later, must be documented in
`tests/doc_fixtures/SABP_FIXTURES.md` before a parser may be enabled.
