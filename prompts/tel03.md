# NUXEL — VOLTE OR DIE 4 REAL
## FINAL IMS REGISTRATION AND PHYSICAL TELEPHONY ENDGAME
### ZERO ANDROID. PURE. IMMUTABLE.
### THE LAST MILE FROM POW POW TO RING RING.

EXECUTE IMMEDIATELY.

This is an action-only engineering mission.

The native VoLTE stack has been implemented, built, deployed and physically integrated.

Do not repeat the entire implementation.

Do not produce another feasibility assessment.

Do not produce another roadmap.

Do not terminate after merely identifying a SIP 480 response.

Your objective is to restore genuine IMS registration with the implemented voice capabilities, resolve all reproducible remaining integration defects and deliver the physical Nuxel device ready for the owner's first real VoLTE call through the native Phone application.

IMPLEMENT. DIAGNOSE. FIX. BUILD. DEPLOY. VERIFY. CONTINUE.

---

## 1. CURRENT IMPLEMENTATION STATE

Current branch:

`volte/physical-integration-20261128`

Reported integrated commit:

`d92bb0f1`

Previous voice implementation branch:

`volte/voice-engine-20261128`

Previous mobile networking branch:

`cs/mob-round35-stage06`

Read:

- `./volte-physical-endgame.md`
- `./volte-implementation.md`
- `./volte-owner-test.md`
- `./volte-report.md`
- `./registration32.md`
- `./sms33.md`
- `./sms34.md`
- `./sms34.5.md`
- `./evidence/volte-physical-20261128/`

Matching Samsung firmware artifacts:

`./packs`

Physical device management:

ZeroTier: `10.11.12.99`

Use the established authorized SSH configuration.

The following components are reportedly implemented and deployed:

- Native SIP dialog engine.
- SDP negotiation.
- AMR-NB encoder and decoder.
- AMR-WB encoder and decoder.
- RTP/RTCP media plane.
- Native call manager.
- Radio1 voice API.
- Radio1Bridge.
- Native Phone application.
- Native Contacts integration.
- Native PipeWire/Pulse call audio backend.
- Physical simultaneous microphone capture and playback.
- Persistent service configuration.
- Reboot recovery.

Three normal reboots reportedly passed.

LTE remains operational.

SMS and Contacts databases persist.

The current blocking condition is:

`IMS_REGISTRATION_PHYSICAL = FAIL`

The P-CSCF returns:

`480 Temporarily Unavailable`

No physical INVITE has been transmitted.

No physical call has been attempted.

The owner-ready gate remains FALSE.

Resolve this condition.

---

## 2. ABSOLUTE SAFETY BOUNDARIES

NEVER PLACE AN EMERGENCY CALL.

Never call 112, 911, 999 or any other emergency service number.

Never send emergency INVITE requests or emergency registration requests to a physical carrier network.

Emergency-call rejection testing must remain entirely isolated offline.

Do not advertise emergency calling as supported.

Do not initiate any physical outgoing call yourself.

The owner will personally perform the first real call using the native Phone application.

Do not call the owner's father, girlfriend or any other contact yourself.

Do not automatically redial.

Do not automatically answer incoming calls.

Do not send additional physical SMS messages without authorization.

No BOOT flashing.

No DTB or DTBO modifications.

No modem firmware flashing.

No protected NV/EFS modifications.

No speculative hardware register writes.

No carrier authentication or provisioning bypass.

No subscriber or device identity spoofing.

No weakening of application authorization.

No Android runtime dependencies.

No destructive database operations.

Respect carrier Retry-After restrictions.

Respect the authorized execution budget.

Maintain verified rollback artifacts.

Only one agent may deploy to the physical device at a time.

---

## 3. ACTION 01 — ESTABLISH THE ACTUAL CURRENT STATE

Connect to the physical Nuxel device.

Verify:

- Device identity.
- Current boot ID.
- Current kernel.
- CP firmware.
- CP ONLINE.
- SIM readiness.
- LTE registration.
- LTE internet.
- IMS PDN.
- P-CSCF discovery.
- IMS source address.
- IMS routing.
- Current SIP registration state.
- Current retry deadline.
- Current security association state.
- Current running radio daemon checksum.
- Current Radio1Bridge checksum.
- Current Phone application checksum.
- Current voice capability configuration.
- Current audio services.

Inspect the actual registration failure evidence.

Determine whether the 480 response occurs:

- Before the initial authentication challenge.
- After an authentication challenge.
- During protected registration.
- During refresh.
- During registration recovery.

Do not assume these cases have the same cause.

Record the actual current condition.

Preserve all working functionality.

Continue immediately.

---

## 4. ACTION 02 — RECOVER THE LAST KNOWN-GOOD REGISTRATION BASELINE

This is the highest-priority diagnostic action.

The same physical device previously achieved genuine native IMS registration and working SMS-over-IMS.

Recover the exact known-good implementation provenance from Round 32, Round 33 and Round 34.5.

Locate:

- Exact source commits.
- Exact build configuration.
- Verified production binary checksums.
- Previous rollback directories.
- Previous runtime configuration.
- Previous successful registration evidence.
- Previous successful protected REGISTER structure.

Do not rely on approximate reconstruction.

Do not blindly overwrite the current voice implementation.

Preserve the complete current VoLTE deployment and source tree.

Prepare a reversible, controlled comparison against the known-good SMS-capable registration implementation.

Determine whether the current failure is associated with:

A. The newly integrated voice implementation.

B. The newly advertised voice capabilities.

C. Changed runtime configuration.

D. Changed registration lifecycle.

E. A condition independent of the new implementation.

Use a single-variable comparison wherever possible.

Respect existing registration lifetimes and retry deadlines.

Do not run competing registration clients.

Do not create simultaneous conflicting IMS registrations.

Do not unnecessarily disrupt a healthy registration.

If a controlled baseline comparison is justified, perform it within the established rollback procedures.

Record actual carrier responses.

Restore the integrated voice implementation after the diagnostic comparison.

Continue.

---

## 5. ACTION 03 — FIND THE EXACT REGISTRATION REGRESSION

Compare the last successful registration implementation with the current integrated VoLTE implementation.

Inspect actual source differences affecting:

- `ims_sip.c`
- `ims_sip_tr.c`
- `ims_security.c`
- `ims_service.c`
- `ims_dialog.c`
- `radiod.c`
- IMS PDN handling.
- IIL integration.
- USIM AKA integration.
- Subscriber identity selection.
- Runtime registration configuration.
- Systemd drop-ins.
- Registration retry policy.
- Voice capability advertisement.

Compare the actual registration messages using redacted local evidence.

Verify:

- Request URI.
- Home IMS domain.
- Public identity.
- Private identity.
- Contact header.
- Via.
- Call-ID.
- CSeq.
- Route handling.
- Supported headers.
- Security-Client.
- Security-Verify.
- Security-Server handling.
- Contact feature tags.
- MMTel service identification.
- Existing SMS service identification.
- Registration expiry.
- P-Access-Network-Info.
- Transport selection.
- Local source address.
- Protected port mapping.
- SPI mapping.
- Authentication challenge handling.

Use applicable RFC and 3GPP requirements.

Preserve the already verified native AKA and IPsec implementation.

Do not revert working security corrections.

Do not expose authentication secrets.

Do not make speculative changes to subscriber identities.

Identify actual behavioral differences.

Implement corrections for every reproducible defect.

Add targeted regression tests.

Build and verify.

Continue.

---

## 6. ACTION 04 — ISOLATE MMTEL CAPABILITY BEHAVIOR

The previous implementation introduced voice capability advertisement.

Determine whether this changes the registration outcome.

Inspect the actual MMTel capability implementation.

Verify the applicable service identification and Contact feature tags against the supported IMS profile.

Verify that existing SMS capability advertisement remains correct.

Verify that unsupported capabilities are not advertised.

Verify that voice availability depends on actual implementation readiness and genuine registration state.

Do not introduce circular dependencies between registration and voice capability advertisement.

Use controlled registration comparisons only when permitted by the current carrier retry deadline.

Compare the SMS-capable registration baseline with the truthful voice-capable registration implementation.

If SMS-capable registration succeeds but voice-capable registration fails, isolate the exact capability-related difference.

If both fail, investigate the common registration path and external conditions.

Do not conclude that the carrier rejects VoLTE solely because a generic SIP 480 response was received.

Do not bypass provisioning restrictions.

Implement and test corrections supported by evidence.

Continue.

---

## 7. ACTION 05 — VERIFY REGISTRATION STATE AND SECURITY LIFECYCLE

Investigate whether deployment and service restarts introduced stale registration or security state.

Verify:

- Registration transaction ownership.
- Independent REGISTER and INVITE transaction state.
- Call-ID lifecycle.
- CSeq lifecycle.
- Authentication challenge state.
- Security association lifecycle.
- Protected socket lifecycle.
- Registration expiry.
- Refresh scheduling.
- Retry-After handling.
- Absolute retry deadlines.
- Service restart recovery.
- Bearer interruption recovery.
- Stale registration cleanup.
- Degenerate SPI handling.
- Correct four-flow IPsec behavior.

Preserve previously validated Round 32 corrections.

Do not blindly flush unrelated XFRM state.

Do not clear protected modem configuration.

Do not artificially shorten carrier-granted registration lifetimes.

Do not repeatedly restart the radio daemon to evade retry restrictions.

Ensure voice transaction state cannot overwrite registration transaction state.

Verify that registration availability is accurately reported through Radio1.

Add independent regression tests for any newly discovered lifecycle defect.

Continue.

---

## 8. ACTION 06 — VERIFY IMS PDN AND MODEM PARITY

Use the matching Samsung firmware under `./packs` as reference where needed.

Verify the existing native IMS PDN behavior remains consistent with the previously successful implementation.

Inspect:

- IMS APN.
- IMS CID.
- IMS IP address.
- P-CSCF selection.
- Source routing.
- Bearer state.
- IIL notifications.
- Registration prerequisites.
- Network registration state.
- Relevant modem indications.

Determine whether any voice-related implementation changes altered the existing IMS PDN lifecycle.

Preserve ordinary LTE connectivity.

Verify that the actual SIP response corresponds to the intended IMS registration transaction.

Do not interpret successful IP connectivity as successful IMS service authorization.

Do not perform speculative modem commands.

Do not modify protected modem settings.

Fix reproducible local integration defects.

Continue.

---

## 9. ACTION 07 — RESTORE GENUINE IMS REGISTRATION

After resolving identified defects, perform a controlled registration attempt using the implemented native registration stack.

Respect carrier retry deadlines.

Verify the actual registration lifecycle.

Expected evidence where applicable:

- Initial REGISTER.
- Genuine authentication challenge.
- Native USIM AKA.
- Correct security association installation.
- Protected REGISTER.
- Genuine successful registration response.
- Carrier-granted expiry.
- Correct refresh scheduling.
- Accurate registered state.
- Truthful voice capability advertisement.

The final implementation must preserve both SMS and voice capabilities.

Do not fake registration state.

Do not set registration to successful merely because the radio daemon is running.

Do not set VoLTE availability merely because LTE is connected.

Do not treat an isolated peer response as physical carrier registration.

If registration still fails, return to the evidence-driven comparison.

Fix every reproducible local defect.

Do not endlessly repeat identical unsuccessful attempts.

If a carrier-mandated waiting period is active, perform independent implementation and regression work during the permitted execution window.

If the evidence genuinely establishes an external restriction, document the controlled comparison that supports that conclusion.

Do not prematurely attribute unexplained failures to the carrier.

---

## 10. ACTION 08 — PRESERVE AND VERIFY THE PHYSICAL AUDIO ACHIEVEMENT

The previous execution physically demonstrated simultaneous microphone capture and playback through the production Pulse backend.

Preserve this implementation.

Verify the actual deployed audio backend.

Confirm:

- PipeWire/Pulse compatibility.
- No direct ALSA ownership conflict.
- Simultaneous capture and playback.
- Actual AMR-NB encoding and decoding.
- Actual AMR-WB encoding and decoding.
- Correct audio routing.
- Earpiece output.
- Speakerphone output.
- Microphone mute.
- Audio focus.
- Resource cleanup.
- Audio restoration after call termination.
- Appropriate echo cancellation and noise suppression.

Use isolated local media fixtures.

Do not record private conversations.

Do not claim remote conversational audio has been verified before the owner performs a real call.

Fix any remaining reproducible audio integration defects.

Continue.

---

## 11. ACTION 09 — COMPLETE VOICE BEARER READINESS

The actual physical voice bearer remains owner-test pending.

Inspect the implemented modem event handling.

Verify support for:

- Network-initiated dedicated bearer activation.
- Applicable bearer resource requests.
- Bearer modification.
- Bearer release.
- QoS notifications.
- QCI 1 voice media.
- QCI 5 signaling.
- Traffic flow templates.
- Correct IMS media routing.

Use matching Samsung firmware references where necessary.

Implement any missing evidence-supported event handling.

Do not assume a dedicated voice bearer must already exist before call initiation.

Do not fabricate bearer activation.

Prepare bounded diagnostics for the owner's first call.

Ensure the first owner-controlled call can provide evidence of the actual bearer lifecycle without requiring another implementation round merely to add diagnostics.

Continue.

---

## 12. ACTION 10 — VERIFY THE COMPLETE PHONE APPLICATION

The final test must be performed through the actual native Phone application.

Verify the normal unprivileged graphical session.

Confirm:

- Phone opens Phone.
- Messages opens Messages.
- Contacts opens Contacts.
- Correct desktop entries.
- Correct application identities.
- Correct launcher mappings.
- Correct permission enforcement.
- Correct Radio1Bridge connection.
- No unauthorized error.
- No stale navigation cache.
- Correct voice availability.

Verify the actual production application supports:

- Dial pad.
- Number entry.
- Backspace.
- Clear.
- Imported Contacts.
- Contact search.
- Contact number selection.
- Call button.
- Outgoing call screen.
- Dialing state.
- Ringing state.
- Cancel.
- Incoming call screen.
- Caller identification.
- Answer.
- Reject.
- Ringtone.
- Active call screen.
- Hangup.
- Call duration.
- Microphone mute.
- Speakerphone.
- DTMF.
- Hold and resume where supported.
- Recent calls.
- Missed calls.
- Persistent call history.
- Incoming calls when Phone is closed.
- Appropriate lock-screen behavior.

Verify that the production Call button invokes the actual native call manager.

Use isolated fixtures for call lifecycle testing.

Ensure isolated fixtures cannot contact physical recipients.

Do not initiate a physical call.

Do not display VoLTE available while genuine registration is absent.

Do not introduce fake call states.

Fix every reproducible application defect encountered.

Preserve the native Nuxel visual design.

Continue.

---

## 13. ACTION 11 — VERIFY COMPLETE REGRESSIONS

Preserve all existing working functionality.

Verify:

- CP ONLINE.
- LTE internet.
- IMS PDN.
- Genuine IMS registration.
- Existing SMS capability.
- Persistent SMS history.
- Imported SMS.
- Imported Contacts.
- Messages.
- Contacts.
- Phone.
- Native microphone.
- Native playback.
- Hotspot.
- USB tethering.
- ZeroTier management.
- USB management.
- Notification deduplication.

Run the relevant production and isolated regression tests.

Verify:

- REGISTER and SMS concurrency.
- REGISTER and INVITE concurrency.
- SMS and INVITE concurrency.
- SIP dialog lifecycle.
- SDP negotiation.
- AMR codecs.
- RTP/RTCP.
- Audio lifecycle.
- Radio1 authorization.
- Phone application integration.

Run the Linux IPsec namespace tests.

Run sanitizer tests where applicable.

Verify actual process exit statuses.

Do not weaken assertions.

Do not confuse database persistence with physical SMS transmission acceptance.

Do not send additional physical SMS messages without authorization.

Record physical and isolated evidence separately.

Fix reproducible regressions.

Continue.

---

## 14. ACTION 12 — VERIFY DEPLOYMENT AND PERSISTENCE

Build the corrected production implementation for AArch64.

Deploy validated userspace components using established installation procedures.

Verify:

- Source commit.
- Production build provenance.
- Installed binary checksums.
- Running binary checksums.
- Runtime dependencies.
- Persistent service configuration.
- All five production radio daemon drop-ins.
- Session bus ordering.
- Radio daemon reconnect behavior.
- Radio bridge reconnect behavior.
- Audio backend persistence.
- Application installation.
- Permission configuration.

Preserve rollback artifacts.

Perform a guarded normal reboot only when justified and supported by established recovery arrangements.

Verify a changed boot ID.

Verify current-boot logs.

Verify actual normal Nuxel boot.

If the device enters TWRP unexpectedly, treat this as a failed normal boot.

Do not flash anything.

Verify CP, LTE, IMS, audio, Phone and management recovery.

Do not declare persistence PASS based solely on historical logs.

Continue.

---

## 15. ACTION 13 — PREPARE THE FIRST OWNER-CONTROLLED CALL

Prepare the device so the owner can perform the first real VoLTE call entirely through Phone.

Prepare bounded diagnostic collection for:

- SIP dialog state.
- INVITE transaction result.
- Provisional responses.
- SDP negotiation.
- Codec selection.
- Dedicated bearer indications.
- RTP transmit counters.
- RTP receive counters.
- RTCP counters.
- Audio capture state.
- Audio playback state.
- Call state transitions.
- Call teardown.
- Failure reason.

Do not record private conversations.

Do not log authentication secrets.

Do not unnecessarily expose subscriber identities or contact numbers.

The owner will manually:

1. Open Phone.
2. Select a consenting contact.
3. Press Call.
4. Verify that the recipient's phone rings.
5. Verify bidirectional conversational audio.
6. Hang up.
7. Perform an incoming call test.

The agent must not initiate these physical calls.

Do not mark physical VoLTE acceptance PASS before the owner confirms the actual result.

---

## 16. MANDATORY FIX-AND-CONTINUE CONTRACT

Every reproducible engineering defect within the authorized scope must be resolved.

For every failure:

1. Identify the actual failing layer.
2. Collect relevant evidence.
3. Establish the root cause.
4. Implement the correction.
5. Add a regression test.
6. Build.
7. Test.
8. Deploy.
9. Verify.
10. Continue.

Do not terminate because:

- A SIP 480 response was received.
- A SIP 503 response was received.
- A compiler error occurred.
- A dependency is missing.
- A service configuration requires correction.
- A registration state machine requires correction.
- A permission defect exists.
- A Phone application defect exists.
- An audio backend requires correction.
- The first implementation attempt failed.

Routine reversible engineering decisions are authorized.

Do not repeatedly perform identical unsuccessful operations.

Do not evade carrier retry restrictions.

Do not make unsupported claims that a failure is external.

If a genuine external blocker exists, complete every independent workstream and document the evidence.

Maintain a precise resumable checkpoint ledger.

---

## 17. EXECUTION EFFICIENCY

Previous execution consumption:

Native voice implementation: 354,724,963 tokens.

Physical integration: 54,926,792 tokens.

Combined: 409,651,755 tokens.

Do not repeat completed work unnecessarily.

Do not rebuild the entire architecture.

Do not spend the execution performing another broad repository audit.

Focus effort on:

- Exact known-good registration comparison.
- Registration regression isolation.
- MMTel capability correctness.
- Genuine carrier registration recovery.
- Remaining physical integration defects.
- Owner-ready Phone acceptance.

Reuse existing tests, reports and rollback artifacts.

Respect the authorized execution budget.

---

## 18. FINAL OWNER-READY ACCEPTANCE GATE

READY_FOR_OWNER_TEST_CALL may be TRUE only when:

- Production implementation is integrated.
- Production implementation is deployed.
- CP is ONLINE.
- LTE remains operational.
- Genuine IMS registration is active.
- Truthful voice capability advertisement is enabled.
- Native SIP dialog engine is operational.
- SDP negotiation is operational.
- AMR-NB is operational.
- Required AMR-WB functionality is operational.
- RTP/RTCP is operational.
- Physical full-duplex audio is demonstrated.
- Voice bearer lifecycle integration is implemented.
- Normal-user Phone application is operational.
- Contacts integration is operational.
- Call button is connected to the actual native call manager.
- Incoming call handling is implemented.
- Existing SMS functionality is preserved.
- Emergency-call protection is verified offline.
- Verified rollback artifacts exist.
- Owner-call diagnostics are prepared.

Actual carrier voice entitlement, dedicated bearer activation and remote bidirectional audio may remain owner-test pending where they cannot be verified without a real call.

Do not represent these unperformed physical tests as PASS.

---

## 19. FINAL REPORTING

Create:

`./volte-final-endgame.md`

Update:

`./volte-implementation.md`

Update:

`./volte-owner-test.md`

Record:

- Exact registration regression comparison.
- Last known-good implementation provenance.
- Current implementation provenance.
- Actual identified defects.
- Actual implemented corrections.
- Actual carrier responses.
- Actual production build results.
- Actual deployment evidence.
- Physical audio evidence.
- Voice bearer readiness.
- Phone application acceptance.
- Regression results.
- Rollback instructions.
- Remaining limitations.

Report:

KNOWN_GOOD_REGISTRATION_COMPARISON = PASS / FAIL / BLOCKED

REGISTRATION_REGRESSION_ROOT_CAUSE = IDENTIFIED / UNKNOWN / EXTERNAL_CONFIRMED

PRODUCTION_AARCH64_BUILD = PASS / FAIL

PRODUCTION_DEPLOYMENT = PASS / FAIL

IMS_REGISTRATION_PHYSICAL = PASS / FAIL

IMS_VOICE_CAPABILITY_PHYSICAL = PASS / FAIL / BLOCKED

NATIVE_SIP_DIALOG_ENGINE = PASS / FAIL

SDP_NEGOTIATION = PASS / FAIL

AMR_NB = PASS / FAIL

AMR_WB = PASS / FAIL

RTP_RTCP_MEDIA = PASS / FAIL

FULL_DUPLEX_AUDIO_PHYSICAL = PASS / FAIL

VOICE_BEARER_INTEGRATION = PASS / FAIL / OWNER_TEST_PENDING

NATIVE_CALL_MANAGER = PASS / FAIL

RADIO1_INTEGRATION = PASS / FAIL

PHONE_APPLICATION_PHYSICAL = PASS / FAIL

CONTACTS_INTEGRATION = PASS / FAIL

LTE_REGRESSION = PASS / FAIL

SMS_REGRESSION = PASS / FAIL / PHYSICAL_SUBMISSION_NOT_TESTED

REBOOT_PERSISTENCE = PASS / FAIL / NOT_TESTED

EMERGENCY_CALLS_PLACED = ZERO

UNAUTHORIZED_CALLS_PLACED = ZERO

READY_FOR_OWNER_TEST_CALL = TRUE / FALSE

OUTGOING_VOLTE_PHYSICAL = OWNER_TEST_PENDING / PASS / FAIL

INCOMING_VOLTE_PHYSICAL = OWNER_TEST_PENDING / PASS / FAIL

BIDIRECTIONAL_CALL_AUDIO_PHYSICAL = OWNER_TEST_PENDING / PASS / FAIL

PHYSICAL_VOLTE_ACCEPTANCE = OWNER_TEST_PENDING / PASS / FAIL

Commit completed implementation corrections locally.

Do not push, merge or release without separate authorization.

---

## 20. TERMINATION CONTRACT

Do not terminate after identifying another SIP 480 response.

Do not terminate after producing another carrier-blocker hypothesis.

Do not terminate after compiling the implementation.

Do not terminate after merely deploying the implementation.

Do not terminate after opening the Phone application.

Continue through the complete owner-ready acceptance gate.

Terminate only when:

A. READY_FOR_OWNER_TEST_CALL is genuinely TRUE.

B. A genuine external blocker or required safety authorization prevents further progress, after all independent work has been completed and the blocker has been supported by evidence.

C. The authorized execution budget is exhausted, with an exact resumable checkpoint recorded.

---

# EXECUTE NOW

We already have the native voice engine.

We already have SIP dialogs.

We already have SDP.

We already have AMR-NB.

We already have AMR-WB.

We already have RTP/RTCP.

We already have physical full-duplex audio.

We already have the native Phone application.

We already have production deployment.

We already have reboot persistence.

Now restore genuine IMS registration.

Isolate the regression.

Compare against the exact known-good implementation.

Fix the actual root cause.

Preserve the complete native voice stack.

Verify the actual Phone application.

Preserve LTE and SMS.

Prepare the device for the owner's first real VoLTE call.

No placeholders.

No fake registration.

No fake calls.

No Android runtime dependencies.

No emergency calls.

No unauthorized physical calls.

NUXEL — VOLTE OR DIE 4 REAL.

ZERO ANDROID. PURE. IMMUTABLE.

FROM POW POW TO RING RING.

WONQED4REAL.

BEGIN EXECUTION IMMEDIATELY.
