<p align="center">
  <img src="assets/org.nuxel.Amp.png" alt="Nuxel Amp logo" width="192">
</p>

# Nuxel Amp v0.2.9 — Cross-platform developer preview

Native GTK4 classic-cyan audio player for Nuxel and Fedora, with Windows and macOS port sources. This preview
retains Python/PyGObject with native GTK/GStreamer; Rust migration is
**not completed** because this build environment has no Rust toolchain.
There is no PWA/browser runtime or Android userspace dependency.

## Install / upgrade
```
sudo dnf install ./nuxel-amp-0.2.9-1.noarch.rpm
nuxel-amp
```
Unsigned, architecture-independent development RPM. Fedora's normal
dependency resolution is needed. GTK/GStreamer runtime and actual RPM
installation have not been tested in this build environment. The project
owner reported v0.2.0 working on Nuxel; v0.2.7 still needs a device check. Run as the
graphical user, not root. Quit the old player before upgrading.

Nuxel only: optional launcher registration:
```
python3 /usr/share/nuxel-amp/register-nuxel-launcher.py
sudo python3 /usr/share/nuxel-amp/register-nuxel-launcher.py --apply
```
Only apply if dry run identifies the expected launcher registry. This does
not modify the security registry or audio policy. If the previous release
was registered, the existing registration remains usable.

## v0.2.8 — Live visualizers and desktop UX
- Drop local audio or M3U/M3U8 files onto the playlist to append and play.
- F11 or Fullscreen toggles the player window; Ctrl+F11 opens Visualizer Studio, Escape exits.
- Both classic and Studio modes now use a bounded real PCM FFT and a 20 Hz UI timer independent of GStreamer spectrum message boxing. All 14 presets remain.
- macOS PKG permissions and GStreamer dylib relocation fixes; native CI must verify them.
- Windows Authenticode signing is optional through an owner-provisioned trusted certificate; unsigned preview builds may be blocked by Smart App Control.
- Previous v0.2.7 Fedora/Windows CI passed, both macOS PKG jobs failed permission verification. v0.2.8 results pending.

## v0.2.7 — Native desktop integration and release CI

- Windows SMTC and macOS Now Playing native bridge sources publish track,
  status and position and queue transport commands for the GTK main thread.
- Optional native system-idle sleep prevention while playing; display sleep
  is not inhibited. Linux MPRIS and existing suspend policy remain intact.
- Desktop per-user file lock prevents concurrent writes; forwarding files to
  an existing instance and file associations remain pending.
- All fourteen Studio presets, five compact modes, DSP, library and Nuxel
  lock-screen companion remain unchanged. No browser runtime.
- GitHub Actions now includes Windows x64, macOS arm64/Intel, Fedora RPM and
  tag-triggered draft release assembly with installer smoke checks and checksums.

| Platform | Target delivery | Verification |
| --- | --- | --- |
| Fedora / Nuxel | noarch RPM | native Fedora CI passed on 5cb10d5; physical installation pending |
| Windows x64 | EXE and MSI | native EXE/MSI build and install gate passed on 5743714 |
| macOS arm64 / x86-64 | DMG and PKG | Intel DMG probe passed on 5743714; PKG install path failed; ARM64 cancelled |

See [desktop build and installation guide](packaging/desktop/README.md) and
[CI implementation prompt](docs/BUILD-DESKTOP-WORKFLOWS.md). Native installers
are **not included**; the Linux build host lacks Windows and Apple SDKs and
cannot execute native tests. Signing requires owner credentials. Native media
keys, OS Now Playing visibility, actual audio sinks, physical sleep behavior and
clean-machine verification must be checked before claiming production support.

## v0.2.5 — Beyond the Vortex
- Six additional original fullscreen presets: **Event Horizon**, **Cyber Grid**,
  **Quantum Bloom**, **Gravity Well**, **Acid Kaleidoscope**, **Pulse Nebula**.
- Fourteen Studio presets in total, plus the five compact modes and Off.
  Existing preset names, ordering, selection, library and settings are retained.
- New effects use live PCM, spectrum and smoothed energy, with bounded vector
  geometry and a two-pass neon stroke (no shader or framebuffer feedback).
- The optional lock-screen companion now recognizes all 14 presets and draws
  simplified, compact versions of the six additions. Upgrade the host using
  `upgrade-024-to-025.patch`, and replace `amp-lockscreen.js`. Old host versions
  cannot show the six new effects until upgraded; playback controls still work.
- Reproduce rendered samples with `python tools/render_studio_previews.py OUTDIR`
  (requires pycairo or cairocffi). Samples use generated test signals, not live
  music or a running GTK window. CPU/battery performance remains to be measured.

## v0.2.4 — Visualizer Studio
- Press **Visualizer** or **F11** for an immersive canvas. Tap the canvas or
  move the mouse to show preset picker, Back, seek, previous, play/pause,
  next and stop controls. They hide after four seconds; Escape/F11 exits.
  MENU → Auto-hide fullscreen controls disables this behavior.
- Eight original presets: Neon Vortex, Plasma Tunnel, Electric Oscilloscope,
  Spectrum City, Bass Reactor, Laser Lissajous, Aurora Trails, Retro Waterfall.
  Uses the real 24-band FFT and bounded 128-sample mono PCM waveform via a
  leaky, nonblocking GStreamer tap. Laser Lissajous uses a mono delay embedding.
  CPU-rendered Cairo; no mandatory OpenGL/Android/third-party preset engine.
  These are original effects, not actual MilkDrop/AVS/Poweramp preset support.
- MENU → Lock-screen visualizer opts in to short PCM/FFT frame sharing over
  the graphical user session D-Bus. Off by default. Nuxel companion patch is
  needed; lock-screen canvas is compact, not a replacement for authentication.
  The lease expires after 1.2 seconds without requests (plus up to 250ms timer).
  The lock-screen companion polls at up to 10 Hz only while visible/playing.
  Other processes on the same user bus can request the opted-in frame; this is
  not a security boundary or general audio capture interface. No metadata or paths.
- Existing classic VIS modes and local library preserved. No v0.2.3 source was
  supplied, so this release is based on the available v0.2.2 archive.

## v0.2.2 — visualizations and lock-screen playback
- Tap the mini analyzer to cycle Classic bars, Peak hold, Mirror, Waterfall,
  Radial and Off. Press **VIS** (or Ctrl+V) to open the larger visualizations
  panel and choose a mode. The same real GStreamer 24-band FFT drives both
  displays at up to 20 Hz; no randomly animated dummy bars. Off, inactive,
  unmapped and standard screensaver-locked windows stop analyzer messages.
  The analyzer itself is still in the DSP chain. These compact VIS modes are spectrum-based; the new fullscreen Studio adds PCM.
- Play/paused tracks hold the application alive independently of the visible
  window. MENU → Hide player keeps playback and MPRIS running. Stop or Quit
  releases the playback hold. Standard session MPRIS controls do not require
  the player window to be visible or focused.
- MENU → Prevent suspend while playing defaults on; it requests only the GTK
  SUSPEND inhibitor, not IDLE or lock prevention. Released on pause/stop/quit,
  configurable for battery use. A backend refusing the request is reported;
  it cannot override Nuxel kernel suspend or a forced OS sleep. Test both
  screen lock and screen-off on hardware.
- Phosh/desktop MPRIS clients can discover `org.mpris.MediaPlayer2.NuxelAmp`.
  The custom Nuxel Home lock screen in the supplied repository has no MPRIS
  consumer. A **separate, optional OS-side companion patch** is included in
  `packaging/nuxel/lockscreen/`; simply installing the RPM does not install a
  widget on that custom lock screen. See its README for application and tests.
- The 0.2.1 undecorated layout, local library, settings, EQ and app ID remain.

## v0.2.1 changes
- Undecorated main GTK window: no extra system title bar or close button.
- Removed the redundant internal main-player title strip (including its minimize/hide buttons), reclaiming vertical space.
- The playback display now sits at the top. Equalizer and Playlist headers, mascot assets, transport, menu, and adaptive layout are unchanged.
- The app still cooperates with Nuxel's navigation and retains its bottom safe area; no forced fullscreen mode or system-panel changes.
- Quit via MENU → Quit Nuxel Amp or Ctrl+Q. Desktop window management remains available through the compositor's shortcuts.
- Existing library, queue, app ID, configuration and launcher registration remain unchanged.

## v0.2.0 changes
- Width-dependent desktop stack / mobile fixed player with selectable EQ and playlist.
- Classic Cyan seven-segment display, existing mascot and beveled skin.
- Virtualized playlist with 20,000-entry limit; SQLite FTS5 with migration and fallback.
- Optional background incremental local tag discovery with GstPbutils (where available).
- No visible-position timer or spectrum messages when player is inactive; DSP
  analysis itself is not bypassed.
- Optional read-only call-state adapter; automatically pauses on confirmed
  boolean active state. Auto-resume defaults off and is cancelled by manual
  pause/stop or loss of provider. No hardware route changes.
- Runtime GStreamer element diagnostics in MENU.
- Native package manifest template, Flatpak follow-up notes.
- All existing local playback, EQ, MPRIS, shuffle, repeat, M3U8 and library features.

## Optional telephony provider
The recovered Nuxel repository documents `nl.nuxel.Radio1`, but the current
call-state ABI could not be recovered from the truncated archive. Do not
guess a property or create a fake system service. On the phone verify the
service, path, interface, boolean property, and read permissions with
`busctl --system list` and `busctl --system introspect SERVICE PATH`.
If the service has an authoritative boolean property that is true for
incoming/outgoing/active calls and false only when all calls finish,
quit the player and add the following object to
`~/.local/share/nuxel-amp/state.json` (or `$XDG_DATA_HOME/nuxel-amp/state.json`):
```
"call_source": {
  "bus": "system",
  "name": "VERIFIED_SERVICE",
  "path": "/VERIFIED/PATH",
  "interface": "VERIFIED_INTERFACE",
  "property": "VERIFIED_BOOLEAN_PROPERTY"
},
"resume_after_call": false
```
Use JSON syntax including comma placement. The adapter will not start the
service, write properties or send modem commands. It only subscribes to
property changes. A provider with a different ABI needs an explicit adapter
and device testing. No call awareness is claimed out of the box. On Fedora
the app runs without a Nuxel service.

## Tests
```
python3 -m unittest discover -s tests -v
```
Build conventional unsigned RPM on Fedora using the included spec:
```
mkdir -p ~/rpmbuild/{SOURCES,SPECS}
cp nuxel-amp-0.2.9.tar.gz ~/rpmbuild/SOURCES/
cp packaging/nuxel-amp.spec ~/rpmbuild/SPECS/
rpmbuild -ba ~/rpmbuild/SPECS/nuxel-amp.spec
```
Install the required build dependencies on Fedora first.

## GitHub Actions
Push this source tree (including `.github/workflows/`) to the repository. Branch builds upload native installers when successful; the green merged `main` build creates the immutable `v0.2.8` tag and unsigned prerelease draft only if every required job and artifact gate passes. A manual/tag rerun cannot move an existing tag or overwrite an existing release.
The Fedora 43 workflow runs unit tests and a new Xvfb/private-session-D-Bus GTK/GStreamer smoke test, validates the desktop file, builds the
noarch RPM and SRPM using `rpmbuild`, and uploads checksums and packages under
**Actions → Build Nuxel Amp — Linux, Windows and macOS → Artifacts**. The Fedora build may include the
`.fc43` release suffix; install the actual downloaded binary RPM filename.

## Still open (all releases)
Rust/Cargo/Meson conversion, exact visual comparison, runtime GTK smoke test,
actual GStreamer playback/codec checks, Nuxel call ABI, physical phone tests,
screen-off/suspend behavior, custom Nuxel lock-screen patch compilation/deployment, performance measurements, album artwork cache,
event-driven filesystem monitoring, interchangeable skins, radio streaming,
startup voiceover, signed native `.nuxel` and Flatpak builds. No performance
target or physical-device outcome is asserted as measured.
