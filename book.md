# MISSION — Nuxel Book Player: Native Production-Grade Audiobook Player

## 1. Mission objective

Design, develop, implement, test, optimize, package and document a completely new standalone application named **Nuxel Book Player**.

The application must be a professional, production-grade native Linux audiobook player inspired by the functionality, usability and layout of the Android application Smart AudioBook Player, but redesigned entirely in the Nuxel visual style.

The objective is to create one of the most comprehensive native Linux audiobook players available, suitable for both Linux smartphones and conventional Linux desktop computers.

This is not a prototype, proof of concept, mockup or minimal viable product.

Deliver a complete, fully functional application with persistent storage, reliable playback, comprehensive audiobook-specific features, responsive native GTK interfaces, packaging, automated testing and documentation.

All functionality must be implemented properly. Do not create decorative buttons, fake settings, placeholder implementations, simulated functionality or unfinished menu items.

### Application identity

- Display name: Nuxel Book Player
- Executable name: `nuxel-bookplayer`
- Suggested application ID: `org.nuxel.BookPlayer`
- Package name: `nuxel-bookplayer`
- Initial production release: `v1.0.0`
- Application icon: `./assets/app-icons/nuxel-bookplayer-applogo.png`

Use the provided icon exactly as the primary application identity.

Install the icon into the appropriate Linux icon theme directories and use it in the application launcher, desktop entry, About dialog, package metadata and anywhere else the application identity is required.

Do not generate a replacement icon or modify the provided artwork.

If the icon is missing, report its exact expected location rather than silently substituting another icon.

---

## 2. Repository and architectural investigation

Before implementation:

1. Deeply analyze the current repository, directory structure, coding conventions, build system, existing GTK applications and Nuxel design language.
2. Identify existing reusable components, libraries, styling resources and packaging infrastructure.
3. Investigate existing audio playback infrastructure.
4. Investigate Nuxel's Wayland compositor, application launcher, lockscreen and media-control integration.
5. Determine the most appropriate application directory and package integration.
6. Establish supported GTK, libadwaita, GStreamer and system library versions.
7. Document the implementation plan and technical architecture.
8. Establish a clean baseline before making changes.

When working inside the main Nuxel repository, create a dedicated feature branch:

`feature/nuxel-book-player`

Do not perform unrelated changes or modify existing applications unnecessarily.

**Nuxel Amp is a completely separate application. Do not modify, replace, rename or interfere with Nuxel Amp.**

Nuxel Book Player must also be independently buildable and installable on conventional Linux distributions without requiring the Nuxel operating system.

---

## 3. Mandatory technology stack

Use a genuinely native Linux application architecture.

Preferred technologies:

- Rust
- GTK4
- libadwaita
- GStreamer 1.x
- SQLite
- GIO
- GLib
- MPRIS2
- D-Bus
- PipeWire and PulseAudio compatibility
- GSettings or an equivalent reliable native configuration mechanism
- XDG Base Directory Specification
- XDG Desktop Portals where appropriate

If the existing repository has a compelling reason to use another native GTK-compatible language, document the trade-off before deviating.

### Prohibited technologies and approaches

- Electron
- Chromium-based application wrappers
- WebView-based graphical interfaces
- PWAs as the primary application
- Android userspace dependencies
- Android compatibility layers
- Mandatory cloud services
- Mandatory account registration
- Proprietary playback engines
- Constant unnecessary background polling
- Hardcoded Nuxel-specific paths that prevent desktop Linux usage

The application must remain functional completely offline, excluding explicitly selected online services.

Do not introduce a mandatory system-wide daemon unless genuinely required.

---

## 4. Supported platforms

Officially target:

- Nuxel on ARM64 smartphones
- Fedora Workstation
- Fedora-based Linux distributions
- Debian
- Ubuntu
- Other compatible Linux distributions
- ARM64/aarch64
- x86_64
- Wayland
- X11 where supported by GTK

Support:

- Small smartphone displays
- Large smartphone displays
- Tablets
- Laptops
- Desktop monitors
- Portrait orientation
- Landscape orientation
- Touchscreen input
- Mouse input
- Keyboard input
- Hardware multimedia buttons

The interface must remain responsive and usable on the Samsung Galaxy S10+ running Nuxel.

Do not require a modern kernel feature unnecessarily when an existing compatible implementation works on Nuxel's vendor kernel.

---

## 5. Folder-based audiobook library

This is one of the most important application requirements.

The library must work similarly to Smart AudioBook Player, where each audiobook is organized in its own directory.

The user selects one or more audiobook root directories. Every appropriate subdirectory represents an independent audiobook.

For example:

```text
Audiobooks/
├── No Place to Hide - Glenn Greenwald/
│   ├── Chapter 01.mp3
│   ├── Chapter 02.mp3
│   └── cover.jpg
│
├── Phil Lapsley - Exploding the Phone/
│   ├── Exploding the Phone.mp3
│   └── cover.jpg
│
├── Steven Levy - Hackers Heroes of the Computer Revolution/
│   ├── position.sabp.dat
│   ├── Hackers Heroes of the Computer Revolution - 24.mp3
│   ├── Hackers Heroes of the Computer Revolution - 25.mp3
│   ├── Hackers Heroes of the Computer Revolution - 26.mp3
│   ├── Hackers Heroes of the Computer Revolution - 27.mp3
│   ├── Hackers Heroes of the Computer Revolution - 28.mp3
│   └── ...
│
├── The Hitchhikers Guide to the Galaxy - BBC Radio/
│   ├── Episode 01.mp3
│   └── Episode 02.mp3
│
├── American Kingpin/
│   └── ...
│
├── Countdown to Zero Day/
│   └── ...
│
└── !Smart AudioBook Player Statistics/
    └── ...
```

This structure must be recognized automatically.

### Library scanner requirements

Implement:

- Initial root-folder selection wizard.
- Multiple audiobook root directories.
- Recursive scanning.
- One-book-per-folder detection.
- Single-file audiobook support.
- Multi-file audiobook support.
- Nested CD and disc directories.
- Nested chapter directories.
- Author-based directory grouping.
- Configurable folder grouping rules.
- Manual splitting and merging of incorrectly detected books.
- Natural numeric sorting.
- Unicode filename support.
- Spaces and special characters in paths.
- Symbolic link handling with loop prevention.
- Duplicate detection.
- Incremental scanning.
- Manual refresh button.
- Automatic refresh on filesystem changes where supported.
- Removable storage support.
- External USB storage support.
- Mounted network storage support.
- Read-only directory support.
- Optional hidden-directory scanning.
- Drag-and-drop folder importing.
- Drag-and-drop audiobook file importing.
- Graceful handling of missing and inaccessible files.
- User-controlled exclusion rules.

Natural sorting must correctly produce:

```text
Chapter 1.mp3
Chapter 2.mp3
Chapter 3.mp3
Chapter 9.mp3
Chapter 10.mp3
Chapter 11.mp3
```

Never incorrectly sort chapter 10 before chapter 2.

Use disc and track metadata when appropriate, while allowing the user to override ordering.

Recognize administrative directories such as:

`!Smart AudioBook Player Statistics`

These must not appear as audiobooks.

A directory containing one audiobook file must still be recognized as a complete book.

Do not require users to reorganize an existing Smart AudioBook Player library.

Never rename, move, delete, modify or convert original audiobook files during normal library scanning.

---

## 6. Smart AudioBook Player migration and compatibility

Implement a dedicated migration assistant for users switching from Android to Nuxel or desktop Linux.

Recognize existing sidecar files such as:

`position.sabp.dat`

Investigate the actual format using legitimate sample files and publicly available technical information.

Where supported and verified, import:

- Current audiobook.
- Last played file.
- Playback position.
- Overall audiobook progress.
- Completion status.
- Bookmarks.
- Playback history.
- Per-book playback speed.
- Character lists.
- Listening statistics.
- Other reliably supported metadata.

Do not assume the format based only on the filename.

Do not invent a parser or claim compatibility without verified fixtures.

If a particular format cannot be decoded reliably, provide a manual migration interface allowing the user to select a chapter and enter the previous listening position.

Support importing an overall audiobook timestamp and automatically resolving it to the correct underlying file.

Smart AudioBook Player sidecar files must remain unchanged.

Imported data must be stored in Nuxel Book Player's own database.

Provide a migration report explaining exactly which information was imported and which information could not be recovered.

---

## 7. Supported audiobook formats

Support as many common DRM-free audiobook formats as practical using GStreamer.

Mandatory target formats:

- MP3
- M4B
- M4A
- AAC
- OGG Vorbis
- Opus
- FLAC
- WAV
- AIFF

Additional formats where supported:

- WMA
- ALAC
- MP4 audio
- Matroska audio
- AC3
- Other compatible GStreamer audio formats

Support:

- Constant bitrate.
- Variable bitrate.
- Mono.
- Stereo.
- Mixed sample rates.
- Embedded chapter markers.
- Embedded cover artwork.
- ID3 metadata.
- MP4 metadata.
- Vorbis comments.
- ReplayGain metadata.
- Extremely long individual audiobook files.
- Audiobooks consisting of hundreds of separate audio files.

A single continuous audiobook lasting more than 24 hours must be handled correctly.

Missing codecs must produce actionable error messages with distribution-specific installation guidance.

Do not attempt to bypass DRM protection.

---

## 8. Playback engine

Implement a robust GStreamer-based playback engine that is independent of the graphical interface.

The engine must expose a clean, testable API.

Implement:

- Play.
- Pause.
- Stop.
- Resume.
- Previous chapter.
- Next chapter.
- Previous file.
- Next file.
- Seek forward.
- Seek backward.
- Absolute timestamp seeking.
- Relative timestamp seeking.
- Whole-book seeking.
- Current-file seeking.
- Automatic chapter continuation.
- Automatic file continuation.
- Reliable end-of-book detection.
- Configurable automatic continuation to the next queued book.
- Repeat chapter.
- Repeat book.
- A-B repeat.
- Optional gapless playback between compatible audiobook files.
- Accurate variable-bitrate seeking.
- Playback error recovery.
- Audio output switching.
- Buffering state reporting.
- Correct asynchronous state transitions.

Provide the following default seek buttons prominently on the main player:

- Rewind 60 seconds.
- Rewind 10 seconds.
- Play/pause.
- Forward 10 seconds.
- Forward 60 seconds.

All skip intervals must be configurable.

Seeking must work across file and chapter boundaries.

For example, pressing rewind by 60 seconds when positioned 20 seconds into the current file must correctly jump 40 seconds back into the previous file.

Never unexpectedly restart a book from the beginning.

Never automatically start playing a different book just because the user browses the library.

Handle corrupt or unreadable files gracefully without crashing or destroying audiobook progress.

Use a proper playback state machine, including:

- Idle.
- Loading.
- Playing.
- Paused.
- Buffering.
- Seeking.
- Interrupted.
- Finished.
- Error.

Protect against race conditions caused by rapid user interaction, asynchronous seeking, chapter switching and simultaneous multimedia commands.

---

## 9. Persistent audiobook progress

This is an absolute production requirement.

Every audiobook must maintain its own independent listening position.

Persist:

- Book identifier.
- Current relative file path.
- Current file index.
- Current chapter.
- Current timestamp within the file.
- Overall audiobook timestamp.
- Total audiobook duration.
- Completion percentage.
- Last played date.
- First played date.
- Completion date.
- Playback speed.
- Per-book audio settings.
- Listening statistics.
- Bookmarks.
- History.
- Character lists.

When opening a previously started audiobook, restore the correct file and exact saved position.

Support switching between several unfinished audiobooks without losing any progress.

Persist progress:

- Periodically during playback, with a configurable low-overhead interval.
- On pause.
- On chapter changes.
- On book changes.
- On audio interruptions.
- Before system suspend where supported.
- On application shutdown.

Use transactional database operations.

Ensure that unexpected application termination, system crashes and power loss cannot corrupt the database.

Normal shutdown should preserve the last confirmed playback position accurately.

Unexpected termination should lose no more than the configured checkpoint interval under normal storage conditions.

Distinguish between displayed seek positions and positions confirmed by the actual playback engine.

Do not overwrite a valid stored position with zero due to an unsuccessful initialization or transient playback error.

Support recovery after files are moved or renamed by using appropriate persistent identifiers and content matching.

Avoid hashing entire multi-gigabyte audiobook collections unnecessarily.

---

## 10. Smart automatic rewind

Implement intelligent automatic rewind based on how long playback was paused.

Example configurable defaults:

- Paused less than 10 seconds: no rewind.
- Paused for 10–60 seconds: rewind 3 seconds.
- Paused for 1–10 minutes: rewind 10 seconds.
- Paused for 10–60 minutes: rewind 20 seconds.
- Paused for more than 1 hour: rewind 30 seconds.

Allow the user to configure or disable every interval.

Support additional rewind behavior after:

- Incoming telephone calls.
- System suspend.
- Sleep timer expiration.
- Unexpected playback interruption.
- Application restart.

Do not repeatedly apply auto-rewind when playback is toggled rapidly.

Explicit bookmark navigation and manual seeking should not accidentally trigger automatic rewind.

---

## 11. Playback speed and time stretching

Implement high-quality variable-speed playback with pitch preservation.

Default supported range:

`0.50x – 3.00x`

Additional speeds may be offered if the audio engine supports them reliably.

Support:

- Fine-grained speed adjustment.
- Preset speed buttons.
- Global default playback speed.
- Per-book playback speed.
- Optional pitch adjustment independent of speed.
- Pitch preservation enabled by default.
- Immediate speed changes without losing position.
- Correct progress calculations at every speed.
- Remaining listening time adjusted for playback speed.

For example, an audiobook with six hours remaining at 1.5x speed should display approximately four hours of actual remaining listening time.

Use an appropriate GStreamer time-stretching implementation.

Do not implement faster playback by merely increasing sample rate and making the narrator sound unnaturally high-pitched.

---

## 12. Volume boost and audio enhancement

Implement a comprehensive audiobook-oriented audio processing subsystem.

Features:

- Application volume control.
- Optional independent volume control.
- Volume boost.
- Adjustable gain.
- Preamp.
- Peak limiting.
- Clipping prevention.
- Equalizer.
- Speech enhancement.
- Dynamic range compression.
- Optional loudness normalization.
- ReplayGain support.
- Left/right balance.
- Mono output mode.
- Stereo output mode.
- Optional channel selection.
- Optional noise reduction using a real supported DSP implementation.
- Optional low-frequency noise filtering.
- Optional high-frequency noise filtering.
- Optional silence skipping.

Provide equalizer presets:

- Flat.
- Clear narration.
- Deep male voice.
- Female voice clarity.
- Old recordings.
- Noisy recordings.
- Quiet narration.
- Telephone recordings.
- Radio drama.
- Custom.

Include a configurable multiband equalizer.

Allow users to save custom presets and assign audio profiles per audiobook.

Implement safe gain limits and make enhanced-volume behavior explicitly opt-in.

All optional DSP processing must be bypassed when disabled.

Do not waste CPU cycles running inactive audio filters.

---

## 13. Sleep timer and automatic sleep detection

Implement a comprehensive sleep timer.

Support presets:

- 5 minutes.
- 10 minutes.
- 15 minutes.
- 20 minutes.
- 30 minutes.
- 45 minutes.
- 60 minutes.
- 90 minutes.
- 120 minutes.
- Custom duration.
- End of current chapter.
- End of current audio file.
- End of audiobook.

Implement:

- Visible countdown.
- Automatic timer cancellation.
- Timer extension.
- Timer restart.
- Configurable fade-out.
- Configurable automatic rewind after timer expiration.
- Sleep-session bookmarks.
- Optional audible or vibration warning before expiration.
- Configurable automatic sleep timer during certain hours.
- Optional restart on user interaction.
- Optional restart using hardware buttons.

### Shake-to-continue functionality

On mobile devices with accessible motion sensors:

- Detect deliberate shaking.
- Extend or restart the sleep timer.
- Optionally resume playback after expiration.
- Allow adjustable shake sensitivity.
- Prevent accidental triggering while walking.
- Avoid constant high-frequency sensor polling.

Use Linux sensor interfaces or Nuxel's existing supported sensor services.

On devices without supported motion sensors, provide equivalent manual controls.

Never claim that motion-based functionality works on hardware where sensor access has not been verified.

Disable unsupported sensor functionality gracefully.

---

## 14. Bookmarks

Implement unlimited bookmarks per audiobook.

Support:

- One-tap bookmark creation.
- Named bookmarks.
- Bookmark notes.
- Automatic timestamp capture.
- Chapter identification.
- Overall book position.
- Bookmark creation date.
- Bookmark editing.
- Bookmark deletion.
- Bookmark sorting.
- Bookmark searching.
- Bookmark export and import.
- Favorite bookmarks.
- Automatic sleep bookmarks.
- Optional automatic session-start bookmarks.

Selecting a bookmark must navigate directly to the correct file and position.

Provide configurable confirmation before deleting bookmarks.

Bookmark data must survive application updates, library rescans and file relocation where the audiobook can be matched.

---

## 15. Playback history

Implement comprehensive playback history.

Record relevant events:

- Playback started.
- Playback resumed.
- Playback paused.
- Manual seeking.
- Chapter changes.
- File changes.
- Automatic rewind.
- Sleep timer expiration.
- Bookmark navigation.
- Playback errors.
- Audiobook completion.

Provide:

- Previous listening position.
- Undo accidental seeking.
- Undo accidental chapter changes.
- Return to a previous listening session.
- Timestamp-based history browsing.
- Per-book history.
- Optional global history.
- Configurable retention period.
- History export.
- History clearing with confirmation.

History must make it easy to recover when the user accidentally presses the next-file button or drags the seek bar.

Do not fill the history database with every individual position update.

---

## 16. Characters and audiobook notes

Implement a dedicated character management feature.

Users must be able to create and maintain lists of important people and characters within each audiobook.

Each character record may contain:

- Name.
- Alternative names.
- Description.
- Role.
- Relationships.
- Personal notes.
- First appearance.
- Associated bookmarks.
- Optional image.
- Spoiler-sensitive information.

Implement:

- Search.
- Sorting.
- Editing.
- Deletion.
- Quick access from the player.
- Import and export.
- Markdown-compatible notes where appropriate.

Support general audiobook notes in addition to character notes.

Notes must remain private and local by default.

---

## 17. Chapter handling and navigation

Support both physical audio files and logical embedded chapters.

The application must understand that a single M4B file can contain dozens of separate chapters.

Support:

- Embedded M4B chapter markers.
- Supported ID3 chapter metadata.
- CUE sheets.
- External chapter definitions.
- File-based chapters.
- Manual chapter creation.
- Manual chapter renaming.
- Chapter editing.
- Chapter search.
- Chapter durations.
- Remaining chapter duration.
- Chapter completion indicators.
- Current chapter highlighting.

Present separate concepts for:

- Current physical file.
- Current logical chapter.
- Overall audiobook position.

Allow the user to jump directly to any chapter.

If embedded chapter metadata is unavailable, fall back to file-based navigation.

For single-file audiobooks without chapter metadata, treat the file as one logical chapter unless the user creates additional chapters.

---

## 18. Metadata and cover artwork

Implement comprehensive metadata extraction and editing.

Recognize:

- Title.
- Author.
- Narrator.
- Album.
- Series.
- Series number.
- Genre.
- Publication year.
- Description.
- Chapter information.
- ISBN where available.
- Language.
- Embedded cover artwork.

Use the folder name as a fallback when metadata is missing.

### Cover artwork priority

1. User-selected custom cover.
2. Suitable local cover image.
3. Embedded audio artwork.
4. Previously downloaded cached cover.
5. Nuxel Book Player default artwork.

Recognize common local filenames:

- `cover.jpg`
- `cover.jpeg`
- `cover.png`
- `folder.jpg`
- `front.jpg`
- `artwork.png`

Support JPG, PNG and WebP.

Provide:

- Manual cover selection.
- Cover image import.
- Cover image paste from clipboard.
- Cover image replacement.
- Cover image removal.
- Optional artwork export.
- Fullscreen cover viewing.
- Online cover search.
- Online description search.
- Online metadata search.

Use appropriate public services such as Open Library where available, respecting service terms and rate limits.

Online searches must be initiated by the user or explicitly enabled.

Cache artwork locally.

Do not repeatedly download the same image.

Validate downloaded images, enforce reasonable size limits and protect against malformed image files.

By default, metadata edits must be stored in the application database, not written into the original audio files.

Offer explicit optional tag editing with confirmation and safe backup handling.

---

## 19. Library graphical interface

Closely study the supplied Smart AudioBook Player library screenshot.

Preserve its practical design philosophy while implementing original Nuxel styling.

The mobile library must contain:

### Top toolbar

- Library title.
- Search button.
- Sorting button.
- Add audiobook directory button.
- Refresh button.
- View-mode selector.
- Overflow menu.

### Library tabs

Use the following primary tabs:

- ALL
- NEW
- STARTED
- FINISHED

Additional optional filters:

- Favorites.
- Recently played.
- Downloaded.
- Queued.
- Missing files.

### Audiobook rows

Each row should display:

- Cover artwork on the left.
- Audiobook title.
- Author.
- Narrator where available.
- Listening progress indicator.
- Completion percentage.
- Remaining duration.
- Current listening status.
- Optional total duration.

The currently active audiobook should receive a distinct Nuxel-style cyan or theme-accent highlight.

Provide both:

- Compact list view.
- Large cover grid view.

Also implement:

- Adjustable cover sizes.
- Search across titles, authors, narrators and metadata.
- Sorting by title.
- Sorting by author.
- Sorting by narrator.
- Sorting by duration.
- Sorting by progress.
- Sorting by recently played.
- Sorting by recently added.
- Sorting by publication year.
- Sorting by series.
- Ascending and descending order.

### Context menu

Right-clicking or long-pressing a book must provide:

- Play or resume.
- View details.
- Mark as new.
- Mark as started.
- Mark as finished.
- Reset progress with confirmation.
- Add to favorites.
- Add to queue.
- View bookmarks.
- View characters.
- View statistics.
- Change cover.
- Edit metadata.
- Open containing folder.
- Remove from library without deleting files.
- Optional explicit file deletion with strong confirmation.

Do not delete source files when removing a book from the library.

---

## 20. Main audiobook player graphical interface

Closely follow the layout principles of the first supplied reference screenshot.

Build the interface using genuine GTK widgets.

### Header area

Include:

- Back to library.
- Metadata information.
- ID3 information.
- Opus conversion shortcut.
- Playback history.
- Output or casting selector.
- Overflow menu.

### Quick-control toolbar

Provide configurable shortcut buttons for:

- Sleep timer.
- Volume boost.
- Equalizer.
- Playback speed.
- Characters.
- Bookmarks.
- Control lock.
- Repeat.
- Rotation or orientation preferences where available.
- Chapter list.
- Subtitles.

Users must be able to show, hide and reorder shortcuts.

### Audiobook information

Display:

- Current audiobook title.
- Author.
- Overall completion progress.
- Current file number.
- Total file count.
- Current chapter.
- Optional narrator information.

Example:

`Read 24 of 31 files`

### Central cover artwork

Display large audiobook artwork in the center of the player.

Support:

- Correct artwork aspect ratio.
- No unwanted cropping.
- Configurable tap-to-play behavior.
- Fullscreen cover display.
- Optional subtle play overlay.
- Theme-compatible placeholder artwork.
- Optional blurred cover-derived background.

Do not sacrifice readability for visual effects.

### Chapter and file navigation

Include previous and next navigation buttons around the current file or chapter title.

Allow the user to select the current chapter directly.

Long filenames must wrap or truncate appropriately without destroying the layout.

### Seek bar

Display:

- Elapsed time.
- Remaining time.
- Interactive position slider.
- Chapter markers where practical.
- Bookmark markers where practical.

Provide a switch between:

- Current chapter progress.
- Current file progress.
- Whole audiobook progress.

Seeking through a complete 30-hour audiobook must work correctly.

### Bottom playback controls

Provide large touchscreen-friendly controls for:

- Rewind 60 seconds.
- Rewind 10 seconds.
- Play/pause.
- Forward 10 seconds.
- Forward 60 seconds.

All skip durations must be configurable.

Buttons must remain accessible on small screens.

Keep frequently used playback controls within convenient thumb reach.

---

## 21. Desktop and tablet graphical interface

Do not simply stretch the smartphone interface to fill a desktop window.

Implement a genuinely adaptive interface.

On desktop, provide a multi-pane layout.

Example:

```text
┌──────────────────────────────────────────────────────────┐
│ Nuxel Book Player       Search        Settings          │
├───────────────┬─────────────────────┬────────────────────┤
│ Navigation    │ Audiobook Library   │ Now Playing        │
│               │                     │                    │
│ All Books     │ Cover / Title       │ Large cover        │
│ New           │ Cover / Title       │ Author             │
│ Started       │ Cover / Title       │ Chapter            │
│ Finished      │ Cover / Title       │ Bookmarks          │
│ Favorites     │                     │ Characters         │
│ Queue         │                     │ History            │
│ Statistics    │                     │                    │
├───────────────┴─────────────────────┴────────────────────┤
│ Current book   Progress   -60  -10  Play  +10  +60       │
└──────────────────────────────────────────────────────────┘
```

Implement:

- Adaptive navigation.
- Collapsible sidebars.
- Resizable panes.
- Remembered window size.
- Remembered layout preferences.
- Keyboard shortcuts.
- Mouse wheel support.
- Right-click menus.
- Drag-and-drop importing.
- Fullscreen mode.
- Compact mini-player mode.

Ensure the interface adapts appropriately when the window is resized from desktop dimensions to phone dimensions.

---

## 22. Nuxel visual design

Use the existing Nuxel design language.

Preferred characteristics:

- Dark theme by default if consistent with Nuxel.
- Near-black or dark charcoal background.
- Cyan or existing Nuxel accent colors.
- Clean white typography.
- Subtle separators.
- Large touch targets.
- Native GTK widgets.
- Rounded corners where consistent with existing Nuxel applications.
- Clear symbolic icons.
- Penguin-themed application identity.
- Restrained animations.
- High contrast.
- Consistent spacing.

Provide:

- Nuxel dark theme.
- Light theme.
- Follow system theme.
- Configurable accent color where appropriate.
- AMOLED true-black mode.
- Reduced-motion mode.
- Large-text mode.
- High-contrast mode.

Respect system GTK settings and accessibility preferences.

Do not hardcode a global GTK theme that affects unrelated applications.

Do not copy proprietary artwork, source code, branding or exact graphical assets from Smart AudioBook Player.

Use the screenshots as functional and layout inspiration for an original Nuxel application.

---

## 23. Control lock

Implement a dedicated playback control lock.

When enabled:

- Disable accidental seeking.
- Disable accidental chapter switching.
- Disable unwanted button activation.
- Optionally allow play/pause.
- Provide a deliberate unlocking gesture or long press.
- Display a clear locked-state indicator.

This feature is useful when listening while walking or when carrying the phone.

This is an application control lock, not a replacement for the operating system lockscreen.

Never interfere with the system's security lock or authentication mechanisms.

---

## 24. Subtitles and transcripts

Implement audiobook subtitle and transcript support.

Target:

- SRT.
- WebVTT.
- LRC.
- Plain-text transcripts.
- Supported embedded subtitle tracks.

Provide:

- Automatic matching of subtitle files.
- Manual subtitle selection.
- Synchronized subtitle display.
- Subtitle timing adjustment.
- Adjustable font size.
- Subtitle search.
- Jump to timestamp.
- Optional subtitle panel on desktop.
- Optional fullscreen transcript view.

Handle missing or malformed subtitle files gracefully.

Do not require an online transcription service.

Any additional automatic transcription feature must be optional and clearly identified as a separate capability.

---

## 25. Listening statistics

Implement a complete listening statistics dashboard.

Track:

- Total listening time.
- Listening time today.
- Listening time this week.
- Listening time this month.
- Listening time this year.
- Books started.
- Books completed.
- Chapters completed.
- Listening sessions.
- Average session duration.
- Average playback speed.
- Longest session.
- Listening streaks.
- Most listened authors.
- Per-book statistics.
- Estimated remaining library listening time.

Distinguish actual elapsed listening time from the amount of audiobook content consumed.

For example, one hour of listening at 2x speed means:

- Actual listening time: 1 hour.
- Audiobook content consumed: 2 hours.

Provide native GTK charts and graphs.

Include:

- Daily listening graph.
- Weekly listening graph.
- Monthly listening graph.
- Completion graph.
- Calendar activity view.
- Per-book progress details.

Allow exporting statistics in CSV and JSON formats.

All statistics must be stored locally.

Provide settings for disabling statistics and clearing historical statistics.

---

## 26. Audiobook queue and favorites

Implement a complete book queue.

Support:

- Add audiobook to queue.
- Remove audiobook from queue.
- Reorder queue.
- Move audiobook to top.
- Move audiobook to bottom.
- Persistent queue across restarts.
- Optional automatic playback of next queued book.
- Stop when queue finishes.
- Favorites.
- Favorite filtering.

By default, completing an audiobook must not unexpectedly start a different book unless the user has enabled queue continuation.

Allow browsing, editing metadata and managing the queue while another audiobook continues playing.

---

## 27. Audio output and device integration

Integrate properly with native Linux audio infrastructure.

Support:

- Built-in speakers.
- USB-C headphones.
- USB-C audio adapters.
- 3.5 mm headphones.
- USB DACs.
- Bluetooth headphones.
- Bluetooth speakers.
- HDMI audio where supported.
- PipeWire-managed audio devices.
- PulseAudio-compatible devices.
- ALSA fallback where appropriate.

Respect existing operating system audio routing.

Implement:

- Current output device display.
- Output device selector where supported.
- Automatic default output following.
- Configurable pause on headphone disconnection.
- Safe device-switch recovery.
- Bluetooth reconnect handling.
- Audio interruption recovery.
- Configurable resume after interruption.
- Media-button handling.

Do not modify global PipeWire, PulseAudio, ALSA, ABOX or Bluetooth configuration unnecessarily.

Never change existing Nuxel audio routing policies solely to accommodate this application.

---

## 28. Lockscreen, background playback and MPRIS2

Implement full native Linux media integration.

Expose a standards-compliant MPRIS2 media player through D-Bus.

Provide accurate:

- Playback status.
- Current metadata.
- Cover artwork URI.
- Position.
- Duration.
- Playback rate.
- Volume.
- Supported transport capabilities.

Implement applicable MPRIS methods:

- Play.
- Pause.
- PlayPause.
- Stop.
- Next.
- Previous.
- Seek.
- SetPosition.
- OpenUri where appropriate.

Ensure integration with:

- Nuxel lockscreen media controls.
- Nuxel media notifications.
- GNOME media controls.
- KDE media controls.
- Desktop multimedia keys.
- Bluetooth headset controls.
- External MPRIS-compatible controllers.

Playback must continue correctly when:

- The application is minimized.
- The display is turned off.
- The phone is locked.
- The user switches applications.
- The user browses the audiobook library.
- The graphical application window is closed if background playback is enabled.

Provide explicit settings for close-to-background behavior.

Prevent system sleep during active playback only where necessary and supported, without unnecessarily preventing screen blanking.

Release inhibition immediately when it is no longer needed.

Incoming telephone calls should pause playback through the appropriate supported system integration, preserving the existing telephony audio path.

Resume after a call only if the audiobook was playing before the interruption and the user has enabled this behavior.

---

## 29. Casting and remote playback

Implement Linux-appropriate alternatives to Smart AudioBook Player's casting functionality.

Target:

- Chromecast-compatible devices.
- DLNA/UPnP renderers.
- Network audio outputs.
- AirPlay-compatible outputs where available through supported system components.

Investigate maintained libraries and supported device protocols.

Provide:

- Device discovery.
- Device selection.
- Connection status.
- Play and pause.
- Seeking where supported.
- Volume control.
- Remote progress synchronization.
- Disconnect.
- Graceful recovery.

If serving a local audiobook to a casting device, use a properly scoped temporary server with unpredictable access tokens and controlled network exposure.

Support HTTP range requests where needed for remote seeking.

Do not expose the entire audiobook library or arbitrary local files over the network.

Do not run a permanent unauthenticated media server.

Do not confuse Bluetooth audio routing with Chromecast support.

Clearly document compatibility limitations and distinguish tested integrations from untested integrations.

---

## 30. Home screen widget and desktop equivalents

Smart AudioBook Player provides Android home screen widgets.

Implement equivalent functionality using native Linux and Nuxel mechanisms.

Provide:

- Compact audiobook mini-player.
- Current artwork.
- Current title.
- Progress.
- Play/pause.
- Rewind.
- Forward.
- Open full player.

Integrate with any existing Nuxel widget framework where available.

On conventional Linux desktops, use MPRIS and appropriate desktop integration instead of requiring a particular desktop environment.

Do not introduce Android widgets or dependencies.

---

## 31. MP3-to-Opus conversion

Implement an optional audiobook conversion tool inspired by the Opus functionality visible in the reference screenshot.

Support:

- Convert MP3 to Opus.
- Convert compatible source audio to Opus.
- Convert entire audiobooks.
- Convert individual files.
- Configurable bitrate.
- Mono and stereo options.
- Preserve metadata.
- Preserve cover artwork where supported.
- Preserve chapter information.
- Estimated output size.
- Progress indication.
- Cancel conversion.
- Background conversion.
- Safe temporary output files.
- Verification of converted files.

Provide speech-oriented bitrate presets, such as:

- 24 kbps.
- 32 kbps.
- 48 kbps.
- 64 kbps.
- 96 kbps.
- Custom bitrate.

Do not describe lossy-to-lossy conversion as lossless.

Warn users that conversion may reduce quality.

Never overwrite or delete the original files automatically.

Default to creating converted files in a separate user-selected output directory.

Allow updating the library to reference converted files after successful verification and explicit user approval.

Ensure conversion does not interrupt normal audiobook playback or overload low-powered devices.

---

## 32. Optional intelligent features

Recent versions of Smart AudioBook Player include AI-assisted character information, artwork assistance and reading recommendations.

Implement optional equivalents without making AI a mandatory application dependency.

Where an existing Nuxel PenGuru Squad or compatible local AI interface is available, investigate integrating it through a documented, optional adapter.

Potential features:

- Character information assistance.
- Audiobook recommendations.
- Book descriptions.
- Organization suggestions.
- Cover artwork assistance.
- Personal audiobook notes summarization.
- Spoiler-aware character summaries.

Requirements:

- Disabled by default.
- No mandatory Gemini or third-party AI account.
- No hidden external API calls.
- No automatic audiobook uploads.
- No disclosure of private library information.
- Explicit consent before transmitting information externally.
- Clearly label AI-generated information.
- Do not claim generated character information is authoritative.
- Graceful operation without an AI backend.

An optional feature must not compromise the core audiobook player.

If no supported backend is available, omit the corresponding active UI controls and document the limitation.

---

## 33. Backup, restore and synchronization

Implement comprehensive data portability.

Support exporting:

- Audiobook progress.
- Bookmarks.
- Character lists.
- Personal notes.
- Playback history.
- Statistics.
- Book queue.
- Favorites.
- Application preferences.
- Custom metadata.
- Artwork references.

Provide:

- Complete database backup.
- Portable JSON export.
- Individual audiobook export.
- Import from another Nuxel Book Player installation.
- Restore preview.
- Merge or replace options.
- Duplicate detection.
- Conflict handling.
- Versioned backup format.

Support transferring listening progress between:

- Nuxel smartphone.
- Fedora laptop.
- Linux desktop.
- Other compatible installations.

Support optional user-selected synchronization directories for use with external synchronization tools.

Do not require a Nuxel-operated cloud service.

Avoid synchronizing a live writable SQLite database between multiple simultaneously active installations.

Use a properly designed exchange format with deterministic conflict handling instead.

---

## 34. Settings

Create a comprehensive, logically organized native GTK preferences interface.

Include the following settings categories.

### General

- Theme.
- Accent color.
- Language.
- Startup behavior.
- Restore last audiobook.
- Automatic playback on startup, disabled by default.
- Close-to-background behavior.
- Default library view.

### Library

- Root directories.
- Scanner behavior.
- Automatic refresh.
- Excluded directories.
- Default sorting.
- Artwork size.
- Metadata priorities.
- Online metadata preferences.

### Playback

- Default playback speed.
- Skip durations.
- Smart rewind.
- Automatic chapter continuation.
- Book queue continuation.
- Progress saving interval.
- Resume behavior.
- Playback completion behavior.

### Audio

- Default output.
- Equalizer.
- Audio enhancement.
- Volume boost.
- Loudness normalization.
- Noise reduction.
- Silence skipping.

### Sleep timer

- Default duration.
- Fade duration.
- Shake sensitivity.
- Automatic sleep timer.
- Sleep rewind behavior.
- Timer warning.

### Interface

- Player toolbar configuration.
- Control sizes.
- Cover artwork size.
- Progress display format.
- Remaining-time display format.
- Orientation settings where supported.
- Reduced motion.

### Integration

- MPRIS.
- Multimedia keys.
- Lockscreen controls.
- Audio interruptions.
- Bluetooth behavior.
- Casting.
- Optional AI.

### Privacy and storage

- Statistics.
- History retention.
- Backup.
- Restore.
- Cache management.
- Online services.
- Clear application data.

### Troubleshooting

- Audio backend details.
- Decoder information.
- Available codecs.
- Diagnostic logs.
- Database health.
- Library rescan.
- Artwork cache rebuild.
- Playback reset.
- Diagnostic report export.

### About

- Application name.
- Version.
- License.
- Developer information.
- Project website.
- Build information.
- Dependency information.
- Credits.
- Third-party licenses.

---

## 35. Keyboard shortcuts and command-line integration

Implement appropriate desktop keyboard shortcuts.

Examples:

- Space: play/pause.
- Left arrow: rewind.
- Right arrow: forward.
- Shift + Left: long rewind.
- Shift + Right: long forward.
- Ctrl + B: create bookmark.
- Ctrl + F: search library.
- Ctrl + O: open audiobook.
- Ctrl + R: refresh library.
- Ctrl + Q: quit.
- Escape: close current dialog or return from fullscreen.

Do not override standard GTK text-entry shortcuts while typing.

Provide a useful command-line interface where appropriate.

Example:

```bash
nuxel-bookplayer --help
nuxel-bookplayer --version
nuxel-bookplayer --open "/path/to/audiobook"
nuxel-bookplayer --add-library "/path/to/Audiobooks"
nuxel-bookplayer --play
nuxel-bookplayer --pause
nuxel-bookplayer --resume
nuxel-bookplayer --seek-relative -10
nuxel-bookplayer --scan
nuxel-bookplayer --diagnostics
```

Command-line control must communicate safely with an already running instance where applicable.

Do not create conflicting playback instances unnecessarily.

---

## 36. Database and storage architecture

Use SQLite with a properly versioned database schema.

Suggested logical entities:

- Library roots.
- Audiobooks.
- Audio files.
- Chapters.
- Playback state.
- Playback sessions.
- Bookmarks.
- Characters.
- Notes.
- Playback history.
- Artwork cache references.
- Queue entries.
- Favorites.
- Per-book settings.
- Statistics.
- Schema migrations.

Implement:

- Database indexes.
- Foreign key enforcement.
- Transactional writes.
- Prepared SQL statements.
- Schema migration testing.
- Integrity checking.
- Corruption recovery.
- Safe database backups.
- Stable audiobook identifiers.
- Efficient batched metadata updates.

Follow XDG directory conventions.

Example:

```text
~/.config/nuxel-bookplayer/
~/.local/share/nuxel-bookplayer/
~/.cache/nuxel-bookplayer/
```

Do not store application settings inside source audiobook directories unless the user explicitly enables a supported portable metadata mode.

---

## 37. Performance and battery optimization

The application must be engineered for low-resource mobile Linux systems from the beginning.

This is especially important for Nuxel.

Requirements:

- Native GTK rendering.
- Use supported hardware graphics acceleration through GTK.
- No forced software rendering unless required by the system.
- Respect the existing compositor's graphics configuration.
- Avoid unnecessary full-window redraws.
- Avoid excessive animations.
- Lazy-load cover artwork.
- Generate appropriately sized thumbnails.
- Use bounded caches.
- Use virtualized library lists.
- Scan large libraries asynchronously.
- Never block the GTK main thread with disk I/O.
- Never decode entire audiobooks into memory.
- Use streaming audio decoding.
- Bound audio buffering.
- Avoid redundant memory copies in audio processing where practical.
- Avoid unnecessary database polling.
- Use event-driven state updates.
- Reduce timer frequency when the interface is hidden.
- Release unused resources.
- Avoid memory leaks.
- Avoid busy loops.
- Avoid needless wakeups while the screen is off.

Do not modify Nuxel's system graphics acceleration or zero-copy implementation from within this application.

Use the existing graphics stack correctly.

Establish and measure performance targets on representative hardware, including:

- Cold application startup time.
- Warm startup time.
- Idle CPU utilization.
- Playback CPU utilization.
- Resident memory consumption.
- Library scanning time.
- Seeking latency.
- UI responsiveness.
- Audio underruns.
- Battery consumption during screen-off listening.

Target smooth 60 FPS interaction on the S10+ where the compositor and hardware support it.

The application must remain usable with software-rendering fallback.

Report measured results rather than inventing performance improvements.

---

## 38. Security and privacy

Use secure coding practices throughout the application.

Requirements:

- No advertisements.
- No telemetry.
- No analytics collection by the developer.
- No mandatory registration.
- No mandatory internet access.
- No hidden background network activity.
- No unauthorized filesystem access.
- No unsafe shell command construction.
- No hardcoded credentials.
- No unnecessary elevated privileges.
- No root requirement.
- No unrestricted network listener.
- Validate imported backup data.
- Validate metadata.
- Validate image files.
- Protect against malformed media files.
- Protect against directory traversal.
- Protect against symlink loops.
- Enforce reasonable resource limits.
- Protect against SQL injection.
- Respect filesystem permissions.
- Redact sensitive paths and personal data from shared diagnostics.

Use maintained libraries.

Run appropriate dependency and vulnerability scans before release.

Do not claim security checks passed unless they were actually executed.

---

## 39. Automated testing

Implement a comprehensive automated test suite.

### Unit tests

Cover:

- Natural filename sorting.
- Folder grouping.
- Disc ordering.
- Audiobook detection.
- Metadata extraction.
- Duration calculations.
- Timestamp formatting.
- Whole-book seeking.
- Cross-file seeking.
- Playback state transitions.
- Progress persistence.
- Automatic rewind.
- Sleep timer calculations.
- Statistics calculations.
- Bookmark handling.
- Database migrations.
- Backup validation.

### Integration tests

Cover:

- Single-file MP3 audiobook.
- Multi-file MP3 audiobook.
- M4B with embedded chapters.
- Opus audiobook.
- Variable-bitrate MP3.
- Mixed-format audiobook directories.
- Read-only library.
- Missing files.
- Corrupt files.
- Renamed folders.
- Relocated files.
- Disconnected removable storage.
- Application restart during playback.
- Unexpected process termination.
- Switching between unfinished books.
- Audio output switching.
- MPRIS commands.
- Backup and restore.
- Smart AudioBook Player migration with verified fixtures.

### UI tests

Cover:

- Library navigation.
- Mobile layout.
- Desktop layout.
- Player controls.
- Preferences.
- Bookmark creation.
- Character editing.
- Queue management.
- Searching.
- Filtering.
- Control lock.
- Sleep timer.
- Keyboard navigation.
- Accessibility.

Generate legally redistributable synthetic audio fixtures for testing.

Do not include copyrighted commercial audiobooks in the repository or CI artifacts.

Include long-duration fixtures and test positions exceeding 24 hours.

Perform endurance testing for playback, database growth and memory leaks.

---

## 40. Accessibility and internationalization

Implement:

- Screen reader-compatible accessible labels.
- Accessible buttons.
- Proper keyboard focus order.
- Keyboard-only navigation.
- Scalable typography.
- High-contrast mode.
- Reduced-motion support.
- Touch-friendly control sizes.
- Accessible progress reporting.
- Tooltips.
- Meaningful error messages.

Prepare internationalization infrastructure using appropriate gettext-compatible tooling.

English must be fully supported initially.

Provide Dutch localization where practical.

Do not hardcode user-facing strings throughout the application.

---

## 41. Packaging and distribution

Provide production-ready Linux packaging.

Required targets:

- Fedora RPM.
- Debian-compatible DEB.
- Flatpak.
- Native Nuxel package.
- Source release archive.

Build for:

- x86_64.
- aarch64.

Provide:

- Desktop entry.
- AppStream metadata.
- Application icon installation.
- MIME type associations.
- Version metadata.
- Dependency declarations.
- Installation instructions.
- Uninstallation instructions.
- License information.
- Release notes.
- Build instructions.
- Checksums.

Use appropriate packaging mechanisms for each distribution.

Flatpak permissions must be limited to what is genuinely required.

Use filesystem portals where practical.

Do not require unnecessary access to the user's entire home directory.

For Fedora, produce an installable RPM with proper dependency declarations.

For Nuxel, integrate into the existing packaging and application launcher system.

Ensure the application appears as:

**Nuxel Book Player**

Use the requested icon:

`./assets/app-icons/nuxel-bookplayer-applogo.png`

---

## 42. CI/CD

Implement or extend the repository's CI pipeline.

Include:

- Source formatting checks.
- Compiler checks.
- Static analysis.
- Unit tests.
- Integration tests.
- Dependency auditing.
- Package builds.
- Architecture-specific builds.
- Installation smoke tests.
- Release artifact generation.
- SHA-256 checksums.
- Software bill of materials where practical.

Build ARM64 artifacts using appropriate native runners or validated cross-compilation.

Do not label cross-compiled binaries as runtime-tested unless they were actually executed in a suitable environment.

Use release builds with appropriate optimization settings.

Ensure builds are reproducible as far as practical.

Never expose signing keys or credentials.

---

## 43. Nuxel system integration and non-regression guardrails

This application must not break existing Nuxel functionality.

Do not interfere with:

- Mobile networking.
- LTE.
- Wi-Fi.
- Bluetooth.
- Telephony.
- SMS.
- ABOX.
- Existing audio services.
- Existing PipeWire or PulseAudio configuration.
- Lockscreen.
- PIN authentication.
- Pattern authentication.
- Fingerprint authentication.
- Wayland compositor.
- Hardware graphics acceleration.
- Zero-copy graphics presentation.
- Existing systemd services.
- Nuxel Performance Center.
- Existing application launcher.
- Existing application icons.
- PenGuru Squad.
- Nuxel Amp.

Do not perform kernel changes for this application.

Do not modify DTB or DTBO files.

Do not flash the boot partition.

Do not require TWRP.

Do not introduce additional boot-time dependencies unnecessarily.

Installing Nuxel Book Player must not materially increase phone boot time or idle resource consumption.

The application must use normal userspace deployment unless a separate, explicitly authorized hardware integration requires otherwise.

Do not stack workarounds on top of broken implementations.

Identify root causes and implement clean, maintainable fixes.

---

## 44. Multi-stage execution mission

Execute the work in the following stages.

### BOOK01 — Repository investigation and architecture

- Repository audit.
- Dependency investigation.
- Design specification.
- Application architecture.
- Database schema.
- Implementation plan.

### BOOK02 — Application foundation

- Native GTK application.
- Responsive layout foundation.
- Application identity.
- Application icon.
- Build infrastructure.
- Settings infrastructure.

### BOOK03 — Library scanner and database

- Folder scanning.
- Audiobook detection.
- Metadata extraction.
- Natural sorting.
- Artwork caching.
- Persistent library.

### BOOK04 — Core playback engine

- GStreamer playback.
- Seeking.
- File transitions.
- Chapter handling.
- Position tracking.
- Error recovery.

### BOOK05 — Progress persistence and migration

- Independent audiobook progress.
- Resume functionality.
- Crash recovery.
- Smart AudioBook Player import investigation.
- Manual migration tools.

### BOOK06 — Production graphical interface

- Smartphone player.
- Desktop player.
- Library.
- Adaptive layouts.
- Nuxel styling.
- Touchscreen usability.

### BOOK07 — Advanced audio functionality

- Playback speed.
- Pitch preservation.
- Equalizer.
- Gain.
- Compression.
- Speech enhancement.
- Optional DSP functionality.

### BOOK08 — Smart audiobook functionality

- Sleep timer.
- Smart rewind.
- Bookmarks.
- History.
- Characters.
- Notes.
- Chapters.
- Control lock.

### BOOK09 — Library management and statistics

- Queue.
- Favorites.
- Statistics.
- Metadata editing.
- Cover search.
- Subtitles.

### BOOK10 — System integration

- MPRIS2.
- Background playback.
- Lockscreen controls.
- Multimedia controls.
- Audio interruptions.
- Device routing.
- Optional mobile sensors.

### BOOK11 — Advanced integrations

- Casting.
- Mini-player.
- Backup and restore.
- Portable synchronization.
- Opus conversion.
- Optional intelligent features.

### BOOK12 — Performance and security

- CPU profiling.
- Memory profiling.
- UI responsiveness.
- Audio stability.
- Security audit.
- Resource optimization.

### BOOK13 — Packaging and CI

- RPM.
- DEB.
- Flatpak.
- Nuxel packaging.
- x86_64 builds.
- ARM64 builds.
- CI tests.

### BOOK14 — Final verification

- End-to-end testing.
- Regression testing.
- Documentation.
- Release notes.
- Known limitations.
- Deployment guide.
- Production acceptance report.

Maintain a structured implementation report for every stage.

Do not mark a stage complete if critical requirements remain broken.

---

## 45. Production acceptance criteria

The application is not considered production-ready until the following core requirements have been verified:

- Application builds successfully.
- Application starts successfully.
- Correct application name is displayed.
- Correct provided icon is installed.
- Folder-based library works.
- Existing audiobook folder structures are recognized.
- Single-file audiobooks play correctly.
- Multi-file audiobooks play correctly.
- Chapter ordering is correct.
- Embedded chapter navigation works.
- Progress is independently saved for every audiobook.
- Exact listening positions are restored reliably.
- Switching books does not lose progress.
- Application restart does not lose progress.
- Crash recovery works.
- Playback speed works with pitch preservation.
- Smart rewind works.
- Sleep timer works.
- Bookmarks work.
- Playback history works.
- Character management works.
- Metadata and cover management work.
- Statistics work.
- Queue and favorites work.
- Backup and restore work.
- Mobile interface works.
- Desktop interface works.
- Background playback works.
- MPRIS controls work.
- Supported audio output devices work.
- No mandatory internet connection is required.
- No Android dependency exists.
- No unrelated Nuxel application is modified.
- Automated tests pass.
- RPM package builds and installs successfully.
- ARM64 build succeeds.
- x86_64 build succeeds.
- Documentation is complete.

Maintain a separate compatibility matrix for hardware-dependent and optional functionality, including casting, shake detection, AI integration, lockscreen integration and individual audio routes.

Use these statuses:

- PASS — tested successfully.
- FAIL — tested and failed.
- PARTIAL — implemented with known limitations.
- BLOCKED — external dependency or hardware limitation.
- NOT TESTED — implementation exists but has not been verified.

Never convert a BLOCKED or NOT TESTED item into PASS simply because the code compiled.

---

## 46. Final delivery

Deliver:

1. Complete application source code.
2. Native GTK graphical interface.
3. Fully implemented playback engine.
4. Database and migrations.
5. Application icon integration.
6. Automated tests.
7. Native Nuxel packaging.
8. Fedora RPM package.
9. Debian package.
10. Flatpak manifest and validated build where feasible.
11. x86_64 build artifacts.
12. ARM64 build artifacts.
13. Installation documentation.
14. User manual.
15. Developer documentation.
16. Architecture documentation.
17. Troubleshooting guide.
18. Security report.
19. Performance report.
20. Feature compatibility matrix.
21. Known limitations.
22. Release notes.
23. SHA-256 checksums.
24. Final implementation report.
25. Live Nuxel deployment instructions.
26. Rollback instructions.

Create documentation files where appropriate, including:

```text
README.md
ARCHITECTURE.md
BUILD.md
INSTALL.md
USER_GUIDE.md
MIGRATION.md
SECURITY.md
PERFORMANCE.md
TESTING.md
FEATURE_MATRIX.md
CHANGELOG.md
FINAL_REPORT.md
DEPLOY_NUXEL.md
```

If an existing repository convention uses different documentation locations, follow that convention.

When Git repository access is available:

- Work on the dedicated feature branch.
- Commit each completed logical stage.
- Use clear commit messages.
- Push the completed feature branch.
- Create a pull request against the appropriate main branch.
- Include test evidence and acceptance criteria in the pull request.
- Do not merge the pull request automatically.

Do not create a production release tag until the production acceptance criteria have been met.

---

## 47. Final instruction

Begin by analyzing the existing repository to the maximum necessary technical detail.

Then implement the complete application through the stages described above.

Do not stop after creating a project skeleton.

Do not deliver a superficial music player renamed to an audiobook player.

The application must be purpose-built for serious audiobook listeners, with the same practical functionality that makes Smart AudioBook Player valuable, while providing a genuinely native, efficient and polished Linux experience.

Prioritize reliability, accurate playback positions, battery efficiency, offline operation, simplicity, accessibility and maintainability.

When encountering a difficult technical problem, investigate its root cause and implement the correct solution rather than hiding it behind a workaround.

Clearly document hardware-dependent features that cannot be verified without access to the physical Nuxel phone or external devices.

The ultimate objective is:

**Nuxel Book Player — a comprehensive, fast, privacy-friendly, production-grade native Linux audiobook player for smartphones and desktops, with no Android dependencies and no premium feature restrictions.**

Execute the mission.
