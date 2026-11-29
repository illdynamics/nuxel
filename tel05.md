# NUXEL — FINAL DAILY-DRIVER POLISH OR DIE 4 REAL
## SYSTEM AUDIO — MICROPHONE — RECORDER — PHONE — VOLTE — NETWORK INDICATORS — QUICK SETTINGS — REBOOT ACCEPTANCE
### ZERO ANDROID. PURE. IMMUTABLE.
### POW POW MEETS RING RING.
### WONQED4REAL.

EXECUTE IMMEDIATELY.

This is an action-only implementation, defect-resolution, design-polish and physical acceptance mission.

Do not produce another roadmap.

Do not merely document reproducible defects.

Do not implement temporary workarounds that disappear after reboot.

Do not introduce competing audio infrastructures or duplicated application state.

Fix every reproducible defect within the authorized scope.

Deliver a consistent, persistent, native Nuxel daily-driver experience.

IMPLEMENT. FIX. BUILD. DEPLOY. VERIFY. CONTINUE.

---

# 1. CURRENT OWNER-REPORTED DEFECTS

The owner reports:

- System-wide sound appears to have stopped working.
- Recorder recognizes microphone input.
- Playing existing recordings produces an error.
- Recorder does not match the visual style of Firewall, Maps and Snekbyte.
- Microphone integration across communication applications requires completion.
- The microphone Quick Settings toggle flickers between enabled and disabled.
- Microphone enablement does not reliably persist.
- Phone requires correct default earpiece routing.
- Phone requires a functional speakerphone toggle.
- Phone requires Recents and Contacts tabs.
- The mobile networking top-bar icon has disappeared.
- Mobile networking should display actual signal bars instead of LTE text.
- Wi-Fi should display actual signal quality.
- Connected Wi-Fi and mobile networking indicators should be green.
- Mobile data Quick Settings must control ordinary cellular internet without disabling SMS or VoLTE.
- The fingerprint Quick Settings tile sometimes becomes grey.
- Approximately four bottom-row Quick Settings tiles temporarily become grey when interacting with other controls.
- All corrected functionality must survive reboot.

Treat these reports as actual physical acceptance failures.

Do not dismiss them because previous isolated tests passed.

Investigate shared underlying causes.

---

# 2. ESTABLISHED IMPLEMENTATION CONTEXT

Device:

Samsung Galaxy S10+ / beyond2lte / SM-G975F.

Native Linux userspace.

Samsung ABOX audio hardware.

Existing native audio infrastructure:

- ALSA.
- PipeWire.
- WirePlumber.
- PulseAudio compatibility.
- Native Nuxel audio routing.
- Native Nuxel microphone routing.
- Native application permission infrastructure.

Existing telecommunications infrastructure:

- Shannon S5000AP.
- Native LTE.
- Native IMS PDN.
- Native USIM AKA.
- Native Linux XFRM/IPsec.
- Native SMS.
- Native SIP dialog engine.
- SDP.
- AMR-NB/WB.
- RTP/RTCP.
- Native call manager.
- Radio1.
- Radio1Bridge.
- Native Phone.
- Native Contacts.
- Native Messages.

Latest physical call evidence includes:

- Protected outgoing IMS INVITE.
- Active call to 1200.
- GetCalls reporting active.
- GetVoiceStatus reporting registered / volte=available / calls=active.
- Earpiece selected.
- Physical PipeWire capture and playback streams.
- Media socket bound to rmnet1.

Do not confuse an active call state with confirmed audible carrier audio.

Read the actual latest repository and deployment evidence.

Read relevant existing reports:

- `./volte-final-endgame.md`
- `./volte-physical-endgame.md`
- `./volte-implementation.md`
- `./volte-owner-test.md`
- `./volte-first-call-acceptance.md`
- `./volte-voicemail-endgame.md`, if present.
- Relevant mobile networking and SMS reports.
- Latest evidence and checkpoint ledgers.

Matching Samsung firmware references:

`./packs`

Established device management:

ZeroTier `10.11.12.99`.

Use the established authorized SSH configuration.

Reconcile actual source, installed binaries and running binaries.

Do not assume historical commit IDs remain current.

Preserve all owner WIP and recent VoLTE corrections.

---

# 3. ABSOLUTE SAFETY AND ENGINEERING BOUNDARIES

NEVER PLACE AN EMERGENCY CALL.

Never call emergency service numbers.

Never transmit emergency SIP requests or emergency registration requests to the physical carrier network.

Emergency rejection tests must remain completely isolated offline.

The owner requests a visible voicemail test to 1200.

Verify that 1200 is the correct ordinary voicemail destination for the installed SIM and subscription.

Prepare the call visibly through the native Phone GUI.

The owner must be present and confirm the actual Call action.

Do not silently originate calls through background D-Bus commands.

Do not automatically redial.

Do not call other contacts.

Do not automatically answer incoming calls.

Do not access private voicemail messages or change voicemail settings.

Do not record private conversations.

Do not enable covert microphone capture.

Do not grant unrestricted microphone access globally.

Do not weaken sandboxing or application authorization.

No BOOT flashing.

No DTB or DTBO modifications.

No modem firmware flashing.

No protected NV/EFS modifications.

No speculative hardware register writes.

No carrier authentication or provisioning bypass.

No identity spoofing.

No Android runtime dependencies.

No destructive database operations.

Respect carrier retry restrictions.

Maintain verified rollback artifacts.

Respect the authorized execution budget.

Only one agent may modify the physical deployment at a time.

---

# 4. ACTION 01 — RESTORE SYSTEM-WIDE AUDIO

This is the highest-priority workstream.

Restore ordinary system sound before attempting additional physical calls.

Inspect the actual production audio infrastructure under the normal Nuxel graphical session.

Investigate:

- PipeWire service health.
- WirePlumber service health.
- PulseAudio compatibility service.
- ALSA sound cards.
- ABOX firmware availability.
- ABOX driver state.
- Available sinks and sources.
- Default sink and source.
- Audio profiles.
- Audio routes.
- Mixer state.
- Muted outputs.
- Suspended outputs.
- Stream ownership.
- Device ownership.
- Runtime socket availability.
- User-session environment.
- Service ordering.
- Audio policy configuration.
- Sample rates.
- Sample formats.
- Channel mappings.
- Stale telephony audio streams.
- Recent VoLTE audio backend changes.

Inspect existing infrastructure, including where present:

- `services/nuxel-s10/`
- `nuxel-audio-route`
- `nuxel-mic-route`
- `nuxel-audio-session`
- `nuxel-soundd`
- `nuxel-abox-firmware-reload`
- ALSA configuration.
- PipeWire configuration.
- WirePlumber configuration.
- Radio daemon audio backend.

Determine whether recent telephony changes incorrectly:

- Changed the system default sink.
- Changed the system default source.
- Muted ordinary multimedia playback.
- Left the hardware in earpiece mode.
- Left a telephony-specific mixer configuration active.
- Created competing ALSA ownership.
- Prevented ordinary applications from accessing PipeWire.
- Failed to restore the previous audio route after hangup.
- Introduced conflicting service startup behavior.

Do not introduce another independent audio server.

Maintain one authoritative audio routing infrastructure.

Restore physical playback for:

- System sounds.
- Notifications.
- Recorder.
- Native GTK applications.
- Flatpak applications.
- Web applications.
- Browser multimedia.
- Communication applications.

Verify actual physical audibility with the owner.

Use reasonable playback levels.

Do not treat an existing PipeWire stream as proof of audible output.

Fix the root cause and add regression coverage.

---

# 5. ACTION 02 — FIX RECORDER RECORDING AND PLAYBACK

Investigate the actual Recorder playback error.

Inspect:

- Recording file creation.
- Recording file finalization.
- File headers.
- Container format.
- Codec.
- MIME type.
- File ownership.
- File permissions.
- Application sandbox access.
- Playback pipeline.
- Required GStreamer plugins or equivalent dependencies.
- Audio sink selection.
- Playback lifecycle.
- Application error handling.

Determine whether existing recordings are valid but cannot be played, or whether recording files themselves are malformed.

Preserve all existing recordings.

Do not delete or overwrite recordings.

Implement non-destructive recovery for recoverable recordings where necessary.

Verify:

- New recording.
- Stop recording.
- Save recording.
- Playback.
- Pause.
- Resume.
- Seeking.
- Playback completion.
- Existing recording playback.
- Recording persistence after application restart.
- Recording persistence after system reboot.

Verify actual recorded microphone audio is intelligible.

Do not record private conversations.

Use a short owner-approved test recording.

Fix every reproducible recording and playback defect.

---

# 6. ACTION 03 — REDESIGN RECORDER TO NUXEL DESIGN PARITY

Inspect the actual existing native applications:

- Firewall.
- Maps.
- Snekbyte.

Use these applications as the authoritative design references.

Reuse their actual shared components, stylesheets, spacing, typography, iconography and navigation patterns.

Do not invent an unrelated visual design.

Implement a polished native Recorder interface with:

- Consistent Nuxel header.
- Consistent background.
- Consistent typography.
- Consistent buttons.
- Recording duration.
- Real microphone level visualization.
- Record button.
- Pause/resume recording where supported.
- Stop button.
- Saved recordings list.
- Recording names.
- Recording dates.
- Recording durations.
- Playback controls.
- Playback progress.
- Seek control.
- Rename action.
- Delete action with confirmation.
- Meaningful empty state.
- Meaningful error state.
- Microphone permission status.

The waveform or level indicator must represent actual audio data.

Do not use fake animated microphone activity.

Ensure the application works correctly on the physical phone display.

Preserve touch-friendly controls.

Verify portrait layout, scrolling, dark theme and available light theme behavior.

Keep the application fully native.

---

# 7. ACTION 04 — UNIFY MICROPHONE AVAILABILITY ACROSS APPLICATIONS

Implement consistent native microphone availability across supported application runtimes.

Target:

- Phone.
- Recorder.
- ZapZap.
- Signal.
- Ferdium.
- Telegram.
- WhatsApp through its supported client or web runtime.
- Facebook Messenger through its supported client or web runtime.
- Native GTK applications.
- Flatpak applications.
- Supported browser and PWA applications.

Inspect the actual installed application variants.

Do not assume every application uses the same runtime.

Determine which applications use:

- Native GTK.
- Qt.
- Electron.
- Chromium.
- WebEngine.
- WebRTC.
- Flatpak.
- PWA.
- Nuxel sandboxing.

Verify the appropriate microphone access path for each runtime.

Investigate:

- PipeWire source availability.
- PulseAudio compatibility.
- Session socket access.
- Audio portal support.
- Flatpak permissions.
- Application identity.
- Native sandbox policies.
- Browser media permissions.
- Web-origin permissions.
- Electron media permission handling.
- WebRTC audio capture.
- Source selection.
- Microphone mute state.
- Application-specific permission grants.

Do not grant unrestricted device access to solve an application integration problem.

Do not globally disable browser media permission prompts.

Do not globally disable Flatpak sandboxing.

Do not allow microphone capture without the applicable application authorization.

Use the supported native permission mechanisms.

Implement the missing integration layers.

Verify actual microphone capture from each supported application type.

---

# 8. ACTION 05 — MICROPHONE PERMISSIONS AND CAPABILITIES

Integrate microphone access with the existing Nuxel permission and capability infrastructure.

Inspect:

- Existing capability definitions.
- Application registry.
- Application permission seeds.
- Native sandbox policies.
- Bridge authorization.
- Permission Settings UI.
- Persistent permission storage.
- Application identity binding.
- Existing user decisions.

Ensure the named communication applications have the appropriate microphone capability available.

Expose a clear per-application microphone toggle in Settings.

For the specifically requested applications, configure microphone access according to the owner's explicit permission choices.

Preserve existing explicit denials and revocations.

Do not grant microphone access to unrelated applications.

Distinguish between:

1. Global microphone hardware availability.
2. Per-application microphone authorization.
3. Browser or web-origin microphone authorization.
4. Actual active microphone capture.

These are separate states.

A globally enabled microphone must not mean every application is continuously recording.

Ensure:

- Permission enabled allows authorized microphone capture.
- Permission disabled blocks capture.
- Revocation is effective.
- Permission state persists.
- Application identity cannot be spoofed.
- Cross-application grants cannot be reused.
- Active microphone capture is visibly indicated.
- Applications cannot bypass the global microphone privacy control.

Test allowed and denied paths.

Verify normal-user behavior.

Do not use root execution as a substitute for application acceptance.

---

# 9. ACTION 06 — FIX MICROPHONE QUICK SETTINGS FLICKERING

The microphone toggle currently flickers between enabled and disabled.

Identify the exact cause.

Investigate:

- Competing state writers.
- Periodic polling.
- Asynchronous callbacks.
- Stale responses.
- Service reconnect behavior.
- Default initialization.
- Persisted preferences.
- UI optimistic updates.
- Audio source mute state.
- Hardware availability.
- Permission state.
- Capture activity.
- Shared Quick Settings refresh logic.

Determine whether the UI is incorrectly treating microphone inactivity as microphone disablement.

An idle microphone is not a disabled microphone.

Implement one authoritative global microphone preference.

The microphone Quick Settings tile must represent the actual global privacy preference.

It must not flicker when:

- No application is recording.
- An application starts recording.
- An application stops recording.
- PipeWire changes source state.
- Another Quick Settings tile is pressed.
- A service reconnects.
- Phone changes audio routes.

The owner's desired enabled preference must persist across normal reboot.

Restore the enabled preference when the audio infrastructure becomes ready.

Preserve any later explicit owner decision to disable the microphone.

Do not silently override an explicit privacy-off setting.

Do not automatically start recording at boot.

Verify the actual microphone remains available to authorized applications after boot.

---

# 10. ACTION 07 — VERIFY COMMUNICATION APPLICATIONS

Perform application-specific integration and acceptance.

## ZapZap / WhatsApp

Verify microphone permission, voice recording and WebRTC audio capability where supported by the actual installed client.

## Signal

Verify microphone permission, voice recording, capture stream creation and supported calling functionality.

## Ferdium

Verify microphone access through the appropriate service-specific web origins.

Ensure permissions for one service cannot silently authorize unrelated services.

## Facebook Messenger

Verify supported microphone and WebRTC behavior through the actual installed client or web runtime.

## Telegram

Verify voice-message recording, microphone selection and supported call audio functionality.

## Native GTK

Verify a representative native application can capture and play audio under normal sandbox and permission conditions.

## Flatpak

Verify a representative Flatpak application can capture and play audio through the supported sandbox and audio infrastructure.

Do not automatically send voice messages.

Do not automatically call contacts.

Use local recording previews and isolated media fixtures wherever possible.

Where an actual third-party call requires the owner, prepare the application and report the owner-test requirement.

Distinguish:

- Microphone access working.
- Voice-message recording working.
- WebRTC audio capture working.
- Application supports calling.
- Actual remote calling verified.

These are not interchangeable.

If an upstream application does not implement calling on Linux, do not fabricate support.

Resolve Nuxel-side compatibility defects and accurately document upstream limitations.

---

# 11. ACTION 08 — COMPLETE PHONE AUDIO ROUTING

Implement correct ordinary smartphone audio behavior.

## Default call route

Ordinary handheld calls must default to the physical earpiece.

Ordinary multimedia playback must continue using the appropriate multimedia output.

Do not permanently switch the entire system into telephony audio mode.

## Speakerphone

Implement a fully functional speakerphone toggle.

Complete the actual production path:

Phone speaker control
→ Radio1Bridge
→ Radio1 SetAudioRoute
→ Native call manager
→ Native audio backend
→ PipeWire/WirePlumber
→ Samsung ABOX hardware.

Reuse the existing native routing infrastructure.

The speakerphone toggle must:

- Switch from earpiece to physical loudspeaker.
- Switch back to earpiece.
- Preserve the active call.
- Preserve microphone capture.
- Preserve RTP streams.
- Preserve negotiated codec.
- Preserve call duration.
- Preserve mute state.
- Reflect the confirmed actual route.
- Display a meaningful error if switching fails.

Do not implement a cosmetic speaker icon.

Do not restart the call to change audio route.

Use reasonable output levels.

Investigate echo cancellation and noise suppression.

Do not claim these features work without evidence.

## Call teardown

After hangup, restore:

- Previous multimedia output route.
- Previous applicable volume.
- Previous audio focus.
- Ordinary application playback.
- Ordinary microphone availability.

Release all telephony-specific audio resources.

Verify cleanup after:

- Successful call.
- Failed call.
- Rejected call.
- Cancelled call.
- Remote hangup.
- Audio initialization failure.

Test repeated isolated call lifecycle transitions.

Verify Recorder playback and system sound still work afterward.

---

# 12. ACTION 09 — COMPLETE THE PHONE APPLICATION

Use the existing native Nuxel design language.

Match Firewall, Maps, Snekbyte and other polished native applications.

Implement three primary navigation tabs:

1. Recents.
2. Keypad.
3. Contacts.

Use consistent Nuxel icons and navigation styling.

## Recents tab

Integrate the actual persistent native call history.

Display:

- Contact name where available.
- Phone number.
- Incoming call.
- Outgoing call.
- Missed call.
- Rejected call.
- Failed call where applicable.
- Date.
- Time.
- Duration.

Use distinct directional and missed-call indicators.

Provide convenient owner-controlled redial.

Do not automatically redial.

Persist call history across reboot.

Do not create duplicate entries for one logical call.

## Keypad tab

Implement or verify:

- Number entry.
- Supported short codes.
- Backspace.
- Clear.
- Contact matching.
- Call button.
- Accurate call availability.
- Meaningful errors.

## Contacts tab

Integrate directly with the native Contacts application's existing data source.

Do not create a separate duplicated contact database.

Verify:

- Imported contacts.
- Existing contacts.
- Contact search.
- Contact names.
- Multiple phone numbers.
- Phone number labels.
- Contact selection.
- Owner-controlled calling.
- Contact updates reflected in Phone.

## Active-call screen

Implement or verify:

- Contact name or number.
- Call state.
- Call duration.
- Mute.
- Speakerphone.
- Keypad.
- Hold/resume where supported.
- Hangup.

Use clear active-state styling for mute and speakerphone.

## Incoming calls

Verify:

- Incoming call presentation.
- Caller identification.
- Ringtone.
- Answer.
- Reject.
- Missed-call history.
- Incoming call presentation when Phone is closed.
- Appropriate lock-screen behavior.

Use isolated fixtures for unperformed physical call scenarios.

Never display fake successful call states.

---

# 13. ACTION 10 — RESTORE MOBILE NETWORK TOP-BAR INDICATOR

The mobile networking indicator has disappeared.

Find and fix the actual regression.

Inspect:

- Top-bar implementation.
- Mobile networking state provider.
- Radio1 integration.
- NetworkManager integration where applicable.
- Native signal quality reporting.
- Icon assets.
- CSS and visibility rules.
- Event subscriptions.
- Service reconnect handling.
- State refresh logic.

Replace LTE text as the primary indicator with a cellular signal-bars icon.

Use four ascending cellular signal bars.

The number of filled bars must represent actual measured cellular signal quality.

Use available trustworthy modem measurements such as RSRP, RSRQ, RSSI or SINR where appropriate.

Select a documented, RAT-aware signal-quality mapping.

Do not fabricate signal values.

Do not derive signal quality from LTE connection speed.

Implement smoothing or hysteresis to prevent rapid visual flickering.

## Cellular indicator states

- Registered and ordinary mobile data connected: green signal bars.
- Registered with ordinary mobile data disabled: neutral signal bars, retaining actual signal quality.
- Searching: appropriate searching state.
- No service: empty or unavailable signal icon.
- No SIM: distinct no-SIM state.
- Airplane mode: appropriate airplane-mode state.
- Signal measurement unavailable: explicit unknown state.

Do not display full bars merely because LTE is connected.

Do not hide the cellular indicator merely because ordinary mobile data is disabled.

Keep network technology available in the tooltip or detailed network settings rather than using LTE text as the primary top-bar icon.

Expose appropriate details where available:

- Carrier.
- Network technology.
- Signal quality.
- Registration state.
- Mobile data state.
- IMS availability.

Ensure the icon recovers automatically after service restart and reboot.

---

# 14. ACTION 11 — IMPROVE WI-FI TOP-BAR INDICATOR

Preserve the existing Wi-Fi functionality.

Implement accurate Wi-Fi signal-quality visualization.

Use the actual connected access point signal measurement from the authoritative Wi-Fi backend.

Display the corresponding filled Wi-Fi arcs.

Do not display maximum signal strength for every connected network.

## Wi-Fi indicator states

- Successfully connected: green Wi-Fi icon with actual signal quality.
- Connecting: appropriate transitional state.
- Enabled but disconnected: neutral disconnected icon.
- Disabled: appropriate disabled state.
- Connected without verified internet: distinguish from ordinary healthy connectivity where supported.
- Unknown signal quality: explicit unknown state.

Use consistent green styling with the mobile networking indicator.

Use smoothing or hysteresis to prevent flickering around signal thresholds.

Verify actual updates when Wi-Fi signal quality changes.

Verify Wi-Fi and cellular indicators can coexist.

Do not hide cellular registration merely because Wi-Fi is the preferred internet connection.

Verify persistence after reboot.

---

# 15. ACTION 12 — SEPARATE MOBILE DATA FROM SMS AND VOLTE

This is a mandatory architectural requirement.

The mobile networking Quick Settings tile must control ordinary cellular internet data only.

It must not disable the entire modem.

It must not disable SIM registration.

It must not disable SMS.

It must not disable VoLTE.

Inspect the existing radio and data lifecycle.

Separate:

- Modem power.
- SIM readiness.
- Network registration.
- Ordinary internet data bearer.
- IMS signaling bearer.
- IMS registration.
- Voice media bearer.
- SMS-over-IMS availability.

Preserve the existing native IMS infrastructure.

Where applicable:

- Ordinary internet data uses rmnet0.
- IMS signaling uses rmnet1.
- Voice media uses the applicable negotiated IMS bearer.

Do not hardcode these interfaces as universal assumptions for future devices.

Use the authoritative device-specific bearer mapping.

## Mobile data OFF

When the owner disables mobile data:

- Ordinary cellular internet becomes unavailable.
- Ordinary cellular internet routes are removed or disabled appropriately.
- Ordinary cellular DNS and CLAT behavior are updated appropriately.
- CP remains ONLINE.
- SIM remains registered.
- IMS PDN remains available.
- IMS registration remains active.
- SMS remains available when the carrier permits it.
- VoLTE remains available when the carrier permits it.
- Active VoLTE calls are not unnecessarily interrupted.
- Wi-Fi remains unaffected.
- The cellular signal indicator remains visible.

## Mobile data ON

When the owner enables mobile data:

- Ordinary cellular internet reconnects.
- Correct routing is restored.
- DNS is restored.
- IPv4/IPv6 connectivity is restored as supported.
- CLAT/NAT64 functionality is restored where applicable.
- Existing IMS registration is preserved.
- Existing SMS and VoLTE availability are preserved.

## Airplane mode

Keep airplane mode separate from mobile data.

Airplane mode must follow its actual radio-disable semantics.

Do not confuse the mobile data tile with airplane mode or a full radio-power toggle.

## Persistence

Persist the owner's ordinary mobile data preference.

If mobile data was disabled before reboot, preserve that preference while restoring supported IMS telephony.

If mobile data was enabled before reboot, restore ordinary data connectivity.

Verify actual behavior, not merely tile appearance.

---

# 16. ACTION 13 — FIX QUICK SETTINGS GREY-TILE REGRESSION

The owner reports that approximately four bottom-row tiles temporarily become grey when interacting with other Quick Settings controls.

The fingerprint tile is specifically affected.

Investigate the actual shared Quick Settings implementation.

Inspect:

- Shared loading flags.
- Global pending-operation flags.
- Disabled-state propagation.
- Asynchronous state refresh.
- Promise rejection handling.
- D-Bus calls.
- Bridge reconnect handling.
- Capability checks.
- Permission checks.
- Event subscriptions.
- Polling intervals.
- Component remounting.
- Service-worker caching.
- State initialization.
- CSS classes.
- Timeout handling.
- Stale asynchronous responses.

Determine whether one tile operation incorrectly disables unrelated tiles.

Determine whether transient backend errors overwrite valid cached state.

Determine whether unrelated tiles share a single pending flag.

Do not merely change grey styling to hide the problem.

Fix the underlying state-management defect.

## Required Quick Settings architecture

Each tile must have independent state for:

- Actual confirmed value.
- Desired value.
- Availability.
- Pending operation.
- Error state.
- Capability support.

A pending Wi-Fi operation must not disable fingerprint, microphone or unrelated controls.

A pending mobile data operation must not disable unrelated controls.

A transient backend reconnect must not reset all tiles to false.

Stale asynchronous responses must not overwrite newer owner decisions.

Use authoritative state reconciliation.

Use bounded timeouts.

Handle errors without permanently disabling controls.

Avoid unnecessary full-panel rerenders.

Preserve the last confirmed state during transient refresh where appropriate.

Do not misrepresent unavailable hardware as enabled.

## Fingerprint tile

Inspect the actual fingerprint capability state.

Fix erroneous grey transitions caused by unrelated tile interactions.

Do not falsely mark fingerprint hardware as functional if its underlying implementation remains incomplete.

Preserve fingerprint security enforcement.

Do not bypass biometric authentication.

## Acceptance

Exercise all Quick Settings tiles individually.

Exercise multiple independent tiles in quick succession.

Verify:

- No unrelated grey transitions.
- No microphone flickering.
- No incorrect fingerprint availability changes.
- No stale state overwrites.
- No lost preferences.
- No permanent loading states.
- No unexpected service restarts.
- No audio interruption caused by unrelated controls.

Add targeted regression tests for the discovered state-management defects.

---

# 17. ACTION 14 — PERSISTENT SERVICE AND CONFIGURATION INTEGRATION

All fixes must survive reboot.

Integrate changes into the actual repository and production installation mechanism.

Do not rely on:

- Temporary `/tmp` scripts.
- Manual shell exports.
- Untracked device-only edits.
- Temporary audio mixer commands.
- Runtime-only Flatpak overrides without documented persistence.
- Temporary service modifications.
- Manual post-boot repairs.

Verify:

- Source provenance.
- Build provenance.
- Installed binary checksums.
- Running binary checksums.
- Persistent service units.
- Persistent service drop-ins.
- Persistent audio policy.
- Persistent application permissions.
- Persistent global microphone preference.
- Persistent mobile data preference.
- Persistent Recorder data.
- Persistent Contacts.
- Persistent SMS history.
- Persistent call history.
- Persistent application assets.
- Correct cache-version alignment.

Preserve the existing five production radio daemon drop-ins.

Verify proper session bus and audio service readiness.

Do not assume systemd ordering alone guarantees service readiness.

Implement bounded reconnect behavior where necessary.

Prevent service restart storms.

---

# 18. ACTION 15 — PRE-REBOOT PHYSICAL ACCEPTANCE

Before rebooting, verify the corrected production deployment.

## Audio

- System sound.
- Notification sound.
- Multimedia playback.
- Recorder capture.
- Existing recording playback.
- New recording playback.
- Physical microphone availability.
- Earpiece routing.
- Loudspeaker routing.
- Audio restoration after isolated call teardown.

## Applications

- Recorder design parity.
- Phone Recents.
- Phone Keypad.
- Phone Contacts.
- Native Contacts integration.
- Native GTK microphone access.
- Flatpak microphone access.
- Named communication application microphone permissions.

## Network

- LTE connectivity.
- Wi-Fi connectivity.
- Accurate cellular signal bars.
- Accurate Wi-Fi signal arcs.
- Green connected-state styling.
- Mobile data OFF preserves IMS.
- Mobile data ON restores ordinary cellular internet.

## Telephony

- CP ONLINE.
- SIM ready.
- Genuine IMS registration.
- SMS capability available.
- Existing SMS history intact.
- VoLTE available.
- Native call manager idle.
- Phone normal-user authorization.

## Quick Settings

- Microphone preference stable.
- Fingerprint tile truthful.
- Independent tile state.
- No unrelated grey transitions.
- No flickering.
- No stuck loading states.

Fix every reproducible defect before proceeding.

---

# 19. ACTION 16 — GUARDED NORMAL REBOOT

Perform one guarded normal reboot after completing the pre-reboot acceptance checks.

Use established recovery arrangements.

Preserve verified rollback artifacts.

Record the current boot ID.

Perform a normal system reboot.

No flashing.

If the device enters TWRP unexpectedly, treat this as a failed normal boot.

Verify:

- Device actually disconnected and returned.
- Boot ID changed.
- Normal Nuxel boot.
- ZeroTier management recovery.
- USB management recovery where available.
- Current-boot service logs.
- No unexpected service failures.
- No service restart storms.

Do not accept historical logs as evidence of current-boot recovery.

---

# 20. ACTION 17 — POST-REBOOT COMPLETE ACCEPTANCE

After reboot, verify all functionality again.

## System audio

Verify actual physical sound output.

Verify ordinary multimedia playback.

Verify Recorder can record and play back.

Verify existing recordings remain available.

Verify microphone preference remains enabled as requested.

Verify authorized applications retain their microphone permissions.

Verify no unexpected microphone capture begins at boot.

## Networking

Verify:

- CP ONLINE.
- SIM readiness.
- LTE registration.
- Ordinary cellular internet according to the saved preference.
- IPv4/IPv6 connectivity as supported.
- Wi-Fi connectivity.
- Correct green connected-state indicators.
- Actual signal quality visualization.
- Cellular icon remains visible with mobile data disabled.

## SMS and VoLTE

Verify:

- IMS PDN.
- P-CSCF availability.
- Genuine IMS registration.
- Existing SMS capability.
- Existing SMS history.
- Radio1.
- Radio1Bridge.
- VoLTE availability.
- Native Phone application.
- Call manager idle.

Do not claim physical SMS transmission acceptance based solely on database persistence.

Do not send a physical SMS without a separately authorized destination and message.

If a new physical SMS test is required, prepare it for owner confirmation.

## Quick Settings

Verify:

- Mobile data toggle.
- Wi-Fi toggle.
- Microphone toggle.
- Fingerprint tile state.
- Independent bottom-row tile behavior.
- No flickering.
- No unrelated grey transitions.

Repeat the mobile data OFF/ON acceptance test.

Confirm IMS and supported telephony remain available throughout.

Fix reproducible regressions.

---

# 21. ACTION 18 — FINAL VISIBLE 1200 VOLTE CALL

This is the final physical demonstration.

The owner wants to see the call happen on the actual Nuxel screen.

Do not originate this call invisibly through a background CLI or D-Bus command.

Verify the voicemail destination 1200 is correct for the installed subscription.

Verify genuine IMS registration and VoLTE availability.

Verify the call manager is idle.

Prepare bounded diagnostic collection.

Open the actual native Phone application in the normal graphical session.

Navigate to the Keypad tab.

Enter 1200 visibly.

Present the prepared call to the owner.

The owner must confirm the actual Call action.

Use the real production GUI call path.

The owner must see:

- Number entered.
- Call initiation.
- Dialing state.
- Connecting state.
- Actual active-call state.
- Call duration.
- Mute button.
- Speakerphone button.
- Keypad button.
- Hangup button.

Verify actual carrier signaling.

Verify negotiated SDP.

Verify actual codec selection.

Verify RTP reception and transmission where applicable.

Verify decoded audio reaches the physical playback backend.

Verify actual audible voicemail greeting with owner confirmation.

Test earpiece audio.

Test the speakerphone toggle with the owner.

Verify actual loudspeaker output.

Switch back to earpiece.

Verify the active call survives route changes.

End the call normally.

Verify:

- Call returns to IDLE.
- Media resources are released.
- Telephony audio resources are released.
- Ordinary multimedia sound is restored.
- Recorder still plays recordings.
- Microphone remains available to authorized applications.
- IMS remains registered.
- LTE remains available according to the owner's data preference.
- Call appears accurately in Recents.
- No duplicate call history entries.

Do not access private voicemail messages.

Do not automatically redial.

If a reproducible defect occurs, diagnose it, fix it, test the correction and prepare the next owner-confirmed attempt.

Do not claim remote bidirectional conversational audio has passed based solely on voicemail.

---

# 22. ACTION 19 — PREPARE REAL PERSON-TO-PERSON TELEPHONY

Prepare the device for the owner's subsequent call to a consenting contact.

The owner will manually initiate the call.

Prepare diagnostics for:

- Outgoing call establishment.
- Remote ringing.
- Remote answer.
- Bidirectional audio.
- Earpiece routing.
- Speakerphone routing.
- Microphone mute.
- Call teardown.
- Incoming call handling.

Do not originate calls to contacts yourself.

Do not record conversations.

Keep a separate functioning phone available.

Emergency calling remains unsupported.

---

# 23. MANDATORY FIX-AND-CONTINUE CONTRACT

For every reproducible engineering failure within scope:

1. Identify the failing component.
2. Collect relevant evidence.
3. Establish the root cause.
4. Implement the correction.
5. Add regression coverage.
6. Build.
7. Test.
8. Deploy.
9. Verify.
10. Continue.

Do not stop merely because:

- Audio playback fails.
- Recorder playback fails.
- A microphone permission is missing.
- An application runtime requires integration.
- A PipeWire stream fails.
- Speakerphone routing fails.
- A Quick Settings tile flickers.
- A network indicator disappears.
- A signal measurement is unavailable.
- A compiler error occurs.
- A dependency is missing.
- A service ordering defect exists.
- A reboot reveals a regression.
- The first owner-confirmed voicemail test fails.

Do not repeatedly perform identical unsuccessful operations.

Do not fabricate hardware capabilities.

Do not weaken security boundaries.

Do not spend the entire execution repeating completed telephony architecture work.

Complete every independent workstream before reporting an external blocker.

Maintain an exact resumable checkpoint.

---

# 24. FINAL ACCEPTANCE GATES

Report every gate independently.

SYSTEM_AUDIO_PLAYBACK = PASS / FAIL

NOTIFICATION_AUDIO = PASS / FAIL

MULTIMEDIA_AUDIO = PASS / FAIL

RECORDER_CAPTURE = PASS / FAIL

RECORDER_EXISTING_PLAYBACK = PASS / FAIL

RECORDER_NEW_PLAYBACK = PASS / FAIL

RECORDER_DESIGN_PARITY = PASS / FAIL

RECORDER_PERSISTENCE = PASS / FAIL

GLOBAL_MICROPHONE_STATE = PASS / FAIL

MICROPHONE_BOOT_PERSISTENCE = PASS / FAIL

MICROPHONE_TOGGLE_STABILITY = PASS / FAIL

MICROPHONE_PERMISSION_ENFORCEMENT = PASS / FAIL

NATIVE_GTK_MICROPHONE = PASS / FAIL

FLATPAK_MICROPHONE = PASS / FAIL

ZAPZAP_MICROPHONE = PASS / FAIL / UPSTREAM_BLOCKED

SIGNAL_MICROPHONE = PASS / FAIL / UPSTREAM_BLOCKED

FERDIUM_MICROPHONE = PASS / FAIL / UPSTREAM_BLOCKED

WHATSAPP_MICROPHONE = PASS / FAIL / UPSTREAM_BLOCKED

MESSENGER_MICROPHONE = PASS / FAIL / UPSTREAM_BLOCKED

TELEGRAM_MICROPHONE = PASS / FAIL / UPSTREAM_BLOCKED

THIRD_PARTY_CALLING = OWNER_TEST_PENDING / PASS / FAIL / UPSTREAM_BLOCKED

PHONE_EARPIECE = PASS / FAIL

PHONE_SPEAKERPHONE = PASS / FAIL

PHONE_AUDIO_ROUTE_SWITCHING = PASS / FAIL

PHONE_MICROPHONE = PASS / FAIL

PHONE_MUTE = PASS / FAIL

POST_CALL_AUDIO_RESTORATION = PASS / FAIL

PHONE_RECENTS_TAB = PASS / FAIL

PHONE_KEYPAD_TAB = PASS / FAIL

PHONE_CONTACTS_TAB = PASS / FAIL

PHONE_CONTACTS_SHARED_DATA = PASS / FAIL

CALL_HISTORY_PERSISTENCE = PASS / FAIL

CELLULAR_TOPBAR_ICON = PASS / FAIL

CELLULAR_REAL_SIGNAL_BARS = PASS / FAIL

CELLULAR_CONNECTED_GREEN = PASS / FAIL

WIFI_REAL_SIGNAL_ARCS = PASS / FAIL

WIFI_CONNECTED_GREEN = PASS / FAIL

MOBILE_DATA_TOGGLE = PASS / FAIL

MOBILE_DATA_OFF_PRESERVES_IMS = PASS / FAIL

MOBILE_DATA_OFF_PRESERVES_SMS_READINESS = PASS / FAIL

MOBILE_DATA_OFF_PRESERVES_VOLTE_READINESS = PASS / FAIL

MOBILE_DATA_PREFERENCE_PERSISTENCE = PASS / FAIL

QUICK_SETTINGS_INDEPENDENT_TILE_STATE = PASS / FAIL

QUICK_SETTINGS_GREY_TILE_REGRESSION = FIXED / FAIL

FINGERPRINT_TILE_STATE_ACCURACY = PASS / FAIL

LTE_POST_REBOOT = PASS / FAIL

SMS_POST_REBOOT_READINESS = PASS / FAIL

SMS_PHYSICAL_SUBMISSION = OWNER_TEST_PENDING / PASS / FAIL

IMS_POST_REBOOT = PASS / FAIL

VOLTE_POST_REBOOT_READINESS = PASS / FAIL

NORMAL_REBOOT = PASS / FAIL

VISIBLE_GUI_VOICEMAIL_TEST = PASS / FAIL / OWNER_TEST_PENDING

VOICEMAIL_CALL_ESTABLISHED = PASS / FAIL / OWNER_TEST_PENDING

VOICEMAIL_AUDIO_AUDIBLE = OWNER_CONFIRMED / OWNER_TEST_PENDING / FAIL

VOICEMAIL_SPEAKERPHONE = OWNER_CONFIRMED / OWNER_TEST_PENDING / FAIL

VOICEMAIL_CALL_TEARDOWN = PASS / FAIL

EMERGENCY_CALLS_PLACED = ZERO

UNAUTHORIZED_CALLS_PLACED = ZERO

READY_FOR_PERSON_TO_PERSON_TEST = TRUE / FALSE

BIDIRECTIONAL_CONVERSATIONAL_AUDIO = OWNER_TEST_PENDING / PASS / FAIL

PHYSICAL_INCOMING_VOLTE = OWNER_TEST_PENDING / PASS / FAIL

FINAL_POLISH_ACCEPTANCE = PASS / FAIL / OWNER_TEST_PENDING

Do not mark unperformed tests as PASS.

---

# 25. FINAL REPORTING

Create:

`./nuxel-audio-telephony-final-polish.md`

Update:

`./volte-implementation.md`

`./volte-owner-test.md`

Relevant audio, permission, network and Quick Settings documentation.

Record:

- Exact original defects.
- Actual root causes.
- Changed source files.
- Implemented corrections.
- Recorder design changes.
- Audio routing architecture.
- Application microphone permission architecture.
- Application-specific compatibility results.
- Phone design changes.
- Cellular signal mapping.
- Wi-Fi signal mapping.
- Mobile data and IMS lifecycle separation.
- Quick Settings state-management corrections.
- Build provenance.
- Deployment provenance.
- Pre-reboot results.
- Post-reboot results.
- Visible voicemail test results.
- Owner-confirmed audio evidence.
- Remaining limitations.
- Rollback instructions.

Commit completed changes locally.

Do not push, merge or release without separate authorization.

---

# 26. TERMINATION CONTRACT

Do not terminate after merely fixing system sound.

Do not terminate after merely adding microphone permissions.

Do not terminate after merely redesigning Recorder.

Do not terminate after merely adding Phone tabs.

Do not terminate after merely adding a speaker icon.

Do not terminate after merely changing network icon colors.

Do not terminate after merely hiding grey Quick Settings tiles.

Do not terminate before persistent integration and reboot acceptance.

Continue until:

A. All independently verifiable final-polish gates pass and the final visible voicemail test is ready for owner confirmation or has been completed.

B. A genuine external blocker or required owner participation prevents further progress after all independent work has been completed.

C. The authorized execution budget is exhausted with a precise resumable checkpoint.

---

# EXECUTE NOW

Restore system-wide sound.

Restore Recorder playback.

Redesign Recorder in native Nuxel style.

Fix microphone integration.

Fix microphone permission persistence.

Fix microphone Quick Settings flickering.

Make communication applications microphone-ready.

Complete native Phone.

Add Recents.

Add Contacts.

Complete real speakerphone routing.

Restore ordinary earpiece behavior.

Restore cellular signal bars.

Implement accurate Wi-Fi signal arcs.

Make healthy connected indicators green.

Separate ordinary mobile data from IMS telephony.

Preserve SMS and VoLTE when mobile data is disabled.

Fix unrelated grey Quick Settings tiles.

Make everything persistent.

Perform the guarded normal reboot.

Verify LTE.

Verify SMS readiness.

Verify genuine IMS registration.

Verify VoLTE readiness.

Prepare the final visible 1200 call through the actual native Phone GUI.

Let the owner see and hear the result.

No fake success.

No cosmetic functionality.

No temporary fixes.

No Android runtime dependencies.

No emergency calls.

No unauthorized calls.

NUXEL — FINAL DAILY-DRIVER POLISH OR DIE 4 REAL.

ZERO ANDROID. PURE. IMMUTABLE.

POW POW + RING RING.

WONQED4REAL.

BEGIN EXECUTION IMMEDIATELY.
