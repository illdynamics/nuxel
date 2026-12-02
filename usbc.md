please make a new feature branch for usb-c audio and execute this: $(cat ./usbc.md) and please make sure all changes are built and deployed live, and nuxel amp will be on lockscreen as well still working please, without ability to sneak in without unlocking, but just able to press pause and play and upon someone calling I want nuxel amp to pause and we should hear the ringtone over usb-c audio and should be able to pick up the phone also on lockscreen and talk through the usb-c earphones mic. nuxel is reachable at ssh root@10.11.12.99 using privkey ~wicked/.ssh/wicked_wqn_id_rsa

# NUXEL HARDWARE ENABLEMENT — USB-C AUDIO
## Full media, microphone, hotplug and circuit-switched telephony integration

**Project:** Nuxel Native Mobile Linux OS  
**Target:** Samsung Galaxy S10+ / beyond2lte / SM-G975F  
**Mission ID:** HW-USBC-AUDIO-01  
**Execution mode:** Autonomous implementation, live device investigation, compilation, deployment, interactive physical verification and iterative repair.

---

# 1. PRIMARY DIRECTIVE

You are acting as the principal Linux kernel, embedded audio and mobile telephony engineer responsible for completing USB-C headset support in Nuxel.

The owner has physically connected USB-C earphones to the Nuxel handset.

These earphones contain both:

- Headphone audio output.
- An integrated microphone.

Your assignment is to investigate, implement, repair and physically verify the complete USB-C audio path, including automatic detection, media playback, microphone capture, automatic audio routing and bidirectional telephony audio.

This is an implementation mission.

Do not merely produce an investigation report, recommend commands or describe possible solutions.

Make the necessary repository changes, build the required artifacts, deploy through the existing authorized device workflow, test the actual hardware and continue correcting failures until the owner confirms success.

Nuxel must support USB-C earphones as a normal plug-and-play audio device without requiring manual terminal commands.

---

# 2. CURRENT PHYSICAL TEST ENVIRONMENT

The owner has already connected USB-C earphones to the phone.

Two audio test files are available in the current repository root:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
Ill Dynamics - Explode [WIP 1.04].wav
```

The files contain the owner's own music.

Use the actual supplied files.

Do not replace them with generated sine waves as the final acceptance test.

Diagnostic tones may be used during intermediate engineering tests, provided their volume is safe.

The final media playback tests must use Nuxel Amp, the existing native GTK media player.

The owner will provide physical audio confirmation through the Notes application.

After successful media playback verification, perform a live telephony test by dialing:

```text
1200
```

The owner will provide telephony confirmation using DTMF keypad input:

```text
* = SUCCESS
# = FAILURE
```

A failure must trigger further investigation, implementation and retesting.

---

# 3. REQUIRED END STATE

Implement all of the following:

- Automatic detection of connected USB-C earphones.
- Automatic identification of available playback endpoints.
- Automatic identification of available microphone endpoints.
- Automatic switching of media audio to USB-C earphones.
- Automatic switching of system audio to USB-C earphones.
- Automatic switching of microphone input to the headset microphone when available.
- Automatic switching of telephony downlink audio to USB-C earphones.
- Automatic switching of telephony uplink audio to the headset microphone.
- Automatic restoration of appropriate internal audio routing after disconnection.
- Correct behavior when the earphones are connected before boot.
- Correct behavior when connected after boot.
- Correct behavior when connected during media playback.
- Correct behavior when connected during an active telephone call.
- Correct behavior when disconnected during playback or a telephone call.
- Correct volume control.
- No unintended simultaneous internal speaker playback.
- No unnecessary audio service restarts.
- No Android userspace dependencies.
- No regression of existing internal speaker, earpiece or microphone functionality.

USB-C audio must become a properly integrated Nuxel audio endpoint, not a special-case workaround for one media application.

---

# 4. SAFETY AND EXISTING FUNCTIONALITY

Before making changes, inspect the current repository and live device state.

Preserve:

- Working mobile networking.
- LTE.
- SMS.
- Existing telephony functionality.
- Existing circuit-switched call audio transport.
- Existing telephony audio jitter-buffer and clock-drift work.
- Existing internal microphone support.
- Existing speaker and earpiece routing.
- Existing Bluetooth audio support, if implemented.
- Existing analogue headset support, if implemented.
- Current Nuxel Amp functionality.
- Current security and lockscreen behavior.
- Current boot and recovery mechanisms.
- Existing uncommitted owner changes.

Do not perform destructive repository resets.

Do not replace the entire audio stack merely because one route is missing.

Do not disable SELinux or weaken device permissions as a shortcut.

Do not globally expose raw audio devices to unprivileged applications.

Do not add Android AudioFlinger, Android audio HALs, libhybris or proprietary Android userspace services.

Do not modify modem firmware.

Do not alter modem boot sequences.

Do not flash BOOT, DTB, DTBO or other partitions without a separately approved, evidence-backed kernel change and a verified rollback plan.

If a reboot is required, preserve the existing Nuxel recovery agreement:

Unexpectedly returning to TWRP is a failure.

Start audio playback at a conservative volume.

Avoid loud diagnostic tones, sudden volume jumps, feedback loops and unsafe headphone gain.

---

# 5. PHASE 00 — BASELINE AND REPOSITORY AUDIT

Record:

- Current repository branch.
- Current commit.
- Current version.
- Working-tree status.
- Current kernel version.
- Current kernel configuration.
- Current audio service architecture.
- Current USB controller architecture.
- Current audio routing implementation.
- Current telephony audio architecture.
- Current Nuxel Amp playback backend.
- Current Notes application implementation.

Search the entire repository for relevant implementations, including:

```text
audio
alsa
pipewire
wireplumber
pulseaudio
gstreamer
usb_audio
snd_usb_audio
snd-usb-audio
headset
headphone
headset-mic
typec
usb-c
extcon
muic
ccic
usb_role
audio_accessory
audio-routing
audio-policy
default-sink
default-source
telephony
call-audio
pcm
jitter
resample
clock-drift
DTMF
```

Trace the actual runtime implementation.

Do not assume PipeWire, PulseAudio or a particular routing daemon is authoritative until verified.

Identify all services and applications capable of changing audio routes.

Identify whether media and telephony currently use the same audio server or separate PCM paths.

Create:

```text
docs/hardware/usb-c-audio/BASELINE.md
docs/hardware/usb-c-audio/ARCHITECTURE.md
docs/hardware/usb-c-audio/ROOT_CAUSES.md
```

Record the baseline before changes.

Immediately continue to hardware investigation.

---

# 6. PHASE 01 — IDENTIFY THE ACTUAL USB-C EARPHONES

USB-C earphones may operate through different mechanisms.

## Type A — Digital USB Audio Class

The earphones contain an integrated USB audio codec and expose USB audio interfaces.

Expected Linux integration may involve:

```text
USB host controller
USB device enumeration
USB Audio Class descriptors
snd-usb-audio
ALSA playback PCM
ALSA capture PCM
Audio server
Audio routing policy
```

## Type B — Passive analogue USB-C audio accessory

The earphones rely on analogue audio accessory mode and the handset's internal audio codec.

Expected integration may involve:

```text
USB Type-C accessory detection
CCIC / MUIC
Audio accessory mode
Analogue switch or multiplexer
Codec routing
ALSA SoC machine driver
Headset detection
Microphone bias
Audio routing policy
```

Determine which type is physically connected.

Do not assume that the presence of a USB-C connector proves that the accessory uses digital USB audio.

Collect appropriate read-only diagnostics using available tools:

```bash
uname -a
lsusb
lsusb -t
cat /proc/asound/cards
cat /proc/asound/pcm
aplay -l
arecord -l
aplay -L
arecord -L
ls -l /dev/snd/
lsmod
```

Inspect relevant kernel messages:

```bash
dmesg
journalctl -k -b
```

Inspect relevant sysfs locations where available:

```text
/sys/bus/usb/devices/
/sys/class/sound/
/sys/class/typec/
/sys/class/extcon/
/sys/class/usb_role/
/sys/class/power_supply/
```

Investigate Samsung-specific Type-C, CCIC, MUIC and accessory detection interfaces if present.

Inspect USB descriptors and driver bindings.

Determine:

- Whether the accessory enumerates.
- Whether the handset enters the correct USB role.
- Whether USB host power is available.
- Whether the correct driver binds.
- Whether playback endpoints exist.
- Whether capture endpoints exist.
- Whether the audio server discovers those endpoints.
- Whether the current routing policy recognizes them.

Record actual evidence.

Do not declare a driver missing merely because it does not appear in `lsmod`; it may be compiled into the kernel.

---

# 7. PHASE 02 — KERNEL AND DRIVER INVESTIGATION

The Nuxel handset uses a Samsung-derived Linux 4.14 kernel.

Investigate the actual configuration and available driver implementations.

For digital USB audio, inspect relevant support such as:

```text
CONFIG_USB
CONFIG_USB_XHCI_HCD
CONFIG_USB_DWC3
CONFIG_SND
CONFIG_SND_PCM
CONFIG_SND_USB_AUDIO
```

These are investigation candidates, not instructions to blindly enable every option.

Determine whether the necessary components are:

- Built into the kernel.
- Available as modules.
- Missing.
- Present but not initialized.
- Present but incompatible with the current USB role.
- Present but failing during endpoint initialization.

Inspect the actual USB controller and PHY configuration.

Investigate:

- USB host-role transitions.
- VBUS availability.
- Runtime power management.
- Device enumeration failures.
- Interface claiming.
- USB isochronous transfers.
- Endpoint format negotiation.
- USB Audio Class compatibility.
- Device-specific quirks.
- Suspend and resume behavior.

If the accessory uses analogue audio mode, investigate:

- Type-C accessory detection.
- Samsung MUIC/CCIC events.
- Analogue audio switching.
- Existing codec driver.
- ALSA SoC routing.
- DAPM routes.
- Headset microphone detection.
- Microphone bias.
- Existing jack-detection integration.

Do not write arbitrary values into GPIO, regulator, codec or USB controller registers.

Do not use speculative hardware sequences without evidence.

If kernel support is genuinely missing:

1. Identify the exact missing support.
2. Locate the corresponding kernel source.
3. Implement the smallest justified correction.
4. Build and validate the resulting artifacts offline.
5. Check kernel ABI and module compatibility.
6. Prepare rollback artifacts.
7. Obtain explicit authorization before flashing or installing risky kernel changes.

Prefer userspace integration when the existing kernel already provides functional endpoints.

---

# 8. PHASE 03 — COMPLETE THE ALSA AUDIO PATH

Once the accessory is detected, establish the actual playback and capture capabilities.

Determine:

- ALSA card identity.
- PCM playback device.
- PCM capture device.
- Supported sample formats.
- Supported sample rates.
- Supported channel counts.
- Period size constraints.
- Buffer size constraints.
- Mixer controls.
- Hardware volume capabilities.
- Microphone gain capabilities.

Do not hardcode a card index such as `hw:1,0`.

USB audio card numbering can change between boots and reconnects.

Use stable device identity, discovered ALSA properties, udev properties or the audio server's stable device identifiers.

Perform bounded diagnostic playback and capture tests.

Use the supplied WAV file where appropriate.

Verify actual PCM progress and detect:

- Underruns.
- Overruns.
- Device busy errors.
- Unsupported format errors.
- Invalid sample rate errors.
- USB transfer failures.
- Unexpected disconnection.

A successful command exit is not proof of audible sound.

Use the owner confirmation procedure later in this mission.

---

# 9. PHASE 04 — AUDIO SERVER INTEGRATION

Inspect the existing Nuxel audio server and session manager.

If PipeWire and WirePlumber are active, investigate using available commands such as:

```bash
wpctl status
pw-cli ls Node
pw-cli ls Device
pw-dump
pw-top
```

If PulseAudio is active, investigate using:

```bash
pactl info
pactl list short cards
pactl list short sinks
pactl list short sources
pactl list short sink-inputs
pactl list short source-outputs
```

Use only commands relevant to the actual installed stack.

Determine why the USB-C headset is not currently functioning.

Potential causes include:

- Missing kernel enumeration.
- Missing ALSA card.
- Missing audio server discovery.
- Incorrect device profile.
- Disabled playback profile.
- Disabled capture profile.
- Incorrect default sink.
- Incorrect default source.
- Stale routing state.
- Incorrect permissions.
- Incorrect session environment.
- Application-specific hardcoded device selection.
- Telephony bypassing the audio server.

Correct the actual root cause.

Do not implement several competing audio servers.

Do not start a second PipeWire or PulseAudio instance to work around an existing session problem.

Ensure the headset exposes the appropriate duplex profile when supported.

Playback and microphone capture must be usable simultaneously.

---

# 10. PHASE 05 — AUTHORITATIVE AUDIO ROUTING POLICY

Implement a single authoritative audio routing policy integrated with the existing Nuxel audio architecture.

Avoid introducing another permanent daemon if the existing audio server or session manager can handle the required policy.

## Default output priority

When no explicit user override exists:

```text
Connected USB-C headset
        ↓
Other available supported external audio route
        ↓
Internal speaker for media
Internal earpiece for ordinary telephony
```

Preserve existing explicit Bluetooth and speakerphone selections where applicable.

Document how competing external devices are prioritized.

The newly connected USB-C headset must automatically become the default output unless an explicit existing user override requires otherwise.

## Default input priority

```text
Connected USB-C headset microphone
        ↓
Other explicitly selected available microphone
        ↓
Internal microphone
```

If the USB-C accessory has playback but no microphone, retain internal microphone capture.

Do not select a nonexistent USB microphone.

## Automatic switching requirements

On connection:

1. Detect the accessory.
2. Wait for actual endpoint readiness.
3. Identify available playback and capture capabilities.
4. Activate the appropriate audio profile.
5. Update the default output.
6. Update the default input when a headset microphone exists.
7. Migrate existing active media streams.
8. Update telephony routing when a call is active.
9. Publish the new audio state to existing Nuxel UI consumers.

On disconnection:

1. Detect removal.
2. Invalidate the removed endpoints.
3. Release stale device handles.
4. Select appropriate internal fallback routes.
5. Restore microphone routing.
6. Restore or safely pause affected media streams.
7. Restore active call audio to the appropriate internal route.
8. Publish the updated state.

Avoid unexpected public playback of private media when headphones are removed.

Prefer pausing media on unplug unless the owner has explicitly selected a continue-on-speaker policy.

For an active telephone call, restore the earpiece and internal microphone by default rather than automatically enabling loudspeaker.

## Event-driven implementation

Prefer:

- udev events.
- ALSA device events.
- Audio server subscriptions.
- Existing session-manager hooks.
- Existing Type-C accessory events.

Do not introduce a high-frequency USB polling loop.

Handle event bursts, duplicate events, partial enumeration and rapid reconnects.

The policy must be idempotent.

Repeated identical events must not repeatedly restart streams or audio services.

---

# 11. PHASE 06 — HEADSET MICROPHONE SUPPORT

Investigate and enable the integrated USB-C headset microphone.

Verify:

- Actual capture endpoint existence.
- Correct audio server source.
- Correct input profile.
- Appropriate capture format.
- Appropriate microphone gain.
- Correct mute state.
- Simultaneous playback and capture.
- Automatic input switching.
- Automatic internal microphone restoration after disconnection.

Use a short, owner-authorized microphone recording for physical validation.

Inform the owner when recording begins.

Record only a short test phrase or deliberate microphone tap.

Do not continuously record the owner.

Do not upload or transmit recorded microphone samples.

Use local diagnostics to compare headset microphone activity against internal microphone activity.

A capture stream containing nonzero samples does not by itself prove that the correct microphone is selected.

Corroborate endpoint identity and perform a physical microphone isolation test where possible.

For example, ask the owner to gently tap near the headset microphone while the phone's internal microphone remains relatively distant.

Verify that the selected headset capture endpoint responds.

Use conservative playback volume if replaying the sample.

Delete temporary recordings after validation unless the owner explicitly requests retention.

---

# 12. PHASE 07 — NUXEL AMP INTEGRATION

Locate the current Nuxel Amp installation and repository integration.

Determine its actual playback backend.

Possible implementations may include GStreamer or another native Linux audio backend.

Do not assume its backend without inspecting it.

Nuxel Amp must follow the operating system's selected audio output.

It must not be permanently bound to:

```text
Internal speaker
Internal codec
A fixed ALSA card number
A stale audio server sink
```

If the application currently selects a fixed output, correct it to use the canonical system routing policy.

Preserve:

- MP3 playback.
- WAV playback.
- Playlist behavior.
- Play/pause.
- Stop.
- Seek.
- Volume control.
- Existing GTK interface.
- Existing Nuxel visual design.

If Nuxel Amp source is not available in the current checkout, first attempt to use the installed application through its supported file-opening or control interface.

Do not unnecessarily rebuild the application if the system audio routing correction is sufficient.

If application source changes are genuinely required, locate the authoritative source repository or request the missing source rather than inventing an implementation.

## Prepare the test files

Locate these exact files in the repository root:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
Ill Dynamics - Explode [WIP 1.04].wav
```

Quote filenames correctly in shell commands.

Verify:

- File existence.
- File readability.
- File type.
- File size.
- Audio metadata.
- Successful decoding.

Transfer them to an appropriate temporary or existing music directory on the handset if they are not already available there.

Verify transfer integrity using SHA-256.

Do not rename or modify the original files.

Do not commit the music files into Git.

---

# 13. PHASE 08 — INTERACTIVE NOTES APPLICATION FEEDBACK

The owner will physically confirm audible sound using the existing Nuxel Notes application.

The owner will enter:

```text
yes
```

when audio is correctly audible through the USB-C earphones.

The owner will enter:

```text
no
```

when audio is not audible through the USB-C earphones.

An empty response or no valid response within 30 seconds must not count as success.

## Feedback channel implementation

Inspect the actual Notes application.

Determine how its active text field or current test note can be observed through existing authorized mechanisms.

Prefer:

- Existing application IPC.
- Existing application state APIs.
- Existing local debugging interfaces.
- Existing Notes persistence mechanisms.
- A narrowly scoped test-only feedback integration.

Do not install a global keylogger.

Do not monitor unrelated applications.

Do not inspect the owner's existing private notes.

Do not delete or overwrite existing notes.

If needed, create a dedicated temporary test note named:

```text
NUXEL USB-C AUDIO TEST
```

Use only that note or its designated test input field.

If the Notes application does not persist text until explicitly saved, implement or use a scoped mechanism that can observe the current test input without requiring the owner to perform additional steps.

Do not silently treat an inaccessible feedback field as a negative physical result. Diagnose and repair the feedback mechanism separately.

## Feedback isolation

Every test attempt must have its own attempt identifier and response window.

Before each attempt:

1. Record the current test-note state.
2. Clear only the dedicated test response field or establish a new attempt-specific field.
3. Ensure previous responses cannot satisfy the new test.
4. Start the intended playback.
5. Verify the actual playback stream and selected output.
6. Inform the owner that the test has started.
7. Begin the 30-second response window.

Accept case-insensitive exact responses after trimming whitespace:

```text
yes
no
```

Do not accept arbitrary text containing the word `yes`.

Do not reuse responses from previous attempts.

A response entered before the current playback attempt must not count.

The response window begins only after the actual test stream has started and the owner has been notified.

Give the owner the full 30 seconds.

If playback fails before the response window begins, repair playback first.

## Feedback interpretation

```text
Fresh yes:
    Owner confirms physical audible output.
    Record success for this attempt.

Fresh no:
    Owner confirms failure.
    Record failure.
    Collect diagnostics.
    Reinvestigate.
    Fix.
    Retest.

Empty response after 30 seconds:
    No positive confirmation.
    Record timeout / unconfirmed failure.
    Reinvestigate playback and feedback availability.
    Retest when appropriate.
```

Never manufacture a positive response.

Never modify the test note to contain `yes` on behalf of the owner.

Never mark physical playback as verified based solely on successful ALSA, GStreamer or audio server status.

---

# 14. PHASE 09 — PHYSICAL MP3 PLAYBACK ACCEPTANCE

Open Nuxel Amp.

Load:

```text
Ill Dynamics - Explode [WIP 1.04].mp3
```

Start playback at a safe listening volume.

Ensure the selected output is the connected USB-C headset.

Verify:

- Nuxel Amp playback is active.
- Playback position advances.
- The MP3 decoder is functioning.
- The stream is connected to the correct audio endpoint.
- Internal speaker playback is not active for the same media stream.
- There are no persistent audio underruns.
- Audio remains active when the owner opens Notes.

The owner must be able to switch from Nuxel Amp to Notes without playback stopping.

If background playback is broken, investigate and correct that issue as necessary.

Announce:

```text
MP3 USB-C AUDIO TEST — ATTEMPT <N>

Nuxel Amp is playing:
Ill Dynamics - Explode [WIP 1.04].mp3

Please enter yes in the dedicated Notes test field if you hear
the music through the USB-C earphones.

Enter no if you do not hear it.

You have 30 seconds.
```

Wait for the actual owner response.

If `yes` is received:

- Record the MP3 physical playback gate as PASS.
- Stop or pause the MP3.
- Proceed to the WAV test.

If `no` or timeout occurs:

- Record the failed or unconfirmed attempt.
- Stop playback safely.
- Collect relevant diagnostics.
- Identify the next plausible root cause.
- Implement a correction.
- Restart playback.
- Open a fresh 30-second confirmation window.

Continue until the owner provides a valid `yes`, or a genuine blocker requires owner intervention.

Do not repeatedly replay an unchanged failing configuration without investigating.

---

# 15. PHASE 10 — PHYSICAL WAV PLAYBACK ACCEPTANCE

After successful MP3 confirmation, open:

```text
Ill Dynamics - Explode [WIP 1.04].wav
```

in Nuxel Amp.

Verify actual playback and routing.

Announce:

```text
WAV USB-C AUDIO TEST — ATTEMPT <N>

Nuxel Amp is playing:
Ill Dynamics - Explode [WIP 1.04].wav

Please enter yes in the dedicated Notes test field if you hear
the music through the USB-C earphones.

Enter no if you do not hear it.

You have 30 seconds.
```

Apply the same feedback protocol.

Do not reuse the MP3 confirmation for the WAV test.

Both formats require independent positive physical confirmation.

If WAV fails while MP3 succeeds, investigate format-specific decoding, sample-rate negotiation, channel layout and audio backend behavior.

Do not unnecessarily modify the already working MP3 path.

The media acceptance gate requires:

```text
MP3 physical USB-C playback: PASS
WAV physical USB-C playback: PASS
Correct output endpoint: PASS
Internal speaker isolation: PASS
Background playback: PASS
```

Only proceed to the telephony acceptance phase after both physical media tests pass.

---

# 16. PHASE 11 — HOTPLUG AND AUTOMATIC SWITCHING

Ask the owner to physically disconnect and reconnect the USB-C earphones during controlled tests.

Do not simulate physical removal by merely deleting an audio server node and claim that hardware hotplug was verified.

Test:

## Test A — Connected at idle

Connect the earphones.

Verify automatic endpoint discovery and route selection.

No manual audio settings changes may be required.

## Test B — Connected during playback

Start Nuxel Amp playback using the internal output at a conservative volume.

Ask the owner to connect the USB-C earphones.

Verify that the existing stream migrates to the USB-C output automatically.

Request a fresh Notes confirmation using the 30-second protocol.

## Test C — Disconnected during playback

Disconnect the earphones.

Verify:

- Removed endpoint is invalidated.
- No stale route remains.
- Media pauses or follows the configured safe fallback policy.
- Internal audio remains available.
- No audio service crashes.
- No unexpected maximum-volume speaker playback.

## Test D — Reconnected

Reconnect the earphones.

Verify:

- Automatic rediscovery.
- Automatic default output selection.
- Automatic microphone selection.
- Successful resumed or restarted playback.

## Test E — Repeated hotplug

Perform at least five controlled disconnect/reconnect cycles when the owner is available.

Verify:

- No duplicate audio nodes.
- No leaked PCM handles.
- No duplicate routing services.
- No stale card indices.
- No routing oscillations.
- No accumulating memory leaks.
- No unexpected USB role failures.

## Test F — Boot with earphones connected

If reboot testing is authorized, verify that earphones already connected before boot are discovered and selected after the audio stack becomes ready.

## Test G — Suspend and resume

Verify that headset playback and microphone functionality recover after supported suspend/resume transitions.

Document hardware tests that cannot be completed without additional owner interaction.

---

# 17. PHASE 12 — TELEPHONY AUDIO ARCHITECTURE INVESTIGATION

The existing Nuxel telephony stack uses a native Linux modem integration and circuit-switched audio path.

Investigate the actual current implementation.

Trace both directions independently.

## Downlink

```text
Remote caller / mobile network
        ↓
Modem
        ↓
Existing Nuxel telephony audio transport
        ↓
Existing PCM / audio processing
        ↓
Selected playback endpoint
        ↓
USB-C earphones
```

## Uplink

```text
USB-C headset microphone
        ↓
Selected capture endpoint
        ↓
Existing PCM / audio processing
        ↓
Existing Nuxel telephony audio transport
        ↓
Modem
        ↓
Mobile network / remote caller
```

Do not assume changing the system default media sink automatically changes telephony audio.

The existing call audio bridge may directly open internal ALSA PCM devices or use a dedicated audio transport.

Locate every hardcoded telephony playback and capture endpoint.

Inspect:

- PCM open paths.
- PCM close paths.
- Call start.
- Call end.
- Route changes.
- Sample-rate negotiation.
- Channel conversion.
- Buffer handling.
- Jitter buffers.
- Clock drift correction.
- Resampling.
- Thread synchronization.
- Echo cancellation.
- Noise suppression.
- Gain control.
- Audio mute handling.

Preserve existing working telephony audio corrections.

Do not remove the current jitter-buffer implementation merely to make USB-C audio work.

---

# 18. PHASE 13 — IMPLEMENT USB-C TELEPHONY ROUTING

Integrate the telephony audio path with the canonical Nuxel audio routing policy.

When a call begins with USB-C earphones connected:

- Select USB-C playback for call downlink.
- Select the USB-C headset microphone for call uplink when available.
- Fall back to the internal microphone only when the headset has no usable capture endpoint.
- Suppress unintended internal speaker or earpiece output.
- Preserve call volume controls.
- Preserve microphone mute controls.
- Preserve DTMF transmission.
- Preserve call termination.

Do not use a fixed USB ALSA card number.

## Sample-rate and clock-domain handling

USB audio hardware may operate at a different sample rate and clock domain from the modem audio transport.

Determine the actual modem-side audio format.

Determine the actual headset-side audio format.

Implement appropriate conversion where necessary.

Account for:

- Narrowband and wideband call formats.
- Mono-to-stereo playback conversion.
- Stereo-to-mono capture conversion.
- Independent hardware clocks.
- Long-running clock drift.
- Buffer underruns.
- Buffer overruns.
- Stable latency.
- Bounded buffering.
- Full-duplex operation.

Reuse the existing audio processing architecture where possible.

Do not add unnecessary transcoding stages.

Do not use unbounded queues to conceal timing problems.

Do not allow buffer growth to continuously increase call latency.

## Mid-call route changes

When USB-C earphones are connected during an active call:

- Keep the call established.
- Switch downlink to the headset.
- Switch uplink to the headset microphone when available.
- Reconfigure audio endpoints safely.
- Avoid restarting the modem.
- Avoid terminating the call.
- Avoid stale audio handles.
- Avoid deadlocks.

When USB-C earphones are removed during an active call:

- Restore the internal earpiece.
- Restore the internal microphone.
- Keep the call established.
- Do not automatically expose private call audio through loudspeaker.
- Restore stable bidirectional audio.

## Call priority

During an active telephone call:

- Apply the existing media interruption policy.
- Pause or appropriately attenuate Nuxel Amp.
- Ensure music is not injected into the call uplink.
- Preserve notification and ringtone policies.
- Restore normal media routing after the call ends.

---

# 19. PHASE 14 — LIVE TELEPHONY ACCEPTANCE USING 1200

Do not begin this phase until:

```text
MP3 physical playback confirmation: PASS
WAV physical playback confirmation: PASS
USB-C output routing: PASS
Headset microphone endpoint discovery: PASS
```

Stop Nuxel Amp playback before starting the call.

Verify:

- Modem online.
- SIM available.
- Network registered.
- Telephony service operational.
- USB-C headset connected.
- USB-C playback endpoint available.
- USB-C capture endpoint available.

Use the existing supported Nuxel telephony API or Phone application to initiate a call to:

```text
1200
```

This is the only destination authorized for automated live call testing in this mission.

Do not call alternative numbers.

Do not call emergency services.

Do not bypass network restrictions.

Do not initiate multiple simultaneous calls.

Use reasonable bounded call durations and terminate each completed or failed attempt before initiating another.

## DTMF owner feedback

The owner will listen to the call through the USB-C earphones.

The owner will use the Nuxel Phone application's keypad to provide feedback.

```text
* = I confirm the call audio is working through the USB-C earphones.

# = The call audio is not working correctly.
```

Detect these inputs through the existing authorized telephony control path, local keypad events or scoped DTMF command instrumentation.

Do not depend on recognizing tones acoustically through the microphone.

Observe the actual local DTMF request associated with the current call.

Do not intercept unrelated keypad input.

Do not generate `*` or `#` on behalf of the owner.

Do not mistake DTMF generated by the remote IVR for owner feedback.

Associate every confirmation with:

- Current call identifier.
- Current attempt identifier.
- Current route configuration.
- Current timestamp.

## Call attempt procedure

For every attempt:

1. Verify the USB-C headset remains connected.
2. Record current output and input routes.
3. Record current telephony audio configuration.
4. Initiate the call to 1200.
5. Wait for actual call establishment.
6. Verify downlink PCM activity.
7. Verify uplink PCM activity.
8. Verify the intended USB-C playback endpoint.
9. Verify the intended USB-C microphone endpoint.
10. Inform the owner that the call test is ready.
11. Wait for owner DTMF feedback.

Announce:

```text
USB-C TELEPHONY TEST — ATTEMPT <N>

The call to 1200 is active.

Please listen through the USB-C earphones.

Press * if call audio is working correctly through the earphones.

Press # if audio is missing, distorted, routed incorrectly,
intermittent or otherwise not working correctly.
```

Allow sufficient time for the owner to hear the remote service and provide feedback.

Use a bounded feedback window of at least 30 seconds after the call is established and the test is announced.

## If the owner presses *

Record:

```text
TELEPHONY USB-C DOWNLINK PHYSICAL CONFIRMATION: PASS
```

Terminate the test call cleanly.

Verify normal audio routing restoration.

Continue with microphone and hotplug regression verification if not already complete.

A `*` confirms audible call downlink.

It does not automatically prove that the remote party receives intelligible headset microphone audio.

## If the owner presses #

Record:

```text
TELEPHONY USB-C PHYSICAL CONFIRMATION: FAIL
```

Terminate the failed call safely.

Immediately collect relevant diagnostics.

Investigate:

- Incorrect output endpoint.
- Incorrect input endpoint.
- Internal PCM still selected.
- Missing call stream migration.
- Unsupported sample rate.
- Incorrect channel conversion.
- Audio bridge failure.
- Jitter-buffer instability.
- Clock drift.
- PCM underruns.
- PCM overruns.
- Audio mute.
- Incorrect mixer gain.
- USB transfer failures.
- Device profile conflicts.
- Media and telephony contention.
- Incorrect route lifecycle.
- Call audio thread failures.

Identify the actual cause.

Implement a correction.

Compile and deploy the corrected artifacts where necessary.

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
- The phone interface prevented feedback.

Do not blindly initiate endless unanswered calls.

Continue investigating independently where possible.

Resume live calls when the owner is available.

If repeated call setup failures, rate limits, unexpected charges or network restrictions occur, stop automatic redialing and report the blocker.

A failed test must not become an infinite call loop without engineering progress.

---

# 20. PHASE 15 — VERIFY TELEPHONY MICROPHONE UPLINK

The USB-C headset microphone must also work during calls.

A customer service IVR may not provide microphone loopback or remote audio confirmation.

Therefore, do not claim end-to-end microphone verification solely because:

- The owner hears the remote IVR.
- DTMF works.
- PCM capture contains samples.
- The USB microphone is selected.
- The owner presses `*`.

Verify the complete local uplink chain:

```text
USB-C headset microphone
        ↓
Capture PCM
        ↓
Audio conversion
        ↓
Telephony audio bridge
        ↓
Modem uplink transport
```

Collect privacy-preserving evidence:

- Selected capture device identity.
- Capture frame counts.
- PCM timestamps.
- Signal level statistics.
- Audio bridge frame counts.
- Modem-side uplink submission counters.
- Underrun and overrun counters.

Ask the owner to provide a short deliberate microphone test during an authorized test window.

Do not store ordinary telephone conversations.

Do not log raw call audio.

If the 1200 service supports a suitable voice interaction, use it only where appropriate to corroborate uplink functionality.

Otherwise, distinguish:

```text
USB-C microphone local capture: PASS
USB-C microphone telephony bridge: PASS
USB-C microphone modem uplink transport: PASS
Remote-party intelligibility: NOT YET VERIFIED
```

For full remote-party intelligibility verification, use a separately owner-authorized call to a consenting test recipient or an authorized audio echo service.

Do not automatically dial another destination.

---

# 21. PHASE 16 — NUXEL SYSTEM UI INTEGRATION

Integrate USB-C audio state into the existing Nuxel UI where appropriate.

Investigate:

- Quick Settings audio controls.
- Sound settings.
- Volume overlay.
- Phone audio route selector.
- Existing statusbar headset indicators.
- Existing microphone privacy indicators.

Do not create a competing audio settings implementation.

Expose the actual current audio route through the existing authoritative provider.

Suggested user-facing route names:

```text
Phone speaker
Phone earpiece
USB-C earphones
USB-C headset microphone
Bluetooth audio
Internal microphone
```

Use the accessory's actual product name where available and useful.

Ensure:

- Connected headset appears as an available route.
- Disconnected headset disappears.
- Active output is accurately displayed.
- Active input is accurately displayed where supported.
- Call route selection remains functional.
- Manual route overrides are respected.
- Automatic routing resumes according to documented policy.
- No stale headset icon remains after unplugging.

Do not display a headset microphone as active unless it is actually selected.

---

# 22. PHASE 17 — PERFORMANCE AND RESOURCE EFFICIENCY

USB-C audio integration must not introduce another performance problem.

Investigate and prevent:

- High-frequency USB polling.
- Repeated audio server restarts.
- Repeated ALSA card scanning.
- Unnecessary process spawning.
- Busy loops.
- Excessive resampling.
- Duplicate audio streams.
- Unbounded audio queues.
- Excessive logging.
- Repeated route changes.
- Stale device handles.
- Memory leaks.
- USB runtime power management regressions.

Measure where possible:

- Audio routing CPU overhead.
- Media playback CPU usage.
- Call audio CPU usage.
- Memory usage.
- USB hotplug detection latency.
- Route switching latency.
- Audio underrun counts.
- Audio overrun counts.
- Buffer occupancy.
- Clock drift.
- Call audio latency.

Target automatic route switching within approximately two seconds after the required endpoints become ready, subject to actual hardware enumeration timing.

Do not compromise stable audio to achieve an arbitrary latency target.

Measure before and after.

Do not invent performance improvement percentages.

---

# 23. PHASE 18 — AUTOMATED REGRESSION TESTS

Create dedicated tests under:

```text
tests/hardware/usb-c-audio/
```

Cover:

## Device discovery

- Digital USB audio accessory.
- Analogue USB-C accessory where supported.
- Playback-only USB device.
- Full-duplex USB headset.
- Multiple USB audio devices.
- Changing ALSA card indices.
- Delayed endpoint enumeration.
- Invalid or incomplete device information.

## Routing

- Automatic output selection.
- Automatic microphone selection.
- Playback-only fallback microphone.
- Internal output restoration.
- Internal microphone restoration.
- Manual override handling.
- Duplicate hotplug events.
- Rapid reconnects.
- Audio server restart.
- Missing endpoints.

## Media

- MP3 playback.
- WAV playback.
- Sample-rate negotiation.
- Stream migration.
- Background playback.
- Playback pause on disconnect.
- Volume preservation.

## Telephony

- Call start with USB-C headset.
- Call start without headset.
- USB-C connection during active call.
- USB-C removal during active call.
- USB microphone selection.
- Missing USB microphone fallback.
- Full-duplex audio.
- PCM format conversion.
- Clock-domain mismatch.
- Jitter-buffer stability.
- Call termination.
- Media route restoration.

## Interactive feedback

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

- No global keylogging.
- No unrelated Notes access.
- No continuous microphone recording.
- No raw call audio logging.
- No unnecessary device permission weakening.
- No unexpected speaker exposure during private calls.

Use mocked hardware events for automated tests where necessary.

Clearly distinguish mocked tests from physical hardware verification.

---

# 24. PHASE 19 — DIAGNOSTICS

Extend existing Nuxel audio diagnostics or implement a lightweight read-only diagnostic command.

Suggested command:

```text
nuxel-audio-status
```

Support human-readable and JSON output.

Report:

- USB-C accessory presence.
- Accessory type.
- USB device identity where applicable.
- Driver binding.
- ALSA card identity.
- Playback endpoint.
- Capture endpoint.
- Current audio server.
- Default output.
- Default input.
- Active media output.
- Active call output.
- Active call input.
- Current routing policy.
- Explicit user override.
- Last hotplug event.
- Last route transition.
- Playback frame counters.
- Capture frame counters.
- Underrun counters.
- Overrun counters.
- Relevant errors.

Illustrative output:

```json
{
  "usb_c_connected": true,
  "accessory_type": "usb_audio_class",
  "playback_available": true,
  "capture_available": true,
  "default_output": "usb_headset",
  "default_input": "usb_headset_microphone",
  "media_output": "usb_headset",
  "call_output": "usb_headset",
  "call_input": "usb_headset_microphone",
  "routing_conflict": false
}
```

This is an example schema, not actual measured evidence.

The diagnostic must derive its result from observable system state.

Do not report expected values as actual values.

---

# 25. PHASE 20 — BUILD, PACKAGING AND PERSISTENCE

Integrate all required changes into the authoritative Nuxel source and build paths.

Do not leave the fix only as temporary live-device modifications.

Update as required:

- Kernel configuration or modules, if genuinely necessary.
- Audio service configuration.
- Audio routing policy.
- Session manager configuration.
- udev rules.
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

Do not hardcode temporary diagnostic paths or development-only device identifiers into production configuration.

---

# 26. PHASE 21 — SAFE DEPLOYMENT AND ROLLBACK

Prepare a coherent deployment and rollback mechanism.

Suggested location:

```text
tools/hardware/usb-c-audio/
├── deploy.sh
├── rollback.sh
├── verify.sh
└── collect-diagnostics.sh
```

Reuse existing Nuxel deployment infrastructure where appropriate.

Before deployment:

- Verify target device.
- Verify architecture.
- Verify artifact integrity.
- Back up affected configuration.
- Back up affected binaries.
- Record existing routing state.
- Preserve ownership and permissions.
- Confirm rollback availability.

Deploy only the necessary components.

Restart only the necessary services.

Do not restart the modem unless genuinely required and separately justified.

Rollback must restore working internal audio and existing telephony functionality.

Do not remove user data.

---

# 27. MANDATORY PHYSICAL ACCEPTANCE MATRIX

Maintain this matrix throughout the mission.

| Test | Required evidence |
|---|---|
| USB-C accessory detection | Actual hardware enumeration or accessory event |
| Playback endpoint | Verified real endpoint |
| Capture endpoint | Verified real headset microphone endpoint |
| Automatic output switching | Observed route transition |
| Automatic input switching | Observed microphone transition |
| Nuxel Amp MP3 | Fresh owner Notes `yes` |
| Nuxel Amp WAV | Independent fresh owner Notes `yes` |
| Background media playback | Playback continues while Notes is open |
| Internal speaker isolation | Route evidence and physical verification |
| Headset microphone | Physical capture test |
| Hotplug during media | Automatic stream migration |
| Unplug during media | Safe fallback behavior |
| Reconnect | Automatic recovery |
| Call to 1200 | Actual established call |
| Call downlink | Owner-generated `*` |
| Call microphone routing | Verified headset capture and uplink path |
| Remote microphone intelligibility | Separate valid end-to-end evidence |
| Hotplug during call | Call remains active and route switches |
| Unplug during call | Internal earpiece and microphone restored |
| Reboot persistence | Successful authorized reboot |
| Existing internal audio | Regression test |
| Existing telephony | Regression test |
| Build integration | Successful compilation and packaging |

Use:

```text
PASS
FAIL
BLOCKED
NOT_RUN
```

Do not mark an unperformed test as PASS.

---

# 28. AUTONOMOUS FAILURE-REPAIR LOOP

The owner expects active engineering, not repeated descriptions of the problem.

Follow this cycle:

```text
Investigate hardware
        ↓
Identify root cause
        ↓
Implement correction
        ↓
Compile
        ↓
Deploy safely
        ↓
Verify actual audio route
        ↓
Play MP3 in Nuxel Amp
        ↓
Wait 30 seconds for Notes feedback
        ↓
yes? ── NO ──→ Investigate, fix, rebuild, retest
        │
       YES
        ↓
Play WAV in Nuxel Amp
        ↓
Wait 30 seconds for Notes feedback
        ↓
yes? ── NO ──→ Investigate, fix, rebuild, retest
        │
       YES
        ↓
Verify headset microphone
        ↓
Call 1200
        ↓
Wait for owner DTMF
        ↓
*? ─── # ───→ End call, investigate, fix, retest
        │
        *
        ↓
Verify remaining hotplug and microphone gates
        ↓
Final regression testing
        ↓
Persistent build integration
        ↓
Final report
```

Do not stop after the USB device appears in `lsusb`.

Do not stop after an ALSA card appears.

Do not stop after PipeWire or PulseAudio recognizes a sink.

Do not stop after a playback command exits successfully.

Do not stop after hearing internal speaker audio.

Do not stop after only one music format succeeds.

Do not stop after receiving `#`.

Do not repeatedly test the same failing configuration without meaningful investigation.

Do not fabricate Notes or DTMF confirmation.

Do not declare the full mission complete while mandatory physical tests remain unverified.

Continue until success is physically confirmed or a genuine blocker requires owner intervention.

---

# 29. REQUIRED DELIVERABLES

Implement actual repository changes.

Produce:

```text
docs/hardware/usb-c-audio/
├── BASELINE.md
├── ARCHITECTURE.md
├── HARDWARE_DETECTION.md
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
tests/hardware/usb-c-audio/
tools/hardware/usb-c-audio/
```

Record every physical attempt:

```text
Attempt identifier:
Test type:
Accessory identity:
Playback endpoint:
Capture endpoint:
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

# 30. FINAL REPORT

Report:

## Hardware

- Actual USB-C accessory type.
- Actual USB device or analogue accessory detection mechanism.
- Actual driver.
- Actual playback endpoint.
- Actual microphone endpoint.
- Required kernel changes, if any.

## Root causes

For every issue:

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
- Headset microphone validation results.
- Hotplug validation results.

## Final capability matrix

Report separately:

```text
USB-C detection:
Automatic media output:
Automatic microphone input:
MP3 playback:
WAV playback:
System audio:
Telephony downlink:
Telephony uplink local path:
Remote microphone intelligibility:
Hotplug:
Mid-call switching:
Unplug fallback:
Reboot persistence:
Internal audio regression:
```

## Completion scores

Provide evidence-based scores:

```text
Hardware enablement: 0–100%
Media integration: 0–100%
Automatic routing: 0–100%
Microphone integration: 0–100%
Telephony integration: 0–100%
Physical verification: 0–100%
Regression confidence: 0–100%
Overall mission completion: 0–100%
```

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

# 31. FINAL EXECUTION DIRECTIVE

The USB-C earphones are already connected.

The MP3 and WAV test files are already available in the repository root.

The owner is available to provide Notes and DTMF feedback during physical testing.

Begin immediately with live hardware detection.

Investigate the actual kernel and audio stack.

Fix whatever is missing.

Implement automatic USB-C output and microphone routing.

Open Nuxel Amp.

Play the MP3.

Wait for the owner's 30-second Notes confirmation.

Fix and retry until confirmed.

Play the WAV.

Wait for the owner's independent 30-second Notes confirmation.

Fix and retry until confirmed.

Verify the headset microphone.

Dial 1200.

Wait for the owner's DTMF feedback.

If the owner presses `#`, investigate, fix, rebuild and retest.

Continue until the owner presses `*`.

Complete the remaining microphone, hotplug, persistence and regression requirements.

Make every necessary correction permanent in the Nuxel repository.

**NATIVE LINUX. FULL-DUPLEX USB-C AUDIO. AUTOMATIC ROUTING. ZERO ANDROID USERSPACE DEPENDENCIES.**

Begin implementation now.

# END OF MISSION HW-USBC-AUDIO-01

