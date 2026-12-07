# Nuxel Book Player

**A comprehensive, fast, privacy-friendly, native Linux audiobook player for
smartphones and desktops. No Android dependencies, no account, no telemetry,
no premium restrictions.**

Nuxel Book Player is a native GTK4 + libadwaita application built on GStreamer
and SQLite. It keeps one folder per audiobook (like Smart AudioBook Player),
saves an independent listening position for every book, and integrates with the
Linux audio stack, MPRIS2 media controls and hardware media keys. It is designed
to run on the Nuxel S10+ phone and on conventional Fedora, Debian, Ubuntu and
other Linux distributions, on x86_64 and aarch64.

## Highlights

- **Folder library** — every subdirectory with audio is an audiobook; disc and
  chapter folders are folded correctly, natural sorting keeps chapter 2 before
  chapter 10, `!Smart AudioBook Player Statistics` and similar folders are
  ignored, and your files are never renamed, moved or modified.
- **Reliable resume** — the exact file and timestamp are restored per book,
  across restarts, crashes and switching between several unfinished books.
- **Smart rewind** — automatically steps back a few seconds when you resume
  after a short pause, a phone call or a suspend, with configurable tiers.
- **Speed with pitch preservation** — 0.5x–3x via GStreamer `scaletempo`.
- **Audio enhancement** — multiband equalizer, volume boost behind a peak
  limiter, compression, mono/balance, optional noise filtering.
- **Audiobook features** — sleep timer with fade-out, unlimited bookmarks,
  characters, notes, chapters, playback history, listening statistics, queue and
  favorites.
- **Native integration** — MPRIS2 (`org.mpris.MediaPlayer2.NuxelBookPlayer`),
  background playback, media keys, output device selection, suspend/call handling.
- **Backup & portability** — versioned JSON backup/restore, per-book export and
  an Opus converter for smaller files.
- **Offline-first** — nothing is sent anywhere unless you explicitly ask.

## Screens

The interface is genuinely adaptive: on phones it is a single-column library
and full-screen player with large thumb controls; on desktops it is a
three-pane layout (navigation, library, now playing) with a persistent transport
bar. The Nuxel dark theme with a cyan accent is the default; light, AMOLED,
large-text, high-contrast and reduced-motion modes are available.

## Quick start

Fedora:

```sh
sudo dnf install ./nuxel-bookplayer-1.0.0-1.fc43.noarch.rpm
nuxel-bookplayer
```

Debian/Ubuntu:

```sh
sudo apt install ./nuxel-bookplayer_1.0.0_all.deb
nuxel-bookplayer
```

From source (any distro with the dependencies below):

```sh
make check
make install            # DESTDIR=/tmp/stage for packaging
```

On first start, choose one or more audiobook root folders. Each subdirectory is
treated as one audiobook.

## Requirements

Runtime: Python 3 (3.9+), PyGObject, GTK 4, libadwaita, GStreamer 1.x with the
`base`, `good` plugins (plus `bad`/`ugly`/`libav` for more formats), SQLite.

- Fedora: `python3-gobject gtk4 libadwaita gstreamer1 gstreamer1-plugins-base
  gstreamer1-plugins-good`
- Debian/Ubuntu: `python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1
  gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 gstreamer1.0-plugins-base
  gstreamer1.0-plugins-good`

There is no `gi.require_version` on a desktop-only library and no build-time
compilation: it is a pure-Python native application.

## Command line

```sh
nuxel-bookplayer --help
nuxel-bookplayer --version
nuxel-bookplayer --open "/path/to/audiobook"
nuxel-bookplayer --add-library "/path/to/Audiobooks"
nuxel-bookplayer --play | --pause | --resume
nuxel-bookplayer --seek-relative -10
nuxel-bookplayer --scan
nuxel-bookplayer --diagnostics
```

Commands sent to an already-running instance are forwarded to it; a second
player is never started.

## Where data lives

- `~/.config/nuxel-bookplayer/settings.json` — preferences
- `~/.local/share/nuxel-bookplayer/library.sqlite3` — library and listening data
- `~/.cache/nuxel-bookplayer/` — artwork and thumbnails

All follow the XDG base-directory specification. Nothing is ever written into
your audiobook folders. Uninstalling keeps your data; remove those directories
manually if you want to delete it.

## Documentation

[ARCHITECTURE.md](ARCHITECTURE.md) · [BUILD.md](BUILD.md) ·
[INSTALL.md](INSTALL.md) · [USER_GUIDE.md](USER_GUIDE.md) ·
[MIGRATION.md](MIGRATION.md) · [SECURITY.md](SECURITY.md) ·
[PERFORMANCE.md](PERFORMANCE.md) · [TESTING.md](TESTING.md) ·
[FEATURE_MATRIX.md](FEATURE_MATRIX.md) · [CHANGELOG.md](CHANGELOG.md) ·
[FINAL_REPORT.md](FINAL_REPORT.md) · [DEPLOY_NUXEL.md](DEPLOY_NUXEL.md)

## License

MIT. The application icon is provided by the owner and is used unmodified.
