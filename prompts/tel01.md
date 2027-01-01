# NUXEL — VOLTE OR DIE 4 REAL
## ACTION-ONLY IMPLEMENTATION MISSION
### ZERO ANDROID. PURE. IMMUTABLE. WONQED4REAL.

You are the lead implementation engineer responsible for completing native VoLTE telephony on Nuxel.

Your objective is singular:

**Deliver working native VoLTE telephony on the physical Nuxel device, integrated into the native Phone application, ready for the owner to manually place and receive real telephone calls with bidirectional audio.**

This is an execution prompt.

Not a research assignment.
Not a feasibility assessment.
Not a planning exercise.
Not another readiness audit.
Not a request for recommendations.

IMPLEMENT. BUILD. TEST. FIX. DEPLOY. VERIFY. CONTINUE.

---

## 1. START IMMEDIATELY

Use the current repository, current working tree and connected Nuxel device.

Read `./volte-report.md` and the latest relevant implementation reports as existing engineering context.

The matching Samsung firmware artifacts are located at:

`./packs`

Use these artifacts to resolve undocumented Samsung Shannon modem behavior, IMS integration, bearer management and ABOX audio dependencies.

Do not waste another execution rediscovering the entire repository.

We already have:

- Native Samsung Shannon S5000AP modem communication.
- Native LTE internet.
- Native IMS PDN establishment.
- Native P-CSCF discovery.
- Native USIM AKA authentication.
- Native Linux XFRM/IPsec.
- Genuine carrier IMS registration.
- Working outgoing SMS-over-IMS.
- Working incoming SMS-over-IMS.
- Persistent SMS storage.
- Native Messages application.
- Native Contacts application.
- Native Phone application foundation.
- Radio1 and Radio1Bridge.
- Native microphone capture.
- Native audio playback.
- Hotspot and USB tethering.

Build upon this foundation.

Your job is to complete the voice plane.

---

## 2. AUTONOMOUS ENGINEERING AUTHORIZATION

You are authorized to make routine, reversible engineering decisions without requesting owner approval for every minor issue.

This includes:

- Correcting source code.
- Adding missing implementation components.
- Refactoring defective architecture.
- Resolving compiler errors.
- Resolving dependency issues.
- Fixing application integration.
- Fixing permission configuration while preserving security enforcement.
- Fixing service configuration.
- Aligning manifest and service-worker versions.
- Correcting build scripts.
- Adding regression tests.
- Fixing reproducible test failures.
- Building native components.
- Deploying validated userspace components.
- Performing supported, controlled service restarts.
- Creating local commits.
- Maintaining rollback artifacts.

For example, the known mismatch between `v095-sms35-nav` and `v095-sms-sim-import` is a routine engineering correction.

Align the manifest with the intended navigation update, verify the affected tests and move on.

Do not terminate an entire VoLTE implementation mission over such an issue.

If a problem is within the authorized engineering scope, resolve it.

If a component is missing, implement it.

If a test fails, investigate and fix the root cause.

If an implementation assumption is wrong, correct it.

If a native library is required, evaluate and integrate it.

If a host build is unavailable, use the established target-device build environment.

Do not merely report solvable problems.

---

## 3. ABSOLUTE SAFETY BOUNDARIES

### NEVER PLACE AN EMERGENCY CALL

Under absolutely no circumstances attempt to call:

- 112.
- 911.
- 999.
- Any other emergency service number.
- Any emergency service SIP URI or URN.

Never test emergency calls against a physical carrier network.

Emergency-call rejection behavior may only be tested using completely isolated offline fixtures incapable of contacting a real network.

Do not advertise emergency calling as supported.

### NO UNAUTHORIZED PHYSICAL CALLS

The owner will personally initiate the first real outgoing call using the Phone application.

Do not independently call the owner's father, girlfriend or any other contact.

Do not automatically redial.

Do not automatically answer incoming calls.

Do not submit additional physical SMS messages without authorization.

### PRESERVE DEVICE INTEGRITY

- No BOOT flashing.
- No DTB or DTBO modifications.
- No modem firmware flashing.
- No protected NV/EFS modifications.
- No speculative hardware register writes.
- No carrier authentication or provisioning bypass.
- No device identity spoofing.
- No weakening of application authorization.
- No destructive database operations.
- No Android runtime dependencies.
- No Android RIL.
- No Android IMS service.
- No Halium.

Maintain verified rollback artifacts.

If a kernel or protected hardware change becomes necessary, prepare and validate it offline. Obtain separate authorization before deploying it.

Respect the configured execution budget.

---

## 4. EXECUTE THE COMPLETE VOLTE IMPLEMENTATION

Complete the following workstreams as one continuous engineering mission.

These are internal implementation checkpoints, not reasons to terminate the execution.

### ACTION 01 — PRESERVE THE WORKING BASELINE

Verify the current device state.

Preserve:

- CP ONLINE.
- LTE internet.
- IMS registration.
- SMS functionality.
- Imported SMS history.
- Imported contacts.
- Messages functionality.
- Contacts functionality.
- Hotspot.
- USB tethering.
- USB management.
- ZeroTier management.
- Existing native audio functionality.

Create verified rollback artifacts before replacing production components.

Do not unnecessarily restart healthy services.

Resolve any remaining application-level defects efficiently, then immediately proceed to actual VoLTE implementation.

### ACTION 02 — IMPLEMENT THE NATIVE SIP VOICE ENGINE

Extend or integrate the existing native IMS SIP architecture.

Implement:

- INVITE client and server transactions.
- Independent SIP dialogs.
- Call-ID and tag management.
- Independent per-dialog CSeq management.
- Route sets.
- Record-Route.
- Remote target management.
- Provisional responses.
- Reliable provisional responses.
- PRACK.
- UPDATE.
- ACK.
- CANCEL.
- BYE.
- Re-INVITE.
- Session timers.
- Retransmissions.
- Transaction timeouts.
- Authentication handling.
- Incoming call dispatch.
- Outgoing call establishment.
- Call rejection.
- Busy handling.
- Call cancellation.
- Dialog teardown.
- Network interruption recovery.

Preserve existing REGISTER and SMS MESSAGE transaction handling.

Registration, SMS and voice must coexist without overwriting each other's transaction state.

Use applicable RFC and 3GPP standards.

Do not stop after implementing an INVITE builder.

Implement the complete dialog lifecycle.

### ACTION 03 — IMPLEMENT SDP AND VOICE CODECS

Implement actual SDP offer/answer negotiation.

Support:

- Audio media descriptions.
- Media addresses and ports.
- Codec negotiation.
- RTP payload mappings.
- Codec format parameters.
- Media direction.
- Packetization intervals.
- Early media.
- Hold and resume.
- Session modification.

Implement working AMR-NB encoding and decoding.

Implement AMR-WB encoding and decoding using available compatible native libraries.

Inspect and reuse suitable existing components:

- libopencore-amrnb.
- libopencore-amrwb.
- libvo-amrwbenc.
- GStreamer.
- Native RTP and SDP libraries.

Verify actual encoder and decoder functionality.

Do not advertise codecs that are not implemented.

Resolve library, packaging and licensing requirements.

### ACTION 04 — IMPLEMENT BIDIRECTIONAL RTP/RTCP

Implement the actual voice media plane.

Complete:

- RTP transmission.
- RTP reception.
- RTCP.
- AMR payload formatting.
- Packetization and depacketization.
- Sequence numbers.
- Timestamps.
- SSRC handling.
- Jitter buffering.
- Packet loss handling.
- Packet reordering.
- Media lifecycle.
- DTMF events.
- Media teardown.
- Resource cleanup.

Bind media to the correct IMS network context.

Do not route IMS voice media through unrelated Wi-Fi or ordinary internet connections.

Determine and implement the applicable media security requirements.

Reuse mature native Linux multimedia components where appropriate.

Verify bidirectional encoded audio through an independent isolated test peer.

### ACTION 05 — RESOLVE SHANNON VOICE BEARER AND QOS

Investigate the matching Samsung firmware under `./packs`.

Determine the actual supported modem interfaces for:

- IMS voice bearer activation.
- Network-initiated dedicated bearers.
- Host-initiated resource requests where applicable.
- Bearer modification.
- Bearer release.
- QCI 1 voice media.
- QCI 5 IMS signaling.
- Traffic flow templates.
- Media routing.
- QoS notifications.

Implement the required native integration.

Do not assume that the host must explicitly request a dedicated bearer before investigating network-initiated activation.

Do not fabricate bearer state.

Do not modify protected modem configuration to force availability.

Preserve existing LTE and IMS connectivity.

### ACTION 06 — RESOLVE NATIVE FULL-DUPLEX CALL AUDIO

Investigate and test the existing Samsung ABOX, ALSA, PipeWire and WirePlumber audio paths early.

Establish simultaneous microphone capture and playback.

Do not assume that proprietary Android call-audio services are required.

First establish whether the existing native host audio paths can support host-managed RTP telephony.

Implement the complete audio pipeline:

Microphone → native capture → audio processing → AMR encoder → RTP transmission.

RTP reception → jitter buffer → AMR decoder → native playback → earpiece or selected output.

Complete:

- Full-duplex audio.
- Sample-rate conversion.
- Buffer management.
- Microphone mute.
- Call volume.
- Earpiece routing.
- Speakerphone routing.
- Audio focus.
- Echo cancellation.
- Noise suppression.
- Ringtone handling.
- Audio restoration after hangup.
- Resource cleanup after failure.

Investigate firmware references and existing driver behavior if hardware-specific problems arise.

Fix reproducible audio defects.

Do not accept one-way audio as completed telephony.

### ACTION 07 — ENABLE TRUTHFUL IMS VOICE CAPABILITY

Implement the applicable MMTel voice service capability advertisement.

Enable it only after the corresponding signaling, codec, media and audio implementation passes isolated readiness tests.

Do not create a circular dependency requiring a physical call before enabling the capabilities necessary to establish that call.

Verify genuine carrier registration with the implemented voice capabilities.

Preserve SMS-over-IMS.

Investigate actual carrier responses.

Do not confuse successful IMS registration with proven voice entitlement.

Do not bypass carrier restrictions.

### ACTION 08 — IMPLEMENT THE NATIVE CALL MANAGER

Implement a complete native call manager.

Support:

- Dial.
- Incoming calls.
- Answer.
- Reject.
- Hangup.
- Cancel.
- Hold.
- Resume.
- Mute.
- DTMF.
- Audio route selection.
- Call duration.
- Call history.
- Failure handling.
- Timeout handling.
- Network interruption.
- Resource cleanup.

Maintain accurate call states:

IDLE → DIALING → PROCEEDING → RINGING → CONNECTING → ACTIVE → DISCONNECTING → ENDED.

Also support incoming, held and failed states.

Every state must correspond to actual signaling and media evidence.

Do not create fake active calls.

Do not automatically retry ambiguous outgoing requests.

Do not restore stale active calls after reboot.

### ACTION 09 — COMPLETE RADIO1 AND RADIO1BRIDGE

Connect the native call manager to the application-facing telecommunications API.

Implement and verify the required methods and signals:

- Dial.
- AnswerCall.
- RejectCall.
- HangupCall.
- GetCalls.
- GetVoiceStatus.
- HoldCall.
- ResumeCall.
- SendDtmf.
- SetMute.
- SetAudioRoute.
- CallStateChanged.
- IncomingCall.

Resolve the Phone application's unauthorized error properly.

Verify the complete permission chain.

Preserve caller identity validation and application authorization.

Do not fix permissions by granting unrestricted telecommunications access.

Ensure the normal unprivileged graphical session can use the authorized Phone functionality.

Verify service reconnect and restart behavior.

### ACTION 10 — COMPLETE THE PHONE APPLICATION

The owner must be able to perform the first real call entirely through the native Phone application.

Complete the actual production application, not a temporary test utility.

Match the native Nuxel design language used by Maps, Snekbyte, Firewall, Messages and Contacts.

Implement and verify:

#### Main screen

- Dial pad.
- Number entry.
- Backspace.
- Clear.
- Call button.
- Contacts access.
- Contact search.
- Recent calls.
- Missed calls.
- Accurate VoLTE availability.

#### Contacts integration

- Select an imported contact.
- Select the desired telephone number.
- Initiate a call.
- Resolve incoming caller names.
- Resolve call history names.
- Handle international number formats.
- Preserve imported contacts.

#### Outgoing call screen

- Dialing.
- Connecting.
- Ringing.
- Active.
- Failed.
- Ended.
- Cancel before connection.
- Contact name or number.

#### Incoming call screen

- Incoming caller name or number.
- Ringtone.
- Answer.
- Reject.
- Missed-call handling.
- Lock-screen integration.
- Appropriate privacy behavior.

#### Active call screen

- Accurate call duration.
- Hangup.
- Mute.
- Speakerphone.
- Audio route selection.
- DTMF keypad.
- Hold and resume where supported.

#### Application lifecycle

- Normal launcher startup.
- Correct application identity.
- Correct Wayland surface identity.
- Correct desktop entry.
- Correct executable mapping.
- Correct permissions.
- Background operation.
- Incoming call presentation when Phone is closed.
- Service reconnection.
- Persistent call history.

Fix any launcher, navigation, authorization or application identity defects encountered.

Messages must open Messages.

Contacts must open Contacts.

Phone must open Phone.

Verify these through the actual graphical session on the physical device.

Do not accept root-launched application tests as proof of normal-user functionality.

### ACTION 11 — PREVENT NOTIFICATION AND RINGTONE REGRESSIONS

Implement correct call notification lifecycle.

One logical incoming call must produce one ringing lifecycle.

Duplicate SIP requests must not create duplicate incoming call screens.

Answer, reject, cancellation, timeout and termination must stop the ringtone.

Missed calls must produce at most one logical notification.

Historical call records must not replay notifications.

Do not reintroduce the previous POW notification storm.

### ACTION 12 — RUN REAL IMPLEMENTATION TESTS

Build and test the actual production components.

Create an independent isolated SIP and media interoperability peer.

Verify:

- Outgoing call establishment.
- Incoming call establishment.
- Reliable provisional responses.
- PRACK.
- SDP negotiation.
- AMR-NB.
- AMR-WB where supported.
- Bidirectional RTP.
- RTCP.
- ACK.
- CANCEL.
- BYE.
- Busy.
- Rejection.
- Timeout.
- Session refresh.
- Hold and resume.
- DTMF.
- Packet loss.
- Jitter.
- Duplicate messages.
- Network interruption.
- Concurrent SMS.
- Concurrent IMS registration renewal.
- Call teardown.
- Native audio integration.
- Application authorization.

Use isolated fixtures incapable of contacting external recipients or emergency services.

Run relevant sanitizer tests and AArch64 production builds.

Verify actual process exit codes.

Do not hide failures behind `tail`, `head` or `grep` pipelines.

Do not weaken assertions to manufacture passing tests.

### ACTION 13 — DEPLOY TO THE PHYSICAL NUXEL DEVICE

Do not finish with host-only implementation.

Build the production components using the supported build environment.

Deploy validated userspace components through the established Nuxel installation procedures.

Verify:

- Source provenance.
- Build provenance.
- Installed binary checksums.
- Running binary checksums.
- Service configuration.
- Application configuration.
- Permission configuration.
- Audio configuration.
- Rollback availability.

Ensure functionality is integrated into the repository and survives subsequent installations.

Do not leave essential functionality dependent on temporary scripts or manual root commands.

Enable the validated voice capability configuration.

Verify genuine IMS registration.

Verify the Phone application is ready in the normal graphical session.

### ACTION 14 — VERIFY PERSISTENCE AND REGRESSIONS

Perform a guarded normal reboot when justified and supported by the existing recovery arrangements.

No flashing.

Verify after reboot:

- CP ONLINE.
- LTE internet.
- IMS registration.
- Voice capability configuration.
- SMS functionality.
- Imported SMS history.
- Imported contacts.
- Messages.
- Contacts.
- Phone.
- Native audio services.
- Radio1.
- Radio1Bridge.
- Management connectivity.
- No stale active calls.
- No stale ringing.
- No notification replay.

Observe natural IMS registration renewal when due.

Do not artificially shorten carrier-granted registration lifetimes.

Preserve all existing working Nuxel functionality.

---

## 5. MANDATORY FIX-AND-CONTINUE LOOP

Whenever you encounter a defect:

1. Identify the actual failing component.
2. Collect relevant evidence.
3. Establish the root cause.
4. Implement the correction.
5. Add a regression test.
6. Build.
7. Test.
8. Deploy when validated.
9. Verify.
10. Continue.

Do not terminate after identifying a problem that you can resolve.

Do not terminate because the first implementation fails.

Do not terminate because a dependency is missing.

Do not terminate because a test needs updating for legitimate new functionality.

Do not terminate because a configuration version needs aligning.

Do not terminate because a routine engineering decision is required.

Do not repeatedly perform identical unsuccessful operations.

Do not perform endless carrier retries.

Respect network retry restrictions.

If an external dependency genuinely blocks one workstream, complete every independent workstream before reporting the blocker.

Maintain a checkpoint ledger so execution can resume efficiently if interrupted.

---

## 6. ANTI-PREMATURE-TERMINATION CONTRACT

The following are NOT successful completion states:

- Repository analyzed.
- Firmware analyzed.
- Architecture designed.
- Roadmap written.
- Permissions fixed.
- Phone application compiles.
- SIP INVITE implemented.
- SIP peer simulation passes.
- SDP implemented.
- RTP packets generated.
- Microphone works independently.
- Speaker works independently.
- IMS registration succeeds.
- Voice capability advertised.
- Implementation exists but is not deployed.
- Device deployment completed but Phone is unusable.

Continue beyond these intermediate milestones.

The goal is the complete integrated implementation.

Only terminate when:

A. The device passes the owner-ready physical call acceptance gate.

B. A genuine external blocker or required safety authorization prevents further progress, and all independent implementation work has been completed.

C. The authorized execution budget is exhausted, with a precise resumable checkpoint recorded.

Do not use routine source-level decisions as an excuse to terminate.

Do not claim success without evidence.

---

## 7. OWNER-READY ACCEPTANCE GATE

The target final state is:

The owner picks up Nuxel.

The owner opens Phone.

The owner selects a contact or enters a number.

The owner presses Call.

The complete native VoLTE stack is ready to establish the real call.

Before declaring readiness, verify:

- Production voice stack implemented.
- Production voice stack deployed.
- Genuine IMS registration active.
- Truthful voice capability advertisement enabled.
- Native SIP dialog engine operational.
- SDP negotiation operational.
- AMR encoding and decoding operational.
- Bidirectional RTP/RTCP validated.
- Native full-duplex audio validated.
- Voice bearer integration implemented.
- Normal-user Phone application operational.
- Contacts integration operational.
- Call button connected to the real native call manager.
- Incoming call handling implemented.
- Call termination validated.
- Existing LTE and SMS functionality preserved.
- Emergency call protection verified offline.
- Rollback available.

Prepare bounded diagnostic collection for the owner's first physical call.

Do not log subscriber authentication secrets.

Do not record private conversations without explicit consent.

The owner will personally perform the first real call to a consenting recipient.

Do not initiate that call yourself.

---

## 8. FINAL OUTPUT — EVIDENCE, NOT EXCUSES

Create:

`./volte-implementation.md`

Include the implemented components, firmware findings, resolved defects, actual test results, deployment evidence, remaining limitations and rollback instructions.

Create:

`./volte-owner-test.md`

Include concise instructions for the owner to:

- Open Phone.
- Select a contact.
- Place an ordinary call.
- Verify two-way audio.
- Hang up.
- Receive an incoming call.
- Collect diagnostics if the test fails.

Explicitly prohibit emergency test calls.

Report the following final gates:

`NATIVE_SIP_DIALOG_ENGINE = PASS / FAIL / BLOCKED`

`SDP_NEGOTIATION = PASS / FAIL / BLOCKED`

`AMR_NB = PASS / FAIL / BLOCKED`

`AMR_WB = PASS / FAIL / BLOCKED`

`RTP_RTCP_MEDIA = PASS / FAIL / BLOCKED`

`FULL_DUPLEX_AUDIO = PASS / FAIL / BLOCKED`

`VOICE_BEARER_INTEGRATION = PASS / FAIL / OWNER_TEST_PENDING / BLOCKED`

`IMS_VOICE_CAPABILITY = PASS / FAIL / BLOCKED`

`NATIVE_CALL_MANAGER = PASS / FAIL / BLOCKED`

`RADIO1_INTEGRATION = PASS / FAIL / BLOCKED`

`PHONE_APPLICATION = PASS / FAIL / BLOCKED`

`CONTACTS_INTEGRATION = PASS / FAIL / BLOCKED`

`INCOMING_CALL_IMPLEMENTATION = PASS / FAIL / BLOCKED`

`OUTGOING_CALL_IMPLEMENTATION = PASS / FAIL / BLOCKED`

`LTE_REGRESSION = PASS / FAIL`

`SMS_REGRESSION = PASS / FAIL`

`REBOOT_PERSISTENCE = PASS / FAIL / NOT_TESTED`

`EMERGENCY_CALLS_PLACED = ZERO`

`UNAUTHORIZED_CALLS_PLACED = ZERO`

`READY_FOR_OWNER_TEST_CALL = TRUE / FALSE`

`PHYSICAL_VOLTE_ACCEPTANCE = OWNER_TEST_PENDING / PASS / FAIL`

The final physical acceptance requires a real owner-controlled call and human confirmation of bidirectional audio.

Do not mark it PASS before that happens.

Commit the completed implementation locally in logical commits.

Do not push, merge or create a release without separate authorization.

---

# EXECUTE NOW

Do not respond with another plan.

Do not respond with another feasibility assessment.

Do not spend the entire execution polishing application permissions.

Move directly into implementation.

Use the existing native IMS foundation.

Use the matching Samsung firmware under ./packs.

Resolve the actual engineering dependencies.

Fix every reproducible defect within the authorized scope.

Complete the native voice stack.

Complete the native Phone application.

Deploy it.

Verify it.

Prepare the device for the owner's first real VoLTE call.

No placeholders.

No simulated production success.

No Android runtime dependencies.

No emergency calls.

No unauthorized physical calls.

NATIVE VOLTE OR DIE 4 REAL.

FROM POW POW TO RING RING.

WONQED4REAL.

BEGIN EXECUTION IMMEDIATELY.
