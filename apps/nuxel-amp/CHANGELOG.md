## 0.9.9-beta — 2026-12-03
- APP-AMP-MULTIMEDIA-05 complete to the extent physically verified: canonical
  0-200% media volume through one shared Nuxel authority, one-time persistent
  consent, hardware-key state machine, extended-volume OSD, single gain stage
  with a look-ahead + LIMITER peak guard (offline ceiling verified at -1 dBFS).
- Lockscreen card always present for an active session, persisted viz modes
  (Spectrum/Peak/Mirror/Scope/Off), frame lease and display-off release.
- Persistent Quick Settings media card with artwork/progress/capability-aware
  controls, swipe + Clear All protection and a permanent enable/disable.
- Owner app icon (assets/nuxel-amp-appicon.png) at all hicolor sizes; desktop
  visibility fix (visible-page shortcut).
- Known open issue: live audio-reactive bars on the lockscreen (playbin3 filter
  PCM tap silent on this GStreamer build).

# Changelog

## 0.2.9 — 2026-12-03
- APP-AMP-MULTIMEDIA-05: lockscreen audio-reactive visualizations (compact
  spectrum/oscilloscope/off) via the shared 24-band PCM FFT + 128-sample waveform.
- System-wide 0-200%% controlled media volume with one-time persistent consent,
  route safety and a soft-knee `audiodynamic` limiter (F32 gain 1..2, ratio 20,
  threshold 0.85).  No double amplification: sink stays 0..100%%.
- Persistent, non-dismissible Quick Settings media card with a permanent
  enable/disable preference (MPRIS org.nuxel.Amp.Media1.ShowQuickSettingsPlayer).
- App icon from the owner-provided nuxel-amp-appicon.png (hicolor 512px + sizes).
- Wire lock-controls bridge namespace (status/play/pause/next/previous/frame) and
  ship the lockscreen companion into the Nuxel Home PWA.


## 0.2.8 — 2026-12-02
- Fix frozen visualizers with a real PCM FFT and independent 20 Hz update timer on all platforms.
- Native local file drag/drop on playlist; fullscreen button, F11, Ctrl+F11 Studio and Escape.
- Normalize macOS app and PKG payload permissions, resolve copied GStreamer dylib dependencies.
- Unified CI and immutable v0.2.8 draft release gate; native builds pending.
- Add optional Windows signing and binary trust evidence. Trusted signing requires owner credentials.


## 0.2.7 — 2026-12-02
- Add Windows C++/WinRT SMTC and macOS Objective-C++ Now Playing bridge sources.
- Add native sleep prevention and per-user desktop data lock.
- Add native Actions matrix, installed-bundle probes and gated draft releases.
- Preserve Linux engine, Nuxel integration and all 14 Studio presets.
- Fedora and Windows native CI passed on 5743714. Intel DMG verified; PKG install destination failed; ARM64 cancelled on that run.
- Disable macOS PKG relocation, check real installation destination and receipt, capture installer diagnostics, and create the v0.2.7 draft from a green main build without replacing tags.
- Consolidate Fedora, Windows x64 and both macOS architectures into one Actions run; tag-only draft assembly remains gated.
- Fix desktop smoke playback pacing and PCM sampling; retain real waveform assertion and installer gates.
- Developer ID/Authenticode signing and physical hardware testing remain pending.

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
