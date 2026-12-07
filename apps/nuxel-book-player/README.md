# Nuxel Book Player — development candidate 0.1.0

Native GTK4/PyGObject, GStreamer and SQLite; same stack as existing Nuxel Amp and Performance Center, but separate application and storage. No Android/WebView, system daemon, kernel or global audio/graphics changes. Baseline main cb633347 (PERF18V).

## Build and run
Fedora: install python3-gobject, gtk4, gstreamer1, gstreamer1-plugins-base and gstreamer1-plugins-good (additional codecs as needed). Debian: python3-gi, gir1.2-gtk-4.0, gir1.2-gstreamer-1.0, gir1.2-gst-plugins-base-1.0, gstreamer1.0-plugins-base, gstreamer1.0-plugins-good; optional bad/ugly/libav depending on desired formats.
From this directory:
```
make check
python3 -m bookplayer.app
make install DESTDIR=/tmp/bookplayer-stage
```
Installation deliberately fails until owner artwork is present at ../../assets/app-icons/nuxel-bookplayer-applogo.png. Do not invent a substitute. Validate dimensions and install into matching hicolor directory. Standalone source distribution must include the same unmodified icon. Run as session user. Use normal Nuxel deployment and package paths; do not overwrite registry or security policy.

## Scope / status
This is an incomplete development candidate, NOT production v1.0.0. Implemented source (not runtime-tested here): non-destructive folder scanning, numbered disc grouping, natural sort, SQLite progress, GStreamer playbin, file transitions, cross-file relative seek after duration discovery, speed presets with scaletempo, basic mobile library filters, local cover, sleep timer, bookmarks, seek history, manual position entry, whole-book seek mode, an initial MPRIS2 adapter, optional hide-window playback, RPM spec and opt-in launcher registration. GTK/GStreamer runtime unavailable in authoring environment. Test suite provided but remote execution required. No claim of Smart AudioBook Player binary sidecar parsing.

Remaining: race-safe asynchronous seek/state transitions, actual GTK/GStreamer and audio verification, embedded chapters, mature adaptive UI/virtualized library, metadata extraction/editing, migration fixtures, advanced DSP, MPRIS2 conformance and real lockscreen tests, output switching and call/suspend integration, robust background lifecycle, timer extensions/fade/sensors, character/notes UI, full history, statistics, queue/favorites UI, transcript, backup/restore, conversion, casting, optional AI, accessibility/i18n, RPM build and install, DEB/Flatpak, canonical launcher/rootfs integration, CI and device tests. Full owner BOOK01–BOOK14 specification is the acceptance authority. Do not tag or merge until all mandatory gates are satisfied; optional hardware-dependent features need explicit compatibility statuses.

## Storage
XDG_DATA_HOME/nuxel-bookplayer/library.sqlite3, fallback ~/.local/share. Never write into audiobook folders. Database uses WAL, foreign keys, schema version and full synchronous transactions. Progress keyed by canonical folder path, so relocation reconciliation is still outstanding. Preserve database on upgrade/uninstall.
