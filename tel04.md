# NUXEL — VOLTE OR DIE 4 REAL
## FIRST PHYSICAL OUTGOING CALL — VOICEMAIL — SPEAKERPHONE — FINAL TELEPHONY ENDGAME
### ZERO ANDROID. PURE. IMMUTABLE.
### FROM POW POW TO RING RING.
### WONQED4REAL.

EXECUTE IMMEDIATELY.

This is an action-only physical telephony acceptance and defect-resolution mission.

The native VoLTE implementation already exists.

The production implementation is deployed.

Genuine IMS registration works.

Natural registration renewal works.

Physical full-duplex audio has been demonstrated.

The native Phone application exists.

The previous execution reported:

`READY_FOR_OWNER_TEST_CALL = TRUE`

Now establish the first actual physical outgoing VoLTE call, validate received audio, complete speakerphone integration and prepare the device for a real bidirectional call with the owner’s father.

Do not produce another roadmap.

Do not rebuild the entire architecture.

Do not merely perform another host-only verification exercise.

IMPLEMENT. CALL. OBSERVE. DIAGNOSE. FIX. BUILD. VERIFY.

---

## 1. CURRENT IMPLEMENTATION BASELINE

Current deployed source:

`131d410d`

Current running binary SHA prefix:

`153a49036d1a`

Actual device build directory:

`/root/nuxel-build`

The directory `/root/nuxel-endgame` contains stale leftovers and must not be treated as canonical.

Staged D-REG-4 registration hardening:

- Fix commit: `a8037062`
- Reports commit: `fc069ae0`
- Staged binary SHA prefix: `72547110`

The staged fix passed host, sanitizer and native AArch64 tests but has not been deployed.

Previous verified results:

- CP ONLINE.
- LTE operational.
- IMS PDN operational.
- Four ESP security associations.
- Genuine native IMS registration.
- Two successful natural IMS refresh cycles.
- GetVoiceStatus: registered / volte=available / calls=idle.
- Native SIP dialog engine operational.
- SDP negotiation implemented.
- AMR-NB and AMR-WB implemented.
- RTP/RTCP implemented.
- Physical PipeWire/Pulse full-duplex audio demonstrated.
- Native Phone application deployed.
- Native Contacts integration deployed.
- Radio1 and Radio1Bridge operational.
- Three previous successful normal reboots.

Read the existing reports:

- `./volte-final-endgame.md`
- `./volte-physical-endgame.md`
- `./volte-implementation.md`
- `./volte-owner-test.md`
- Relevant evidence and checkpoint ledgers.

Matching Samsung firmware artifacts:

`./packs`

Physical device management:

ZeroTier `10.11.12.99`

Use the established authorized SSH configuration.

---

## 2. ABSOLUTE SAFETY AND CALL AUTHORIZATION

NEVER PLACE AN EMERGENCY CALL.

Never call 112, 911, 999 or any other emergency service number.

Never transmit emergency SIP requests or emergency registration requests to the physical carrier network.

Emergency-call rejection tests must remain completely isolated offline.

The owner has explicitly authorized an outgoing voicemail test to:

`1200`

Before dialing, verify that 1200 is the correct ordinary voicemail service number for the currently installed SIM and subscription.

Do not assume every carrier uses the same voicemail number.

If the number cannot be verified, request confirmation before dialing.

No other physical destination is authorized for automated calling.

Do not call the owner's father yourself.

Do not call the owner's girlfriend yourself.

Do not call arbitrary contacts.

Do not automatically answer incoming calls.

Do not automatically redial.

Do not enter voicemail PINs, change voicemail settings, delete messages or retrieve private voicemail content.

Terminate the voicemail test after sufficient call establishment and greeting-audio evidence has been obtained.

Use bounded call duration and ensure reliable teardown.

Additional voicemail attempts require an evidence-supported correction and must remain within a small, explicitly bounded test budget.

Do not send physical SMS messages.

No BOOT flashing.

No DTB or DTBO modifications.

No modem firmware flashing.

No protected NV/EFS modifications.

No speculative hardware register writes.

No carrier authentication or provisioning bypass.

No identity spoofing.

No weakening of application authorization.

No Android runtime dependencies.

Preserve existing databases and verified rollback artifacts.

Respect the authorized execution budget.

---

## 3. ACTION 01 — IMMEDIATE LIVE READINESS CHECK

Connect to the physical device.

Perform a targeted live check:

- CP ONLINE.
- LTE connectivity.
- IMS PDN.
- P-CSCF routing.
- Genuine IMS registration.
- Current registration expiry.
- Current refresh deadline.
- Voice capability availability.
- Radio1 availability.
- Radio1Bridge availability.
- Call manager idle.
- Production audio backend available.
- Running binary provenance.

Verify:

`GetImsStatus = registered`

`GetVoiceStatus = volte=available`

Verify these through the actual normal-user authorization path.

Do not unnecessarily restart healthy services.

Do not deploy D-REG-4 merely because it exists.

If the currently deployed implementation is healthy, proceed immediately to the first physical outgoing test.

If registration has failed, diagnose and correct the actual failure using the existing registration evidence.

---

## 4. ACTION 02 — ARM FIRST-CALL DIAGNOSTICS

Before originating the authorized voicemail call, prepare bounded diagnostic collection.

Capture:

- Call manager transitions.
- SIP INVITE transaction state.
- Actual SIP response codes.
- Provisional responses.
- SDP offer/answer result.
- Negotiated codec.
- Media direction.
- RTP socket lifecycle.
- IMS media routing.
- Dedicated bearer notifications.
- QoS indications.
- RTP TX packet counters.
- RTP RX packet counters.
- RTCP counters.
- Decoded audio frame counters.
- Audio playback state.
- Audio capture state.
- Audio underruns.
- Call termination reason.
- Resource cleanup.

Do not record private audio.

Do not log authentication secrets.

Do not unnecessarily expose subscriber identities.

Ensure diagnostics cannot originate calls themselves.

Do not spend excessive time preparing diagnostics.

Proceed to the authorized physical call immediately after readiness and number verification.

---

## 5. ACTION 03 — FIRST PHYSICAL OUTGOING VOLTE CALL

### TARGET: 1200 — VERIFIED VOICEMAIL SERVICE

Use the actual production native call path.

Prefer the native Phone application through the normal graphical session.

If necessary, use its authorized production Radio1Bridge path under the correct application identity.

Do not bypass application permissions.

Do not manually construct an unrelated SIP INVITE.

The test must exercise the real deployed native call manager.

Originate one authorized outgoing call to 1200.

Observe the actual call lifecycle:

- IDLE.
- DIALING.
- PROCEEDING.
- RINGING or EARLY_MEDIA, where applicable.
- CONNECTING.
- ACTIVE.
- DISCONNECTING.
- ENDED.

Verify actual carrier signaling.

Verify that an INVITE is transmitted through the established native IMS transport.

Verify provisional and final responses.

Handle 100rel/PRACK where required.

Verify SDP negotiation.

Verify ACK handling.

Verify actual AMR codec selection.

Verify actual RTP reception.

Verify decoded audio reaches the production playback backend.

Verify that the physical device produces audible voicemail greeting audio, with owner confirmation where available.

Do not infer audible sound solely from packet counters.

Do not treat voicemail answering as proof of two-way conversational audio.

Terminate the call normally using the production call manager.

Verify BYE handling where applicable.

Verify the call returns to IDLE.

Verify media sockets are released.

Verify audio resources are released.

Verify ordinary audio routing is restored.

Verify IMS registration remains healthy.

---

## 6. ACTION 04 — FIX EVERY REPRODUCIBLE FIRST-CALL DEFECT

If the voicemail call fails, do not merely report the failure.

Determine the actual failing layer.

### Signaling failures

Investigate:

- INVITE construction.
- Destination normalization.
- Short-code handling.
- IMS routing.
- Service-Route handling.
- SIP dialog identifiers.
- Transaction correlation.
- Authentication challenges.
- Provisional responses.
- PRACK.
- SDP negotiation.
- Final response handling.
- ACK.
- Carrier rejection reasons.

Preserve genuine IMS registration.

Do not bypass carrier restrictions.

### Media failures

Investigate:

- Negotiated SDP media address.
- Negotiated media port.
- AMR-NB/WB selection.
- RFC 4867 packetization.
- RTP payload type.
- RTP socket binding.
- IMS source routing.
- Media direction.
- Dedicated bearer behavior.
- RTP reception.
- RTP decoding.
- Jitter buffering.
- RTCP.

### Audio failures

Investigate:

- Production PipeWire/Pulse backend.
- Actual playback stream creation.
- Correct sink selection.
- Earpiece routing.
- Speaker routing.
- Audio sample format.
- Audio sample rate.
- Buffer continuity.
- Audio focus.
- Decoder-to-playback integration.
- Session ownership.
- Resource cleanup.

### Application failures

Investigate:

- Phone application authorization.
- Radio1Bridge connectivity.
- Call button wiring.
- Short-code number handling.
- Call state updates.
- Call duration.
- Hangup behavior.
- Error presentation.
- Stale application state.

For every reproducible defect:

1. Establish the actual root cause.
2. Implement the correction.
3. Add a regression test.
4. Build.
5. Test.
6. Deploy the validated correction when necessary.
7. Verify.
8. Continue.

Do not repeatedly place identical unsuccessful calls.

Respect carrier retry restrictions.

If further live testing is needed after the bounded authorized attempts, prepare the next test and request owner participation.

---

## 7. ACTION 05 — IMPLEMENT REAL SPEAKERPHONE SUPPORT

The Phone application must have a fully functional speakerphone option.

Do not merely add a decorative button.

Implement the complete production path:

Phone speaker button
→ Radio1Bridge
→ Radio1 SetAudioRoute
→ Native call manager
→ Production audio backend
→ PipeWire/WirePlumber routing
→ Samsung ABOX hardware.

Inspect the existing `SetAudioRoute` implementation.

Inspect the existing Phone application controls.

Reuse the current native audio routing infrastructure.

Do not replace working audio infrastructure unnecessarily.

Support at minimum:

- Earpiece.
- Loudspeaker.

Support wired headphones and Bluetooth call audio only if the underlying implementation is genuinely functional.

Do not advertise unsupported routes.

### Required speakerphone behavior

- Default ordinary calls to the earpiece.
- Allow switching to loudspeaker during a call.
- Allow switching back to the earpiece.
- Preserve microphone capture during route changes.
- Preserve RTP transmission and reception.
- Preserve the active SIP dialog.
- Preserve negotiated codec state.
- Preserve call duration.
- Preserve mute state.
- Do not restart the call.
- Do not introduce unnecessary media interruption.
- Do not introduce persistent audio feedback.
- Restore the appropriate pre-call audio configuration after hangup.

Use reasonable audio levels.

Investigate appropriate echo cancellation for loudspeaker operation.

Do not claim echo cancellation is working without evidence.

### Phone application design

Add or complete the native speakerphone control in the active-call interface.

The active-call screen should provide:

- Mute.
- Speaker.
- Keypad.
- Hold, where supported.
- Hangup.

The speaker button must:

- Use an appropriate speaker icon.
- Clearly indicate its active state.
- Reflect the actual confirmed audio route.
- Update when the audio route changes externally.
- Display meaningful failure feedback.
- Never indicate loudspeaker activation when routing failed.

Preserve the established native Nuxel design language.

Do not introduce Android UI dependencies.

### Physical verification

Verify actual audio output through both:

- Physical earpiece.
- Physical loudspeaker.

Use isolated local audio fixtures before additional carrier testing.

Verify switching routes during an active isolated call.

During an authorized voicemail test, verify route switching where practical.

If physical audibility requires the owner, explicitly distinguish measured stream activity from owner-confirmed sound.

Fix every reproducible routing defect.

---

## 8. ACTION 06 — COMPLETE THE NATIVE PHONE APPLICATION

The owner must be able to perform subsequent real calls through the actual native Phone application.

Verify the normal unprivileged graphical session.

Verify:

- Phone opens Phone.
- Messages opens Messages.
- Contacts opens Contacts.
- Correct desktop entries.
- Correct executable paths.
- Correct application identities.
- Correct Wayland surface identities.
- Correct launcher mappings.
- Correct permissions.
- Correct Radio1Bridge connection.
- Accurate VoLTE availability.
- No unauthorized error.
- No stale navigation cache.

Verify the actual production Phone application supports:

- Dial pad.
- Ordinary phone numbers.
- Supported short-code numbers.
- Number entry.
- Backspace.
- Clear.
- Contact search.
- Imported Contacts.
- Multiple contact numbers.
- Call button.
- Outgoing call screen.
- Dialing state.
- Ringing state.
- Connecting state.
- Active call state.
- Failed call state.
- Cancel.
- Hangup.
- Incoming call screen.
- Caller identification.
- Answer.
- Reject.
- Ringtone.
- Call duration.
- Microphone mute.
- Functional speakerphone toggle.
- DTMF keypad.
- Hold and resume where supported.
- Recent calls.
- Missed calls.
- Persistent call history.

Verify that the voicemail test appears accurately in call history.

Verify that the application never invents a successful call state.

Verify that an unsuccessful call displays a meaningful error.

Verify that incoming calls can be presented when Phone is closed.

Verify appropriate lock-screen behavior.

Use isolated fixtures for incoming call testing until the owner performs the actual physical incoming call test.

---

## 9. ACTION 07 — VERIFY THE PRODUCTION VOICE BEARER

Use the authorized voicemail call evidence to investigate actual carrier media behavior.

Verify where observable:

- IMS signaling bearer.
- Network-initiated dedicated voice bearer.
- QCI 1 media.
- QCI 5 signaling.
- Traffic flow templates.
- Bearer activation.
- Bearer modification.
- Bearer release.
- QoS notifications.
- IMS media routing.

Do not assume a dedicated voice bearer must exist before INVITE.

Do not fabricate bearer activation.

Do not force protected modem configuration.

Do not assume the call has verified every bearer requirement merely because audio was received.

Implement missing evidence-supported event handling.

Preserve ordinary LTE connectivity.

---

## 10. ACTION 08 — HANDLE D-REG-4 WITHOUT DESTABILIZING TELEPHONY

The D-REG-4 registration hardening fix is built and tested but not deployed.

Preserve the staged correction.

Do not assume D-REG-4 caused the earlier SIP 480 responses.

If the current deployed implementation remains healthy during the voicemail test, do not interrupt it unnecessarily.

If registration fails due to the reproduced stale authentication challenge race, prepare a controlled deployment of the validated correction.

If another necessary radio daemon deployment is required, evaluate including the validated D-REG-4 correction in the same controlled maintenance operation.

Verify source integration.

Verify build provenance.

Verify rollback.

Verify genuine IMS registration after deployment.

Verify natural refresh behavior.

Do not repeatedly restart the radio daemon.

---

## 11. ACTION 09 — PREPARE THE REAL BIDIRECTIONAL CALL

Once outgoing voicemail calling is working, prepare the device for the owner’s first ordinary person-to-person call.

The owner will contact his father separately and confirm that he is available.

The agent must not originate this call.

The owner will manually:

1. Open Phone.
2. Select his father's contact.
3. Press Call.
4. Verify that the remote phone rings.
5. Verify that the recipient answers.
6. Verify that the owner hears the recipient.
7. Verify that the recipient hears the owner.
8. Enable speakerphone.
9. Verify two-way audio on speakerphone.
10. Disable speakerphone.
11. Verify earpiece audio is restored.
12. Test mute.
13. Hang up.

Prepare bounded diagnostics for this test.

Do not record the conversation.

Then prepare a separate owner-controlled incoming call test.

Verify:

- Incoming call presentation.
- Caller identification.
- Ringtone.
- Answer.
- Bidirectional audio.
- Speakerphone.
- Hangup.
- Call history.
- No stale active call.
- No stale ringtone.

Keep a separate functioning phone available.

Emergency calling remains unsupported.

---

## 12. ACTION 10 — PRESERVE ALL EXISTING FUNCTIONALITY

Verify that all corrections preserve:

- CP ONLINE.
- LTE internet.
- Genuine IMS registration.
- Natural registration renewal.
- Existing SMS functionality.
- Existing SMS history.
- Imported SMS.
- Imported Contacts.
- Messages.
- Contacts.
- Phone.
- Native microphone.
- Native playback.
- Hotspot.
- USB tethering.
- USB management.
- ZeroTier management.
- Notification deduplication.
- Persistent service configuration.
- Existing application authorization.

Do not send additional physical SMS messages.

Do not confuse database persistence with physical SMS transmission acceptance.

Run targeted regression tests for changed components.

Verify actual process exit statuses.

Do not weaken assertions.

Run sanitizer tests where relevant.

Verify actual installed and running binary checksums.

Perform a guarded normal reboot only when justified.

No flashing.

Do not unnecessarily interrupt a healthy IMS registration.

---

## 13. MANDATORY FIX-AND-CONTINUE CONTRACT

Routine reversible engineering decisions within the authorized scope do not require additional owner approval.

Do not stop because:

- The first INVITE fails.
- The first SDP negotiation fails.
- RTP is not received.
- Audio is not audible.
- Audio routing fails.
- The speaker button does not work.
- A compiler error occurs.
- A dependency is missing.
- A permission defect exists.
- A call state is incorrect.
- Hangup fails.
- A reproducible implementation defect exists.

Resolve every reproducible local defect within the authorized scope.

Do not merely document solvable defects.

Do not repeat completed architecture work.

Do not repeatedly perform identical unsuccessful carrier operations.

Do not exceed the authorized call or execution budget.

Do not bypass external restrictions.

Maintain an exact resumable checkpoint.

Where actual human listening or remote conversation is required, prepare the device and hand control to the owner.

---

## 14. FINAL ACCEPTANCE GATES

Report:

```text
LIVE_PRODUCTION_PROVENANCE = PASS / FAIL

IMS_REGISTRATION_PHYSICAL = PASS / FAIL

IMS_NATURAL_REFRESH = PASS / FAIL

IMS_VOICE_CAPABILITY_PHYSICAL = PASS / FAIL

D_REG_4_FIX = DEVICE_TESTED / DEPLOYED

VOICEMAIL_NUMBER_VERIFIED = TRUE / FALSE

FIRST_PHYSICAL_INVITE = PASS / FAIL / NOT_ATTEMPTED

VOICEMAIL_CALL_ESTABLISHED = PASS / FAIL / NOT_ATTEMPTED

VOICEMAIL_SDP_NEGOTIATION = PASS / FAIL

NEGOTIATED_CODEC = ACTUAL_CODEC / UNKNOWN

PHYSICAL_RTP_TX = PASS / FAIL / NOT_TESTED

PHYSICAL_RTP_RX = PASS / FAIL / NOT_TESTED

PHYSICAL_AUDIO_DECODE = PASS / FAIL

PHYSICAL_AUDIO_PLAYBACK_STREAM = PASS / FAIL

VOICEMAIL_AUDIO_AUDIBLE = OWNER_CONFIRMED / OWNER_TEST_PENDING / FAIL

VOICEMAIL_CALL_TEARDOWN = PASS / FAIL

EARPIECE_ROUTING = PASS / FAIL

SPEAKERPHONE_IMPLEMENTATION = PASS / FAIL

SPEAKERPHONE_PHYSICAL_ROUTING = PASS / FAIL / OWNER_TEST_PENDING

SPEAKERPHONE_UI = PASS / FAIL

LIVE_AUDIO_ROUTE_SWITCHING = PASS / FAIL / OWNER_TEST_PENDING

MICROPHONE_MUTE = PASS / FAIL

VOICE_BEARER_INTEGRATION = PASS / FAIL / OWNER_TEST_PENDING

PHONE_APPLICATION_PHYSICAL = PASS / FAIL

CONTACTS_INTEGRATION = PASS / FAIL

CALL_HISTORY = PASS / FAIL

LTE_REGRESSION = PASS / FAIL

SMS_REGRESSION = PASS / FAIL / PHYSICAL_SUBMISSION_NOT_TESTED

EMERGENCY_CALLS_PLACED = ZERO

UNAUTHORIZED_CALLS_PLACED = ZERO

READY_FOR_OWNER_TEST_CALL = TRUE / FALSE

READY_FOR_FATHER_TEST_CALL = TRUE / FALSE

OUTGOING_PERSON_TO_PERSON_VOLTE = OWNER_TEST_PENDING / PASS / FAIL

INCOMING_VOLTE_PHYSICAL = OWNER_TEST_PENDING / PASS / FAIL

BIDIRECTIONAL_CONVERSATIONAL_AUDIO = OWNER_TEST_PENDING / PASS / FAIL

PHYSICAL_VOLTE_ACCEPTANCE = OWNER_TEST_PENDING / PASS / FAIL
```

Do not mark unperformed physical tests as PASS.

Do not confuse voicemail reception with complete bidirectional telephony acceptance.

---

## 15. REPORTING

Create:

`./volte-voicemail-endgame.md`

Update:

`./volte-first-call-acceptance.md`

`./volte-implementation.md`

`./volte-owner-test.md`

Record:

- Actual running implementation provenance.
- Actual voicemail number verification.
- Number of authorized physical call attempts.
- Actual carrier signaling results.
- Actual negotiated codec.
- Actual RTP counters.
- Actual audio playback evidence.
- Owner-confirmed audibility, if available.
- Actual voice bearer findings.
- Speakerphone implementation changes.
- Physical audio routing results.
- Phone application acceptance.
- Reproduced defects.
- Implemented corrections.
- Regression results.
- Remaining limitations.
- Rollback instructions.
- Exact procedure for the owner's call to his father.

Commit completed corrections locally.

Do not push, merge or release without separate authorization.

---

## 16. TERMINATION CONTRACT

Do not terminate after another generic readiness audit.

Do not terminate merely because IMS registration works.

Do not terminate merely because an INVITE was transmitted.

Do not terminate merely because RTP packets were received.

Do not terminate merely because a speaker icon was added.

Continue until:

A. The authorized voicemail test has established actual outgoing VoLTE, received media has been validated, speakerphone integration is complete and the Phone application is ready for the owner's real person-to-person test.

B. A genuine external blocker, required human confirmation or safety authorization prevents further progress.

C. The authorized execution or call budget is exhausted, with an exact resumable checkpoint.

---

# EXECUTE NOW

Verify live registration.

Verify the authorized voicemail destination.

Arm diagnostics.

Call 1200 through the production native VoLTE stack.

Observe actual carrier signaling.

Establish actual media reception.

Validate audio playback.

Fix every reproducible defect.

Implement real speakerphone functionality.

Verify earpiece and loudspeaker routing.

Complete the native Phone application.

Preserve LTE and SMS.

Prepare the device for the owner's real call to his father.

No fake success.

No cosmetic speakerphone.

No fake registration.

No fake call states.

No Android runtime dependencies.

No emergency calls.

No unauthorized calls.

NUXEL — VOLTE OR DIE 4 REAL.

ZERO ANDROID. PURE. IMMUTABLE.

POW POW → RING RING.

WONQED4REAL.

BEGIN PHYSICAL CALL ACCEPTANCE IMMEDIATELY.
