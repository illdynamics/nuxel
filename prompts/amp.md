# NUXEL AMP v0.2.2 — BACKGROUND PLAYBACK, LOCKSCREEN MEDIA CONTROLS AND LIVE VISUALIZATIONS

**Mission ID:** APP-AMP-LOCKSCREEN-04  
**Project:** Nuxel Native Mobile Linux OS  
**Target:** Samsung Galaxy S10+ / beyond2lte  
**Application:** Nuxel Amp  
**Target application version:** v0.2.2  
**Execution mode:** Autonomous installation, implementation, compilation, deployment, physical verification and iterative repair.

---

# 1. PRIMARY DIRECTIVE

You are acting as the principal Linux mobile multimedia, GTK, GStreamer, D-Bus, MPRIS and Nuxel lockscreen integration engineer.

The 3.5 mm analogue headphone jack is now working on Nuxel.

The owner currently has analogue headphones connected to the phone.

These headphones do not contain a microphone.

A new Nuxel Amp v0.2.2 RPM is available in the current repository directory.

This version introduces old-school media player visualizations inspired by classic Winamp.

Your assignment is to:

1. Upgrade the installed Nuxel Amp application using the supplied v0.2.2 RPM.
2. Launch the upgraded application.
3. Play the supplied Ill Dynamics MP3 through the connected analogue headphones.
4. Verify that the new visualizations work.
5. Ensure music continues playing when Nuxel Amp is backgrounded.
6. Ensure music continues playing when the device is locked.
7. Ensure music continues playing when the physical display is switched off.
8. Integrate Nuxel Amp media controls into the actual Nuxel lockscreen.
9. Allow the owner to pause and resume playback without unlocking the device.
10. Allow optional live Winamp-style visualizations on the lockscreen.
11. Preserve battery efficiency and existing lockscreen security.
12. Physically verify the complete implementation.

This is an implementation assignment, not a planning assignment.

Make the necessary changes, compile, deploy and test them on the actual handset.

---

# 2. CURRENT TEST ENVIRONMENT

The current repository directory contains:

- Nuxel Amp v0.2.2 RPM.
- The following music file:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

The owner currently has working 3.5 mm headphones connected.

Use the supplied RPM and exact MP3 file.

Do not download a different version of Nuxel Amp.

Do not substitute another music file for final acceptance testing.

Do not accidentally install an x86_64 RPM on the ARM64 handset.

The expected output route is:

```text
Nuxel Amp
    ↓
Existing native Linux audio backend
    ↓
Canonical Nuxel audio routing
    ↓
Internal audio codec
    ↓
3.5 mm headphone jack
```

Preserve the newly working analogue audio implementation.

---

# 3. NON-NEGOTIABLE GUARDRAILS

Preserve:

- Working 3.5 mm headphone audio.
- Automatic headphone detection.
- Internal microphone functionality.
- Existing USB-C audio implementation.
- Existing Bluetooth audio implementation.
- LTE.
- SMS.
- Native telephony.
- Existing call audio improvements.
- Nuxel Phone.
- Existing Nuxel security provider.
- Existing PIN and pattern unlock behavior.
- Existing lockscreen.
- Existing canonical navdock and statusbar.
- Existing user files and playlists.
- Existing repository changes.

Do not:

- Replace the entire lockscreen.
- Introduce another competing lockscreen.
- Reintroduce legacy navdock or topbar implementations.
- Disable device locking.
- Disable screen timeout.
- Disable system security.
- Disable SELinux.
- Keep the physical display permanently illuminated.
- Disable suspend globally.
- Introduce Android userspace dependencies.
- Introduce another audio server.
- Introduce another competing media player daemon.
- Flash BOOT, DTB, DTBO or other partitions.

The device must remain genuinely locked while media controls are available.

Media controls must never become an authentication bypass.

---

# 4. PHASE 00 — BASELINE AND SOURCE AUDIT

Inspect the current repository and live handset.

Record:

- Nuxel version.
- Repository revision.
- Installed Nuxel Amp version.
- Available Nuxel Amp RPM files.
- RPM architecture.
- RPM dependencies.
- Current Nuxel Amp source availability.
- Actual audio playback backend.
- Actual visualization implementation.
- Current audio routing state.
- Current MPRIS implementation, if any.
- Actual Nuxel lockscreen implementation.
- Current screen-off behavior.
- Current suspend behavior.
- Current session lifecycle.

Search the repository for:

```text
nuxel-amp
MPRIS
org.mpris.MediaPlayer2
GStreamer
PipeWire
PulseAudio
ALSA
spectrum
visualizer
visualization
FFT
waveform
lockscreen
screen-lock
screen-off
suspend
logind
inhibitor
idle
DPMS
media-session
playback-status
```

Inspect the actual production paths.

Do not assume that historical or archived implementations are still active.

Determine whether v0.2.2 already implements any required functionality before writing replacement code.

---

# 5. PHASE 01 — UPGRADE NUXEL AMP TO v0.2.2

Locate the supplied RPM in the current directory.

Inspect the package before installation:

```bash
find . -maxdepth 1 -type f -iname '*nuxel*amp*0.2.2*.rpm'
```

After identifying the correct package:

```bash
rpm -qpi "$RPM"
rpm -qpl "$RPM"
rpm -qpR "$RPM"
rpm -qp --qf '%{NAME} %{VERSION}-%{RELEASE} %{ARCH}\n' "$RPM"
sha256sum "$RPM"
```

Determine the actual handset architecture:

```bash
uname -m
```

Verify compatibility.

Back up the existing installed version and relevant application configuration where practical.

Preserve:

- User playlists.
- Music library.
- Volume preferences.
- Application settings.
- Existing playback preferences.

Transfer the RPM to the handset if necessary.

Verify its SHA-256 after transfer.

Review the package transaction before installation.

Install or upgrade using the appropriate native Fedora package manager.

For example:

```bash
sudo dnf install "$RPM"
```

Use the actual resolved RPM path.

Do not use `--nodeps` or blindly force incompatible package installation.

Verify:

- Installed version is v0.2.2.
- Correct executable is installed.
- Correct desktop entry is installed.
- Required dependencies are available.
- Application launches.
- No obsolete executable remains active.
- No duplicate Nuxel Amp processes remain.

If the supplied RPM is incompatible, locate the corresponding v0.2.2 source and build a compatible native package.

Do not silently substitute an older version.

---

# 6. PHASE 02 — START ACTUAL MUSIC PLAYBACK

Locate:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

Verify:

- File exists.
- File is readable.
- MP3 format is valid.
- Audio duration is available.
- File integrity is preserved.

Transfer the file to the handset if necessary.

Quote the filename correctly.

Do not modify the original music file.

Do not commit the music file into Git.

Launch Nuxel Amp within the existing graphical user session.

Do not launch it as root.

Open the supplied MP3 using the actual application interface.

Start playback at a safe listening volume.

Verify:

- Playback position advances.
- Audio stream is active.
- Output is routed through the analogue headphones.
- Internal speaker is not playing the same stream.
- Existing headphone routing remains operational.
- The application displays the correct track information.
- Visualizations are active.

Use the existing system audio backend.

Do not hardcode a separate ALSA device inside Nuxel Amp merely to make the headphones work.

---

# 7. PHASE 03 — VERIFY THE NEW VISUALIZATIONS

Inspect the actual visualization implementation included in v0.2.2.

Determine whether it uses:

- GStreamer spectrum messages.
- PCM analysis.
- FFT.
- Audio waveform sampling.
- Cairo.
- GTK drawing areas.
- OpenGL.
- Another native implementation.

Verify that visualizations respond to the actual playing music.

Do not accept randomly animated bars as genuine audio visualization.

Verify:

- Spectrum changes with the music.
- Visualization responds to silence.
- Visualization responds to pause.
- Visualization resumes correctly.
- Visualization remains synchronized with playback.
- Visualization does not interrupt audio.
- Visualization does not introduce excessive CPU usage.
- Visualization does not introduce audible stuttering.

Preserve the existing black and cyan Nuxel Amp styling.

If v0.2.2 contains multiple visualization modes, preserve them.

If the supplied implementation is defective, repair the actual implementation.

---

# 8. PHASE 04 — DECOUPLE PLAYBACK FROM THE APPLICATION WINDOW

Investigate whether Nuxel Amp currently ties playback lifecycle to:

- GTK window visibility.
- Window focus.
- Application foreground state.
- GTK drawing callbacks.
- Visualization callbacks.
- Application minimize events.
- Nuxel launcher state.
- Lockscreen activation.
- Screen blanking.
- Session idle state.

Playback must not stop merely because the application is no longer visible.

Implement the appropriate application lifecycle handling.

For a GTK/GApplication-based implementation, investigate application hold/release semantics and the actual media pipeline ownership.

Use the smallest correct architecture.

A separate permanent playback daemon is not required if the existing application can safely retain its playback session.

Required behavior:

```text
Nuxel Amp foreground:
    Playback continues.
    Application visualizations active.

Nuxel Amp background:
    Playback continues.
    Unnecessary application rendering stops.

Device locked, display on:
    Playback continues.
    Lockscreen media controls available.
    Optional lockscreen visualizations available.

Device locked, display off:
    Playback continues.
    All unnecessary visualization rendering stops.

Device unlocked:
    Playback continues.
    Application state remains synchronized.
```

Do not confuse closing the application explicitly with backgrounding it.

Preserve sensible explicit quit behavior.

---

# 9. PHASE 05 — IMPLEMENT OR REPAIR MPRIS2

Use the standard Media Player Remote Interfacing Specification, MPRIS2, for media control integration.

If Nuxel Amp v0.2.2 already implements MPRIS, inspect and repair it where necessary.

If it does not, implement a compliant MPRIS2 service.

Suggested service name:

```text
org.mpris.MediaPlayer2.nuxelamp
```

Use the actual existing service name if one is already established.

Required interfaces:

```text
org.mpris.MediaPlayer2
org.mpris.MediaPlayer2.Player
```

Expose applicable methods:

```text
Play
Pause
PlayPause
Stop
Next
Previous
Seek
SetPosition
```

Expose accurate properties:

```text
PlaybackStatus
Metadata
Position
Volume
CanControl
CanPlay
CanPause
CanSeek
CanGoNext
CanGoPrevious
```

Expose standard metadata where available:

```text
xesam:title
xesam:artist
xesam:album
mpris:length
mpris:trackid
mpris:artUrl
```

Do not fabricate metadata.

Use the filename as an appropriate fallback when embedded metadata is missing.

Emit correct property-change notifications.

Handle position updates according to the MPRIS specification.

Avoid emitting excessive position-change signals.

Do not expose unsupported operations as functional.

Verify through appropriate tools:

```bash
busctl --user list
```

Where available:

```bash
playerctl --list-all
playerctl --player=nuxelamp status
playerctl --player=nuxelamp metadata
playerctl --player=nuxelamp pause
playerctl --player=nuxelamp play
```

Use the actual discovered player identifier.

Verify that MPRIS controls operate the same existing playback pipeline.

Do not create a second audio stream when playback is resumed.

---

# 10. PHASE 06 — INTEGRATE THE ACTUAL NUXEL LOCKSCREEN

Inspect the current authoritative Nuxel lockscreen implementation.

Do not create a separate lockscreen window.

Do not replace the authentication interface.

Integrate a native media widget into the existing lockscreen.

The media widget must discover active MPRIS-compatible media sessions.

Prefer a generic implementation so that other compatible media applications can benefit in the future.

For this mission, Nuxel Amp is the primary tested player.

The widget must support:

- Application name.
- Track title.
- Artist information.
- Album artwork where available.
- Playback state.
- Playback progress.
- Track duration.
- Play/pause.
- Previous track where available.
- Next track where available.
- Optional visualization toggle.
- Optional visualization mode selector.

Use capability-aware controls.

If a player does not support a particular operation, hide or disable the corresponding control.

Do not display inactive controls that falsely suggest functionality.

The widget must update automatically when:

- Playback begins.
- Playback pauses.
- Playback resumes.
- Track changes.
- Playback ends.
- Player exits.
- Player restarts.
- Device locks.
- Device wakes.

Do not require the owner to unlock the phone to pause or resume music.

---

# 11. PHASE 07 — LOCKSCREEN DESIGN

Use the existing Nuxel visual identity:

- Black or near-black background.
- Cyan accents.
- Compact mobile layout.
- Old-school digital media player styling.
- Clear touch targets.
- Minimal visual clutter.
- Consistency with Nuxel Amp v0.2.2.

Suggested layout:

```text
+----------------------------------+
|              15:28               |
|       Wednesday, 2 December      |
|                                  |
|  NUXEL AMP          HEADPHONES   |
|                                  |
|  Ill Dynamics - Explode          |
|  WIP 1.04                        |
|                                  |
|  || |||||| ||||||||| ||||| ||    |
|  ||||||||||||||||||||||||||||    |
|                                  |
|  01:24 ================= 03:41  |
|                                  |
|      PREV     PAUSE     NEXT     |
|                                  |
|       VISUALIZATION: ON          |
|                                  |
|     Existing unlock interface    |
+----------------------------------+
```

This is a conceptual layout.

Adapt it to the actual available screen dimensions and existing lockscreen design.

Do not overlap:

- PIN keypad.
- Pattern unlock grid.
- Emergency controls.
- Existing lockscreen notifications.
- Existing security indicators.
- Existing clock.

The media widget must not make unlocking difficult.

When authentication controls are expanded, allow the media widget to compact or hide its visualization area.

Preserve the existing lockscreen as the authoritative security surface.

---

# 12. PHASE 08 — LIVE LOCKSCREEN VISUALIZATION ARCHITECTURE

The owner wants optional old-school Winamp-style visualizations on the lockscreen.

MPRIS2 provides playback controls and metadata, but it does not provide a standard live audio spectrum interface.

Implement a separate, narrowly scoped visualization data interface.

Prefer reusing the existing Nuxel Amp visualization analysis pipeline.

Desired architecture:

```text
                  Nuxel Amp
                      |
              Audio playback pipeline
                      |
          +-----------+-----------+
          |                       |
    Audio playback          Spectrum analysis
          |                       |
    System audio route       Compact spectrum data
          |                       |
    3.5 mm headphones        Visualization provider
                                  |
                      +-----------+-----------+
                      |                       |
                Nuxel Amp UI          Nuxel lockscreen
```

There must be only one actual music playback stream.

Do not play a duplicate copy of the track to generate lockscreen visualizations.

Do not capture the microphone.

Do not capture unrelated application audio.

Do not expose raw audio unnecessarily.

Prefer transmitting compact frequency-band magnitudes or downsampled waveform data.

Possible implementation mechanisms:

- Existing application IPC.
- A dedicated read-only D-Bus visualization interface.
- A bounded local IPC stream.
- Existing Nuxel provider infrastructure.

Choose the mechanism appropriate to the actual architecture.

If the lockscreen operates outside the player's session bus, implement a narrowly scoped bridge through the existing trusted Nuxel provider architecture.

Do not broadly expose the user session bus.

Do not introduce a high-frequency disk-writing mechanism.

Do not write a new JSON file to persistent storage for every visualization frame.

Do not continuously spawn shell commands to obtain spectrum values.

---

# 13. PHASE 09 — VISUALIZATION MODES

Preserve the visualizations included in Nuxel Amp v0.2.2.

Where practical, allow the lockscreen to display the same visualization modes using shared analysis data.

Required minimum:

- Classic spectrum analyzer.
- Waveform or oscilloscope visualization.
- Visualization disabled.

Optional modes if supported by the existing implementation:

- Peak-hold spectrum.
- Mirrored spectrum.
- Retro segmented bars.
- Stereo waveform.
- Radial spectrum.

Use the existing Nuxel black/cyan theme.

The lockscreen must provide a simple way to toggle visualizations on or off.

Persist the owner's visualization preference.

When visualization is disabled:

- Playback continues.
- Media controls remain available.
- Unnecessary spectrum processing stops when no other renderer needs it.

When visualization is enabled:

- It appears while the lockscreen is visible.
- It responds to the actual playing music.
- It pauses or settles appropriately when music pauses.
- It resumes automatically when playback resumes.

Do not create expensive new visual effects at the expense of audio stability.

---

# 14. PHASE 10 — SCREEN-OFF PLAYBACK

This is a mandatory physical acceptance requirement.

Music must continue playing when the owner presses the power button and the physical display switches off.

Investigate the actual Nuxel screen-off and power management architecture.

Determine whether screen-off currently triggers:

- Display blanking.
- Compositor output disablement.
- Session idle.
- Application suspension.
- Audio service suspension.
- System suspend.
- Codec power-down.
- Audio pipeline termination.
- CPU frequency changes.
- Other device-specific power management behavior.

Distinguish display-off from full system suspend.

If playback currently stops because the entire system suspends, implement an appropriately scoped playback-aware power management mechanism.

Use the existing Nuxel power provider or systemd-logind inhibitor infrastructure where applicable.

Required behavior:

```text
Active music playback:
    Physical display may switch off.
    Device may remain locked.
    Audio pipeline remains operational.
    Required codec and audio resources remain available.
    Deep system suspend is deferred only where necessary.

Music paused or stopped:
    Playback-specific inhibitor is released.
    Normal power management resumes.
```

Do not inhibit screen blanking.

Do not disable suspend globally.

Do not hold a permanent wake lock.

Do not keep the display illuminated.

Do not keep the CPU at maximum frequency.

Do not continuously poll the playback state.

Use event-driven playback state transitions.

Ensure inhibitors are released when:

- Playback pauses.
- Playback stops.
- Track playback finishes without another queued track.
- Nuxel Amp exits.
- Nuxel Amp crashes.
- The audio stream fails permanently.

Where hardware supports lower-power audio playback, preserve that functionality.

---

# 15. PHASE 11 — DISPLAY-OFF VISUALIZATION OPTIMIZATION

Visualizations are optional visual features, not essential audio processing.

When the display is physically off:

- Stop lockscreen visualization rendering.
- Stop application visualization rendering if the application is not visible.
- Stop unnecessary spectrum data publication.
- Stop unnecessary animation timers.
- Stop unnecessary GTK redraw requests.
- Stop unnecessary JavaScript animation callbacks.
- Stop unnecessary GPU activity.
- Suspend audio analysis if no active visualization consumer requires it.

Music playback must remain unaffected.

When the display wakes:

- Restore the lockscreen media widget.
- Restore accurate playback state.
- Restore current track information.
- Restore current playback position.
- Resume visualization if enabled.
- Do not restart the music track.
- Do not recreate the audio pipeline unnecessarily.

Use bounded data queues.

Prefer approximately 20–30 FPS for visible visualizations, with a lower-power mode if appropriate.

Do not render at 60 FPS merely because the display supports it.

Measure actual performance.

---

# 16. PHASE 12 — LOCKSCREEN SECURITY

The lockscreen remains a security boundary.

Only explicitly permitted media operations may be available without authentication.

Allowed operations may include:

- Play.
- Pause.
- Next.
- Previous.
- Seek within the active track, if permitted.
- Visualization toggle.

Do not allow lockscreen media controls to:

- Launch arbitrary applications.
- Open arbitrary files.
- Open arbitrary URLs.
- Access the full music library.
- Browse the filesystem.
- Access unrelated D-Bus services.
- Open application settings.
- Modify system security settings.
- Access the desktop.
- Unlock the phone.

Do not expose unrestricted MPRIS method forwarding through a privileged lockscreen bridge.

Use an explicit method allowlist.

Validate player identity and requested operations.

Treat metadata and artwork as untrusted input.

Prevent:

- HTML injection.
- JavaScript injection.
- Command injection.
- Unsafe artwork URI handling.
- Arbitrary local file disclosure.
- Remote artwork fetching while locked without authorization.
- Unbounded metadata sizes.
- Unbounded visualization payloads.

Respect existing Nuxel lockscreen privacy preferences.

Where appropriate, allow the owner to hide track metadata or disable lockscreen media controls entirely.

Do not weaken the existing PIN or pattern authentication mechanisms.

---

# 17. PHASE 13 — PHYSICAL PLAYBACK ACCEPTANCE TEST

Use the owner's currently connected analogue headphones.

Open Nuxel Amp v0.2.2.

Play:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

Reuse the scoped Notes feedback protocol from the previous audio missions where available.

Use a dedicated temporary test note:

```text
NUXEL AMP LOCKSCREEN TEST
```

Do not inspect unrelated notes.

Every test must use a fresh attempt identifier and fresh response.

The owner has 30 seconds to respond after each test is ready.

Accept:

```text
yes = PASS
no = FAIL
empty after 30 seconds = UNCONFIRMED
```

Never fabricate owner confirmation.

## Test A — Foreground playback

Verify:

- Music audible through headphones.
- Correct track playing.
- Visualizations responding to music.
- No audible glitches.

Request owner confirmation.

## Test B — Background playback

While the music is playing, open another application or return to Home.

Verify:

- Music continues uninterrupted.
- Playback position continues advancing.
- Nuxel Amp remains controllable.
- No duplicate audio streams.

Request owner confirmation.

## Test C — Locked device, display on

Activate the actual Nuxel lockscreen.

Verify:

- Device is genuinely locked.
- Music continues.
- Media widget appears.
- Correct track information appears.
- Play/pause controls are available.
- Existing authentication controls remain functional.

Request owner confirmation.

## Test D — Lockscreen pause

Ask the owner to press Pause on the lockscreen.

Verify:

- MPRIS reports Paused.
- Audio actually stops.
- Playback position stops advancing.
- Device remains locked.
- Visualization settles or pauses appropriately.

## Test E — Lockscreen resume

Ask the owner to press Play on the lockscreen.

Verify:

- MPRIS reports Playing.
- Audio resumes through headphones.
- Playback resumes from the correct position.
- Device remains locked.
- Visualization resumes if enabled.

## Test F — Screen physically off

Ask the owner to press the power button to switch the physical display off.

Keep the display off for at least 60 seconds.

Verify:

- Music remains continuously audible.
- Audio stream remains active.
- Playback position advances appropriately.
- Display remains off.
- Visualization rendering is suspended.
- No unexpected device wakeups occur.

Ask the owner to wake the display after the test interval.

Request fresh physical confirmation through the scoped Notes protocol.

## Test G — Wake to lockscreen

After waking the display, verify:

- Device remains locked.
- Music continues.
- Media widget appears immediately.
- Track position is accurate.
- Visualization resumes if enabled.
- No audio restart.
- No audio interruption.

## Test H — Visualization toggle

Ask the owner to toggle lockscreen visualizations off and on.

Verify:

- Visualization disappears when disabled.
- Visualization reappears when enabled.
- Audio continues uninterrupted.
- Preference persists.
- Device remains locked.

## Test I — Extended screen-off playback

Perform an extended screen-off playback test of at least five minutes when the owner is available.

If the supplied track is shorter than the test interval, explicitly enable repeat for this endurance test.

Restore the previous repeat preference afterward.

Verify:

- No unexpected audio termination.
- No persistent underruns.
- No excessive resource usage.
- No unnecessary display wakeups.
- No accumulating memory leaks.

---

# 18. PHASE 14 — HEADPHONE AND TELEPHONY REGRESSION PROTECTION

Preserve the newly working 3.5 mm audio implementation.

Verify:

- Nuxel Amp follows the system-selected headphone route.
- Headphone insertion remains detected.
- Headphone removal remains detected.
- Internal microphone remains selected for microphone-free headphones.
- Existing safe unplug behavior remains operational.
- Locking does not change the audio route.
- Screen-off does not change the audio route.
- Waking does not unexpectedly activate the speaker.

Preserve the existing telephony audio priority policy.

If an incoming or outgoing call occurs:

- Pause or attenuate music according to existing policy.
- Prevent music from entering the call uplink.
- Preserve correct telephone audio routing.
- Restore the previous media state appropriately after the call.

Do not initiate additional live telephone calls as part of this mission without owner authorization.

Use simulated call-state tests where appropriate.

---

# 19. PHASE 15 — PERFORMANCE OPTIMIZATION

Nuxel Amp must remain suitable for a mobile phone.

Measure CPU usage and memory usage in these states:

1. Playback stopped.
2. Foreground playback with visualizations.
3. Foreground playback without visualizations.
4. Background playback.
5. Locked playback with visualizations.
6. Locked playback without visualizations.
7. Display-off playback.
8. Playback paused.
9. Application exited.

Measure where available:

- Application CPU usage.
- Audio server CPU usage.
- Lockscreen CPU usage.
- Memory usage.
- GPU activity.
- Wakeup frequency.
- Visualization frame rate.
- IPC traffic.
- PCM underruns.
- PCM overruns.
- Audio pipeline latency.
- Power consumption.

Prevent:

- Busy loops.
- Continuous subprocess spawning.
- High-frequency D-Bus polling.
- Duplicate FFT processing.
- Duplicate audio pipelines.
- Unbounded visualization queues.
- Excessive DOM updates.
- Excessive GTK redraws.
- Unnecessary screen-off GPU activity.
- Permanent suspend inhibitors.

Use event-driven MPRIS state updates.

Use monotonic time for smooth progress display.

Do not query playback position from D-Bus every animation frame.

Keep audio playback higher priority than visualizations.

If the system experiences CPU pressure, reduce visualization quality or frame rate before allowing audible playback glitches.

Do not invent performance improvement percentages.

---

# 20. PHASE 16 — AUTOMATED REGRESSION TESTS

Create dedicated tests under:

```text
tests/apps/nuxel-amp-lockscreen/
```

Cover:

## Installation

- Correct v0.2.2 RPM identification.
- Architecture validation.
- Upgrade behavior.
- Existing configuration preservation.

## Playback lifecycle

- Foreground playback.
- Background playback.
- Window minimize.
- Device lock.
- Display off.
- Display wake.
- Explicit pause.
- Explicit stop.
- Application exit.

## MPRIS

- Service registration.
- Metadata.
- Playback state.
- Play.
- Pause.
- PlayPause.
- Seek.
- Capability handling.
- Player restart.
- Player disappearance.
- Property notifications.

## Lockscreen

- Media widget discovery.
- Track information.
- Pause while locked.
- Resume while locked.
- Progress updates.
- Unsupported control handling.
- Player termination.
- Visualization toggle.
- Authentication remains required.

## Visualization

- Real spectrum input.
- Silence.
- Pause.
- Resume.
- Bounded payloads.
- Multiple visualization consumers.
- Display-off rendering suspension.
- Display-on restoration.

## Power management

- Playback-aware suspend inhibitor acquisition.
- Inhibitor release on pause.
- Inhibitor release on stop.
- Inhibitor release on exit.
- Crash cleanup.
- Display blanking remains functional.

## Security

- No unlock bypass.
- No arbitrary command execution.
- No unrestricted file access.
- No unrestricted D-Bus forwarding.
- Metadata sanitization.
- Artwork validation.
- Visualization payload validation.

## Audio regressions

- Headphone output.
- Safe headphone removal.
- Internal microphone preservation.
- Telephony interruption policy.
- No duplicate playback streams.

Distinguish automated tests from actual physical device verification.

---

# 21. PHASE 17 — AUTONOMOUS FAILURE-REPAIR LOOP

If any required test fails:

1. Record the failure.
2. Collect relevant diagnostics.
3. Identify the actual root cause.
4. Implement a justified correction.
5. Compile modified components.
6. Deploy the correction.
7. Restart only necessary services.
8. Reopen Nuxel Amp if necessary.
9. Restart the exact supplied MP3.
10. Repeat the failed test.
11. Obtain fresh owner confirmation where required.

Continue until the required behavior is physically verified or an unavoidable external blocker requires intervention.

Do not repeatedly test the same unchanged failing configuration.

Do not stop after MPRIS appears on D-Bus.

Do not stop after the lockscreen widget renders.

Do not stop after music plays with the display on.

Do not declare success until actual screen-off playback has been verified.

---

# 22. PHASE 18 — BUILD AND PERSISTENCE

Make all required Nuxel integration changes permanent.

Update as necessary:

- Nuxel Amp source.
- Nuxel Amp packaging.
- MPRIS integration.
- Visualization provider.
- Nuxel lockscreen.
- Existing Nuxel power management provider.
- Existing audio provider.
- Rootfs build scripts.
- Native package specifications.
- D-Bus configuration.
- Systemd configuration.
- Deployment scripts.
- Tests.
- Documentation.
- Changelog.

Do not leave essential changes as temporary live-device scripts.

If the supplied v0.2.2 RPM works without application changes, retain v0.2.2.

If application source changes are necessary, preserve the v0.2.2 baseline and prepare a clearly identified patched build.

Recommend v0.2.3 for a subsequent application release rather than silently distributing modified binaries under an indistinguishable original package version.

Do not create or publish a public release without owner authorization.

---

# 23. REQUIRED DELIVERABLES

Create:

```text
docs/apps/nuxel-amp-lockscreen/
├── BASELINE.md
├── INSTALLATION.md
├── ARCHITECTURE.md
├── MPRIS_INTEGRATION.md
├── LOCKSCREEN_INTEGRATION.md
├── VISUALIZATION_IPC.md
├── SCREEN_OFF_PLAYBACK.md
├── POWER_MANAGEMENT.md
├── SECURITY.md
├── PERFORMANCE.md
├── TEST_RESULTS.md
├── PHYSICAL_VERIFICATION.md
├── ROLLBACK.md
└── FINAL_REPORT.md
```

Additional deliverables:

```text
tests/apps/nuxel-amp-lockscreen/
tools/apps/nuxel-amp-lockscreen/
```

Prepare a patched RPM and corresponding source changes if application modifications are necessary.

Document every modified production component.

Provide rollback instructions that restore the previous working application and lockscreen behavior.

---

# 24. MANDATORY ACCEPTANCE MATRIX

| Requirement | Required evidence |
|---|---|
| v0.2.2 installed | Actual RPM package verification |
| Application launches | Actual graphical application |
| MP3 plays | Owner physical confirmation |
| Headphone output | Actual route and physical confirmation |
| Foreground visualizations | Actual audio-reactive rendering |
| Background playback | Continuous audio |
| Locked playback | Continuous audio while genuinely locked |
| Screen-off playback | Physical display off and continuous audio |
| Lockscreen metadata | Correct actual track information |
| Lockscreen pause | Physical audio stops |
| Lockscreen resume | Physical audio resumes |
| Lockscreen visualization | Actual audio-reactive rendering |
| Visualization toggle | Working enable/disable behavior |
| Screen-off rendering suspension | Measured runtime evidence |
| Wake recovery | Correct playback and visualization restoration |
| Power management | Scoped inhibitor lifecycle |
| Lockscreen security | Authentication remains mandatory |
| Headphone regression | Existing audio functionality preserved |
| Telephony regression | Existing interruption policy preserved |
| Build integration | Successful compilation and packaging |

Use:

```text
PASS
FAIL
BLOCKED
NOT_RUN
```

Do not mark unperformed tests as PASS.

---

# 25. FINAL REPORT

Report:

- Installed Nuxel Amp version.
- Supplied RPM compatibility.
- Whether v0.2.2 worked directly.
- Application changes required.
- Existing or newly implemented MPRIS functionality.
- Lockscreen integration architecture.
- Visualization data architecture.
- Screen-off playback root cause, if any.
- Power management corrections.
- Physical playback confirmation.
- Physical screen-off confirmation.
- Lockscreen pause/resume confirmation.
- Lockscreen visualization confirmation.
- Performance measurements.
- Security regression results.
- Remaining limitations.
- Patched RPM availability, if applicable.

Provide evidence-based completion scores:

```text
Nuxel Amp upgrade: 0–100%
Headphone playback: 0–100%
Foreground visualizations: 0–100%
Background playback: 0–100%
Screen-off playback: 0–100%
MPRIS integration: 0–100%
Lockscreen media controls: 0–100%
Lockscreen visualizations: 0–100%
Power efficiency: 0–100%
Lockscreen security: 0–100%
Physical verification: 0–100%
Overall mission completion: 0–100%
```

Use exactly one final mission status:

```text
BLOCKED
INSTALLATION_INCOMPLETE
PLAYBACK_WORKING_LOCKSCREEN_PENDING
LOCKSCREEN_WORKING_SCREEN_OFF_PENDING
VISUALIZATION_INTEGRATION_PENDING
OFFLINE_COMPLETE_DEVICE_VERIFICATION_PENDING
DEVICE_VERIFICATION_FAILED
FULLY_COMPLETE
```

---

# 26. FINAL EXECUTION DIRECTIVE

The analogue headphones are already connected and working.

The Nuxel Amp v0.2.2 RPM is available in the current directory.

The supplied MP3 is available in the current directory.

Begin immediately.

Upgrade Nuxel Amp.

Open the application.

Play:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

Verify the new Winamp-style visualizations.

Ensure playback continues when the application is backgrounded.

Ensure playback continues when the device is locked.

Ensure playback continues when the physical screen is switched off.

Integrate standard MPRIS2 media controls.

Add the media widget to the actual Nuxel lockscreen.

Allow the owner to pause and resume music without unlocking.

Allow optional live music visualizations on the lockscreen.

Stop unnecessary rendering when the screen is off.

Preserve battery efficiency.

Preserve the existing working headphone routing.

Preserve lockscreen security.

Fix every verified failure.

Compile, deploy and retest until the required functionality works.

**NATIVE GTK. OLD-SCHOOL WINAMP VIBES. REAL AUDIO VISUALIZATIONS. LOCKSCREEN MEDIA CONTROLS. SCREEN-OFF PLAYBACK. ZERO ANDROID USERSPACE DEPENDENCIES.**

Begin implementation now.

# END OF MISSION APP-AMP-LOCKSCREEN-04

