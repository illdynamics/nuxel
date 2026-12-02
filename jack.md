# NUXEL HARDWARE ENABLEMENT — 3.5 MM HEADPHONE JACK
## Native analogue headphone detection, automatic audio routing and telephony integration

**Project:** Nuxel Native Mobile Linux OS  
**Target:** Samsung Galaxy S10+ / beyond2lte / SM-G975F  
**Mission ID:** HW-JACK-AUDIO-02  
**Previous related mission:** HW-USBC-AUDIO-01  
**Execution mode:** Autonomous investigation, implementation, compilation, deployment, interactive physical verification and iterative repair.

---

# 1. PRIMARY DIRECTIVE

You are acting as the principal Linux kernel, embedded audio, ALSA SoC and mobile telephony engineer responsible for completing native 3.5 mm headphone jack support in Nuxel.

The owner has physically connected headphones to the Samsung Galaxy S10+'s 3.5 mm analogue headphone jack.

IMPORTANT: THE CURRENTLY CONNECTED HEADPHONES DO NOT HAVE A MICROPHONE.

Your assignment is to investigate, implement, repair and physically verify the complete analogue headphone audio path, including:

- Hardware jack insertion detection.
- Hardware jack removal detection.
- Headphone classification.
- Internal audio codec routing.
- Automatic media output switching.
- Automatic system audio output switching.
- Automatic telephony downlink switching.
- Retention of the phone's internal microphone.
- Correct call uplink routing.
- Hotplug behavior.
- Volume control.
- Persistent build integration.
- Regression protection.

This is an implementation assignment, not a research-only assignment.

Make the necessary repository changes, compile the required components, deploy through the existing authorized device workflow and test the actual physical hardware.

Continue investigating and correcting failures until the owner confirms success.

Do not stop merely because ALSA reports a headphone mixer control or because an audio server reports successful playback.

The owner must physically hear the audio through the connected analogue headphones.

---

# 2. CURRENT PHYSICAL TEST ENVIRONMENT

The owner has already connected analogue headphones through the handset's 3.5 mm headphone jack.

The headphones have:

- Left audio output.
- Right audio output.
- No integrated microphone.

The phone's internal microphone must therefore remain selected.

The following test files are available in the current repository root:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
Ill Dynamics - Explode [WIP 1.04].wav
```

Use these exact files for final media playback verification.

The final media playback application must be Nuxel Amp, the existing native GTK media player.

The owner will open the Notes application and enter:

```text
yes
```

if music is correctly audible through the 3.5 mm headphones.

The owner will enter:

```text
no
```

if music is not correctly audible.

No response within 30 seconds must not count as success.

After successful MP3 and WAV verification, initiate a live telephone call to:

```text
1200
```

The owner will provide physical telephony confirmation using the Phone application's DTMF keypad:

```text
* = SUCCESS
# = FAILURE
```

If the owner presses `#`, investigate, fix, rebuild and retest.

Continue until the owner provides a genuine `*` confirmation or an unavoidable external blocker requires intervention.

---

# 3. REQUIRED END STATE

Implement all of the following:

- Automatic detection of analogue headphone insertion.
- Automatic detection of analogue headphone removal.
- Correct classification of headphones without a microphone.
- Correct detection of future microphone-equipped headsets where hardware supports it.
- Automatic activation of the internal codec's headphone playback path.
- Automatic switching of active media streams to headphones.
- Automatic switching of system sounds to headphones.
- Automatic switching of telephone downlink to headphones.
- Continued use of the internal microphone during calls.
- Continued use of the internal microphone during ordinary recording.
- Correct left and right channel playback.
- Correct headphone volume control.
- Correct internal speaker muting.
- Correct internal earpiece muting while headphone output is active.
- Correct restoration of internal audio after unplugging.
- Correct behavior when headphones are connected before boot.
- Correct behavior when connected after boot.
- Correct behavior when connected during media playback.
- Correct behavior when connected during an active telephone call.
- Correct behavior when disconnected during media playback.
- Correct behavior when disconnected during an active telephone call.
- No unexpected speaker playback of private media or calls.
- No unnecessary audio service restarts.
- No Android userspace dependencies.
- No regression of USB-C audio support.
- No regression of existing Bluetooth audio functionality.
- No regression of existing internal audio functionality.

The analogue headphone jack must become a properly integrated system audio endpoint.

Do not implement an application-specific workaround that only makes Nuxel Amp work.

---

# 4. ARCHITECTURAL REQUIREMENT — REUSE THE EXISTING AUDIO POLICY

The previous hardware enablement mission addressed USB-C audio:

```text
HW-USBC-AUDIO-01
```

Inspect its actual implementation and completion status.

Do not assume it has already been completed successfully.

If a canonical Nuxel audio routing policy now exists, extend it.

If the USB-C mission is incomplete, preserve its existing work and integrate analogue support into the same intended architecture.

Do not create:

- A separate headphone routing daemon competing with USB-C routing.
- A second audio server.
- A second default-device manager.
- A separate telephony route authority.
- Multiple conflicting udev scripts.
- Independent application-specific audio routing policies.
- Another high-frequency hardware polling service.

The desired architecture is:

```text
Hardware detection
    ├── Internal audio codec jack detection
    ├── USB-C audio detection
    └── Bluetooth audio detection
                    │
                    ▼
        Canonical Nuxel audio policy
                    │
        ┌───────────┴───────────┐
        ▼                       ▼
  Output selection        Input selection
        │                       │
        ▼                       ▼
  Media / system / call   Recording / call uplink
```

Input and output selection must be independent.

A connected headphone output does not imply that an external microphone exists.

---

# 5. SAFETY AND EXISTING FUNCTIONALITY

Before making changes, preserve:

- Existing repository changes.
- Working LTE and mobile networking.
- SMS functionality.
- Existing native telephony.
- Existing circuit-switched call audio transport.
- Existing telephony audio jitter-buffer work.
- Existing clock-drift corrections.
- Internal speaker functionality.
- Internal earpiece functionality.
- Internal microphone functionality.
- USB-C audio implementation.
- Bluetooth audio implementation.
- Nuxel Amp.
- Existing audio settings.
- Existing boot and recovery mechanisms.

Do not perform destructive repository resets.

Do not replace the entire audio stack.

Do not disable SELinux.

Do not weaken audio device permissions globally.

Do not add Android AudioFlinger, Android audio HALs, libhybris or proprietary Android userspace services.

Do not modify modem firmware.

Do not alter modem boot sequences.

Do not blindly modify codec registers.

Do not blindly enable every ALSA mixer control.

Do not enable undocumented headphone amplifier or microphone bias sequences.

Do not apply unsafe headphone gain.

Do not flash BOOT, DTB, DTBO or other partitions without separate authorization and verified rollback preparation.

If kernel changes are genuinely necessary, complete the offline investigation, patch preparation and build first.

If a reboot is required, preserve the existing Nuxel recovery agreement:

Unexpectedly returning to TWRP constitutes failure.

Begin playback at conservative listening volume.

Avoid loud pops, clicks, feedback and sudden gain changes.

---

# 6. PHASE 00 — BASELINE AND REPOSITORY AUDIT

Record:

- Repository branch.
- Repository revision.
- Nuxel version.
- Working-tree status.
- Kernel version.
- Kernel configuration.
- Actual installed audio stack.
- ALSA sound cards.
- Existing codec driver.
- Existing ALSA SoC machine driver.
- Existing jack-detection mechanism.
- Existing mixer configuration.
- Existing UCM configuration.
- Existing audio routing policy.
- Existing telephony audio architecture.
- Existing Nuxel Amp backend.
- Existing Notes implementation.
- USB-C audio mission status.

Search the entire repository for:

```text
headphone
headphones
headset
headset-mic
headphone-jack
jack-detect
jack_detect
jackdet
jack_state
h2w
SND_JACK_HEADPHONE
SND_JACK_MICROPHONE
SND_JACK_HEADSET
snd_soc_jack
snd_soc_jack_report
SW_HEADPHONE_INSERT
SW_MICROPHONE_INSERT
extcon
codec
ASoC
DAPM
DPCM
ALSA
UCM
ucm2
amixer
alsactl
tinymix
pipewire
wireplumber
pulseaudio
speaker
earpiece
receiver
micbias
headphone amplifier
audio-routing
audio-policy
telephony
call-audio
pcm
jitter
resample
clock-drift
DTMF
```

Identify all components capable of:

- Detecting jack insertion.
- Classifying connected accessories.
- Selecting headphone playback.
- Enabling the headphone amplifier.
- Muting internal speakers.
- Selecting internal microphones.
- Selecting external microphones.
- Changing audio server profiles.
- Opening direct ALSA PCM streams.
- Changing telephony routes.
- Restoring audio state after calls.
- Restoring audio state after unplugging.

Trace actual production paths.

Do not mistake archived Android configuration, historical experiments or unused source files for active runtime implementations.

Create:

```text
docs/hardware/jack-audio/BASELINE.md
docs/hardware/jack-audio/ARCHITECTURE.md
docs/hardware/jack-audio/ROOT_CAUSES.md
```

Immediately continue to live hardware investigation.

---

# 7. PHASE 01 — IDENTIFY THE ACTUAL ANALOGUE AUDIO HARDWARE

Determine the actual audio hardware present in this Samsung Galaxy S10+.

Do not assume the codec model based solely on another Samsung device or another Galaxy S10 variant.

Inspect:

- Kernel device tree.
- Kernel ALSA SoC drivers.
- Machine driver.
- Codec driver.
- Platform audio driver.
- Sound card registration.
- Audio DSP integration where applicable.
- Jack-detection implementation.
- Headphone amplifier implementation.
- Relevant regulator and clock dependencies.

Collect appropriate read-only diagnostics:

```bash
uname -a
cat /proc/asound/cards
cat /proc/asound/pcm
aplay -l
arecord -l
aplay -L
arecord -L
ls -l /dev/snd/
cat /proc/bus/input/devices
```

Inspect available mixer controls:

```bash
amixer -c <actual-card> scontrols
amixer -c <actual-card> contents
```

Inspect relevant kernel logs:

```bash
dmesg
journalctl -k -b
```

Inspect available runtime interfaces:

```text
/sys/class/sound/
/sys/class/input/
/sys/class/switch/
/sys/class/extcon/
/sys/class/gpio/
/sys/kernel/debug/asoc/
```

Only inspect interfaces that actually exist.

Debugfs access must remain read-only during initial investigation.

Determine:

- Whether the codec driver is registered.
- Whether the sound card is operational.
- Whether headphone insertion is detected.
- Whether headphone removal is detected.
- Whether the jack is classified correctly.
- Whether headphone playback routes exist.
- Whether the headphone amplifier is enabled appropriately.
- Whether internal speaker routing is disabled appropriately.
- Whether the internal microphone remains available.

Record actual hardware evidence.

Do not invent codec names, register addresses or mixer controls.

---

# 8. PHASE 02 — JACK DETECTION AND ACCESSORY CLASSIFICATION

The currently connected headphones have no microphone.

Determine how the actual kernel reports the accessory.

Possible mechanisms include:

```text
ALSA jack controls
ALSA SoC jack reporting
Linux input switch events
SW_HEADPHONE_INSERT
SW_MICROPHONE_INSERT
extcon events
Samsung vendor jack-detection interfaces
Codec interrupt events
```

These are investigation candidates, not assumed active interfaces.

Inspect the actual implementation.

Determine whether the device can distinguish:

- No accessory.
- Headphones without microphone.
- Headset with microphone.
- Unknown accessory.
- Partially inserted connector.
- Accessory removal.

The expected logical state for the currently connected headphones is:

```json
{
  "jack_inserted": true,
  "headphone_available": true,
  "headset_microphone_available": false,
  "internal_microphone_available": true
}
```

This is the desired logical state, not fabricated hardware evidence.

If the current implementation incorrectly reports a microphone-equipped headset, identify and repair the classification defect.

Do not simply force all accessories to be treated as microphone-free headphones.

Future microphone-equipped TRRS headsets should remain supportable.

Investigate jack detection during:

- Boot with headphones connected.
- Insertion after boot.
- Removal.
- Rapid reconnect.
- Suspend and resume.
- Screen off.
- Active media playback.
- Active telephone calls.

Use actual physical insertion/removal events to validate hardware detection.

Prefer event-driven notification over polling.

Implement appropriate debounce handling where necessary.

Do not create an aggressive polling loop to compensate for a missing event subscription.

---

# 9. PHASE 03 — KERNEL AND ALSA SOC DRIVER INVESTIGATION

The handset uses a Samsung-derived Linux 4.14 kernel.

Investigate the actual configuration and driver implementation.

Relevant configuration families may include:

```text
CONFIG_SOUND
CONFIG_SND
CONFIG_SND_PCM
CONFIG_SND_SOC
CONFIG_SND_JACK
CONFIG_INPUT
CONFIG_EXTCON
```

Also inspect the actual device-specific codec, machine-driver and jack-detection configuration.

Do not blindly enable every candidate.

Determine whether the necessary functionality is:

- Built into the kernel.
- Available as modules.
- Missing.
- Present but disabled.
- Present but incorrectly initialized.
- Present but not exposed to userspace.
- Present but missing a required codec route.
- Present but failing to classify the accessory.

Investigate:

- ALSA SoC DAPM routes.
- Codec headphone output widgets.
- Headphone amplifier dependencies.
- Audio routing muxes.
- Jack interrupt handling.
- Jack detection power requirements.
- Accessory impedance classification.
- Microphone detection.
- Runtime power management.
- Codec clocks.
- Audio DSP dependencies.
- Suspend/resume behavior.

Inspect existing driver documentation and source before changing mixer sequences.

If the internal codec already supports headphone playback, prefer userspace routing fixes.

If kernel changes are genuinely necessary:

1. Identify the precise missing or defective implementation.
2. Locate the authoritative kernel source.
3. Implement the smallest justified correction.
4. Compile the required kernel or module artifacts.
5. Verify target ABI compatibility.
6. Prepare recovery and rollback artifacts.
7. Obtain explicit authorization before risky installation or flashing.

Do not perform speculative register writes or arbitrary GPIO manipulation.

---

# 10. PHASE 04 — COMPLETE THE ANALOGUE HEADPHONE PLAYBACK PATH

Trace the complete hardware playback chain.

Expected logical architecture:

```text
Application audio
        ↓
Existing Nuxel audio server or PCM backend
        ↓
ALSA playback PCM
        ↓
Samsung audio platform / DSP path
        ↓
Internal audio codec
        ↓
Headphone output mixer
        ↓
Headphone amplifier
        ↓
3.5 mm jack
        ↓
Left and right headphone channels
```

Determine the actual path rather than assuming this exact implementation.

Investigate:

- Playback PCM identity.
- PCM format.
- Sample rate.
- Channel count.
- Codec routing.
- Mixer switches.
- Mixer gain.
- Digital volume.
- Analogue headphone volume.
- Amplifier enablement.
- Speaker muting.
- Earpiece muting.
- DAPM power state.
- Audio clock configuration.

Capture a baseline of the existing mixer state.

Identify the minimum correct set of controls needed for headphone playback.

Use documented codec and machine-driver behavior.

Do not blindly copy Android mixer paths into Nuxel without understanding each control.

Historical vendor mixer configurations may be used as evidence for hardware routing, but production integration must remain native Linux.

Implement appropriate ALSA UCM/UCM2 routing where supported by the actual stack.

Ensure the correct route is selected persistently and restored when necessary.

Do not leave the solution as a sequence of manually executed `amixer` commands.

---

# 11. PHASE 05 — INTERNAL MICROPHONE RETENTION

This is a mandatory mission requirement.

The connected headphones do not contain a microphone.

The phone must continue using its internal microphone.

Output and input routing must be independent.

Expected configuration:

```text
Playback output: Analogue headphones
Recording input: Internal microphone
Call downlink: Analogue headphones
Call uplink: Internal microphone
```

Investigate whether the current audio stack automatically changes both input and output when a headphone jack is inserted.

Correct any behavior that:

- Selects a nonexistent headset microphone.
- Disables the internal microphone.
- Activates an unavailable external capture endpoint.
- Selects a silent capture route.
- Changes microphone gain incorrectly.
- Breaks telephony uplink.

Verify actual internal microphone routing.

Do not merely check that a capture device exists.

Use the actual selected source, codec route and capture PCM.

Perform a short owner-authorized microphone capture test.

Inform the owner when recording starts.

Use a short deliberate spoken phrase or microphone tap.

Do not continuously record the owner.

Do not record private conversations.

Do not upload microphone recordings.

Delete temporary recordings after validation.

If microphone-equipped headsets are supported by the hardware, implement capability-aware selection for future accessories:

```text
Headphones without microphone:
    Headphone output
    Internal microphone input

Headset with verified microphone:
    Headphone output
    Headset microphone input

Unknown microphone capability:
    Preserve working internal microphone
    Do not select an unverified external input
```

The currently connected microphone-free headphones must pass the first case.

Do not claim physical validation of a microphone-equipped headset without testing one.

---

# 12. PHASE 06 — AUDIO SERVER AND SESSION MANAGER INTEGRATION

Inspect the actual active Nuxel audio server.

If PipeWire and WirePlumber are active, investigate:

```bash
wpctl status
pw-cli ls Node
pw-cli ls Device
pw-dump
pw-top
```

If PulseAudio is active, investigate:

```bash
pactl info
pactl list cards
pactl list sinks
pactl list sources
pactl list sink-inputs
pactl list source-outputs
```

Use commands appropriate to the actual installed stack.

Determine whether analogue headphones appear as:

- A port on the internal sound card.
- An ALSA UCM device.
- An audio server route.
- A distinct logical sink.
- A direct ALSA-only route.
- Another supported representation.

Do not assume the headphone jack must create a new ALSA sound card.

Unlike digital USB headphones, analogue headphones will commonly use the existing internal sound card and codec.

The correct solution may involve switching an existing sink's port rather than changing the default sink.

Investigate:

- Port availability.
- Device profiles.
- UCM route activation.
- Default sink selection.
- Default source selection.
- Session manager policy.
- Existing stream migration.
- Direct ALSA clients.
- Telephony bypass paths.
- Route persistence.
- Device permissions.

Correct the actual failure.

Do not start a second audio server.

Do not introduce a separate competing session manager.

---

# 13. PHASE 07 — CANONICAL AUTOMATIC AUDIO ROUTING

Extend the existing Nuxel audio routing policy.

The newly connected analogue headphones must automatically become the preferred output when no explicit user override exists.

Define a deterministic policy for:

- Analogue headphones.
- Analogue headsets.
- USB-C headphones.
- USB-C headsets.
- Bluetooth audio.
- Internal speaker.
- Internal earpiece.
- Internal microphone.

Do not break existing USB-C behavior.

If multiple external audio devices are connected simultaneously, use the existing documented user-selection policy.

If no such policy exists, implement a predictable policy such as the most recently connected eligible external output, while respecting explicit user selections.

Input selection must remain capability-aware.

## On analogue headphone insertion

1. Receive actual jack insertion event.
2. Debounce the event appropriately.
3. Determine accessory classification.
4. Activate the correct codec headphone route.
5. Select the appropriate audio server port or endpoint.
6. Migrate active media streams where necessary.
7. Disable unintended internal speaker output.
8. Preserve internal microphone selection.
9. Update active call routing if a call exists.
10. Publish accurate audio state to Nuxel UI consumers.

## On analogue headphone removal

1. Receive actual jack removal event.
2. Invalidate the headphone route.
3. Disable headphone amplifier routing appropriately.
4. Restore the correct internal output.
5. Preserve internal microphone functionality.
6. Restore active call routing where necessary.
7. Update Nuxel UI state.
8. Release unnecessary resources.

For media playback, prefer pausing on headphone removal unless an explicit existing user preference requests continued speaker playback.

For an active telephone call, restore the internal earpiece rather than automatically enabling loudspeaker.

## Requirements

- Event-driven implementation.
- Idempotent route transitions.
- No restart storms.
- No duplicate audio routing services.
- No unnecessary audio server restarts.
- No repeated codec reconfiguration for unchanged state.
- No stale accessory state.
- No route oscillation.
- No hardcoded unstable card indices.
- No unexpected speaker leakage.

---

# 14. PHASE 08 — NUXEL AMP INTEGRATION

Locate the installed Nuxel Amp application.

Inspect its actual audio backend.

Determine whether it uses:

- GStreamer.
- PipeWire.
- PulseAudio.
- ALSA.
- Another native Linux playback backend.

Nuxel Amp must follow the operating system's selected audio route.

It must not permanently select:

```text
Internal speaker
Internal earpiece
A fixed ALSA device
A fixed audio server port
A stale output route
```

If Nuxel Amp already follows the default system audio route, do not modify it unnecessarily.

Correct the system routing implementation instead.

Preserve:

- MP3 playback.
- WAV playback.
- Play/pause.
- Stop.
- Seek.
- Playlist behavior.
- Volume control.
- Existing GTK interface.
- Existing Nuxel Amp appearance.
- Background playback.

Locate these exact test files:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
Ill Dynamics - Explode [WIP 1.04].wav
```

Verify:

- File existence.
- File readability.
- Audio format.
- File integrity.
- Successful decoding.
- Sample rate.
- Channel count.

Quote filenames correctly in shell commands.

Transfer the files to an appropriate handset music directory if necessary.

Verify transfer integrity using SHA-256.

Do not modify the original files.

Do not commit the music files into Git.

---

# 15. PHASE 09 — INTERACTIVE NOTES FEEDBACK PROTOCOL

Reuse the scoped Notes feedback mechanism from the USB-C audio mission if available.

Do not create a second competing feedback system.

The owner will open the Notes application and enter:

```text
yes
```

if the music is audible through the analogue headphones.

The owner will enter:

```text
no
```

if it is not audible.

No valid response within 30 seconds means the attempt has not received positive physical confirmation.

## Feedback channel

Inspect the actual Notes implementation.

Use an existing authorized mechanism such as:

- Application IPC.
- Application state API.
- Dedicated test note.
- Existing test-only instrumentation.
- Scoped observation of the designated test text field.

If necessary, create a dedicated temporary test note:

```text
NUXEL 3.5 MM AUDIO TEST
```

Do not access unrelated notes.

Do not install a global keylogger.

Do not monitor unrelated applications.

Do not delete or overwrite existing owner notes.

If the Notes application only saves text after an explicit save action, implement or reuse a scoped test mechanism that observes the designated active test field.

The owner must be able to type the response without additional unnecessary actions.

## Attempt isolation

Every test attempt requires:

- Unique attempt identifier.
- Test format.
- Start timestamp.
- Actual playback state.
- Actual output route.
- Fresh response field or baseline.
- Response deadline.
- Recorded owner response.

Before every attempt:

1. Clear only the dedicated test response field or establish a new attempt-specific field.
2. Reject responses from previous attempts.
3. Start the intended playback.
4. Verify actual playback activity.
5. Verify actual analogue headphone routing.
6. Notify the owner.
7. Start the 30-second response window.

The owner must receive the full 30 seconds after actual playback begins and the test is announced.

Accept exact case-insensitive responses after trimming whitespace:

```text
yes
no
```

Do not accept arbitrary text merely containing `yes`.

Never write `yes` on behalf of the owner.

## Feedback interpretation

```text
Fresh yes:
    Physical playback confirmed.
    Record PASS.

Fresh no:
    Physical playback failed.
    Collect diagnostics.
    Investigate.
    Implement correction.
    Retest.

Empty response after 30 seconds:
    No positive confirmation.
    Record TIMEOUT / UNCONFIRMED.
    Investigate playback and feedback availability.
    Retest when appropriate.
```

If the feedback mechanism itself is inaccessible, repair it separately.

Do not mistake a broken Notes observation mechanism for proof of broken headphone audio.

---

# 16. PHASE 10 — PHYSICAL MP3 ACCEPTANCE TEST

Open Nuxel Amp.

Load:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

Start playback at a safe listening volume.

Verify:

- MP3 decoder operational.
- Playback position advancing.
- Audio stream active.
- Correct analogue headphone route selected.
- Headphone codec output active.
- Internal speaker output not active for the same stream.
- Internal microphone remains selected.
- No persistent underruns.
- Playback continues when Notes becomes foreground.

Announce:

```text
3.5 MM HEADPHONE MP3 TEST — ATTEMPT <N>

Nuxel Amp is playing:

Ill Dynamics - Explode [WIP 1.04].mp3

Please enter yes in the dedicated Notes test field if you hear
the music through the connected 3.5 mm headphones.

Enter no if you do not hear it.

You have 30 seconds.
```

Wait for the actual owner response.

If `yes`:

- Record physical MP3 playback as PASS.
- Stop or pause playback.
- Proceed to the WAV test.

If `no` or timeout:

- Record the failed or unconfirmed attempt.
- Stop playback safely.
- Collect relevant diagnostics.
- Investigate the actual failure.
- Implement a correction.
- Rebuild and deploy where necessary.
- Restart playback.
- Open a fresh 30-second response window.

Continue until a genuine owner-generated `yes` is received or an unavoidable blocker requires owner intervention.

Do not repeatedly replay the same unchanged failing configuration.

---

# 17. PHASE 11 — PHYSICAL WAV ACCEPTANCE TEST

After successful MP3 confirmation, open:

```text
Ill Dynamics - Explode [WIP 1.04].wav
```

in Nuxel Amp.

Verify actual playback and analogue headphone routing.

Announce:

```text
3.5 MM HEADPHONE WAV TEST — ATTEMPT <N>

Nuxel Amp is playing:

Ill Dynamics - Explode [WIP 1.04].wav

Please enter yes in the dedicated Notes test field if you hear
the music through the connected 3.5 mm headphones.

Enter no if you do not hear it.

You have 30 seconds.
```

Apply the same feedback protocol.

Require an independent fresh response.

Do not reuse the MP3 confirmation.

If WAV fails while MP3 succeeds, investigate:

- WAV decoding.
- PCM format.
- Sample rate.
- Channel layout.
- Audio conversion.
- Audio backend behavior.
- Codec route state.
- Stream migration.
- Volume state.

Do not unnecessarily modify the already working MP3 path.

The media acceptance gate requires:

```text
MP3 physical analogue playback: PASS
WAV physical analogue playback: PASS
Correct headphone output route: PASS
Internal speaker isolation: PASS
Background playback: PASS
Internal microphone retention: PASS
```

Only proceed to the live telephony acceptance phase after both physical media playback tests have passed.

---

# 18. PHASE 12 — AUDIO QUALITY AND STEREO VALIDATION

Verify that headphone playback is not merely audible but correctly implemented.

Investigate:

- Left channel output.
- Right channel output.
- Stereo separation.
- Incorrect mono conversion.
- Distortion.
- Clipping.
- Excessive noise.
- Unexpected DC-related transients.
- Pops during route changes.
- Clicks during playback start/stop.
- Incorrect volume mapping.
- Excessive headphone gain.
- Unstable codec power state.

Use safe diagnostic signals where necessary.

Do not expose the owner to loud test tones.

Use the supplied music files as the final real-world playback tests.

If separate channel verification requires owner feedback, use the same scoped Notes protocol.

Do not claim stereo correctness merely because a two-channel PCM stream exists.

---

# 19. PHASE 13 — HOTPLUG AND AUTOMATIC SWITCHING

Ask the owner to physically disconnect and reconnect the headphones during controlled testing.

Do not simulate removal in software and claim that hardware jack detection has been verified.

## Test A — Connected while idle

Verify:

- Actual insertion detection.
- Correct headphone classification.
- Automatic output route selection.
- Internal microphone retained.
- No manual settings changes required.

## Test B — Connected during media playback

Start Nuxel Amp using the internal speaker at a conservative volume.

Ask the owner to connect the headphones.

Verify:

- Actual jack insertion event.
- Existing media stream automatically moves to the headphone route.
- Internal speaker stops playing the media.
- Internal microphone remains selected.
- No audio service restart.
- No persistent playback interruption.

Request a fresh Notes confirmation using the 30-second protocol.

## Test C — Disconnected during playback

Verify:

- Actual removal event.
- Headphone route invalidated.
- Safe media pause or configured fallback.
- Internal speaker remains available.
- Internal microphone remains available.
- No maximum-volume speaker playback.
- No stale headphone state.

## Test D — Reconnected

Verify:

- Automatic rediscovery.
- Automatic headphone route activation.
- Correct resumed or restarted playback.
- Internal microphone retention.

## Test E — Repeated hotplug

Perform at least five controlled insertion/removal cycles when the owner is available.

Verify:

- No duplicate audio nodes.
- No leaked PCM handles.
- No route oscillation.
- No stale mixer state.
- No accumulating memory leaks.
- No stuck headphone amplifier state.
- No incorrect headset microphone selection.

## Test F — Boot with headphones connected

When reboot testing is authorized, verify that headphones connected before boot are detected and selected after audio initialization.

## Test G — Suspend and resume

Verify that headphone routing and internal microphone functionality recover after supported suspend/resume transitions.

## Test H — Cross-accessory regression

If the USB-C earphones from the previous mission are available, verify that switching between USB-C and analogue headphones does not create conflicting routes.

Do not require the owner to connect both simultaneously unless needed for a specific authorized test.

Record any physical test that remains unavailable.

---

# 20. PHASE 14 — TELEPHONY AUDIO ARCHITECTURE INVESTIGATION

Investigate the existing native Nuxel circuit-switched telephony audio implementation.

Trace both audio directions independently.

## Required downlink

```text
Remote caller / mobile network
        ↓
Modem
        ↓
Existing Nuxel telephony audio transport
        ↓
Existing PCM / audio processing
        ↓
Internal codec headphone playback route
        ↓
3.5 mm headphones
```

## Required uplink

```text
Phone internal microphone
        ↓
Internal codec capture route
        ↓
Existing PCM / audio processing
        ↓
Existing Nuxel telephony audio transport
        ↓
Modem
        ↓
Mobile network / remote caller
```

Do not assume that changing the default media output automatically changes telephony output.

The call audio bridge may directly open internal ALSA PCM devices.

The codec may also have separate media and voice routing paths.

Inspect:

- Call PCM devices.
- Media PCM devices.
- Direct ALSA access.
- Audio server integration.
- Call start.
- Call end.
- Route changes.
- Voice playback mixers.
- Voice capture mixers.
- Internal microphone routing.
- Headphone amplifier activation.
- Call volume.
- Microphone mute.
- PCM format.
- Sample-rate negotiation.
- Jitter buffers.
- Clock drift correction.
- Thread synchronization.
- Resampling.
- Buffer handling.
- Echo cancellation.
- Noise suppression.
- DTMF transmission.

Preserve the existing working telephony audio improvements.

Do not remove the current jitter-buffer implementation to make headphone playback work.

---

# 21. PHASE 15 — IMPLEMENT ANALOGUE TELEPHONY ROUTING

Integrate analogue headphone support into the canonical Nuxel telephony routing policy.

When a call begins with the current headphones connected:

- Select analogue headphone playback for downlink.
- Retain the internal microphone for uplink.
- Suppress internal speaker output.
- Suppress internal earpiece output.
- Preserve call volume controls.
- Preserve microphone mute controls.
- Preserve DTMF transmission.
- Preserve call termination.
- Preserve call stability.

Do not select a headset microphone simply because the headphone jack is occupied.

The current headphones do not contain one.

## Audio format handling

Determine the actual modem-side audio format and internal codec-side format.

Implement appropriate conversion only where necessary.

Account for:

- Narrowband and wideband call formats.
- Mono call audio.
- Stereo headphone playback.
- Correct playback channel mapping.
- Internal microphone capture format.
- Existing sample-rate conversion.
- Existing clock-domain handling.
- Stable latency.
- Bounded buffering.
- Underrun and overrun handling.

Avoid unnecessary new resampling stages.

Do not assume that analogue routing requires a different hardware clock from the existing internal codec path.

Verify the actual architecture.

## Mid-call insertion

When headphones are connected during an active call:

- Keep the call established.
- Switch downlink to analogue headphones.
- Retain the internal microphone.
- Avoid restarting the modem.
- Avoid terminating the call.
- Avoid deadlocks.
- Avoid excessive audio interruption.

## Mid-call removal

When headphones are removed:

- Restore the internal earpiece.
- Retain the internal microphone.
- Keep the call established.
- Avoid exposing private call audio through loudspeaker.
- Restore stable bidirectional audio.

## Call priority

During an active call:

- Apply the existing media interruption policy.
- Pause or attenuate Nuxel Amp appropriately.
- Prevent media playback from entering the call uplink.
- Preserve ringtone and notification policy.
- Restore normal media routing after the call ends.

---

# 22. PHASE 16 — LIVE TELEPHONY ACCEPTANCE USING 1200

Do not begin until:

```text
MP3 physical headphone playback: PASS
WAV physical headphone playback: PASS
Analogue headphone output routing: PASS
Internal microphone retention: PASS
```

Stop Nuxel Amp playback before initiating the call.

Verify:

- Modem online.
- SIM available.
- Mobile network registered.
- Telephony service operational.
- Analogue headphones connected.
- Correct headphone output route available.
- Internal microphone available.

Use the existing supported Nuxel telephony API or Phone application to initiate a call to:

```text
1200
```

This is the only destination authorized for automated live call testing in this mission.

Do not call alternative numbers.

Do not call emergency services.

Do not initiate multiple simultaneous calls.

Use reasonable bounded call durations.

Terminate each completed or failed attempt before initiating another.

## Owner DTMF feedback

The owner will listen to the call through the analogue headphones.

The owner will use the Nuxel Phone application's keypad to provide feedback.

```text
* = Call audio works correctly through the 3.5 mm headphones.

# = Call audio is missing, distorted, incorrectly routed,
    intermittent or otherwise not working correctly.
```

Reuse the scoped DTMF feedback mechanism from the USB-C audio mission where available.

Detect actual local DTMF requests associated with the current call.

Do not rely on recognizing audible tones through the microphone.

Do not mistake remote IVR tones for owner feedback.

Do not generate `*` or `#` on behalf of the owner.

Associate feedback with:

- Current call identifier.
- Current test attempt.
- Current route configuration.
- Current timestamp.

## Call attempt procedure

For every attempt:

1. Verify headphones remain physically connected.
2. Verify correct accessory classification.
3. Record current output route.
4. Record current input route.
5. Verify internal microphone selection.
6. Record current telephony audio configuration.
7. Initiate the call to 1200.
8. Wait for actual call establishment.
9. Verify downlink PCM activity.
10. Verify uplink PCM activity.
11. Verify analogue headphone playback route.
12. Verify internal microphone capture route.
13. Notify the owner that the test is ready.
14. Wait for owner DTMF feedback.

Announce:

```text
3.5 MM HEADPHONE TELEPHONY TEST — ATTEMPT <N>

The call to 1200 is active.

Please listen through the connected 3.5 mm headphones.

Press * if call audio is working correctly through the headphones.

Press # if audio is missing, distorted, incorrectly routed,
intermittent or otherwise not working correctly.

The phone's internal microphone remains selected because
these headphones do not have a microphone.
```

Give the owner at least 30 seconds after call establishment and announcement to listen and respond.

## If the owner presses *

Record:

```text
ANALOGUE HEADPHONE TELEPHONY DOWNLINK: PHYSICALLY VERIFIED
```

Terminate the test call cleanly.

Verify normal audio routing restoration.

Continue with any remaining microphone and hotplug regression tests.

Do not treat `*` as automatic proof of remote-party microphone intelligibility.

## If the owner presses #

Record:

```text
ANALOGUE HEADPHONE TELEPHONY PHYSICAL TEST: FAIL
```

Terminate the failed call safely.

Immediately collect relevant diagnostics.

Investigate:

- Incorrect codec route.
- Incorrect call playback mixer.
- Incorrect headphone amplifier state.
- Internal earpiece still selected.
- Internal speaker still selected.
- Incorrect audio server port.
- Direct ALSA call path bypassing routing policy.
- Incorrect microphone selection.
- Incorrect call PCM device.
- Unsupported sample rate.
- Incorrect channel conversion.
- Audio bridge failure.
- Jitter-buffer instability.
- Clock drift.
- PCM underruns.
- PCM overruns.
- Incorrect mute state.
- Incorrect mixer gain.
- Media and telephony contention.
- Incorrect route lifecycle.
- Call audio thread failures.

Identify the actual cause.

Implement a correction.

Compile and deploy corrected artifacts where necessary.

Verify the corrected route.

Initiate another call to 1200.

Wait for another owner response.

Continue the engineering cycle until a genuine owner-generated `*` is received.

## If no response is received

Do not declare success.

Terminate the call after the bounded test window.

Determine whether:

- The owner could not hear audio.
- The call failed.
- The DTMF feedback mechanism failed.
- The owner was unavailable.
- The Phone application prevented feedback.

Do not blindly initiate endless unanswered calls.

Continue investigating independently where possible.

Resume live testing when the owner is available.

If repeated call setup failures, rate limits, unexpected charges or network restrictions occur, stop automatic redialing and report the blocker.

A failed test must not become an infinite call loop without engineering progress.

---

# 23. PHASE 17 — VERIFY INTERNAL MICROPHONE TELEPHONY UPLINK

The currently connected headphones do not have a microphone.

Therefore the required call uplink path is:

```text
Internal microphone
        ↓
Internal codec capture
        ↓
Existing telephony audio bridge
        ↓
Modem uplink transport
```

Verify:

- Internal microphone selected.
- No nonexistent headset microphone selected.
- Correct codec capture route.
- Correct capture PCM.
- Correct microphone gain.
- Correct mute state.
- Actual capture activity.
- Actual telephony uplink activity.
- Stable simultaneous headphone playback and internal microphone capture.

Collect privacy-preserving evidence:

- Selected capture endpoint identity.
- Capture frame counts.
- PCM timestamps.
- Signal level statistics.
- Audio bridge frame counts.
- Modem-side uplink submission counters.
- Underrun and overrun counters.

Ask the owner to provide a short deliberate microphone test during an authorized test window.

Do not store ordinary telephone conversations.

Do not log raw call audio.

A successful 1200 downlink test and owner `*` confirmation do not independently prove remote microphone intelligibility.

If the service offers an appropriate voice interaction, use it only where suitable.

Otherwise report separately:

```text
Internal microphone selection: PASS
Internal microphone local capture: PASS
Internal microphone telephony bridge: PASS
Modem uplink transport: PASS
Remote-party intelligibility: NOT YET VERIFIED
```

For full remote-party intelligibility verification, use a separately owner-authorized call to a consenting recipient or authorized audio echo service.

Do not automatically dial another destination.

---

# 24. PHASE 18 — NUXEL SYSTEM UI INTEGRATION

Integrate analogue headphone state into the existing Nuxel audio UI.

Investigate:

- Quick Settings audio controls.
- Sound settings.
- Volume overlay.
- Phone audio route selector.
- Existing headphone indicators.
- Existing microphone privacy indicators.
- Existing audio provider.
- USB-C audio state integration.

Do not create a competing settings implementation.

Expose accurate state through the existing authoritative provider.

Suggested user-facing route names:

```text
Phone speaker
Phone earpiece
3.5 mm headphones
3.5 mm headset
USB-C earphones
Bluetooth audio
Internal microphone
```

Only expose routes that actually exist.

For the current headphones, the UI must accurately represent:

```text
Output: 3.5 mm headphones
Input: Internal microphone
```

Do not display:

```text
Headset microphone active
```

when no headset microphone exists.

Ensure:

- Headphone route appears after insertion.
- Headphone route disappears after removal.
- Active output is accurately displayed.
- Active input is accurately displayed.
- Call route selection remains functional.
- Manual route overrides are respected.
- Automatic routing follows the documented policy.
- No stale headphone indicator remains after unplugging.

---

# 25. PHASE 19 — PERFORMANCE AND RESOURCE EFFICIENCY

Nuxel is entering a dedicated performance optimization phase.

Do not introduce additional technical debt to enable the headphone jack.

Prevent:

- High-frequency jack-state polling.
- Repeated ALSA card scans.
- Repeated audio server restarts.
- Repeated codec reconfiguration.
- Duplicate routing services.
- Unnecessary process spawning.
- Busy loops.
- Excessive resampling.
- Duplicate audio streams.
- Unbounded audio queues.
- Excessive logging.
- Stale PCM handles.
- Memory leaks.
- Unnecessary codec power consumption.

Prefer existing event-driven jack detection.

Measure where possible:

- Jack insertion detection latency.
- Jack removal detection latency.
- Route switching latency.
- Media playback CPU usage.
- Telephony CPU usage.
- Audio routing CPU overhead.
- Memory usage.
- Wakeups.
- PCM underruns.
- PCM overruns.
- Buffer occupancy.
- Codec power state.

Target automatic route switching within approximately one second after a valid, stable jack event when hardware permits.

Do not compromise stable audio to achieve an arbitrary latency target.

Measure before and after.

Do not invent performance improvement percentages.

---

# 26. PHASE 20 — AUTOMATED REGRESSION TESTS

Create dedicated tests under:

```text
tests/hardware/jack-audio/
```

Reuse shared audio policy tests where appropriate.

## Jack detection

Test:

- Headphones inserted.
- Headphones removed.
- Headphones without microphone.
- Headset with microphone.
- Unknown accessory.
- Partial insertion.
- Duplicate events.
- Rapid reconnect.
- Connected before boot.
- Suspend/resume.
- Missing jack state.

## Routing

Test:

- Automatic headphone output selection.
- Internal microphone retention.
- No nonexistent headset microphone selection.
- Internal output restoration.
- Manual route override.
- Existing stream migration.
- Safe unplug behavior.
- Audio server restart.
- Stale route recovery.
- USB-C coexistence.
- Bluetooth coexistence.

## Media

Test:

- MP3 playback.
- WAV playback.
- Stereo playback.
- Sample-rate negotiation.
- Background playback.
- Stream migration.
- Playback pause on disconnect.
- Volume preservation.
- Internal speaker isolation.

## Telephony

Test:

- Call start with headphones connected.
- Call start without headphones.
- Headphone insertion during call.
- Headphone removal during call.
- Internal microphone retention.
- Full-duplex audio.
- PCM format conversion.
- Jitter-buffer stability.
- Call volume.
- Microphone mute.
- Call termination.
- Media route restoration.

## Interactive feedback

Test:

- Fresh Notes `yes`.
- Fresh Notes `no`.
- Empty response timeout.
- Stale Notes response rejection.
- Attempt-specific feedback isolation.
- Owner-generated DTMF `*`.
- Owner-generated DTMF `#`.
- Remote DTMF rejection.
- Previous-call feedback rejection.
- No fabricated confirmation.

## Security and privacy

Test:

- No global keylogging.
- No unrelated Notes access.
- No continuous microphone recording.
- No raw call audio logging.
- No unnecessary permission weakening.
- No unexpected loudspeaker exposure during private calls.

Use mocked hardware events where necessary.

Clearly distinguish mocked tests from physical hardware verification.

Do not claim physical accessory classification or audio quality based solely on unit tests.

---

# 27. PHASE 21 — DIAGNOSTICS

Extend the existing Nuxel audio diagnostic command from the USB-C mission if available.

Suggested existing interface:

```text
nuxel-audio-status
```

Do not create a separate competing diagnostic system.

Support human-readable and JSON output.

Report:

- Analogue jack presence.
- Accessory classification.
- Jack detection provider.
- Headphone availability.
- Headset microphone availability.
- Internal microphone availability.
- Actual codec identity.
- Actual ALSA card.
- Actual playback route.
- Actual capture route.
- Current audio server.
- Default output.
- Default input.
- Active media output.
- Active call output.
- Active call input.
- Headphone amplifier state where observable.
- Internal speaker route state.
- Internal earpiece route state.
- Explicit user override.
- Last jack event.
- Last route transition.
- Playback frame counters.
- Capture frame counters.
- Underrun counters.
- Overrun counters.
- Relevant errors.

Illustrative expected result:

```json
{
  "analogue_jack_connected": true,
  "accessory_type": "headphones_without_microphone",
  "headphone_available": true,
  "headset_microphone_available": false,
  "internal_microphone_available": true,
  "default_output": "analogue_headphones",
  "default_input": "internal_microphone",
  "media_output": "analogue_headphones",
  "call_output": "analogue_headphones",
  "call_input": "internal_microphone",
  "internal_speaker_active": false,
  "routing_conflict": false
}
```

This is an illustrative schema, not actual measured evidence.

The diagnostic must derive its result from observable system state.

Distinguish unavailable information from confirmed false values.

Do not report expected values as actual values.

---

# 28. PHASE 22 — BUILD, PACKAGING AND PERSISTENCE

Integrate every necessary change into the authoritative Nuxel source and build paths.

Do not leave the solution as temporary live-device changes.

Update as required:

- Kernel configuration, if genuinely necessary.
- Kernel drivers, if genuinely necessary.
- ALSA configuration.
- ALSA UCM/UCM2 profiles.
- Codec routing configuration.
- Audio service configuration.
- Canonical audio routing policy.
- Session manager configuration.
- Device event integration.
- Telephony audio source.
- Nuxel audio provider.
- Nuxel Amp integration.
- Systemd units.
- Rootfs build scripts.
- Deployment scripts.
- Package manifests.
- Relevant documentation.
- Changelog.

Compile all modified native components.

Run relevant existing regression suites.

Verify target architecture compatibility.

Ensure the fix survives:

- Audio service restart.
- Application restart.
- Session restart.
- Normal reboot.
- Fresh rootfs build.
- Supported Nuxel upgrade.

Do not hardcode temporary diagnostic paths.

Do not hardcode unstable ALSA card numbers.

Do not introduce a dependency on the particular headphones currently connected.

---

# 29. PHASE 23 — SAFE DEPLOYMENT AND ROLLBACK

Prepare a coherent deployment and rollback mechanism.

Suggested location:

```text
tools/hardware/jack-audio/
├── deploy.sh
├── rollback.sh
├── verify.sh
└── collect-diagnostics.sh
```

Reuse shared audio deployment infrastructure where appropriate.

Before deployment:

1. Verify target device.
2. Verify target architecture.
3. Verify artifact integrity.
4. Back up affected configuration.
5. Back up affected binaries.
6. Record existing mixer state.
7. Record existing audio routing state.
8. Preserve ownership and permissions.
9. Confirm rollback availability.

Deploy only necessary components.

Restart only necessary services.

Do not restart the modem unless genuinely required and separately justified.

Rollback must restore working:

- Internal speaker.
- Internal earpiece.
- Internal microphone.
- Existing telephony audio.
- Existing USB-C audio.
- Existing Bluetooth audio.

Do not remove user data.

---

# 30. MANDATORY PHYSICAL ACCEPTANCE MATRIX

Maintain this matrix throughout the mission.

| Test | Required evidence |
|---|---|
| Jack insertion detection | Actual hardware event |
| Jack removal detection | Actual hardware event |
| Accessory classification | Headphones without microphone correctly identified |
| Codec headphone path | Verified actual playback route |
| Automatic output switching | Observed route transition |
| Internal microphone retention | Verified actual capture route |
| Nuxel Amp MP3 | Fresh owner Notes `yes` |
| Nuxel Amp WAV | Independent fresh owner Notes `yes` |
| Background playback | Playback continues while Notes is open |
| Internal speaker isolation | Route evidence and physical verification |
| Stereo playback | Appropriate physical channel verification |
| Internal microphone capture | Physical capture test |
| Hotplug during media | Automatic stream migration |
| Unplug during media | Safe fallback behavior |
| Reconnect | Automatic recovery |
| Call to 1200 | Actual established call |
| Call downlink | Owner-generated `*` |
| Call uplink | Verified internal microphone and uplink path |
| Remote microphone intelligibility | Separate valid end-to-end evidence |
| Hotplug during call | Call remains active and route switches |
| Unplug during call | Internal earpiece restored |
| Reboot persistence | Successful authorized reboot |
| Internal audio regression | Successful regression test |
| USB-C audio regression | Successful applicable regression test |
| Build integration | Successful compilation and packaging |

Use:

```text
PASS
FAIL
BLOCKED
NOT_RUN
```

Do not mark unperformed tests as PASS.

Do not claim physical microphone-equipped headset support has been verified when only microphone-free headphones have been tested.

---

# 31. AUTONOMOUS FAILURE-REPAIR LOOP

The owner expects active engineering.

Follow this cycle:

```text
Investigate actual analogue hardware
        ↓
Identify jack detection mechanism
        ↓
Identify codec playback path
        ↓
Implement automatic routing
        ↓
Preserve internal microphone
        ↓
Compile and deploy
        ↓
Open Nuxel Amp
        ↓
Play MP3
        ↓
Wait 30 seconds for Notes feedback
        ↓
yes? ── NO ──→ Investigate, fix, rebuild, retest
        │
       YES
        ↓
Play WAV
        ↓
Wait 30 seconds for Notes feedback
        ↓
yes? ── NO ──→ Investigate, fix, rebuild, retest
        │
       YES
        ↓
Verify internal microphone
        ↓
Dial 1200
        ↓
Wait for owner DTMF
        ↓
*? ─── # ───→ End call, investigate, fix, retest
        │
        *
        ↓
Verify remaining hotplug and uplink gates
        ↓
Regression testing
        ↓
Persistent build integration
        ↓
Final report
```

Do not stop after finding a headphone mixer control.

Do not stop after seeing a jack insertion event.

Do not stop after selecting an audio server port.

Do not stop after an ALSA playback command exits successfully.

Do not stop after hearing internal speaker audio.

Do not stop after only one music format succeeds.

Do not stop after receiving `#`.

Do not repeatedly test the same failing configuration without meaningful investigation.

Do not fabricate Notes or DTMF confirmation.

Do not declare the full mission complete while mandatory physical tests remain unverified.

Continue until success is physically confirmed or a genuine blocker requires owner intervention.

---

# 32. REQUIRED DELIVERABLES

Implement actual repository changes.

Produce:

```text
docs/hardware/jack-audio/
├── BASELINE.md
├── ARCHITECTURE.md
├── HARDWARE_DETECTION.md
├── CODEC_ROUTING.md
├── ROOT_CAUSES.md
├── IMPLEMENTATION.md
├── ROUTING_POLICY.md
├── TELEPHONY_AUDIO.md
├── PERFORMANCE.md
├── TEST_RESULTS.md
├── PHYSICAL_VERIFICATION.md
├── ROLLBACK.md
└── FINAL_REPORT.md
```

Additional deliverables:

```text
tests/hardware/jack-audio/
tools/hardware/jack-audio/
```

Record every physical attempt:

```text
Attempt identifier:
Test type:
Accessory classification:
Playback route:
Capture route:
Configuration revision:
Actual playback or call state:
Owner response:
Result:
Observed failure:
Implemented correction:
Next action:
```

Do not include private Notes content, raw microphone recordings or telephone conversation audio.

Update the existing changelog.

Do not create a public release or push changes unless authorized.

---

# 33. FINAL REPORT

Report:

## Hardware

- Actual audio codec.
- Actual ALSA SoC machine driver.
- Actual jack detection mechanism.
- Actual accessory classification.
- Actual headphone playback route.
- Actual internal microphone capture route.
- Required kernel changes, if any.

## Root causes

For every identified issue:

```text
Root cause:
Affected component:
Previous behavior:
Implemented correction:
Validation evidence:
Status:
```

## Physical confirmation history

Include:

- MP3 attempt count.
- MP3 final owner confirmation.
- WAV attempt count.
- WAV final owner confirmation.
- Telephony attempt count.
- Telephony `#` failure count.
- Telephony final `*` confirmation.
- Internal microphone validation.
- Hotplug validation.
- Stereo validation.
- Reboot validation.

## Final capability matrix

Report separately:

```text
Analogue jack detection:
Headphone classification:
Automatic media output:
Automatic system audio output:
Internal microphone retention:
MP3 playback:
WAV playback:
Stereo playback:
Telephony downlink:
Telephony uplink local path:
Remote microphone intelligibility:
Hotplug:
Mid-call switching:
Unplug fallback:
Reboot persistence:
USB-C regression:
Bluetooth regression:
Internal audio regression:
```

## Completion scores

Provide evidence-based scores:

```text
Hardware enablement: 0–100%
Jack detection: 0–100%
Codec routing: 0–100%
Media integration: 0–100%
Automatic routing: 0–100%
Internal microphone integration: 0–100%
Telephony integration: 0–100%
Physical verification: 0–100%
Regression confidence: 0–100%
Overall mission completion: 0–100%
```

Base scores on documented acceptance gates.

Do not use high offline completion scores to conceal missing physical verification.

## Final mission status

Use exactly one:

```text
BLOCKED
IMPLEMENTATION_INCOMPLETE
MEDIA_VERIFIED_TELEPHONY_PENDING
TELEPHONY_DOWNLINK_VERIFIED_UPLINK_PENDING
OFFLINE_COMPLETE_DEVICE_VERIFICATION_PENDING
DEVICE_VERIFICATION_FAILED
FULLY_COMPLETE
```

Only use `FULLY_COMPLETE` when all mandatory hardware, media, microphone, telephony, hotplug, persistence and regression requirements have passed.

---

# 34. FINAL EXECUTION DIRECTIVE

The 3.5 mm headphones are already connected.

These headphones do not have a microphone.

The MP3 and WAV test files are already available in the repository root.

The owner is available to provide Notes and DTMF feedback during physical testing.

Begin immediately with live jack detection and codec investigation.

Identify the actual hardware implementation.

Fix whatever is missing.

Implement automatic analogue headphone output routing.

Retain the internal microphone.

Reuse the canonical Nuxel audio routing architecture.

Open Nuxel Amp.

Play:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

Wait for the owner's 30-second Notes confirmation.

Fix and retry until confirmed.

Play:

```text
Ill Dynamics - Explode [WIP 1.04].wav
```

Wait for the owner's independent 30-second Notes confirmation.

Fix and retry until confirmed.

Verify internal microphone functionality.

Dial 1200.

Wait for the owner's DTMF feedback.

If the owner presses `#`, investigate, fix, rebuild and retest.

Continue until the owner presses `*`.

Complete the remaining microphone, hotplug, persistence and regression requirements.

Make every necessary correction permanent in the Nuxel repository.

Do not introduce another competing audio stack.

Do not introduce unnecessary polling.

Do not regress the USB-C audio implementation.

Do not introduce Android userspace dependencies.

**NATIVE LINUX. NATIVE ANALOGUE AUDIO. AUTOMATIC JACK DETECTION. CORRECT INTERNAL MICROPHONE ROUTING. FULL TELEPHONY SUPPORT. ZERO ANDROID USERSPACE DEPENDENCIES.**

Begin implementation immediately.

# END OF MISSION HW-JACK-AUDIO-02

