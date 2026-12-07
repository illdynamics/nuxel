# User guide

## Library

On first start you choose one or more **root folders**. Each subdirectory that
contains audio becomes one audiobook. These layouts are all recognised:

```text
Audiobooks/
├── No Place to Hide - Glenn Greenwald/Chapter 01.mp3 … cover.jpg
├── Phil Lapsley - Exploding the Phone/Exploding the Phone.mp3
├── Steven Levy - Hackers/Disc 1/… Disc 2/…
├── BBC Radio/Episode 01.mp3, Episode 02.mp3
└── !Smart AudioBook Player Statistics/…       ← never shown as a book
```

- Chapters sort naturally (2 before 10) and disc/track tags are honoured.
- Author grouping (Root/Author/Book) can be enabled in Preferences and per root.
- When an audiobook file's folder is removed or the storage is unplugged the
  book is marked missing, not lost; reconnect the storage and refresh.

Toolbar actions: search, sort, add folder, refresh, list/grid toggle, overflow
menu. Tabs: **All, New, Started, Finished** (plus Favorites, Queue, Missing and
Recently played in the sidebar). Right-click or long-press a book for play,
details, mark as new/started/finished, reset progress, favorites, queue,
bookmarks, characters, statistics, cover, metadata, open folder and removal
(files are never deleted).

Drag folders or audio files onto the window to import them.

## Player

- Large cover with an optional play overlay; tap to play/pause (configurable).
- Chapter title in the middle; previous/next chapter on either side, tap to open
  the chapter list.
- Seek bar with chapter / file / whole-book modes and elapsed/remaining labels.
- Transport: **−60 s, −10 s, play/pause, +10 s, +60 s** (all intervals
  configurable). Seeking crosses file boundaries correctly.
- Quick toolbar (sleep, speed, bookmarks, chapters, EQ, characters and more;
  configurable): sleep timer, volume boost, equalizer, speed, characters,
  bookmarks, control lock, repeat, chapter list, output.
- Overflow menu: details, metadata, cover, notes, subtitles, output device,
  bookmark here, toolbar configuration, control lock.
- **Control lock** disables seeking and chapter changes (play/pause stays
  available). Hold “Hold to unlock” to release it.

### Speed

0.5x–3x with pitch preservation (scaletempo), fine adjust and pitch offset. The
remaining listening time is shown adjusted for speed (6 h left at 1.5x ≈ 4 h).

### Smart rewind

When you resume after a pause the app steps back according to how long you
paused (defaults: <10 s none, 10 s–1 min 3 s, 1–10 min 10 s, 10–60 min 20 s,
over an hour 30 s). Each tier is configurable or can be disabled. The same
applies after a phone call, a suspend or a sleep-timer stop. Rapid play/pause
toggling does not stack rewinds, and bookmark navigation never triggers it.

### Sleep timer

Presets (5–120 min), custom duration, end of chapter/file/audiobook, fade-out,
extension and restart. When it expires playback pauses and a “Sleep timer”
bookmark is created. Options include an automatic nightly window and (only on
hardware with a verified motion sensor) shake-to-extend.

## Audiobook tools

- **Bookmarks** — unlimited, named, with notes, favorites, search, export and
  import. Selecting one jumps to its exact file and position.
- **Characters** — name, aliases, role, relationships, notes, first appearance
  and a spoiler flag (hidden until you enable spoilers).
- **Notes** — general notes, optionally anchored to the current position.
- **Chapters** — embedded chapters when present, otherwise one per file; you can
  add, rename and delete manual chapters and jump anywhere.
- **History** — open/play/pause/seek/chapter/file changes/sleep/errors/finish,
  with “Undo last seek” and return-to-position.
- **Statistics** — real listening time vs. content consumed, today/week/month/
  year, sessions, average speed, streaks, per-book data and a 14-day chart;
  export as CSV or JSON.
- **Queue and favorites** — reorder, play next (only when queue continuation is
  enabled; completing a book never silently starts another).
- **Metadata and cover** — edit title/author/narrator/series/genre/year/etc.
  stored in the app database (the audio files are not modified); choose, paste
  or reset cover artwork.
- **Subtitles** — SRT, WebVTT, LRC and plain transcripts with auto-matching and
  timing offset.

## Audio

Equalizer with presets (Flat, Clear narration, Deep male voice, Female voice
clarity, Old recordings, Noisy recordings, Quiet narration, Telephone, Radio
drama, Custom), custom presets, compressor, limiter, normalisation, mono,
balance and rumble/hiss filters. **Volume boost** is explicit and protected by a
peak limiter.

## Backup, restore, migration, conversion and casting

- **Backup & restore** exports progress, bookmarks, characters, notes, history,
  statistics, queue, favorites, custom metadata and preferences as versioned
  JSON; restore shows a preview and merges (or replaces) deterministically.
- **Migration assistant** imports Smart AudioBook Player listening positions;
  see [MIGRATION.md](MIGRATION.md).
- **Convert to Opus** creates a smaller copy in a folder you choose (originals
  untouched), with selectable bitrate and verification. Quality may decrease.
- **Casting** discovers DLNA/UPnP renderers and serves only the current file
  through a temporary token-protected HTTP server.

## Keyboard shortcuts

| Key | Action |
|-----|--------|
| Space | Play / pause |
| ← / → | Short rewind / forward |
| Shift + ← / → | Long rewind / forward |
| Ctrl + ← / → | Previous / next chapter |
| Ctrl + B | Create bookmark |
| Ctrl + F | Search library |
| Ctrl + O | Open audiobook |
| Ctrl + R | Refresh library |
| Ctrl + , | Preferences |
| Ctrl + Q | Quit |
| Esc | Close dialog / leave fullscreen |

## Accessibility

All controls have accessible labels, large touch targets, keyboard focus order,
and respect the system dark mode, high contrast, reduced motion and large-text
preferences. The Nuxel dark theme is used by default; light, AMOLED and
custom-accent options are in Preferences → General.
