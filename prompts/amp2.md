# NUXEL MULTIMEDIA ENHANCEMENT — LOCKSCREEN VISUALIZATIONS, 200% VOLUME BOOST AND PERSISTENT MEDIA CONTROLS

**Mission ID:** APP-AMP-MULTIMEDIA-05
**Previous mission:** APP-AMP-LOCKSCREEN-04
**Project:** Nuxel Native Mobile Linux OS
**Target:** Samsung Galaxy S10+ / beyond2lte
**Application baseline:** Nuxel Amp v0.2.7
**Execution mode:** Autonomous investigation, implementation, compilation, deployment, physical verification and iterative repair.

---

# 1. PRIMARY DIRECTIVE

You are acting as the principal Linux multimedia, embedded audio DSP, GTK, MPRIS, Nuxel shell and lockscreen integration engineer.

Extend the existing Nuxel Amp and Nuxel multimedia infrastructure with three major improvements:

1. Fully functional live audio visualizations on the actual Nuxel lockscreen.
2. System-wide media volume amplification up to 200%, with controlled gain, clipping prevention and explicit one-time user consent.
3. Persistent, non-dismissible Nuxel Amp media controls inside the topbar Quick Settings notification area, with a permanent disable option inside Nuxel Amp settings.

This is an implementation assignment, not a research or recommendation assignment.

Investigate the actual current implementation, repair missing functionality, compile, deploy and physically verify all required features.

Reuse the architecture implemented during the previous Nuxel Amp lockscreen mission.

Do not create competing implementations.

---

# 2. CURRENT PHYSICAL ENVIRONMENT

The owner currently has analogue 3.5 mm headphones connected to the Samsung Galaxy S10+.

The headphones work but produce relatively low volume, potentially because of their impedance and sensitivity.

The headphones do not contain a microphone.

The existing internal microphone must remain selected.

The supplied test track is:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

Use this exact track for final physical playback testing.

Locate the current Nuxel Amp source and installed package.

The application baseline is v0.2.7, which introduced old-school Winamp-style visualizations.

Inspect the actual implementation and determine which features from the previous mission are already complete.

Do not assume previous work is complete merely because documentation says so.

---

# 3. REQUIRED END STATE

## Lockscreen

- Live audio-reactive visualizations are actually visible.
- Music continues while the phone is locked.
- Music continues while the physical display is off.
- Play and pause work without unlocking.
- Visualization mode can be selected.
- Visualizations can be disabled.
- Visualizations resume when the display wakes.
- Existing authentication remains fully functional.

## Volume

- Normal media volume range remains 0–100%.
- Optional extended media volume range reaches 200%.
- Physical volume buttons support the extended range.
- Nuxel Amp volume controls support the extended range.
- Quick Settings volume controls support the extended range.
- The system volume overlay supports the extended range.
- All controls display the same authoritative volume.
- First attempted increase above 100% requires explicit confirmation.
- Confirmation is remembered persistently.
- Amplification includes clipping prevention.
- No unnecessary double amplification.
- No unsafe codec register manipulation.
- No unexpected high-volume speaker playback.

## Persistent media controls

- Nuxel Amp appears inside Quick Settings while a media session is active.
- Track information is displayed.
- Play/pause works.
- Previous/next work where supported.
- Playback progress is displayed.
- The notification cannot be swiped away.
- Clear All does not remove it.
- Nuxel Amp settings contain a persistent enable/disable preference.
- Disabling the preference removes the media notification.
- Re-enabling the preference restores it.
- The preference survives application restart and device reboot.

---

# 4. NON-NEGOTIABLE GUARDRAILS

Preserve:

- Working analogue headphone audio.
- Automatic headphone detection.
- USB-C audio.
- Bluetooth audio.
- Internal microphone.
- Internal speaker.
- Internal earpiece.
- Native telephony.
- LTE.
- SMS.
- Existing call audio improvements.
- Existing lockscreen security.
- Existing PIN and pattern authentication.
- Existing canonical navdock.
- Existing canonical statusbar.
- Existing Quick Settings.
- Existing notification behavior for ordinary applications.
- Existing Nuxel Amp playlists and settings.
- Existing screen-off playback.
- Existing repository changes.

Do not:

- Create another competing topbar.
- Create another competing lockscreen.
- Create another audio server.
- Introduce another independent volume authority.
- Disable SELinux.
- Disable system security.
- Disable screen timeout.
- Disable suspend globally.
- Introduce Android userspace dependencies.
- Flash kernel or boot partitions.
- Apply undocumented codec register writes.
- Bypass physical amplifier safety limits.
- Permanently keep the display awake.
- Apply 200% amplification to telephone calls by default.

---

# 5. PHASE 00 — BASELINE AND SOURCE AUDIT

Inspect the actual current repository and live handset.

Identify:

- Installed Nuxel Amp version.
- Nuxel Amp playback backend.
- Existing visualization pipeline.
- Existing MPRIS service.
- Existing visualization IPC.
- Existing lockscreen media widget.
- Existing Quick Settings implementation.
- Existing notification provider.
- Existing volume overlay.
- Existing physical volume button handler.
- Existing audio routing policy.
- Existing audio server.
- Existing ALSA mixer configuration.
- Existing headphone codec gain.
- Existing power management integration.
- Existing settings persistence mechanisms.

Search the repository for:

```text
nuxel-amp
MPRIS
org.mpris.MediaPlayer2
visualizer
visualization
spectrum
waveform
FFT
lockscreen
quick-settings
notification
persistent
resident
dismiss
clear-all
volume-up
volume-down
KEY_VOLUMEUP
KEY_VOLUMEDOWN
volume-overlay
volume-boost
amplification
limiter
compressor
clipping
headroom
GStreamer
PipeWire
WirePlumber
PulseAudio
ALSA
headphone
```

Trace actual production paths.

Do not modify historical or unused implementations.

Document the actual baseline before implementing corrections.

---

# 6. PHASE 01 — REPAIR LOCKSCREEN VISUALIZATIONS

The previous mission introduced or requested lockscreen media integration.

Verify that live visualizations are actually rendered on the physical lockscreen.

Do not consider the feature complete merely because:

- Visualization data exists.
- A D-Bus interface exists.
- A hidden canvas exists.
- A visualization setting exists.
- Nuxel Amp itself displays visualizations.
- A static spectrum image is visible.

The owner must be able to see actual audio-reactive visualizations while the phone remains genuinely locked.

Investigate possible failures:

- Missing visualization subscription.
- Incorrect player discovery.
- Incorrect session bus access.
- Incorrect IPC permissions.
- Incorrect lockscreen visibility state.
- Incorrect display power state.
- Missing visualization data.
- Incorrect canvas dimensions.
- CSS hiding the visualization.
- Incorrect z-index.
- Authentication overlay covering the visualization.
- Animation callbacks being suspended incorrectly.
- Visualization provider stopping when Nuxel Amp loses focus.
- Visualization analysis being tied exclusively to the application window.
- Incorrect pause/resume state handling.

Identify and repair the actual cause.

---

# 7. PHASE 02 — SHARED VISUALIZATION ARCHITECTURE

Use a single audio analysis pipeline.

Required architecture:

```text
Nuxel Amp playback pipeline
           |
           +---- Audio playback
           |
           +---- Spectrum / waveform analysis
                          |
                  Shared visualization data
                          |
                 +--------+--------+
                 |                 |
           Nuxel Amp UI       Lockscreen UI
```

Do not create another playback stream.

Do not decode the same music file twice.

Do not record the microphone.

Do not capture unrelated system audio.

Reuse compact frequency-band and waveform data.

MPRIS remains the authoritative playback control and metadata interface.

Visualization data must use the existing scoped visualization interface or an appropriate narrowly scoped extension.

Do not attempt to transmit raw PCM through high-frequency MPRIS property updates.

Use bounded buffers and event-driven subscriptions.

Stop unnecessary analysis when no visible renderer requires it.

---

# 8. PHASE 03 — LOCKSCREEN VISUALIZATION MODES

Preserve all existing Nuxel Amp visualization modes.

Where supported by the actual application, expose the same modes on the lockscreen.

Required minimum:

- Classic segmented spectrum analyzer.
- Oscilloscope or waveform.
- Visualization disabled.

Additional modes may include:

- Peak-hold spectrum.
- Mirrored spectrum.
- Stereo spectrum.
- Retro digital bars.
- Existing Nuxel Amp visualization modes.

Use the existing black and cyan Nuxel visual identity.

Provide a simple visualization toggle.

Allow mode selection through an appropriate compact control.

Persist the selected lockscreen visualization preference.

When enabled, the visualization must appear automatically whenever:

- Nuxel Amp has an active media session.
- The device is locked.
- The physical display is on.
- The lockscreen is visible.

When playback pauses, the visualization must settle or stop appropriately.

When playback resumes, it must become active again.

When the display switches off, rendering must stop.

When the display wakes, rendering must resume without restarting playback.

Do not overlap the PIN keypad, pattern grid or emergency controls.

The device must remain locked throughout media interaction.

---

# 9. PHASE 04 — INVESTIGATE LOW HEADPHONE VOLUME

Before implementing software amplification, investigate why the connected headphones are relatively quiet.

Inspect:

- Actual headphone codec.
- Actual headphone amplifier.
- Available hardware gain controls.
- ALSA playback mixer.
- ALSA UCM/UCM2 configuration.
- Digital attenuation.
- Analogue attenuation.
- Audio server sink volume.
- Per-stream volume.
- Nuxel Amp internal volume.
- Existing replay gain or normalization.
- Existing limiter or compressor.
- Headphone route configuration.

Determine whether the current 100% volume is genuinely the maximum supported normal output or whether unnecessary attenuation exists.

Do not assume headphone impedance is the only cause.

Investigate the possibility of:

- Incorrect codec headphone gain.
- Incorrect mixer configuration.
- Double attenuation.
- Incorrect audio server volume mapping.
- Incorrect per-application volume.
- Incorrect headphone amplifier mode.
- Incorrect channel routing.
- Existing normalization reducing output.

Correct verified configuration defects first.

Use only documented, driver-supported hardware gain controls.

Do not bypass thermal, current, voltage or amplifier safety limits.

Do not blindly maximize all ALSA mixer controls.

If the actual headphone amplifier has no additional safe voltage headroom, document that limitation.

Software amplification cannot create unlimited physical amplifier output.

---

# 10. PHASE 05 — CANONICAL 0–200% MEDIA VOLUME

Extend the existing authoritative Nuxel media volume provider.

Do not implement an independent Nuxel Amp-only amplification control.

The logical media volume range must become:

```text
0–100%:
    Normal volume range.

101–200%:
    Extended volume boost range.
    Requires explicit user consent.
    Protected by clipping prevention.
```

Use the actual audio server's supported volume semantics.

Do not assume that a displayed percentage maps directly to linear amplitude.

Define and document the mapping between:

- Logical Nuxel volume.
- Audio server volume.
- Hardware mixer gain.
- Software gain.
- Limiter behavior.

If using a linear amplitude mapping, 200% corresponds to a gain factor of 2.0, approximately +6.02 dB.

Do not accidentally apply the gain twice.

The following controls must operate on the same authoritative state:

- Physical volume-up button.
- Physical volume-down button.
- System volume overlay.
- Quick Settings volume slider.
- Nuxel Amp volume slider.
- Relevant media volume settings.

When any one control changes the volume, all other controls must update automatically.

Do not allow contradictory volume percentages between applications.

Use event-driven synchronization.

---

# 11. PHASE 06 — PHYSICAL VOLUME BUTTON BEHAVIOR

Implement the following state machine.

## Normal volume

While extended volume has not been authorized:

```text
90% + Volume Up = 95%
95% + Volume Up = 100%
100% + Volume Up = Show consent dialog
```

The exact increment may follow the existing Nuxel volume step preference.

Do not exceed 100% before consent.

## First attempted increase above 100%

Display a confirmation dialog:

```text
Enable extended volume?

Extended volume allows media playback above 100%, up to 200%.

Higher volume may cause hearing damage or distortion and may
not increase loudness if the headphone amplifier has reached
its physical limits.

Nuxel uses clipping protection to reduce digital distortion.

[Cancel]    [Enable volume boost]
```

The warning must not claim that clipping protection makes high listening levels safe.

If the owner selects Cancel:

- Remain at 100%.
- Do not enable extended volume.
- Do not persist consent.

If the owner selects Enable volume boost:

- Persist explicit consent.
- Unlock the extended media volume range.
- Increase by one normal volume step.
- Do not immediately jump to 200%.

## After consent

The physical volume-up button must continue increasing the media volume normally:

```text
100%
105%
110%
115%
...
195%
200%
```

The physical volume-down button must decrease volume normally.

Clamp all requests to the authorized range.

Do not repeatedly show the consent dialog after authorization.

The consent must survive:

- Nuxel Amp restart.
- Session restart.
- Device reboot.

Provide a settings option to revoke consent.

When revoked, immediately clamp active boosted volume to 100% or lower.

---

# 12. PHASE 07 — LOCKED DEVICE VOLUME BEHAVIOR

Volume controls must continue working while the phone is locked.

If extended volume has already been authorized, the owner may adjust the permitted headphone media volume using the physical buttons.

If consent has not yet been granted and the owner attempts to exceed 100% while locked:

- Keep volume at 100%.
- Display an appropriate indication.
- Require normal device authentication before granting the persistent extended-volume permission.

Do not create a lockscreen authentication bypass through the consent dialog.

Do not allow a person holding a locked phone to permanently enable new high-volume permissions.

After consent is granted, normal locked-device volume adjustment must remain functional.

---

# 13. PHASE 08 — DISTORTION CONTROL AND DSP

Implement proper amplification rather than multiplying PCM samples and allowing them to clip.

Investigate the actual available audio processing infrastructure.

Prefer an existing reliable native DSP implementation.

Potential mechanisms include:

- PipeWire filter-chain.
- Existing supported audio server DSP.
- GStreamer audio processing.
- Existing native Nuxel DSP infrastructure.
- A suitable packaged limiter implementation.

Choose the architecture appropriate to the actual system.

The preferred logical signal chain is:

```text
Decoded media audio
        |
High-precision internal processing
        |
Controlled software gain
        |
Look-ahead peak limiter
        |
Output ceiling protection
        |
Audio format conversion
        |
ALSA / hardware codec
        |
Headphones
```

Where appropriate, use floating-point processing to preserve intermediate headroom.

Implement or configure:

- Controlled gain.
- Peak limiting.
- Smooth attack and release.
- Appropriate look-ahead where available.
- Gain smoothing.
- Output ceiling.
- Stereo-linked limiting.
- Protection against integer overflow.
- Protection against invalid sample values.
- Bounded buffering.

Prefer a true-peak-aware limiter where available.

Use an appropriate output ceiling, such as approximately -1 dBTP when supported and validated.

Do not falsely label ordinary sample-peak limiting as true-peak limiting.

Avoid:

- Hard clipping.
- Aggressive compression.
- Excessive pumping.
- Audible gain oscillation.
- Stereo image shifts.
- Sudden gain changes.
- Excessive added latency.
- Unnecessary resampling.
- Excessive CPU overhead.

Do not introduce a permanent compressor that unnecessarily alters music at normal listening levels.

The processing should remain transparent where possible.

At 100% and below, preserve existing audio quality.

At higher gain, apply only the limiting necessary to prevent digital overload.

If the requested gain cannot be achieved without substantial compression or hardware distortion, prioritize clean output and report the effective gain limitation.

Never promise that 200% can be completely distortion-free for every recording and headphone combination.

---

# 14. PHASE 09 — AVOID DOUBLE AMPLIFICATION

Audit every gain stage.

Potential gain stages include:

- Nuxel Amp internal volume.
- GStreamer volume element.
- Per-stream audio server volume.
- Audio server sink volume.
- DSP gain.
- ALSA digital volume.
- ALSA analogue volume.
- Hardware headphone amplifier.

Establish one authoritative extended-volume gain mechanism.

Do not accidentally produce:

```text
Nuxel Amp: 200%
Audio server: 200%
DSP gain: 200%
```

That would compound amplification instead of producing the requested logical 200% range.

Document the actual gain budget.

The displayed 200% must represent the intended total logical amplification, not multiple independently stacked boost stages.

If the system supports per-stream and master volume, preserve their legitimate distinction while preventing unintended compounded over-amplification.

---

# 15. PHASE 10 — ROUTE-AWARE VOLUME SAFETY

Extended volume is primarily requested because the connected analogue headphones are relatively quiet.

Implement route-aware behavior.

Maintain appropriate volume state for:

- Analogue headphones.
- USB-C headphones.
- Bluetooth audio.
- Internal speaker.
- Internal earpiece.
- Telephone call audio.

Do not automatically transfer 200% headphone volume to the internal loudspeaker.

If headphones are disconnected while media volume is above 100%:

- Apply existing safe media pause behavior.
- Restore a safe volume for the fallback output.
- Do not expose the owner or nearby people to unexpected loud playback.
- Preserve the headphone-specific volume preference where appropriate.

When headphones reconnect:

- Restore the appropriate route-specific preference safely.
- Apply gain smoothly.
- Do not generate sudden high-volume transients.

Keep telephone call gain separate from media amplification.

Do not amplify:

- Call uplink microphone audio.
- Call downlink by default.
- Emergency audio.
- Ringtones.
- Alarm streams.

unless an independently designed and validated policy explicitly supports those stream types.

Respect hardware-specific output limits.

Consent to extended media volume does not authorize bypassing hardware protection.

---

# 16. PHASE 11 — SYSTEM VOLUME OVERLAY

Extend the existing canonical Nuxel volume overlay.

Do not create a second overlay.

Before extended volume is enabled:

- Display 0–100%.
- Preserve normal behavior.
- Trigger consent on attempted increase above 100%.

After extended volume is enabled:

- Display 0–200%.
- Clearly distinguish the boosted region.
- Show the actual current volume percentage.
- Show the active audio output where supported.

Suggested visual treatment:

```text
0%                 100%                 200%
|--------------------|--------------------|
       Normal              Boosted
```

Use cyan for the normal range.

Use a restrained amber accent for the extended range.

Display an appropriate BOOST indication when volume exceeds 100%.

The volume overlay must remain responsive.

Do not perform repeated subprocess calls on every animation frame.

Do not introduce additional topbar or navdock instances.

---

# 17. PHASE 12 — NUXEL AMP VOLUME CONTROLS

Update Nuxel Amp's volume control to follow the canonical system media volume state.

If extended volume has not been authorized:

- Normal slider range is 0–100%.
- An attempted boost invokes the same system consent mechanism.

If extended volume has been authorized:

- Slider supports 0–200%.
- Actual volume percentage is displayed.
- Boosted range is visually distinguishable.

The application must not independently authorize extended volume.

Reuse the existing system volume provider.

If the physical volume buttons change the volume, Nuxel Amp must update immediately.

If Quick Settings changes the volume, Nuxel Amp must update immediately.

If Nuxel Amp changes the volume, the system overlay and Quick Settings must update immediately.

Avoid feedback loops between volume consumers.

---

# 18. PHASE 13 — PERSISTENT QUICK SETTINGS MEDIA NOTIFICATION

Integrate a persistent Nuxel Amp media card into the actual existing topbar Quick Settings interface.

The card must appear in the notification/media area when Nuxel Amp has an active media session.

Do not create another Quick Settings panel.

Do not create a separate floating media window.

Do not reintroduce the legacy topbar.

Use the existing canonical Quick Settings and notification architecture.

The media card must display:

- Nuxel Amp application identity.
- Track title.
- Artist.
- Album where available.
- Album artwork where available.
- Playback state.
- Playback progress.
- Track duration.
- Previous track.
- Play/pause.
- Next track.

Controls must reflect actual MPRIS capabilities.

Hide or disable unsupported controls.

Optionally display:

- Current output route.
- Current media volume.
- BOOST indicator when volume exceeds 100%.
- Compact visualization if it can be implemented efficiently.

Do not make optional visualization a blocker for the required persistent media controls.

---

# 19. PHASE 14 — NON-DISMISSIBLE MEDIA CARD

The persistent Nuxel Amp media card must not behave like an ordinary dismissible notification.

Required behavior:

```text
Swipe left:
    Media card remains.

Swipe right:
    Media card remains.

Clear All:
    Media card remains.

Close Quick Settings:
    Media card remains registered.

Reopen Quick Settings:
    Media card is still present.
```

Do not implement this by repeatedly reposting a dismissed notification.

Do not create notification spam.

Do not use a polling loop to recreate the card.

Prefer a dedicated persistent media-session card within the existing notification area.

If using the existing notification provider, implement explicit persistent/non-dismissible semantics.

Ensure both the UI gesture handler and backend dismissal logic respect those semantics.

Ordinary notifications must remain dismissible.

Do not globally disable swipe-to-dismiss.

Do not globally disable Clear All.

The persistent behavior applies only to the designated media session card.

The card should remain present while playback is paused, provided the media session remains active.

When Nuxel Amp explicitly exits or its media session disappears, remove the card.

Do not leave a stale card for a nonexistent player.

---

# 20. PHASE 15 — MPRIS MEDIA SESSION INTEGRATION

Reuse the existing Nuxel Amp MPRIS2 implementation.

Do not create a separate media playback control API unless genuinely required.

The Quick Settings card and lockscreen widget must control the same player session.

Required architecture:

```text
                  Nuxel Amp
                      |
                  MPRIS2
                      |
          Canonical media-session provider
                      |
        +-------------+-------------+
        |             |             |
   Lockscreen    Quick Settings   System state
```

When playback pauses through Quick Settings:

- Nuxel Amp pauses.
- Lockscreen shows Paused.
- Quick Settings shows Paused.
- Playback position stops advancing.
- Visualizations settle.

When playback resumes through the lockscreen:

- Nuxel Amp resumes.
- Quick Settings shows Playing.
- Playback position advances.
- Visualizations resume.

When the track changes:

- All surfaces display the new track.
- Old metadata is removed.
- Progress resets correctly.

Use MPRIS property-change signals.

Do not repeatedly poll the player every animation frame.

Use monotonic time for interpolated progress display.

Handle player disappearance and restart correctly.

---

# 21. PHASE 16 — NUXEL AMP SETTINGS

Add or extend the existing Nuxel Amp settings interface.

Create an appropriate section:

```text
Media integration

[ON] Show persistent Quick Settings player

[ON] Show lockscreen media controls

[ON] Show lockscreen visualizations

Visualization mode:
    Classic spectrum analyzer

Audio

Extended volume:
    Enabled / Not enabled

Maximum media volume:
    200%

[Revoke extended-volume permission]
```

The mandatory setting is:

```text
Show persistent Quick Settings player
```

Default it to enabled unless an existing user preference explicitly disables it.

When enabled:

- Register or expose the persistent media card.
- Display it whenever an active Nuxel Amp media session exists.
- Prevent ordinary swipe dismissal.

When disabled:

- Remove the persistent media card immediately.
- Do not recreate it when Quick Settings reopens.
- Do not recreate it when playback resumes.
- Do not recreate it when the application restarts.
- Do not recreate it after reboot.

The disabled preference must remain effective until the owner explicitly re-enables it.

Disabling the Quick Settings card must not:

- Stop playback.
- Disable MPRIS.
- Disable lockscreen media controls.
- Disable lockscreen visualizations.
- Change volume.
- Break background playback.

Store preferences using the existing Nuxel Amp settings infrastructure.

Use atomic persistence where appropriate.

Do not create multiple conflicting preference files.

---

# 22. PHASE 17 — SCREEN-OFF AND POWER EFFICIENCY

Preserve existing screen-off playback.

When the display is off:

- Audio continues.
- Playback state remains available.
- No lockscreen visualization rendering occurs.
- No Quick Settings visualization rendering occurs.
- No unnecessary application visualization rendering occurs.
- No unnecessary animation timers remain active.
- No unnecessary GPU activity occurs.

When Quick Settings is closed:

- Do not continuously render its media card.
- Do not continuously update an invisible progress animation.
- Retain only the necessary media session state.

When Quick Settings opens:

- Render current metadata.
- Render current playback state.
- Render accurate playback progress.
- Restore any supported optional visualization.

The media notification must not keep the display awake.

The persistent card must not require a permanent additional process.

The extended-volume DSP must remain efficient enough for continuous mobile playback.

Measure CPU usage before and after.

Audio stability takes priority over visualization quality.

---

# 23. PHASE 18 — LOCKSCREEN AND NOTIFICATION SECURITY

Preserve the existing authentication boundary.

Media controls must not provide:

- Arbitrary application launch.
- Arbitrary command execution.
- Arbitrary D-Bus method forwarding.
- Arbitrary filesystem access.
- Access to private playlists or unrelated files.
- Access to system settings while locked.
- Authentication bypass.

Validate metadata.

Validate artwork URIs.

Validate visualization payloads.

Validate volume requests.

Enforce maximum permitted volume in the authoritative provider, not only in the UI.

Do not allow an untrusted application to bypass consent by directly requesting 200% through an exposed API.

Do not allow invalid values, negative gain, NaN or infinity.

Respect existing lockscreen privacy settings.

Preserve normal notification dismissal behavior for unrelated applications.

---

# 24. PHASE 19 — AUDIO QUALITY VALIDATION

Create controlled offline and live tests for the amplification pipeline.

Test:

- Silence.
- Low-level audio.
- Normal music.
- High-dynamic-range music.
- Already heavily mastered music.
- Full-scale test signals in offline analysis.
- Transient peaks.
- Stereo material.
- Volume changes during playback.

Test logical volume levels:

```text
25%
50%
75%
100%
110%
125%
150%
175%
200%
```

For offline DSP validation, measure:

- Input peak.
- Output peak.
- True peak where supported.
- Clipped sample count.
- Limiter gain reduction.
- RMS level.
- Integrated loudness where appropriate.
- Stereo balance.
- Processing latency.
- CPU overhead.

Do not play full-scale test tones through the owner's headphones at high gain.

Use offline signal analysis or suitable controlled measurement equipment for maximum-level testing.

Digital clipping acceptance:

- No uncontrolled clipping introduced by the boost implementation.
- No integer overflow.
- No invalid samples.
- Output ceiling respected within the verified implementation's capabilities.

Do not claim measured analogue distortion or THD performance without appropriate measurement equipment.

The owner must physically confirm that the music sounds clean at a comfortable increased listening level.

Do not require the owner to wear headphones at maximum 200% volume to complete the mission.

---

# 25. PHASE 20 — PHYSICAL ACCEPTANCE TESTING

Use the connected analogue headphones and exact test track:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

Reuse the existing scoped Notes feedback mechanism.

Create or reuse a dedicated test note:

```text
NUXEL AMP MULTIMEDIA TEST
```

Do not access unrelated notes.

For each physical test, provide a fresh 30-second confirmation window after the test is ready.

Accept:

```text
yes = PASS
no = FAIL
empty after 30 seconds = UNCONFIRMED
```

Do not fabricate confirmation.

For tests requiring the device to remain locked or the display to remain off, complete the physical test first and allow the owner to unlock afterward to enter feedback.

## Test A — Baseline playback

Start Nuxel Amp and play the supplied MP3.

Verify:

- Correct track.
- Analogue headphone output.
- Clean playback.
- Foreground visualizations.

## Test B — Actual lockscreen visualization

Lock the device.

Verify:

- Device remains genuinely locked.
- Music continues.
- Media controls appear.
- Live visualizations are physically visible.
- Visualizations respond to the music.

Require owner confirmation.

## Test C — Lockscreen playback controls

Ask the owner to pause and resume through the lockscreen.

Verify:

- Actual playback pauses.
- Actual playback resumes.
- Visualizations respond correctly.
- Device remains locked.

## Test D — Extended volume consent

Ensure extended volume is initially unauthorized.

Increase media volume to 100%.

Ask the owner to press the physical volume-up button again.

Verify:

- Consent dialog appears.
- Volume does not exceed 100% before approval.
- Cancel works.
- Explicit approval enables the extended range.
- Approval does not immediately jump to 200%.

## Test E — Extended volume functionality

Verify logical volume control up to 200%.

Test maximum gain using controlled offline or unloaded measurements where appropriate.

For physical listening, allow the owner to increase gradually to a comfortable level.

Verify:

- Physical volume buttons work.
- Nuxel Amp slider works.
- Quick Settings slider works.
- All displayed percentages agree.
- Audio remains clean at the tested listening level.
- No obvious clipping, crackling or pumping.
- No sudden volume jumps.

If the owner reports distortion, investigate and correct the gain staging or limiter behavior.

## Test F — Persistent consent

Restart Nuxel Amp.

Verify the previously granted permission remains active.

Verify reboot persistence when reboot testing is authorized.

Verify consent can be revoked.

## Test G — Persistent Quick Settings media card

While Nuxel Amp plays, open the topbar Quick Settings.

Verify:

- Media card appears.
- Correct track metadata appears.
- Play/pause works.
- Progress updates correctly.

Ask the owner to attempt swiping the card away.

Verify the card remains.

Activate Clear All.

Verify ordinary notifications are cleared according to existing behavior, but the Nuxel Amp media card remains.

## Test H — Permanent notification disable

Open Nuxel Amp settings.

Disable:

```text
Show persistent Quick Settings player
```

Verify the card disappears immediately.

Close and reopen Quick Settings.

Verify the card remains absent.

Pause and resume playback.

Verify the card remains absent.

Restart Nuxel Amp.

Verify the card remains absent.

Verify persistence after reboot when authorized.

Re-enable the setting.

Verify the card returns.

## Test I — Cross-surface synchronization

Pause through Quick Settings.

Verify Nuxel Amp and lockscreen both show Paused.

Resume through the lockscreen.

Verify Nuxel Amp and Quick Settings both show Playing.

Change volume through physical buttons.

Verify all volume controls remain synchronized.

## Test J — Screen-off playback

Switch the physical display off.

Verify continuous headphone playback for at least 60 seconds.

Verify visualization rendering stops.

Wake the display.

Verify the lockscreen visualization returns without restarting playback.

## Test K — Safe headphone removal

With extended volume enabled, test headphone removal using a safe controlled volume and appropriate diagnostic setup.

Verify:

- Existing safe unplug policy.
- No boosted loudspeaker playback.
- No unexpected volume transfer.
- Internal microphone remains available.

Reconnect headphones.

Verify normal headphone routing recovers.

---

# 26. PHASE 21 — AUTOMATED REGRESSION TESTS

Create dedicated tests under:

```text
tests/apps/nuxel-amp-multimedia/
```

Cover:

## Visualizations

- Actual audio-reactive data.
- Lockscreen visibility.
- Playback pause.
- Playback resume.
- Display off.
- Display wake.
- Visualization preference persistence.
- Bounded IPC.
- No duplicate audio analysis.

## Volume

- Normal 0–100% range.
- Unauthorized boost rejection.
- First volume-up attempt at 100%.
- Consent cancellation.
- Consent approval.
- Consent persistence.
- Consent revocation.
- Extended 0–200% range.
- Maximum volume clamping.
- Invalid volume rejection.
- Physical button integration.
- Quick Settings synchronization.
- Nuxel Amp synchronization.
- No compounded gain.
- Limiter output ceiling.
- No uncontrolled digital clipping.
- Route-specific volume restoration.
- Safe headphone removal.

## Persistent media notification

- Active media session discovery.
- Card creation.
- Metadata updates.
- Play/pause.
- Previous/next capability handling.
- Swipe dismissal rejection.
- Clear All protection.
- Preference disable.
- Preference re-enable.
- Application restart persistence.
- Reboot persistence.
- Player disappearance.
- No duplicate cards.
- Ordinary notification dismissal preserved.

## Security

- Locked-device media controls.
- Authentication remains required.
- Unauthorized extended-volume requests rejected.
- No arbitrary command execution.
- No unrestricted D-Bus forwarding.
- No unsafe artwork handling.

## Performance

- Screen-off rendering suspension.
- Closed Quick Settings rendering suspension.
- Bounded DSP buffering.
- No persistent busy loops.
- No unnecessary process spawning.
- No excessive audio latency.

Clearly distinguish mocked tests from physical hardware verification.

---

# 27. PHASE 22 — AUTONOMOUS FAILURE-REPAIR LOOP

If any required test fails:

1. Record the failure.
2. Collect relevant diagnostics.
3. Identify the actual root cause.
4. Implement a justified correction.
5. Compile modified components.
6. Deploy the correction.
7. Restart only necessary services.
8. Replay the supplied MP3.
9. Repeat the failed test.
10. Obtain fresh physical owner confirmation where required.

Continue until the required functionality works or a genuine blocker requires owner intervention.

Do not repeatedly test the same unchanged failing configuration.

Do not stop after displaying a static lockscreen spectrum.

Do not stop after exposing a 200% slider without actual gain integration.

Do not stop after increasing gain without clipping protection.

Do not stop after creating a dismissible media notification.

Do not stop after implementing a temporary notification-disable setting.

All required functionality must be integrated persistently.

---

# 28. PHASE 23 — BUILD AND VERSION INTEGRATION

Make every required change permanent.

Update as necessary:

- Nuxel Amp source.
- Nuxel Amp package specification.
- Existing MPRIS implementation.
- Existing visualization provider.
- Existing lockscreen.
- Existing Quick Settings.
- Existing notification provider.
- Existing volume provider.
- Existing physical volume button handler.
- Existing volume overlay.
- Existing audio routing policy.
- DSP configuration.
- Settings persistence.
- Rootfs build scripts.
- Deployment scripts.
- Tests.
- Documentation.
- Changelog.

If Nuxel Amp application changes are required, prepare a new appropriately versioned RPM.

Suggested application version:

```text
v0.2.7
```

Inspect the actual current version first.

If the application has already advanced beyond v0.2.7, use the next appropriate version.

Do not overwrite an existing published version with different binaries.

Provide corresponding source changes.

Do not publish a public release or push changes without owner authorization.

---

# 29. REQUIRED DELIVERABLES

Create:

```text
docs/apps/nuxel-amp-multimedia/
├── BASELINE.md
├── ROOT_CAUSES.md
├── ARCHITECTURE.md
├── LOCKSCREEN_VISUALIZATIONS.md
├── EXTENDED_VOLUME.md
├── DSP_AND_CLIPPING_PROTECTION.md
├── VOLUME_CONSENT.md
├── ROUTE_SAFETY.md
├── PERSISTENT_MEDIA_NOTIFICATION.md
├── SETTINGS_PERSISTENCE.md
├── PERFORMANCE.md
├── SECURITY.md
├── TEST_RESULTS.md
├── PHYSICAL_VERIFICATION.md
├── ROLLBACK.md
└── FINAL_REPORT.md
```

Additional deliverables:

```text
tests/apps/nuxel-amp-multimedia/
tools/apps/nuxel-amp-multimedia/
```

Provide a patched native RPM and corresponding source changes where applicable.

Document all modified production components.

Provide rollback instructions.

---

# 30. MANDATORY ACCEPTANCE MATRIX

| Requirement | Required evidence |
|---|---|
| Lockscreen visuals visible | Physical owner confirmation |
| Visualizations audio-reactive | Actual analysis and rendering |
| Lockscreen pause/resume | Physical verification |
| Screen-off playback | Continuous physical audio |
| Normal volume preserved | Verified 0–100% behavior |
| First boost consent | Actual confirmation dialog |
| Consent cancellation | Volume remains at 100% |
| Consent persistence | Restart/reboot verification |
| Extended volume | Verified logical range up to 200% |
| Physical buttons | Actual volume changes |
| Volume synchronization | All surfaces agree |
| Clipping protection | DSP measurements |
| Clean increased volume | Owner listening confirmation |
| Hardware gain limits | Documented actual constraints |
| Safe unplug behavior | Verified route transition |
| Persistent media card | Actual Quick Settings card |
| Swipe protection | Card remains |
| Clear All protection | Card remains |
| Permanent disable setting | Persistent preference verified |
| Re-enable setting | Card returns |
| Cross-surface controls | MPRIS synchronization |
| Screen-off efficiency | Measured rendering suspension |
| Lockscreen security | Authentication remains mandatory |
| Existing audio regressions | Regression tests |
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

# 31. FINAL REPORT

Report:

- Why lockscreen visualizations were missing, if applicable.
- Actual visualization architecture.
- Actual headphone volume limitation.
- Available documented hardware gain.
- Implemented software gain mapping.
- Maximum logical media volume.
- Maximum verified clean output.
- Limiter implementation.
- Digital clipping measurements.
- Remaining analogue amplifier limitations.
- Consent implementation.
- Consent persistence.
- Physical volume button integration.
- Persistent media notification architecture.
- Swipe and Clear All protection.
- Permanent notification preference behavior.
- Physical owner confirmations.
- CPU and memory overhead.
- Screen-off playback behavior.
- Security regression results.
- Remaining blockers.
- New RPM version and source availability.

Provide evidence-based completion scores:

```text
Lockscreen visualizations: 0–100%
Background playback: 0–100%
Screen-off playback: 0–100%
Extended volume integration: 0–100%
Clipping protection: 0–100%
Volume synchronization: 0–100%
Consent handling: 0–100%
Persistent media notification: 0–100%
Notification preference persistence: 0–100%
Physical verification: 0–100%
Power efficiency: 0–100%
Security and regression confidence: 0–100%
Overall mission completion: 0–100%
```

Use exactly one final mission status:

```text
BLOCKED
IMPLEMENTATION_INCOMPLETE
LOCKSCREEN_VISUALIZATIONS_PENDING
EXTENDED_VOLUME_PENDING
PERSISTENT_MEDIA_CARD_PENDING
OFFLINE_COMPLETE_DEVICE_VERIFICATION_PENDING
DEVICE_VERIFICATION_FAILED
FULLY_COMPLETE
```

---

# 32. FINAL EXECUTION DIRECTIVE

Begin immediately.

The analogue headphones are already connected and working.

Open Nuxel Amp.

Play:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

Make the live Winamp-style visualizations actually visible on the Nuxel lockscreen.

Ensure music continues while the display is off.

Implement system-wide extended media volume up to 200%.

When the owner reaches 100% and presses volume-up again, show the one-time extended-volume consent dialog.

Persist the owner's explicit approval.

Allow subsequent volume increases up to 200%.

Implement proper gain staging and clipping protection.

Preserve clean audio as far as the actual hardware permits.

Do not bypass amplifier safety limits.

Add the persistent Nuxel Amp media card to the actual topbar Quick Settings notification area.

Make it non-dismissible through swiping and Clear All.

Add a permanent enable/disable setting inside Nuxel Amp.

Ensure disabling it remains effective after application restart and reboot.

Synchronize all media controls and volume controls.

Preserve existing headphone routing.

Preserve existing telephony.

Preserve lockscreen security.

Preserve power efficiency.

Compile, deploy and physically verify every required feature.

Fix failures and retest until the mission is complete.

**OLD-SCHOOL WINAMP VISUALS. NATIVE LINUX AUDIO. 200% CONTROLLED MEDIA BOOST. PERSISTENT MEDIA CONTROLS. ONE CANONICAL AUDIO STACK. ZERO ANDROID USERSPACE DEPENDENCIES.**

Begin implementation now.

# END OF MISSION APP-AMP-MULTIMEDIA-05

