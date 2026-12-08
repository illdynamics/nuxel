# Changelog

## 0.9.11 — 2026-12-08

### Fixed: silent music / dead Play button (live S10+)
- Remove the `audiodynamic` mode=1 limiter (digital silence on this image) and
  use the verified compressor settings; remove the in-chain `spectrum` element
  that stalled sink caps negotiation (visualisation already uses the PCM tap).
- `Engine.play()` rebuilds a torn-down pipeline from the selected URI instead of
  flipping a dead pipeline; `Amp.play()` always (re)starts/resumes and loads the
  selected track when nothing is live.
- Re-opening a file that is already queued selects and plays it instead of
  appending a duplicate entry that never starts (opening
  `/home/nuxel/Music/id-skankout338-2026-10-23.mp3` did exactly that).
- Verified live: audible playback of the real id-skankout MP3 through the
  built-in speaker, MPRIS Playing, progress advancing, pause/resume.

### Tests
- 11 headless tests pass on the device (aarch64/Python 3.14), including new
  `tests/test_media_regressions.py` (silent limiter, no spectrum, Play recovery,
  queue de-duplication, stream naming).

## 0.9.10 — 2026-12-07

- Mobile-first layout: clamp the default window to the 360 dp S10+ viewport
  (was 550x820), make the seek/volume/balance sliders never underflow their
  minimum width, and lay out SHUFFLE/REPEAT/EQ/MENU/VIS as a wrapping flow so
  the transport row no longer clips off-screen at phone widths.
- Fix silent playback and the unresponsive play button on the live S10+: replace
  the playbin3 engine with an explicit uridecodebin -> DSP -> pipewiresink
  pipeline and move all blocking GStreamer calls to a worker thread.
- Default to the native `audiodynamic` limiter; the custom `amp_limiter`
  BaseTransform element fails caps negotiation for 44.1 kHz F32LE
  (`not-negotiated -4`) and halted every stream.
- Track playback position from monotonic time because `pipewiresink` does not
  propagate a clock on this image (GStreamer `query_position` stays 0).

## 0.2.7 — 2026-12-02
- Add Windows C++/WinRT SMTC and macOS Objective-C++ Now Playing bridge sources.
- Add native sleep prevention and per-user desktop data lock.
- Add native Actions matrix, installed-bundle probes and gated draft releases.
- Preserve Linux engine, Nuxel integration and all 14 Studio presets.
- Native compilation, signing, installer creation and hardware testing remain unverified.

## 0.2.6 — 2026-12-02
- Add Windows and macOS desktop portability boundary and frozen app entry point.
- Handle Windows drive letters, local file URIs and Unicode playlists.
- Preserve Linux chrome, MPRIS, lock-screen companion, DSP and all 14 Studio presets.
- Add native desktop window controls, focused media-key handling and data directories.
- Add PyInstaller, Inno Setup, WiX MSI, macOS DMG/PKG build recipes and runtime probe.
- Add cross-platform tests and a CI implementation prompt. Native desktop builds,
  signing, global media controls and physical testing remain pending.

## 0.2.5 — 2026-12-02
- Add six original fullscreen Studio presets: Event Horizon, Cyber Grid,
  Quantum Bloom, Gravity Well, Acid Kaleidoscope and Pulse Nebula.
- Keep all eight previous Studio presets and five compact modes, preserving IDs.
- Extend the optional lock-screen renderer and host allowlist to all 14 presets.
- Add a v0.2.4-to-v0.2.5 OS companion upgrade patch, geometry regression tests,
  reproducible rendered previews and updated RPM/AppStream metadata.
- No changes to authentication, audio routing, playback engine or suspend policy.

## 0.2.4 — 2026-12-02
- Dedicated fullscreen Visualizer button and F11/Escape navigation.
- Eight original FFT/PCM-reactive presets and bounded waveform history.
- Auto-hiding playback/seek controls, persistent preset and settings.
- Optional lock-screen visualization via session-bus frame lease, updated
  Nuxel Home companion and no automatic OS changes from RPM.
- Extended runtime smoke tests; release metadata and packaging updated.
- Based on available 0.2.2 source; no independent 0.2.3 changes merged.

## 0.2.2 — 2026-12-02

- Add five real-spectrum visualizers, Off, a larger VIS panel, and mode persistence.
- Keep playback alive while hidden; improve MPRIS status and control updates.
- Configurable playback-only suspend inhibition; no idle or lock inhibitor.
- Add optional Nuxel Home lock-screen play/pause companion patch, not automatically installed.
- Add seven unit tests and a Fedora GTK/GStreamer/MPRIS runtime smoke gate.
- Preserve the undecorated main window and existing library.
- Bump RPM, application, AppStream and native-manifest metadata.

The on-device lock screen, suspend behavior and graphical runtime still need verification.

## 0.2.1 — 2026-12-02

### Fixed
- Removed GTK/compositor decorations from the main application window.
- Removed the redundant internal player title strip and its minimize/hide buttons, leaving more vertical room for playback controls and playlists.
- Kept the Equalizer and Playlist headers and the existing bottom navigation safe area.

### Packaging
- Updated all active release version metadata to 0.2.1.
- Retained the Fedora 43 GitHub Actions RPM/SRPM build workflow.
- Added two source-level window-decoration regression tests.

No playback, media library, configuration format or application ID changes.
Use MENU → Quit Nuxel Amp or Ctrl+Q to exit. Actual screen fit remains subject to device/window-manager verification.

## 0.2.0

Adaptive mobile and desktop player, seven-segment clock, virtualized 20,000-track playlist, SQLite FTS5, metadata scanning and optional call-state observer. See README.md and BUILD-REPORT.md for details and limitations.
