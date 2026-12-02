# Nuxel Amp v0.2.2 — Developer preview

Native GTK4 classic-cyan audio player for Nuxel and Fedora. This preview
retains Python/PyGObject with native GTK/GStreamer; Rust migration is
**not completed** because this build environment has no Rust toolchain.
There is no PWA/browser runtime or Android userspace dependency.

## Install / upgrade
```
sudo dnf install ./nuxel-amp-0.2.2-1.noarch.rpm
nuxel-amp
```
Unsigned, architecture-independent development RPM. Fedora's normal
dependency resolution is needed. GTK/GStreamer runtime and actual RPM
installation have not been tested in this build environment. The project
owner reported v0.2.0 working on Nuxel; v0.2.2 still needs a device check. Run as the
graphical user, not root. Quit the old player before upgrading.

Nuxel only: optional launcher registration:
```
python3 /usr/share/nuxel-amp/register-nuxel-launcher.py
sudo python3 /usr/share/nuxel-amp/register-nuxel-launcher.py --apply
```
Only apply if dry run identifies the expected launcher registry. This does
not modify the security registry or audio policy. If the previous release
was registered, the existing registration remains usable.

## v0.2.2 — visualizations and lock-screen playback
- Tap the mini analyzer to cycle Classic bars, Peak hold, Mirror, Waterfall,
  Radial and Off. Press **VIS** (or Ctrl+V) to open the larger visualizations
  panel and choose a mode. The same real GStreamer 24-band FFT drives both
  displays at up to 20 Hz; no randomly animated dummy bars. Off, inactive,
  unmapped and standard screensaver-locked windows stop analyzer messages.
  The analyzer itself is still in the DSP chain. These are spectrum-based
  effects, not a PCM oscilloscope or MilkDrop/AVS preset engine.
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
cp nuxel-amp-0.2.2.tar.gz ~/rpmbuild/SOURCES/
cp packaging/nuxel-amp.spec ~/rpmbuild/SPECS/
rpmbuild -ba ~/rpmbuild/SPECS/nuxel-amp.spec
```
Install the required build dependencies on Fedora first.

## GitHub Actions
Push this source tree (including `.github/workflows/rpm.yml`) to the repository.
The Fedora 43 workflow runs unit tests and a new Xvfb/private-session-D-Bus GTK/GStreamer smoke test, validates the desktop file, builds the
noarch RPM and SRPM using `rpmbuild`, and uploads checksums and packages under
**Actions → Build Fedora RPM → Artifacts**. The Fedora build may include the
`.fc43` release suffix; install the actual downloaded binary RPM filename.

## Still open
Rust/Cargo/Meson conversion, exact visual comparison, runtime GTK smoke test,
actual GStreamer playback/codec checks, Nuxel call ABI, physical phone tests,
screen-off/suspend behavior, custom Nuxel lock-screen patch compilation/deployment, performance measurements, album artwork cache,
event-driven filesystem monitoring, interchangeable skins, radio streaming,
startup voiceover, signed native `.nuxel` and Flatpak builds. No performance
target or physical-device outcome is asserted as measured.
