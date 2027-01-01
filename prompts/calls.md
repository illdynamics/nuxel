# NUXEL HARDWARE ENABLEMENT — GNOME CALLS REFERENCE IMPLEMENTATION

**Mission ID:** HW-TELEPHONY-REFERENCE-03  
**Project:** Nuxel Native Mobile Linux OS  
**Target:** Samsung Galaxy S10+ / beyond2lte / SM-G975F  
**Application:** GNOME Calls  
**Execution mode:** Autonomous installation, investigation, integration, live testing and iterative repair.

---

# 1. PRIMARY DIRECTIVE

You are acting as the principal Linux mobile telephony, GTK, D-Bus and embedded audio engineer responsible for establishing GNOME Calls as an independent reference telephony application on Nuxel.

The objective is to determine whether an established upstream Linux phone application can successfully make cellular telephone calls using our existing native Nuxel telephony infrastructure.

First attempt to install and use GNOME Calls without modifying its source code or our existing telephony implementation.

If it works directly, perform physical speakerphone testing.

If it does not work directly, investigate why and implement the necessary compatibility integration.

This is an implementation mission, not a research-only mission.

You must install, configure, integrate, deploy and physically test the application.

Do not stop after producing recommendations.

---

# 2. PRIMARY OBJECTIVES

Complete the following:

- Install upstream GNOME Calls on the Nuxel handset.
- Prefer a native Fedora RPM installation.
- Launch the application successfully within the Nuxel graphical environment.
- Determine whether GNOME Calls recognizes our existing cellular telephony backend.
- Determine whether GNOME Calls can initiate real cellular calls directly.
- If necessary, implement a compatibility adapter.
- Initiate a real cellular telephone call to 1200.
- Route the call through the handset's internal loudspeaker.
- Retain the internal microphone.
- Verify physically audible, smooth call audio.
- Detect owner feedback through the GNOME Calls keypad.
- Reinvestigate and repair failures until the owner confirms success.
- Compare GNOME Calls behavior against our existing Nuxel Phone application.
- Preserve GNOME Calls as an optional independent diagnostic application.

The primary goal is to establish a working reference implementation against which we can debug and improve our own Phone application.

---

# 3. OWNER INTERACTION AND PHYSICAL TESTING

The owner is available to physically verify telephone audio.

The authorized test destination is:

```text
1200
```

The owner will listen to the call through the phone's internal loudspeaker.

The owner will use the GNOME Calls in-call keypad to provide feedback:

```text
* = SUCCESS
# = FAILURE
```

A successful result means:

- Audio is physically audible through the internal loudspeaker.
- Audio is smooth and intelligible.
- Audio does not continuously stutter.
- Audio is not excessively distorted.
- Audio is not incorrectly routed to the earpiece.
- Audio does not repeatedly disappear.

If the owner presses `#`, investigate, implement a correction and retest.

Continue until the owner presses `*`, unless a genuine external blocker requires intervention.

Do not fabricate positive owner confirmation.

---

# 4. NON-NEGOTIABLE GUARDRAILS

Preserve the existing working Nuxel functionality:

- LTE.
- Mobile networking.
- SMS.
- Native Shannon/SIPC5 modem integration.
- Existing cellular call functionality.
- Existing telephony audio transport.
- Existing jitter-buffer improvements.
- Existing clock-drift corrections.
- Internal microphone.
- Internal speaker.
- Internal earpiece.
- USB-C audio work.
- Analogue headphone jack work.
- Existing Nuxel Phone application.
- Existing Nuxel Contacts application.
- Existing Nuxel Messages application.
- Existing security and lockscreen behavior.
- Existing boot and recovery mechanisms.
- Existing uncommitted repository changes.

Do not remove or replace Nuxel Phone.

Do not replace our native modem stack with an Android implementation.

Do not introduce:

- Android AudioFlinger.
- Android audio HALs.
- libhybris.
- Android RIL userspace dependencies.
- Proprietary Android userspace services.

Do not modify modem firmware.

Do not change the existing modem boot sequence.

Do not allow multiple telephony services to compete for ownership of the Shannon modem.

Do not blindly enable ModemManager or oFono against our physical modem.

Do not allow an upstream service to reset, reinitialize or power-cycle our working modem unexpectedly.

Do not flash BOOT, DTB, DTBO or other partitions.

Do not disable SELinux or weaken system security to make GNOME Calls work.

Do not perform destructive repository resets.

The existing Nuxel telephony stack remains the authoritative hardware owner.

---

# 5. PHASE 00 — BASELINE

Before installing anything, inspect and record the actual current environment.

Collect:

- Nuxel version.
- Repository revision.
- Repository branch.
- Working-tree status.
- Fedora release.
- Target architecture.
- Kernel version.
- Available package repositories.
- Current graphical session.
- Current GTK environment.
- Current audio server.
- Current audio session manager.
- Current telephony services.
- Current modem state.
- Current network registration state.
- Current D-Bus interfaces.
- Current call audio bridge.
- Current speakerphone routing implementation.

Use appropriate read-only diagnostics:

```bash
uname -a
uname -m
cat /etc/os-release
rpm -qa
systemctl list-units --type=service
systemctl --user list-units --type=service
busctl --system list
busctl --user list
```

Where installed:

```bash
mmcli -L
wpctl status
pactl info
aplay -l
arecord -l
```

Inspect the actual Nuxel telephony source and running implementation.

Identify:

- The service responsible for modem ownership.
- The service responsible for outgoing calls.
- The service responsible for incoming calls.
- The service responsible for call state.
- The service responsible for DTMF.
- The service responsible for audio bridge lifecycle.
- The service responsible for speakerphone routing.
- The service responsible for microphone selection.

Do not assume historical interface names are still current.

Create:

```text
docs/hardware/gnome-calls-reference/BASELINE.md
docs/hardware/gnome-calls-reference/ARCHITECTURE.md
```

Immediately continue to installation.

---

# 6. PHASE 01 — INSTALL UPSTREAM GNOME CALLS

GNOME Calls upstream references:

```text
https://gitlab.gnome.org/GNOME/calls
https://github.com/GNOME/calls
```

Use the official upstream source and Fedora packaging infrastructure.

Prefer installation through the native package manager.

Investigate package availability:

```bash
dnf search gnome-calls
dnf info gnome-calls
dnf search calls
```

Determine the actual package name available for the installed Fedora release and architecture.

Review the proposed package transaction before installation.

For example, if the package is named `gnome-calls`:

```bash
sudo dnf install --assumeno gnome-calls
```

Inspect:

- Required dependencies.
- Optional dependencies.
- GTK and libadwaita dependencies.
- ModemManager dependencies.
- oFono dependencies.
- Audio routing dependencies.
- Systemd service activation.
- D-Bus service activation.
- Potential package conflicts.
- Potential removal or replacement of existing Nuxel packages.

Installing a dependency package is not equivalent to authorizing its daemon to take control of the physical modem.

Prevent competing modem services from accessing our modem.

If the transaction is safe, install GNOME Calls using the appropriate native package.

If no compatible RPM is available:

1. Investigate official Fedora source packages.
2. Investigate building the upstream release for the target architecture.
3. Build a native RPM where practical.
4. Preserve upstream source integrity.
5. Install the resulting package safely.

Flatpak is a secondary fallback only.

Prefer native RPM because system D-Bus access, modem interfaces and audio routing are central to this investigation.

If Flatpak is necessary, grant only the specific permissions required. Do not broadly disable sandboxing.

Do not build an entire GNOME desktop environment merely to launch GNOME Calls.

---

# 7. PHASE 02 — LAUNCH THE UNMODIFIED APPLICATION

Determine the actual installed executable and desktop entry.

Inspect supported command-line options:

```bash
gnome-calls --help
```

Use the actual executable name if different.

Inspect available telephony provider plugins.

Determine whether the installed version supports:

- ModemManager.
- oFono.
- SIP.
- Other provider interfaces.

Launch GNOME Calls within the existing Nuxel graphical user session.

Do not launch the GTK application as root.

Verify:

- Application opens.
- GTK rendering works.
- Touch input works.
- Dial pad works.
- Application fits the phone display.
- Existing Nuxel statusbar and navdock remain functional.
- No application crash.
- No duplicate graphical session.
- No existing telephony service disruption.

Capture relevant application logs.

Do not initially modify GNOME Calls source code.

The first objective is to test upstream behavior as shipped.

---

# 8. PHASE 03 — DIRECT COMPATIBILITY TEST

Determine whether GNOME Calls already recognizes our cellular modem or telephony backend.

Inspect:

- Available telephony origins.
- Available modem providers.
- SIM presence.
- Network registration.
- Cellular call capability.
- Existing D-Bus service ownership.

Inspect the actual upstream provider implementation for the installed GNOME Calls version.

If ModemManager compatibility is already available, test the corresponding provider using its supported invocation.

If oFono compatibility is already available, investigate that provider.

Do not start a competing hardware modem manager merely to make a provider appear.

If GNOME Calls recognizes a functional cellular origin, attempt the live speakerphone test described later in this mission.

If direct calling succeeds, do not implement an unnecessary compatibility adapter.

If direct calling fails, record the exact failure:

```text
Application startup failure
No cellular origin
No compatible D-Bus service
Missing modem object
Missing voice interface
Missing SIM or registration state
Call creation failure
Call establishment failure
Missing call state notifications
Audio bridge not activated
Incorrect audio routing
Missing speakerphone controls
Missing DTMF support
Other verified failure
```

Investigate the actual cause.

Do not conclude that our physical modem is unsupported merely because GNOME Calls cannot see it through ModemManager.

---

# 9. PHASE 04 — TELEPHONY COMPATIBILITY ARCHITECTURE

If GNOME Calls cannot communicate directly with our native telephony service, determine the smallest correct integration.

Investigate these options in order:

## Option A — Reuse an existing compatible interface

If Nuxel already exposes sufficient ModemManager-compatible or oFono-compatible functionality, repair or complete that existing implementation.

Prefer this option when possible.

## Option B — ModemManager compatibility adapter

Implement a narrowly scoped D-Bus compatibility adapter translating the upstream ModemManager voice interface into our existing native Nuxel telephony API.

Suggested component name:

```text
nuxel-mm-compat
```

This is a proposed name. Reuse an existing appropriate component if one exists.

The adapter must not directly own or initialize the physical modem.

It must translate calls into the existing authoritative Nuxel telephony service.

## Option C — oFono compatibility adapter

If the upstream oFono provider requires substantially less integration, investigate implementing the required oFono-compatible interfaces.

Again, the adapter must not own the physical modem.

## Option D — Native GNOME Calls provider

If standard compatibility interfaces are impractical or unsafe, implement a native Nuxel provider plugin for GNOME Calls.

Suggested name:

```text
nuxel-calls-provider
```

Use the actual provider API supported by the installed upstream version.

Prefer an independently packaged plugin where possible.

Avoid maintaining a large GNOME Calls fork.

## Architectural priority

Select the solution based on:

- Minimum required implementation.
- Correctness.
- Existing Nuxel architecture.
- Upstream compatibility.
- Maintainability.
- Security.
- Reliability.
- Future hardware portability.
- Preservation of independent reference behavior.

Do not implement all four options.

Choose the smallest justified solution and document the reasoning.

---

# 10. PHASE 05 — IMPLEMENT THE REQUIRED D-BUS INTEGRATION

If a compatibility adapter is required, inspect the actual GNOME Calls provider source and determine exactly which interfaces, methods, properties and signals it consumes.

For a ModemManager-compatible approach, investigate interfaces such as:

```text
org.freedesktop.DBus.ObjectManager
org.freedesktop.ModemManager1.Modem
org.freedesktop.ModemManager1.Modem.Voice
org.freedesktop.ModemManager1.Call
org.freedesktop.ModemManager1.Sim
org.freedesktop.ModemManager1.Modem.Modem3gpp
```

These are investigation candidates, not a complete implementation specification.

Determine the exact requirements from upstream source and runtime traces.

Potential required functionality includes:

- Modem discovery.
- SIM availability.
- Network registration.
- Voice capability.
- Call object creation.
- Outgoing call initiation.
- Incoming call notification.
- Call acceptance.
- Call termination.
- Call state changes.
- Call state reasons.
- Call object removal.
- DTMF transmission.
- Error propagation.

Implement the required functionality using the existing native Nuxel telephony API.

Do not fabricate modem state.

Do not report network registration when the modem is not registered.

Do not report a call as active before the underlying call is established.

Do not return successful method results for unimplemented operations.

Do not expose unsupported features as working.

Ensure:

- Accurate D-Bus object lifecycle.
- Accurate property types.
- Accurate state transitions.
- Accurate asynchronous method handling.
- Correct signal emission.
- Correct error mapping.
- Stable call identifiers.
- Correct service restart recovery.
- No duplicate call objects.
- No competing modem ownership.

If using a standard D-Bus well-known name, ensure that no other service currently owns or automatically activates against that name.

Do not impersonate a running ModemManager or oFono service.

Provide a reversible deployment configuration.

Use narrowly scoped D-Bus authorization.

Preserve existing telephony access restrictions.

---

# 11. PHASE 06 — AUDIO BRIDGE AND SPEAKERPHONE INTEGRATION

GNOME Calls is primarily a telephony frontend.

Do not assume it independently implements our Samsung modem audio transport.

Trace the actual call lifecycle:

```text
GNOME Calls
    ↓
Compatible telephony provider
    ↓
Native Nuxel telephony service
    ↓
Native modem call control
    ↓
Existing telephony audio bridge
    ↓
Canonical Nuxel audio routing
    ↓
Internal loudspeaker and microphone
```

Determine whether the existing audio bridge starts automatically when a call originates outside Nuxel Phone.

This is a particularly important investigation.

Our existing Phone application may currently perform initialization or routing operations that should actually belong to the system telephony service.

Investigate whether Nuxel Phone currently owns any of the following:

- Audio bridge startup.
- Audio bridge termination.
- Speakerphone selection.
- Mixer initialization.
- PCM device selection.
- Microphone selection.
- Audio server configuration.
- Call audio readiness.
- Call audio recovery.
- Call state reconciliation.

If essential telephony audio behavior currently depends on Nuxel Phone being open, identify and correct the architectural dependency.

The system telephony backend should manage essential call audio lifecycle independently of which frontend initiates the call.

Do not duplicate audio bridge initialization inside GNOME Calls.

Do not introduce two competing call audio bridges.

Do not introduce another permanent audio routing daemon.

Reuse the canonical Nuxel audio routing architecture.

Investigate GNOME Calls' actual speakerphone integration, including any external audio routing libraries or D-Bus services it expects.

If speakerphone controls require an additional compatibility interface, implement the smallest correct integration.

---

# 12. PHASE 07 — PREPARE INTERNAL SPEAKERPHONE TEST

The primary physical acceptance test must use:

```text
Call output: Internal loudspeaker
Call input: Internal microphone
```

Do not accidentally route the test through:

- Internal earpiece.
- USB-C headphones.
- Analogue headphones.
- Bluetooth audio.
- An unavailable external audio endpoint.

If headphones are currently connected, ask the owner to disconnect them if necessary, or use a verified explicit speakerphone override.

Do not permanently change normal headphone routing behavior.

Verify:

- Internal speaker route available.
- Internal microphone route available.
- Speakerphone gain safe.
- Microphone not muted.
- Correct call playback PCM.
- Correct call capture PCM.
- Correct codec mixer state.
- Existing telephony audio bridge operational.

Prefer using the GNOME Calls speakerphone control.

If GNOME Calls lacks a functional speakerphone control, investigate the missing routing integration.

A temporary diagnostic route override may be used to isolate the problem, but the final implementation must support correct speakerphone operation through the normal application interface.

Do not claim the speakerphone integration is complete if the owner must manually run terminal commands to activate it.

---

# 13. PHASE 08 — LIVE GNOME CALLS TEST TO 1200

Open GNOME Calls.

Ensure Nuxel Phone is not responsible for initiating this call.

The existing Nuxel telephony service may remain active.

Verify:

- SIM available.
- Modem online.
- Mobile network registered.
- Compatible cellular provider available.
- No existing active call.
- Speakerphone route available.
- Internal microphone available.

Initiate the call through GNOME Calls using its actual supported graphical or application control interface.

Dial:

```text
1200
```

Do not bypass GNOME Calls by directly initiating the call through the native Nuxel backend.

The purpose of this test is to verify the complete upstream frontend integration.

Verify:

- GNOME Calls creates the outgoing call.
- The compatibility provider forwards the request correctly.
- Nuxel telephony initiates the real cellular call.
- The modem reports actual call establishment.
- GNOME Calls displays the correct active call state.
- The call audio bridge starts.
- Downlink audio frames are received.
- Uplink capture frames are produced.
- Speakerphone routing is active.
- Internal microphone routing is active.

Once the call is established, activate speakerphone through GNOME Calls.

Announce:

```text
GNOME CALLS SPEAKERPHONE TEST — ATTEMPT <N>

The cellular call to 1200 is active.

Audio should now be audible through the phone's internal
loudspeaker.

Please listen carefully.

Press * in the GNOME Calls keypad if the audio is audible,
smooth and working correctly.

Press # if the audio is missing, distorted, stuttering,
incorrectly routed or otherwise not working correctly.

You have at least 30 seconds to provide feedback.
```

Begin the confirmation window only after the actual call is established and the speakerphone route is active.

---

# 14. PHASE 09 — DTMF FEEDBACK INTEGRATION

Reuse the existing scoped Nuxel test feedback mechanism where available.

Detect the owner's actual local keypad request originating from GNOME Calls.

Accept:

```text
* = SUCCESS
# = FAILURE
```

Associate feedback with:

- Current GNOME Calls session.
- Current call identifier.
- Current test attempt identifier.
- Current route configuration.
- Current timestamp.

Do not rely on acoustic recognition of DTMF tones.

Do not mistake remote IVR tones for owner feedback.

Do not accept feedback from previous calls.

Do not generate `*` or `#` on behalf of the owner.

Preserve normal DTMF behavior outside the dedicated test session.

If the compatibility provider does not yet support DTMF, implement the required functionality.

The test feedback mechanism must not require global keyboard monitoring.

Do not install a keylogger.

Do not inspect unrelated application input.

---

# 15. PHASE 10 — AUTONOMOUS FAILURE-REPAIR LOOP

## If the owner presses *

Record:

```text
GNOME_CALLS_CELLULAR_CALL: PASS
GNOME_CALLS_SPEAKERPHONE_PHYSICAL_AUDIO: PASS
OWNER_DTMF_CONFIRMATION: *
```

Terminate the test call cleanly.

Verify:

- GNOME Calls returns to idle.
- Native telephony service returns to idle.
- Audio bridge terminates correctly.
- Audio routing is restored.
- No modem restart occurs.
- No stale call objects remain.

Proceed to regression testing and differential analysis.

## If the owner presses #

Record the failure.

Collect relevant diagnostics before terminating the call where practical.

Terminate the failed call safely.

Investigate:

- Incorrect GNOME Calls provider behavior.
- Incorrect D-Bus state transitions.
- Missing call audio initialization.
- Missing speakerphone activation.
- Incorrect audio routing.
- Incorrect PCM device.
- Incorrect mixer configuration.
- Incorrect microphone selection.
- Audio bridge failure.
- Audio server conflicts.
- PCM underruns.
- PCM overruns.
- Buffer starvation.
- Jitter-buffer instability.
- Clock drift.
- Incorrect sample-rate conversion.
- Incorrect channel conversion.
- Excessive latency.
- Scheduling delays.
- CPU contention.
- Thread synchronization.
- Stale audio handles.
- Incorrect call lifecycle handling.

Identify the actual root cause.

Implement a justified correction.

Compile and deploy corrected components where necessary.

Reopen GNOME Calls if necessary.

Initiate another call to 1200 through GNOME Calls.

Activate speakerphone.

Wait for another owner response.

Continue until a genuine owner-generated `*` is received.

Do not stop merely because the call connects.

Do not stop merely because PCM counters increase.

Do not stop merely because the speaker route reports active.

Do not stop after receiving `#`.

Do not repeatedly test the same failing configuration without meaningful engineering progress.

## If no feedback is received

Do not declare success.

Terminate the call after a reasonable bounded test window.

Determine whether:

- The owner could not hear audio.
- The call failed.
- The speakerphone route failed.
- The DTMF mechanism failed.
- The owner was unavailable.

Do not blindly initiate endless unanswered calls.

Continue offline investigation where possible.

Resume physical testing when the owner is available.

If repeated call setup failures, rate limits, unexpected charges or network restrictions occur, stop automatic redialing and report the blocker.

Only 1200 is authorized for automated live calling during this mission.

---

# 16. PHASE 11 — INTERNAL MICROPHONE VERIFICATION

Verify that speakerphone mode retains the correct internal microphone.

Trace:

```text
Internal microphone
    ↓
Internal codec capture
    ↓
Existing audio processing
    ↓
Native telephony audio bridge
    ↓
Modem uplink transport
```

Verify:

- Correct capture endpoint.
- Correct microphone gain.
- Correct mute state.
- Actual capture activity.
- Actual uplink frame submission.
- Stable simultaneous playback and capture.
- Appropriate existing echo cancellation behavior.

Do not record private conversations.

Do not log raw call audio.

Use privacy-preserving frame counters and signal-level statistics.

A successful owner `*` confirmation proves physically audible downlink audio, not necessarily remote-party microphone intelligibility.

If 1200 cannot independently verify uplink intelligibility, report that limitation.

Do not automatically dial another destination.

---

# 17. PHASE 12 — DIFFERENTIAL DEBUGGING AGAINST NUXEL PHONE

Once GNOME Calls works, determine what we can learn from the reference implementation.

Compare GNOME Calls and Nuxel Phone using the same:

- Native telephony backend.
- Modem firmware.
- SIM.
- Network.
- Call destination.
- Audio bridge.
- Speakerphone route.
- Microphone route.
- Volume configuration.
- Relevant audio processing configuration.

Inspect and compare:

## Call initiation

- D-Bus method sequence.
- Call object creation.
- Call state transitions.
- Timing.
- Error handling.

## Audio initialization

- Audio bridge startup timing.
- PCM open sequence.
- Mixer configuration.
- Audio route selection.
- Speakerphone activation.
- Microphone activation.
- Stream readiness.

## Runtime behavior

- Audio frame counts.
- Buffer occupancy.
- Underruns.
- Overruns.
- Clock drift.
- Jitter-buffer behavior.
- Scheduling delays.
- CPU usage.
- Memory usage.
- Route changes.
- DTMF behavior.

## Call termination

- Call state reconciliation.
- PCM handle cleanup.
- Audio bridge termination.
- Route restoration.
- Call object removal.
- Resource cleanup.

Use monotonic timestamps and attempt-specific identifiers.

Do not log raw telephone conversation audio.

If an additional live comparison call using Nuxel Phone is needed, inform the owner and use the same authorized 1200 destination and feedback protocol.

---

# 18. PHASE 13 — ROOT CAUSE CLASSIFICATION

Use the following diagnostic interpretation.

## Scenario A — GNOME Calls works directly

This suggests that our existing backend already provides sufficient compatibility.

Investigate differences in Nuxel Phone frontend behavior.

Do not implement unnecessary adapters.

## Scenario B — GNOME Calls works after compatibility integration

This establishes a functional reference frontend.

Determine whether the required integration exposed architectural defects in our native telephony service.

## Scenario C — GNOME Calls and Nuxel Phone exhibit identical audio glitches

Investigate shared components:

- Telephony audio bridge.
- PCM configuration.
- Kernel drivers.
- Codec routing.
- Jitter buffers.
- Clock drift.
- Scheduling.
- Audio server.
- Modem audio transport.

Do not waste time rewriting frontend UI code when evidence points to a shared lower-layer problem.

## Scenario D — GNOME Calls is smooth but Nuxel Phone glitches

Investigate:

- Frontend-triggered audio initialization.
- Duplicate audio commands.
- Repeated route changes.
- Incorrect call lifecycle handling.
- Excessive polling.
- UI-triggered service restarts.
- Incorrect synchronization.
- Frontend CPU contention.
- Incorrect D-Bus usage.

Identify the precise difference.

## Scenario E — GNOME Calls connects but has no audio

Investigate whether the native telephony service incorrectly relies on Nuxel Phone to activate the audio bridge.

Correct the underlying architecture.

## Scenario F — GNOME Calls cannot initiate a call

Investigate provider compatibility and call-control integration before modifying audio components.

Do not treat provider incompatibility as evidence of defective physical modem hardware.

---

# 19. PHASE 14 — FIX VERIFIED SHARED BACKEND DEFECTS

If this investigation reveals defects in the shared Nuxel telephony backend, correct them.

Examples may include:

- Frontend-dependent audio bridge startup.
- Incorrect call state propagation.
- Duplicate PCM initialization.
- Incorrect speakerphone routing.
- Incorrect microphone routing.
- Missing DTMF forwarding.
- Incorrect call termination.
- Audio resource leaks.
- Incorrect route restoration.

Implement only evidence-backed corrections.

Do not rewrite the entire Nuxel Phone application during this mission.

If GNOME Calls exposes a frontend-specific Nuxel Phone defect, document the precise defect and recommended correction.

Small, clearly justified fixes may be implemented when they are necessary for regression protection.

Preserve GNOME Calls as an independent upstream reference wherever possible.

---

# 20. PHASE 15 — AUTOMATED REGRESSION TESTS

Create dedicated tests under:

```text
tests/hardware/gnome-calls-reference/
```

Cover applicable functionality:

- Provider discovery.
- Cellular origin discovery.
- SIM state.
- Registration state.
- Call creation.
- Call initiation.
- Call state transitions.
- Call termination.
- Call object cleanup.
- DTMF forwarding.
- Speakerphone activation.
- Internal microphone selection.
- Audio bridge startup.
- Audio bridge termination.
- Audio route restoration.
- Service restart recovery.
- Duplicate call prevention.
- Error propagation.
- D-Bus authorization.
- Stale feedback rejection.
- No competing modem ownership.
- Existing Nuxel Phone compatibility.
- Existing USB-C routing.
- Existing analogue headphone routing.

Use mocked interfaces for automated tests where appropriate.

Clearly distinguish mocked results from actual physical hardware results.

Compile all modified native components.

Run relevant existing Nuxel regression suites.

---

# 21. PHASE 16 — PACKAGING AND PERSISTENCE

Make the resulting implementation persistent.

GNOME Calls should remain available as an optional developer diagnostic application.

Do not make it the default Phone application.

Do not automatically launch it at boot.

Do not replace the existing Nuxel Phone launcher entry.

If a compatibility adapter was implemented, integrate it into the appropriate existing build and packaging paths.

Update as required:

- Source files.
- Native package specifications.
- D-Bus interface definitions.
- D-Bus authorization configuration.
- Systemd service definitions.
- Service activation configuration.
- Rootfs build scripts.
- Deployment scripts.
- Dependency manifests.
- Documentation.
- Changelog.

Prefer on-demand activation where practical.

Do not introduce unnecessary permanent background services.

Ensure the compatibility implementation survives supported upgrades and reboots.

Do not introduce unnecessary boot-time overhead.

---

# 22. PHASE 17 — SAFE DEPLOYMENT AND ROLLBACK

Prepare deployment and rollback support.

Suggested location:

```text
tools/hardware/gnome-calls-reference/
├── install.sh
├── deploy.sh
├── verify.sh
├── rollback.sh
└── collect-diagnostics.sh
```

Reuse existing Nuxel infrastructure where appropriate.

Rollback must restore:

- Original telephony configuration.
- Original D-Bus service configuration.
- Original audio routing configuration.
- Original modem ownership.
- Existing Nuxel Phone functionality.
- Existing mobile networking.
- Existing SMS functionality.

Removing GNOME Calls must not break native Nuxel telephony.

If an adapter is optional, disabling it must not prevent Nuxel Phone from functioning.

---

# 23. MANDATORY ACCEPTANCE MATRIX

Maintain the following acceptance matrix:

| Test | Required evidence |
|---|---|
| GNOME Calls installed | Actual installed package |
| GNOME Calls launches | Actual graphical application |
| Upstream compatibility investigated | Recorded direct test |
| Cellular provider available | Actual provider state |
| SIM recognized | Verified backend state |
| Network registered | Verified modem state |
| Call initiated by GNOME Calls | Actual frontend request |
| Call to 1200 established | Actual modem call state |
| Speakerphone activated | Actual route transition |
| Internal microphone retained | Verified capture route |
| Audio physically audible | Owner-generated `*` |
| Audio smooth and intelligible | Owner-generated `*` |
| DTMF operational | Actual local keypad request |
| Call terminates cleanly | Verified idle state |
| Audio route restored | Verified route state |
| Native Phone preserved | Regression test |
| No competing modem ownership | Verified service state |
| LTE preserved | Regression test |
| SMS preserved | Regression test |
| Build integration | Successful build |
| Rollback available | Verified rollback artifacts |

Use:

```text
PASS
FAIL
BLOCKED
NOT_RUN
```

Do not mark unperformed tests as PASS.

---

# 24. REQUIRED DELIVERABLES

Implement actual repository and device changes where necessary.

Produce:

```text
docs/hardware/gnome-calls-reference/
├── BASELINE.md
├── ARCHITECTURE.md
├── INSTALLATION.md
├── DIRECT_COMPATIBILITY.md
├── PROVIDER_INTEGRATION.md
├── AUDIO_ROUTING.md
├── ROOT_CAUSES.md
├── DIFFERENTIAL_ANALYSIS.md
├── TEST_RESULTS.md
├── PHYSICAL_VERIFICATION.md
├── NUXEL_PHONE_RECOMMENDATIONS.md
├── ROLLBACK.md
└── FINAL_REPORT.md
```

For every live attempt, record:

```text
Attempt identifier:
GNOME Calls version:
Provider:
Compatibility adapter revision:
Call identifier:
Call establishment result:
Playback route:
Capture route:
Audio bridge state:
Owner response:
Result:
Observed failure:
Implemented correction:
Next action:
```

Do not include raw telephone conversation audio.

---

# 25. FINAL REPORT

Answer the following questions explicitly:

1. Did upstream GNOME Calls install successfully?
2. Did it work directly without compatibility changes?
3. If not, what prevented it from working?
4. Which compatibility architecture was selected?
5. Why was that architecture selected?
6. What repository changes were necessary?
7. Can GNOME Calls now initiate actual cellular calls?
8. Does speakerphone work?
9. Does the internal microphone remain selected?
10. Did the owner confirm smooth audio using `*`?
11. How many failed `#` attempts occurred?
12. Did GNOME Calls expose shared backend defects?
13. Does GNOME Calls behave differently from Nuxel Phone?
14. Where does the remaining Nuxel Phone problem most likely reside?
15. What should we fix in Nuxel Phone next?
16. Can other standard Linux telephony applications benefit from the compatibility implementation?
17. Does the solution preserve zero Android userspace dependencies?
18. Are LTE, SMS and existing native telephony preserved?

Provide evidence-based completion scores:

```text
GNOME Calls installation: 0–100%
Direct compatibility: 0–100%
Provider integration: 0–100%
Cellular call control: 0–100%
Speakerphone integration: 0–100%
Microphone integration: 0–100%
Physical verification: 0–100%
Differential debugging: 0–100%
Regression confidence: 0–100%
Overall mission completion: 0–100%
```

Use exactly one final mission status:

```text
BLOCKED
INSTALLATION_INCOMPLETE
PROVIDER_INTEGRATION_INCOMPLETE
CELLULAR_CALL_CONNECTED_AUDIO_PENDING
SPEAKERPHONE_VERIFIED_UPLINK_PENDING
REFERENCE_WORKING_REGRESSION_PENDING
FULLY_COMPLETE
```

Do not declare FULLY_COMPLETE while mandatory acceptance gates remain unverified.

---

# 26. FINAL EXECUTION DIRECTIVE

Begin immediately.

Inspect the current Nuxel handset.

Install upstream GNOME Calls.

Launch the unmodified application.

Determine whether it recognizes our existing native cellular telephony infrastructure.

If it works directly, initiate the test call.

If it does not work directly, investigate the missing compatibility and wire it up properly.

Keep our native Nuxel telephony backend as the single authoritative modem owner.

Do not introduce Android userspace dependencies.

Do not replace Nuxel Phone.

Open GNOME Calls.

Dial 1200 through GNOME Calls.

Activate the internal loudspeaker.

Retain the internal microphone.

Wait for owner feedback.

If the owner presses `#`:

```text
Investigate
Identify root cause
Implement correction
Compile
Deploy
Retest through GNOME Calls
Wait for owner feedback
```

Repeat until the owner presses `*`, subject to genuine external blockers.

Once physically confirmed, compare GNOME Calls against Nuxel Phone.

Determine exactly what we can learn from the working reference implementation.

Document the necessary next steps for making our own Phone application equally reliable.

**UPSTREAM GTK TELEPHONY. NATIVE NUXEL MODEM BACKEND. ONE MODEM OWNER. WORKING SPEAKERPHONE. PHYSICAL OWNER CONFIRMATION. ZERO ANDROID USERSPACE DEPENDENCIES.**

Begin implementation now.

# END OF MISSION HW-TELEPHONY-REFERENCE-03

